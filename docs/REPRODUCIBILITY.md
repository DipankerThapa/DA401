# Reproducing the analysis

## Tested environment and scope

The portfolio verification on December 23, 2026 used an isolated Python **3.9.6** environment on macOS, with NumPy 2.0.2, pandas 2.3.3, SciPy 1.13.1 and matplotlib 3.9.4. `requirements.txt` pins these direct dependencies; `requirements-lock.txt` records the full installed environment. This lock is an environment record, not a guarantee for every Python version or operating system. `pip check` reported no broken requirements.

The original R workflow completed with **R 4.6.1, MASS 7.3-65 and jsonlite 2.0.0**. R PNG devices select Cairo if available, then Quartz/platform fallback. No statistical calculations were changed for portability.

## Installation and execution

From the repository root:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
.venv/bin/python -m pip check
.venv/bin/python -m unittest discover -s code -p 'test_*.py'
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python code/final_analysis/analyze.py --output results/run-1
.venv/bin/python code/final_analysis/validate.py results/run-1
```

On Windows use `.venv\Scripts\python.exe`. Choose a new output directory for every run. The default is `results/final-analysis`; a nonempty directory is refused. Source, reference and archive directories are rejected, including paths resolving to them through symlinks. Validation writes its check reports into the selected run and can be repeated there; it does not modify the reference files.

The optional first positional input to `analyze.py` is a cohort CSV/gzip. It must satisfy the fixed research cohort invariants; this is not a generic model for arbitrary replacement datasets. `run_manifest.json` records Python/package versions and input hashes. If matplotlib's default cache is not writable, it uses a temporary cache; alternatively set `MPLCONFIGDIR` to a writable local directory.

## Inputs and outputs

| Result | Input/calculation | Output in the new run |
| --- | --- | --- |
| Grade distributions | Included derived cohort | `grade_counts.csv`, `fig1.png` |
| Generalized ordinal figure | Archived `data/partial_po/tables/cutoff_cue_associations.csv` | `fig2.png` — plotted, not refitted by Python |
| Separate binary models | Cohort, category/cutoff fits | `binary_cutoffs.csv` |
| Yogurt sensitivity | Firth fit and profile limits | `yogurt_firth.csv` |
| Nutrient contrasts, HC3, brand/CR1, additive BH | Cohort, outcome-specific available cases | `nutrients.csv`, `fig3.png` |
| Joint interaction tests | HC3 Wald tests | `interaction_tests.csv` |
| Flagged-value sensitivities | Explicit scenarios in supplied research code | `flag_sensitivity.csv` |
| Independent checks | Cohort and conditional scoring input | `validation.csv`, `grade_comparisons.csv`, `wald_reference_comparison.csv`, `verification.json` |

The six principal CSVs are compared with unchanged [reference files](../data/final_analysis/reference), using relative tolerance 1e-5 and absolute tolerance 1e-7. Missing-value patterns and structure must agree. The reference SHA-256 manifest is checked. The validator also independently recalculates grade counts, cohort sizes, interaction variances and selected numerical targets. Those target checks validate the analysis; they are not inputs used to estimate its results.

## Original descriptive and R workflow

Install R and its MASS and jsonlite packages separately. For example, in R: `install.packages(c("MASS", "jsonlite"))`, subject to compatibility with your R version. Then:

```sh
.venv/bin/python code/reproduce_legacy.py --output results/ordinal-run-1
```

The runner creates a minimal copy containing top-level scripts and the two published derived inputs, with no archived models or completed review sheets. It runs, in order:

1. `descriptive_stage.py` — descriptives and blank sampling instruments.
2. `early_inference.R` — proportional-odds fits and expected-information diagnostics.
3. `partial_po.R` — exploratory generalized fits and boundary checks.
4. `plot_partial_po.R` — plots the regenerated cutoff estimates.

Each step has a log in the new run directory. R fitting objects and additional diagnostics stay in that isolated copy. Avoid running the original stage scripts directly in the only copy of archived results. Descriptive sampling explicitly refuses to replace existing reviewer CSVs. Successful execution does not resolve the generalized model's nonregular inference.

## Actual verification

The five existing scoring tests and nine new validation/output-protection tests passed. The revised analysis and independent validator completed; all six reference CSV comparisons passed. The four-stage legacy workflow completed in a newly created minimal copy. See [portfolio version notes](PORTFOLIO_UPDATE.md) for the distinction between this run and the imported December 13 historical audit.

## What cannot be reconstructed from a checkout

The original source reconstruction requires the fixed export, saved category/label taxonomies, and seven historical auxiliary files enumerated in [data/README.md](../data/README.md). A current Open Food Facts download is not a valid replacement for the pinned September 24 snapshot. Optional live image/API checks are outside the reproduced workflow and were not executed.

Completed manual-review sheets and reconciled repeat assessments are not authenticated or supplied publicly. Manuscript-reported aggregates therefore do not constitute independently reproducible image validation. Conditional score agreement does not establish a verified Nutri-Score algorithm version. The revised quantitative analysis is reproducible from included derived materials; full raw-source and manual-review reproducibility is not claimed.

Product data attribution: Open Food Facts contributors, [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
