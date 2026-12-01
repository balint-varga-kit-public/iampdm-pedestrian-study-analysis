# Data availability

The analysis code is available in this repository (MIT license, see `LICENSE`).

The study data were recorded at WIVW GmbH within the joint project INITIATIVE and
are owned by WIVW. They are not part of this repository and cannot be made publicly
available due to data protection regulations.

## Access on request

The data are available on reasonable request from

Balint Varga, Institute of Control Systems (IRS), Karlsruhe Institute of Technology (KIT),
balint.varga2@kit.edu

Please state your name, institution and the intended use. Each request requires the
approval of WIVW GmbH.

If approved, you receive a reduced data set: the six columns used by the analysis,
one zip archive per participant (pseudonymous codes P01–P25), a description of the
columns (`DATA_README.md`) and checksums (`SHA256SUMS.txt`).

## Reproducing the results

```bash
pip install -r requirements.txt
python -m iampdm_study analyse --data-root <folder with the unzipped archives>
```

Without the study data, `python -m pytest` runs the code on synthetic data; this
checks the code but does not reproduce the results of the paper.

## Statement for the paper

> The analysis scripts are available at [https://github.com/balint-varga-kit-public/iampdm-pedestrian-study-analysis](https://github.com/balint-varga-kit-public/iampdm-pedestrian-study-analysis). The simulator data are
> owned by WIVW GmbH and cannot be made publicly available due to data protection
> regulations; they are available from the corresponding author upon reasonable
> request with the approval of WIVW GmbH.