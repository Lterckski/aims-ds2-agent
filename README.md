# A.I.M.S

AI agent for the DS2 Hackathon that answers questions about air quality, traffic and bike stations in Slovenia, using pilot data from the DS2 Connector.

> **Status:** project skeleton only. This structure (folders, empty stub files, setup steps) was created before the hackathon started. All agent logic is written during the event.

## Working with AI helpers

Claude and Google Antigravity both work on this repo. Read [HANDOFF.md](HANDOFF.md) before starting a task and update it when you finish. `AGENTS.md` (read by Antigravity) and `CLAUDE.md` (read by Claude) point both AIs to it.

## Stack

- Python 3.11 or newer
- Gemini (Google's AI model) through the `google-genai` library, using a free Google AI Studio API key
- Streamlit for the web page
- Docker and Helm for packaging and deployment
- Editor: Google Antigravity

## Planned tools

| Tool | What it will do |
| --- | --- |
| `get_air_quality` | Air quality readings for a place |
| `get_traffic` | Traffic counts for a place |
| `find_bike_stations` | Nearby bike-hire stations and free bikes |
| `check_data_quality` | Flag missing, old or odd readings |
| `plan_clean_commute` | Suggest a route or time with cleaner air |
| `list_places` | List the places the data covers |

## Project layout

```
connector.py   # talks to the DS2 Connector (pilot data)
tools.py       # the tools the agent can call
agent.py       # Gemini agent that picks and calls tools
app.py         # Streamlit chat page
docker/        # Dockerfile (placeholder)
helm/aims/     # Helm chart (placeholder)
```

## Setup

1. Install Python 3.11 or newer.
2. Clone this repo and open it in your editor.
3. Create a virtual environment (a private folder for this project's packages):
   ```bash
   python -m venv .venv
   # macOS / Linux
   source .venv/bin/activate
   # Windows
   .venv\Scripts\activate
   ```
4. Install the packages:
   ```bash
   pip install -r requirements.txt
   ```
5. Copy `.env.example` to `.env` and fill in your values. Get a free Gemini key at https://aistudio.google.com/apikey.
   **Never commit `.env`**: it is already listed in `.gitignore`.
6. Run the app:
   ```bash
   streamlit run app.py
   ```
