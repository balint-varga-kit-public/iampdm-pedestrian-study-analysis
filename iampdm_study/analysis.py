"""Step `analyse`: objective results of the scenarios Delayed Crossing and Delayed Remaining.

For every participant, scenario and controller, T_end, the average TTC and the average
DST are computed per drive and averaged over the valid drives (unit of analysis =
participant). Then the scenario assignment is checked against the data, Friedman and
Wilcoxon signed-rank tests (Holm correction) are run, and box plots and LaTeX tables
are written to results/:

    0f_instruction_<crossing|not_crossing>_<metric>.pdf/.png   box plots
    res_table_v2crossing.tex, res_table_v2not_crossing.tex      median and IQR
    res_table_stats_objective.tex                               test results
    per_drive_metrics.csv, per_participant_metrics.csv          values used
    stats_objective.txt                                         report
"""
import numpy as np
import pandas as pd

from . import config as cfg
from . import plots, tables
from .drives import read_drives
from .metrics import drive_metrics, walked_at_vehicle_pass
from .stat_tests import paired_stats


def collect_drives(paths, participants, problems) -> pd.DataFrame:
    """One row per drive of the scenarios 3 and 4."""
    rows = []
    for p in participants:
        folder = paths.split / f"{p:02d}"
        files = sorted(f.name for f in folder.iterdir() if f.name.endswith(".asc")) if folder.is_dir() else []
        for scenario in ("scenario_3", "scenario_4"):
            remaining = scenario == f"scenario_{cfg.REMAINING_SCENARIO[p]}"
            for controller, label in cfg.CONTROLLERS.items():
                match = [f for f in files if f.startswith(scenario + "_") and f.endswith("_" + label + ".asc")]
                if len(match) != 1:
                    problems.append(f"P{p:02d} {scenario} {controller}: expected one file, found {match}")
                    continue
                for n, d in enumerate(read_drives(folder / match[0], problems), start=1):
                    m = drive_metrics(d["t"], d["vy"], d["vv"], d["py"])
                    valid = len(d["t"]) >= cfg.MIN_DRIVE_SAMPLES and d["vy"].max() >= 0 and m is not None
                    rows.append({"participant": p, "instruction": "not_crossing" if remaining else "crossing",
                                 "scenario_file": scenario, "controller": controller, "drive": n,
                                 "repetition": d["rep"], "samples": len(d["t"]), "valid": valid,
                                 "ped_pos_at_vehicle_pass": walked_at_vehicle_pass(d["vy"], d["py"]),
                                 **(m or {k: np.nan for k in cfg.METRICS})})
        print(f"read participant {p:02d}")
    if not rows:
        raise FileNotFoundError(f"no split files found in {paths.split}; run `split` first")
    return pd.DataFrame(rows)


def participant_means(valid) -> pd.DataFrame:
    keys = ["participant", "instruction", "controller"]
    return (valid.groupby(keys)[list(cfg.METRICS)].mean()
            .join(valid.groupby(keys).size().rename("n_drives"))
            .reset_index())


def scenario_check(valid, participants) -> list:
    """Compare the protocol (REMAINING_SCENARIO) with the pedestrian behaviour."""
    lines = ["Scenario check: median distance [m] the pedestrian had walked when the vehicle passed the conflict point",
             "(large = pedestrian crossed first = Delayed Crossing, small = Delayed Remaining)"]
    mismatch = []
    for p in participants:
        v = valid[valid["participant"] == p].groupby("scenario_file")["ped_pos_at_vehicle_pass"].median()
        m3, m4 = v.get("scenario_3", np.nan), v.get("scenario_4", np.nan)
        if p in cfg.EXCLUDED:
            status = "excluded"
        elif np.isnan(m3) or np.isnan(m4) or abs(m3 - m4) < 1.0:
            status = "unclear"
        else:
            from_data = 3 if m3 < m4 else 4
            status = "ok" if from_data == cfg.REMAINING_SCENARIO[p] else f"MISMATCH, data suggest {from_data}"
            if status != "ok":
                mismatch.append(p)
        lines.append(f"  P{p:02d}: scenario_3 {m3:6.2f} | scenario_4 {m4:6.2f} | "
                     f"remaining = scenario_{cfg.REMAINING_SCENARIO[p]} -> {status}")
    lines.append(f"  -> mismatch for participants {mismatch}" if mismatch else "  -> consistent with the data")
    return lines


def data_notes(drives, valid) -> list:
    """Blocks without exactly three valid drives and drives that are not used."""
    n_drives = valid.groupby(["participant", "scenario_file", "controller"]).size()
    notes = [f"P{p:02d} {s} {c}: {n} valid drive(s)"
             for (p, s, c), n in n_drives.items() if n != 3 and p not in cfg.EXCLUDED]
    notes += [f"P{r.participant:02d} {r.scenario_file} {r.controller} drive {r.drive} (repetition {r.repetition}, "
              f"{r.samples} samples): not used (aborted or vehicle did not pass)"
              for r in drives[~drives["valid"]].itertuples() if r.participant not in cfg.EXCLUDED]
    return notes


def compare_controllers(data, analysed, out_dir):
    """Statistics, box plots and median/IQR tables per scenario; returns (report, stats rows)."""
    report, stats_rows = [], []
    for instruction, title in cfg.INSTRUCTIONS.items():
        table, n_instr = {}, 0
        for metric, (ylabel, _) in cfg.METRICS.items():
            wide = data[data["instruction"] == instruction].pivot(index="participant", columns="controller",
                                                                 values=metric)
            wide = wide.reindex(index=analysed, columns=list(cfg.CONTROLLERS))
            complete = wide.dropna()                      # participants with valid data for all three
            n_instr = len(complete)
            values = [complete[c].to_numpy() for c in cfg.CONTROLLERS]     # NIA, RBDM, IAMPDM

            dropped = sorted(set(wide.index) - set(complete.index))
            if dropped:
                report.append(f"{instruction} / {metric}: participants {dropped} without valid data -> not included")
            s = paired_stats(*values)
            stats_rows.append((title, metric, s))
            report.append(f"{instruction} / {metric}: n={s['n']}, Friedman chi2={s['chi2']:.2f}, "
                          f"p={s['p']:.4f}, W={s['W']:.2f}")
            for k, (p, r, p_holm) in s["pairs"].items():
                report.append(f"   {k}: p={p:.4f}, p_Holm={p_holm:.4f}, r={r:.2f}")

            for c, v in zip(cfg.CONTROLLERS, values):
                q1, med, q3 = np.percentile(v, [25, 50, 75])
                table[(c, metric)] = (med, q3 - q1)
            plots.boxplot(values, list(cfg.CONTROLLERS), ylabel, out_dir / f"0f_instruction_{instruction}_{metric}")

        (out_dir / f"res_table_v2{instruction}.tex").write_text(tables.median_iqr_table(instruction, n_instr, table))
    return report, stats_rows


def run(paths, participants=cfg.PARTICIPANTS) -> int:
    out_dir = paths.results
    out_dir.mkdir(parents=True, exist_ok=True)
    plots.set_style()
    problems = []

    drives = collect_drives(paths, participants, problems)
    drives.round(4).to_csv(out_dir / "per_drive_metrics.csv", index=False)
    valid = drives[drives["valid"]]
    data = participant_means(valid)
    data.round(4).to_csv(out_dir / "per_participant_metrics.csv", index=False)

    print("\n" + "\n".join(scenario_check(valid, participants)))
    notes = data_notes(drives, valid)

    analysed = [p for p in participants if p not in cfg.EXCLUDED]
    data = data[data["participant"].isin(analysed)]
    report, stats_rows = compare_controllers(data, analysed, out_dir)
    (out_dir / "res_table_stats_objective.tex").write_text(tables.stats_table(stats_rows))

    report += ["", "Excluded from the objective analysis:"]
    report += [f"   P{p:02d}: {why}" for p, why in sorted(cfg.EXCLUDED.items())]
    if notes or problems:
        report += ["", "Notes on the data (blocks without exactly three valid drives, aborted drives, problems):"]
        report += ["   " + x for x in notes + problems]
    print("\n" + "\n".join(report))
    (out_dir / "stats_objective.txt").write_text("\n".join(report) + "\n")
    print(f"\nAll results written to {out_dir}")
    return 0
