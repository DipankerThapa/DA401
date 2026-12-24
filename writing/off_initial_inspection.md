# Open Food Facts: first dataset inspection

I first checked the structure and coverage of the downloaded file. This report records that initial inspection, before I defined the final analytical sample.

## Snapshot and unit

The September 24, 2026 export contains **4,535,553 data rows and 211 columns**.
A row is an OFF product record identified by `code`, usually a barcode. It is not a purchase, person, or sales-weighted observation. Code uniqueness and barcode validity have not yet been audited.
Compressed size: 1,275,171,186 bytes. Uncompressed size: 13,042,211,705 bytes.
SHA-256: `f72687ee8bc6522054fe69dbfda6b91902c16af1ec2e043cde27bc6c29ad8176`.

[Official export](https://static.openfoodfacts.org/data/en.openfoodfacts.org.products.csv.gz). Download response headers are retained in `data/raw/download_headers.txt`.

## Import findings

The file is UTF-8, tab-separated, with literal quotes. Default CSV quote handling failed near two million rows. A separate full raw-line check found exactly 211 fields on every line. Use `sep="\t", quoting=csv.QUOTE_NONE, dtype=str, keep_default_na=False`. No rows were skipped.
All fields are initially imported as text (pandas object dtype) to preserve identifiers and missing-value tokens. Nutrients and scores need explicit numeric conversion and validity checks before modeling. This pass measures blanks, not numerical plausibility.
Largest 10,000-row DataFrame chunk: 141.7 MiB. This is neither peak process memory nor an estimate of the full in-memory dataset.

## Actual fields and whole-database completeness

**Denominator is the entire database, not the four target categories.** Populated does not mean valid, complete, or independently verified.

| Field | Populated rows | Blank % |
|---|---:|---:|
| `code` | 4,535,553 | 0.0% |
| `product_name` | 4,199,407 | 7.4% |
| `brands` | 2,853,512 | 37.1% |
| `categories_tags` | 1,860,557 | 59.0% |
| `countries_tags` | 4,512,715 | 0.5% |
| `labels` | 1,237,466 | 72.7% |
| `labels_tags` | 1,237,462 | 72.7% |
| `nutriscore_grade` | 4,491,364 | 1.0% |
| `sugars_100g` | 2,145,861 | 52.7% |
| `sodium_100g` | 1,953,394 | 56.9% |
| `saturated-fat_100g` | 2,129,681 | 53.0% |
| `fiber_100g` | 1,033,573 | 77.2% |
| `proteins_100g` | 2,216,547 | 51.1% |
| `image_url` | 3,352,658 | 26.1% |
| `completeness` | 4,535,501 | 0.0% |
| `data_quality_errors_tags` | 173,215 | 96.2% |

For `data_quality_errors_tags`, blank means no error tag recorded; it is not itself evidence of missing quality assessment or a clean record.

Usable A–E grade tokens: **1,376,661 (30.4%)**. `unknown`, `not-applicable`, and blank are separate states, not outcome levels.

| Grade token | Rows |
|---|---:|
| unknown | 3,013,968 |
| <blank> | 44,189 |
| c | 285,878 |
| a | 201,130 |
| not-applicable | 100,735 |
| e | 385,535 |
| d | 345,295 |
| b | 158,823 |

Present: `states_tags`, `ingredients_analysis_tags`, creation/modification timestamps, `owner`, and `brand_owner`. Absent: `tags_sources`, `nutriments` as a nested object, `nutrition_grades`, `image_front_url`, and an explicit Nutri-Score algorithm-version field.
`image_url` is available for image follow-up. A populated URL does not prove the image is accessible, legible, current, or sufficient to assess every package claim. `_100g` fields can refer to 100 g or 100 ml, so liquid/prepared-product conventions still require review.

## Observed exact claim-related tokens

These counts describe recorded tokens across all products. They are not estimates of package-claim prevalence and are not finalized variables.

| Exact token | Rows |
|---|---:|
| `en:high-proteins` | 6,322 |
| `en:source-of-proteins` | 7,588 |
| `en:low-fat` | 3,257 |
| `en:reduced-fat` | 1,441 |
| `en:no-fat` | 1,619 |
| `en:no-added-sugar` | 44,797 |
| `en:organic` | 282,357 |
| `en:plant-based` | 654 |
| `en:certified-plant-based` | 104 |
| `en:vegan` | 145,155 |

The saved official label taxonomy contains multilingual synonyms. High proteins is distinct from source of proteins; low fat is distinct from reduced fat and no fat. Plant-based and Certified Plant Based are children of Vegan. Therefore a vegan parent tag alone cannot establish a plant-based wording cue. Organic certifications also require hierarchy review.
**Missing tag does not mean confirmed absence.** Reliability remains unmeasured until image validation. Front-only non-observation cannot establish absence elsewhere on packaging.
The export also includes irregular tokens such as `en:no-added-sugarno-colorings` and `en:plant-based-packaging`. A populated normalized-tag field does not guarantee that every token is a recognized taxonomy entry or the intended package cue. Broad substring matching would capture unrelated entries.

## Category and market reconnaissance

Exact category tokens below are candidates to investigate. They have not been made mutually exclusive, checked for all descendants, or adopted as inclusion criteria. Packaged snacks still needs a defensible boundary.

| Exact category token | Rows |
|---|---:|
| `en:breakfast-cereals` | 26,097 |
| `en:yogurts` | 35,528 |
| `en:non-dairy-yogurts` | 1,891 |
| `en:bars` | 15,653 |
| `en:protein-bars` | 5,478 |
| `en:cereal-bars` | 4,929 |
| `en:energy-bars` | 1,357 |
| `en:snack-bars` | 41 |
| `en:snacks` | 331,199 |

Country tags are markets, may overlap, and do not imply manufacture or national representativeness. These are all-product counts, not target-category counts or feasibility findings.

| Candidate market | Rows |
|---|---:|
| `en:united-states` | 910,130 |
| `en:france` | 1,263,854 |
| `en:germany` | 408,727 |
| `en:spain` | 354,697 |
| `en:united-kingdom` | 186,789 |

## Next empirical step

Review category taxonomy boundaries and overlaps, then calculate country × category coverage for A–E grades, valid nutrients, populated labels, and verified image availability. Compare missingness and documentation across retained and excluded records. Draw reproducible tagged-positive and untagged validation samples, with unreadable/insufficient-image outcomes and sampling weights where needed.
U.S.-only feasibility, final geography, claim definitions, exclusions, ordinal-model feasibility, and discordance cutoffs remain open. No model has been fitted and no research-design draft has been written.

## Reproduction and source notes

The included inspection script is `python3 code/inspect_off.py` (Python + pandas). The original report-building script and supporting audit outputs remain local. Keep the downloaded snapshot fixed for reproducibility. The full column list is in `data/audit/columns.json`; per-field blank counts and full tag frequency tables are alongside it.
The raw export, taxonomy, and exporter source are retained outside Git under `data/raw/`. The first ten rows are a file-prefix illustration, not a random sample. The `prefix/` outputs are explicitly partial; do not use them for inference.
[CSV field documentation](https://github.com/openfoodfacts/openfoodfacts-server/blob/main/html/data-fields.txt); [exporter source](https://github.com/openfoodfacts/openfoodfacts-server/blob/main/scripts/export_database.pl); [label taxonomy](https://github.com/openfoodfacts/openfoodfacts-server/blob/main/taxonomies/labels.txt).
Licensing/citation details and algorithm-version provenance still need to be recorded before research-design or redistribution decisions.
