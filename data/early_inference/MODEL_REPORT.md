# Preliminary ordinal analysis — DA401

Fixed September 24, 2026 snapshot. Primary outcome: original exported A–E grade, algorithm version unresolved; not harmonized or fully verified. Cues are recorded Open Food Facts tags; zero means not tagged, not verified package absence.

## Specification and inference

I used all 17,275 provisional France products in the primary analysis. I kept every grade and did not drop rows. Ordered outcome A < B < C < D < E. The exact formula is `grade ~ organic + no_added_sugar + category + organic:category + no_added_sugar:category`, with breakfast cereals and recorded cue untagged (0) as references. There are 11 slopes and four ordered thresholds. No organic × no-added-sugar interaction is added. Both cues enter simultaneously; each category-specific cue association conditions on the other cue.

R MASS 7.3-65 `polr(method="logistic", Hess=TRUE)` uses BFGS through `optim`, with maxit=5000 and reltol=1e-12. A perturbed starting point (slopes shifted by 0.1×sin(index), thresholds by 0.1) was refitted at reltol=1e-13. Model-based standard errors use the inverse observed information; confidence intervals are exp(estimate ±1.96 SE), and p-values are two-sided asymptotic Wald normal tests. Category contrasts use the full covariance: main cue coefficient plus its category interaction, with SE=sqrt(L′VL). Interaction tests are joint Wald chi-square tests. P-values are exploratory and not adjusted for multiple comparisons. Product rows are treated as independent; repeated brands/formulations and selection into OFF can undermine population-level inference.

## Verified odds-ratio direction

The [official MASS documentation](https://stat.ethz.ch/R-manual/R-devel/RHOME/library/MASS/html/polr.html) specifies logit[P(Y≤k)] = threshold_k − Xβ. Thus logit[P(Y>k)] = Xβ − threshold_k, and exp(β)>1 means greater odds of a **less favorable** grade. The installed implementation was saved in `polr_fit_implementation.txt`. For each of eight contrasts, predicted worse-versus-better cumulative odds were compared at all four cutoffs; every ratio agreed with exp(L′β) within 1e-8. This verifies software direction; it does not validate the proportional-odds assumption.

## Convergence and numerical checks

| Analysis | N | Convergence code | Function / gradient evaluations | Log likelihood | Max abs gradient | Hessian condition | Perturbed-start max parameter change |
| --- | --- | --- | --- | --- | --- | --- | --- |
| primary | 17275 | 0 | 93 / 27 | -20805.364525 | 0.00016 | 2108.7 | 5.36e-07 |
| conditional_2023 | 11379 | 0 | 98 / 25 | -13686.309026 | 0.000406 | 1849.7 | 3.38e-07 |

Both Hessians are positive definite and both model matrices have full slope rank 11. Primary max |slope|=1.818, maximum slope SE=0.243; sensitivity values are 1.980 and 0.281. Neither ordinal model triggered the screening flags |slope|>10 or SE>5, and neither emitted fitting warnings. The Hessian condition numbers merit disclosure but were accompanied by small gradients and stable perturbed-start estimates. There is no numerical indication of separation in the fitted proportional-odds models; the cutoff-specific binary diagnostics do show separation. Numerical convergence is not evidence of statistical adequacy.

## Primary coefficients

| term | estimate | SE | OR | CI_low | CI_high | p_value |
| --- | --- | --- | --- | --- | --- | --- |
| organic | -1.3360 | 0.0604 | 0.2629 | 0.2336 | 0.2959 | 1.64e-108 |
| no_added_sugar | -1.8179 | 0.0998 | 0.1624 | 0.1335 | 0.1975 | 4.2e-74 |
| categoryyogurts | -1.6230 | 0.0537 | 0.1973 | 0.1776 | 0.2192 | 2.5e-200 |
| categorybars | 1.6258 | 0.0822 | 5.0826 | 4.3263 | 5.9710 | 4.37e-87 |
| categorypackaged_snacks | 1.5596 | 0.0520 | 4.7567 | 4.2960 | 5.2669 | 8.84e-198 |
| organic:categoryyogurts | 1.4664 | 0.0787 | 4.3334 | 3.7143 | 5.0558 | 1.48e-77 |
| organic:categorybars | 0.9701 | 0.1404 | 2.6382 | 2.0034 | 3.4742 | 4.94e-12 |
| organic:categorypackaged_snacks | 0.5800 | 0.0865 | 1.7861 | 1.5076 | 2.1160 | 1.99e-11 |
| no_added_sugar:categoryyogurts | 0.1370 | 0.1889 | 1.1468 | 0.7919 | 1.6608 | 0.469 |
| no_added_sugar:categorybars | 0.1550 | 0.2434 | 1.1677 | 0.7247 | 1.8816 | 0.524 |
| no_added_sugar:categorypackaged_snacks | -0.4346 | 0.2098 | 0.6476 | 0.4292 | 0.9769 | 0.0383 |

Category main effects compare with cereals when both cues are untagged. Interaction ORs are ratios of cue ORs relative to cereals, not the category-specific cue ORs themselves. Threshold estimates and their SEs are saved separately; thresholds are not cue effects and do not have substantive cue ORs.

## Category-specific primary results

| Cue | Category | OR (95% CI) | p |
| --- | --- | --- | --- |
| Organic | Breakfast cereals | 0.263 (0.234–0.296) | 1.64e-108 |
| Organic | Yogurts | 1.139 (1.032–1.257) | 0.00947 |
| Organic | Bars | 0.694 (0.541–0.889) | 0.00394 |
| Organic | Packaged snacks | 0.470 (0.415–0.531) | 1.16e-33 |
| No added sugar | Breakfast cereals | 0.162 (0.134–0.197) | 4.2e-74 |
| No added sugar | Yogurts | 0.186 (0.136–0.255) | 1.94e-25 |
| No added sugar | Bars | 0.190 (0.123–0.293) | 7.56e-14 |
| No added sugar | Packaged snacks | 0.105 (0.073–0.151) | 7.92e-34 |

Within breakfast cereals, organic-tagged products have an estimated 73.7% lower cumulative odds of a less favorable exported grade than untagged products, conditional on the other recorded cue (OR 0.263, 95% CI 0.234–0.296; p=1.64e-108). This is a common-OR model summary, not a causal effect or a verified constant association across cutoffs.

Within yogurts, organic-tagged products have an estimated 13.9% higher cumulative odds of a less favorable exported grade than untagged products, conditional on the other recorded cue (OR 1.139, 95% CI 1.032–1.257; p=0.00947). This is a common-OR model summary, not a causal effect or a verified constant association across cutoffs.

Within bars, organic-tagged products have an estimated 30.6% lower cumulative odds of a less favorable exported grade than untagged products, conditional on the other recorded cue (OR 0.694, 95% CI 0.541–0.889; p=0.00394). This is a common-OR model summary, not a causal effect or a verified constant association across cutoffs.

Within packaged snacks, organic-tagged products have an estimated 53.0% lower cumulative odds of a less favorable exported grade than untagged products, conditional on the other recorded cue (OR 0.470, 95% CI 0.415–0.531; p=1.16e-33). This is a common-OR model summary, not a causal effect or a verified constant association across cutoffs.

Within breakfast cereals, no added sugar-tagged products have an estimated 83.8% lower cumulative odds of a less favorable exported grade than untagged products, conditional on the other recorded cue (OR 0.162, 95% CI 0.134–0.197; p=4.2e-74). This is a common-OR model summary, not a causal effect or a verified constant association across cutoffs.

Within yogurts, no added sugar-tagged products have an estimated 81.4% lower cumulative odds of a less favorable exported grade than untagged products, conditional on the other recorded cue (OR 0.186, 95% CI 0.136–0.255; p=1.94e-25). This is a common-OR model summary, not a causal effect or a verified constant association across cutoffs.

Within bars, no added sugar-tagged products have an estimated 81.0% lower cumulative odds of a less favorable exported grade than untagged products, conditional on the other recorded cue (OR 0.190, 95% CI 0.123–0.293; p=7.56e-14). This is a common-OR model summary, not a causal effect or a verified constant association across cutoffs.

Within packaged snacks, no added sugar-tagged products have an estimated 89.5% lower cumulative odds of a less favorable exported grade than untagged products, conditional on the other recorded cue (OR 0.105, 95% CI 0.073–0.151; p=7.92e-34). This is a common-OR model summary, not a causal effect or a verified constant association across cutoffs.

## Food-category interactions

| cue | statistic | df | p_value |
| --- | --- | --- | --- |
| organic | 363.765 | 3 | 1.56e-78 |
| no_added_sugar | 6.626 | 3 | 0.0848 |
| both | 371.923 | 6 | 3.02e-77 |

Organic × category interactions are prominent. The no-added-sugar interaction block has p=0.0848: its point estimates differ, but the model does not provide strong conventional evidence of category heterogeneity for that cue. Do not interpret this as proof of equal effects. Both statements are conditional on a misspecified common-odds model.

## Proportional-odds diagnostics

The global expected-information score test gives χ²(33)=2281.035, log10(p)=-460.645 (p<1e-300). The conditional 2023 model gives χ²(33)=1229.431, p=3.57e-237. Neither supports proportional odds.

The test expands each of the 11 slopes into four cutoff-specific slopes while retaining four thresholds. At the null model it computes the score and expected multinomial information using the five mutually exclusive grade probabilities. Four thresholds and 11 common slopes are nuisance parameters; a Schur complement leaves 33 deviation parameters. The statistic is U_eff′ I_eff⁻¹ U_eff and uses an asymptotic χ²(33) reference. Per-term 3-df score tests, also saved, free one slope at a time while all others remain proportional; they are unadjusted diagnostics, not simultaneous partial tests. This is a custom score test, **not a packaged Brant test**, and does not incorrectly treat four dichotomizations as independent observations. The calculation uses all 16 covariate patterns and all grades. Independent finite-difference checks confirm the full score to <0.001, matching likelihoods, ordered thresholds, normalized predictions, and rank-33 positive definite efficient information. Sparse cells may affect asymptotic calibration; the very large discrepancies and cutoff patterns make the qualitative lack-of-fit conclusion persuasive.

Separate binary logistic fits at A vs B–E, A–B vs C–E, A–C vs D–E and A–D vs E use the same predictors as diagnostics only. Organic in bars has worse-grade ORs approximately 1.88, 1.69, 0.88 and 0.39 across those cutoffs: the direction changes. Organic in yogurts has ORs about 1.99, 1.13 and 0.42 at the first three cutoffs; the final cutoff is not estimable for yogurts because no yogurt has grade E. Consequently, the primary bar OR below 1 must not be described as uniformly better nutritional grading, and the yogurt OR above 1 must not be described as uniformly worse grading. The no-added-sugar yogurt C cutoff also separates because there are no tagged yogurts in D/E. Huge binary coefficients/SEs are explicitly flagged even where `glm` reports convergence. These binary estimates do not replace the primary model.

## Sparse cells and warnings

Of 32 cue × category × cumulative comparisons in the primary cohort, five have a cell below 5 and three have a zero cell. The latter counts include the same absent yogurt-E endpoint under both cues. Ten of 80 category × joint-cue × grade cells are zero. A zero cell alone does not prove separation of the pooled ordinal model.

| category | cue | cutoff | untagged_better | untagged_worse | tagged_better | tagged_worse | min_cell | zero_cell | cell_under_5 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| breakfast_cereals | no_added_sugar | D / E | 4071 | 216 | 451 | 2 | 2 | False | True |
| yogurts | organic | D / E | 3603 | 0 | 1760 | 0 | 0 | True | True |
| yogurts | no_added_sugar | C / D | 5165 | 52 | 146 | 0 | 0 | True | True |
| yogurts | no_added_sugar | D / E | 5217 | 0 | 146 | 0 | 0 | True | True |
| packaged_snacks | no_added_sugar | D / E | 4743 | 1178 | 108 | 3 | 3 | False | True |

“Better” means grades at or below the cutoff; “worse” means grades above it. Specifically: no-added-sugar-tagged cereals have 2 E products; no-added-sugar-tagged packaged snacks have 3 E products; no yogurts are E; and no no-added-sugar-tagged yogurts are D/E. The sensitivity cohort has 8 sparse cumulative comparisons, 5 with zero cells, and 12 zero joint grade cells. See both full sparse-cell files and binary diagnostic flags. No penalization, grade collapse or model-specification change was made.

## Conditional 2023 sensitivity

These 11,379 scores are conditional arithmetic results, **not fully verified or harmonized**. This subset excludes 5,896 primary products and is used only as sensitivity evidence. All eight estimated directions agree with the primary analysis and magnitudes are broadly similar; organic packaged-snack OR changes from 0.470 to 0.357 and no-added-sugar packaged-snack OR from 0.105 to 0.145. The subset changes both composition and outcome, so this comparison cannot isolate algorithm-version effects. No primary-versus-sensitivity difference test is performed and the subset never replaces the primary cohort.

| Cue | Category | OR (95% CI) | p |
| --- | --- | --- | --- |
| Organic | Breakfast cereals | 0.249 (0.217–0.285) | 4.68e-89 |
| Organic | Yogurts | 1.121 (0.974–1.291) | 0.111 |
| Organic | Bars | 0.665 (0.502–0.880) | 0.00428 |
| Organic | Packaged snacks | 0.357 (0.308–0.413) | 7.15e-43 |
| No added sugar | Breakfast cereals | 0.138 (0.109–0.174) | 5.25e-62 |
| No added sugar | Yogurts | 0.207 (0.138–0.312) | 3.98e-14 |
| No added sugar | Bars | 0.203 (0.123–0.335) | 3.88e-10 |
| No added sugar | Packaged snacks | 0.145 (0.098–0.214) | 3.87e-22 |

## Reporting boundaries

Discuss recorded-tag associations within this snapshot and category differences descriptively. Treat common ORs, their intervals, and p-values as preliminary model-dependent summaries. Do not claim causality, representative French-market prevalence, verified package claims, harmonization, or a uniform effect across grade cutoffs. In particular, the organic yogurt and bar results require strong qualification. Future changes to the model should be discussed explicitly; none were made here.

Figures are saved as vector PDF and 300-dpi PNG. Figure 1 is descriptive and Figure 2 displays the requested common-OR estimates with an adequacy warning. The [figure guide](../../figures/README.md) explains which figures to use. The later [cutoff-specific follow-up](../partial_po/PARTIAL_PO_SUMMARY.md) addresses the failed common-slope assumption.
