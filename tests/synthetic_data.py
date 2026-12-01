"""Synthetic recordings in the format of the WIVW simulator (.asc), for tests and a demo.

No study data: every value is generated. The recordings have the structure of the
study (12 controller blocks of three drives; each scenario driven with the three
controllers in a row; the Switchbox labels switch 41 samples after a reset) and the
irregularities the pipeline has to handle: aborted block (P03), interrupted recording
in two parts (P04), late pedestrian reset (P07), repeated blocks (P09), undetected
drive end (P13) and an extra drive (P24).

    python tests/synthetic_data.py demo_data        # writes demo_data/study_data/NN.k.asc
"""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from iampdm_study import config as cfg  # noqa: E402

HEADER = ["Messzeitpunkt", "Vehicle.X", "Vehicle.Y", "Vehicle.v", "Switchbox_start_1",
          "Switchbox.active", "Switchbox.repetitions", "nlme.ped_y", "nlme.ped_vy", "Driver.Brake"]
LABELS = list(cfg.CONTROLLERS.values())
ORDERS = [(0, 1, 2), (0, 2, 1), (1, 0, 2), (1, 2, 0), (2, 0, 1), (2, 1, 0)]
START_Y, END_Y, STOP_Y, V_CRUISE = -90.0, 20.0, -4.0, 10.0
LABEL_LAG = 41      # samples until the Switchbox columns switch after a reset
IDLE = 25           # samples between the end of a drive and the reset
# braking trigger [m/s^2], waiting time after the pedestrian is clear [s], speed while the
# pedestrian remains (None: stop and wait remain_wait seconds)
POLICY = {
    "human_based":    {"trigger": 3.0, "delay": 1.0, "remain_speed": None, "remain_wait": 10.0},
    "rule_based":     {"trigger": 1.2, "delay": 0.5, "remain_speed": 6.0, "remain_wait": 0.0},
    "Non_linear_mpc": {"trigger": 1.0, "delay": 0.3, "remain_speed": 7.0, "remain_wait": 0.0},
}


class Recording:
    def __init__(self, rate_hz):
        self.dt = 1.0 / rate_hz
        self.t_ms = 1_000_000
        self.rows = []
        self.label = (0, LABELS[0])          # (repetition, controller) in the Switchbox columns
        self.ped_y, self.veh_y = 0.0, START_Y

    def add(self, veh_y, veh_v, ped_y, label):
        ped_vy = (ped_y - self.ped_y) / self.dt
        self.rows.append(f"{self.t_ms},0.0000,{veh_y:.4f},{veh_v:.4f},1,{label[1]},{label[0]}.0,"
                         f"{ped_y:.4f},{ped_vy:.4f},0")
        self.t_ms += round(self.dt * 1000)
        self.ped_y, self.veh_y = ped_y, veh_y

    def idle(self, n):
        for _ in range(n):
            self.add(self.veh_y, 0.0, self.ped_y, self.label)

    def save(self, path):
        path.write_text(",".join(HEADER) + "\n" + "\n".join(self.rows) + "\n")


def drive(rec, rng, crossing, delayed, ctrl, rep, end_drop=25.0, abort_at=None, cut_at=None, keep_ped=0):
    """One drive from the reset to its end (Vehicle.Y drops by end_drop)."""
    pol, dt = POLICY[ctrl], rec.dt
    old, new = rec.label, (rep, ctrl)
    y, v, ped = START_Y, V_CRUISE, (rec.ped_y if keep_ped else 0.0)
    wait = rng.uniform(3.0, 5.0) if delayed else rng.uniform(0.5, 1.5)
    target = 4.3 + rng.uniform(-0.2, 0.2) if crossing else 0.5 + rng.uniform(-0.2, 0.2)
    speed = 1.2 if crossing else 0.8
    stopped_since = clear_since = None
    released, k, t = False, 0, 0.0
    while y < END_Y:
        if abort_at is not None and y >= abort_at:      # aborted: the reset follows directly
            rec.label = new
            return
        if cut_at is not None and y >= cut_at:          # recording interrupted
            return
        active = k >= keep_ped                          # pedestrian back at the start position
        if keep_ped and k == keep_ped:
            ped = 0.0
        if active and t >= wait and ped < target:
            ped = min(target, ped + speed * dt)
        on_road = active and ped > 0.2
        if active and crossing and ped >= 4.0 and clear_since is None:
            clear_since = t
        cleared = clear_since is not None and t - clear_since >= pol["delay"]
        must_stop = on_road and not cleared and not released and (crossing or pol["remain_speed"] is None)
        if must_stop and y < STOP_Y:
            a_req = v * v / (2 * max(STOP_Y - y, 0.05))
            if a_req >= pol["trigger"] or v < V_CRUISE:
                v = max(0.0, v - a_req * dt)
            if v == 0.0 and stopped_since is None:
                stopped_since = t
            if not crossing and stopped_since is not None and t - stopped_since >= pol["remain_wait"]:
                released = True
        elif not crossing and on_road and pol["remain_speed"] and y < STOP_Y:
            v = max(pol["remain_speed"], v - 2.0 * dt)
        else:
            v = min(V_CRUISE, v + 1.5 * dt)
        y += v * dt
        rec.add(y, v, ped, old if k < LABEL_LAG else new)
        k, t = k + 1, t + dt
    rec.add(y - end_drop, 0.0, ped, new)                # end of the drive
    rec.label = new
    rec.idle(IDLE)


def plan(p):
    """(scenario, controller) of the 12 blocks and the pedestrian behaviour per scenario."""
    order = [LABELS[i] for i in ORDERS[(p - 1) % len(ORDERS)]]
    blocks = [(k // 3 + 1, order[k % 3]) for k in range(cfg.N_BLOCKS)]
    crossing = {1: p % 2 == 1, 2: p % 2 == 0}
    rem = cfg.REMAINING_SCENARIO[p]
    crossing[rem], crossing[7 - rem] = False, True
    return blocks, crossing


def participant(p, rate_hz, rng):
    """List of Recording objects (parts) of participant p."""
    blocks, crossing = plan(p)
    parts = [Recording(rate_hz)]
    parts[0].idle(30)

    def block(b, reps=(1, 2, 3), options=None):
        s, ctrl = b
        for i, rep in enumerate(reps):
            drive(parts[-1], rng, crossing[s], s >= 3, ctrl, rep, **(options or {}).get(i, {}))

    sequence = list(blocks)
    if p == 9:                                          # blocks 4-5 repeated after a restart
        sequence = blocks[:5] + blocks[3:5] + blocks[5:]
    for k, b in enumerate(sequence):
        if p == 3 and k == 2:                           # aborted block, then recorded again
            block(b, options={0: {"abort_at": -25.0}, 1: {"abort_at": -25.0}})
        if p == 4 and k == 1:                           # recording interrupted, continued in part 2
            block(b, reps=(1,), options={0: {"cut_at": -40.0}})
            parts.append(Recording(rate_hz))
            parts[-1].idle(30)
            block(b, reps=(1, 1, 2, 3))
            continue
        if p == 24 and k == 0:                          # one extra drive
            block(b, reps=(1, 1, 2, 3))
            continue
        options = {}
        if p == 13 and k == 2:                          # drive end not detected (drop of 35 m)
            options = {0: {"end_drop": 35.0}}
        if p == 7 and k == 4:                           # pedestrian reset late
            options = {1: {"keep_ped": 30}}
        block(b, options=options)
    return parts


def generate(root, participants=cfg.PARTICIPANTS, rate_hz=50, seed=1):
    out = Path(root) / "study_data"
    out.mkdir(parents=True, exist_ok=True)
    for p in participants:
        rng = np.random.default_rng(seed * 1000 + p)
        for part, rec in enumerate(participant(p, rate_hz, rng), start=1):
            rec.save(out / f"{p:02d}.{part}.asc")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("data_root")
    ap.add_argument("--rate-hz", type=float, default=50)
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()
    print(f"Synthetic recordings written to {generate(args.data_root, rate_hz=args.rate_hz, seed=args.seed)}")
