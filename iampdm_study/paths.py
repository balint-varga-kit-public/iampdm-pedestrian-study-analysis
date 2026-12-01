"""Folder layout of the data root.

    <data root>/study_data/   raw recordings NN.1.asc, NN.2.asc, ...   (input)
    <data root>/split_data/   NN/scenario_<k>_controlname_<label>.asc   (written by `split`)
    <data root>/results/      tables, figures, CSV files                (written by `analyse`, `road-check`)
    <data root>/release/      reduced data set for sharing              (written by `release`)

The data root is taken from --data-root, else from the environment variable
IAMPDM_DATA_ROOT, else it is the folder data/ of this repository. All outputs stay
inside the data root, so no study data end up in the repository by accident.
"""
import os
from dataclasses import dataclass
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parent.parent
ENV_VAR = "IAMPDM_DATA_ROOT"


@dataclass(frozen=True)
class Paths:
    root: Path

    @property
    def raw(self) -> Path:
        return self.root / "study_data"

    @property
    def split(self) -> Path:
        return self.root / "split_data"

    @property
    def results(self) -> Path:
        return self.root / "results"

    @property
    def release(self) -> Path:
        return self.root / "release"


def resolve(data_root=None) -> Paths:
    root = data_root or os.environ.get(ENV_VAR) or REPO_DIR / "data"
    return Paths(Path(root).expanduser().resolve())
