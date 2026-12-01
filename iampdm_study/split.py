"""Step `split`: raw recordings -> one file per participant, scenario and controller.

Output: split_data/NN/scenario_<k>_controlname_<label>.asc   (k = 1..4)
        split_data/block_check.csv                          (one row per block)

Status per participant:
    OK     12 blocks, every (scenario, controller) pair once, behaviour consistent
    NOTE   structure fine, but in one scenario the pedestrian behaviour differs between
           blocks (e.g. the vehicle went first in one block); the split is still correct
    CHECK  structure problem (number of blocks, pairs, controller order): see DROP_BLOCKS
"""
import csv

from . import config as cfg
from .asc import part_files
from .assignment import assign_scenarios, behaviour, label_string, plan_problems
from .blocks import read_blocks


def select_blocks(participant, blocks):
    """Mark dropped blocks (config.DROP_BLOCKS, unfinished blocks); return the kept ones."""
    drop = set(cfg.DROP_BLOCKS.get(participant, ((), ""))[0])
    kept = []
    for b in blocks:
        if b.number in drop:
            b.status = "dropped (DROP_BLOCKS)"
        elif b.controller is None:
            b.status = "dropped (no finished repetition 3)"
        else:
            kept.append(b)
    return kept


def write_split_files(out_dir, header, kept):
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("scenario_*_controlname_*.asc"):
        old.unlink()
    files = {(s, c): [] for s in range(1, cfg.N_SCENARIOS + 1) for c in cfg.CONTROLLERS.values()}
    for b in kept:
        if (b.scenario, b.controller) in files:
            files[(b.scenario, b.controller)].extend(b.lines)
    for (s, c), lines in files.items():
        with open(out_dir / f"scenario_{s}_controlname_{c}.asc", "w") as out:
            out.write(header)
            out.writelines(lines)


def block_table(blocks) -> list:
    rows = []
    for b in blocks:
        scen = f"S{b.scenario}" if not b.status else "--"
        walked = f"{b.walked_median:5.2f} m {b.label}" if b.walked_median is not None else "   -      "
        rows.append(f"    #{b.number:>2}  part {b.part}  {scen}  {str(b.controller):<15} "
                    f"reps {str(b.repetitions):<12} walked {walked}  {b.status}")
    return rows


def split_participant(participant, paths, verbose=False):
    """Split one participant; return (status, rows for block_check.csv)."""
    files = part_files(paths.raw, participant)
    if not files:
        raise FileNotFoundError(f"no recording {participant:02d}.*.asc in {paths.raw}")
    header, blocks = read_blocks(files)
    kept = select_blocks(participant, blocks)
    assign_scenarios(kept)
    problems = plan_problems(kept)
    check = behaviour(kept)
    write_split_files(paths.split / f"{participant:02d}", header, kept)

    status = "CHECK" if problems else ("NOTE" if check == "fail" else "OK")
    print(f"P{participant:02d}: {len(blocks)} blocks, {len(kept)} kept, {len(files)} part(s) -> "
          f"{status:<5}  {label_string(kept)}")
    if status != "OK" or verbose or len(blocks) != len(kept):
        print("\n".join(block_table(blocks)))
        for p in problems:
            print(f"    !! {p}")
        if check == "fail":
            print("    note: pedestrian behaviour differs within a scenario (see C/R above)")

    rows = [{"participant": f"{participant:02d}", "block": b.number, "part": b.part,
             "controller": b.controller, "status": b.status or "kept",
             "scenario": b.scenario if not b.status else "",
             "repetitions": " ".join(map(str, b.repetitions)),
             "median_walked_m": "" if b.walked_median is None else round(b.walked_median, 2),
             "label": b.label} for b in blocks]
    return status, rows


def run(paths, participants=cfg.PARTICIPANTS, verbose=False) -> int:
    print(f"Splitting the recordings in {paths.raw}")
    statuses, rows = {}, []
    for p in participants:
        statuses[p], r = split_participant(p, paths, verbose)
        rows += r

    with open(paths.split / "block_check.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    notes = [f"P{p:02d}" for p, s in statuses.items() if s == "NOTE"]
    checks = [f"P{p:02d}" for p, s in statuses.items() if s == "CHECK"]
    print(f"\nSplit files and block_check.csv written to {paths.split}")
    if notes:
        print(f"Note (behaviour differs in one block, split is fine): {', '.join(notes)}")
    if checks:
        print(f"CHECK (structure problem, adapt DROP_BLOCKS in config.py): {', '.join(checks)}")
        return 1
    print("All participants: structure OK.")
    return 0
