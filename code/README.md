# Analysis code

Start with the [reproduction guide](../docs/REPRODUCIBILITY.md). Run commands from the repository root.

| Stage | Scripts | Availability |
| --- | --- | --- |
| Historical source inspection and cleaning | `inspect_off.py`, `off_feasibility.py`, `clean_off.py` | Requires the pinned raw export, taxonomies and auxiliary inputs listed in the data guide |
| Nutri-Score arithmetic and feasibility | `nutriscore2023.py`, `test_nutriscore2023.py`, `check_nutriscore_feasibility.py` | Five arithmetic tests run offline; historical feasibility reconstruction has additional inputs |
| Revised analysis | `final_analysis/analyze.py`, `diagnostics.py` | Included derived inputs; fresh output directory required |
| Result verification | `final_analysis/validate.py` | Run after revised analysis; compares references and independent calculations |
| Original ordinal workflow | `descriptive_stage.py`, `early_inference.R`, `partial_po.R`, `plot_partial_po.R` | Run through `reproduce_legacy.py` to protect archived results |
| Safety | `workflow_safety.py` | Cohort invariants, output paths and review-sheet protection |

The legacy runner copies only scripts and the two included derived datasets into a new directory. Direct historical scripts otherwise write to stage-specific paths; use the runner. Descriptive sampling refuses to replace any existing `reviewer_*.csv`, including partially completed work. The sampling design was planned for multiple reviewers; actual assessment used one reviewer twice.

R plotting now selects Cairo where available, with Quartz/platform fallback. R requires MASS and jsonlite. Numerical methods are unchanged.

`check_off_images.py` is an optional historical live API/image utility, outside offline reproduction. Current responses must not replace fixed-snapshot nutrients or manual review evidence. It was not run during the portfolio update.
