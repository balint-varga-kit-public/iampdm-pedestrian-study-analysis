"""Reading the simulator recordings (.asc: comma separated, one header line)."""
import re
from pathlib import Path


def part_files(raw_dir: Path, participant: int) -> list:
    """All recording parts NN.1.asc, NN.2.asc, ... of one participant, in part order."""
    pattern = re.compile(rf"{participant:02d}\.(\d+)\.asc$")
    parts = []
    for f in Path(raw_dir).glob(f"{participant:02d}.*.asc"):
        m = pattern.match(f.name)
        if m:
            parts.append((int(m.group(1)), f))
    return [f for _, f in sorted(parts)]


def column_indices(header: str, names, source="") -> dict:
    """Index of every column in `names`; error if one is missing."""
    columns = [c.strip() for c in header.strip().split(",")]
    missing = [n for n in names if n not in columns]
    if missing:
        raise ValueError(f"{source}: column(s) {missing} not found in the header")
    return {n: columns.index(n) for n in names}
