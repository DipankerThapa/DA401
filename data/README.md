> December 2026 update: the revised workflow and current manuscript figures are indexed in the [project README](../README.md) and [reproducibility guide](../docs/REPRODUCIBILITY.md). The earlier stage instructions below are retained for historical reproduction. Actual image assessment used the same reviewer for both passes, not independent inter-rater review.

# Data source and files used in the analysis

## Fixed source

I use the **September 24, 2026 Open Food Facts snapshot**, stored locally as `raw/en.openfoodfacts.org.products.csv.gz`. It contains 4,535,553 data records and 211 columns. The compressed file is 1,275,171,186 bytes (about 1.28 GB); it expands to about 13.04 GB. It is TSV within gzip, not comma-separated text. Product codes must be read as strings.

Recorded SHA-256:

```
f72687ee8bc6522054fe69dbfda6b91902c16af1ec2e043cde27bc6c29ad8176
```

I have kept the large export out of Git because it would make the repository much harder to download and maintain. `raw/` also holds the saved category and label taxonomies, download records, reference code, local audit caches and earlier API checks. The cleaned data and model inputs use the fixed snapshot. I did not use later API nutrient values to fill gaps.

## Included derived data

| File | Why I kept it |
| --- | --- |
| [Primary cohort](processed/primary_analysis_provisional.csv.gz) | The 17,275-product provisional France sample used for descriptives and the primary models |
| [Conditional calculation data](harmonization/recomputation_feasibility_products.csv.gz) | Product-level feasibility information and the conditional 2023 outcome used for the 11,379-product sensitivity analysis |
| [Cutoff estimates](partial_po/tables/cutoff_cue_associations.csv) | Estimates and intervals used to draw the current Figure 2 without refitting models |
| [Blank image-review sheet](descriptive_stage/image_validation/reviewer_1.csv) | Documents the planned blinded review, not completed image validation |

Read product codes as strings. In the primary data, `category` identifies the four food groups, `nutriscore_grade` holds the exported grade, and `organic_cue` and `no_added_sugar_cue` record tags. Zero means not tagged, not confirmed package absence. Nutrients are cleaned grams per 100 g or 100 ml, including sodium in grams; missing values remain missing. The descriptive script uses the existing nutrient validity fields rather than cleaning the data again.

The exported grade has an unresolved algorithm version. The conditional 2023 calculations are not fully verified or harmonized and do not replace it. The [feasibility report](harmonization/feasibility_report.md) explains the missing information and category rules.

The review sheet contains 160 unique products and hides recorded cue status and Nutri-Score. The planned instrument asks for both cues. Actual assessment used one reviewer and a repeat subset by the same reviewer. The descriptive script regenerates the deterministic 32-product second-review sample and the separate analyst key. Do not give the key or analytical data to blinded reviewers.

## What remains local

The raw export, saved taxonomies, reference sources, historical reports and generated intermediate outputs remain local. Seven historical auxiliary inputs also remain outside Git:

- `data/audit2/definitions.json`
- `data/audit2/run_manifest.json`
- `data/audit2/validation_review_sheet.csv`
- `data/audit2/validation_second_reviewer.csv`
- `data/audit2/validation_sampling_key.csv`
- `data/audit2/image_check_sample.csv`
- `data/processed/validation/cumulative_sparse_cells.csv`

These are needed for parts of the earlier cleaning and validation workflow. Some historical audit work also uses local extraction caches. The GitHub repository does not independently reproduce that entire workflow. The isolated legacy runner reproduces the quantitative Early Results workflow from included derived data; the revised Python workflow is documented in the [reproduction guide](../docs/REPRODUCIBILITY.md). A new OFF download cannot substitute for the archived snapshot.

## Attribution

Contains information from [Open Food Facts](https://world.openfoodfacts.org/data), September 24, 2026 snapshot, under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Package images are not bundled; the review sheet contains links whose accessibility may change, and images have separate rights. Downloaded reference sources retain their original notices.

## Redistribution of the included derived datasets

The included product-level derived datasets are distributed under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/), with attribution to Open Food Facts contributors. Preserve this notice and the license link when redistributing them; derivative databases remain subject to the license’s share-alike terms. The machine-readable cohort and conditional calculation datasets are available in this repository. Their transformations are documented in the retained code and research guides. This data license does not license code, academic documents or package images.
