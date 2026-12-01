"""Scenario assignment of the controller blocks and its checks.

Each scenario was driven with the three controllers in a row, so the kept blocks
1-3 belong to scenario 1, blocks 4-6 to scenario 2, and so on. (The splitting script
of the first version changed the scenario with every block, which was wrong; the
pedestrian behaviour is identical within each run of three blocks.)
"""
from . import config as cfg


def assign_scenarios(kept):
    """Set block.scenario for the kept blocks (in recording order)."""
    n_ctrl = len(cfg.CONTROLLERS)
    for k, block in enumerate(kept):
        block.scenario = k // n_ctrl + 1


def plan_problems(kept) -> list:
    """Structure check: 12 blocks, every (scenario, controller) pair exactly once,
    controller order repeating every three blocks, one controller per block."""
    problems = []
    if len(kept) != cfg.N_BLOCKS:
        problems.append(f"{len(kept)} blocks kept instead of {cfg.N_BLOCKS}")
    pairs = [(b.scenario, b.controller) for b in kept]
    for s in range(1, cfg.N_SCENARIOS + 1):
        for ctrl in cfg.CONTROLLERS.values():
            n = pairs.count((s, ctrl))
            if n != 1:
                problems.append(f"scenario {s} / {ctrl}: {n} blocks")
    n_ctrl = len(cfg.CONTROLLERS)
    for k in range(n_ctrl, len(kept)):
        if kept[k].controller != kept[k % n_ctrl].controller:
            problems.append(f"controller order breaks at kept block {k + 1} (block #{kept[k].number})")
            break
    for b in kept:
        if b.mixed:
            problems.append(f"block #{b.number} contains drives of different controllers")
    return problems


def behaviour(kept) -> str:
    """'pass' if all blocks of a scenario show the same pedestrian behaviour (C or R),
    'fail' if not, 'unclear' if all blocks show the same behaviour (no information)."""
    labels = {b.label for b in kept if b.label != "?"}
    if len(labels) < 2:
        return "unclear"
    for s in {b.scenario for b in kept}:
        if len({b.label for b in kept if b.scenario == s and b.label != "?"}) > 1:
            return "fail"
    return "pass"


def label_string(kept) -> str:
    """Behaviour per scenario, e.g. 'S1:CCC S2:RRR S3:CCC S4:RRR'."""
    return " ".join(f"S{s}:" + "".join(b.label for b in kept if b.scenario == s)
                    for s in range(1, cfg.N_SCENARIOS + 1))
