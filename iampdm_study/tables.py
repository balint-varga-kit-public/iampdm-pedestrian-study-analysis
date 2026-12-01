"""LaTeX tables of the paper (\\ml is the paper's macro for \\mathrm)."""
from . import config as cfg
from .stat_tests import fmt_p


def median_iqr_table(instruction, n, table) -> str:
    """Median and IQR per controller; table[(controller, metric)] = (median, iqr)."""
    title = cfg.INSTRUCTIONS[instruction]
    label = "tab:res_crossing" if instruction == "crossing" else "tab:res_remaining"
    lines = [r"\begin{table}[t!]", r"\centering",
             r"\caption{Median and interquartile range (IQR) of the objective metrics in case of \textit{" + title
             + r"} ($N=" + str(n) + r"$; per participant, mean over the valid repetitions)}",
             r"\label{" + label + "}",
             r"\begin{tabular}{|l|c|c|c|}", r"\hline",
             " & " + " & ".join(h for _, h in cfg.METRICS.values()) + r" \\", r"\hline\hline"]
    for c in cfg.CONTROLLERS:
        lines.append(r"$\mathrm{Mdn}_{\ml{" + c + "}}$ & "
                     + " & ".join(f"{table[(c, m)][0]:.2f}" for m in cfg.METRICS) + r" \\")
        lines.append(r"$\mathrm{IQR}_{\ml{" + c + "}}$ & "
                     + " & ".join(f"{table[(c, m)][1]:.2f}" for m in cfg.METRICS) + r" \\ \hline")
    lines += [r"\end{tabular}", r"\end{table}"]
    return "\n".join(lines) + "\n"


def stats_table(stats_rows) -> str:
    """Friedman and post-hoc results; stats_rows = [(scenario title, metric, paired_stats result)]."""
    lines = [r"\begin{table*}[t!]", r"\centering",
             r"\caption{Friedman tests ($df=2$) and Wilcoxon signed-rank post-hoc tests of the objective metrics. "
             r"Post-hoc cells: Holm-corrected $p$-value (effect size $r$).}",
             r"\label{tab:stats_objective}",
             r"\begin{tabular}{|l|l|c|c|c|c|c|c|c|}", r"\hline",
             r"Scenario & Metric & $N$ & $\chi^2$ & $p$ & $W$ & IAMPDM vs. NIA & RBDM vs. NIA & IAMPDM vs. RBDM \\",
             r"\hline\hline"]
    for title, metric, s in stats_rows:
        pairs = " & ".join(f"{fmt_p(s['pairs'][k][2])} ({s['pairs'][k][1]:.2f})"
                           for k in ("IAMPDM-NIA", "RBDM-NIA", "IAMPDM-RBDM"))
        lines.append(f"\\textit{{{title}}} & {cfg.METRICS[metric][1]} & {s['n']} & {s['chi2']:.2f} & "
                     f"{fmt_p(s['p'])} & {s['W']:.2f} & {pairs} \\\\ \\hline")
    lines += [r"\end{tabular}", r"\end{table*}"]
    return "\n".join(lines) + "\n"
