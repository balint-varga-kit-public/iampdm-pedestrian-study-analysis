"""Unit tests of single functions (no study data needed)."""
import numpy as np
import pytest

from iampdm_study import config as cfg
from iampdm_study.assignment import assign_scenarios, behaviour, plan_problems
from iampdm_study.blocks import Block
from iampdm_study.drives import read_drives
from iampdm_study.stat_tests import paired_stats


def write_split_file(path, pieces):
    """pieces: list of (n_samples, repetition); every piece starts with a vehicle reset."""
    lines = [",".join([cfg.TIME, cfg.VEH_Y, cfg.VEH_V, cfg.PED_Y, cfg.REPETITION, cfg.CONTROLLER])]
    t = 0
    for n, rep in pieces:
        for k in range(n):
            lines.append(f"{t},{-90 + 0.2 * k:.2f},10.0,0.0,{rep}.0,rule_based")
            t += 20
    path.write_text("\n".join(lines) + "\n")


def test_drives_are_split_at_resets(tmp_path):
    f = tmp_path / "s.asc"
    write_split_file(f, [(300, 1), (300, 2), (300, 3)])
    drives = read_drives(f, [])
    assert [len(d["t"]) for d in drives] == [300, 300, 300]
    assert [d["rep"] for d in drives] == [1, 2, 3]


def test_late_repetition_label_is_merged_into_following_drive(tmp_path):
    # after the reset the counter still shows repetition 1 for 41 samples
    lines_rep = [(300, 1)]
    f = tmp_path / "s.asc"
    write_split_file(f, lines_rep)
    text = f.read_text().splitlines()
    t0 = 300 * 20
    for k in range(341):
        rep = 1 if k < 41 else 2
        text.append(f"{t0 + 20 * k},{-90 + 0.2 * k:.2f},10.0,0.0,{rep}.0,rule_based")
    f.write_text("\n".join(text) + "\n")
    drives = read_drives(f, [])
    assert [len(d["t"]) for d in drives] == [300, 341]
    assert [d["rep"] for d in drives] == [1, 2]


def test_empty_split_file_is_reported(tmp_path):
    f = tmp_path / "s.asc"
    f.write_text(",".join([cfg.TIME, cfg.VEH_Y, cfg.VEH_V, cfg.PED_Y, cfg.REPETITION]) + "\n")
    problems = []
    assert read_drives(f, problems) == []
    assert "no data" in problems[0]


def test_holm_correction():
    rng = np.random.default_rng(0)
    nia = rng.normal(10, 1, 20)
    s = paired_stats(nia, nia - 1 + rng.normal(0, 0.5, 20), nia - 1.2 + rng.normal(0, 0.5, 20))
    ordered = sorted(s["pairs"].values(), key=lambda v: v[0])           # [p, r, p_holm]
    assert ordered[0][2] == pytest.approx(min(1.0, 3 * ordered[0][0]))
    assert [v[2] for v in ordered] == sorted(v[2] for v in ordered)
    assert all(v[2] >= v[0] for v in ordered)
    assert s["n"] == 20 and 0 <= s["W"] <= 1


def blocks_with(labels_per_block):
    order = list(cfg.CONTROLLERS.values())
    blocks = []
    for k, label in enumerate(labels_per_block):
        b = Block(part=1, ends=[(1, order[k % 3]), (2, order[k % 3]), (3, order[k % 3])],
                  walked=[4.3 if label == "C" else 0.4] * 3, number=k + 1)
        blocks.append(b)
    return blocks


def test_scenarios_follow_runs_of_three_blocks():
    kept = blocks_with("CCC" "RRR" "CCC" "RRR")
    assign_scenarios(kept)
    assert [b.scenario for b in kept] == [1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4]
    assert plan_problems(kept) == []
    assert behaviour(kept) == "pass"


def test_behaviour_check_detects_wrong_assignment():
    kept = blocks_with("CCC" "RRR" "CCC" "RRR")
    for k, b in enumerate(kept):                 # assignment of the first version (wrong)
        b.scenario = k % 4 + 1
    assert behaviour(kept) == "fail"


def test_missing_block_is_a_structure_problem():
    kept = blocks_with("CCC" "RRR" "CCC" "RR")
    assign_scenarios(kept)
    assert any("11 blocks" in p for p in plan_problems(kept))
