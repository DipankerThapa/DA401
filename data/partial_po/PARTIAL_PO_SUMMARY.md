# Partial proportional-odds follow-up — exploratory

Original exported A–E Nutri-Score from the fixed September 24, 2026 snapshot; algorithm version unresolved, not harmonized or fully verified. Organic and no-added-sugar denote recorded OFF tags. Untagged means not recorded, not image-verified absence.

**The partial proportional-odds model could not provide reliable estimates for every comparison.** No yogurt in the sample received an E, which prevented finite estimates at the final yogurt cutoff. I therefore fit a fully generalized ordered-logit model as an exploratory follow-up, but it has the same endpoint problem. I kept all 17,275 products, all grades and all predictors. I report the estimates that stayed stable as the separated outcome probabilities approached zero, with approximate intervals, and mark three associations as not estimable. This is not a fully estimated final model.

## Why the earlier model was insufficient

The earlier model assumed that one odds ratio could describe a cue’s relationship across all four grade splits. When I tested that assumption, it did not hold. The organic results for yogurts and bars help explain why: their direction changes depending on which part of the grade scale is being compared. Finishing the fit did not mean that one odds ratio described these relationships well.

## What changed

For the partial model, I kept the no-added-sugar × yogurt and no-added-sugar × packaged-snack interactions proportional because their earlier term-level checks gave weaker evidence against that assumption (p=0.0864 and 0.0313). I allowed the nine other slopes and all four thresholds to vary. I chose the 0.01 screening rule for this exploratory follow-up, rather than specifying it in advance, and considered the cutoff patterns alongside it. This does not prove that the retained restrictions were valid. The main no-added-sugar term and its bar interaction showed clear non-proportionality. So did the organic main and interaction terms and all category indicators, including organic × bars (p=0.00436).

When the partial model could not be reliably estimated, I allowed all 11 slopes to vary across cutoffs in the generalized follow-up. The model still fits the five grades together and keeps their cumulative probabilities in order for all 16 category × cue patterns; it is not a set of separate binary regressions. Breakfast cereals and untagged products remain the reference groups. I checked that OR > 1 means greater odds of the less favorable, right-hand grade group.

## Main organic findings

- **Cereals:** consistently favorable associations at all four cutoffs: ORs about 0.42, 0.41, 0.38 and 0.25; all approximate intervals are below 1. The earlier common OR 0.26 obscured this range.
- **Packaged snacks:** consistently favorable, but the association weakens markedly toward the E endpoint: ORs 0.23, 0.25, 0.42 and 0.78. All approximate intervals are below 1; the old common OR 0.47 hid the variation.
- **Yogurts:** organic-tagged products have greater odds of B–E rather than A (OR 1.98, interval 1.65–2.39), a small higher-odds estimate at A–B versus C–E (1.14, 1.01–1.29), and lower odds of D–E rather than A–C (0.42, 0.21–0.87). The final cutoff is not estimable because there are no E yogurts. Thus the old common OR 1.14 does not mean uniformly less favorable yogurt grades.
- **Bars:** point estimates change from 1.51 and 1.60 at the first two cutoffs to 0.88 and 0.40 at the last two. The first three intervals include 1; only the final interval is clearly below 1 (0.27–0.59). The clearest result is therefore lower odds of E. The changing point estimates do not establish that every earlier cutoff has an unfavorable association. The common OR 0.69 concealed this uncertainty.

## Main no-added-sugar findings

Every point estimate that could be calculated is favorable, and its approximate interval is below 1. Cereals range from OR 0.31 to 0.11; bars from 0.15 to 0.24; packaged snacks from 0.32 to 0.13. Yogurt estimates are 0.11 and 0.12 at the first two cutoffs. The later yogurt comparisons could not be estimated because no tagged yogurts are D/E and no yogurt in the sample is E. I therefore do not report a finite OR or interval for either comparison. No association is consistently unfavorable across all the cutoffs that could be estimated.

## Five results suitable for the early-findings paper

1. Organic-tagged cereals show favorable associations across all four grade splits, with varying magnitude.
2. Organic-tagged packaged snacks also show favorable associations throughout, strongest at the A endpoint and weaker at E.
3. Organic yogurt associations reverse across grade splits; a single “better” or “worse” statement is misleading.
4. For bars, the clearest organic pattern is lower odds of E; early-cutoff estimates are imprecise and do not establish an unfavorable association.
5. No-added-sugar tags show favorable associations wherever finite estimates are available, consistent with the earlier broad directional finding, but yogurt extreme-cutoff effect sizes cannot be estimated.

These are exploratory associations in the snapshot, considered alongside the descriptive distributions. They do not show causal effects, verify package claims, represent the whole French market or resolve the Nutri-Score version problem.

## What remains too unstable to emphasize

I would not emphasize numerical yogurt E odds ratios for either cue or a no-added-sugar yogurt D/E odds ratio, because those comparisons have no finite estimates. Large coefficients left in the saved fitting objects are not meaningful effect sizes. The early bar estimates are also too uncertain to establish unfavorable associations, and the yogurt second-cutoff interval should not be treated as decisive. Only 2 no-added-sugar-tagged cereals, 5 tagged bars and 3 tagged packaged snacks have E grades, so their final-cutoff intervals need care. The approximate intervals do not account for choosing the model after reviewing the data or for shared brands and formulations. Although the optimizer returned code 0, the full information matrix is singular: not all model parameters can be estimated reliably. This remains an exploratory stage.

## Which figure to use

**Use `figures/cutoff_associations.pdf` (also PNG) in place of the common-OR forest plot in the main paper.** I would keep the old plot only in a methods appendix, clearly explaining why its assumption did not hold, and keep the descriptive distribution figure. The replacement gives each cue and food category its own panel, shows four cutoffs with intervals, and marks comparisons that could not be estimated. Its caption explains that the generalized follow-up is exploratory and has estimation limits. The estimates are in the [paper table](PAPER_TABLE.md).
