# Data availability

The recordings of the pedestrian simulator study were made at WIVW GmbH within the
joint project INITIATIVE and are owned by WIVW. They are **not** part of this
repository. Sharing them, or data derived from them (split files, metrics per drive),
requires the approval of WIVW GmbH and must be covered by the participants' consent.

`.gitignore` excludes `data/`, `*.asc`, `results/` and `release/`, so that study data
cannot be committed by accident.

## Reduced data set

With the approval of WIVW, `python -m iampdm_study release --data-root <data root>`
creates a reduced data set in `<data root>/release/`:

* only the six columns used by the analysis (time, vehicle position and speed,
  pedestrian position, repetition, algorithm), values unchanged;
* one zip archive per participant (`split_data_NN.zip`, or `study_data_NN.zip` with
  `--source raw`), `participants.csv` (protocol, exclusions), `DATA_README.md`
  (columns) and `SHA256SUMS.txt`;
* pseudonymous study codes (P01, …) as in the paper; the key to the persons is held
  by WIVW only.

Unzipping the archives into an empty data root and running `analyse` (split data) or
`split` and `analyse` (raw data) reproduces all objective results of the paper.

Before publishing, fill in the placeholders in `release/DATA_README.md` (repository
URL, conditions of use) and check that no column contains dates or other
identifying information.

## Statement for the paper

If the data set is deposited (e.g. RADAR4KIT or Zenodo, with open or restricted access):

> The analysis scripts are available at [[repository URL]]. The processed simulator
> data are available at [[DOI]] [[under restricted access / under the licence ...]]
> with the approval of WIVW GmbH.

Otherwise:

> The analysis scripts are available at [[repository URL]]. The simulator data are
> owned by WIVW GmbH and cannot be made publicly available due to data protection
> regulations; access may be granted upon reasonable request to the corresponding
> author with the approval of WIVW GmbH.
