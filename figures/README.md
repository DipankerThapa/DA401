# Paper figures — Early Results

I have kept each figure with the analysis that produced it. The links below point to those files, so there is no separate copy to keep up to date.

| Paper figure | Print / preview | Meaning |
| --- | --- | --- |
| Figure 1: descriptive Nutri-Score distributions | [PDF](../data/early_inference/figures/figure_1.pdf) · [300-dpi PNG](../data/early_inference/figures/figure_1.png) | Tagged/untagged distributions for both cues within each category; A most favorable, E least favorable |
| Figure 2: cutoff-specific associations | [PDF](../data/partial_po/figures/cutoff_associations.pdf) · [300-dpi PNG](../data/partial_po/figures/cutoff_associations.png) | Exploratory generalized ordered-logit results; approximate intervals for the estimates that could be calculated, with three yogurt comparisons not estimable |

**Figure 1.** Nutri-Score distributions among products with and without each recorded cue, within each food category. A is most favorable and E least favorable. Grades come from the fixed September 24, 2026 export; algorithm version is unresolved. Tags have not been image-validated.

**Figure 2.** Category-specific recorded-cue associations across four Nutri-Score cutoffs. Odds ratios above 1 indicate greater odds of the less favorable group. Intervals are approximate 95% intervals from the exploratory generalized model; three yogurt comparisons are not estimable. The exported score version is unresolved, and untagged does not mean verified package absence.

I kept the [earlier common-OR forest plot (PDF)](../data/early_inference/figures/figure_2.pdf) and [PNG](../data/early_inference/figures/figure_2.png) to show the original model, but I would not use it as Figure 2 in the main paper. The proportional-odds assumption did not hold, and one overall odds ratio hides some of the variation across grades. If the earlier plot appears in an appendix, it should be labeled as the common-slope model with that limitation explained. The figures describe associations between recorded tags and grades; they do not establish causal effects or verified package claims.

`code/early_inference.R` produces the original figures while fitting models. `code/plot_partial_po.R` draws the current Figure 2 from its saved table without fitting models.
