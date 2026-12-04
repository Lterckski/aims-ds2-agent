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
   Paste `GEMINI_API_KEY` (from https://aistudio.google.com/apikey) and, once shared at kick-off, `DS2_CONNECTOR_URL` and `DS2_CONNECTOR_API_KEY`.
4. **Role-specific tools:**
   - **P1 (Data):** `curl` (built-in) or Postman.
   - **P2 (Agent):** Test your Gemini key:
     ```bash
     python -c "from dotenv import load_dotenv; from google import genai; load_dotenv(); print(genai.Client().models.generate_content(model='gemini-3.5-flash', contents='Say ok').text)"
     ```
   - **P3 (Packaging):** Install Docker Desktop and Helm (`brew install helm` on macOS), verify `docker --version && helm version`, and sign in to Docker Hub (or `ghcr.io`).

---

## 2. Project in one minute

- **Name:** A.I.M.S (Team: **2 + 1**)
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
  - 9:00–9:20 PM — Clinic (P3 attends with open questions) → Checkpoint 2 (core answers test questions)
  - 10:30 PM — Checkpoint 3 (stop adding features, drop anything broken)
  - **11:15 PM — Code freeze** (package chart + record ≤ 4 min video showing ≥ 3 questions)
  - **12:00 AM — Target submit** (video link + email `edakos@atc.gr` + Marketplace upload + GitHub issue)
  - **12:30 AM — Hard deadline** & Teams survey
- **Roles:** P1 = Data & Connector (`connector.py`), P2 = Agent & Gemini (`agent.py`, `app.py`), P3 = Packaging, testing & video (`docker/`, `helm/aims/`, `README.md`).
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

Write a name next to a file when a person or AI is actively changing it. Clear it when done.

| File | What it is | Being changed by |
| --- | --- | --- |
| `connector.py` | Talks to the DS2 Connector | |
| `tools.py` | The six tools above | |
| `agent.py` | Gemini agent that picks and calls tools | |
| `app.py` | Streamlit chat page | |
| `requirements.txt` | Python packages | |
| `docker/`, `helm/aims/` | Packaging | |
| `README.md` | Setup steps for humans | |

---

## 4. Current status

_Update this block whenever something important changes._

- **Last updated:** 4 Dec 2026, 4:54 PM PHT (pre-kickoff)
- **Branch / commit:** `main` (`14f5717`, clean working tree before this doc update)
- **Works now:** skeleton only (no agent logic written before kick-off). Local toolchain verified:
  - Python `3.12.16` in `.venv` (`google-genai 3.7.0`, `streamlit 1.68.0`, `requests 2.34.2`, `python-dotenv 1.2.4`)
  - `GEMINI_API_KEY` in `.env` tested live with `gemini-3.5-flash` + automatic function calling (passed)
  - Docker Desktop `29.10.1` running (signed in to Docker Hub); Helm `v4.3.2` installed
  - GitHub CLI (`gh`) authenticated as `Lterckski`
- **Waiting on:**
  - DS2 Connector URL, API key, and sandbox login (shared at 5:00 PM kick-off)
  - DS2 CONT example chart & Marketplace upload steps (5:15 PM walk-through)
- **Next step:** at 5:00 PM kick-off, fill in `DS2_CONNECTOR_URL` / `DS2_CONNECTOR_API_KEY` in `.env`, then start Task #2 (`connector.py`) and Task #7/#8 (`agent.py` + `app.py` skeleton).

---

## 5. Task board

Status values: `todo`, `in progress`, `done`, `blocked`.
"Who" is a teammate's name or `Claude` / `Antigravity`.

| # | Task | Files | Who | Status |
| --- | --- | --- | --- | --- |
| 1 | Get Connector details, fill in `.env` locally | `.env` (not committed) | | todo |
| 2 | `connector.py`: one working call to the DS2 Connector | `connector.py` | | todo |
| 3 | `list_places` | `tools.py` | | todo |
| 4 | `get_air_quality` | `tools.py` | | todo |
| 5 | `get_traffic` | `tools.py` | | todo |
| 6 | `find_bike_stations` | `tools.py` | | todo |
| 7 | `agent.py`: Gemini with tool calling | `agent.py` | | todo |
| 8 | `app.py`: Streamlit chat page | `app.py` | | todo |
| 9 | `check_data_quality` | `tools.py` | | todo |
| 10 | `plan_clean_commute` | `tools.py` | | todo |
| 11 | Dockerfile and Helm chart | `docker/`, `helm/aims/` | | todo |
| 12 | README update, demo video, submission | `README.md` | | todo |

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
| 4 Dec, 5:16 PM | Antigravity | Added official DS2 dataset IDs (incl. `moms-air-qualkity-measurements` typo), judging rubric, Eclipse EDC per-dataset token note, and cross-pilot bonus (Greek/Slovenian/Romanian) to `HANDOFF.md` |
| 4 Dec, 4:58 PM | Antigravity | Added first-time teammate setup instructions to `HANDOFF.md` and noted Docker Hub sign-in |
| 4 Dec, 4:54 PM | Antigravity | Installed Helm v4.3.2, verified Docker 29.10.1 + Python 3.12 `.venv` + `GEMINI_API_KEY` (`gemini-3.5-flash` AFC smoke test), synced timetable & readiness notes into `HANDOFF.md` |
| 4 Dec, before kick-off | Claude | Added HANDOFF.md, AGENTS.md and CLAUDE.md (docs only, no agent logic) |
| 4 Dec, ~4:30 PM | Team | Pushed project skeleton (stubs only) |

---

## 8. Notes for the next agent

Things you'd want to know before touching the code: decisions, gotchas, half-done work,
what the Connector actually returns. Newest at the top. Delete notes that are no longer true.

- **Eclipse EDC & per-dataset tokens:** All contracts/negotiations are pre-completed in the sandbox; our agent starts at Step 7 (HTTP pull via Connector APIs). **Every dataset has its own endpoint and access token**, so `connector.py` must support per-dataset tokens rather than a single global key.
- **Free-tier LLM token budget:** Always filter, aggregate, and slice Connector responses in Python inside `tools.py` before returning them to Gemini — never dump raw JSON arrays into the LLM context.
- **`google-genai 3.7.0` tool calling:** Use `client.chats.create(model="gemini-3.5-flash", config=...)` + `chat.send_message(...)` for automatic function calling (AFC). Direct AFC on `models.generate_content` emits a deprecation/recommendation warning.
- **Apple Silicon Docker builds:** Build the container image for `--platform linux/amd64` (e.g. `docker buildx build --platform linux/amd64 ...`) so it runs in the DS2 CONT cluster.
- **Container registry (`ghcr.io`):** `gh` is logged in as `Lterckski` but lacks the `write:packages` scope. Before pushing to `ghcr.io`, run `gh auth refresh -s write:packages` and `gh auth token | docker login ghcr.io -u Lterckski --password-stdin` (or log in to Docker Hub).
- **Submission reminders (due 12:30 AM PHT, target 12:00 AM):** video ≤ 4 min showing ≥ 3 questions + Connector APIs + any pre-existing code disclosure; link set to "Anyone with the link"; email to `edakos@atc.gr`; CONT Helm chart uploaded to DS2 Marketplace + screenshot + GitHub issue (`Marketplace Published Agent + <name>`); never commit or paste API keys.
