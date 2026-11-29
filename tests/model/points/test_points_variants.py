"""Step 3d: the variants file (variants.py and config/variants.json)."""

import json

import pytest

import fake_points as fake
from src.fpl.model.points import engine, variants


def test_the_repos_variants_file_is_valid_with_one_main():
    data = variants.read()
    assert variants.problems(data) == []
    active = variants.active()
    assert [v.role for v in active].count("main") == 1
    assert active[0].role == "main"


def test_mains_settings_are_the_engines_defaults():
    # When this step was built, main = the defaults. The hand examples use the defaults.
    assert variants.get("main").settings == engine.SETTINGS


def test_two_variants_load_with_their_own_settings(tmp_path):
    path = fake.variants_file(tmp_path, ("main", "assists-085"))
    active = variants.active(path)
    assert [v.name for v in active] == ["main", "assists-085"]
    assert active[1].settings.assists_per_goal == 0.85 and active[0].settings.assists_per_goal == 0.90


def write(tmp_path, items):
    path = tmp_path / "v.json"
    path.write_text(json.dumps({"variants": items}))
    return path


def item(name, role="challenger", active=True, **extra):
    return {"name": name, "role": role, "start_gameweek": 14, "description": "x", "active": active,
            "settings": engine.Settings().to_dict(), **extra}


def test_more_than_four_active_variants_is_a_problem(tmp_path):
    items = [item("main", "main")] + [item(f"c{i}") for i in range(4)]
    assert any("maximum is 4" in p for p in variants.problems({"variants": items}))
    with pytest.raises(ValueError):
        variants.load_all(write(tmp_path, items))


def test_exactly_one_active_main(tmp_path):
    assert any("exactly 1" in p for p in variants.problems({"variants": [item("a"), item("b")]}))
    two = [item("main", "main"), item("other", "main")]
    assert any("exactly 1" in p for p in variants.problems({"variants": two}))


def test_stopped_variants_stay_in_the_file():
    items = [item("main", "main")] + [item(f"old{i}", active=False) for i in range(5)]
    assert variants.problems({"variants": items}) == []


def test_bad_names_missing_fields_and_settings():
    assert any("name" in p for p in variants.problems({"variants": [item("Main Variant", "main")]}))
    no_desc = item("main", "main")
    del no_desc["description"]
    assert any("missing description" in p for p in variants.problems({"variants": [no_desc]}))
    bad = item("main", "main")
    bad["settings"] = {"assists_per_goal": 0.9}
    assert any("missing" in p for p in variants.problems({"variants": [bad]}))
    dup = [item("main", "main"), item("main")]
    assert any("same name" in p for p in variants.problems({"variants": dup}))


def test_get_an_unknown_variant(tmp_path):
    with pytest.raises(KeyError):
        variants.get("nope", fake.variants_file(tmp_path))
