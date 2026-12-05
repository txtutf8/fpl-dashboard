"""Step 5: Dashboard v1, a Streamlit page. It began with two tabs, Projections and Track record; since step 11.1b it
has five tabs at the bottom (Week · Players · Plan · Record · Advanced).

Run it: streamlit run app/streamlit_app.py
The design is docs/design.md ("Lean electric"; Version 1's appendix went in step 11.1g, its words still in use are
under "Words kept from Version 1"). The step file is docs/steps/step-5-dashboard.md.

Modules:
- sources.py: reads the Outputs of steps 2, 3b, 3d and 4, and keeps the slow tables in memory (background work).
- projections_view.py: the numbers of the Projections tab (table, value). Step 11c moved its panel "How the number is
  built" to the Player page. Step 11e: its numbers feed the Players screen; its table's HTML is gone.
- player_view.py, player_render.py: step 11c, the Player page (its numbers, then its HTML).
- players_view.py: step 11e's value map and lean decision 5 (step 11.1f: which players the value ranking counts).
- players_lean.py, players_lean_render.py: step 11.1f, Players lean and its Advanced screens Points per extra £m,
  Hot and cold and Price tonight (numbers and words, then HTML). Step 11e's list and its HTML are gone.
- plan_view.py: step 11f, the plan in one squad shape for your team and the model team (holders, codes, the played
  column, the summary's numbers). plan_lean.py, plan_lean_render.py: step 11.1g, Plan lean and the Advanced screen
  Squad lanes (numbers and words, then HTML). Step 11f's summary card, lanes grid and rows under it are gone.
- record_view.py: the numbers from step 4's tables (key numbers, charts, luck, misses, model comparison). Step 11.1c:
  record_lean.py turns them into the Record screen's rows and the Advanced screens Spot check and Back-test by season;
  record_render.py draws them (the Track record tab's HTML is gone).
- render.py: turns those numbers into HTML. style.py: colours and CSS.
- streamlit_app.py: the page.
"""
