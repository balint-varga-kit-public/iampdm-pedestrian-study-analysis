"""Controller blocks in the raw recordings.

A drive ends when Vehicle.Y drops by 20-30 m. Samples are written again after the
vehicle reset (drop of more than 60 m). A controller block ends when a drive with
repetition 3 ends. Every recording part starts a new block, so an interrupted block
is not continued in the next part.

For every drive, the distance the pedestrian had walked when the vehicle reached the
conflict point (Vehicle.Y >= 0) is stored; it shows whether the pedestrian crossed
first (C) or remained (R) and is used to check the scenario assignment.
"""
import statistics
from dataclasses import dataclass, field

from . import config as cfg
from .asc import column_indices


@dataclass
class Block:
    part: int                                    # recording part (1 = NN.1.asc, ...)
    lines: list = field(default_factory=list)    # raw lines written to the split files
    ends: list = field(default_factory=list)     # (repetition, controller label) of every finished drive
    walked: list = field(default_factory=list)   # walked distance of the pedestrian per drive [m]
    number: int = 0                              # 1-based, in recording order
    status: str = ""                             # empty = kept, otherwise why the block is dropped
    scenario: int = 0                            # assigned scenario (kept blocks only)

    @property
    def controller(self):
        """Controller of the drive that finished the block (repetition 3)."""
        for rep, ctrl in reversed(self.ends):
            if rep == 3:
                return ctrl
        return None

    @property
    def repetitions(self) -> list:
        return [rep for rep, _ in self.ends]

    @property
    def mixed(self) -> bool:
        return len({ctrl for _, ctrl in self.ends}) > 1

    @property
    def walked_median(self):
        return statistics.median(self.walked) if self.walked else None

    @property
    def label(self) -> str:
        """C = pedestrian crossed first, R = pedestrian remained, ? = no drive."""
        if self.walked_median is None:
            return "?"
        return "C" if self.walked_median > cfg.CROSSED_M else "R"


def read_blocks(files):
    """Read all recording parts of one participant; return (header line, blocks)."""
    header, blocks = None, []
    lo, hi = cfg.DRIVE_END_DROP_M

    for part, path in enumerate(files, start=1):
        if blocks and blocks[-1].lines:
            blocks.append(Block(part))
        elif blocks:
            blocks[-1].part = part
        else:
            blocks.append(Block(part))

        adding, prev_y = True, None
        py0 = walked = None        # pedestrian start position / walked distance of the current drive
        skipped = 0

        with open(path, "r") as infile:
            for line_number, line in enumerate(infile):
                data = line.strip().split(",")
                if line_number == 0:
                    idx = column_indices(line, [cfg.VEH_Y, cfg.REPETITION, cfg.CONTROLLER, cfg.PED_Y], path)
                    if header is None:
                        header = line
                    continue
                if line_number == 1:                 # first data line is skipped
                    continue
                try:
                    veh_y = float(data[idx[cfg.VEH_Y]])
                    rep = int(data[idx[cfg.REPETITION]].strip().split(".")[0])
                    ctrl = data[idx[cfg.CONTROLLER]].strip()
                    py = float(data[idx[cfg.PED_Y]])
                except (ValueError, IndexError):
                    skipped += 1
                    continue

                if prev_y is None:
                    prev_y = veh_y

                if rep != 0 and adding:
                    blocks[-1].lines.append(line)
                    if py0 is None:
                        py0 = py
                    if walked is None and veh_y >= 0:
                        walked = abs(py - py0)

                if veh_y - prev_y < -cfg.RESET_JUMP_M:       # vehicle reset: next drive starts
                    adding = True
                    py0 = walked = None

                if lo < prev_y - veh_y < hi:                  # drive finished
                    adding = False
                    blocks[-1].ends.append((rep, ctrl))
                    if walked is not None:
                        blocks[-1].walked.append(walked)
                    py0 = walked = None
                    if rep == 3:                              # block finished
                        blocks.append(Block(part))

                prev_y = veh_y

        if skipped:
            print(f"  {path.name}: {skipped} invalid line(s) skipped")

    blocks = [b for b in blocks if b.lines or b.ends]
    for number, b in enumerate(blocks, start=1):
        b.number = number
    return header, blocks
