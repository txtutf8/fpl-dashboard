# FPL Dashboard

Data-driven Fantasy Premier League picks: projected points for every player in every remaining gameweek, and a track record that checks how good the projections were.

See [docs/how-it-works.md](docs/how-it-works.md) for a plain-English explanation with flowcharts.
See [CLAUDE.md](CLAUDE.md) for the goal, the model decisions and the roadmap.

## How it works now
A GitHub Action (`.github/workflows/collect.yml`) runs every hour and saves FPL data to `data/`:

| Folder | What | When |
|---|---|---|
| `data/deadlines/gwNN/` | Full player and fixture data | A safety copy up to 24 hours before each deadline, refreshed in the last 3 hours. Frozen after it. |
| `data/gameweeks/` | Per-player stats for each finished gameweek | Once the gameweek is checked |
| `data/daily/` | Prices, injury flags, news, ownership | Once a day after 03:00 UTC |

Start a run by hand: **Actions › Collect FPL data › Run workflow**.

## Run it yourself
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q          # tests, no network needed
python -m src.fpl.collect    # fetches live data
python -m src.fpl.load.check # loads the clean tables and checks them
pip install -r app/requirements.txt && streamlit run app/streamlit_app.py  # the dashboard (step 5)
```

## Work on it from anywhere
1. Install the Claude GitHub App on this repo (claude.ai/code asks for it the first time).
2. Cloud environment network access: **Full** (current), or **Limited** with
   `fantasy.premierleague.com`, `understat.com`, `api.clubelo.com`, `gamma-api.polymarket.com`, `clob.polymarket.com`
   and the default package-manager list.
3. Start a session at claude.ai/code or in the Code tab of the Claude app on your phone.
