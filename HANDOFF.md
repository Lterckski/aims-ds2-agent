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

---

## 2. Project in one minute

- **Name:** A.I.M.S
- **Event:** DS2 Hackathon, Friday 4 December 2026 (Slovenia pilot)
- **Goal:** a chat agent that answers questions about **air quality, traffic and
  bike-hire stations in Slovenia**, using pilot data from the **DS2 Connector**
  (the organisers' data gateway in their sandbox).
- **Key times (Manila time, PHT):** kick-off 5:00 PM, **code freeze 11:15 PM**,
  submit by **12:00 AM**.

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

- **Last updated:** 4 Dec 2026, before kick-off
- **Works now:** nothing runs yet. Only the skeleton exists (empty stubs).
- **Waiting on:** DS2 Connector address and access details from the organisers.
- **Next step:** fill in `.env`, then build `connector.py` (one working call first).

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
| 4 Dec, before kick-off | Claude | Added HANDOFF.md, AGENTS.md and CLAUDE.md (docs only, no agent logic) |
| 4 Dec, ~4:30 PM | Team | Pushed project skeleton (stubs only) |

---

## 8. Notes for the next agent

Things you'd want to know before touching the code: decisions, gotchas, half-done work,
what the Connector actually returns. Newest at the top. Delete notes that are no longer true.

- (empty)
