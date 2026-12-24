# Analytical specifications

All comparisons concern recorded tags and observational product associations. Cereals and untagged are the reference levels. Historical filenames retain “provisional”; the revised manuscript describes the fixed analytic sample with stated limitations.

## Grades

The original PO formula includes organic, no-added-sugar, three category indicators and six cue-by-category interactions. The expected-information score diagnostic tests 33 extra threshold-specific slopes: chi-square 2,281.035389 on 33 df. This is not the conventional Brant test based on separate binary fits.

The generalized model specifies log[P(Y>j)/P(Y<=j)] = alpha_j + X beta_j across A|B–E, A–B|C–E, A–C|D–E and A–D|E. OR>1 concerns less favorable grades. Ordered cumulative probabilities are enforced in the joint R fit. Its singular information and separation preclude a regular finite full-model MLE. Approximate identifiable-block intervals and three non-estimable yogurt comparisons remain explicitly distinguished.

The revised Python binary fits are separate by category and cutoff and do not enforce joint ordering. For yogurt D/E, all 52 events are among 5,217 no-added-sugar-untagged products; none occur among 146 tagged products. The ordinary sugar coefficient separates. The organic likelihood-limit comparison uses the untagged subset, although the output `n` reports the full category. No yogurt receives E, so E-only comparisons remain unestimated. The Firth sensitivity maximizes binomial log likelihood plus half log determinant of expected information, with intercept and both cues. Profile limits refit both nuisance parameters using the full penalty and a chi-square(1) likelihood-drop reference. No continuity correction is introduced.

## Nutrients and inference

The fully interacted specification is `nutrient ~ organic * no_added_sugar * category`, with 16 parameters. Independent category blocks containing intercept, both cues and their product are algebraically equivalent. Additive fits have 12 total parameters. Missingness is outcome-specific; no missing value becomes zero. Available N is 16,912 sugar, 16,914 sodium, 16,907 saturated fat, 12,708 fiber and 16,914 protein.

Source nutrients are grams per 100 g or 100 ml. The revised Python tables multiply sodium by 1,000 to report milligrams; other outcomes remain grams. HC3 uses observation scores based on e/(1-h). The supplied revised workflow uses normal 1.959964 critical values and normal Wald p-values. Earlier November local reports used t(N-p) intervals. Those intervals are not numerically identical, and dated results are not overwritten.

### Four-restriction Wald statistics

Let gamma contain the four category-specific organic-by-no-added-sugar interaction estimates and V their HC3 covariance. Under product-level independence, the disjoint category blocks have zero cross-category covariance. W = gamma' V^-1 gamma and F = W/4. Independent verification calculates each interaction as a difference of four cell means, with HC3 variance equal to the sum of cell sample variances divided by (cell n−1), and checks it against the matrix sandwich calculation.

The statistic identity is exact for the same sample, estimates and covariance. The reference distributions differ: the revised supplement uses asymptotic chi-square(4) for W; earlier reports used F(4,N−16) for W/4. Thus equal evidence at reported precision does not imply identical p-values or an exact finite-sample distribution. [Recalculated statistics and both p-values](../data/final_analysis/generated/wald_reference_comparison.csv) document the distinction. These are exploratory, product-independent, unadjusted joint tests; they do not account for brands.

Brand inference uses exact single-brand candidate keys, approximately 76% coverage, with CR1 factors G/(G−1) and (N−1)/(N−p) based on the total model sample and parameter count. Revised cluster intervals use normal quantiles. HC3 and cluster comparisons use identical subsets. The original local t(G−1) intervals remain historical. Brand keys do not establish corporate ownership or shared formulations. Across additive and interacted contrasts, 16 of 74 HC3 intervals excluding zero include zero after clustering.

BH adjustment covers the 40 full-sample additive contrasts only. The flagged scenarios alter only the relevant outcome in temporary copies: sodium omission or conditional panel values, and omission of the unresolved 96 g fiber record. They do not correct the cohort. Conditional score agreement is descriptive on the same eligible products, not verification of the whole sample's algorithm version.
