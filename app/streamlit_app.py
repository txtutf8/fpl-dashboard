"""Step 5: Dashboard v1. Run: streamlit run app/streamlit_app.py

Two tabs (docs/design.md, "Version 1"): Projections and Track record. The numbers come from steps 2, 3b, 3d and 4
(see sources.py). Slow tables are made in the background, so a page load does not wait for them.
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
advice; the model team's comes from its newest saved file. The card "Model team: points" stays at the bottom of the
model team's view until step 11g. The pitch (pitch.py) is deleted (decision 2).
Step 11.1b: the electric look (style.py, .streamlit/config.toml), a header with the deadline pill and, on the Player page
and the Advanced screens, a back link (nav.py), a tab bar at the bottom with five tabs (Week · Players · Plan · Record ·
Advanced) in place of step 11b's section bar, and the Advanced tab (advanced.py). The header, the tab bar and the
Advanced links are plain links that set the address; the nav component turns a plain tap into a change of address
without a reload, so the visit and its loaded tables stay. Today's screens changed colour only.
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
from app import model_team_view as MV  # noqa: E402
from app import nav  # noqa: E402
from app import plan_render as PNR  # noqa: E402
from app import plan_view as PNV  # noqa: E402
from app import player_render as PR  # noqa: E402
from app import player_view as PLV  # noqa: E402
from app import players_render as PLR  # noqa: E402
from app import players_view as PSV  # noqa: E402
from app import projections_view as PV  # noqa: E402
from app import record_view as RV  # noqa: E402
from app import render as R  # noqa: E402
from app import sections  # noqa: E402
from app import sources  # noqa: E402
from app import spot_check as SC  # noqa: E402
from app import style as S  # noqa: E402
from app import team_view as TV  # noqa: E402
from app import times  # noqa: E402
from app import week_render as WR  # noqa: E402
from app import week_view as WV  # noqa: E402
from src.fpl import live as L  # noqa: E402
from src.fpl import optimizer as O  # noqa: E402
from src.fpl.optimizer import plan as PL  # noqa: E402
from src.fpl import team as T  # noqa: E402
from src.fpl.optimizer import team as MT  # noqa: E402
from src.fpl.record import model_team as RM  # noqa: E402
from src.fpl.record.scoreboard import IN_SAMPLE  # noqa: E402

PAGE_ROWS = 20  # rows of the list at first; "Show more" adds this many

TAP_JS = """
export default function (component) {
  const { parentElement, data, setTriggerValue } = component;
  const root = parentElement.querySelector('.fpl-root');
  if (!root) return;
  root.innerHTML = data.html;
  // Step 11e: a tap on a dot of the value map or a row of the list opens the player's page in the app (decision 8).
  // One handler for the whole box (onclick replaces the last one, so a new draw adds none). Each name is also a
  // plain link: it works without this script, and a click with a modifier key opens it in a new tab.
  root.onclick = (event) => {
    const mark = event.target.closest('[data-pid]');
    if (!mark || !root.contains(mark)) return;
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) return;
    event.preventDefault();
    setTriggerValue('open', Number(mark.dataset.pid));
  };
}
"""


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


@st.cache_resource
def background() -> sources.Background:
    return sources.Background()


@st.cache_resource
def tap_component():
    """Step 11e: the value map and the list. Plain HTML; a tap on a dot or a row sends the player's ID back to the
    page (a one-shot trigger, step 11c), which opens his page. Two instances: the map and the list."""
    return st.components.v2.component("fpl_players", html="<div class='fpl-root'></div>", css=S.PLAYERS_CSS,
                                      js=TAP_JS)


@st.cache_resource
def nav_component():
    """Step 11.1b: the header, the tab bar and the Advanced links. Plain HTML in the page (no style scope of its own:
    the page's CSS applies); a plain tap on a link sends its address back to the page (a one-shot trigger)."""
    return st.components.v2.component("fpl_nav", html="<div class='fpl-nav'></div>", js=NAV_JS, isolate_styles=False)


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
    tap_component.clear()  # the component keeps its CSS until it is made again (step 5.1 changed the CSS)
    nav_component.clear()  # step 11.1b: the same, for its script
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


# ---------- Players (step 11e) ----------

def tapped(key: str, html: str) -> None:
    """Shows HTML in the tap component; a tap on a dot or a row opens that player's page."""
    result = tap_component()(key=key, data={"html": html}, on_open_change=lambda: None)
    pid = getattr(result, "open", None)
    if pid is not None:
        open_player(int(pid), "players")


def players_screen(bg: sources.Background, data: sources.ProjectionData):
    """Players (docs/design.md, "Screen: Players"; step 11e): the position filter and the search, the value map for one
    position (with All: a note), the list with its sorts, and under it the switch for the players FPL hides, the price
    forecast's source line and the replacement per position. "So far" waits for step 11a's tables; the rest shows."""
    when = times.day_clock(data.list_saved_at) if data.list_saved_at is not None else "–"
    first = f"GW{data.made_for} to GW38" if data.made_for is not None else "–"
    st.caption(f"Forecast for {first} · team news saved {when} · Tap a player to open his page.")
    position = st.segmented_control("Position", PSV.FILTERS, default="All", key=S.POSITION_KEY, required=True,
                                    label_visibility="collapsed", width="stretch") or "All"
    search = st.text_input("Find a player", key="search", placeholder="Find a player in any position",
                           label_visibility="collapsed")
    m = PSV.value_map(data, position)
    if m is None:
        show(PLR.value_map(None))
    else:
        tapped("players_map", PLR.value_map(m))
    want = PSV.default_sort(position)  # All opens on To GW38, a position on value (4 Dec 2026)
    if st.session_state.get("sort") in (None, st.session_state.get("sort_default")):
        st.session_state["sort"] = want  # the sort follows the filter until the reader picks another one
    st.session_state["sort_default"] = want
    sort = st.segmented_control("Sort, highest first", list(PSV.SORTS), key="sort", required=True) or want
    show_hidden = bool(st.session_state.get("show_hidden", False))  # the switch under the list (step 5.1)
    now = freshness.utc_now()  # step 1.9: no price marks from a file before the last price change
    so_key = sources.season_so_far_key()
    so_res, _ = bg.get("season_so_far", so_key, sources.season_so_far)
    so = so_res.value if so_res is not None and not so_res.error else None
    rows = PSV.rows(data, position, search, show_hidden, sort, now, so)
    shown = st.session_state.setdefault("shown", PAGE_ROWS)
    gws = PV.shown_gameweeks(data)
    if rows.empty:
        st.caption(R.no_match(0 if show_hidden else PV.hidden_count(data, PSV.list_position(position, search), search)))
    else:
        tapped("players_list", PLR.players_list(rows.head(shown), gws, data.updated_after, PSV.header(data), sort,
                                                PSV.sentence(rows), PSV.source_line(so)))
    if len(rows) > shown:
        if st.button(f"Show {min(PAGE_ROWS, len(rows) - shown)} more ({len(rows) - shown} left)"):
            st.session_state["shown"] = shown + PAGE_ROWS
            st.rerun()
    st.caption(PV.price_line(data, now))  # step 1.9: the source and the hour of the price marks
    st.toggle(f"Show players FPL hides ({PV.hidden_count(data)})", key="show_hidden",
              help="FPL hides players who left the club, on loan or for good. You cannot pick them. "
                   "They show greyed, with FPL's news.")
    show(R.card(f"<p class='note' style='margin:0'>{PLR.value_note(PV.replacements(data))}</p>"))
    if so_res is not None and so_res.error:
        show_error("Expected so far", so_res.error)
    elif so_res is None:
        wait_for_season(bg, so_key)  # "so far" fills in by itself (about 30 seconds after new data)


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


# ---------- Week (step 11d) ----------

LINEUP_KEY = S.LINEUP_KEY  # the switch of "Your lineup": forecast, result, season so far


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
        s = L.team_so_far(picks, chip, now)
        proj = live_projection(gw)
        p = TV.projected(s, now.matches, proj)
        average = None if live else sources.average_score(gw)
        return (WV.team_result(s, p, WV.names_of(data), live, average), WV.result_inputs(now, proj, data),
                "")
    except L.LiveError as exc:
        return None, None, f"GW{gw} so far: {exc.message}"
    except Exception:  # no details: they could hold FPL's raw answer
        return None, None, f"GW{gw} {LIVE_UNREADABLE}"


def advice(bg: sources.Background, proj_key: str, mine: T.Team, data: sources.ProjectionData):
    """Step 6a, 6b and 6b.1's plan for your squad (about 7 seconds on real data), made once per projection state, squad
    and settings, and kept. (the plan, its Result, a message): a failure gives a message and no plan."""
    try:
        settings = O.load_settings(sources.OPTIMIZER_FILE)
    except Exception as exc:  # the file holds no personal data: the details help
        return None, None, f"The optimizer's settings did not load (config/optimizer.json). Details: {exc}"
    now = freshness.utc_now()
    squad = AV.squad(mine)
    key = "|".join([proj_key, str(mine.fetched_at), str(squad.player_ids), str(squad.bank),
                    str(squad.free_transfers), str(settings.to_dict())])  # incoming() reads the advice by this key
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


def lineup_section(plan: PL.Plan, data: sources.ProjectionData, inputs: dict | None, live: bool, so: dict | None):
    """Your lineup: the 11 after this week's moves, in three views (decision 2: the formation in the title)."""
    last = inputs["gameweek"] if inputs is not None else None
    labels = WV.view_labels(data.made_for, last, live)
    views = [v for v in WV.VIEWS if v != "result" or inputs is not None]
    if st.session_state.get(LINEUP_KEY) not in views:
        st.session_state[LINEUP_KEY] = "forecast"
    view = st.segmented_control("Your lineup", views, format_func=labels.get, key=LINEUP_KEY, required=True,
                                label_visibility="collapsed", width="stretch")
    if view == "result":
        v = WV.result_view(plan, data, inputs, live)
    elif view == "season":
        v = WV.season_view(plan, data, so)
    else:
        v = WV.forecast_view(plan, data)
    show(WR.lineup(v, view, WV.formation(plan), labels[view]))


def week(bg: sources.Background, status: freshness.Status):
    """Week (docs/design.md, "Screen: Week"; step 11d): the deadline, your last gameweek, the call, the flags, your
    lineup, after this week, three fold-outs and the small print. Every failure shows a plain card and the rest of the
    page works. Never the ID, your name, team name or rank. Without a team ID: the deadline and the setup card only."""
    try:
        show(WR.deadline(WV.deadline(sources.deadline_times(), status.now or freshness.utc_now())))
    except Exception:  # the deadline is extra: the rest of Week works without it
        pass
    try:
        team_id = secret_team_id()
    except T.TeamError as exc:
        show(WR.message(exc.message, title="Your team"))
        return
    if team_id is None:
        show(WR.setup(TV.SETUP))
        return
    proj, data = projections(bg)
    if data is None:
        show(WR.message(TV.NO_PROJECTIONS, title="Your team"))
        return
    try:
        with st.spinner("Reading your team from FPL…"):
            answers = fpl_team(team_id)
        mine = T.build(answers, TV.prices_now(data))
        rows = TV.rows(mine, data, freshness.utc_now())
    except T.TeamError as exc:
        show(WR.message(exc.message, title="Your team"))
        return
    except Exception:  # no details: they could hold FPL's raw answer
        show(WR.message(TEAM_UNREADABLE, title="Your team"))
        return
    s = TV.summary(mine)
    if rows.empty:  # no gameweek yet: no squad, so no call and no R18 lines
        show(WR.message(s["line"], title="Your team"))
        return
    live_gw = live_gameweek(status, data)
    result, inputs, problem = last_result(team_id, answers, mine, data, live_gw)
    live = result is not None and result["live"]
    show(WR.result(result, problem))
    so_key = sources.season_so_far_key()
    so_res, _ = bg.get("season_so_far", so_key, sources.season_so_far)
    so = so_res.value if so_res is not None and not so_res.error else None
    plan, res, message = advice(bg, proj.key if proj is not None else "", mine, data)
    r18 = WV.r18_lines(mine)
    if plan is None:
        show(WR.message(message, r18))
        show(WR.flags(AV.alerts(mine, None, data), AV.CHANCE_NOTE))
    else:
        show(WR.call(WV.call(plan, data, mine, so, status.warnings), plan.advice.gameweek))
        show(WR.flags(AV.alerts(mine, plan, data), AV.CHANCE_NOTE))
        lineup_section(plan, data, inputs, live, so)
        show(WR.after(WV.after(plan, data)))
        made = () if AV.squad_chip(plan) else plan.moves
        show(WR.fold("Best single moves", R.moves_table(AV.move_rows(plan.advice, data, made))))
    live_line, table = "", rows
    if live and inputs is not None and mine.free_hit != live_gw:  # step 4.5.1: points and "proj" under each player
        live_line, table = TV.live_line(result["s"], False, result["p"]), TV.with_live(rows, result["s"], result["p"])
    elif live:
        live_line = TV.live_line(result["s"], True, result["p"])
    squad = R.team_squad(table, data.made_for, s["line"], R.team_tiles(s), R.team_differs(s["differs"]), live_line,
                         live_gw if live else None)
    show(WR.fold("Squad, bank and chips", squad + R.chips_card(mine.chips, mine.free_transfers.for_gameweek)))
    if plan is not None:
        how = (WR.para(AV.move_line(plan, data)) + WR.para(WV.HOW_RUNS)
               + R.plan_strip(AV.plan_rows(plan, data), lines=AV.chip_lines(plan, data))
               + WR.para(AV.settings_line(plan.advice, data, res.seconds if res is not None else None, plan),
                         "pnote muted"))
        show(WR.fold("How this was worked out", how))
    show(WR.small_print(WV.small_print(data, plan, res.seconds if res is not None else None, live)))
    if so is None and (so_res is None or not so_res.error):
        wait_for_season(bg, so_key)


# ---------- Plan (step 11f) ----------

def plan_switch(has_id: bool) -> str:
    """Your team · Model team (decision 1), 44 px, the section bar's look. With no team ID it opens on Model team."""
    if st.session_state.get(S.PLAN_KEY) not in PNV.SWITCH:
        st.session_state[S.PLAN_KEY] = PNV.MINE if has_id else PNV.MODEL
    picked = st.segmented_control("Whose plan", list(PNV.SWITCH), format_func=PNV.SWITCH.get, key=S.PLAN_KEY,
                                  required=True, label_visibility="collapsed", width="stretch")
    return picked or (PNV.MINE if has_id else PNV.MODEL)


def plan_mine(bg: sources.Background, status: freshness.Status, team_id: str | None, problem: str):
    """Your team's plan: Week's advice (the same plan, made once and kept), as a summary and lanes. Every failure shows
    a plain card. Never the ID, your name, team name or rank."""
    title = PNV.SWITCH[PNV.MINE]
    if problem:
        show(PNR.message(problem, title))
        return
    if team_id is None:
        show(WR.setup(TV.SETUP))
        return
    proj, data = projections(bg)
    if data is None:
        show(PNR.message(TV.NO_PROJECTIONS, title))
        return
    try:
        with st.spinner("Reading your team from FPL…"):
            answers = fpl_team(team_id)
        mine = T.build(answers, TV.prices_now(data))
        rows = TV.rows(mine, data, freshness.utc_now())
    except T.TeamError as exc:
        show(PNR.message(exc.message, title))
        return
    except Exception:  # no details: they could hold FPL's raw answer
        show(PNR.message(TEAM_UNREADABLE, title))
        return
    if rows.empty:  # no gameweek yet: no squad, so no plan
        show(PNR.message(TV.summary(mine)["line"], title))
        return
    result, inputs, _ = last_result(team_id, answers, mine, data, live_gameweek(status, data))
    plan, res, message = advice(bg, proj.key if proj is not None else "", mine, data)
    r18 = WV.r18_lines(mine)
    if plan is None:
        show(PNR.message(message, title, r18))
        return
    sq = PNV.from_plan(plan, mine, data)
    played = None
    if result is not None and inputs is not None:
        played = PNV.played(inputs["gameweek"], inputs["players"], PNV.counted_of(result["s"]), result["live"])
    show(PNR.summary(PNV.summary(sq), r18=r18))
    first = sq.weeks[0].gameweek if sq.weeks else None
    show(PNR.lanes(PNV.lanes(sq, played), PNV.moves_lines(sq), AV.chip_lines(plan, data),
                   note=PNV.no_played_line(sq, first) if played is None else ""))
    show(PNR.small_print([AV.chip_line(plan, data),
                          AV.settings_line(plan.advice, data, res.seconds if res is not None else None, plan)]))


def model_played_column(files: dict, gameweek: int, live_gw: int | None) -> dict | None:
    """The model team's played column: the gameweek before its newest file, from its saved results, or FPL's live
    answer while it is being played ("so far"). A failure: no column (a line says why); the rest of Plan works."""
    last = gameweek - 1
    try:
        live = live_gw is not None and last == live_gw
        return PNV.model_played(files, gameweek, fpl_live(last) if live else saved_results(last), live)
    except Exception:  # the column is extra
        return None


def model_team_live_line(gameweek: int, key: str) -> tuple[str, bool]:
    """(the line, True when it holds points). Every failure: a fixed line; the rest of Plan works."""
    try:
        answers = fpl_live(gameweek)
        line = MV.live_line(model_team_live(gameweek, str(answers.fetched_at), key, answers), gameweek)
        return line, bool(line)
    except L.LiveError as exc:
        return f"GW{gameweek} so far: {exc.message}", False
    except Exception as exc:  # FPL's live answers hold no personal data: the details help
        return f"GW{gameweek} so far {LIVE_UNREADABLE} Details: {type(exc).__name__}: {exc}", False


def plan_model(bg: sources.Background, live_gw: int | None = None):
    """The model team's plan from its newest saved file (decision 1): the summary, the lanes, its move line and the
    rule line in small print; at the bottom the card "Model team: points" (until step 11g). It reads only saved files
    (data/model_team/, data/gameweeks/); during a live gameweek also FPL's live answers."""
    key = sources.model_team_key()
    res, _ = bg.get("model_team", key, sources.model_team_data, wait=True)
    if res is None or res.error:
        show_error("The model team", res.error if res else "no result")
        return
    score: RM.Score = res.value
    if MT.MODEL in score.newest:
        gameweek, decision = score.newest[MT.MODEL]
        now = freshness.utc_now()
        sq = PNV.from_file(decision)
        try:
            deadlines = sources.deadline_times()
        except Exception:  # the missed line and the chips' set ends are extra
            deadlines = None
        s = PNV.summary(sq)
        s["lines"] = [x for x in [PNV.missed_line(gameweek, deadlines, now)] if x] + s["lines"]
        show(PNR.summary(s, top=MV.when_line(decision, now)))
        played = model_played_column(score.files.get(MT.MODEL, {}), gameweek, live_gw)
        show(PNR.lanes(PNV.lanes(sq, played), PNV.moves_lines(sq), MV.chip_lines(decision, deadlines),
                       note=PNV.no_played_line(sq, gameweek) if played is None else ""))
        show(PNR.small_print([MV.move_line(decision), MV.chip_line(decision),
                              f"{MV.detail_line(decision)} {MV.RULES}"]))
    else:
        show(PNR.message(MV.NO_FILE, PNV.SWITCH[PNV.MODEL]))
        if score.rows.empty:
            return
    live_line, has_points = model_team_live_line(live_gw, key) if live_gw is not None else ("", False)
    show(R.model_team_record(MV.tiles(RM.totals(score.rows)), MV.table_rows(RM.by_gameweek(score.rows)),
                                MV.TEAM_NAMES, live_line, MV.LIVE_NOTE if has_points else "", MV.NO_SCORE,
                                MV.SCORE_NOTE))


# ---------- Track record tab ----------

@st.fragment(run_every=5)
def wait_for_backtest(bg: sources.Background, key: str):
    res, _ = bg.get("backtest", key, lambda: sources.record_data("backtest"))
    if res is not None and res.key == key:
        st.rerun()
    st.info("The back-test is loading (about 3 minutes). This box updates by itself.")


def scoreboard(live: sources.Result | None, bt: sources.Result | None) -> str:
    """Step 4.2: the Scoreboard card. The live record first, the back-test below it, marked in-sample."""
    variant = sources.main_variant()
    parts = []
    for kind, res in (("live", live), ("backtest", bt)):
        rec = res.value if res is not None and not res.error else None
        if kind == "live":
            start = next((v.get("start_gameweek") for v in rec.variants if v.get("role") == "main"), None) if rec else None
            empty = (f"No live gameweek is scored yet. The live scoreboard starts when GW{start}'s results are saved."
                     if start else "No live gameweek is scored yet.")
        else:
            empty = "The back-test part is loading." if res is None else "The back-test did not load."
        if rec is None:
            parts.append(R.scoreboard_part("Live" if kind == "live" else "Back-test · in-sample", None, empty))
            continue
        t = rec.tables
        season = RV.scoreboard_season(t, kind)
        totals = RV.scoreboard_totals(t, variant, season) if season else None
        bands = R.bands_table(RV.outcome_bands(t, variant, season)) if totals else ""
        if kind == "live":
            parts.append(R.scoreboard_part(
                f"Live · {RV.season_label(season)}" if season else "Live", totals, empty,
                bar=R.bar_line(rec.bar, RV.bar_total(t, variant), rec.bar_problems)
                + ("" if rec.bar_problems else R.bar_boxes(rec.bar, RV.bar_gameweeks(t, variant, rec.bar))),
                gameweeks=R.scoreboard_gameweeks(RV.scoreboard_gameweeks(t, variant, season)) if totals else "",
                bands=bands))
        else:
            parts.append(R.scoreboard_part(f"Back-test · {RV.season_label(season or '')} · in-sample", totals, empty,
                                           note=IN_SAMPLE, bands=bands))
    return R.scoreboard_card(*parts)


def so_far_section(gameweek: int):
    """Step 4.5: the card "GWnn so far (provisional)" above the Scoreboard. A failure shows in the card; the rest of
    the tab works."""
    try:
        with st.spinner(f"Reading GW{gameweek} from FPL…"):
            answers = fpl_live(gameweek)
            s = live_score(gameweek, str(answers.fetched_at), sources.record_key("live"), answers)
    except L.LiveError as exc:
        show(R.so_far_card(gameweek=gameweek, message=exc.message))
        return
    except Exception as exc:  # FPL's live answers hold no personal data: the details help
        show(R.so_far_card(gameweek=gameweek, message=f"The numbers {LIVE_UNREADABLE} Details: "
                                                          f"{type(exc).__name__}: {exc}"))
        return
    show(R.so_far_card(s))


def record_tab(bg: sources.Background, live_gw: int | None = None):
    if live_gw is not None:  # step 4.5: only during a live gameweek; else nothing is fetched
        so_far_section(live_gw)
    live, _ = bg.get("live", sources.record_key("live"), lambda: sources.record_data("live"), wait=True)
    bt_key = sources.record_key("backtest")
    bt, bt_stale = bg.get("backtest", bt_key, lambda: sources.record_data("backtest"))
    show(scoreboard(live, bt))
    if bt is None:  # one box for the whole tab; it reruns the page when the back-test is ready
        wait_for_backtest(bg, bt_key)
    live_ok = live is not None and live.value is not None and RV.has_rows(live.value.tables)
    kinds = ["Live", "Back-test"]
    kind = st.segmented_control("Record", kinds, default="Live" if live_ok else "Back-test", key="record_kind",
                                required=True, label_visibility="collapsed") or ("Live" if live_ok else "Back-test")
    st.caption("Each projection is saved at the deadline and cannot change later.")
    if kind == "Back-test":
        st.caption("Back-test: projections made afterwards for past gameweeks, with only the data from before "
                   "each deadline.")
        if bt is None:
            return  # the box above updates by itself
        if bt_stale and bg.busy("backtest"):
            st.caption("Updating the back-test with new data…")
        res = bt
    else:
        res = live
    if res is None or res.error:
        show_error("The track record", res.error if res else "no result")
        return
    rec: sources.RecordData = res.value
    t = rec.tables
    variant = sources.main_variant()
    if kind == "Live" and not RV.has_rows(t):
        start = next((v.get("start_gameweek") for v in rec.variants if v.get("role") == "main"), None)
        st.info(f"The live record starts when GW{start}'s results are saved. Until then, see the back-test. "
                "The luck table below already uses this season's goals and assists.")
        newest = RV.newest_season(t) or ""
        show(R.luck_table(RV.luck(t, variant, newest), RV.season_label(newest),
                             RV.luck_rarity(t, variant, newest)))
        return
    options = RV.seasons(t)
    season = st.selectbox("Season", options, format_func=RV.season_label, key=f"season_{kind}") \
        if len(options) > 1 else options[0]
    comparison = R.comparison_card(RV.comparison(t, rec.variants, season))
    if comparison:  # only with 2+ active variants
        show(comparison)
    fpl_note = "FPL's own projection is saved only from GW13 of 2026/27."
    show(R.kpis(RV.key_numbers(t, variant, season), fpl_note))
    a, b = st.columns(2, gap="medium")
    with a:
        show(R.calibration_chart(RV.calibration(t, variant, season)))
    with b:
        show(R.bias_chart(RV.bias(t, variant, season), RV.bias_text))
        show(R.reasons_bar(RV.reasons(t, variant, season)))
    shown = RV.season_label(season if season != RV.ALL else RV.newest_season(t) or "")
    show(R.luck_table(RV.luck(t, variant, season), shown, RV.luck_rarity(t, variant, season)))
    show(R.misses_list(RV.misses(t, variant, season), shown))


# ---------- FPL's price forecast against the real changes (step 1.9) ----------

def price_section(bg: sources.Background):
    res, _ = bg.get("price_score", sources.price_score_key(), sources.price_score, wait=True)
    if res is None or res.error:
        show_error("FPL's price forecast", res.error if res else "no result")
        return
    show(R.price_card(res.value))


# ---------- Spot check (risk R7) ----------

def spot_check_section(bg: sources.Background):
    """3 random players to compare with the FPL site. The players stay the same until the button picks others."""
    res, _ = bg.get("spot", sources.spot_key(), sources.spot_data, wait=True)
    if res is None or res.error:
        show_error("The spot check", res.error if res else "no result")
        return
    d: sources.SpotData = res.value
    seed = st.session_state.setdefault("spot_seed", random.randrange(1_000_000_000))
    gameweek = SC.next_gameweek(d.gameweeks, freshness.utc_now())
    picked = SC.pick(SC.candidates(d.players, d.played), seed)  # step 5.1: players the FPL site lists
    rows = SC.rows(d.players, d.teams, d.fixtures, gameweek, d.last_points, picked)
    show(R.spot_check(rows, gameweek, d.last_gameweek, d.list_saved_at))
    if st.button("Pick 3 other players", key="spot_new"):
        st.session_state["spot_seed"] = random.randrange(1_000_000_000)
        st.rerun()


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


def player_page(bg: sources.Background, status: freshness.Status, value, back: str):
    """Step 11c: one player's past and future (docs/design.md, "Screen: Player"). Step 11.1b: the header's back link
    returns to the section he was opened from (back); the tab bar shows that section. The forecast parts show at once;
    the so-far parts wait for step 11a's tables."""
    proj, data = projections(bg)
    if data is None:
        show_error("The projections", proj.error if proj else "no result")
        return
    pid = PLV.player_id(value)
    key = sources.season_so_far_key()
    res, _ = bg.get("season_so_far", key, sources.season_so_far)
    so = res.value if res is not None and not res.error else None
    page = PLV.page(data, pid, so, incoming(bg, proj), freshness.utc_now()) if pid is not None else None
    if page is None:  # edge case F44: an old link, a typo, a player FPL removed
        show(PR.unknown(back))
        return
    show(PR.page(page, back))
    if res is not None and res.error:
        show_error("Expected so far", res.error)
    elif res is None:
        wait_for_season(bg, key)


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
    """Players (step 11e): the value map and the list."""
    proj, data = projections(bg)
    if data is None:
        show_error("The projections", proj.error if proj else "no result")
    elif data.projections.empty:
        st.info("No projections: the season has no gameweek left.")
    else:
        players_screen(bg, data)


def plan(bg: sources.Background, status: freshness.Status):
    """Plan (docs/design.md, "Screen: Plan"; step 11f): the switch, then the chosen squad's summary and lanes. Your
    team needs the team ID and the projections; the model team reads only its saved files."""
    try:
        team_id, problem = secret_team_id(), ""
    except T.TeamError as exc:
        team_id, problem = None, exc.message
    if plan_switch(team_id is not None or bool(problem)) == PNV.MINE:
        plan_mine(bg, status, team_id, problem)
    else:
        plan_model(bg, live_gameweek(status))


def record(bg: sources.Background, status: freshness.Status):
    """Record: today's "Track record" tab, its price card and the spot check, unchanged (step 11g rebuilds it)."""
    bg.get("spot", sources.spot_key(), sources.spot_data)  # starts now; the spot check at the end waits for it
    record_tab(bg, live_gameweek(status))
    price_section(bg)
    spot_check_section(bg)


SECTION_VIEWS = {"week": week, "players": players, "plan": plan, "record": record}

# ---------- the Advanced tab (step 11.1b) ----------

# The views of the built Advanced screens: name -> view(bg, status, screen, player). Steps 11.1c to 11.1g add theirs
# and set built=True in advanced.SCREENS (a test checks that the two agree).
ADVANCED_VIEWS: dict = {}


def advanced(bg: sources.Background, status: freshness.Status, screen: ADV.Screen | None, note: str, player):
    """?section=advanced: the index (it reads no data), or one built screen under its frame."""
    if screen is None:
        show_nav("advanced", ADV.index(ADV.SCREENS, note))
        return
    show(ADV.frame(screen))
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
