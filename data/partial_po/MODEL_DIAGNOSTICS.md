# Model implementation and diagnostics

Original exported A–E Nutri-Score from the fixed September 24, 2026 snapshot; algorithm version unresolved, not harmonized or fully verified. Organic and no-added-sugar denote recorded OFF tags. Untagged means not recorded, not image-verified absence.

## Specification choice

I reviewed the saved term-level tests before choosing the follow-up model. The candidate retained `no_added_sugar:categoryyogurts` and `no_added_sugar:categorypackaged_snacks` as common slopes; all remaining slopes were cutoff-specific. This gives 42 parameters rather than 15 in the old PO model. Per-term tests were computed under the already-rejected global PO model, so their p-values are screening evidence, not independent confirmation of selected restrictions. Category hierarchy and all original terms are retained. The fallback has 48 parameters: four intercepts and four copies of each of 11 slopes. It is labeled fully generalized diagnostic throughout.

## Software and likelihood

VGAM was not installed and its network installation did not complete. I used base-R `constrOptim`/BFGS and a documented custom joint multinomial likelihood, with analytic gradients. The cumulative-logit family and the need to avoid crossing cumulative probabilities are described in the [official VGAM documentation](https://search.r-project.org/CRAN/refmans/VGAM/html/cumulative.html); VGAM itself was not used to produce these fits.

Define S_k(x)=P(Y>k|x)=logistic(alpha_k+x beta_k). The five grade probabilities are 1−S_A, S_A−S_B, S_B−S_C, S_C−S_D and S_D. Linear constraints require eta_k−eta_(k+1)>1e-8 for all 16 possible binary-cue × category patterns. All these patterns occur in the cohort, so the whole covariate support is checked. Optimization uses exact cell counts (80 cells summing to 17,275), not weights that change the target. Each cue contrast is a main slope plus its category interaction at that cutoff; exp(contrast) is the worse-grade OR. Main and interaction covariance is included through the linear transformation. There is no organic × no-added-sugar interaction.

The base-R controls are maxit=6000, reltol=1e-12, outer.iterations=60, outer.eps=1e-9, barrier mu=1e-7; the repeat uses reltol=1e-13, outer.eps=1e-10, mu=1e-8. This small optimization barrier enforces ordering; it is not a coefficient penalty or separation correction. The exact constrained likelihood is evaluated separately. Starting values come from the saved PO fit. Full settings, counts, constraints, Hessians, mappings, estimates and refits are saved in RDS/JSON.

## Numerical results

| Model | Parameters | Optimizer code | Log likelihood | Max gradient | Min Hessian eigenvalue | Min grade probability |
| --- | --- | --- | --- | --- | --- | --- |
| partial_candidate | 42 | 0 | -19541.697232 | 0.000365 | 7.55e-08 | 4.16e-12 |
| generalized_diagnostic | 48 | 0 | -19538.758822 | 0.000235 | -1.55e-15 | 6.7e-12 |

Both optimizers report code 0 and tiny local refit changes, but neither has a regular finite MLE. The partial Hessian is almost singular and the generalized Hessian is singular to numerical precision. In both, the cutoff-specific yogurt final intercept can move toward −infinity without a finite maximum because no yogurt has E. A small likelihood change along that direction can trigger successful numerical termination; it does not resolve separation. The generalized model also has no finite no-added-sugar yogurt coefficient for D/E because that tagged group has no D/E observations. No ordinary global inverse-Hessian confidence intervals are claimed. The generalized model has positive fitted grade probabilities, row sums equal to 1 to machine precision, and a minimum ordering slack of about 0.106: crossing is not the problem.

## Identifiable contrasts and interval construction

The generalized likelihood is reparameterized into category-specific intercepts and two cue slopes at each cutoff. This is an invertible linear reparameterization of the same model, not removal of category effects or a new specification. Category likelihood blocks are independent. The three final-cutoff yogurt parameters (intercept and both cue slopes) and the divergent no-added-sugar yogurt C-cutoff slope have no regular finite inference; these four coordinates are excluded from information inversion, while **all rows, all five grade probabilities and their likelihood contributions remain**.

For the remaining 44 coordinates, estimates and Hessian-based covariance were checked as the separated probabilities tend to zero. Two numerical boundary approximations set the yogurt E intercept at −50 and −70 (E cue slopes fixed to zero, which are unidentifiable in that limit), and the yogurt no-added-sugar C slope at −25 and −35, respectively. These fixed tail values are computational devices for the boundary limit, not estimated scientific effects, regularizing priors, or exact finite-MLE claims. The other coordinates are reoptimized with all ordering constraints intact. Both give matching identifiable estimates and SEs to far better than 0.001; `boundary_limit_stability.csv` records the differences and gradients. The identifiable information is positive definite, minimum eigenvalue about 1.964. The table uses the farther-tail result with exp(b±1.96 SE); unidentifiable cue contrasts are blank/NE. These are approximate, local identifiable-block Wald intervals at a boundary solution, not regular full-model intervals or confirmatory inference.

## Verification and limitations

The custom likelihood evaluated at the saved common-PO parameters matches its log likelihood within 3e-9. Finite-difference checks agree with analytic gradients (saved in fit diagnostics), fitted cumulative odds reproduce the stated contrast signs, grade probabilities are nonnegative and sum to one, and noncrossing constraints are checked over all support patterns. The limiting inference calculations are saved separately from the raw generalized optimizer object, so arbitrary finite stopped values in separated directions are not mistaken for the published estimates. No hypothesis tests between these boundary models are reported; regular likelihood-ratio asymptotics need not hold. No claim is made that noncrossing alone establishes goodness of fit or resolves sparse data. No new conditional-2023 fit or nutrient regression is performed in this stage.

The old common estimates, updated cutoff estimates, their ranges, direction changes, and numbers of estimable cutoffs are in `comparison_with_common_PO.csv`. The primary summary distinguishes point-estimate reversals from intervals that exclude 1. The saved fitting objects and additional checks remain local. The included scripts can regenerate those numerical outputs by following the order in the main README.
