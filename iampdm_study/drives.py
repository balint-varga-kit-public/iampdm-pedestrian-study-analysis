"""Drives in a split file (one participant, scenario and controller)."""
import numpy as np
import pandas as pd

from . import config as cfg

COLUMNS = [cfg.TIME, cfg.VEH_Y, cfg.VEH_V, cfg.PED_Y, cfg.REPETITION]


def read_drives(path, problems):
    """List of drives (forward part only): dicts with rep and the arrays t, vy, vv, py.

    A new drive starts at a hard boundary (vehicle reset, gap or reversal in time) or at
    a soft boundary (the repetition number changes). After a reset the repetition
    counter switches a few samples late; such a short piece belongs to the FOLLOWING
    drive and is merged into it. Problems are appended to `problems`.
    """
    try:
        d = pd.read_csv(path, dtype=str)
    except pd.errors.EmptyDataError:
        problems.append(f"{path}: empty file")
        return []
    d.columns = [str(c).strip() for c in d.columns]
    missing = [c for c in COLUMNS if c not in d.columns]
    if missing:
        problems.append(f"{path}: columns {missing} not found")
        return []
    d = d[COLUMNS].apply(lambda c: pd.to_numeric(c.str.strip(), errors="coerce")).dropna()
    if d.empty:
        problems.append(f"{path}: no data (header only)")
        return []

    y, rep, t = (d[c].to_numpy() for c in (cfg.VEH_Y, cfg.REPETITION, cfg.TIME))
    dt = np.diff(t)
    hard = (np.diff(y) < -cfg.DRIVE_RESET_M) | (dt > cfg.MAX_TIME_GAP_MS) | (dt < 0)
    soft = np.diff(np.round(rep)) != 0
    cuts = np.flatnonzero(hard | soft) + 1
    pieces = np.split(np.arange(len(d)), cuts)

    merged, carry = [], None
    for i, idx in enumerate(pieces):
        if carry is not None:
            idx, carry = np.r_[carry, idx], None
        next_is_soft = i + 1 < len(pieces) and not hard[cuts[i] - 1]
        if len(idx) < cfg.MIN_DRIVE_SAMPLES and next_is_soft:
            carry = idx
            continue
        merged.append(idx)

    drives = []
    for idx in merged:
        if len(idx) < cfg.MIN_DRIVE_SAMPLES:              # leftover fragment, no drive
            continue
        s = d.iloc[idx]
        s = s.iloc[: int(np.argmax(s[cfg.VEH_Y].to_numpy())) + 1]      # forward drive only
        drives.append({"rep": int(round(s[cfg.REPETITION].iloc[-1])),
                       "t": s[cfg.TIME].to_numpy(float), "vy": s[cfg.VEH_Y].to_numpy(float),
                       "vv": s[cfg.VEH_V].to_numpy(float), "py": s[cfg.PED_Y].to_numpy(float)})
    return drives
