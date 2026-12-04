"""DS2 Connector client for A.I.M.S.

Fetches real pilot data from the DS2 Connector Data Plane APIs for:
- Slovenia (Green Deal — Murska Sobota / MOMS): 7 datasets
- Romania (City Scape — Cluj-Napoca, cross-pilot bonus): 2 datasets

Every request uses:
    GET <endpoint>
    Authorization: <per-dataset JWT token>

Tokens live only in `.env` (never committed). Responses are cached in memory
for a short window so repeated questions don't overload the pilot providers.
"""

from __future__ import annotations

import math
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from typing import Any

import requests
from dotenv import load_dotenv

load_dotenv()

# Dataset registry: short name -> (endpoint env var, token env var, cache TTL seconds)
DATASETS: dict[str, tuple[str, str, int]] = {
    "moms_aq": ("DS2_MOMS_ENDPOINT", "DS2_MOMS_AQ_TOKEN", 300),
    "moms_geo": ("DS2_MOMS_ENDPOINT", "DS2_MOMS_GEO_TOKEN", 1800),
    "moms_traffic": ("DS2_MOMS_ENDPOINT", "DS2_MOMS_TRAFFIC_TOKEN", 300),
    "moms_bikes": ("DS2_MOMS_ENDPOINT", "DS2_MOMS_BIKES_TOKEN", 300),
    "moms_streets": ("DS2_MOMS_ENDPOINT", "DS2_MOMS_STREETS_TOKEN", 1800),
    "moms_districts": ("DS2_MOMS_ENDPOINT", "DS2_MOMS_DISTRICTS_TOKEN", 1800),
    "moms_settlements": ("DS2_MOMS_ENDPOINT", "DS2_MOMS_SETTLEMENTS_TOKEN", 1800),
    "cluj_aq": ("DS2_CLUJ_ENDPOINT", "DS2_CLUJ_AQ_TOKEN", 600),
    "cluj_bikes": ("DS2_CLUJ_ENDPOINT", "DS2_CLUJ_BIKES_TOKEN", 120),
}

# Reuse TCP/TLS connections across requests for much faster DS2 API calls
_SESSION = requests.Session()
_ADAPTER = requests.adapters.HTTPAdapter(pool_connections=16, pool_maxsize=16)
_SESSION.mount("https://", _ADAPTER)
_SESSION.mount("http://", _ADAPTER)

# Simple in-memory TTL cache: (dataset, sorted_params_tuple) -> (expires_at, data)
_CACHE: dict[tuple[str, tuple[tuple[str, str], ...]], tuple[float, Any]] = {}
# Remember historical datasets whose recent window is empty so we skip the wasted probe call
_HISTORICAL_EMPTY_UNTIL: dict[str, float] = {}
_WARM_STARTED = False


class ConnectorError(RuntimeError):
    """Raised when a DS2 Connector dataset is unconfigured or unreachable."""


def _credentials(dataset: str) -> tuple[str, str, int]:
    if dataset not in DATASETS:
        raise ConnectorError(f"Unknown dataset '{dataset}'. Valid: {', '.join(sorted(DATASETS))}")
    endpoint_var, token_var, ttl = DATASETS[dataset]
    url = os.getenv(endpoint_var, "").strip()
    token = os.getenv(token_var, "").strip()
    if not url or not token or token.startswith("your-"):
        raise ConnectorError(
            f"Dataset '{dataset}' is not configured in .env (missing {endpoint_var} or {token_var})."
        )
    return url, token, ttl


def get(
    dataset: str,
    params: dict[str, Any] | None = None,
    *,
    timeout: int = 15,
    use_cache: bool = True,
) -> Any:
    """Fetch JSON from a DS2 Connector dataset endpoint.

    Args:
        dataset: One of the keys in DATASETS (e.g. 'moms_aq', 'cluj_bikes').
        params: Optional query parameters (e.g. {'page': 1, 'pageSize': 100} or {'id': 5408}).
        timeout: HTTP timeout in seconds.
        use_cache: Reuse recent identical responses within the dataset's TTL.
    """
    url, token, ttl = _credentials(dataset)
    clean_params = {k: v for k, v in (params or {}).items() if v is not None}
    cache_key = (dataset, tuple(sorted((k, str(v)) for k, v in clean_params.items())))

    now = time.monotonic()
    if use_cache and cache_key in _CACHE:
        expires_at, cached_data = _CACHE[cache_key]
        if now < expires_at:
            return cached_data

    try:
        resp = _SESSION.get(
            url,
            headers={"Authorization": token},
            params=clean_params or None,
            timeout=timeout,
        )
    except requests.RequestException as exc:
        raise ConnectorError(f"Network error calling DS2 Connector ({dataset}): {exc}") from exc

    if resp.status_code != 200:
        snippet = resp.text[:200].replace("\n", " ")
        raise ConnectorError(
            f"DS2 Connector ({dataset}) returned HTTP {resp.status_code}: {snippet}"
        )

    try:
        data = resp.json()
    except ValueError as exc:
        raise ConnectorError(f"DS2 Connector ({dataset}) returned non-JSON response.") from exc

    if use_cache:
        _CACHE[cache_key] = (now + ttl, data)
    return data


def _newest_rows(dataset: str, page_size: int, params: dict[str, Any], first: dict[str, Any]) -> list[dict[str, Any]]:
    """Given page 1 of a query, return its newest `page_size` rows (pages are ordered oldest first)."""
    total = int(first.get("total", 0))
    if total <= page_size:
        return list(first.get("items", []))
    last_page = math.ceil(total / page_size)
    # If the last page will be partial and a previous page exists, fetch both in parallel.
    need_prev = (total % page_size != 0) and (last_page > 1)
    if need_prev:
        with ThreadPoolExecutor(max_workers=2) as pool:
            f_prev = pool.submit(get, dataset, {**params, "page": last_page - 1, "pageSize": page_size})
            f_last = pool.submit(get, dataset, {**params, "page": last_page, "pageSize": page_size})
            prev = list(f_prev.result().get("items", []))
            items = list(f_last.result().get("items", []))
        return (prev + items)[-page_size:]
    return list(get(dataset, {**params, "page": last_page, "pageSize": page_size}).get("items", []))


def get_paginated_latest(
    dataset: str,
    *,
    limit: int = 200,
    from_time: str | None = None,
    to_time: str | None = None,
    recent_hours: int = 12,
) -> dict[str, Any]:
    """Fetch the most recent slice of a paginated time-series dataset (`moms_aq`, `moms_traffic`).

    - With `from_time`/`to_time`: the newest `limit` rows inside that window.
    - Without: first asks only for the last `recent_hours` (one fast call, about 0.5 s on
      `moms_aq` instead of about 15 s for paging to the end of 246k rows). If that window is
      empty (historical datasets such as `moms_traffic`), it pages to the end of the dataset.

    Returns:
        {"total": rows matching the query (the recent window, or the whole dataset), "items", "source_dataset"}
    """
    page_size = max(1, min(limit, 200))

    if from_time or to_time:
        params = {"fromTime": from_time, "toTime": to_time}
        first = get(dataset, {**params, "page": 1, "pageSize": page_size})
        return {
            "total": first.get("total", len(first.get("items", []))),
            "items": _newest_rows(dataset, page_size, params, first),
            "source_dataset": dataset,
        }

    # Skip the recent-window probe for datasets already known to be historical for the next 30 minutes.
    now = time.monotonic()
    if now >= _HISTORICAL_EMPTY_UNTIL.get(dataset, 0.0):
        # Rounded to the hour so repeat questions hit the cache instead of a new URL every second.
        since_dt = (datetime.now(timezone.utc) - timedelta(hours=recent_hours)).replace(minute=0, second=0, microsecond=0)
        since = since_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        recent = get(dataset, {"fromTime": since, "page": 1, "pageSize": page_size})
        if int(recent.get("total", 0)) > 0:
            return {
                "total": recent.get("total"),
                "items": _newest_rows(dataset, page_size, {"fromTime": since}, recent),
                "source_dataset": dataset,
            }
        _HISTORICAL_EMPTY_UNTIL[dataset] = now + 1800

    # Nothing in the recent window: page to the end of the whole dataset.
    probe = get(dataset, {"page": 1, "pageSize": page_size})
    if int(probe.get("total", 0)) == 0:
        return {"total": 0, "items": [], "source_dataset": dataset}
    return {
        "total": int(probe["total"]),
        "items": _newest_rows(dataset, page_size, {}, probe),
        "source_dataset": dataset,
    }


def get_geo(entity_id: int) -> dict[str, Any] | None:
    """Fetch GeoJSON geometry for a Murska Sobota entity ID (sensor, counter, district)."""
    return get("moms_geo", {"id": entity_id})


# ---------- Convenience one-function-per-dataset wrappers ----------

def get_moms_air_quality(
    *,
    page: int | None = None,
    page_size: int = 100,
    from_time: str | None = None,
    to_time: str | None = None,
) -> dict[str, Any]:
    """Fetch Murska Sobota air quality measurements (`moms_aq`)."""
    if page is not None:
        return get("moms_aq", {"page": page, "pageSize": page_size, "fromTime": from_time, "toTime": to_time})
    return get_paginated_latest("moms_aq", limit=page_size, from_time=from_time, to_time=to_time)


def get_moms_traffic(
    *,
    page: int | None = None,
    page_size: int = 100,
    from_time: str | None = None,
    to_time: str | None = None,
) -> dict[str, Any]:
    """Fetch Murska Sobota traffic counts (`moms_traffic`)."""
    if page is not None:
        return get("moms_traffic", {"page": page, "pageSize": page_size, "fromTime": from_time, "toTime": to_time})
    return get_paginated_latest("moms_traffic", limit=page_size, from_time=from_time, to_time=to_time)


def get_moms_bikes() -> list[dict[str, Any]]:
    """Fetch Murska Sobota bike-hire docking stations (`moms_bikes`)."""
    return get("moms_bikes") or []


def get_moms_streets() -> list[dict[str, Any]]:
    """Fetch Murska Sobota streets (`moms_streets`)."""
    return get("moms_streets") or []


def get_moms_districts() -> list[dict[str, Any]]:
    """Fetch Murska Sobota city districts (`moms_districts`)."""
    return get("moms_districts") or []


def get_moms_settlements() -> list[dict[str, Any]]:
    """Fetch Murska Sobota settlements (`moms_settlements`)."""
    return get("moms_settlements") or []


def get_cluj_air_quality() -> list[dict[str, Any]]:
    """Fetch Cluj-Napoca PM10 air quality history (`cluj_aq`)."""
    return get("cluj_aq") or []


def get_cluj_bikes() -> list[dict[str, Any]]:
    """Fetch live ClujBike station availability (`cluj_bikes`)."""
    return get("cluj_bikes") or []


def dataset_status() -> dict[str, bool]:
    """Return which datasets have non-placeholder credentials configured in .env."""
    out: dict[str, bool] = {}
    for name, (ep_var, tok_var, _) in DATASETS.items():
        url = os.getenv(ep_var, "").strip()
        tok = os.getenv(tok_var, "").strip()
        out[name] = bool(url and tok and not tok.startswith("your-"))
    return out


def warm_cache_async() -> None:
    """Pre-warm commonly queried DS2 datasets in the background so first chat turns are instant."""
    global _WARM_STARTED
    if _WARM_STARTED:
        return
    _WARM_STARTED = True

    def _run() -> None:
        tasks = [
            lambda: get_paginated_latest("moms_aq", limit=150),
            lambda: get_paginated_latest("moms_traffic", limit=150),
            lambda: get("moms_bikes"),
            lambda: get("moms_districts"),
            lambda: get("moms_settlements"),
            lambda: get("moms_streets"),
            lambda: get("cluj_aq"),
            lambda: get("cluj_bikes"),
        ]
        with ThreadPoolExecutor(max_workers=6) as pool:
            futs = [pool.submit(fn) for fn in tasks]
            for f in futs:
                try:
                    f.result()
                except Exception:
                    pass

    threading.Thread(target=_run, daemon=True).start()
