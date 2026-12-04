"""Step 5: Dashboard v1. A Streamlit page with two tabs: Projections and Track record.

Run it: streamlit run app/streamlit_app.py
The design is docs/design.md, section "Version 1". The step file is docs/steps/step-5-dashboard.md.

Modules:
- sources.py: reads the Outputs of steps 2, 3b, 3d and 4, and keeps the slow tables in memory (background work).
- projections_view.py: the numbers of the Projections tab (table, value). Step 11c moved its panel "How the number is
  built" to the Player page. Step 11e: its numbers feed the Players screen; its table's HTML is gone.
- player_view.py, player_render.py: step 11c, the Player page (its numbers, then its HTML).
- players_view.py, players_render.py: step 11e, the Players screen (value map and list: numbers, then HTML).
- record_view.py: the numbers of the Track record tab (key numbers, charts, luck, misses, model comparison).
- render.py: turns those numbers into HTML. style.py: colours and CSS.
- streamlit_app.py: the page.
"""
