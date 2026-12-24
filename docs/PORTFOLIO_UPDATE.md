# Version and preservation notes

The December 2026 portfolio integration preserves both existing Git histories and incorporates a newer local final-analysis supplement. No statistical estimator, cohort value, reference CSV, or existing figure was changed for presentation.

The earlier `main` tree contained starter materials; `Dipanker_First` contained the substantive research. The analysis branch was nine commits ahead and one merge commit behind `main`; the main-only merge had no unique tree changes relative to their common ancestor. A merge commit on an isolated review branch preserves both parent histories. Three deletions already present on the analysis branch are carried forward: `.DS_Store`, the unrelated `code/Linear_regression.R` starter, and `data/mydata.csv`. They remain recoverable from history.

## Which account of the research is current?

The newer local supplement makes fully interacted nutrient models primary and additive models supplementary. It includes brand clustering, flagged-value checks and the yogurt Firth sensitivity. Earlier reports remain evidence of earlier stages, not the final priority of analyses.

The original plan described two reviewers. Actual image assessment used one reviewer and a repeated 32-product subset assessed by the same reviewer. Completed sheets have not been authenticated for public reconstruction. Manuscript-only image counts are not independently verified by this repository.

Earlier November reports used t-reference intervals and F-reference interaction tests. The revised Python supplement uses normal intervals and chi-square Wald references. Those are existing research revisions, not changes introduced by the portfolio work; the [analysis guide](ANALYSIS_GUIDE.md) explains the distinction. Conditional scoring is still not verified harmonization.

`FINAL_UPDATE_AUDIT.md` and `data/final_analysis/r_verification/` were imported as historical records of the earlier local update. They must not be read as the execution log for this portfolio integration. The [reproduction guide](REPRODUCIBILITY.md) identifies current checks.

## Engineering changes

New runs use empty output directories and reject source/archive destinations. Cohort validation fails early on changed identifiers, counts, grades or cue coding. A minimal-copy runner isolates the old scripts, and existing reviewer sheets are never replaced by descriptive sampling. R plotting chooses an available device instead of requiring macOS Quartz. Direct Python versions are pinned, with a full tested lock and per-run input hashes/package versions. These changes protect research artifacts and help diagnose mismatched environments without changing calculations.
