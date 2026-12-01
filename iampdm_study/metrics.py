"""Metrics of one drive. Positions: Vehicle.Y = 0 and nlme.ped_y = 0 at the conflict
point (nlme.ped_y = 0 is the start position of the pedestrian at the edge of the lane)."""
from collections import deque

import numpy as np

from . import config as cfg


def drive_metrics(t, vy, vv, py):
    """T_end [s], average TTC [s] and average DST [m/s^2] of one drive, or None.

    Same definitions as in the first version of the paper: the first samples are
    skipped, the pedestrian speed is a moving average, and the evaluation stops when
    pedestrian and vehicle reach the conflict point.
    """
    ped_filter = deque(maxlen=cfg.PED_SPEED_WINDOW)
    old_time = old_ped_pos = 0.0
    sum_dst = sum_ttc = 0.0
    n_ttc, data_length, current_time = 0, 1, t[0]
    for k in range(cfg.FIRST_SAMPLE, len(t)):
        current_time = t[k]
        ped_filter.append(1000 * (py[k] - old_ped_pos) / (t[k] - old_time))
        ped_vel = sum(ped_filter) / len(ped_filter)
        dist = abs(py[k]) + abs(vy[k])
        if dist < cfg.CONFLICT_DIST_M:
            break
        sum_dst += 0.5 * (vv[k] + ped_vel) ** 2 / max(abs(dist - abs(vv[k])), 0.01)
        sum_ttc += dist / max(abs(vv[k]) + abs(ped_vel), 0.05)
        n_ttc += 1
        old_time, old_ped_pos = t[k], py[k]
        data_length = k + 1
    if n_ttc == 0:
        return None
    return {"crossing_time": (current_time - t[0]) / 1000,
            "avg_TTC": sum_ttc / n_ttc,
            "avg_DST": sum_dst / data_length}


def walked_at_vehicle_pass(vy, py):
    """Distance the pedestrian has walked from the start of the drive when the vehicle
    reaches the conflict point. Large: pedestrian crossed first; small: vehicle first."""
    k = np.flatnonzero(vy >= 0)
    return abs(py[k[0]] - py[0]) if k.size else np.nan


def road_metrics(vy, py):
    """How far the pedestrian went into the road before the vehicle passed, or None."""
    k = np.flatnonzero(vy >= 0)
    if not k.size:
        return None
    walked = np.abs(py[: k[0] + 1] - py[0])
    return {"start_y": float(py[0]),
            "walked_at_pass": float(walked[-1]),
            "max_walked": float(walked.max()),
            "turned_back": float(walked.max() - walked[-1])}
