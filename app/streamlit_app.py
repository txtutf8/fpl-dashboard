"""Step 5: Dashboard v1. Run: streamlit run app/streamlit_app.py

Two tabs (Version 1; docs/design.md kept it as an appendix until step 11.1g): Projections and Track record. The
numbers come from steps 2, 3b, 3d and 4 (see sources.py). Slow tables are made in the background, so a page load does not wait for them.
Above the tabs: the age of the newest saved data and, when a save is missing or late, a warning (freshness.py, R12).
At the end of the Track record tab: the spot check, 3 random players to compare with the FPL site (spot_check.py, R7).
Step 1.9: a mark next to the price from FPL's price forecast, a sort by it, and a card in the Track record tab that
scores FPL's forecast against the real changes.
Step 1.8: a "Your team" tab, read live from FPL (src.fpl.team) with the team ID from the app's secrets (FPL_TEAM_ID).
The ID never goes on the page; FPL's answers are kept 10 minutes.
Step 4.5: during a live gameweek (its deadline passed, its results not saved yet), a provisional card "GWnn so far"
above the Scoreboard and a line with your points so far in "Your team", read live from FPL (src.fpl.live) and kept
10 minutes. Outside a live gameweek the page fetches nothing for them.
Step 4.5.1: under each player's points so far, his projection saved before that deadline ("proj 5.2"); the line adds
the points and the projection of the same finished players. From the saved file (or a rebuilt file), never FPL.
Step 6a: at the top of "Your team", the best 11 on a pitch, the bench order, the captain and vice, and one move or
"hold", each with "better in N of 10" (src.fpl.optimizer, advice_view.py, pitch.py). Flagged players get an alert.
Step 6a.1: a "Model team" tab. The model team's newest saved decision on the same pitch, then the points of the three
teams (the model team, no transfers, FPL's numbers) per gameweek (src.fpl.record.model_team, model_team_view.py).
During a live gameweek, each team's points so far (step 4.5), from the same live read as the Track record.
Step 6b: a transfer plan over the horizon (src.fpl.optimizer.plan). Under the pitch of both tabs, a strip "Plan": one
row per gameweek with the moves or "save", the hit, the captain and the free transfers. Only this week is fixed.
The pitch marks this week's moves: OUT in "Your team", IN in "Model team" (one or two).
Step 5.2: the neon space look (style.py, .streamlit/config.toml): the name FPL·ORBIT, the data age in a pill, neon cards,
"better in N of 10" as dots in the move card, and the bar's six gameweeks as boxes. No number, label or order changed.
Step 6b.1: the chips (src.fpl.optimizer.chips, chips_view.py). In both tabs the move card says whether a chip plays
this week and why ("Play Triple Captain: …" or "No chip this week. …"), the strip tags each chip week (WC, FH, BB, TC),
and lines under it give each chip's planned week and the sets that end. A Wildcard or Free Hit shows the new squad.
Step 11b: the Forecast look (style.py, .streamlit/config.toml), a new header (the name, a dot and the data age), and a
section bar Week · Players · Plan · Record in place of the tabs (sections.py). Only the open section's code runs; the
page address holds the section (?section=plan). Today's tabs sit in the sections unchanged: Week shows Your team,
Players the Projections, Plan the Model team, Record the Track record. Every time on the page is in the reader's own
time zone, named (times.py).
Step 11c: the Player page (player_view.py, player_render.py). The address ?player=<id> opens it, with a back link to the
section in the address. A tap on a row of the Players table opens it; the name is also a plain link. It replaces the
panel "How the number is built".
Step 11d: Week (week_view.py, week_render.py) replaces the Your team tab's content: the deadline, last week (step 4.5
and 4.5.1's numbers), the call with its 10 runs, swaps, captain tiles, chip and risk R18's two lines, the flag strip,
your lineup in three views, after this week, three fold-outs (the old tables) and the small print. Names link to the
Player page.
Step 11e: Players (players_view.py, players_render.py) replaces the projections table: the position filter (opens on
All) and the search, a value map for one position, the list with so far, last gameweek and the next 6, the sorts, the
switch for hidden players. A tap on a dot or a row opens the Player page (one tap component); each name is a link.
Step 11f: Plan (plan_view.py, plan_render.py) replaces the Model team tab: a switch Your team · Model team (decision 1;
with no team ID it opens on Model team), the plan's summary with its 10 runs, the squad lanes (one row per squad place,
the last played gameweek, then this gameweek fixed and the next 5) and the rows under them. Your team's plan is Week's
advice; the model team's comes from its newest saved file. The card "Model team: points" stayed at the bottom of the
model team's view until step 11.1c moved it to Record. The pitch (pitch.py) is deleted (decision 2).
Step 11.1b: the electric look (style.py, .streamlit/config.toml), a header with the deadline pill and, on the Player page
and the Advanced screens, a back link (nav.py), a tab bar at the bottom with five tabs (Week · Players · Plan · Record ·
Advanced) in place of step 11b's section bar, and the Advanced tab (advanced.py). The header, the tab bar and the
Advanced links are plain links that set the address; the nav component turns a plain tap into a change of address
without a reload, so the visit and its loaded tables stay. Today's screens changed colour only.
Step 11.1c: Record lean (record_lean.py: the numbers and words; record_render.py: the HTML) replaces the Track record
tab: the test as a ring (the bar's gameweeks; a live gameweek provisional), then one row per part of the answer, one
open at a time (session state), How far off first. The rows take the old cards' numbers from the same tables: the
scoreboard, the key numbers, calibration, bias, reasons, luck, misses, the model comparison, the price forecast, this
gameweek so far (step 4.5) and the model team's points (step 6a.1; the card left Plan). Running hot reads step 11a.
Two Advanced screens: Spot check (3 players, a circle per line; nothing stored, lean decision 6) and Back-test by
season (R4's line on top). The older notes above name cards and tabs that are gone; they say what each step built.
Step 11.1d: Week lean (week_lean.py: the numbers and words; week_lean_render.py: the HTML) replaces step 11d's cards:
the pill (last week's points; a tap opens step 11d's card), the call as a ring (N of 10, the gain), a card per move or
chip, WHAT'S BEHIND IT (Transfers, Captain, Flags; lean decision 7's words), YOUR TEAM in three views, the Advanced
row with R18's two lines, the fold-outs and the small print. Advanced: The call: 10 runs (the runs, WHY IT PASSED
from config/optimizer.json, where the gain comes from, the captain's tiles). week_view.py keeps the numbers' source.
Step 11.1e: Player lean (player_lean.py: the numbers and words; player_lean_render.py: the HTML) replaces step 11c's
cards: a search in any position and the chips (the players opened this session, at most 8, the newest first; a tap
swaps the player in place), the player card with his next match and its range, NEXT 6, POINTS VS PREDICTION with R4's
line, two status rows (Minutes, Form; lean decision 7's words) and the Advanced row. Three Advanced screens: 20 matches
like this one, How the points build up (with step 11.1a's season points by part, read in the background) and Minutes.
player_view.py keeps the numbers' source.
Step 11.1f: Players lean (players_lean.py: the numbers and words; players_lean_render.py: the HTML) replaces step
11e's screen: the position filter (GK · DEF · MID · FWD, opens on MID), the value map, the search, BEST VALUE (four
cards by lean decision 5, in the sort's order), the lighter list and the Advanced row. Three Advanced screens: Points
per extra £m, Hot and cold (step 11a's tables) and Price tonight (FPL's forecast; step 1.9's score moved here from
Record). Every card, row and dot is a link in a nav box. Step 11e's tap component and list are gone.
Step 11.1g: Plan lean (plan_lean.py: the numbers and words; plan_lean_render.py: the HTML) replaces step 11f's summary
card, lanes and rows: the switch, THE NEXT 6 WEEKS as a ring (N of 10 for the whole plan, the gain), one row per
gameweek (free transfers, the moves as codes, the captain, the chip, the hit), the fixed line, the Advanced row with
R18's two lines (your team) and the small print. Advanced: Squad lanes (the switch, four tiles, the whole plan's 10 runs,
one bar per player per stay, the weeks in their own sideways box, the free moves, the key). plan_view.py keeps the
numbers' source. With it all ten Advanced screens are built.
"""

from __future__ import annotations

import random
import sys
from functools import partial
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

from app import fresh  # noqa: E402

# After a merge, Streamlit reloads app/ only. This removes the old project modules from memory first (fresh.py),
# so the imports below read the new files.
CODE_CHANGED = fresh.reload_if_code_changed()

from app import advanced as ADV  # noqa: E402
from app import advice_view as AV  # noqa: E402
from app import freshness  # noqa: E402
from app import misses_view as MX  # noqa: E402
from app import model_team_view as MV  # noqa: E402
from app import nav  # noqa: E402
from app import plan_lean as PNL  # noqa: E402
from app import plan_lean_render as PNLR  # noqa: E402
from app import plan_view as PNV  # noqa: E402
from app import player_lean as PLE  # noqa: E402
from app import player_lean_render as PLER  # noqa: E402
from app import player_view as PLV  # noqa: E402
from app import players_lean as PYL  # noqa: E402
from app import players_lean_render as PYLR  # noqa: E402
from app import players_view as PSV  # noqa: E402
from app import projections_view as PV  # noqa: E402
from app import record_lean as RL  # noqa: E402
from app import record_render as RR  # noqa: E402
from app import record_view as RV  # noqa: E402
from app import render as R  # noqa: E402
from app import sections  # noqa: E402
from app import sources  # noqa: E402
from app import spot_check as SC  # noqa: E402
from app import style as S  # noqa: E402
from app import team_view as TV  # noqa: E402
from app import times  # noqa: E402
from app import week_lean as WL  # noqa: E402
from app import week_lean_render as WLR  # noqa: E402
from app import week_render as WR  # noqa: E402
from app import week_view as WV  # noqa: E402
from src.fpl import live as L  # noqa: E402
from src.fpl import optimizer as O  # noqa: E402
from src.fpl.optimizer import plan as PL  # noqa: E402
from src.fpl import team as T  # noqa: E402
from src.fpl.optimizer import team as MT  # noqa: E402
from src.fpl.record import model_team as RM  # noqa: E402

NAV_JS = """
export default function (component) {
  const { parentElement, data, setTriggerValue } = component;
  const root = parentElement.querySelector('.fpl-nav');
  if (!root) return;
  root.innerHTML = data.html;
  // Step 11.1b: a plain tap on a link of the header, the tab bar or the Advanced tab changes the page address in the
  // app (no reload, so the visit and its loaded tables stay; Back and Forward still work). One handler for the box.
  // Each link also works without this script, and a click with a modifier key opens it in a new tab.
  root.onclick = (event) => {
    const link = event.target.closest('a[href^="?"]');
    if (!link || !root.contains(link)) return;
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) return;
    event.preventDefault();
    setTriggerValue('go', link.getAttribute('href'));
  };
}
"""


RECORD_JS = """
export default function (component) {
  const { parentElement, data, setTriggerValue } = component;
  const root = parentElement.querySelector('.fpl-rec');
  if (!root) return;
  root.innerHTML = data.html;
  // Step 11.1c: a tap on a row of Record, a circle or a button of the spot check sends its data-tap value to the page,
  // which opens the row (one at a time) or fills the circle. Links (the Advanced metrics row) set the address in the
  // app, as in the nav boxes. One handler for the box.
  root.onclick = (event) => {
    const tap = event.target.closest('[data-tap]');
    if (tap && root.contains(tap)) {
      event.preventDefault();
      setTriggerValue('tap', tap.dataset.tap);
      return;
    }
    const link = event.target.closest('a[href^="?"]');
    if (!link || !root.contains(link)) return;
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) return;
    event.preventDefault();
    setTriggerValue('go', link.getAttribute('href'));
  };
}
"""


@st.cache_resource
def background() -> sources.Background:
    return sources.Background()


@st.cache_resource
def nav_component():
    """Step 11.1b: the header, the tab bar and the Advanced links. Plain HTML in the page (no style scope of its own:
    the page's CSS applies); a plain tap on a link sends its address back to the page (a one-shot trigger)."""
    return st.components.v2.component("fpl_nav", html="<div class='fpl-nav'></div>", js=NAV_JS, isolate_styles=False)


@st.cache_resource
def record_component():
    """Step 11.1c: Record's boxes (the rows, the spot check). Plain HTML in the page (the page's CSS applies); a tap on a
    row, a circle or a button sends its data-tap value back (a one-shot trigger), a link its address."""
    return st.components.v2.component("fpl_record", html="<div class='fpl-rec'></div>", js=RECORD_JS,
                                      isolate_styles=False)


@st.cache_data(ttl=600, show_spinner=False)
def fpl_team(team_id: str) -> T.Answers:
    """Step 1.8: FPL's answers about your team, kept 10 minutes. A failed read is not kept: the next load tries again."""
    return T.fetch(team_id)


@st.cache_data(ttl=600, show_spinner=False)
def fpl_live(gameweek: int) -> L.Live:
    """Step 4.5: FPL's live answers about the gameweek, kept 10 minutes. A failed read is not kept."""
    return L.fetch(gameweek)


@st.cache_data(ttl=600, show_spinner=False)
def live_score(gameweek: int, fetched_at: str, record_key: str, _answers: L.Live):
    """Step 4.5: the provisional score of one live read (about 1 second), kept with it."""
    return sources.so_far(_answers)


@st.cache_data(ttl=600, show_spinner=False)
def model_team_live(gameweek: int, fetched_at: str, key: str, _answers: L.Live) -> dict:
    """Step 6a.1: the model team's points so far for one live read, kept with it."""
    return sources.model_team_so_far(_answers)


@st.cache_data(ttl=600, show_spinner=False)
def saved_projection(gameweek: int, key: str) -> sources.LiveProjection:
    """Step 4.5.1: main's saved (or rebuilt) projection for the live gameweek, kept until a file of main changes."""
    return sources.live_projection(gameweek)


def live_projection(gameweek: int) -> sources.LiveProjection:
    """Step 4.5.1: the projection under your points. A file that does not load: the line says so; the rest works."""
    try:
        return saved_projection(gameweek, sources.live_projection_key(gameweek))
    except Exception:  # the line says it did not load
        return sources.LiveProjection(gameweek, None, sources.no_projection_rows(), failed=True)


@st.cache_data(ttl=600, show_spinner=False)
def saved_results(gameweek: int) -> L.Live | None:
    """Step 11d: a finished gameweek's saved results (data/gameweeks/gwNN.json.gz), in step 4.5's form."""
    return sources.saved_results(gameweek)


@st.cache_data(ttl=600, show_spinner=False)
def fpl_free_hit_picks(team_id: str, gameweek: int):
    """Step 4.5: your Free Hit squad at the live deadline (step 1.8 shows the squad that comes back)."""
    return L.picks(team_id, gameweek)


if CODE_CHANGED:  # the slow tables in memory were made with the old code
    background.clear()
    nav_component.clear()  # step 11.1b: the same, for its script
    record_component.clear()  # step 11.1c: the same
    fpl_team.clear()  # step 1.8: the answers were cleaned by the old code
    fpl_live.clear()  # step 4.5: the same
    live_score.clear()
    fpl_free_hit_picks.clear()
    model_team_live.clear()  # step 6a.1
    saved_projection.clear()  # step 4.5.1
    saved_results.clear()  # step 11d


def show_in(where, html: str) -> None:
    """Shows HTML in `where` (the page, or a placeholder such as the header). Empty text shows nothing.
    Reason (4 Dec 2026): Streamlit 1.67 stops the page on an empty st.html, so every tab after it was missing.
    Some parts are empty on purpose, for example the flag box when no one in your 15 is flagged."""
    if html:
        where.html(html)


def show(html: str) -> None:
    """Shows HTML on the page; empty text shows nothing (show_in). The page's only way to show HTML."""
    show_in(st, html)


def go_to(key: str):
    """Step 11.1b: a tapped link of a nav box (its trigger "go") becomes the page address, before the next run. The page
    then opens what the address names; the browser keeps the step, so Back returns to it."""
    value = st.session_state.get(key)
    target = value.get("go") if hasattr(value, "get") else None
    if target:
        st.query_params.from_dict(nav.address(target))


def show_nav(key: str, html: str) -> None:
    """Step 11.1b: HTML with links that set the address (the header, the tab bar, the Advanced links)."""
    nav_component()(key=key, data={"html": html}, on_go_change=partial(go_to, key))


def show_error(what: str, error: str):
    st.error(f"{what} did not load. The page shows the rest. Details: {error}")


# ---------- Players (step 11.1f: Players lean) ----------

POSITION_FOR = "players_position"  # session state: the position picked on Players or Points per extra £m (it stays
#                                    while another screen is open: Streamlit drops a widget's own state when it is not
#                                    drawn); Hot and cold reads it
SORT_FOR = "players_sort"  # session state: the sort picked on Players
SHOWN = "shown"  # session state: the list's rows shown ("Show 20 more")


def position_filter() -> str:
    """GK · DEF · MID · FWD (lean decision 3: no "All"), 44 px, the selected one in Violet fill. It opens on MID, then
    keeps the reader's position for this visit (Players and Points per extra £m share it)."""
    if st.session_state.get(S.POSITION_KEY) not in PYL.POSITIONS:
        st.session_state[S.POSITION_KEY] = st.session_state.get(POSITION_FOR, PYL.DEFAULT_POSITION)
    picked = st.segmented_control("Position", list(PYL.POSITIONS), key=S.POSITION_KEY, required=True,
                                  label_visibility="collapsed", width="stretch") or PYL.DEFAULT_POSITION
    if picked != st.session_state.get(POSITION_FOR):
        st.session_state[SHOWN] = PYL.PAGE_ROWS  # a new position starts with 20 rows
    st.session_state[POSITION_FOR] = picked
    return picked


def my_ids(bg: sources.Background) -> tuple[int, ...]:
    """Your 15 for the "yours" chips (step 1.8, read live; never shown as an ID). No team ID, or a failure: none."""
    try:
        if secret_team_id() is None:
            return ()
    except T.TeamError:
        return ()
    t = read_team(bg)
    return () if t["problem"] else tuple(int(i) for i in t["mine"].squad["player_id"])


def players_screen(bg: sources.Background, data: sources.ProjectionData):
    """Players lean (docs/design.md, "Screen: Players (lean)"; picture 05): the title, the position filter, the value
    map, the search (any position), BEST VALUE with the sort, the four cards, the lighter list ("Show 20 more"), step
    5.1's switch, the price forecast's line and the Advanced metrics row. Every card, row and dot opens the player's
    page (a link the nav box turns into an address)."""
    show(PYLR.title())
    position = position_filter()
    show_nav("players_map", PYLR.value_map(PSV.value_map(data, position), PYL.map_label(data)))
    text = st.text_input("Find a player", key=S.PLAYERS_SEARCH_KEY, placeholder="Search any player", label_visibility="collapsed")
    found = PLE.search(data, text)
    if found["text"]:
        show_nav("players_found", PLER.found(found, lambda p: nav.href("players", None, p)))
    if st.session_state.get(S.SORT_KEY) not in PYL.SORTS:
        st.session_state[S.SORT_KEY] = st.session_state.get(SORT_FOR, PYL.DEFAULT_SORT)
    with st.container(horizontal=True, vertical_alignment="center", key=S.BEST_KEY):
        show(PYLR.best_label())
        sort = st.selectbox("Sort", list(PYL.SORTS), key=S.SORT_KEY, label_visibility="collapsed", width=S.SORT_W,
                            format_func=lambda x: f"Sort: {PYL.SORT_WORDS[x]}") or PYL.DEFAULT_SORT
    st.session_state[SORT_FOR] = sort
    mine = my_ids(bg)
    now = freshness.utc_now()  # step 1.9: no price marks from a file before the last price change
    show_nav("players_cards", PYLR.cards(PYL.cards(data, position, sort, now, mine)))
    show_hidden = bool(st.session_state.get("show_hidden", False))  # the switch under the list (step 5.1)
    t = PYL.table(data, position, show_hidden, sort, now, mine)
    shown = st.session_state.setdefault(SHOWN, PYL.PAGE_ROWS)
    if t.empty:
        st.caption(R.no_match(0 if show_hidden else PV.hidden_count(data, position, "")))
    else:
        show_nav("players_list", PYLR.players_list(PYL.rows(t, sort, shown)))
    if len(t) > shown:
        if st.button(f"Show {min(PYL.PAGE_ROWS, len(t) - shown)} more ({len(t) - shown} left)"):
            st.session_state[SHOWN] = shown + PYL.PAGE_ROWS
            st.rerun()
    st.toggle(f"Show players FPL hides ({PV.hidden_count(data)})", key="show_hidden",
              help="FPL hides players who left the club, on loan or for good. You cannot pick them. "
                   "They show greyed, with FPL's news.")
    # Step 11e's source line (not drawn, keep): which gameweeks the numbers cover and when the team news was saved,
    # in the reader's zone (step 11b). Then step 1.9's line: the source and the hour of the price marks.
    when = times.day_clock(data.list_saved_at) if data.list_saved_at is not None else "–"
    first = f"GW{data.made_for} to GW38" if data.made_for is not None else "–"
    st.caption(f"Forecast for {first} · team news saved {when}.")
    st.caption(PV.price_line(data, now))
    show_nav("players_adv", ADV.row("players"))


# ---------- the three Advanced players screens (step 11.1f) ----------

def looking_at(bg: sources.Background, data: sources.ProjectionData) -> dict:
    """Hot and cold and Price tonight: your 15 and this week's call (Week's advice: made once per squad and kept;
    it starts in the background here and the screen fills in when it is ready). Never the ID, your name or rank."""
    try:
        team_id = secret_team_id()
    except T.TeamError as exc:
        return PYL.looking_at(True, state="error", problem=exc.message)
    if team_id is None:
        return PYL.looking_at(False)
    t = read_team(bg)
    if t["problem"]:
        return PYL.looking_at(True, state="error", problem="Your team did not load: this screen shows the rest.")
    mine, proj = t["mine"], t["proj"]
    ids = [int(i) for i in mine.squad["player_id"]]
    try:
        settings = O.load_settings(sources.OPTIMIZER_FILE)
    except Exception:
        return PYL.looking_at(True, ids, state="error")
    key = advice_key(proj.key if proj is not None else "", mine, settings)
    res, _ = bg.get("advice", key, lambda: AV.build(mine, t["data"], settings, freshness.utc_now()))
    if res is None or res.key != key:
        wait_for_advice(bg, key)
        return PYL.looking_at(True, ids, state="loading")
    plan = res.value
    if res.error or plan is None or plan.advice is None or plan.lineup is None:
        return PYL.looking_at(True, ids, state="error")
    return PYL.looking_at(True, ids, plan, "ready")


@st.fragment(run_every=3)
def wait_for_advice(bg: sources.Background, key: str):
    """Reruns the page when this week's call is ready (about 7 seconds on real data)."""
    res = bg.peek("advice")
    if res is not None and res.key == key:
        st.rerun()


def value_screen(bg: sources.Background, status: freshness.Status, screen, player):
    """Advanced · Points per extra £m (picture 18): the position filter (Players' one), BEST VALUE (the top 6 by lean
    decision 5), PREMIUMS, the sentence, HOW IT IS WORKED OUT and the small line."""
    proj, data = projections(bg)
    if data is None:
        show_error("The projections", proj.error if proj else "no result")
        return
    top = st.empty()  # the frame's line names the position's replacement, so it is drawn after the filter is read
    position = position_filter()
    v = PYL.value_screen(data, position, my_ids(bg))
    show_in(top, ADV.frame(screen, (v["line"],)))
    show(PYLR.value_screen(v))


def hot_cold_screen(bg: sources.Background, status: freshness.Status, screen, player):
    """Advanced · Hot and cold (picture 19): the players you are looking at, the whole league, what it means (R4's
    line). Step 11a's tables load in the background; the screen says so until then."""
    proj, data = projections(bg)
    if data is None:
        show(ADV.frame(screen))
        show_error("The projections", proj.error if proj else "no result")
        return
    so, res, key = season_so_far(bg)
    position = st.session_state.get(POSITION_FOR, PYL.DEFAULT_POSITION)
    h = PYL.hot_screen(data, so, position, looking_at(bg, data))
    show(ADV.frame(screen, (h["line"],)))
    show(PYLR.hot_screen(h))
    if res is not None and res.error:
        show_error("Expected so far", res.error)
    elif so is None:
        wait_for_season(bg, key)


def price_tonight_screen(bg: sources.Background, status: freshness.Status, screen, player):
    """Advanced · Price tonight (picture 20): FPL's own forecast for your moves, your squad and the league, and how
    good it has been (step 1.9's score, moved here from Record: lean decision 10). R16's amber note for an old file."""
    proj, data = projections(bg)
    if data is None:
        show(ADV.frame(screen))
        show_error("The projections", proj.error if proj else "no result")
        return
    price, _ = bg.get("price_score", sources.price_score_key(), sources.price_score, wait=True)
    p = PYL.price_screen(data, freshness.utc_now(), looking_at(bg, data),
                         price.value if price is not None and not price.error else None)
    show(ADV.frame(screen, (p["line"],)))
    show(PYLR.price_screen(p))
    if price is not None and price.error:
        show_error("FPL's price forecast", price.error)


# ---------- Your team tab (step 1.8) ----------

TEAM_UNREADABLE = "Your team did not load: FPL's answer was not as expected. Try again later."
LIVE_UNREADABLE = "did not load: FPL's answer was not as expected. Try again later."


def secret_team_id() -> str | None:
    """The team ID from the app's secrets, else the FPL_TEAM_ID environment variable (a local run). None: not set.
    T.TeamError when it is not a whole number (the message never holds the value)."""
    try:
        secret = st.secrets.get(T.ENV) if st.secrets.load_if_toml_exists() else None
    except Exception:  # no secrets file, or one that cannot be read
        secret = None
    return T.read_id(secret)


# ---------- Week (step 11d; lean since step 11.1d) ----------

LINEUP_KEY = S.LINEUP_KEY  # the switch of "Your team": the next gameweek, the last result, the season


def last_result(team_id: str, answers: T.Answers, mine: T.Team, data: sources.ProjectionData, live_gw: int | None):
    """Step 11d: your last gameweek, scored by step 4.5's and 4.5.1's own functions (decision 6). A live gameweek: FPL's
    live answers (kept 10 minutes). A finished one: its saved results. (the card's numbers, the inputs of the lineup's
    result view, a message) ; (None, None, "") when your last deadline has no results yet.
    After a Free Hit at that deadline, the Free Hit squad counts (step 4.5's rule). Every failure: a fixed message."""
    gw = mine.last_gameweek
    if gw is None:
        return None, None, ""
    live = live_gw is not None and gw == live_gw
    if not live and gw != data.updated_after:
        return None, None, ""
    try:
        now = fpl_live(gw) if live else saved_results(gw)
        if now is None:
            return None, None, ""
        free_hit = mine.free_hit == gw
        picks, chip = fpl_free_hit_picks(team_id, gw) if free_hit else (answers.picks, answers.active_chip)
        final = None
        if live:  # FPL makes the automatic substitutions at the end: none yet (step 4.5)
            s = L.team_so_far(picks, chip, now)
        else:  # step 4.6: a finished gameweek counts as FPL counts it
            final = RM.final_team(picks, chip, now, getattr(answers, "automatic_subs", None), WV.positions_of(data))
            s = final.team
        proj = live_projection(gw)
        p = TV.projected(s, now.matches, proj)
        average = None if live else sources.average_score(gw)
        return (WV.team_result(s, p, WV.names_of(data), live, average, final), WV.result_inputs(now, proj, data),
                "")
    except L.LiveError as exc:
        return None, None, f"GW{gw} so far: {exc.message}"
    except Exception:  # no details: they could hold FPL's raw answer
        return None, None, f"GW{gw} {LIVE_UNREADABLE}"


def advice_key(proj_key: str, mine: T.Team, settings) -> str:
    """The advice's key: one per projection state, squad and settings (incoming() and step 11.1f read it by this)."""
    squad = AV.squad(mine)
    return "|".join([proj_key, str(mine.fetched_at), str(squad.player_ids), str(squad.bank),
                     str(squad.free_transfers), str(settings.to_dict())])


def advice(bg: sources.Background, proj_key: str, mine: T.Team, data: sources.ProjectionData):
    """Step 6a, 6b and 6b.1's plan for your squad (about 7 seconds on real data), made once per projection state, squad
    and settings, and kept. (the plan, its Result, a message): a failure gives a message and no plan."""
    try:
        settings = O.load_settings(sources.OPTIMIZER_FILE)
    except Exception as exc:  # the file holds no personal data: the details help
        return None, None, f"The optimizer's settings did not load (config/optimizer.json). Details: {exc}"
    now = freshness.utc_now()
    key = advice_key(proj_key, mine, settings)
    with st.spinner("Working out the call, the transfer plan and the chips…"):
        res, _ = bg.get("advice", key, lambda: AV.build(mine, data, settings, now), fresh=True)
    if res is None or res.key != key or res.error:
        detail = res.error if res is not None and res.error else "no result"
        if detail.startswith("AdviceError: "):
            return None, res, detail.removeprefix("AdviceError: ")
        return None, res, f"The advice did not load. Details: {detail}"
    plan: PL.Plan = res.value
    if plan.advice is None or plan.advice.lineup is None or plan.lineup is None:
        return None, res, plan.problem or (plan.advice.problem if plan.advice is not None else "") or "No advice."
    return plan, res, ""


def team_section(plan: PL.Plan, data: sources.ProjectionData, inputs: dict | None, live: bool, so: dict | None):
    """Your team (step 11.1d): the 11 after this week's moves in three views, one segment control (GW14 · GW13 result ·
    Season), the key, one row per starter and the view's line. The numbers are step 11d's views (week_view)."""
    last = inputs["gameweek"] if inputs is not None else None
    labels = WL.view_labels(data.made_for, last, live)
    views = [v for v in WV.VIEWS if v != "result" or inputs is not None]
    if st.session_state.get(LINEUP_KEY) not in views:
        st.session_state[LINEUP_KEY] = "forecast"
    view = st.segmented_control("Your team", views, format_func=labels.get, key=LINEUP_KEY, required=True,
                                label_visibility="collapsed", width="stretch")
    if view == "result":
        v = WV.result_view(plan, data, inputs, live)
    elif view == "season":
        v = WV.season_view(plan, data, so)
    else:
        v = WV.forecast_view(plan, data)
    show(WLR.team(v, view, WL.team_line(v, view), WL.team_notes(v, view, plan, so)))


def read_team(bg: sources.Background) -> dict:
    """Step 1.8's team for Week and The call: 10 runs. {"problem": the HTML to show instead} or the team: its ID (never
    shown), FPL's answers, the team, its rows and the projections. No team ID: step 11d's two steps to add it."""
    try:
        team_id = secret_team_id()
    except T.TeamError as exc:
        return {"problem": WLR.message(exc.message)}
    if team_id is None:
        return {"problem": WR.setup(TV.SETUP)}
    proj, data = projections(bg)
    if data is None:
        return {"problem": WLR.message(TV.NO_PROJECTIONS)}
    try:
        with st.spinner("Reading your team from FPL…"):
            answers = fpl_team(team_id)
        mine = T.build(answers, TV.prices_now(data))
        rows = TV.rows(mine, data, freshness.utc_now())
    except T.TeamError as exc:
        return {"problem": WLR.message(exc.message)}
    except Exception:  # no details: they could hold FPL's raw answer
        return {"problem": WLR.message(TEAM_UNREADABLE)}
    if rows.empty:  # no gameweek yet: no squad, so no call and no R18 lines
        return {"problem": WLR.message(TV.summary(mine)["line"])}
    return {"problem": "", "team_id": team_id, "answers": answers, "mine": mine, "rows": rows, "proj": proj,
            "data": data}


def season_so_far(bg: sources.Background) -> tuple[dict | None, sources.Result | None, str]:
    """Step 11a's tables (expected so far), from the background: (the tables or None, the result, its key)."""
    key = sources.season_so_far_key()
    res, _ = bg.get("season_so_far", key, sources.season_so_far)
    return (res.value if res is not None and not res.error else None), res, key


def week(bg: sources.Background, status: freshness.Status):
    """Week lean (docs/design.md, "Screen: Week (lean)"; step 11.1d): the last week pill, the call as a ring, one card
    per move, three status rows, your team, the Advanced metrics row with R18's two lines, step 11d's three fold-outs
    and the small print. Every failure shows a plain card and the rest of the page works. Never the ID, your name,
    team name or rank. Without a team ID: step 11d's two steps to add it, and nothing else."""
    t = read_team(bg)
    if t["problem"]:
        show(t["problem"])
        return
    team_id, answers, mine, rows, proj, data = (t[k] for k in ("team_id", "answers", "mine", "rows", "proj", "data"))
    live_gw = live_gameweek(status, data)
    result, inputs, problem = last_result(team_id, answers, mine, data, live_gw)
    live = result is not None and result["live"]
    pill = WLR.pill(WL.pill(result, problem), WR.result(result) if result is not None else "")
    so, so_res, so_key = season_so_far(bg)
    plan, res, message = advice(bg, proj.key if proj is not None else "", mine, data)
    r18 = WV.r18_lines(mine)
    seconds = res.seconds if res is not None else None
    if plan is None:
        show(WLR.message(message, r18, pill))
    else:
        show(WLR.top(pill, WLR.call(WL.ring(plan, data)), WLR.notes(AV.notes(plan, data, status.warnings)),
                     WLR.cards(WL.cards(plan, data)), WLR.status(WL.status_rows(mine, plan, data)),
                     WLR.team_head(WL.team_head(plan))))
        team_section(plan, data, inputs, live, so)
        show_nav("week_adv", WLR.advanced(ADV.row("week"), r18))
        made = () if AV.squad_chip(plan) else plan.moves
        show(WR.fold("Best single moves", R.moves_table(AV.move_rows(plan.advice, data, made))))
    live_line, table = "", rows
    if live and inputs is not None and mine.free_hit != live_gw:  # step 4.5.1: points and "proj" under each player
        live_line, table = TV.live_line(result["s"], False, result["p"]), TV.with_live(rows, result["s"], result["p"])
    elif live:
        live_line = TV.live_line(result["s"], True, result["p"])
    s = TV.summary(mine)
    squad = R.team_squad(table, data.made_for, s["line"], R.team_tiles(s), R.team_differs(s["differs"]), live_line,
                         live_gw if live else None)
    show(WR.fold("Squad, bank and chips", squad + R.chips_card(mine.chips, mine.free_transfers.for_gameweek)))
    if plan is not None:
        # Step 11.1d: "No chip this week." moved here; a chip that plays has its own card on Week.
        chip = "" if AV.chip_plays(plan) else WR.para(AV.chip_line(plan, data), "pnote muted")
        how = (WR.para(AV.move_line(plan, data)) + WR.para(WV.HOW_RUNS) + WR.para(WL.bench_line(plan, data))
               + WR.para(AV.CHANCE_NOTE, "pnote muted") + chip
               + R.plan_strip(AV.plan_rows(plan, data), lines=AV.chip_lines(plan, data))
               + WR.para(AV.settings_line(plan.advice, data, seconds, plan), "pnote muted"))
        show(WR.fold("How this was worked out", how))
    d = next_deadline(status)
    show(WLR.small_print([WL.deadline_line(d) if d is not False else "",
                          WV.small_print(data, plan, seconds, live)]))
    if so is None and (so_res is None or not so_res.error):
        wait_for_season(bg, so_key)


def call_screen(bg: sources.Background, status: freshness.Status, screen, player):
    """Advanced · The call: 10 runs (picture 14; step 11.1d): the frame with what the runs are, the runs card, WHY IT
    PASSED (one row per margin rule of config/optimizer.json) with R18's two lines, WHERE THE GAIN COMES FROM and the
    captain's ten tiles. The same plan as Week (made once per squad and kept). Without a team ID: the two steps."""
    t = read_team(bg)
    if t["problem"]:
        show(ADV.frame(screen))
        show(t["problem"])
        return
    mine, proj, data = t["mine"], t["proj"], t["data"]
    plan, _, message = advice(bg, proj.key if proj is not None else "", mine, data)
    if plan is None:
        show(ADV.frame(screen))
        show(WLR.message(message, WV.r18_lines(mine)))
        return
    so, so_res, so_key = season_so_far(bg)
    d = WL.call_screen(plan, data, mine, so)
    show(ADV.frame(screen, (d["lead"],)))
    show(WLR.call_screen(d))
    if so is None and (so_res is None or not so_res.error):
        wait_for_season(bg, so_key)  # the running-hot sentence fills in by itself


# ---------- Plan (step 11f; lean since step 11.1g) and Advanced · Squad lanes ----------

PLAN_FOR = "plan_team_for"  # session state: the squad picked on Plan or Squad lanes (it stays while another screen is
#                         open: Streamlit drops a widget's own state when it is not drawn)


def plan_switch(has_id: bool) -> str:
    """Your team · Model team (decision 1), 44 px, the selected one in Violet fill. With no team ID it opens on Model
    team; then it keeps the reader's choice for this visit (Plan and Squad lanes share it)."""
    default = PNV.MINE if has_id else PNV.MODEL
    if st.session_state.get(S.PLAN_KEY) not in PNV.SWITCH:
        st.session_state[S.PLAN_KEY] = st.session_state.get(PLAN_FOR) or default
    picked = st.segmented_control("Whose plan", list(PNV.SWITCH), format_func=PNV.SWITCH.get, key=S.PLAN_KEY,
                                  required=True, label_visibility="collapsed", width="stretch") or default
    st.session_state[PLAN_FOR] = picked
    return picked


def has_team_id() -> bool:
    """A team ID is set (or one that is not a whole number: the switch still opens on Your team, which says so)."""
    try:
        return secret_team_id() is not None
    except T.TeamError:
        return True


def model_played_column(files: dict, gameweek: int, live_gw: int | None) -> dict | None:
    """The model team's played column: the gameweek before its newest file, from its saved results, or FPL's live
    answer while it is being played ("so far"), with main's projection saved before that deadline (step 4.5.1's file).
    A failure: no column (a line says why); the rest of the screen works."""
    last = gameweek - 1
    try:
        live = live_gw is not None and last == live_gw
        return PNV.model_played(files, gameweek, fpl_live(last) if live else saved_results(last), live,
                                live_projection(last))
    except Exception:  # the column is extra
        return None


def model_team_live_line(gameweek: int, key: str) -> tuple[str, bool]:
    """(the line, True when it holds points). Every failure: a fixed line; the rest of the page works."""
    try:
        answers = fpl_live(gameweek)
        line = MV.live_line(model_team_live(gameweek, str(answers.fetched_at), key, answers), gameweek)
        return line, bool(line)
    except L.LiveError as exc:
        return f"GW{gameweek} so far: {exc.message}", False
    except Exception as exc:  # FPL's live answers hold no personal data: the details help
        return f"GW{gameweek} so far {LIVE_UNREADABLE} Details: {type(exc).__name__}: {exc}", False


def plan_mine(bg: sources.Background, status: freshness.Status) -> dict | None:
    """Your team's plan: Week's advice (the same plan, made once and kept), in step 11f's squad shape, with the last
    played gameweek (step 4.5.1's numbers: points and the projection saved before its deadline). {"problem": a card's
    HTML, or "", ...}. Never the ID, your name, team name or rank."""
    t = read_team(bg)
    if t["problem"]:
        return {"problem": t["problem"]}
    team_id, answers, mine, proj, data = (t[k] for k in ("team_id", "answers", "mine", "proj", "data"))
    result, inputs, _ = last_result(team_id, answers, mine, data, live_gameweek(status, data))
    plan, res, message = advice(bg, proj.key if proj is not None else "", mine, data)
    r18 = WV.r18_lines(mine)
    if plan is None:
        return {"problem": PNLR.message(message, r18)}
    played = None
    if result is not None and inputs is not None:
        played = PNV.played(inputs["gameweek"], inputs["players"], PNV.counted_of(result["s"]), result["live"],
                            inputs["source"], inputs["failed"])
    return {"problem": "", "sq": PNV.from_plan(plan, mine, data), "played": played, "r18": r18, "top": "",
            "notes": [], "chip_lines": AV.chip_lines(plan, data),
            "small": [AV.chip_line(plan, data),
                      AV.settings_line(plan.advice, data, res.seconds if res is not None else None, plan)]}


def plan_model(bg: sources.Background, status: freshness.Status) -> dict | None:
    """The model team's plan from its newest saved file (decision 1; data/model_team/ only), its played column, when it
    was fixed, a missed deadline, its chip lines, and its move line and rule line for the small print (step 11f).
    None: the files did not load (the page says so)."""
    key = sources.model_team_key()
    res, _ = bg.get("model_team", key, sources.model_team_data, wait=True)
    if res is None or res.error:
        show_error("The model team", res.error if res else "no result")
        return None
    score: RM.Score = res.value
    if MT.MODEL not in score.newest:
        return {"problem": PNLR.message(MV.NO_FILE)}
    gameweek, decision = score.newest[MT.MODEL]
    now = freshness.utc_now()
    try:
        deadlines = sources.deadline_times()
    except Exception:  # the missed line and the chips' set ends are extra
        deadlines = None
    played = model_played_column(score.files.get(MT.MODEL, {}), gameweek, live_gameweek(status))
    return {"problem": "", "sq": PNV.from_file(decision), "played": played, "r18": None,
            "top": MV.when_line(decision, now), "notes": [x for x in [PNV.missed_line(gameweek, deadlines, now)] if x],
            "chip_lines": MV.chip_lines(decision, deadlines),
            "small": [MV.move_line(decision), MV.chip_line(decision), f"{MV.detail_line(decision)} {MV.RULES}"]}


def plan_squad(bg: sources.Background, status: freshness.Status, team: str) -> dict | None:
    return plan_mine(bg, status) if team == PNV.MINE else plan_model(bg, status)


def plan(bg: sources.Background, status: freshness.Status):
    """Plan lean (docs/design.md, "Screen: Plan (lean)"; picture 06; step 11.1g): the switch, THE NEXT 6 WEEKS as a
    ring, one row per gameweek, "Only GW14 is fixed.", the Advanced metrics row (R18's two lines with your team) and
    the small print. Your team needs the team ID and the projections; the model team reads only its saved files."""
    team = plan_switch(has_team_id())
    p = plan_squad(bg, status, team)
    if p is None:
        return
    if p["problem"]:
        show(p["problem"])
        return
    sq = p["sq"]
    h = PNL.hero(sq)
    show(PNLR.hero({**h, "lines": p["notes"] + h["lines"]}, top=p["top"]))
    show(PNLR.rows(PNL.rows(sq), h["fixed"]))
    show_nav("plan_adv", PNLR.advanced(ADV.row("plan"), p["r18"]))
    show(PNLR.small_print(p["small"]))


def squad_lanes_screen(bg: sources.Background, status: freshness.Status, screen, player):
    """Advanced · Squad lanes (pictures 21 and 22): the frame (its line names whose squad), the switch, four tiles,
    the whole plan's 10 runs as a fold-out, the lanes card (the weeks swipe sideways in their own box), the key, the
    lines under it, the chip lines and R18's two lines with your team."""
    top = st.empty()  # the frame's line names the squad, so it is drawn after the switch is read
    team = plan_switch(has_team_id())
    show_in(top, ADV.frame(screen, (PNL.frame_line(team),)))
    p = plan_squad(bg, status, team)
    if p is None:
        return
    if p["problem"]:
        show(p["problem"])
        return
    sq = p["sq"]
    h = PNL.hero(sq)
    show(PNLR.top(PNL.tiles(sq), h, [x for x in [p["top"]] if x] + p["notes"]))
    v = PNL.lanes(sq, p["played"])
    show(PNLR.lanes_screen(v))
    show(PNLR.under(PNL.key(team), PNL.left_line(sq, v), PNL.lines(sq, v), p["chip_lines"], p["r18"]))


# ---------- Record (step 11.1c: lean) and its two Advanced screens ----------

@st.fragment(run_every=5)
def wait_for_backtest(bg: sources.Background, key: str):
    """Reruns the page when the back-test is ready (about 3 minutes after a restart). The rows say "loading"."""
    res, _ = bg.get("backtest", key, lambda: sources.record_data("backtest"))
    if res is not None and res.key == key:
        st.rerun()


def record_tap(key: str):
    """Step 11.1c: a tap in a record box (its trigger "tap") changes the session state before the next run: one open
    row, a spot check circle, "All match" or "Something's different" (record_lean.apply_tap). Nothing is stored."""
    value = st.session_state.get(key)
    tap = value.get("tap") if hasattr(value, "get") else None
    if tap:
        RL.apply_tap(st.session_state, tap, times.day_clock(freshness.utc_now()))


def show_record(key: str, html: str) -> None:
    """Record's boxes: the rows (a tap opens one), the spot check's circles and buttons, the Advanced metrics links."""
    record_component()(key=key, data={"html": html}, on_tap_change=partial(record_tap, key),
                       on_go_change=partial(go_to, key))


def record_so_far(gameweek: int):
    """Step 4.5: the live gameweek's provisional numbers (SoFar), or None and why. A failure shows in its row."""
    try:
        with st.spinner(f"Reading GW{gameweek} from FPL…"):
            answers = fpl_live(gameweek)
            return live_score(gameweek, str(answers.fetched_at), sources.record_key("live"), answers), None
    except L.LiveError as exc:
        return None, exc.message
    except Exception as exc:  # FPL's live answers hold no personal data: the details help
        return None, f"The numbers {LIVE_UNREADABLE} Details: {type(exc).__name__}: {exc}"


def record_model_team(bg: sources.Background, live_gw: int | None) -> RL.Row | None:
    """The row "Model team" (Forecast decision 1): step 6a.1's score, from the saved files; during a live gameweek also
    each team's points so far. None when the score did not load (the page says so; the other rows work)."""
    key = sources.model_team_key()
    res, _ = bg.get("model_team", key, sources.model_team_data, wait=True)
    if res is None or res.error:
        show_error("The model team's points", res.error if res else "no result")
        return None
    line, has_points = model_team_live_line(live_gw, key) if live_gw is not None else ("", False)
    return RL.model_team(res.value, line, MV.LIVE_NOTE if has_points else "")


def record(bg: sources.Background, status: freshness.Status):
    """Record (docs/design.md, "Screen: Record (lean)"; step 11.1c): the test as a ring, then one row per part of the
    answer, one open at a time; then the Advanced metrics row and R4's line. The live record first; the back-test
    loads in the background and its lines say "loading" until then."""
    live_gw = live_gameweek(status)
    bg.get("spot", sources.spot_key(), sources.spot_data)  # starts now: Running hot names its players with it
    so, so_message = record_so_far(live_gw) if live_gw is not None else (None, None)
    live, _ = bg.get("live", sources.record_key("live"), lambda: sources.record_data("live"), wait=True)
    bt_key = sources.record_key("backtest")
    bt, bt_stale = bg.get("backtest", bt_key, lambda: sources.record_data("backtest"))
    if live is None or live.error:
        show_error("The track record", live.error if live else "no result")
        return
    rec: sources.RecordData = live.value
    t, variant = rec.tables, sources.main_variant()
    btt = bt.value.tables if bt is not None and not bt.error else None
    bt_note = (f"The back-test did not load. Details: {bt.error}" if bt is not None and bt.error
               else "" if bt is not None else RL.LOADING)
    season_key = sources.season_so_far_key()
    season, _ = bg.get("season_so_far", season_key, sources.season_so_far)
    spot, _ = bg.get("spot", sources.spot_key(), sources.spot_data, wait=True)
    names = spot.value if spot is not None and not spot.error else None
    rows = [RL.so_far(so, live_gw, so_message)] if live_gw is not None else []
    rows += [RL.how_far_off(t, variant, btt, bt_note), RL.floor_to_ceiling(t, variant, btt, bt_note),
             RL.too_high_or_low(btt, variant, t, bt_note), RL.why_we_missed(t, variant), RL.biggest_misses(t, variant),
             RL.running_hot(season.value if season is not None and not season.error else None,
                            names.players if names else None, names.teams if names else None,
                            season.error if season is not None and season.error else ""),
             RL.luck(t, variant)]
    model = record_model_team(bg, live_gw)
    rows += [x for x in (model, RL.comparison(t, rec.variants)) if x is not None]
    loading = "Updating the back-test with new data…" if bt_stale and bg.busy("backtest") else ""
    ring = RL.ring(t, variant, rec.bar, rec.bar_problems, so)
    show_record("record", RR.record(ring, rows, RL.open_row(st.session_state), ADV.row("record"), loading))
    if bt is None:
        wait_for_backtest(bg, bt_key)
    if season is None:
        wait_for_season(bg, season_key)


def backtest_screen(bg: sources.Background, status: freshness.Status, screen, player):
    """Advanced · Back-test by season (docs/design.md; no picture): the season choice, then that season's back-test in
    the lean row shape, one row open at a time. Every number is step 4's (the old Back-test view's)."""
    bt_key = sources.record_key("backtest")
    bt, bt_stale = bg.get("backtest", bt_key, lambda: sources.record_data("backtest"))
    if bt is None:
        st.caption(RL.LOADING)
        wait_for_backtest(bg, bt_key)
        return
    if bt.error:
        show_error("The back-test", bt.error)
        return
    if bt_stale and bg.busy("backtest"):
        st.caption("Updating the back-test with new data…")
    rec: sources.RecordData = bt.value
    options = RL.seasons(rec.tables)
    if not options:
        st.info("The back-test has no scored gameweek.")
        return
    season = st.selectbox("Season", options, format_func=RV.season_label, key="backtest_season")
    rows = RL.backtest_rows(rec.tables, sources.main_variant(), season, rec.variants)
    show_record("backtest", RR.backtest(rows, RL.open_row(st.session_state, "bt")))


def spot_screen(bg: sources.Background, status: freshness.Status, screen, player):
    """Advanced · Spot check (picture 23; risk R7): 3 random players you can pick, five lines each, a circle per line.
    The ticks and the result live in the session only (lean decision 6). The players stay until the button picks
    others."""
    res, _ = bg.get("spot", sources.spot_key(), sources.spot_data, wait=True)
    if res is None or res.error:
        show_error("The spot check", res.error if res else "no result")
        return
    d: sources.SpotData = res.value
    seed = st.session_state.setdefault("spot_seed", random.randrange(1_000_000_000))
    gameweek = SC.next_gameweek(d.gameweeks, freshness.utc_now())
    picked = SC.pick(SC.candidates(d.players, d.played), seed)  # step 5.1: players the FPL site lists
    rows = SC.rows(d.players, d.teams, d.fixtures, gameweek, d.last_points, picked)
    st.session_state[RL.SPOT_ALLOWED] = sorted(RL.all_ticks(rows))  # the circles a tap may fill
    ticks = set(st.session_state.get(RL.SPOT_TICKS, ()))
    show_record("spot", RR.spot(rows, ticks, st.session_state.get(RL.SPOT_RESULT), d.last_gameweek, d.list_saved_at,
                                gameweek))
    if st.button("Pick 3 other players", key="spot_new"):
        st.session_state["spot_seed"] = random.randrange(1_000_000_000)
        RL.reset_spot(st.session_state)
        st.rerun()


@st.fragment(run_every=5)
def wait_for_misses(bg: sources.Background, key: str):
    """Reruns the page when step 4.3's list is ready (about 2 minutes after a restart). The screen says so."""
    res, _ = bg.get("misses", key, sources.misses_data)
    if res is not None and res.key == key:
        st.rerun()


def misses_screen(bg: sources.Background, status: freshness.Status, screen, player):
    """Advanced · What explains the misses (step 4.3, chunk 6): the list, one row per idea (a tap opens it), the clubs
    and the bar's lost gameweeks. Made in the background when the screen opens, then kept until the data change."""
    key = sources.misses_key()
    res, stale = bg.get("misses", key, sources.misses_data)
    if res is None:
        st.caption(MX.LOADING)
        wait_for_misses(bg, key)
        return
    if res.error:
        show_error("What explains the misses", res.error)
        return
    show(MX.screen(res.value, res.seconds, updating=stale and bg.busy("misses")))


# ---------- the Player page (step 11c) ----------

def open_player(pid: int, section: str):
    """The address of a player's page: ?section=<where he was opened>&player=<id>. The page then opens."""
    st.query_params.from_dict({sections.PARAM: section, PLV.PARAM: str(int(pid))})
    st.rerun()


@st.fragment(run_every=3)
def wait_for_season(bg: sources.Background, key: str):
    """Reruns the page when expected so far is ready (step 11a: about 30 seconds after new data)."""
    res, _ = bg.get("season_so_far", key, sources.season_so_far)
    if res is not None:
        st.rerun()


def incoming(bg: sources.Background, proj: sources.Result | None) -> set[int]:
    """The players your advice buys this week (step 6a), if Week has already made it with these projections. The
    Player page never runs the optimizer: without that advice, no "IN THIS WEEK" tag."""
    res = bg.peek("advice")
    if proj is None or res is None or res.error or res.value is None or not str(res.key).startswith(f"{proj.key}|"):
        return set()
    try:
        return {int(i) for i in AV.incoming(res.value)}
    except Exception:  # an advice of another shape: no tag
        return set()


CHIPS_KEY = "players_opened"  # session state: the players opened this session, the newest first (step 11.1e).
# Not "player_chips": that is the chips box's own key, and Streamlit drops a box's state when the box is not shown.
SEARCH_FOR = "player_search_for"  # session state: the player the search field was typed for


def remember(pid: int) -> None:
    """Step 11.1e: an opened player becomes the first chip (at most 8; an earlier chip of his goes)."""
    st.session_state[CHIPS_KEY] = PLE.remember(st.session_state.get(CHIPS_KEY, []), pid)


def player_tools(data: sources.ProjectionData, pid: int | None, link) -> None:
    """Step 11.1e: the search field ("Search any player"), its results and the chips (picture 04). Each result and
    chip is a link that sets the address (link(pid)): a tap swaps the player in place. A new player empties the
    search."""
    if st.session_state.get(SEARCH_FOR) != pid:
        st.session_state[S.PLAYER_SEARCH_KEY] = ""
        st.session_state[SEARCH_FOR] = pid
    text = st.text_input(PLE.SEARCH, key=S.PLAYER_SEARCH_KEY, placeholder=PLE.SEARCH, label_visibility="collapsed")
    found = PLE.search(data, text)
    if found["text"]:
        show_nav("player_found", PLER.found(found, link))
    chips = PLE.chips(data, st.session_state.get(CHIPS_KEY, []), pid)
    if chips:
        show_nav("player_chips", PLER.chips(chips, link))


def player_page(bg: sources.Background, status: freshness.Status, value, back: str):
    """Player lean (docs/design.md, "Screen: Player (lean)"; step 11.1e): the search and the chips, the player card,
    NEXT 6, POINTS VS PREDICTION, the two status rows and the Advanced metrics row. The header's back link returns to
    the section he was opened from (back). The forecast parts show at once; the so-far parts wait for step 11a."""
    proj, data = projections(bg)
    if data is None:
        show_error("The projections", proj.error if proj else "no result")
        return
    pid = PLV.player_id(value)
    so, res, key = season_so_far(bg)
    page = PLE.page(data, pid, so, incoming(bg, proj), freshness.utc_now()) if pid is not None else None
    if page is not None:
        remember(pid)
    player_tools(data, pid if page is not None else None, lambda p: nav.href(back, None, p))
    if page is None:  # edge case F44: an old link, a typo, a player FPL removed
        show(PLER.unknown(back))
        return
    show(PLER.page(page))
    show_nav("player_adv", ADV.row("player", player=pid))
    if res is not None and res.error:
        show_error("Expected so far", res.error)
    elif res is None:
        wait_for_season(bg, key)


# ---------- the three Advanced player screens (step 11.1e) ----------

@st.fragment(run_every=3)
def wait_for_parts(bg: sources.Background, key: str):
    """Reruns the page when step 11.1a's season points by part are ready (about 1 second)."""
    res, _ = bg.get("season_parts", key, sources.season_parts)
    if res is not None and res.key == key:
        st.rerun()


def season_parts(bg: sources.Background) -> tuple[dict | None, sources.Result | None, str]:
    """Step 11.1a's season points by part and step 2's minutes, from the background: (the tables or None, the result,
    its key)."""
    key = sources.season_parts_key()
    res, _ = bg.get("season_parts", key, sources.season_parts)
    return (res.value if res is not None and not res.error and res.key == key else None), res, key


def player_screen(bg: sources.Background, screen, player, body, needs: str):
    """One Advanced player screen under its frame: the search and the chips, then body(data, pid, tables) for the
    player in the address, else the newest chip; with neither: a line to pick one. needs: "so" (step 11a's tables)
    or "parts" (step 11.1a's); each loads in the background, and its part says so until then."""
    proj, data = projections(bg)
    if data is None:
        show_error("The projections", proj.error if proj else "no result")
        return
    chips = st.session_state.get(CHIPS_KEY, [])
    pid = player if player is not None else (chips[0] if chips else None)
    known = pid is not None and PLV.info(data, pid) is not None
    if known:
        remember(pid)
    player_tools(data, pid if known else None, lambda p: nav.href(ADV.SECTION, screen.name, p))
    if pid is None:
        show(PLER.pick())
        return
    if not known:  # edge case F44
        show(PLER.unknown("players"))
        return
    if needs == "so":
        tables, res, key = season_so_far(bg)
    else:
        tables, res, key = season_parts(bg)
    show(body(data, pid, tables, res))
    if res is not None and res.error:
        show_error("Expected so far" if needs == "so" else "The season's points by part", res.error)
    elif tables is None:
        (wait_for_season if needs == "so" else wait_for_parts)(bg, key)


def twenty_screen(bg: sources.Background, status: freshness.Status, screen, player):
    """Advanced · 20 matches like this one (picture 15): 20 tiles per match, floor, middle and ceiling, this season."""
    player_screen(bg, screen, player, lambda d, pid, so, res: PLER.twenty(PLE.twenty(d, pid, so)), "so")


def build_screen(bg: sources.Background, status: freshness.Status, screen, player):
    """Advanced · How the points build up (picture 16): the waterfall with step 11.1a's season figure per part."""
    player_screen(bg, screen, player, lambda d, pid, parts, res: PLER.build_page(
        PLE.build_screen(d, pid, parts, parts_loading=res is None or not res.error)), "parts")


def minutes_screen(bg: sources.Background, status: freshness.Status, screen, player):
    """Advanced · Minutes (picture 17): the four buckets per match, then this season's minutes (step 2's)."""
    player_screen(bg, screen, player, lambda d, pid, parts, res: PLER.minutes(PLE.minutes_screen(d, pid, parts)),
                  "parts")


# ---------- the sections (step 11b) ----------

def reader_timezone() -> str | None:
    """The reader's time zone from the browser (decision 3). None when Streamlit cannot give one: the page uses UTC."""
    try:
        return st.context.timezone
    except Exception:  # no browser context (an old Streamlit, a bare run): UTC
        return None


def projections(bg: sources.Background) -> tuple[sources.Result | None, sources.ProjectionData | None]:
    """The projections, made from the newest data in the background. Week and Players wait for them; Plan and Record
    never ask, so they open without the 15 seconds."""
    with st.spinner("Making projections from the newest data (about 15 seconds)…"):
        proj, stale = bg.get("projections", sources.projection_key(), sources.projection_data, wait=True)
    if stale and bg.busy("projections"):
        st.caption("Updating with new data…")
    return proj, (proj.value if proj is not None and not proj.error else None)


def live_gameweek(status: freshness.Status, data: sources.ProjectionData | None = None) -> int | None:
    """Step 4.5: the gameweek being played, from saved data only (no fetch). The live cards are extra: a failure gives
    None, and the page goes on."""
    try:
        newest = data.updated_after if data is not None else sources.newest_gameweek()
        return sources.live_gameweek(newest, now=status.now)
    except Exception:
        return None


def players(bg: sources.Background, status: freshness.Status):
    """Players (step 11.1f: Players lean): the value map, the four best values and the lighter list."""
    proj, data = projections(bg)
    if data is None:
        show_error("The projections", proj.error if proj else "no result")
    elif data.projections.empty:
        st.info("No projections: the season has no gameweek left.")
    else:
        players_screen(bg, data)


SECTION_VIEWS = {"week": week, "players": players, "plan": plan, "record": record}

# ---------- the Advanced tab (step 11.1b) ----------

# The views of the built Advanced screens: name -> view(bg, status, screen, player). Steps 11.1c to 11.1g add theirs
# and set built=True in advanced.SCREENS (a test checks that the two agree).
ADVANCED_VIEWS: dict = {"call-runs": call_screen, "twenty-matches": twenty_screen, "build-up": build_screen,
                        "minutes": minutes_screen, "spot-check": spot_screen, "back-test": backtest_screen,
                        "value": value_screen, "hot-cold": hot_cold_screen, "price-tonight": price_tonight_screen,
                        "squad-lanes": squad_lanes_screen, "misses": misses_screen}
ADVANCED_LINES = {"spot-check": (RL.SPOT_LINE,), "back-test": (RL.R4_BACKTEST_TOP,),  # under each screen's title
                  "misses": (MX.R4_LINE,),  # step 4.3: R4's line on top
                  **{name: (line,) for name, line in PLE.FRAME_LINES.items()}}
OWN_FRAME = {"call-runs", "value", "hot-cold", "price-tonight", "squad-lanes"}  # these views draw their frame: its
#                                         line comes from the data (the plan's gameweeks, the position, whose squad)


def advanced(bg: sources.Background, status: freshness.Status, screen: ADV.Screen | None, note: str, player):
    """?section=advanced: the index (it reads no data), or one built screen under its frame."""
    if screen is None:
        show_nav("advanced", ADV.index(ADV.SCREENS, note))
        return
    if screen.name not in OWN_FRAME:
        show(ADV.frame(screen, ADVANCED_LINES.get(screen.name, ())))
    view = ADVANCED_VIEWS.get(screen.name)
    if view is not None:
        view(bg, status, screen, PLV.player_id(player) if player is not None else None)


def route() -> dict:
    """What the address opens. ?section=advanced: the Advanced index, or one built screen (&screen=<name>); an unknown
    or not yet built screen opens the index with one line. ?player=<id> (any other section): the Player page, back
    to that section. Else the section; an unknown section opens Week, and the address is made right.
    {"section", "kind": "section" | "player" | "advanced", "screen", "note", "player"}."""
    value = st.query_params.get(sections.PARAM)
    section = sections.from_address(value)
    if value != section:
        st.query_params[sections.PARAM] = section  # a shared link now names the open section
    player = st.query_params.get(PLV.PARAM)
    if section == ADV.SECTION:
        name = st.query_params.get(nav.SCREEN)
        screen = ADV.find(name, ADV.SCREENS) if name is not None else None
        note = ""
        if name is not None and screen is None:
            note = ADV.UNKNOWN
        elif screen is not None and not screen.built:
            screen, note = None, ADV.not_built(screen)
        return {"section": section, "kind": "advanced", "screen": screen, "note": note, "player": player}
    if player is not None:
        return {"section": PLV.back_to(section), "kind": "player", "screen": None, "note": "", "player": player}
    return {"section": section, "kind": "section", "screen": None, "note": "", "player": None}


def back_link(r: dict) -> tuple[str, str] | None:
    """The header's back link: "‹ Players" on the Player page (the section he was opened from), "‹ Advanced" on an
    Advanced screen. None: the name FPL·ORBIT."""
    if r["kind"] == "player":
        return sections.NAMES[r["section"]], nav.href(r["section"])
    if r["kind"] == "advanced" and r["screen"] is not None:
        return sections.NAMES[ADV.SECTION], nav.href(ADV.SECTION)
    return None


def next_deadline(status: freshness.Status):
    """The header's pill: step 11d's deadline helper on the saved deadlines (None: no deadline left). False when the
    deadlines did not load: no pill; the rest of the page works."""
    try:
        return WV.deadline(sources.deadline_times(), status.now or freshness.utc_now())
    except Exception:  # the pill is extra
        return False


# ---------- the page ----------

def main():
    st.set_page_config(page_title=R.NAME, page_icon="⚽", layout="wide")
    times.use(reader_timezone())  # step 11b: every time on this run in the reader's zone, named (UTC if none)
    show(f"<style>{S.PAGE_CSS}</style>")
    bg = background()
    # The data age and the warnings first: they are fast and do not use the model (risk R12).
    try:
        status = sources.data_status()
    except Exception as exc:  # the check must never stop the page; say that it did not run
        status = freshness.Status(now=None, newest_save=None,
                                  warnings=[f"The data check did not run. Details: {type(exc).__name__}: {exc}"])
    r = route()
    show_nav(S.HEADER_KEY, nav.header(status.newest_save, status.now, stale=bool(status.warnings),
                                      deadline=next_deadline(status), back=back_link(r),
                                      clock=status.now or freshness.utc_now()))
    if status.warnings:
        show(R.warning_banner(status.warnings, freshness.FIX if status.fix else None))
    bg.get("season_so_far", sources.season_so_far_key(), sources.season_so_far)  # step 11a: in the background, for
    #                                                                            the Player page and the later screens
    try:  # only the open screen's code runs
        if r["kind"] == "advanced":
            advanced(bg, status, r["screen"], r["note"], r["player"])
        elif r["kind"] == "player":  # step 11c: ?player=<id> opens the Player page
            player_page(bg, status, r["player"], r["section"])
        else:
            SECTION_VIEWS[r["section"]](bg, status)
    finally:  # the tab bar, last on the page (one CSS rule fixes it to the bottom), also after a screen fails
        with st.container(key=S.TABBAR_KEY):
            show_nav("tabs", nav.tab_bar(r["section"]))


main()
