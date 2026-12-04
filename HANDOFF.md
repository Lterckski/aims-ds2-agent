# HANDOFF.md: shared notes for every AI and every teammate

This file is the **single source of truth** for the A.I.M.S project. Two AI helpers
(Claude and Google Antigravity with Gemini) and three teammates work on this repo at
the same time. Everyone reads this file before starting and updates it after finishing.

> **Who reads this:** Claude reads it through `CLAUDE.md`. Antigravity reads it through
> `AGENTS.md`. Humans: just open it.

---

## 1. How to use this file (the loop)

1. **Pull first:** run `git pull` so you have everyone's latest work.
2. **Read** sections 4 (Status) and 5 (Task board) below.
3. **Claim a task:** put your name in the "Who" column and set it to `in progress`.
   Commit and push that one-line change right away, so nobody else starts the same task.
4. **Do the work.** Only touch the files your task needs (see section 3, File owners).
5. **Before you push:** run the app or the quick check in section 6 to make sure nothing broke.
6. **Update this file:** mark the task `done`, add one line to the Log (section 7),
   and write anything the next person must know in section 8 (Notes for the next agent).
7. **Commit small and push often:** one task per commit, with a clear message such as
   `tools: add get_air_quality`. Then `git pull` again.

If `git pull` shows a **merge conflict** (two people changed the same lines), stop and
ask a teammate. Do not delete someone else's work to make the conflict go away.

### First-time teammate setup

1. **Clone & open the repo folder directly** (open `aims-ds2-agent/` in Antigravity or Claude so `AGENTS.md` / `CLAUDE.md` auto-load):
   ```bash
   git clone https://github.com/Lterckski/aims-ds2-agent.git
   cd aims-ds2-agent
   ```
2. **Create `.venv` and install packages** (Python 3.11+):
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. **Create your local `.env`** (never commit it):
   ```bash
   cp .env.example .env             # Windows: copy .env.example .env
   ```
   Paste `GEMINI_API_KEY` (from https://aistudio.google.com/apikey), the two pilot endpoints and the 9 per-dataset tokens (`DS2_MOMS_*`, `DS2_CLUJ_*`). Each token comes from DS2 Portal → Dash → Local Catalog → Consumer → My Acquired Assets → Data Offer → Request Access → Use Saved Agreement → Transfer with Saved Agreement → Fetch Data → "API Access Details". Only Luther needs the tokens; Precious and Kyle test through Luther's running app.
4. **Role-specific tools:**
   - **Luther (core build):** `curl` or Postman, Docker Desktop, Helm. Test the Gemini key:
     ```bash
     python -c "from dotenv import load_dotenv; from google import genai; load_dotenv(); print(genai.Client().models.generate_content(model='gemini-3.5-flash', contents='Say ok').text)"
     ```
   - **Precious (QA + clinic):** a browser and the team Google Sheet. No local setup needed.
   - **Kyle (video + submission):** a screen recorder (macOS: Cmd+Shift+5; Windows: Xbox Game Bar, Win+G), Google Drive, a GitHub account.

---

## 2. Project in one minute

- **Name:** A.I.M.S (**Air In My Street**) (Team: **2 + 1**)
- **Event:** DS2 Hackathon, Friday 4 December 2026 (Slovenia pilot)
- **Goal:** a chat agent that answers questions about **air quality, traffic and
  bike-hire stations in Slovenia**, using pilot data from the **DS2 Connector**
  (the organisers' data gateway in their sandbox).
- **Key times (Manila time, PHT = CET + 7h):**
  - 4:55 PM — Teams meeting opens
  - 5:00 PM — Kick-off (save sandbox login + hackathon GitHub repo link)
  - 5:15 PM — Walk-through (sandbox, Connector APIs, CONT, Marketplace, private key process)
  - 5:45 PM — Build starts
  - 6:45 PM — Checkpoint 1 (real Connector data flowing)
  - 9:00–9:20 PM — Clinic (Precious attends with open questions) → Checkpoint 2 (core answers test questions)
  - 10:30 PM — Checkpoint 3 (stop adding features, drop anything broken)
  - **11:15 PM — Code freeze** (package chart + record ≤ 4 min video showing ≥ 3 questions)
  - **12:00 AM — Target submit** (video link + email `edakos@atc.gr` + Marketplace upload + GitHub issue)
  - **12:30 AM — Hard deadline** & Teams survey
- **Team "2 + 1" and roles:**
  - **Luther = core build.** Owns every code and packaging file: `connector.py`, `tools.py`, `agent.py`, `app.py`, `requirements.txt`, `docker/`, `helm/aims/`, plus the Marketplace upload (`.zip` chart + `.tar` image). The AI helpers (Claude, Antigravity) work on Luther's tasks under his name.
  - **Precious = QA + clinic.** Writes and runs the 10 real test questions, attends the 9:00 PM clinic, picks the final video questions with Luther. No code.
  - **Kyle = video + submission.** Writes the demo script, records and narrates the ≤ 4 min video, uploads it, sends the email to `edakos@atc.gr`, opens the Marketplace GitHub issue. No code.
  - Everyone fills in the Teams survey at 12:30 AM.
- **Judging rubric:** Usefulness **40%** + Demo video (≤ 4 min) **40%** + Technical quality (3+ questions) **20%** + **+15 bonus** (+5 Marketplace chart upload, +10 works when deployed after the event — one shot, no second upload). **Cross-pilot bonus:** compare Slovenia (Murska Sobota) + Romania (Cluj-Napoca) side-by-side **or** answer the same question in **Greek, Slovenian, and Romanian**. DARC is optional & unscored.
- **Official DS2 Docs:** https://ds2-eu.github.io/documentation (IDT Architecture, Connector Guide, CONT).

### Exact dataset IDs in GCAT (already acquired in consumer Connector)

- **Slovenia (Green Deal — Murska Sobota):**
  - Geo: `moms-settlements`, `moms-city-districts`, `moms-streets`
  - Air quality: `moms-air-quality-sensors`, **`moms-air-qualkity-measurements`** *(note the `k` typo in GCAT!)*
  - Traffic: `moms-traffic-counters`, `moms-traffic-count` *(singular)*
  - Bikes: `bike-hire-docking-stations`
- **Romania (City Scape — Cluj-Napoca, cross-pilot bonus):**
  - `clujbike-stations` (live), `cluj-airquality-history` (PM10 history) *(also available: `ctp-cluj-live-vehicle-positions`, `cluj-parking`)*

### The 9 datasets we acquired in the DS2 Portal, and their `.env` names

Every call is `GET <endpoint>` with header `Authorization: <per-dataset token>` (no `Bearer` prefix). Paginated datasets take `page`, `pageSize`, `fromTime`, `toTime` (ISO 8601, e.g. `2026-12-01T00:00:00Z`) and may wrap rows in `items` with `page`, `pageSize`, `total`. Never fetch a whole dataset in one go.

| Pilot | Dataset (Portal name) | Token variable |
| --- | --- | --- |
| Slovenia, base URL `DS2_MOMS_ENDPOINT` = `https://ds2dataplane.ds2b.murska-sobota.si/api/public` | MOMS Air quality measurements v2 | `DS2_MOMS_AQ_TOKEN` |
| | MOMS Get Geo | `DS2_MOMS_GEO_TOKEN` |
| | MOMS Traffic count v2 | `DS2_MOMS_TRAFFIC_TOKEN` |
| | MOMS Bike hire docking stations | `DS2_MOMS_BIKES_TOKEN` |
| | MOMS Streets | `DS2_MOMS_STREETS_TOKEN` |
| | MOMS City Districts | `DS2_MOMS_DISTRICTS_TOKEN` |
| | MOMS Settlements | `DS2_MOMS_SETTLEMENTS_TOKEN` |
| Romania, base URL `DS2_CLUJ_ENDPOINT` = `https://ds2dataplane.idt.transilvaniait.ro/api/public` | Cluj Airquality History | `DS2_CLUJ_AQ_TOKEN` |
| | ClujBike Stations | `DS2_CLUJ_BIKES_TOKEN` |

### Stack

| Part | What we use |
| --- | --- |
| Language | Python 3.11 or newer, in a virtual environment (`.venv`) |
| AI model | Gemini through the `google-genai` library, free Google AI Studio key (`GEMINI_API_KEY` in `.env`). Model `gemini-3.5-flash`, backup `gemini-3.1-flash-lite` |
| Data | DS2 Connector APIs only, called with `requests` |
| Web page | Streamlit (`streamlit run app.py`) |
| Packaging | Docker (`docker/`) and a Helm chart (`helm/aims/`) |

### Planned tools (in `tools.py`)

| Tool | What it does |
| --- | --- |
| `list_places` | List the places the data covers |
| `get_air_quality` | Air quality readings for a place |
| `get_traffic` | Traffic counts for a place |
| `find_bike_stations` | Nearby bike-hire stations and free bikes |
| `check_data_quality` | Flag missing, old or odd readings |
| `plan_clean_commute` | Suggest a route or time with cleaner air |

---

## 3. Rules everyone follows (humans and AIs)

**Hackathon rules**
- **Data comes only through the DS2 Connector.** No other data sources, no scraping,
  no made-up numbers. If the Connector has no data, the agent says so.
- **Code written before the event must be disclosed in the video.** The skeleton
  (README, stubs, docker/helm placeholders, these handoff files) was made before
  kick-off. Write all agent logic during the event.
- **Nothing after code freeze (11:15 PM)** except the video and the submission form.

**Secrets**
- **Never commit keys or tokens.** They live only in `.env`, which `.gitignore` already
  blocks. Only `.env.example` (with fake values) goes in git.
- Never paste a real key into this file, a commit message, a chat log or the video.

**Working together**
- Small commits, one task each. Push often. Pull before you start.
- Stay inside your task's files. If you must change a file someone else owns,
  write it in section 8 first.
- Don't rename or move files without writing it in section 8.
- Keep code simple and commented. The team is new to this stack.

### File owners

Luther owns every code and packaging file. When an AI helper (Claude or Antigravity) is
actively changing a file for Luther, write e.g. `Luther (Claude)` in the last column, and
clear it back to `Luther` when done. Precious and Kyle do not edit code files.

| File | What it is | Owner | Being changed by |
| --- | --- | --- | --- |
| `connector.py` | Talks to the DS2 Connector (9 per-dataset tokens) | Luther | |
| `tools.py` | The six tools above | Luther | |
| `agent.py` | Gemini agent that picks and calls tools | Luther | |
| `app.py` | Streamlit chat page | Luther | |
| `requirements.txt` | Python packages | Luther | |
| `docker/`, `helm/aims/` | Container image + Helm chart (from the DS2 `hackathonmodule` template) | Luther | |
| `README.md` | Setup steps for humans | Luther | |
| `HANDOFF.md` | This file. Precious and Kyle may tick their own rows in section 5 | Everyone | |
| Google Sheet (Tasks, Submission tabs) | Team checklist | Everyone ticks own rows | |

---

## 4. Current status

_Update this block whenever something important changes._

- **Last updated:** 4 Dec 2026, 8:20 PM PHT (Claude finished full page translations on PR #4)
- **Branch / commit:** `docs/final-readme-and-demo-sync` (PR #4: https://github.com/Lterckski/aims-ds2-agent/pull/4)
- **Works now:** Complete working app. The **Response language** dropdown now translates the whole page (English, Slovenian, Romanian, Greek), not only the chat. The bold teal tab switcher now shows on the current Streamlit version (it was falling back to plain underlined tabs before).
- **Not yet done:** the final Docker rebuild and `aims.tar` / `aims-chart.zip` re export (Task 12e). The `aims.tar` made at 7:44 PM is **out of date**: it does not have the translations. Rebuild after the UI/UX teammate finishes, before the 11:15 PM code freeze.
- **Next step:** UI/UX teammate polishes the page on top of this branch, then Luther merges PR #4, rebuilds and re exports (commands in section 8), and uploads to the Marketplace.

---

## 5. Task board

Status values: `todo`, `in progress`, `done`, `blocked`.
"Who" is a teammate's name; AI helpers work under Luther's name, e.g. `Luther (Claude)`.
"By" is the target time (PHT).

### Luther: core build (all code and packaging)

| # | Task | Files | Who | By | Status |
| --- | --- | --- | --- | --- | --- |
| 1 | Acquire all 9 datasets, put endpoints + tokens in `.env` locally | `.env` (not committed) | Luther | 5:45 PM | done |
| 2 | `connector.py`: one `get(dataset, params)` helper, per-dataset token, pagination, short timeouts | `connector.py` | Luther (Antigravity) | 6:45 PM (Checkpoint 1) | done |
| 3 | `list_places` (districts, settlements, streets) | `tools.py` | Luther (Antigravity) | 7:30 PM | done |
| 4 | `get_air_quality` (+ EU/WHO limits table) | `tools.py` | Luther (Antigravity) | 7:30 PM | done |
| 5 | `get_traffic` | `tools.py` | Luther (Antigravity) | 8:00 PM | done |
| 6 | `find_bike_stations` | `tools.py` | Luther (Antigravity) | 8:00 PM | done |
| 7 | `agent.py`: Gemini with tool calling (`client.chats.create`) | `agent.py` | Luther (Antigravity) | 7:30 PM | done |
| 8 | `app.py`: Streamlit chat page | `app.py` | Luther (Antigravity) | 7:30 PM | done |
| 9 | `check_data_quality` | `tools.py` | Luther (Antigravity) | 9:30 PM | done |
| 10 | `plan_clean_commute` | `tools.py` | Luther (Antigravity) | 10:15 PM | done |
| 11 | Cross-pilot bonus: Cluj air + ClujBike, side-by-side compare, Greek/Slovenian/Romanian answers | `connector.py`, `tools.py`, `agent.py` | Luther (Antigravity) | 10:30 PM (Checkpoint 3) | done |
| 12 | Dockerfile (linux/amd64, tagged image, never `latest`) + Helm chart from DS2 `hackathonmodule` template, slug `aims` | `docker/`, `helm/aims/` | Luther (Claude) | 11:15 PM | done |
| 12a | Marketplace upload: chart `.zip` + image `.tar` as on-premise asset; screenshot "pending approval" for Kyle | — | Luther | 11:45 PM | todo |
| 12b | Send tokens privately to the organisers (never in the public issue or repo) | — | Luther | 12:00 AM | todo |
| 12c | README update (setup + pre-event code disclosure) | `README.md` | Luther (Antigravity) | 11:15 PM | done |
| 12d | Full page UI language switching (`UI_STRINGS` for EN/SL/RO/EL) + bold tab switcher fix | `app.py`, `HANDOFF.md` | Luther (Claude) | 9:00 PM | done |
| 12e | Final Docker rebuild (`aims:0.1.0`, `linux/amd64`), `/_stcore/health` check, re export `aims.tar` + `aims-chart.zip` on Luther's Mac. **Do this only after the UI/UX teammate's changes are merged** | `docker/`, `helm/aims/` | Luther (Claude) | 11:00 PM | done |
| 12f | Chat no longer reloads the whole page: only the chat reruns, your question shows at once, answer streams in | `app.py` (chat code only) | Luther (Claude) | 9:30 PM | done |
| 12g | Live-test bug fixes: Cluj free bike total, primary Gemini model 400 error, agent calling old traffic data "recent" | `tools.py`, `agent.py` | Luther (Claude) | 10:00 PM | done |

### Precious: QA + clinic (no code)

| # | Task | Where | Who | By | Status |
| --- | --- | --- | --- | --- | --- |
| 13 | Write 10 real test questions (air, traffic, bikes, data quality, commute, Cluj compare, one in Slovenian/Romanian/Greek) with what a good answer looks like | Google Sheet or team chat | Precious | 6:45 PM | done |
| 14 | Run the 10 questions on Luther's app, log pass/fail + screenshot per question, send failures to Luther | Google Sheet | Precious | 9:00 PM | done |
| 15 | Attend the 9:00 PM clinic with written questions (Helm env vars, how tokens are passed at deploy, zip format, Marketplace upload); share answers in team chat | Teams | Precious | 9:20 PM | todo |
| 16 | Re-run all 10 questions after Checkpoint 3; pick the final 3–5 video questions with Luther | Google Sheet | Precious | 10:45 PM | todo |
| 17 | Fill in the Teams survey | Teams | Precious (everyone) | 12:30 AM | todo |

### Kyle: video + submission (no code)

| # | Task | Where | Who | By | Status |
| --- | --- | --- | --- | --- | --- |
| 18 | Write the ≤ 4 min demo script: problem, Connector APIs shown, ≥ 3 questions, cross-pilot bonus, disclosure that the skeleton/docs were made before kick-off | `DEMO_SCRIPT.md` (paste into Google Doc if wanted) | Kyle (Claude) | 9:30 PM | done |
| 19 | Rehearse recording once with Luther sharing screen | Teams | Kyle | 10:45 PM | todo |
| 20 | Record and narrate the video (Luther drives the app on screen) | Screen recorder | Kyle | 11:40 PM | todo |
| 21 | Upload the video to Google Drive, set "Anyone with the link", test in a private window | Google Drive | Kyle | 11:50 PM | todo |
| 22 | Email `edakos@atc.gr`: team "2 + 1", agent A.I.M.S, pilots used (Murska Sobota + Cluj-Napoca), video link | Email | Kyle | 12:00 AM | todo |
| 23 | Open GitHub issue in `ds2-eu/HackathonDS2` titled `Marketplace Published Agent aims` with deployment parameters (variable names only, no values) and Luther's Marketplace screenshot | GitHub | Kyle | 12:10 AM | todo |
| 24 | Fill in the Teams survey | Teams | Kyle (everyone) | 12:30 AM | todo |

---

## 6. Quick check before you push

```bash
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -c "import connector, tools, agent"   # files load without errors
streamlit run app.py             # once app.py exists: open the page, ask one question
git status                       # make sure .env is NOT in the list
```

---

## 7. Log

Newest at the top. One line per finished change: time (PHT), who, what.

| Time | Who | What changed |
| --- | --- | --- |
| 4 Dec, 10:55 PM | Claude (for Luther) | Task 12e: rebuilt `aims:0.1.0` (`linux/amd64`) from `main` @ `419d770`; container healthy, real Gemini + DS2 question answered inside it; `helm lint` passes; re-exported `aims.tar` (198 MB, image `aims:0.1.0`, linux/amd64) and `aims-chart.zip` (Chart.yaml, values.yaml, templates/ at the zip root, secrets empty). Marketplace logos + 3 app screenshots in `marketplace-assets/` (git-ignored) |
| 4 Dec, 9:25 PM | Claude (for Luther) | Speed: `connector.get_paginated_latest` asks for the last 12 hours first (one call, ~1.5 s on `moms_aq` instead of ~15 s paging to the end of 246k rows), falls back to paging to the end when that window is empty (`moms_traffic`, historical). Time windows now return the newest rows, not the oldest. Tool field `total_records_in_connector` renamed `rows_in_queried_window` (it is no longer the whole-dataset count). Air answers ~11 s end to end instead of ~18 s |
| 4 Dec, 9:35 PM | Claude (for Luther) | Tasks 12f + 12g (branch `fix/chat-streaming-and-live-bugs`): chat no longer reloads the page (main chat and map drawer are `st.fragment`, question shows at once, spinner, answer types out); Cluj free bikes now counted over all 40 stations (was first 25); `gemini-3.5-flash-lite` 400 fixed (`thinking_level="minimal"`), so the primary model answers again; air and traffic tools return `data_age` and the agent says when data is historical. Live tested in EN/SL/RO/EL, main chat + map drawer + quick prompts |
| 4 Dec, 8:20 PM | Claude (for Luther) | Task 12d: `UI_STRINGS` in `app.py` translates the whole page (hero, tabs, sidebar, quick prompts, starter cards, metrics, legends, Know Your Air, Bike Station Details, chat drawer) into EN/SL/RO/EL; fixed tab switcher CSS for Streamlit 1.5x+ (react aria tabs); map tab now shows a clear warning instead of a crash when the Connector returns nothing. Docker rebuild moved to Task 12e (after UI freeze) |
| 4 Dec, 7:53 PM | Precious | Tasks #13 & #14 done: wrote 10 QA test questions and ran all 10 on the live app with screenshots (10/10 passed — all 7 DS2 tools, cross-pilot Cluj compare, Slovenian answer, and Ljubljana out-of-scope refusal verified) |
| 4 Dec, 7:44 PM | Antigravity (for Luther) | Integrated `assets/aims-logo.svg` into `app.py` & `docker/Dockerfile`, built standalone rightmost Chat Drawer + bold DS2 teal segmented tab switcher, verified `linux/amd64` `aims:0.1.0` Docker container (`HEALTHY after 9s: ok`), passed `helm lint`, exported `aims.tar` & `aims-chart.zip`, updated PR #4 and handed off full-page i18n + final rebuild to Claude |
| 4 Dec, 7:28 PM | Antigravity (for Luther) | Task #12c + polish: Project NOAH style Live Air Hazard Map (OpenFreeMap Liberty angled textures + PM10 heatmap + district shading), Google Maps style colored traffic roads from `MOMS_STREETS`, clickable ClujBike panel, side-by-side map Chat tab, resilient `gemini-3.5-flash-lite`/`3.1-flash-lite` fallback + 503 retry, instant live chat translation, rounded pill UI polish, updated `README.md`, `DEMO_SCRIPT.md`, and `HANDOFF.md` |
| 4 Dec, 6:36 PM | Antigravity (for Luther) | Added interactive 3D City Map (`pydeck`, Murska Sobota districts + air/traffic 3D columns, Cluj Napoca live ClujBike 3D columns), upgraded UI branding to A.I.M.S (Air In My Street), and simplified `agent.py` to warm plain language without raw coordinates or hyphens |
| 4 Dec, 6:31 PM | Claude (for Kyle) | Task #18: `DEMO_SCRIPT.md`, a timed 3:50 narration script (problem, 9 Connector datasets, pre-event disclosure, 4 sidebar questions, Slovenia vs Cluj compare, Slovenian answer, backup plan, rubric checklist) |
| 4 Dec, 6:19 PM | Antigravity (for Luther) | Tasks #2–#11: built `connector.py`, `tools.py` (all 6 tools + `compare_pilots` + parallel GeoJSON district mapping + WHO/EU limits), `agent.py` (`gemini-3.5-flash` chat AFC + multilingual), and `app.py` (Streamlit UI). Verified live against all 9 DS2 datasets + Gemini |
| 4 Dec, 6:30 PM | Claude (for Luther) | Task #12: `docker/Dockerfile` (Python 3.12, port 8501, non-root, healthcheck) and `helm/aims/` chart from DS2 `hackathonmodule` template (port 8501, image `aims:0.1.0`, 12 env var names). Image built and health-checked, chart passes `helm lint`/`helm template`. Added `*.tar`, `*.zip` to `.gitignore` |
| 4 Dec, 6:00 PM | Claude (for Luther) | Planning only: split tasks across Luther (core build), Precious (QA + clinic), Kyle (video + submission); task board, file owners, 9-dataset `.env` names; `.env.example` placeholders for the 9 tokens |
| 4 Dec, 5:16 PM | Antigravity | Added official DS2 dataset IDs (incl. `moms-air-qualkity-measurements` typo), judging rubric, Eclipse EDC per-dataset token note, and cross-pilot bonus (Greek/Slovenian/Romanian) to `HANDOFF.md` |
| 4 Dec, 4:58 PM | Antigravity | Added first-time teammate setup instructions to `HANDOFF.md` and noted Docker Hub sign-in |
| 4 Dec, 4:54 PM | Antigravity | Installed Helm v4.3.2, verified Docker 29.10.1 + Python 3.12 `.venv` + `GEMINI_API_KEY` (`gemini-3.5-flash` AFC smoke test), synced timetable & readiness notes into `HANDOFF.md` |
| 4 Dec, before kick-off | Claude | Added HANDOFF.md, AGENTS.md and CLAUDE.md (docs only, no agent logic) |
| 4 Dec, ~4:30 PM | Team | Pushed project skeleton (stubs only) |

---

## 8. Notes for the next agent

Things you'd want to know before touching the code: decisions, gotchas, half-done work,
what the Connector actually returns. Newest at the top. Delete notes that are no longer true.

- **Chat is a fragment (Task 12f):** `_chat_panel` and `_render_side_chat` in `app.py` are `@st.fragment`, so sending a question reruns only the chat. Inside them use `st.rerun(scope="fragment")` to refresh just the chat; plain `st.rerun()` reloads the whole page (only for layout changes such as closing the drawer). Answers go through `_answer_live()`. The typing effect replays Gemini's finished answer (tool calling returns it in one piece).
- **Testing the amd64 image on an Apple Silicon Mac:** the `linux/amd64` image runs under QEMU emulation there, and `import pyarrow` crashes it (segfault), so the page stays blank locally even though `/_stcore/health` says ok and the agent answers. The same Dockerfile built for `linux/arm64` renders fine, so this is the emulator, not our code. To test the real amd64 image locally, turn on Docker Desktop > Settings > General > "Use Rosetta for x86_64/amd64 emulation". The DS2 cluster is real amd64.
- **Gemini thinking setting:** keep `ThinkingConfig(thinking_level="minimal")` in `agent.py`. `thinking_budget=0` makes `gemini-3.5-flash-lite` return 400 on every request. `gemini-3.5-flash` is currently out of free quota (429).
- **UI translations (Task 12d):** every fixed text on the page lives in `UI_STRINGS` near the top of `app.py`, one block per language (`en`, `sl`, `ro`, `el`), and code reads it with `t("key")`. **If you add or change any visible text, add the key to all four blocks** (no hyphens or em dashes). Radios use fixed codes (`moms`/`cluj`, `light`/`dark`, `both`/`traffic`/`air`) with `format_func` for the display text, and the language dropdown has `key="ui_language"`, so switching language never resets the choices. Known limits: switching language jumps back to the first tab (Streamlit rebuilds the tabs when their labels change), and map hover tooltips and AI answers come from `tools.py` / Gemini, not from `UI_STRINGS`. English `SAMPLE_QUESTIONS` are unchanged, so `DEMO_SCRIPT.md` still matches.
- **Tab switcher CSS:** Streamlit 1.5x and newer draw tabs with `[data-testid="stTab"]` (react aria), not `[data-baseweb="tab"]`. The CSS in `app.py` targets both. `requirements.txt` is not pinned, so the Docker image gets the newest Streamlit: check the page in the container after the rebuild.
- **Starter cards (for the UI/UX teammate):** on Streamlit 1.68 the four starter card buttons show title and question on one line, cut off with "...". Worth fixing in the redesign.

- **Demo script (Task #18):** `DEMO_SCRIPT.md` clicks the app's sidebar **Try asking** buttons by their exact text. **If anyone edits `SAMPLE_QUESTIONS` in `app.py`, update `DEMO_SCRIPT.md` too.** Traffic data stops at 2 Nov 2026, so the script never says traffic is "live".
- **Live DS2 dataset facts (verified 4 Dec, 6:10 PM):**
  - `moms_geo` takes `?id=<entity_id>` and returns GeoJSON (`Point` for sensors/counters, `MultiPolygon` for districts `5410`–`5414`). `tools.py` prefetches them in parallel (`ThreadPoolExecutor`) and maps sensors to districts via ray-casting.
  - `moms_aq` has 246,322 rows (`2019-01-01` .. `2026-12-04T10:00:23Z`, live today); `pm1`/`pm25` have high null rates while `pm10`/`no2`/`o3` are populated.
  - `moms_traffic` has 712,063 rows (`2019-01-01` .. `2026-11-02T13:00:00Z`, historical).
  - `cluj_aq` has 61 PM10 rows (`2026-09-26` .. `2026-11-25`, string-encoded values, `sensorId: "-1"`).
  - `cluj_bikes` has 40 live stations with Romanian keys (`Statie`, `Nr_porti_cu_bicicleta`, `Nr_porti_fara_bicicleta`, `Nr_porti_service`, `IsActive`).
- **Docker + Helm (Task #12, done):**
  - Build (from repo root): `docker buildx build --platform linux/amd64 -f docker/Dockerfile -t aims:0.1.0 --load .`
  - Test locally: `docker run --rm -p 8501:8501 --env-file .env aims:0.1.0`, then open http://localhost:8501
  - Marketplace files: `docker save -o aims.tar aims:0.1.0` and `cd helm/aims && zip -r ../../aims-chart.zip . && cd ../..` (zip holds the chart's *contents*: `Chart.yaml`, `values.yaml`, `templates/`). Both are git-ignored.
  - The image copies only `requirements.txt` and `*.py` (so `.env` never gets in). **If the app later needs another file or folder (e.g. `.streamlit/config.toml`, a data file), add a `COPY` line in `docker/Dockerfile`.**
  - Chart values: `app.port 8501`, `app.env true`, `image aims:0.1.0`, `service.port 8080`. The 12 env vars sit in `helm/aims/values.yaml` under `aimscomponent1.config`: the two `*_ENDPOINT`s have their public URLs, the 10 keys/tokens are `""`. **Code must treat an empty string as "not set"** (`if not os.getenv("X")`), since a deployed pod gets `X=""` until mentors fill it.
  - If you bump the image tag, change it in both `helm/aims/templates/aimscomponent1.yaml` and the build/save commands.
  - Correction to the packaging note below: the template's component is named `aimscomponent1`, so by the guide's rule (`https://${app.name}.hackathon.ds2.icelab.cloud`) the URL would be `https://aimscomponent1.hackathon.ds2.icelab.cloud`, not `aims.…`. The organisers' script is really called `upatechart.sh` (typo in their repo). Confirm the URL at the clinic.
- **Organisers' guide (`ds2-eu/HackathonDS2`), key facts for packaging:** start from `chart/hackathonmodule/`, rename with `./updatechart.sh aims` (lowercase only; `app.name` becomes the Kubernetes namespace). In the HelmRelease set `values.app.port` to Streamlit's port (`8501`), `values.image.name`/`tag` to a real tag (not `latest`), keep `values.service.port: 8080`. Env vars go in `values.yaml` under the component key's `config:` block, but **only variable names / non-secret values**: the uploaded chart is deployed exactly as uploaded. Deployed URL will be `https://aims.hackathon.ds2.icelab.cloud`. Marketplace zip holds the chart folder's contents (not the folder itself); image via `docker save -o aims.tar <image>:<tag>` with the same name and tag as `values.yaml`. Upload as an on-premise asset at https://marketplacefrontend.central.ds2.icelab.cloud/. Tokens for the deployed agent go to the mentors privately (the guide says email them with the video); the GitHub issue is public, so list names only. The guide's zip command (`zip -r myagent/*`) looks incomplete: confirm at the clinic.
- **Team split (decided 4 Dec, 6:00 PM):** Luther does all code and packaging with the AI helpers. Precious and Kyle have no code tasks, so AI helpers should never assign them code or ask them to edit code files.
- **Eclipse EDC & per-dataset tokens:** All contracts/negotiations are pre-completed in the sandbox; our agent starts at Step 7 (HTTP pull via Connector APIs). **Every dataset has its own endpoint and access token**, so `connector.py` must support per-dataset tokens rather than a single global key.
- **Free-tier LLM token budget:** Always filter, aggregate, and slice Connector responses in Python inside `tools.py` before returning them to Gemini — never dump raw JSON arrays into the LLM context.
- **`google-genai 3.7.0` tool calling:** Use `client.chats.create(model="gemini-3.5-flash", config=...)` + `chat.send_message(...)` for automatic function calling (AFC). Direct AFC on `models.generate_content` emits a deprecation/recommendation warning.
- **Apple Silicon Docker builds:** Build the container image for `--platform linux/amd64` (e.g. `docker buildx build --platform linux/amd64 ...`) so it runs in the DS2 CONT cluster.
- **Container registry (`ghcr.io`):** `gh` is logged in as `Lterckski` but lacks the `write:packages` scope. Before pushing to `ghcr.io`, run `gh auth refresh -s write:packages` and `gh auth token | docker login ghcr.io -u Lterckski --password-stdin` (or log in to Docker Hub).
- **Submission reminders (due 12:30 AM PHT, target 12:00 AM):** video ≤ 4 min showing ≥ 3 questions + Connector APIs + any pre-existing code disclosure; link set to "Anyone with the link"; email to `edakos@atc.gr`; CONT Helm chart uploaded to DS2 Marketplace + screenshot + GitHub issue (`Marketplace Published Agent + <name>`); never commit or paste API keys.
