"""Step `trajectory`: speed and pedestrian profiles of one participant for the paper figure.

For one participant and scenario (Delayed Crossing or Delayed Remaining), the vehicle
speed and the pedestrian position of each algorithm are interpolated on a grid of the
longitudinal vehicle position (default -55 m to 20 m in steps of 0.5 m), either for one
repetition (--drive 1, 2, 3) or as the mean over the valid repetitions (--drive mean).

Output (results/):
    trajectory_PNN_<instruction>_<drive>.dat   table for \\pgfplotstableread (columns as in the paper:
                                               Y vNLMPC vRule vHuman pNLMPC pRule pHuman; nan = no data)
    trajectory_PNN_<instruction>_<drive>.png   preview
    (<drive> = mean, drive1, drive2 or drive3, so the variants can be compared side by side)
"""
import numpy as np

from . import config as cfg
from .drives import read_drives

COLUMN = {"IAMPDM": "NLMPC", "RBDM": "Rule", "NIA": "Human"}       # names used in the paper's table
ORDER = ["IAMPDM", "RBDM", "NIA"]
CONFLICT_ZONE_M = (-25.5, 1.0)   # vehicle positions where a collision with the pedestrian is possible
ZONE_COLOR = "#f8d0d0"          # light red


def scenario_file(participant, instruction):
    remaining = cfg.REMAINING_SCENARIO[participant]
    return remaining if instruction == "not_crossing" else 7 - remaining      # the other of 3 and 4


def on_grid(drive, grid):
    """Vehicle speed and pedestrian position at the grid positions (nan outside the drive)."""
    y = np.maximum.accumulate(drive["vy"])           # forward drive: position never decreases
    inside = (grid >= y[0]) & (grid <= y[-1])
    speed = np.where(inside, np.interp(grid, y, drive["vv"]), np.nan)
    ped = np.where(inside, np.interp(grid, y, drive["py"]), np.nan)
    return speed, ped


def profiles(paths, participant, instruction, drive, grid):
    s = scenario_file(participant, instruction)
    out, problems = {}, []
    for name in ORDER:
        path = paths.split / f"{participant:02d}" / f"scenario_{s}_controlname_{cfg.CONTROLLERS[name]}.asc"
        drives = [d for d in read_drives(path, problems)
                  if len(d["t"]) >= cfg.MIN_DRIVE_SAMPLES and d["vy"].max() >= 0]
        if not drives:
            raise ValueError(f"{path}: no valid drive {problems}")
        if drive == "mean":
            speed, ped = zip(*(on_grid(d, grid) for d in drives))
            with np.errstate(all="ignore"):
                out[name] = (np.nanmean(speed, axis=0), np.nanmean(ped, axis=0))
            print(f"  {name}: mean of {len(drives)} drives ({path.name})")
        else:
            k = int(drive)
            if k > len(drives):
                raise ValueError(f"{path}: only {len(drives)} valid drive(s), --drive {k} not available")
            out[name] = on_grid(drives[k - 1], grid)
            print(f"  {name}: drive {k} (repetition {drives[k - 1]['rep']}) of {len(drives)} ({path.name})")
    return s, out


def write_table(path, grid, out):
    header = "Y " + " ".join(f"v{COLUMN[n]}" for n in ORDER) + " " + " ".join(f"p{COLUMN[n]}" for n in ORDER)
    lines = [header]
    for i, y in enumerate(grid):
        values = [out[n][0][i] for n in ORDER] + [out[n][1][i] for n in ORDER]
        lines.append(f"{y:.4f} " + " ".join("nan" if np.isnan(v) else f"{v:.4f}" for v in values))
    path.write_text("\n".join(lines) + "\n")


def preview(path, grid, out, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    style = {"IAMPDM": dict(color="#0072B2", ls="-"), "RBDM": dict(color="#D55E00", ls="--"),
             "NIA": dict(color="#009E73", ls="-.")}
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(6, 5), sharex=True)
    for ax in (top, bottom):
        ax.axvspan(*CONFLICT_ZONE_M, color=ZONE_COLOR, zorder=0, lw=0)
    for n in ORDER:
        top.plot(grid, out[n][0], lw=2, label=n, **style[n])
        bottom.plot(grid, out[n][1], lw=2, **style[n])
    top.set_ylabel("Vehicle speed in m/s")
    bottom.set_ylabel("Pedestrian position in m")
    bottom.set_xlabel("Longitudinal vehicle position in m")
    top.legend(frameon=False)
    top.text(sum(CONFLICT_ZONE_M) / 2, 0.97, "conflict zone", transform=top.get_xaxis_transform(),
                ha="center", va="top", fontsize=8, color="#b03030")
    top.set_title(title)
    for ax in (top, bottom):
        ax.grid(ls=":", alpha=0.5)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def run(paths, participant, instruction="crossing", drive="mean", start=-55.0, stop=20.0, step=0.5) -> int:
    grid = np.round(np.arange(start, stop + step / 2, step), 6)
    title = f"P{participant:02d} {cfg.INSTRUCTIONS[instruction]}"
    print(f"Trajectories of {title} (drive: {drive})")
    s, out = profiles(paths, participant, instruction, drive, grid)
    paths.results.mkdir(parents=True, exist_ok=True)
    tag = "mean" if drive == "mean" else f"drive{int(drive)}"
    stem = paths.results / f"trajectory_P{participant:02d}_{instruction}_{tag}"
    write_table(stem.with_suffix(".dat"), grid, out)
    preview(stem.with_suffix(".png"), grid, out, f"{title} (scenario file {s}, drive: {drive})")
    print(f"Written: {stem}.dat (paste between \\pgfplotstableread{{ and }}\\trajdata) and {stem}.png")
    return 0
