"""Box plots of the objective metrics (style as in the paper)."""
import logging
import shutil

import matplotlib

matplotlib.use("Agg")                      # files only, no window
import matplotlib.pyplot as plt            # noqa: E402

logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)


def set_style():
    plt.rcParams.update({
        "text.usetex": shutil.which("latex") is not None and shutil.which("dvipng") is not None,
        "font.family": "serif",
        "font.serif": ["Times", "Times New Roman", "DejaVu Serif"],
        "font.size": 20,
        "font.weight": "bold",
        "axes.labelweight": "bold",
    })


def boxplot(values, labels, ylabel, path_stem):
    """Write path_stem.pdf and path_stem.png."""
    fig, ax = plt.subplots()
    ax.grid()
    ax.boxplot(values, boxprops=dict(linewidth=2), whiskerprops=dict(linewidth=2),
               capprops=dict(linewidth=2), medianprops=dict(linewidth=2),
               flierprops=dict(marker="o", markerfacecolor="red", alpha=0.75, markersize=5))
    ax.set_xticks(range(1, len(labels) + 1))
    ax.set_xticklabels(labels)
    ax.set_ylabel(ylabel)
    fig.tight_layout()
    fig.savefig(f"{path_stem}.pdf", bbox_inches="tight")
    fig.savefig(f"{path_stem}.png", bbox_inches="tight", dpi=200)
    plt.close(fig)
