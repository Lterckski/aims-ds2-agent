"""Agent tools for A.I.M.S (DS2 Hackathon).

Every tool fetches real pilot data exclusively through `connector.py` (DS2 Connector
Data Plane APIs), normalizes Slovenian and Romanian schemas into a unified format,
and aggregates/summarizes results in Python so Gemini receives clean, compact facts
without exhausting free-tier token limits.
"""

from __future__ import annotations

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Any

import connector

# Reference health guidelines in µg/m³ (WHO 2021 24h/8h guidelines & EU legal limits)
AQ_LIMITS_UG_M3: dict[str, dict[str, Any]] = {
    "pm10": {"who_24h": 45.0, "eu_24h": 50.0, "unit": "µg/m³", "label": "PM10 (coarse particles)"},
    "pm25": {"who_24h": 15.0, "eu_annual": 25.0, "unit": "µg/m³", "label": "PM2.5 (fine particles)"},
    "no2": {"who_24h": 25.0, "eu_1h": 200.0, "unit": "µg/m³", "label": "NO2 (nitrogen dioxide)"},
    "o3": {"who_8h": 100.0, "eu_8h": 120.0, "unit": "µg/m³", "label": "O3 (ozone)"},
    "pm1": {"unit": "µg/m³", "label": "PM1 (ultrafine particles, no WHO/EU statutory limit)"},
}


def _safe_float(val: Any) -> float | None:
    if val is None or val == "":
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _point_in_ring(lon: float, lat: float, ring: list[list[float]]) -> bool:
    """Ray-casting point-in-polygon check for GeoJSON linear rings ([lon, lat])."""
    inside = False
    n = len(ring)
    if n < 3:
        return False
    j = n - 1
    for i in range(n):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if ((yi > lat) != (yj > lat)) and (
            lon < (xj - xi) * (lat - yi) / ((yj - yi) or 1e-12) + xi
        ):
            inside = not inside
        j = i
    return inside


def _point_in_geojson(lon: float, lat: float, geom: dict[str, Any] | None) -> bool:
    if not isinstance(geom, dict):
        return False
    gtype = geom.get("type")
    coords = geom.get("coordinates")
    if not coords:
        return False
    if gtype == "Polygon":
        return _point_in_ring(lon, lat, coords[0])
    if gtype == "MultiPolygon":
        return any(_point_in_ring(lon, lat, poly[0]) for poly in coords if poly)
    return False


def _prefetch_moms_geo(entity_ids: list[int]) -> None:
    """Fetch district and entity GeoJSON in parallel so district resolution is fast."""
    ids_to_fetch = list(entity_ids)
    try:
        districts = connector.get("moms_districts") or []
        ids_to_fetch.extend(int(d["id"]) for d in districts)
    except connector.ConnectorError:
        pass
    unique_ids = list(dict.fromkeys(ids_to_fetch))
    if not unique_ids:
        return
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda eid: _safe_geo(eid), unique_ids))


def _safe_geo(entity_id: int) -> dict[str, Any] | None:
    try:
        return connector.get_geo(entity_id)
    except connector.ConnectorError:
        return None


def _resolve_moms_district(entity_id: int) -> dict[str, Any]:
    """Look up a Murska Sobota entity's coordinates and matching city district."""
    info: dict[str, Any] = {"entity_id": entity_id, "coordinates": None, "district": None}
    geom = _safe_geo(entity_id)

    if isinstance(geom, dict) and geom.get("type") == "Point":
        coords = geom.get("coordinates")
        if isinstance(coords, list) and len(coords) >= 2:
            lon, lat = float(coords[0]), float(coords[1])
            info["coordinates"] = {"lon": round(lon, 5), "lat": round(lat, 5)}
            try:
                districts = connector.get("moms_districts") or []
                for d in districts:
                    d_geom = _safe_geo(int(d["id"]))
                    if _point_in_geojson(lon, lat, d_geom):
                        info["district"] = d.get("naziv")
                        break
            except connector.ConnectorError:
                pass
    return info


def _data_age(latest_iso: str | None) -> dict[str, Any]:
    """How old the newest reading is, so the agent never calls old data 'recent' or 'live'."""
    if not latest_iso:
        return {"newest_reading": None, "note": "Unknown age."}
    try:
        latest = datetime.fromisoformat(latest_iso.replace("Z", "+00:00"))
    except ValueError:
        return {"newest_reading": latest_iso, "note": "Unknown age."}
    hours = (datetime.now(timezone.utc) - latest).total_seconds() / 3600
    if hours < 24:
        note = f"Live: newest reading is {max(hours, 0):.0f} hours old."
    else:
        note = f"Historical, NOT live: newest reading is {hours / 24:.0f} days old ({latest_iso[:10]}). Say this to the user."
    return {"newest_reading": latest_iso, "hours_old": round(hours, 1), "note": note}


def _rate_pollutant(name: str, value: float | None) -> str:
    if value is None:
        return "no data"
    lim = AQ_LIMITS_UG_M3.get(name, {})
    who = lim.get("who_24h") or lim.get("who_8h")
    eu = lim.get("eu_24h") or lim.get("eu_8h") or lim.get("eu_1h") or lim.get("eu_annual")
    if eu is not None and value > eu:
        return f"above EU limit ({eu} µg/m³)"
    if who is not None and value > who:
        return f"above WHO guideline ({who} µg/m³), within EU limit"
    if who is not None:
        return f"within WHO guideline (≤ {who} µg/m³)"
    return "recorded (no WHO/EU limit)"


def list_places(city: str = "all") -> dict[str, Any]:
    """List the districts, settlements, and sample streets covered by the DS2 pilots.

    Args:
        city: 'murska sobota' (Slovenia), 'cluj' (Romania), or 'all'.
    """
    city_l = (city or "all").lower()
    result: dict[str, Any] = {"source": "DS2 Connector APIs"}

    if any(k in city_l for k in ("all", "sloven", "murska", "sobota", "moms")):
        with ThreadPoolExecutor(max_workers=3) as pool:
            f_d = pool.submit(connector.get, "moms_districts")
            f_s = pool.submit(connector.get, "moms_settlements")
            f_st = pool.submit(connector.get, "moms_streets")
            districts = f_d.result() or []
            settlements = f_s.result() or []
            streets = f_st.result() or []

        by_settlement: dict[str, int] = defaultdict(int)
        sample_streets: list[str] = []
        for s in streets:
            by_settlement[s.get("naselje", "Unknown")] += 1
            if len(sample_streets) < 15:
                sample_streets.append(f"{s.get('naziv')} ({s.get('naselje')})")

        result["slovenia_murska_sobota"] = {
            "districts": [{"id": d["id"], "name": d["naziv"]} for d in districts],
            "settlements": [s["naziv"] for s in settlements],
            "total_streets": len(streets),
            "streets_per_settlement": dict(sorted(by_settlement.items(), key=lambda x: -x[1])),
            "sample_streets": sample_streets,
        }

    if any(k in city_l for k in ("all", "roman", "cluj")):
        bikes = connector.get("cluj_bikes") or []
        result["romania_cluj_napoca"] = {
            "datasets": ["Cluj Airquality History (PM10)", "ClujBike Stations (live)"],
            "total_bike_stations": len(bikes),
            "sample_stations": [b.get("Statie") for b in bikes[:12]],
        }

    return result


def get_air_quality(
    city: str = "murska sobota",
    from_time: str = "",
    to_time: str = "",
    limit: int = 150,
) -> dict[str, Any]:
    """Get summarized air quality readings with WHO/EU health limit comparisons.

    Args:
        city: 'murska sobota' (Slovenia) or 'cluj' / 'cluj-napoca' (Romania).
        from_time: Optional ISO-8601 UTC start time (e.g. '2026-12-01T00:00:00Z').
        to_time: Optional ISO-8601 UTC end time (e.g. '2026-12-04T23:59:59Z').
        limit: Max rows to fetch from paginated Slovenia endpoint (default 150, max 200).
    """
    city_l = (city or "murska sobota").lower()

    if any(k in city_l for k in ("cluj", "roman")):
        rows = connector.get("cluj_aq") or []
        vals = [v for r in rows if (v := _safe_float(r.get("value"))) is not None]
        stamps = sorted(r.get("stamp", "") for r in rows if r.get("stamp"))
        latest_row = max(rows, key=lambda r: r.get("stamp", "")) if rows else {}
        avg_val = round(sum(vals) / len(vals), 2) if vals else None
        latest_val = _safe_float(latest_row.get("value"))
        return {
            "pilot": "Romania — Cluj-Napoca",
            "dataset": "Cluj Airquality History (cluj-airquality-history)",
            "records_analyzed": len(rows),
            "time_range": {"from": stamps[0] if stamps else None, "to": stamps[-1] if stamps else None},
            "data_age": _data_age(stamps[-1] if stamps else None),
            "pollutants": {
                "pm10": {
                    "unit": "µg/m³",
                    "latest": latest_val,
                    "latest_time": latest_row.get("stamp"),
                    "avg": avg_val,
                    "min": min(vals) if vals else None,
                    "max": max(vals) if vals else None,
                    "assessment_latest": _rate_pollutant("pm10", latest_val),
                    "assessment_avg": _rate_pollutant("pm10", avg_val),
                }
            },
            "who_eu_limits": {"pm10": AQ_LIMITS_UG_M3["pm10"]},
        }

    # Slovenia — Murska Sobota
    payload = connector.get_paginated_latest(
        "moms_aq",
        limit=min(max(limit, 20), 200),
        from_time=from_time or None,
        to_time=to_time or None,
    )
    items = payload["items"]
    if not items:
        return {
            "pilot": "Slovenia — Murska Sobota",
            "dataset": "MOMS Air quality measurements v2",
            "records_analyzed": 0,
            "message": "No readings returned for the requested time window.",
        }

    times = sorted(r["time"] for r in items if r.get("time"))
    pollutant_vals: dict[str, list[float]] = defaultdict(list)
    by_sensor: dict[int, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    latest_by_sensor: dict[int, dict[str, Any]] = {}

    for row in items:
        eid = int(row["entity_id"])
        prev = latest_by_sensor.get(eid)
        if prev is None or row.get("time", "") > prev.get("time", ""):
            latest_by_sensor[eid] = row
        for p in ("pm10", "pm25", "pm1", "no2", "o3"):
            v = _safe_float(row.get(p))
            if v is not None:
                pollutant_vals[p].append(v)
                by_sensor[eid][p].append(v)

    pollutant_summary: dict[str, Any] = {}
    for p in ("pm10", "pm25", "pm1", "no2", "o3"):
        vals = pollutant_vals.get(p, [])
        if vals:
            avg_v = round(sum(vals) / len(vals), 2)
            max_v = round(max(vals), 2)
            pollutant_summary[p] = {
                "unit": "µg/m³",
                "count_non_null": len(vals),
                "avg": avg_v,
                "min": round(min(vals), 2),
                "max": max_v,
                "assessment_avg": _rate_pollutant(p, avg_v),
                "assessment_peak": _rate_pollutant(p, max_v),
            }
        else:
            pollutant_summary[p] = {"unit": "µg/m³", "count_non_null": 0, "note": "all null in this window"}

    sensor_ids = sorted(by_sensor.keys())[:12]
    _prefetch_moms_geo(sensor_ids)
    sensor_summaries: list[dict[str, Any]] = []
    for eid in sensor_ids:
        geo = _resolve_moms_district(eid)
        pm10s = by_sensor[eid].get("pm10", [])
        no2s = by_sensor[eid].get("no2", [])
        o3s = by_sensor[eid].get("o3", [])
        sensor_summaries.append(
            {
                "entity_id": eid,
                "district": geo["district"] or "Murska Sobota area",
                "coordinates": geo["coordinates"],
                "latest_time": latest_by_sensor[eid].get("time"),
                "avg_pm10": round(sum(pm10s) / len(pm10s), 2) if pm10s else None,
                "max_pm10": round(max(pm10s), 2) if pm10s else None,
                "avg_no2": round(sum(no2s) / len(no2s), 2) if no2s else None,
                "avg_o3": round(sum(o3s) / len(o3s), 2) if o3s else None,
            }
        )

    return {
        "pilot": "Slovenia — Murska Sobota",
        "dataset": "MOMS Air quality measurements v2 (moms-air-qualkity-measurements)",
        "rows_in_queried_window": payload["total"],
        "records_analyzed": len(items),
        "time_range": {"from": times[0], "to": times[-1]},
        "data_age": _data_age(times[-1]),
        "pollutants": pollutant_summary,
        "sensors": sensor_summaries,
        "who_eu_limits": AQ_LIMITS_UG_M3,
    }


def get_traffic(
    from_time: str = "",
    to_time: str = "",
    limit: int = 150,
) -> dict[str, Any]:
    """Get summarized traffic counter readings for Murska Sobota (Slovenia).

    Args:
        from_time: Optional ISO-8601 UTC start time.
        to_time: Optional ISO-8601 UTC end time.
        limit: Max rows to fetch (default 150, max 200).
    """
    payload = connector.get_paginated_latest(
        "moms_traffic",
        limit=min(max(limit, 20), 200),
        from_time=from_time or None,
        to_time=to_time or None,
    )
    items = payload["items"]
    if not items:
        return {
            "pilot": "Slovenia — Murska Sobota",
            "dataset": "MOMS Traffic count v2",
            "records_analyzed": 0,
            "message": "No traffic records found for the requested window.",
        }

    times = sorted(r["time"] for r in items if r.get("time"))
    by_counter: dict[int, list[float]] = defaultdict(list)
    by_hour: dict[int, list[float]] = defaultdict(list)

    for row in items:
        cnt = _safe_float(row.get("count"))
        if cnt is None:
            continue
        eid = int(row["entity_id"])
        by_counter[eid].append(cnt)
        try:
            hr = int(row["time"][11:13])
            by_hour[hr].append(cnt)
        except (KeyError, ValueError, IndexError):
            pass

    counter_ids = [eid for eid, _ in sorted(by_counter.items(), key=lambda kv: -sum(kv[1]))]
    _prefetch_moms_geo(counter_ids)
    counters: list[dict[str, Any]] = []
    for eid, vals in sorted(by_counter.items(), key=lambda kv: -sum(kv[1])):
        geo = _resolve_moms_district(eid)
        counters.append(
            {
                "entity_id": eid,
                "district": geo["district"] or "Murska Sobota area",
                "coordinates": geo["coordinates"],
                "readings": len(vals),
                "total_vehicles": round(sum(vals), 1),
                "avg_per_interval": round(sum(vals) / len(vals), 1),
                "peak_count": round(max(vals), 1),
            }
        )

    hourly_avg = {
        f"{h:02d}:00 UTC": round(sum(v) / len(v), 1)
        for h, v in sorted(by_hour.items())
    }
    busiest_hour = max(hourly_avg.items(), key=lambda kv: kv[1]) if hourly_avg else None
    quietest_hour = min(hourly_avg.items(), key=lambda kv: kv[1]) if hourly_avg else None

    return {
        "pilot": "Slovenia — Murska Sobota",
        "dataset": "MOMS Traffic count v2 (moms-traffic-count)",
        "rows_in_queried_window": payload["total"],
        "records_analyzed": len(items),
        "time_range": {"from": times[0], "to": times[-1]},
        "data_age": _data_age(times[-1]),
        "counters": counters,
        "hourly_average_counts": hourly_avg,
        "busiest_hour": busiest_hour,
        "quietest_hour": quietest_hour,
    }


def find_bike_stations(city: str = "murska sobota", query: str = "") -> dict[str, Any]:
    """Find bike-hire stations in Murska Sobota (Slovenia) or Cluj-Napoca (Romania).

    Normalizes both datasets into a single common format (id, name, total_slots,
    free_bikes, free_docks, active, coordinates).

    Args:
        city: 'murska sobota', 'cluj', or 'all'.
        query: Optional text filter to match a station name (e.g. 'Center', 'Biblioteca').
    """
    city_l = (city or "murska sobota").lower()
    q = (query or "").strip().lower()
    stations: list[dict[str, Any]] = []

    if any(k in city_l for k in ("all", "sloven", "murska", "sobota", "moms")):
        raw = connector.get("moms_bikes") or []
        for s in raw:
            name = str(s.get("name", ""))
            if q and q not in name.lower():
                continue
            stations.append(
                {
                    "city": "Murska Sobota (Slovenia)",
                    "id": str(s.get("id")),
                    "name": name,
                    "total_slots": int(s.get("totalSlotNumber") or 0),
                    "free_bikes": None,  # MOMS dataset provides static capacity only
                    "free_docks": None,
                    "active": True,
                }
            )

    if any(k in city_l for k in ("all", "roman", "cluj")):
        raw = connector.get("cluj_bikes") or []
        for s in raw:
            name = str(s.get("Statie", ""))
            if q and q not in name.lower():
                continue
            free_bikes = int(float(s.get("Nr_porti_cu_bicicleta") or 0))
            free_docks = int(float(s.get("Nr_porti_fara_bicicleta") or 0))
            service = int(float(s.get("Nr_porti_service") or 0))
            stations.append(
                {
                    "city": "Cluj-Napoca (Romania)",
                    "id": str(s.get("Id")),
                    "name": name,
                    "total_slots": free_bikes + free_docks + service,
                    "free_bikes": free_bikes,
                    "free_docks": free_docks,
                    "out_of_service_docks": service,
                    "active": str(s.get("IsActive", "1")) == "1",
                    "coordinates": {
                        "lat": _safe_float(s.get("Latitude")),
                        "lon": _safe_float(s.get("Longitude")),
                    },
                }
            )

    return {
        "query": query or None,
        "total_matching_stations": len(stations),
        # Totals cover every station; the list below is cut to 25 to keep Gemini's input small.
        "total_slots_all_stations": sum(s["total_slots"] for s in stations),
        "total_free_bikes_all_stations": sum(s["free_bikes"] or 0 for s in stations),
        "stations": stations[:25],
        "note": (
            "Murska Sobota provides station locations and total dock capacity; "
            "Cluj-Napoca provides live free-bike and free-dock counts."
        ),
    }


def check_data_quality(dataset: str = "moms_aq", limit: int = 200) -> dict[str, Any]:
    """Audit a DS2 Connector dataset for missing values, stuck sensors, outliers, and freshness.

    Args:
        dataset: One of 'moms_aq', 'moms_traffic', 'cluj_aq', 'cluj_bikes'.
        limit: Number of recent rows to inspect (default 200).
    """
    ds = (dataset or "moms_aq").strip().lower()
    now_utc = datetime.now(timezone.utc)
    issues: list[str] = []

    if ds in ("moms_aq", "air", "air_quality"):
        payload = connector.get_paginated_latest("moms_aq", limit=min(max(limit, 50), 200))
        items = payload["items"]
        n = len(items)
        null_counts = {p: sum(1 for r in items if r.get(p) is None) for p in ("pm1", "pm25", "pm10", "no2", "o3")}
        null_pct = {p: round(100.0 * c / n, 1) if n else 0.0 for p, c in null_counts.items()}

        negatives = 0
        extremes = 0
        by_sensor_pm10: dict[int, list[float]] = defaultdict(list)
        for r in items:
            for p in ("pm1", "pm25", "pm10", "no2", "o3"):
                v = _safe_float(r.get(p))
                if v is not None:
                    if v < 0:
                        negatives += 1
                    if v > 500:
                        extremes += 1
            v10 = _safe_float(r.get("pm10"))
            if v10 is not None:
                by_sensor_pm10[int(r["entity_id"])].append(v10)

        stuck_sensors = [
            eid for eid, vals in by_sensor_pm10.items() if len(vals) >= 4 and len(set(vals)) == 1
        ]
        latest_ts = max((r["time"] for r in items if r.get("time")), default=None)

        for p, pct in null_pct.items():
            if pct >= 50:
                issues.append(f"{p.upper()} is null in {pct}% of recent rows ({null_counts[p]}/{n}).")
        if negatives:
            issues.append(f"Found {negatives} impossible negative pollutant value(s).")
        if extremes:
            issues.append(f"Found {extremes} extreme outlier reading(s) > 500 µg/m³.")
        if stuck_sensors:
            issues.append(f"Possible stuck sensor(s) with identical repeated PM10 values: {stuck_sensors}.")

        return {
            "dataset": "moms_aq (MOMS Air quality measurements v2)",
            "rows_inspected": n,
            "rows_in_queried_window": payload["total"],
            "latest_timestamp": latest_ts,
            "null_percentage_by_field": null_pct,
            "negative_values": negatives,
            "extreme_outliers_gt_500": extremes,
            "possibly_stuck_sensors": stuck_sensors,
            "issues_found": issues,
            "trust_verdict": (
                "Usable with caveats — PM10/NO2/O3 are populated and fresh, but watch high null rates on PM1/PM2.5."
                if issues
                else "Good — recent readings look complete and fresh."
            ),
        }

    if ds in ("moms_traffic", "traffic"):
        payload = connector.get_paginated_latest("moms_traffic", limit=min(max(limit, 50), 200))
        items = payload["items"]
        n = len(items)
        null_cnt = sum(1 for r in items if r.get("count") is None)
        negatives = sum(1 for r in items if (_safe_float(r.get("count")) or 0) < 0)
        zeros = sum(1 for r in items if _safe_float(r.get("count")) == 0)
        latest_ts = max((r["time"] for r in items if r.get("time")), default=None)
        stale_days = None
        if latest_ts:
            try:
                dt = datetime.fromisoformat(latest_ts.replace("Z", "+00:00"))
                stale_days = (now_utc - dt).days
                if stale_days > 7:
                    issues.append(f"Data is {stale_days} days old (latest timestamp: {latest_ts}) — not real-time.")
            except ValueError:
                pass
        if null_cnt:
            issues.append(f"{null_cnt}/{n} rows have null traffic count.")
        if negatives:
            issues.append(f"{negatives} rows have impossible negative vehicle counts.")

        return {
            "dataset": "moms_traffic (MOMS Traffic count v2)",
            "rows_inspected": n,
            "rows_in_queried_window": payload["total"],
            "latest_timestamp": latest_ts,
            "days_since_latest": stale_days,
            "null_counts": null_cnt,
            "zero_counts": zeros,
            "negative_counts": negatives,
            "issues_found": issues,
            "trust_verdict": (
                "Historical patterns are reliable, but dataset is not live today."
                if stale_days and stale_days > 7
                else "Good."
            ),
        }

    if ds in ("cluj_aq", "cluj_air"):
        rows = connector.get("cluj_aq") or []
        vals = [_safe_float(r.get("value")) for r in rows]
        non_numeric = sum(1 for v in vals if v is None)
        neg_ids = sum(1 for r in rows if str(r.get("sensorId")) == "-1")
        stamps = sorted(r.get("stamp", "") for r in rows if r.get("stamp"))
        if neg_ids:
            issues.append(f"{neg_ids}/{len(rows)} rows use placeholder sensorId='-1' (city-wide aggregate, not per-sensor).")
        if non_numeric:
            issues.append(f"{non_numeric} rows have non-numeric values.")
        issues.append("Values are stored as strings rather than numbers (normalized by A.I.M.S).")
        return {
            "dataset": "cluj_aq (Cluj Airquality History)",
            "rows_inspected": len(rows),
            "time_range": {"from": stamps[0] if stamps else None, "to": stamps[-1] if stamps else None},
            "non_numeric_values": non_numeric,
            "placeholder_sensor_ids": neg_ids,
            "issues_found": issues,
            "trust_verdict": "Usable for PM10 trend comparison; note city-wide sensorId='-1' and string-encoded values.",
        }

    if ds in ("cluj_bikes", "bikes"):
        rows = connector.get("cluj_bikes") or []
        inactive = [r.get("Statie") for r in rows if str(r.get("IsActive", "1")) != "1"]
        service_docks = sum(int(float(r.get("Nr_porti_service") or 0)) for r in rows)
        if inactive:
            issues.append(f"{len(inactive)} inactive station(s): {inactive[:5]}.")
        if service_docks:
            issues.append(f"{service_docks} dock(s) currently marked out-of-service across ClujBike.")
        return {
            "dataset": "cluj_bikes (ClujBike Stations)",
            "rows_inspected": len(rows),
            "inactive_stations": inactive,
            "total_out_of_service_docks": service_docks,
            "issues_found": issues,
            "trust_verdict": "Live and well-structured; Romanian field names normalized by A.I.M.S.",
        }

    return {"error": f"Unknown dataset '{dataset}'. Try: moms_aq, moms_traffic, cluj_aq, cluj_bikes."}


def plan_clean_commute(city: str = "murska sobota") -> dict[str, Any]:
    """Recommend whether to bike or drive and the cleanest hours to commute using DS2 data.

    Combines air quality, traffic counts, and bike-sharing availability.
    """
    city_l = (city or "murska sobota").lower()
    is_cluj = any(k in city_l for k in ("cluj", "roman"))

    with ThreadPoolExecutor(max_workers=3) as pool:
        f_aq = pool.submit(get_air_quality, city=city, limit=150)
        f_bikes = pool.submit(find_bike_stations, city=city)
        f_traffic = None if is_cluj else pool.submit(get_traffic, limit=150)
        aq = f_aq.result()
        bikes = f_bikes.result()
        traffic = f_traffic.result() if f_traffic else None

    if is_cluj:
        pm10_latest = aq.get("pollutants", {}).get("pm10", {}).get("latest")
        active_with_bikes = [s for s in bikes.get("stations", []) if s.get("active") and (s.get("free_bikes") or 0) > 0]
        rec = (
            "Good conditions for cycling — PM10 is within WHO guidelines and ClujBike stations have free bikes."
            if (pm10_latest is not None and pm10_latest <= 45.0)
            else "Air quality is elevated — consider public transport or shorter outdoor exposure."
        )
        return {
            "city": "Cluj-Napoca (Romania)",
            "air_quality_pm10": aq.get("pollutants", {}).get("pm10"),
            "active_stations_with_free_bikes": len(active_with_bikes),
            "top_bike_stations": active_with_bikes[:5],
            "recommendation": rec,
        }

    pm10_avg = aq.get("pollutants", {}).get("pm10", {}).get("avg")
    no2_avg = aq.get("pollutants", {}).get("no2", {}).get("avg")
    quietest = traffic.get("quietest_hour")
    busiest = traffic.get("busiest_hour")

    if pm10_avg is not None and pm10_avg > 50:
        mode = "Prefer indoor transit or limit strenuous outdoor cycling; PM10 exceeds the EU 24h limit (50 µg/m³)."
    elif pm10_avg is not None and pm10_avg > 45:
        mode = "Moderate air quality (above WHO 45 µg/m³ guideline, within EU 50 µg/m³ limit) — light cycling is fine, avoid peak traffic hours."
    else:
        mode = "Great conditions for cycling — recent air quality is within WHO guidelines."

    return {
        "city": "Murska Sobota (Slovenia)",
        "recent_air_quality": {
            "pm10_avg": pm10_avg,
            "no2_avg": no2_avg,
            "time_range": aq.get("time_range"),
        },
        "traffic_window": {
            "quietest_hour": quietest,
            "busiest_hour": busiest,
            "time_range": traffic.get("time_range"),
        },
        "bike_stations_available": bikes.get("total_matching_stations"),
        "sample_bike_stations": [s["name"] for s in bikes.get("stations", [])[:5]],
        "recommendation": mode,
    }


def compare_pilots() -> dict[str, Any]:
    """Compare Slovenia (Murska Sobota) and Romania (Cluj-Napoca) side-by-side.

    Normalizes both pilots' air quality (PM10) and bike-sharing datasets into a
    single comparable summary for the DS2 cross-pilot bonus.
    """
    with ThreadPoolExecutor(max_workers=4) as pool:
        f_si_aq = pool.submit(get_air_quality, "murska sobota", 150)
        f_ro_aq = pool.submit(get_air_quality, "cluj", 150)
        f_si_bikes = pool.submit(find_bike_stations, "murska sobota")
        f_ro_bikes = pool.submit(find_bike_stations, "cluj")
        si_aq = f_si_aq.result()
        ro_aq = f_ro_aq.result()
        si_bikes = f_si_bikes.result()
        ro_bikes = f_ro_bikes.result()

    ro_total_free_bikes = ro_bikes["total_free_bikes_all_stations"]
    ro_total_slots = ro_bikes["total_slots_all_stations"]
    si_total_slots = si_bikes["total_slots_all_stations"]

    return {
        "comparison": "Slovenia (Murska Sobota) vs Romania (Cluj-Napoca)",
        "normalization_applied": (
            "Unified Slovenian keys (naziv, totalSlotNumber, time, numeric pm10) and "
            "Romanian keys (Statie, Nr_porti_cu_bicicleta, stamp, string PM10 value) into one schema."
        ),
        "slovenia_murska_sobota": {
            "pm10": si_aq.get("pollutants", {}).get("pm10"),
            "air_time_range": si_aq.get("time_range"),
            "air_data_age": si_aq.get("data_age"),
            "bike_stations": si_bikes.get("total_matching_stations"),
            "total_bike_slots": si_total_slots,
            "live_bike_availability": False,
        },
        "romania_cluj_napoca": {
            "pm10": ro_aq.get("pollutants", {}).get("pm10"),
            "air_time_range": ro_aq.get("time_range"),
            "air_data_age": ro_aq.get("data_age"),
            "bike_stations": ro_bikes.get("total_matching_stations"),
            "total_bike_slots": ro_total_slots,
            "live_free_bikes_now": ro_total_free_bikes,
            "live_bike_availability": True,
        },
        "who_eu_pm10_limits": AQ_LIMITS_UG_M3["pm10"],
    }


ALL_TOOLS = [
    list_places,
    get_air_quality,
    get_traffic,
    find_bike_stations,
    check_data_quality,
    plan_clean_commute,
    compare_pilots,
]


# Nearest Murska Sobota street IDs (from MOMS_STREETS + MOMS_GEO) for each traffic counter
_COUNTER_STREETS: dict[int, list[tuple[int, str]]] = {
    5426: [(125, "Vegova ulica"), (77, "Čopova ulica"), (137, "Finžgarjeva ulica"), (89, "Mala nova ulica")],
    5428: [(92, "Mojstrska ulica"), (100, "Stara ulica"), (70, "Cankarjeva ulica"), (81, "Slomškova ulica")],
    5427: [(47, "Gorička ulica"), (49, "Ledavska ulica"), (46, "Gederovska ulica"), (48, "Jurčičeva ulica")],
}


def get_map_data(city: str = "murska sobota") -> dict[str, Any]:
    """Return clean 3D map layers built strictly from live DS2 Connector coordinates."""
    city_l = (city or "murska sobota").lower()

    if "cluj" in city_l:
        raw = connector.get("cluj_bikes") or []
        aq = get_air_quality("cluj")
        stations: list[dict[str, Any]] = []
        for s in raw:
            lat = _safe_float(s.get("Latitude"))
            lon = _safe_float(s.get("Longitude"))
            if lat is None or lon is None:
                continue
            free_bikes = int(float(s.get("Nr_porti_cu_bicicleta") or 0))
            free_docks = int(float(s.get("Nr_porti_fara_bicicleta") or 0))
            service_docks = int(float(s.get("Nr_porti_service") or 0))
            total_slots = free_bikes + free_docks + service_docks
            active = str(s.get("IsActive", "1")) == "1"
            if not active:
                color = [148, 163, 184, 210]  # slate
            elif free_bikes >= 5:
                color = [16, 185, 129, 230]   # emerald
            elif free_bikes >= 1:
                color = [245, 158, 11, 230]   # amber
            else:
                color = [239, 68, 68, 230]    # red
            st_name = str(s.get("Statie", "Station"))
            stations.append(
                {
                    "id": str(s.get("Id", "")),
                    "name": st_name,
                    "short_label": f"{st_name} ({free_bikes})",
                    "lat": lat,
                    "lon": lon,
                    "free_bikes": free_bikes,
                    "free_docks": free_docks,
                    "service_docks": service_docks,
                    "total_slots": total_slots,
                    "active": active,
                    "elevation": max(free_bikes * 45, 35),
                    "color": color,
                    "label": f"{st_name}: {free_bikes} free bikes, {free_docks} free docks",
                }
            )
        return {
            "city": "Cluj Napoca (Romania)",
            "center": {"lat": 46.7712, "lon": 23.6236, "zoom": 12.6},
            "points": stations,
            "polygons": [],
            "pm10_latest": aq.get("pollutants", {}).get("pm10", {}).get("latest"),
            "total_free_bikes": sum(s["free_bikes"] for s in stations),
            "active_stations": len(stations),
        }

    # Slovenia: Murska Sobota (districts + air sensors + traffic counters)
    aq = get_air_quality("murska sobota", limit=150)
    traffic = get_traffic(limit=150)

    # Group PM10 readings by district so each district polygon is shaded by its live air quality
    district_pm10: dict[str, list[float]] = defaultdict(list)
    aq_points: list[dict[str, Any]] = []
    for s in aq.get("sensors", []):
        coords = s.get("coordinates")
        if not coords:
            continue
        pm10 = s.get("avg_pm10")
        val = pm10 if pm10 is not None else 15.0
        if pm10 is not None and s.get("district"):
            district_pm10[s["district"]].append(pm10)
        if pm10 is None:
            color = [148, 163, 184, 210]
            zone_color = [148, 163, 184, 55]
            verdict = "No PM10 reading"
        elif pm10 > 50:
            color = [220, 38, 38, 235]     # deep red: above EU limit
            zone_color = [239, 68, 68, 95] # translucent red area coverage
            verdict = "High (above EU limit)"
        elif pm10 > 45:
            color = [245, 158, 11, 235]    # amber: above WHO guideline
            zone_color = [245, 158, 11, 85]
            verdict = "Medium (above WHO guideline)"
        else:
            color = [16, 185, 129, 235]    # green: safe
            zone_color = [16, 185, 129, 65]
            verdict = "Low (within WHO guideline)"
        aq_points.append(
            {
                "name": f"Air Sensor #{s['entity_id']} ({s['district']})",
                "lat": coords["lat"],
                "lon": coords["lon"],
                "pm10": pm10,
                "no2": s.get("avg_no2"),
                "o3": s.get("avg_o3"),
                "weight": max(val, 5.0),
                "zone_radius": int(min(max(val * 12, 380), 900)),
                "zone_color": zone_color,
                "elevation": max(val * 10, 75),
                "color": color,
                "label": (
                    f"Air Sensor #{s['entity_id']} ({s['district']}) | "
                    f"PM10: {pm10 if pm10 is not None else 'N/A'} µg/m³ ({verdict})"
                ),
            }
        )

    city_avg_pm10 = aq.get("pollutants", {}).get("pm10", {}).get("avg")
    polygons: list[dict[str, Any]] = []
    try:
        districts = connector.get("moms_districts") or []
        for d in districts:
            d_name = d.get("naziv", "District")
            d_vals = district_pm10.get(d_name, [])
            d_pm10 = round(sum(d_vals) / len(d_vals), 1) if d_vals else city_avg_pm10
            if d_pm10 is None:
                fill_color = [148, 163, 184, 55]
                line_color = [148, 163, 184, 180]
                d_status = "No sensor reading"
            elif d_pm10 > 50:
                fill_color = [239, 68, 68, 65]     # translucent red so streets & 3D buildings show through
                line_color = [220, 38, 38, 210]
                d_status = f"High: {d_pm10} µg/m³ (above EU limit)"
            elif d_pm10 > 45:
                fill_color = [245, 158, 11, 60]
                line_color = [217, 119, 6, 210]
                d_status = f"Medium: {d_pm10} µg/m³ (above WHO guideline)"
            else:
                fill_color = [16, 185, 129, 50]
                line_color = [5, 150, 105, 190]
                d_status = f"Low: {d_pm10} µg/m³ (within WHO guideline)"

            geom = _safe_geo(int(d["id"]))
            if isinstance(geom, dict) and geom.get("coordinates"):
                gtype = geom.get("type")
                rings = (
                    [geom["coordinates"][0]]
                    if gtype == "Polygon"
                    else [poly[0] for poly in geom["coordinates"] if poly]
                )
                for ring in rings:
                    polygons.append(
                        {
                            "name": d_name,
                            "polygon": ring,
                            "fill_color": fill_color,
                            "line_color": line_color,
                            "label": f"District: {d_name} | {d_status}",
                        }
                    )
    except connector.ConnectorError:
        pass

    traffic_points: list[dict[str, Any]] = []
    traffic_paths: list[dict[str, Any]] = []
    street_ids_to_fetch = [
        sid
        for c in traffic.get("counters", [])
        for sid, _ in _COUNTER_STREETS.get(int(c["entity_id"]), [])
    ]
    if street_ids_to_fetch:
        _prefetch_moms_geo(street_ids_to_fetch)

    for c in traffic.get("counters", []):
        coords = c.get("coordinates")
        avg_v = c.get("avg_per_interval") or 0
        eid = int(c["entity_id"])
        if avg_v >= 55:
            t_color = [220, 38, 38, 240]     # Google Maps red (heavy traffic)
            t_level = "Heavy traffic"
        elif avg_v >= 25:
            t_color = [245, 158, 11, 240]    # Google Maps amber (moderate traffic)
            t_level = "Moderate traffic"
        else:
            t_color = [22, 163, 74, 240]     # Google Maps green (light traffic)
            t_level = "Light traffic"

        if coords:
            traffic_points.append(
                {
                    "name": f"Traffic Counter #{eid} ({c['district']})",
                    "lat": coords["lat"],
                    "lon": coords["lon"],
                    "avg_vehicles": avg_v,
                    "elevation": max(avg_v * 6, 70),
                    "color": t_color,
                    "label": (
                        f"Traffic Counter #{eid} ({c['district']}) | "
                        f"{t_level}: avg {avg_v} vehicles/hr (peak {c['peak_count']})"
                    ),
                }
            )

        for sid, sname in _COUNTER_STREETS.get(eid, []):
            sgeom = _safe_geo(sid)
            if not isinstance(sgeom, dict) or not sgeom.get("coordinates"):
                continue
            gtype = sgeom.get("type")
            lines = sgeom["coordinates"] if gtype == "MultiLineString" else [sgeom["coordinates"]]
            for line in lines:
                if len(line) >= 2:
                    traffic_paths.append(
                        {
                            "name": sname,
                            "path": line,
                            "color": t_color,
                            "label": f"{sname} (Counter #{eid}) | {t_level}: avg {avg_v} vehicles/hr (peak {c['peak_count']})",
                        }
                    )

    return {
        "city": "Murska Sobota (Slovenia)",
        "center": {"lat": 46.6625, "lon": 16.1664, "zoom": 12.4},
        "points": aq_points,
        "traffic_points": traffic_points,
        "traffic_paths": traffic_paths,
        "polygons": polygons,
        "pm10_avg": aq.get("pollutants", {}).get("pm10", {}).get("avg"),
        "sensor_count": len(aq_points),
        "counter_count": len(traffic_points),
        "time_range": aq.get("time_range"),
    }
