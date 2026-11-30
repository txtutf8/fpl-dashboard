"""Step 5: the whole page runs (Streamlit's test runner), with the fake world in place of the real data."""

import time
from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

import fake_app as fake
from app import sources

APP = str(Path(__file__).resolve().parents[2] / "app" / "streamlit_app.py")


@pytest.fixture
def page(monkeypatch, tmp_path):
    """The page with fake projections and fake step 4 tables (two variants: the comparison card shows)."""
    backtest, vf = fake.record_tables(monkeypatch, tmp_path, ("main", "b"))
    live, _ = fake.record_tables(monkeypatch, tmp_path / "live", ("main", "b"), kind="live")
    tables = {"live": live, "backtest": backtest}
    monkeypatch.setattr(sources, "projection_data", lambda *a, **k: fake.projection_data())
    monkeypatch.setattr(sources, "record_data",
                        lambda kind, *a, **k: sources.RecordData(kind, tables[kind], sources.variants(vf)))
    monkeypatch.setattr(sources, "projection_key", lambda *a, **k: "p-test")
    monkeypatch.setattr(sources, "record_key", lambda kind, *a, **k: f"{kind}-test")
    monkeypatch.setattr(sources, "main_variant", lambda *a, **k: "main")
    st.cache_resource.clear()
    yield
    st.cache_resource.clear()


def texts(at: AppTest) -> str:
    """All text on the page: Markdown, captions, info boxes and HTML blocks."""
    parts = [e.value for e in at.markdown] + [e.value for e in at.caption] + [e.value for e in at.info]
    parts += [getattr(e, "proto", None) and e.proto.body or "" for e in at.get("html")]
    return "\n".join(str(p) for p in parts)


def run(at: AppTest) -> AppTest:
    at.run(timeout=30)
    assert not at.exception, [e.value for e in at.exception]
    return at


def test_page_shows_both_tabs_with_every_element(page):
    at = run(AppTest.from_file(APP, default_timeout=30))
    time.sleep(0.3)  # the back-test thread (fake: instant)
    run(at)
    page_text = texts(at)
    assert [t.label for t in at.tabs] == ["Projections", "Track record"]
    assert "FPL Projections" in page_text and "Data updated after <b>GW11</b>" in page_text
    # Projections tab
    for text in ("Low", "High", "Tap a player to see how the number is built", "Pts per extra £m",
                 "How the number is built", "Expected minutes", "Fixture factor", "Form factor",
                 "Step 1 · Minute buckets", "Step 2 · Where the points come from", "Projected points",
                 "Points per minute method"):
        assert text in page_text, text
    # Track record tab: the live record has scored gameweeks, so it shows first
    for text in ("Scoreboard", "Live · 2026/27", "Our top 20", "Our captain", "Typical error by real points",
                 "Back-test · 2026/27 · in-sample", "no pass/fail bar yet",
                 "Each projection is saved at the deadline and cannot change later", "Model comparison",
                 "Average error per player", "Overall bias", "Top-10 hit rate", "Our error vs FPL's projection",
                 "Calibration", "Equal bars = well calibrated.", "Bias by position", "Why we missed", "Luck",
                 "usually does not last", "Biggest misses"):
        assert text in page_text, text


def test_filter_and_back_test_switch(page):
    at = run(AppTest.from_file(APP, default_timeout=30))
    time.sleep(0.3)
    at.text_input(key="search").input("Striker")
    run(at)
    assert "Striker · FWD · GW13" in texts(at)  # the panel shows the first player that matches
    assert "Wall · DEF · GW13" not in texts(at)  # the top player without the search
    at.button_group(key="record_kind").set_value("Back-test")
    run(at)
    assert "Back-test: projections made afterwards" in texts(at)
    assert "Average error per player" in texts(at)
