"""Step `road-check` (descriptive): how far did the pedestrian go into the road?

Uses the same drives as `analyse` (all four scenarios). For every drive, from its
start until the vehicle reaches the conflict point:

    start_y         pedestrian position at the start of the drive (normally about 0)
    walked_at_pass  distance walked when the vehicle reaches the conflict point
    max_walked      farthest distance from the start before that moment
    turned_back     max_walked - walked_at_pass (stepped in and went back)
    crossed_first   walked_at_pass > CROSSED_M

Output: results/pedestrian_road_check.csv and a summary in the console.
"""
import statistics

import pandas as pd

from . import config as cfg
from .drives import read_drives
from .metrics import road_metrics


def instruction_name(participant, scenario):
    if scenario in (3, 4):
        key = "not_crossing" if scenario == cfg.REMAINING_SCENARIO[participant] else "crossing"
        return cfg.INSTRUCTIONS[key]
    return f"Scenario {scenario}"


def collect(paths, participants) -> pd.DataFrame:
    rows, problems = [], []
    for p in participants:
        for s in range(1, cfg.N_SCENARIOS + 1):
            for controller, label in cfg.CONTROLLERS.items():
                path = paths.split / f"{p:02d}" / f"scenario_{s}_controlname_{label}.asc"
                if not path.exists():
                    problems.append(f"{path}: missing")
                    continue
                for n, d in enumerate(read_drives(path, problems), start=1):
                    m = road_metrics(d["vy"], d["py"])
                    if m is None:
                        continue
                    rows.append({"participant": p, "excluded": p in cfg.EXCLUDED, "scenario": s,
                                 "instruction": instruction_name(p, s), "controller": controller, "drive": n,
                                 **{k: round(v, 3) for k, v in m.items()},
                                 "crossed_first": m["walked_at_pass"] > cfg.CROSSED_M})
    for x in problems:
        print(f"  {x}")
    if not rows:
        raise FileNotFoundError(f"no split files found in {paths.split}; run `split` first")
    return pd.DataFrame(rows)


def summary(df) -> list:
    lines = ["Farthest distance walked before the vehicle passed [m] (analysed participants)",
             f"{'instruction':<20}{'controller':<9}{'drives':>7}{'median':>9}{'max':>8}"
             f"{'turned back':>13}{'crossed first':>15}"]
    for instr in sorted(df["instruction"].unique()):
        for ctrl in cfg.CONTROLLERS:
            sel = df[(df["instruction"] == instr) & (df["controller"] == ctrl)]
            if sel.empty:
                continue
            lines.append(f"{instr:<20}{ctrl:<9}{len(sel):>7}{statistics.median(sel['max_walked']):>9.2f}"
                         f"{sel['max_walked'].max():>8.2f}{int((sel['turned_back'] > cfg.TURN_BACK_M).sum()):>13}"
                         f"{int(sel['crossed_first'].sum()):>15}")

    def listing(title, sel):
        out = ["", f"{title}: {len(sel)}"]
        out += [f"  P{r.participant:02d} {r.instruction:<18} {r.controller:<7} drive {r.drive}: "
                f"start {r.start_y:5.2f} m, max {r.max_walked:4.2f} m, at pass {r.walked_at_pass:4.2f} m"
                for r in sel.itertuples()]
        return out

    lines += listing(f"Drives where the pedestrian turned back by more than {cfg.TURN_BACK_M} m",
                     df[df["turned_back"] > cfg.TURN_BACK_M])
    lines += listing("Delayed Remaining drives where the pedestrian crossed first",
                     df[(df["instruction"] == cfg.INSTRUCTIONS["not_crossing"]) & df["crossed_first"]])
    lines += listing(f"Drives starting with the pedestrian more than {cfg.START_OFFSET_M} m from the start position",
                     df[df["start_y"].abs() > cfg.START_OFFSET_M])
    return lines


def run(paths, participants=cfg.PARTICIPANTS) -> int:
    paths.results.mkdir(parents=True, exist_ok=True)
    df = collect(paths, participants)
    out = paths.results / "pedestrian_road_check.csv"
    df.to_csv(out, index=False)
    report = summary(df[~df["excluded"]])
    print("\n".join(report))
    (paths.results / "pedestrian_road_check.txt").write_text("\n".join(report) + "\n")
    print(f"\nPer-drive values written to {out}")
    return 0
