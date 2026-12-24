# Provisional outcome decision — 16 October 2026

I wrote this note to explain the outcome I would use for the provisional analysis. I have kept the original research design unchanged so the difference between the planned analysis and this decision remains clear.

For provisional primary modeling, I will use the original exported Nutri-Score A–E grade in the fixed 24 September 2026 Open Food Facts snapshot. Its algorithm version is **unresolved**, and the descriptive tables keep that grade unchanged. I cannot yet establish that every product was graded with the same algorithm. Differences in grades may therefore reflect version differences as well as product composition. This does not meet the common-version requirement in my original design.

I have kept the conditional 2023 calculation for 11,379 of the 17,275 provisional products (65.87%) for a future sensitivity analysis. It is **not fully verified or harmonized**, so it will not replace the primary outcome. The sensitivity file still records the category, ingredient and calculation issues that need review. The present descriptives include the 5,896 products outside that subset. I did not obtain or substitute later product nutrient values.

The descriptives use the full provisional France sample from the fixed snapshot, rather than just the image sample or sensitivity subset. Organic and no-added-sugar indicate recorded OFF tags. An untagged record does not tell me that the package lacks the cue. The human image review is still pending, and I have not inferred its results.

Category prevalence percentages use category denominators. Cue-specific grade distributions use the corresponding category × recorded-cue-status denominator, separately for each cue. Co-occurrence cells are mutually exclusive; marginal cue groups overlap across cues. Nutrients use the existing cleaned grams-per-100-g-or-100-ml variables, including sodium in grams. Missing values are excluded separately for each nutrient and group, with N and missing counts reported. Zero remains a valid observed value. SD is the sample standard deviation (N−1); Q1 and Q3 use linear interpolation. These summaries do not impose a new complete-case cohort or re-clean nutrients.

No significance tests or statistical models were fitted. The 2023 sensitivity comparison, ordinal regression, and image-validation results remain for later stages.

The included [blank review sheet](image_validation/reviewer_1.csv) documents the planned blinded review, not completed validation. The [descriptive script](../../code/descriptive_stage.py) produces the tables and review sample from the included derived data.
