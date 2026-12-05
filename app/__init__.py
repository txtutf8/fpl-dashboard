"""Step 5: Dashboard v1, a Streamlit page. It began with two tabs, Projections and Track record; since step 11.1b it
has five tabs at the bottom (Week · Players · Plan · Record · Advanced).

Run it: streamlit run app/streamlit_app.py
The design is docs/design.md, section "Version 1". The step file is docs/steps/step-5-dashboard.md.

Modules:
- sources.py: reads the Outputs of steps 2, 3b, 3d and 4, and keeps the slow tables in memory (background work).
- projections_view.py: the numbers of the Projections tab (table, value). Step 11c moved its panel "How the number is
  built" to the Player page. Step 11e: its numbers feed the Players screen; its table's HTML is gone.
- player_view.py, player_render.py: step 11c, the Player page (its numbers, then its HTML).
- players_view.py, players_render.py: step 11e, the Players screen (value map and list: numbers, then HTML).
- record_view.py: the numbers from step 4's tables (key numbers, charts, luck, misses, model comparison). Step 11.1c:
  record_lean.py turns them into the Record screen's rows and the Advanced screens Spot check and Back-test by season;
  record_render.py draws them (the Track record tab's HTML is gone).
- render.py: turns those numbers into HTML. style.py: colours and CSS.
- streamlit_app.py: the page.
"""
