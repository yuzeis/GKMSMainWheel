# Copyright (C) 2026 matto49
# SPDX-License-Identifier: AGPL-3.0-or-later
import json

import pytest

from GakumasCLI.scenario.search_context import (AUTO_LEVELS_MIN_DEADLINE, AUTO_LEVELS_MIN_TRANSITIONS,
                                                auto_levels)


def test_auto_levels_by_budget():
    assert auto_levels() == 2
    assert auto_levels(transitions=20_000) == 2
    assert auto_levels(transitions=AUTO_LEVELS_MIN_TRANSITIONS - 1) == 2
    assert auto_levels(transitions=AUTO_LEVELS_MIN_TRANSITIONS) == 3
    assert auto_levels(deadline=0.5) == 2
    assert auto_levels(deadline=AUTO_LEVELS_MIN_DEADLINE) == 3
    assert auto_levels(transitions=1_000_000, deadline=0.5) == 2
    assert auto_levels(transitions=1_000_000, deadline=5) == 3


def test_search_ab_arms_and_sign_test():
    from GakumasCLI.native.search_ab import parse_arm, sign_p
    assert parse_arm("L3:levels=3,iterations=16,persist_policy=false,variant=nrpa") == (
        "L3", {"levels": 3, "iterations": 16, "persist_policy": False, "variant": "nrpa"})
    assert parse_arm("base:") == ("base", {})
    with pytest.raises(ValueError):
        parse_arm("x:depth=3")
    assert sign_p(0, 0) == 1.0
    assert sign_p(5, 5) == 1.0
    assert sign_p(10, 0) == pytest.approx(2 / 1024)


def test_search_ab_joins_runs_at_different_budgets(tmp_path):
    import io
    from GakumasCLI.native.search_ab import joined, summarize
    row = lambda key, l2, l3, s2, s3: json.dumps({"group": "G", "key": key, "seed": 1, "scores": {"L2": l2, "L3": l3},
                                                  "transitions": {}, "seconds": {"L2": s2, "L3": s3}, "failed": {}})
    (tmp_path / "a.jsonl").write_text(row("G#1", 100, 120, 0.7, 0.9) + "\n" + row("G#2", 100, 90, 0.7, 0.9) + "\n")
    (tmp_path / "b.jsonl").write_text(row("G#1", 110, 130, 1.0, 1.2) + "\n")
    rows = {r["key"]: r for r in joined([str(tmp_path / "a.jsonl") + "@500k", str(tmp_path / "b.jsonl") + "@650k"])}
    assert rows["G#1"]["scores"] == {"L2@500k": 100, "L3@500k": 120, "L2@650k": 110, "L3@650k": 130}
    assert rows["G#2"]["scores"] == {"L2@500k": 100, "L3@500k": 90}
    out = io.StringIO()
    summarize(list(rows.values()), "L2@650k", out=out)
    text = out.getvalue()
    assert "reference L2@650k" in text and "L3@500k       median search 0.900 s over 2 games" in text


@pytest.fixture(scope="module")
def searcher(master):
    from GakumasCLI import paths
    from GakumasCLI.native.diffrun import Native
    from GakumasCLI.native.native_search import NativeSearch
    nat = Native(str(paths.NATIVE_LIB))
    with open(paths.APP_ROOT / "data" / "strings.json", encoding="utf-8") as f:
        nat.load_master(master, json.load(f))
    return NativeSearch(nat)


def test_native_search_takes_its_depth_from_the_budget(master, loadouts, searcher):
    from GakumasCLI.scenario.hif import build_hif_loadout_session
    lo = next(iter(loadouts.values()))
    runs = {}
    for name, kw in (("small", dict(transitions=20_000, levels=None)),
                     ("large", dict(transitions=AUTO_LEVELS_MIN_TRANSITIONS, levels=None)),
                     ("given", dict(transitions=AUTO_LEVELS_MIN_TRANSITIONS, levels=2)),
                     ("default", dict(transitions=AUTO_LEVELS_MIN_TRANSITIONS))):
        session, _meta = build_hif_loadout_session(master, lo, seed=7)
        path, st = searcher.policy_search(session, seed=182, **kw)
        assert st["status"] == 0 and path, name
        runs[name] = st
    assert runs["small"]["levels"] == 2
    assert runs["large"]["levels"] == 3
    assert runs["given"]["levels"] == 2
    assert runs["default"]["levels"] == 2


def test_live_runs_take_the_depth_their_budget_picks(master, loadouts, monkeypatch):
    """the live search's runs of RUN_TRANSITIONS (chunked) take auto_levels -- 3 from 320,000 transitions -- while the
    restarts split keeps the default 2 (no levels passed)."""
    from GakumasCLI.scenario import hif_route_search as R
    from GakumasCLI.scenario.hif import build_hif_loadout_session
    lo = next(iter(loadouts.values()))
    seen = []
    real = R.policy_search

    def spy(*args, **kw):
        seen.append(kw.get("levels"))
        return real(*args, **kw)

    monkeypatch.setattr(R, "policy_search", spy)
    for run, total in ((AUTO_LEVELS_MIN_TRANSITIONS, AUTO_LEVELS_MIN_TRANSITIONS), (20_000, 40_000), (0, 40_000)):
        session, _meta = build_hif_loadout_session(master, lo, seed=7)
        path, best, _steps = R._search_paths(session, (), nrpa_seconds=0, tail_seconds=0.0, seed=182, prior=None,
                                             from_scratch=True, polish_start=False, restarts=1, stabilization=1,
                                             run_transitions=run, nrpa_transitions=total)
        assert path and best is not None
    assert seen == [3, 2, 2, None]
