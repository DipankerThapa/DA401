# Food Marketing Claims and Nutritional Quality

**An observational analysis of 17,275 packaged foods using Python and R.**

Dipanker Siddhi Thapa · Computer Science and Data Analytics · Denison University

## 1. Project Overview

Healthier-sounding food marketing does not necessarily mean a product has a favorable overall nutritional rating. This capstone builds a validated analytical dataset from Open Food Facts and compares recorded organic and no-added-sugar tags with Nutri-Score grades across four food categories.

The work combines data cleaning, reproducible analysis, statistical diagnostics and visual communication. A central result illustrates why both relative comparisons and absolute nutritional quality matter: **42.5% of bars with a recorded no-added-sugar tag received D/E, compared with 76.5% of bars without that recorded tag.**

[Reproduce the analysis](docs/REPRODUCIBILITY.md) · [Model specifications](docs/ANALYSIS_GUIDE.md) · [Data dictionary](docs/DATA_DICTIONARY.md)

## 2. Research Question

Are recorded organic and no-added-sugar tags associated with nutritional quality, and do those associations differ across breakfast cereals, yogurts, bars and packaged snacks?

## 3. Key Findings

| Evidence | Finding | Interpretation |
| --- | --- | --- |
| Descriptive | D/E among no-added-sugar-tagged bars: **37/87 (42.5%)**; untagged bars: **806/1,053 (76.5%)** | A more favorable comparison still leaves a substantial share with less favorable grades. |
| Descriptive | D/E among organic-tagged bars: **219/303 (72.3%)**; untagged bars: **624/837 (74.6%)** | Organic status alone has little descriptive separation in this category. |
| Exploratory ordinal model | No-added-sugar associations favor better grades at every estimable joint-model cutoff; organic associations vary by category and cutoff. | Singular information and separated yogurt comparisons limit inference. |
| Primary nutrient models | No-added-sugar cereal and yogurt sugar differences are negative at both organic-tag levels; bar and snack comparisons depend on the other tag. | Category and overlapping tags matter; a single pooled comparison hides differences. |

These are observational associations. An absent recorded tag is not proof that the package lacks the claim or characteristic.

## 4. Data Sources

The fixed September 24, 2026 **Open Food Facts** export supplies the product records. The included cohort covers products recorded as sold in France:

| Category | Products |
| --- | ---: |
| Breakfast cereals | 4,740 |
| Yogurts | 5,363 |
| Bars | 1,140 |
| Packaged snacks | 6,032 |
| **Total unique products** | **17,275** |

The repository includes the derived cohort and conditional scoring data. The original export and some historical auxiliary inputs are not included. This convenience sample is not sales-weighted or nationally representative. See [data availability](data/README.md).

## 5. Data Cleaning and Validation

The retained pipeline defines category membership and recorded cues, preserves product identifiers as strings, cleans nutrient fields and records feasibility of conditional Nutri-Score recomputation. Missing nutrient values remain missing; they are not replaced with zero or current API values.

Before modeling, validation checks unique nonmissing product identifiers, exact category counts, valid A–E grades and binary cue coding. Five existing scoring unit tests check the Nutri-Score implementation. Additional tests check malformed cohort inputs and protect archived outputs and review sheets. Conditional 2023 calculations agree with exported grades for 11,297 of 11,379 eligible products (99.28%); this does **not** establish verified algorithm harmonization for the cohort.

## 6. Exploratory Data Analysis

Grade distributions are compared within category and tag status. Nutrient missingness is outcome-specific, and small overlapping-tag cells are explicitly considered. Available nutrient samples range from 12,708 products for fiber to 16,914 for sodium and protein. Descriptive counts and denominators are retained alongside percentages so small groups are visible.

## 7. Statistical Methodology

The original ordinal logistic regression uses ordered grades, both cues, category indicators and cue-by-category interactions. An expected-information score diagnostic rejects the proportional-odds common-slope restriction (chi-square 2,281.035389 on 33 df). This is not the conventional Brant test.

The exploratory generalized ordered-logit model allows associations to differ across grade cutoffs while enforcing ordered cumulative probabilities. Its singular information matrix and separation prevent regular finite full-model maximum-likelihood inference. Figure 2 therefore uses approximate identifiable-block intervals and marks non-estimable comparisons. Separate category/cutoff binary fits and a Firth-penalized yogurt sensitivity analysis provide additional checks; they do not eliminate these limitations.

The primary nutrient specification is fully interacted: `nutrient ~ organic * no_added_sugar * category`. Available-case OLS models use HC3 uncertainty estimates; additive models are supplementary. Sensitivities include same-subset brand-clustered intervals, BH adjustment for the 40 additive contrasts, and specified flagged-value scenarios. [Full specifications](docs/ANALYSIS_GUIDE.md) explain reference distributions, units and interpretation.

## 8. Results and Visualizations

![Nutri-Score distributions by category and recorded tag status](figures/final/fig1.png)

**Figure 1. Grade distributions.** A is most favorable and E least favorable. “+” means the tag is recorded; “−” means it is absent from the database record. Category-specific distributions show why a favorable comparison can coexist with many D/E products.

![Exploratory cutoff-specific odds ratios with approximate intervals](figures/final/fig2.png)

**Figure 2. Exploratory ordinal associations.** Odds ratios above 1 indicate greater odds of less favorable grades at the stated cutoff. Intervals are approximate 95% intervals; NE means not estimable. Organic comparisons change across categories and cutoffs. Python redraws this figure from archived joint R estimates; it does not refit that model.

![Conditional sugar differences across categories and overlapping tag status](figures/final/fig3.png)

**Figure 3. Primary conditional sugar comparisons.** Differences are grams per 100 g or 100 ml, with 95% HC3 intervals. Negative values indicate less total sugar in the tagged comparison group. The other tag's recorded status changes some associations, particularly for bars. These intervals do not incorporate brand clustering.

[Saved numerical outputs](data/final_analysis/generated) and [unchanged comparison references](data/final_analysis/reference) support inspection. New runs write to separate `results/` directories.

## 9. Interpretation

A marketing cue can identify a relatively more favorable group without guaranteeing favorable overall nutrition. Category-specific evidence is more informative than a universal “healthy label” conclusion. Sugar contributes to Nutri-Score, so grade and sugar findings are not independent evidence of the same relationship. The models describe product associations, not the causal effects of adding a claim or changing a formulation.

## 10. Limitations

- Crowdsourced coverage, missingness and recorded tags introduce measurement and selection uncertainty; the Nutri-Score algorithm version is unresolved.
- Sparse groups, separation and singular information limit the generalized model. Yogurt has no E products and no D/E events among 146 no-added-sugar-tagged products.
- Product-level dependence matters: 16 of 74 HC3 intervals excluding zero include zero after brand clustering on the same subsets. Brand keys do not establish corporate ownership.
- Image assessment used one reviewer with a repeat review of 32 products by that same reviewer. Authenticated completed sheets are not supplied, so independent image validation or inter-rater reliability is not claimed.
- The derived-data analyses are runnable; full raw-to-cohort reconstruction and public reconstruction of the manual review remain unavailable.

## 11. Repository Structure

```text
code/                    Original cleaning, scoring and R modeling scripts
  final_analysis/        Revised Python analysis and validation
  workflow_safety.py     Cohort checks and output protections
  reproduce_legacy.py    Isolated descriptive/R execution
data/                   Derived inputs, historical results and references
figures/final/           Three current research figures
docs/                    Methods, data dictionary and reproduction guides
tests/                   Focused input and output-safety tests
writing/                 Preserved earlier research and academic materials
requirements*.txt        Direct requirements and tested environment lock
```

Historical paths and reports are preserved. [Version notes](docs/PORTFOLIO_UPDATE.md) distinguish earlier plans from the revised analysis.

## 12. Reproduction Instructions

From the repository root, use Python 3.9.6 for the tested environment:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
.venv/bin/python -m unittest discover -s code -p 'test_*.py'
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python code/final_analysis/analyze.py --output results/run-1
.venv/bin/python code/final_analysis/validate.py results/run-1
```

Choose a new output directory for each analysis run. Archived data, figures and nonempty run directories are protected. On Windows, use `.venv\Scripts\python.exe` instead of `.venv/bin/python`.

To refit the original ordinal workflow, install R with `MASS` and `jsonlite`, then run:

```sh
.venv/bin/python code/reproduce_legacy.py --output results/ordinal-run-1
```

This copies the published inputs and scripts to a separate directory and runs descriptives → original ordinal models → generalized follow-up → plots. Read the [reproducibility guide](docs/REPRODUCIBILITY.md) for tested versions, validation tolerances and availability boundaries.

## 13. Technologies Used

Python, pandas, NumPy, SciPy, matplotlib; R, MASS, jsonlite; Git; CSV/gzip data; ordinal regression, OLS, robust uncertainty estimates and sensitivity analysis.

## 14. Data Attribution and References

Product data © Open Food Facts contributors, from [Open Food Facts](https://world.openfoodfacts.org/data), under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Package images have separate rights and are not bundled. This data attribution does not assign a new license to code or coursework.

The [literature review](writing/Thapa_Dipanker_Literature_Review.pdf), [original model report](data/early_inference/MODEL_REPORT.md), [generalized-model diagnostics](data/partial_po/MODEL_DIAGNOSTICS.md), and [analysis guide](docs/ANALYSIS_GUIDE.md) preserve research context and methodological references. Earlier documents retain their original academic attribution and stage-specific conclusions.
