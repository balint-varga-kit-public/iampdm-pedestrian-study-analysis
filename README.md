# Analysis scripts: pedestrian simulator study (IAMPDM, RBDM, NIA)

Data analysis of the pedestrian simulator study in

> B. Varga, T. Brand, M. Schmitz, E. Hashemi: *Interaction-Aware Model Predictive
> Decision-Making for Socially-Compliant Autonomous Driving in Mixed Urban Traffic
> Scenarios.* Transportation Engineering (under review).

25 participants interacted as pedestrians with an automated vehicle controlled by
three decision-making algorithms: IAMPDM (interaction-aware model predictive),
RBDM (rule-based) and NIA (non-interactive baseline). The study was conducted at
WIVW GmbH within the joint project INITIATIVE. **The study data are not part of
this repository**, see [DATA_AVAILABILITY.md](DATA_AVAILABILITY.md).

## Installation

Python 3.9 or newer:

```bash
pip install -r requirements.txt
```

## Usage

Put the raw recordings (`01.1.asc`, …, `04.2.asc`, …) into `<data root>/study_data/` and run

```bash
python -m iampdm_study all --data-root <data root>
```

or the steps one by one (`python -m iampdm_study <step> --data-root <data root>`):

| Step | Does | Output in `<data root>/` |
|------|------|--------------------------|
| `split` | splits the recordings into drives, controller blocks and scenarios | `split_data/NN/scenario_<k>_controlname_<algorithm>.asc`, `split_data/block_check.csv` |
| `analyse` | metrics, scenario check, statistics, figures and tables of the paper | `results/`: `res_table_v2crossing.tex`, `res_table_v2not_crossing.tex`, `res_table_stats_objective.tex`, `0f_instruction_*.pdf`, `per_drive_metrics.csv`, `per_participant_metrics.csv`, `stats_objective.txt` |
| `road-check` | how far the pedestrians went into the road (descriptive) | `results/pedestrian_road_check.csv`, `.txt` |
| `trajectory` | speed and pedestrian profiles of one participant for the trajectory figure (`--participant 22 --drive mean`, or `--drive 1`, `2`, `3`) | `results/trajectory_P22_crossing_<drive>.dat`, `.png` |
| `release` | reduced data set for sharing (only with the approval of WIVW) | `release/` |

Without `--data-root`, the environment variable `IAMPDM_DATA_ROOT` or the folder
`data/` is used. All outputs stay inside the data root. Study-specific settings
(protocol, exclusions, dropped blocks, thresholds) are in
[`iampdm_study/config.py`](iampdm_study/config.py).

**Without the study data**, the pipeline can be run on synthetic recordings:

```bash
python tests/synthetic_data.py demo_data
python -m iampdm_study all --data-root demo_data
python -m pytest        # unit tests and an end-to-end test on synthetic data
```

## Method in brief

1. **split** – A drive ends when `Vehicle.Y` drops by 20–30 m; a controller block
   (three drives) ends with repetition 3. Each scenario was driven with the three
   algorithms in a row, so blocks 1–3 form scenario 1, blocks 4–6 scenario 2, etc.
   Aborted or repeated blocks are dropped before numbering (P03, P09); interrupted
   recordings are read in all parts (P04). The assignment is checked against the
   pedestrian behaviour (crossed first / remained) in every block.
2. **analyse** – Per drive: completion time *T*<sub>end</sub>, average TTC and average
   DST. Unit of analysis: participant (mean over the valid drives). Scenarios
   *Delayed Crossing* and *Delayed Remaining* (protocol: `REMAINING_SCENARIO`) are
   compared with Friedman tests (Kendall's *W*) and Wilcoxon signed-rank post-hoc
   tests with Holm correction (effect size *r*); complete cases, no outlier removal.
   P21 is excluded (technical problems).

The subjective ratings (Q2) are listed in Appendix B of the paper and were tested
in the same way (Friedman, Wilcoxon signed-rank with Holm correction).

**Changes compared with the first version of the paper:** the first splitting script
changed the scenario with every block, which assigned drives to wrong scenarios; the
corrected assignment agrees with the protocol and the pedestrian behaviour for all
participants. Paired tests replace Kruskal–Wallis and Mann–Whitney tests, and no
outliers are removed.

## Repository structure

```
iampdm_study/        the package (python -m iampdm_study <step>)
  config.py          study settings: protocol, exclusions, dropped blocks, thresholds
  paths.py           folder layout of the data root
  asc.py             reading the recordings
  blocks.py          drives and controller blocks in the raw recordings
  assignment.py      scenario assignment and its checks
  split.py           step split
  drives.py          drives in the split files
  metrics.py         T_end, TTC, DST, walked distance of the pedestrian
  stat_tests.py      Friedman, Wilcoxon, Holm
  analysis.py        step analyse
  tables.py, plots.py  LaTeX tables and box plots of the paper
  road_check.py      step road-check
  trajectory.py      step trajectory
  release.py         step release
tests/               synthetic recordings and tests (no study data)
```

## Citation and license

Please cite the article above ([CITATION.cff](CITATION.cff)). The scripts are
licensed under the MIT license ([LICENSE](LICENSE)); the license does not cover the
study data.