"""End-to-end test on synthetic recordings (no study data needed)."""
import csv
import zipfile

import pandas as pd
import pytest

import synthetic_data
from iampdm_study import analysis, paths, release, road_check, split
from iampdm_study import config as cfg

RESULTS = ["res_table_v2crossing.tex", "res_table_v2not_crossing.tex", "res_table_stats_objective.tex",
           "per_drive_metrics.csv", "per_participant_metrics.csv", "stats_objective.txt",
           "0f_instruction_crossing_crossing_time.pdf", "0f_instruction_not_crossing_avg_DST.png"]


@pytest.fixture(scope="module")
def root(tmp_path_factory):
    data_root = tmp_path_factory.mktemp("data")
    synthetic_data.generate(data_root)
    return paths.resolve(data_root)


def test_split(root):
    assert split.run(root) == 0
    with open(root.split / "block_check.csv") as f:
        rows = list(csv.DictReader(f))
    dropped = {(r["participant"], r["block"]) for r in rows if r["status"] != "kept"}
    assert dropped == {("03", "3"), ("04", "2"), ("09", "4"), ("09", "5")}
    for p in cfg.PARTICIPANTS:
        files = list((root.split / f"{p:02d}").glob("scenario_*_controlname_*.asc"))
        assert len(files) == cfg.N_BLOCKS          # 4 scenarios x 3 controllers


def test_analyse(root, capsys):
    analysis.run(root)
    out = capsys.readouterr().out
    assert "-> consistent with the data" in out
    for name in RESULTS:
        assert (root.results / name).exists(), name
    report = (root.results / "stats_objective.txt").read_text()
    assert report.count("n=24,") == 6                     # 25 participants, P21 excluded
    per_participant = pd.read_csv(root.results / "per_participant_metrics.csv")
    assert set(per_participant["n_drives"]) == {3}


def test_road_check(root):
    road_check.run(root)
    df = pd.read_csv(root.results / "pedestrian_road_check.csv")
    analysed = df[~df["excluded"]]
    remaining = analysed[analysed["instruction"] == "Delayed Remaining"]
    crossing = analysed[analysed["instruction"] == "Delayed Crossing"]
    assert remaining["max_walked"].max() < cfg.CROSSED_M < crossing["max_walked"].min()


def test_release_reproduces_results(root, tmp_path):
    release.run(root)
    archives = sorted(root.release.glob("split_data_*.zip"))
    assert len(archives) == len(cfg.PARTICIPANTS)
    new_root = paths.resolve(tmp_path)
    for archive in archives:
        with zipfile.ZipFile(archive) as z:
            z.extractall(new_root.root)
    header = (new_root.split / "01" / "scenario_3_controlname_rule_based.asc").read_text().splitlines()[0]
    assert header.split(",") == cfg.USED_COLUMNS
    analysis.run(new_root)
    for name in ("stats_objective.txt", "res_table_stats_objective.tex", "res_table_v2crossing.tex"):
        assert (new_root.results / name).read_text() == (root.results / name).read_text(), name
