# Data and measurement guide

The fixed cohort is `data/processed/primary_analysis_provisional.csv.gz`, 17,275 unique product codes. SHA-256: `7ce213dfcfef3a5891bfb1f2d7481f43c9c7365c1431783ff5d8960b29d73715`.

| Fields | Meaning |
| --- | --- |
| `code` | Product identifier; read as text to preserve leading zeros |
| `category` | breakfast_cereals, yogurts, bars or packaged_snacks; mutually exclusive |
| `organic_cue`, `no_added_sugar_cue` | Recorded OFF tag, 0/1; zero is not verified package absence |
| `nutriscore_grade` | Original exported a–e; algorithm version unresolved |
| `*_g_per_100g_or_ml` | Cleaned sugar, sodium, saturated_fat, fiber and protein; source units grams |
| `valid_*` | Existing nutrient validity flags; eligible values remain finite, missing values remain blank |
| `brand_tag_count`, `brand_cluster_candidate` | Exact single-tag brand grouping candidate; incomplete and not a verified company hierarchy |
| `source_row` | Original export row including its header |

The revised nutrient tables report sodium in mg by multiplying grams by 1,000. No other nutrient unit changes. Outcome-specific available cases are retained, rather than requiring all five nutrients. The original cleaning code and [data guide](../data/README.md) describe earlier range and consistency rules.

The conditional score file is joined by product code. Only nonblank `conditional_recomputed_grade_2023` records enter the 11,379-product comparison. Agreement does not authenticate algorithm routing, ingredients or the exported version.

## Image review

The public 160-product instrument is blank. Sampling used the 16 category-by-joint-tag strata, ten products each, with 32 selected for repeat assessment. The actual review was by the same reviewer on both passes. Historical references to an independent second reviewer describe the original plan, not what occurred.

Manuscript aggregates report 152 interpretable records per cue, two indeterminate and six blank. Among interpretable tagged records, 47/75 no-added-sugar claims and 9/78 organic claims were unidentified. The 47 N/A entries across all reviewed products are a different count. These are manuscript-reported aggregates, not results reconstructed here from verified product-level classifications.

Candidate local spreadsheets containing 160 sample identifiers were found, including a version whose raw free-text entries have 47 n/a, two unable-to-determine and six blanks. The coding column lacks a header, versions differ and typographical variants occur. Their authoritative status and repeat-review linkage are unresolved. They remain private and are not included. Do not infer validated absence from ambiguous text, fabricate review records or claim independent inter-rater reliability. Public reconstruction remains limited even though candidate local material exists.
