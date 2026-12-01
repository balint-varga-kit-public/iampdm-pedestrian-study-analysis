"""Step `release`: reduced data set for sharing (only with the approval of WIVW GmbH).

Keeps only the six columns used by the analysis (config.USED_COLUMNS), copies the
values unchanged, and packs one zip archive per participant:

    release/split_data_NN.zip   split_data/NN/scenario_<k>_controlname_<label>.asc
      or    study_data_NN.zip   study_data/NN.<part>.asc            (--source raw)
    release/participants.csv    protocol (Delayed Remaining = scenario 3 or 4), exclusions
    release/DATA_README.md      description of the files and columns
    release/SHA256SUMS.txt      checksums of all files

Unzipping the archives into an empty data root reproduces the results with
`analyse` (split data) or with `split` + `analyse` (raw data).
"""
import csv
import hashlib
import zipfile

from . import config as cfg
from .asc import column_indices, part_files

DATA_README = """# Reduced data set: pedestrian simulator study (IAMPDM, RBDM, NIA)

Recorded at the Wuerzburg Institute for Traffic Sciences (WIVW GmbH) within the joint
project INITIATIVE; processed with https://[[repository URL]].

Conditions of use: [[licence / conditions agreed with WIVW GmbH]]

## Files

{files}

* `participants.csv`: pseudonymous study code (as in the paper), scenario file that
  contains *Delayed Remaining* (the other of scenario 3/4 contains *Delayed Crossing*),
  exclusion from the objective analysis.
* `SHA256SUMS.txt`: checksums (`sha256sum -c SHA256SUMS.txt`).

## Columns (values as recorded; all other columns of the recordings removed)

| column | description |
|--------|-------------|
| `Messzeitpunkt` | time of the sample [ms] |
| `Vehicle.Y` | position of the vehicle along its path [m]; conflict point at 0 |
| `Vehicle.v` | speed of the vehicle (used in m/s by the metrics) |
| `nlme.ped_y` | position of the pedestrian across the road [m]; 0 = start position at the edge of the lane |
| `Switchbox.repetitions` | repetition of the drive (1-3; 0 = not part of a drive) |
| `Switchbox.active` | decision-making algorithm: `human_based` = NIA, `rule_based` = RBDM, `Non_linear_mpc` = IAMPDM |

Scenarios 1 and 2 were not analysed in the paper.
"""

FILES_SPLIT = ("* `split_data_NN.zip`: `split_data/NN/scenario_<k>_controlname_<algorithm>.asc`, "
               "one file per participant NN, scenario k = 1-4 and algorithm.")
FILES_RAW = ("* `study_data_NN.zip`: `study_data/NN.<part>.asc`, the raw recordings of participant NN "
             "(several parts if the recording was interrupted).")


def reduced_lines(path, columns):
    """Lines of `path` with only `columns` (values unchanged; missing fields stay empty)."""
    with open(path, "r") as f:
        header = f.readline()
        idx = list(column_indices(header, columns, path).values())
        yield ",".join(columns) + "\n"
        for line in f:
            data = line.rstrip("\r\n").split(",")
            yield ",".join(data[i] if i < len(data) else "" for i in idx) + "\n"


def human(n_bytes):
    return f"{n_bytes / 1e9:.2f} GB" if n_bytes >= 1e9 else f"{n_bytes / 1e6:.1f} MB"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def source_files(paths, source, participant):
    """(file, name inside the archive) for one participant."""
    if source == "split":
        folder = paths.split / f"{participant:02d}"
        return [(f, f"split_data/{participant:02d}/{f.name}") for f in sorted(folder.glob("scenario_*.asc"))]
    return [(f, f"study_data/{f.name}") for f in part_files(paths.raw, participant)]


def run(paths, source="split", participants=cfg.PARTICIPANTS, out_dir=None) -> int:
    out_dir = out_dir or paths.release
    out_dir.mkdir(parents=True, exist_ok=True)
    size_in = size_out = 0
    written = []
    for p in participants:
        files = source_files(paths, source, p)
        if not files:
            print(f"P{p:02d}: no files found -> skipped")
            continue
        archive = out_dir / f"{'split' if source == 'split' else 'study'}_data_{p:02d}.zip"
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for path, name in files:
                size_in += path.stat().st_size
                with z.open(name, "w") as out:
                    for line in reduced_lines(path, cfg.USED_COLUMNS):
                        out.write(line.encode())
        size_out += archive.stat().st_size
        written.append(archive)
        print(f"P{p:02d}: {archive.name} ({human(archive.stat().st_size)})")

    with open(out_dir / "participants.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["participant", "delayed_remaining_scenario", "excluded_from_objective_analysis"])
        for p in participants:
            w.writerow([f"P{p:02d}", cfg.REMAINING_SCENARIO[p], cfg.EXCLUDED.get(p, "")])
    (out_dir / "DATA_README.md").write_text(DATA_README.format(files=FILES_SPLIT if source == "split" else FILES_RAW))

    names = written + [out_dir / "participants.csv", out_dir / "DATA_README.md"]
    (out_dir / "SHA256SUMS.txt").write_text("".join(f"{sha256(f)}  {f.name}\n" for f in names))
    print(f"\n{len(written)} archives: {human(size_in)} of recordings -> {human(size_out)} "
          f"(only the columns {', '.join(cfg.USED_COLUMNS)})")
    print(f"Release written to {out_dir}. Share it only with the approval of WIVW GmbH.")
    return 0
