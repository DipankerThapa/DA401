# DA401 Capstone — Early Results

**Dipanker Siddhi Thapa · Instructor-review guide · October 20, 2026**

## Research question

My question is whether recorded organic and no-added-sugar cues are associated with nutritional quality among packaged foods recorded as sold in France, and whether that relationship changes across breakfast cereals, yogurts, bars and selected packaged snacks.

I use the **fixed September 24, 2026 Open Food Facts export**. After cleaning, the provisional sample contains **17,275 unique products**: 4,740 cereals, 5,363 yogurts, 1,140 bars and 6,032 packaged snacks. This is an observational study of products. The counts do not tell me how often people buy them or how much of the market they represent. [Data provenance and inclusion guide](data/README.md).

## Start here

1. [Project progression](PROGRESS.md) explains how the current analysis developed.
2. [Current Early Results summary](data/partial_po/PARTIAL_PO_SUMMARY.md) gives the relaxed-odds findings and qualifications.
3. [Paper-ready cutoff table](data/partial_po/PAPER_TABLE.md) reports the estimates.
4. [Figure 1: descriptive distributions](data/early_inference/figures/figure_1.pdf) and [Figure 2: cutoff-specific associations](data/partial_po/figures/cutoff_associations.pdf) are the current paper figures. [Figure guide](figures/README.md).

## Analytical stages

| Stage | Code and reports |
| --- | --- |
| Data cleaning and cohort construction | [Cleaning script](code/clean_off.py), [rules](code/off_feasibility.py), [cleaning decisions](writing/cleaning_implementation_review.md), [data guide](data/README.md) |
| Nutri-Score / measurement validation | [Feasibility report](data/harmonization/feasibility_report.md), [outcome decision](data/descriptive_stage/METHODS_ADDENDUM.md), [blank review sheet](data/descriptive_stage/image_validation/reviewer_1.csv) |
| Descriptive analysis | [Script](code/descriptive_stage.py), [methods](data/descriptive_stage/METHODS_ADDENDUM.md), [Figure 1](data/early_inference/figures/figure_1.pdf) |
| Preliminary proportional-odds analysis | [Model report](data/early_inference/MODEL_REPORT.md), [earlier results summary](data/early_inference/EARLY_RESULTS_SUMMARY.md), [script](code/early_inference.R) |
| Relaxed-odds / cutoff-specific follow-up | [Current summary](data/partial_po/PARTIAL_PO_SUMMARY.md), [diagnostics](data/partial_po/MODEL_DIAGNOSTICS.md), [script](code/partial_po.R) |
| Figures | [Current figure index and captions](figures/README.md) |
| Writing | [Proposal, literature review and report index](writing/README.md) |

I have kept the files in their original stage folders because later scripts use some of the earlier results. The folder named `harmonization` contains my feasibility work; I was not able to establish full harmonization. Earlier reports show what I knew at that point, and later reports explain how my decisions changed.

## Preliminary findings

The clearest preliminary pattern is for no-added-sugar: every cutoff estimate that could be calculated points toward more favorable grades. Organic depends more on the food category and the part of the Nutri-Score scale being examined. Organic cereals and packaged snacks show favorable associations throughout. Yogurt associations reverse across grade splits. Bar point estimates also change direction, but their first three intervals include 1, so the clearest bar result is lower odds of grade E.

I first fit the ordinal model from my research design. The models converged, but the proportional-odds assumption did not hold: a single odds ratio did not describe the relationships across the full grade scale. I then tried a partial proportional-odds model, but the absence of grade-E yogurts caused separation. The more flexible generalized ordered-logit follow-up has the same limitation. Three yogurt comparisons could not be estimated, and the intervals for the remaining estimates are approximate. I therefore treat this follow-up as **exploratory**, not a final model with all parameters reliably estimated. The earlier common-OR plot is still saved, but it is not the main-paper figure.

## Limitations that apply throughout

- I use the **original exported A–E Nutri-Score**. Its **algorithm version remains unresolved**, so I do not treat the grades as harmonized or fully verified.
- The cues are **recorded OFF tags**. Zero means that the cue is not tagged; it does not mean I have checked the package and confirmed its absence. The image review is still pending. The sample contains 160 unique products, with 32 selected for an independent second review.
- I could conditionally calculate a 2023 score for 11,379 products. I use these only for a sensitivity analysis because they are not fully verified or harmonized. The associations broadly agreed in direction, but that comparison changes both the grades and which products are included.
- Some grade groups contain few or no products, and I chose the follow-up model after examining the earlier results. The reported inference is unadjusted. Products from the same brand may also share formulations, and inclusion in OFF is not random. These limits mean I can describe associations, not causal effects or representative estimates for the French market. I have not yet fit the secondary nutrient regressions.

## Reproducing the main analysis

The reports and figures can be read without running code. To reproduce the quantitative Early Results analysis, use a separate copy of this repository: the scripts write into the result folders and can replace saved outputs, including the blank review sheet. Keep completed human reviews separately.

Requirements are Python with pandas and NumPy, and R with MASS and jsonlite. The R figure scripts use macOS Quartz for PNG output; other systems need an available PNG device. No VGAM package is required. From the project root, run:

```sh
python3 code/descriptive_stage.py
Rscript code/early_inference.R
Rscript code/partial_po.R
Rscript code/plot_partial_po.R
```

These commands start from the two included derived datasets. They produce the descriptive tables, planned image-review sample, original ordinal models, conditional sensitivity analysis and exploratory cutoff results. The earlier model creates the saved model and term diagnostics needed by the follow-up. Additional generated files stay local. These commands do not rebuild the saved Markdown explanations.

To redraw only the current Figure 2 from its included table, run `Rscript code/plot_partial_po.R`. The [code guide](code/README.md) explains the dependencies.

The early raw-to-cleaning workflow is **not independently reproducible from GitHub alone**. It also requires my fixed raw export, saved taxonomies and historical auxiliary inputs, which remain local. The included cleaning code and reports explain those decisions, while the committed derived data support reproduction of the main Early Results findings. See the [data guide](data/README.md). Later API values must not replace snapshot information.
