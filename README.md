# A.I.M.S — Air In My Street

**Team 2 + 1** · DS2 Hackathon (4 December 2026)

A.I.M.S (**Air In My Street**) is a conversational AI assistant and interactive air hazard map built on top of the **DS2 Intersector Dataspace Toolkit (IDT)**. It turns raw, multi-schema pilot data from the **DS2 Connector** into plain, everyday answers for residents and city officers across **Murska Sobota (Slovenia)** and **Cluj-Napoca (Romania)**.

> **Pre-event disclosure:** Before hackathon kick-off (5:00 PM PHT / 10:00 AM CET), only the project skeleton (README, empty `.py` stubs, Docker/Helm placeholders, and team handoff docs) was created. All application logic, DS2 Connector integration, tools, Gemini agent, interactive maps, UI, and Docker/Helm packaging were built during the hackathon.

---

## Features

- **100% Live DS2 Connector Data (9 Datasets):** Connects exclusively to DS2 Connector Data Plane APIs with per-dataset JWT tokens, persistent HTTP pooling, pagination, and in-memory TTL caching.
  - **Slovenia (Green Deal — Murska Sobota):** Air quality measurements (`moms-air-qualkity-measurements`), traffic counts (`moms-traffic-count`), bike-hire docking stations (`bike-hire-docking-stations`), GeoJSON coordinates & polygons (`moms-geo`), city districts (`moms-city-districts`), settlements (`moms-settlements`), and streets (`moms-streets`).
  - **Romania (City Scape — Cluj-Napoca, Cross-Pilot Bonus):** PM10 air quality history (`cluj-airquality-history`) and live ClujBike stations (`clujbike-stations`).
- **7 Agent Tools (`tools.py`):**
  - `get_air_quality` — Summarizes pollutant levels (PM10, PM2.5, PM1, NO2, O3) against WHO 2021 and EU legal limits, with automatic point-in-polygon district matching.
  - `get_traffic` — Summarizes traffic counts, peak/quiet hours, and counter locations.
  - `find_bike_stations` — Normalizes Slovenian and Romanian bike-sharing schemas into one unified format.
  - `check_data_quality` — Audits datasets for null fields, stuck sensors, impossible values, and freshness.
  - `plan_clean_commute` — Combines air quality, traffic patterns, and bike stations to recommend when and how to commute.
  - `list_places` — Lists districts, settlements, streets, and ClujBike stations.
  - `compare_pilots` — Normalized side-by-side comparison of Murska Sobota and Cluj-Napoca.
- **Interactive Live Air Hazard Map (`app.py`):**
  - **Murska Sobota:** Angled street-level map (`OpenFreeMap Liberty`) with district hazard shading, yellow/orange/red PM10 heatmap, Google Maps style colored traffic roads from `MOMS_STREETS`, a **Know Your Air** citizen advisory panel, and a side-by-side **Chat** tab.
  - **Cluj-Napoca:** Always-visible ClujBike station labels with live free-bike counts, clickable right-side **Bike Station Details** panel, and side-by-side **Chat** tab.
- **Multilingual Cross-Pilot Bonus:** Fluent answers in **English, Slovenian (Slovenščina), Romanian (Română), and Greek (Ελληνικά)**, plus one-click live translation of the entire chat history when switching languages.
- **Resilient Gemini Backend (`agent.py`):** Uses `google-genai` (`client.chats.create` automatic function calling) with automatic `503` retry and multi-model fallback (`gemini-3.5-flash-lite` → `gemini-3.1-flash-lite` → `gemini-3.5-flash`).

---

## Project Layout

```text
connector.py        # DS2 Connector HTTP client (9 datasets, per-dataset tokens, TTL cache)
tools.py            # 7 agent tools, WHO/EU limits, schema normalization, 3D/hazard map layers
agent.py            # Gemini agent with automatic function calling, fallback chain & live translation
app.py              # Streamlit chat UI + interactive Live Air Hazard Map
docker/Dockerfile   # Linux amd64 container image (Python 3.12, port 8501, non-root, healthcheck)
helm/aims/          # DS2 CONT Helm chart (FluxCD HelmRelease wrapping ds2modulebase4)
DEMO_SCRIPT.md      # Timed <= 4-minute narration script for the submission video
HANDOFF.md          # Shared live coordination file for teammates and AI helpers
```

---

## Local Setup

1. **Install Python 3.11+** and clone the repo:
   ```bash
   git clone https://github.com/Lterckski/aims-ds2-agent.git
   cd aims-ds2-agent
   ```
2. **Create a virtual environment and install dependencies:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. **Configure `.env`** (never commit `.env`):
   ```bash
   cp .env.example .env             # Windows: copy .env.example .env
   ```
   Fill in `GEMINI_API_KEY` (from https://aistudio.google.com/apikey) and the 9 DS2 Connector per-dataset tokens from the DS2 Portal (**Local Catalog → Consumer → My Acquired Assets → Fetch Data**).
4. **Run the app:**
   ```bash
   streamlit run app.py
   ```
   Open http://localhost:8501.

---

## Docker & DS2 CONT Packaging (Marketplace Bonus)

```bash
# 1. Build Linux amd64 image (tagged, never latest)
docker buildx build --platform linux/amd64 -f docker/Dockerfile -t aims:0.1.0 --load .

# 2. Test locally
docker run --rm -p 8501:8501 --env-file .env aims:0.1.0

# 3. Export Marketplace upload artifacts (both git-ignored)
docker save -o aims.tar aims:0.1.0
cd helm/aims && zip -r ../../aims-chart.zip . && cd ../..
```
