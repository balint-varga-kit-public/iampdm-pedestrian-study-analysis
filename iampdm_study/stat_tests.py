"""Friedman test with Wilcoxon signed-rank post-hoc tests (Holm correction)."""
import numpy as np
from scipy.stats import friedmanchisquare, norm, wilcoxon

PAIRS = {"IAMPDM-NIA": (2, 0), "RBDM-NIA": (1, 0), "IAMPDM-RBDM": (2, 1)}


def paired_stats(nia, rbdm, iampdm):
    """Within-subject comparison of the three controllers (complete cases only).

    Returns n, Friedman chi2 and p, Kendall's W, and per pair [p, r, p_Holm] with the
    effect size r = z / sqrt(n of non-zero differences).
    """
    X = np.column_stack([nia, rbdm, iampdm]).astype(float)
    X = X[~np.isnan(X).any(axis=1)]
    n = len(X)
    chi2, p_f = friedmanchisquare(X[:, 0], X[:, 1], X[:, 2])
    W = chi2 / (n * 2)                                       # Kendall's W
    res = {}
    for name, (a, b) in PAIRS.items():
        p = wilcoxon(X[:, a], X[:, b], method="approx").pvalue
        r = norm.isf(p / 2) / np.sqrt(np.count_nonzero(X[:, a] - X[:, b]))
        res[name] = [p, r]
    running = 0.0                                            # Holm correction
    for i, k in enumerate(sorted(res, key=lambda k: res[k][0])):
        running = max(running, min(1.0, (len(res) - i) * res[k][0]))
        res[k].append(running)
    return {"n": n, "chi2": chi2, "p": p_f, "W": W, "pairs": res}


def fmt_p(p):
    return r"$<$0.001" if p < 0.001 else f"{p:.3f}"
