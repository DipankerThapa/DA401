# Nutri-Score harmonization feasibility: fixed September 24, 2026 snapshot

## Decision

**Partial numerical recomputation is feasible; a fully verified common-version outcome is not yet established. No regression, image coding or live-product enrichment was performed.**

There are **11,379 / 17,275 (65.87%)** products with usable recorded inputs for the **2023 general-food formula**, after the checks below. Requiring those inputs would remove **5,896 (34.13%)**, disproportionately yogurts. Conditional grades match the export for **11,297 / 11,379 (99.28%)**. I used these calculations to check feasibility, not to replace the original outcome automatically.

This distinction matters: the TSV contains a FVL field, but not the per-value provenance, estimation modifiers, preparation basis or all ingredient proportions needed to verify faithful official classification. Some study-category products also need special branches. The number of fully verified, correctly routed products is **not established**, rather than proven zero or equal to 11,379. I therefore did not treat any record as a verified harmonized outcome. A saved ingredient list may permit further manual recovery; the missing-input counts are not proof that recovery from the snapshot is impossible.

## Candidate algorithm and authoritative sources

Investigated **Nutri-Score 2023 (updated algorithm)**, documented in the [Santé publique France FAQ, version 17 March 2025](https://www.santepubliquefrance.fr/sites/default/files/rdd/document/FAQ-updatedAlgo-V11.pdf), pp.26–32. This specification predates the snapshot. The [official overview](https://www.santepubliquefrance.fr/en/nutrition-and-physical-activity/nutri-score) reports introduction in France on 16 March 2025. The research design requests one version but does not name one; this is the candidate tested, not a silent change to the design or a claim that all September 2026 package logos used it.

The archived local `data/raw/export_database.pl` shows that the export writes `nutrition.aggregated_set.nutrients.<id>.value`, without its source, modifier or preparation metadata. [OFF's nutrition implementation](https://raw.githubusercontent.com/openfoodfacts/openfoodfacts-server/main/lib/ProductOpener/Nutrition.pm), downloaded only as reference code, demonstrates that FVL can come from ingredient estimation and aggregated inputs can have different sources. This current code explains a possible provenance mechanism; it does **not** establish the historic provenance of each snapshot value. The [OFF score implementation](https://raw.githubusercontent.com/openfoodfacts/openfoodfacts-server/main/lib/ProductOpener/Nutriscore.pm) cross-checks formula thresholds, but the official FAQ governs. No later product payload or saved later API probe supplied calculation inputs.

The official FAQ PDF and reference source code are preserved under `sources/`, with hashes in `run_manifest.json`. The original export and provisional cleaned files were not modified.

## Every required input and its available mapping

| Input | Fixed-export mapping | Required for | Caveat |
|---|---|---|---|
| Energy, kJ per 100 g/ml | energy-kj_100g; fallback energy_100g | General foods and beverages | Use recorded kJ; no calorie or macro reconstruction. Original and fallback agree wherever both are present. |
| Total sugars, g per 100 g/ml | sugars_100g | All branches | Total sugar, not added-sugars_100g, and not no-added-sugar cue. |
| Saturated fat, g per 100 g/ml | saturated-fat_100g | All branches | Also yields energy from saturates = 37 × grams in fats/nuts/seeds branch. |
| Salt, g per 100 g/ml | salt_100g; sodium_100g for consistency check | All branches | Salt = 2.5 × sodium in grams; never use sodium grams directly as salt. Recorded salt used in conditional calculations; conflicts are flagged, not reconciled. |
| Fibre, g per 100 g/ml | fiber_100g | All branches | Missing is not zero; no category-based fibre defaults. |
| Protein, g per 100 g/ml | proteins_100g | Required when protein points count | General: included if N<11, always for cheese; fat/nuts/seeds if N<7; always for beverages; red-meat protein points capped at 2. No extra records recoverable via conditional omission here. |
| Qualifying fruit/vegetable/legume percentage | fruits-vegetables-legumes_100g; ingredients_text | All branches | Numeric values exist, but source/modifier and detailed derivation are not exported. Plain percentage must reflect qualifying ingredients, processing and dried-content rules; do not equate any plant fraction with FVL. |
| Total fat, g per 100 g/ml | fat_100g | Fats/oils/nuts/seeds only | Needed for 100 × saturated fat / total fat; not itself a general-food scoring component. |
| Algorithm category and eligibility | categories_tags with pinned taxonomy; ingredients_text | All products | General food vs cheese vs red meat vs fat/nuts/seeds vs beverage/water. Study category is not a complete algorithm category. |
| Nut/seed proportion and qualifying ingredient types | ingredients_text; ingredients_tags (unquantified) | Potential nut/seed composite products | Mixed products >50% qualifying nuts/seeds use the special branch. No structured total nut/seed percentage in TSV; cannot infer >50% from nut-bar name or tag. |
| Red-meat proportion and meat-product identity | categories_tags; ingredients_text | Meat products if ≥20% red meat | No dedicated red-meat percentage field; unrelated composite foods are not automatically red-meat products. |
| Non-nutritive sweetener presence | additives_tags; ingredients_text | Beverages only | Qualifying EU-authorized non-nutritive sweeteners under FAQ Appendix 3 and its referenced scientific report. The appendix excludes E420/E421/E953/E956/E964–E968. Four additional negative points; absence of tags alone is not verified absence. |
| Water status | categories_tags | Beverage branch | Plain eligible water gets A; other beverage grades start at B. |
| Common preparation and measurement basis | _100g suffix; missing nutrition preparation/per/source metadata | All inputs | Export stores aggregated values per 100 g OR 100 ml. It omits per-field source, modifier and preparation flags, and full prepared nutrition tables/instructions. Cannot verify matched as-sold/as-prepared basis for every product. |
| Ingredient processing/form and recipe quantities | ingredients_text, partially quantified; no full structured ingredient percentages | FVL and category decisions | Qualifying intact/minimally processed ingredients; dried/concentrated eligible FVL gets factor 2 with denominator adjustment. Nuts/seeds are not FVL in 2023. Oils qualifying for special-fat FVL rules need separate treatment. |

The FVL calculation is not a sum of all botanical ingredients: cereals and potatoes do not qualify; nuts/seeds ceased contributing to the general-food FVL component in 2023. Eligible dried fruit/concentrates require the official factor-two weighting, with the same ingredient weights adjusted in the denominator. Qualifying oils receive specific treatment in the fats branch. Ingredient lists and unquantified tags alone do not necessarily establish these percentages. Existing numeric estimates were retained as recorded for the conditional experiment, never newly inferred from cue labels, product names or later data.

## Formula implemented and category-specific rules

The arithmetic module `code/nutriscore2023.py` uses the published point tables. For general foods, negative points are the sum for energy (0–10), sugars (0–15), saturated fat (0–10), and salt (0–20). Positive points are fibre (0–5), FVL (0,1,2,5) and, only when N<11, protein (0–7). General-food scores are N minus the eligible positive components. Grades: A ≤0; B 1–2; C 3–10; D 11–18; E ≥19. In 2023, high FVL does not override the N≥11 protein restriction. Exact threshold equality remains in the lower point tier, except the special saturated-fat ratio table uses ≥. No new rounding rule was imposed on the stored inputs.

- **Cereals:** normally general foods. Nuts/seeds >50% can change the branch. Porridge was already excluded, but preparation basis still needs verification where relevant.
- **Yogurts:** spoonable dairy and non-dairy products are generally foods; milk/drinkable yogurt/plant drinks use the beverage algorithm. They were screened out by the original category rules. Coconut-based products and cheese-family overlaps require closer routing checks. Quark is not treated as cheese by the official rule, so an OFF cheese ancestor is not enough to choose that branch.
- **Bars:** ordinary cereal/fruit bars generally use the general-food formula. Mixed products containing >50% qualifying nuts/seeds require the fats/nuts/seeds branch. Sports-nutrition products and supplements are outside official eligibility; the existence of an exported grade does not override that rule.
- **Selected snacks:** ordinary crisps/crackers/popcorn generally use general-food rules. Nuts/seeds, fats, meat or cheese overlaps require review of the actual product, not an automatic branch switch based on an ingredient or broad ancestor.
- **Fats/nuts/seeds branch:** replaces energy with 37 × saturated-fat grams, uses saturated fat / fat ×100 instead of absolute saturated-fat points, includes protein only when N<7, and sets A≤−6, B −5–2, C 3–10, D 11–18, E≥19.
- **Cheese:** always includes protein points. **Red-meat products:** qualifying meat products with ≥20% red meat cap protein points at two. **Beverages:** separate energy, sugar, protein and FVL tables, four points for qualifying non-nutritive sweeteners, always subtract eligible positive points; B≤2, C 3–6, D 7–9, E≥10, with A reserved for water.

Special-branch arithmetic is included in unit tests, but **no special branch was assigned to ambiguous cohort records**. The cohort experiment below explicitly assumes general foods. The zero beverage-overlap screen reflects recorded taxonomy, not proof of complete category documentation.

## Input availability

| category | input | n | blank | invalid_nonblank | valid |
|---|---|---|---|---|---|
| ALL | energy | 17275 | 361 | 3 | 16911 |
| ALL | sugars | 17275 | 363 | 0 | 16912 |
| ALL | saturated_fat | 17275 | 368 | 0 | 16907 |
| ALL | salt | 17275 | 361 | 0 | 16914 |
| ALL | fiber | 17275 | 4567 | 0 | 12708 |
| ALL | protein | 17275 | 361 | 0 | 16914 |
| ALL | fvl | 17275 | 3628 | 22 | 13625 |

The availability file also contains each category. Blank nutrients were never set to zero. FVL percentages outside [0,100] were not clipped. Target nutrients and salt must be finite and in [0,100] g; energy must be finite in [0,4000] kJ. The generous 4000 kJ limit is a **new plausibility screen for this feasibility experiment**, not an official scoring threshold or a change to the primary cleaning pipeline. Three energy values exceed it: codes 3004578094239, 3266191020266 and 4070757027236. Two otherwise pass the seven-input requirement, reducing the initial 11,381 count to 11,379. Their kcal values were not used to silently repair the kJ fields.

There are 22 invalid recorded FVL values (including negatives and values exceeding 100%), listed in `invalid_fvl_examples.csv`. Other apparent provenance problems exist even inside [0,100]: for example code 00089609 has FVL=96 alongside a coconut-milk-based ingredient list, which requires checking against the official treatment of coconut rather than accepting the percentage on its face. No recipe quantities were repaired automatically.

Recorded salt was used because it is the 2023 input. Salt–sodium discrepancy flags and point disagreements are retained; some point disagreements can arise near thresholds from numerical precision. They are not a finding that every flagged value is wrong. No salt/sodium averaging or substitution was performed. The only energy fallback uses the already recorded canonical kJ `energy_100g` when `energy-kj_100g` is blank (seven products in the whole cohort); no later values or new calorie-derived values were introduced.

## Feasibility and attrition by category

| category | provisional_n | seven_numeric_complete | general_arithmetic_possible | lost_if_numeric_complete_required | numeric_attrition_pct | candidates_without_screen_flags |
|---|---|---|---|---|---|---|
| ALL | 17275 | 11379 | 11379 | 5896 | 34.13 | 8212 |
| breakfast_cereals | 4740 | 3468 | 3468 | 1272 | 26.84 | 1831 |
| yogurts | 5363 | 2677 | 2677 | 2686 | 50.08 | 2311 |
| bars | 1140 | 865 | 865 | 275 | 24.12 | 373 |
| packaged_snacks | 6032 | 4369 | 4369 | 1663 | 27.57 | 3697 |

`seven_numeric_complete` counts products with the seven valid inputs. `general_arithmetic_possible` also permits missing protein if the known N≥11 makes its contribution irrelevant; it recovers no additional products in this snapshot. `candidates_without_screen_flags` is a **review-screen scenario**, not a proven faithful sample. Missing ingredient proportions and source/basis metadata still prevent a categorical certification.

The 8,212 unflagged candidates would imply loss of 9,063/17,275 (52.46%) if used as a restriction, but **that restriction has not been adopted**. Presence of any screened nut/seed ingredient is deliberately conservative: it does not mean that nuts/seeds exceed 50%. Conversely, absence of a screened token does not prove the ingredient list is complete. Requiring a truly verified harmonized score has **unknown attrition until unresolved cases are adjudicated**. If all uncertified records were excluded today, no verified analytical cohort could be claimed; that is a certification gap, not proof that all products are unscorable.

Review flags (overlapping; do not add their counts):

| flag | total | numeric_candidates |
|---|---|---|
| cheese_overlap | 78 | 52 |
| fat_overlap | 4 | 1 |
| meat_overlap | 3 | 2 |
| supplement_or_sport | 2 | 0 |
| nuts_category | 196 | 153 |
| coconut_yogurt | 140 | 92 |
| beverage_overlap | 0 | 0 |
| nuts_seeds_ingredient_screen | 3414 | 2992 |
| salt_sodium_point_disagreement | 128 | 107 |
| energy_fields_disagree | 0 | 0 |

## Conditional comparison with the exported grade

This comparison answers what the **2023 general-food arithmetic applied to the recorded inputs** produces. It does not validate input truth, applicability, manufacturer labels, or the version of the original score. Neither disagreement nor agreement identifies the historic algorithm by itself.

| category | scenario | n | agreement_n | agreement_pct |
|---|---|---|---|---|
| ALL | all_general_arithmetic | 11379 | 11297 | 99.28 |
| ALL | no_screen_flags | 8212 | 8160 | 99.37 |
| breakfast_cereals | all_general_arithmetic | 3468 | 3446 | 99.37 |
| breakfast_cereals | no_screen_flags | 1831 | 1815 | 99.13 |
| yogurts | all_general_arithmetic | 2677 | 2675 | 99.93 |
| yogurts | no_screen_flags | 2311 | 2309 | 99.91 |
| bars | all_general_arithmetic | 865 | 859 | 99.31 |
| bars | no_screen_flags | 373 | 373 | 100.0 |
| packaged_snacks | all_general_arithmetic | 4369 | 4317 | 98.81 |
| packaged_snacks | no_screen_flags | 3697 | 3663 | 99.08 |

Overall confusion table; rows = original exported grade, columns = conditional 2023 general-food grade:

| exported_grade | a | b | c | d | e |
|---|---|---|---|---|---|
| a | 1456 | 0 | 1 | 1 | 0 |
| b | 20 | 929 | 2 | 4 | 0 |
| c | 4 | 4 | 4078 | 14 | 0 |
| d | 0 | 0 | 9 | 3745 | 10 |
| e | 0 | 0 | 0 | 13 | 1089 |

All 25 cells are included in `conditional_confusion_tables.csv`, separately overall and by category, for both scenarios. The 82 disagreements in the complete-input experiment may reflect category handling, input/provenance discrepancies or score versions; they cannot be attributed solely to a version change. High agreement is compatible with many products already having 2023 grades, but does not prove it.

`recomputation_feasibility_products.csv.gz` preserves `nutriscore_grade` and `nutriscore_score`, and adds `conditional_recomputed_score_2023`, `conditional_recomputed_grade_2023`, `conditional_algorithm_version`, `conditional_algorithm_branch`, input-validity flags, component points and review reasons. Verified harmonized fields remain empty. Rows without sufficient inputs have blank conditional scores, not zero scores. No exported outcome was overwritten.

## Defensible alternatives requiring a methodological decision

1. **Recover more detail from the same dated snapshot:** locate a contemporaneous full JSON/Mongo export or other archived data containing nutrient input sets, preparation/source metadata, structured ingredient percentages and versioned score components. Verify its date and product linkage. This preserves the fixed historical design if available. Availability has not been assumed.
2. **Adjudicate using only saved snapshot evidence:** manually review recorded ingredient lists to establish official FVL point bands, nuts/seeds percentages and category routing where possible, then recompute with documented rules. A point band can suffice when an exact percentage is unavailable, but must be demonstrably bounded. Unresolved records remain missing; quantify resulting selection. This task has not performed that adjudication.
3. **Explicitly approve a conditional OFF-recorded-input 2023 measure:** accept and disclose estimated/provenance-limited inputs, define special-branch resolution and salt/energy conflict rules, and report completeness/sensitivity attrition. This would be an operational measurement decision, not established fidelity, and is not adopted here.
4. **Retain unresolved-version grades only for clearly labeled descriptive work**, while deferring the primary outcome, or formally revise the design to emphasize nutrient outcomes. The original primary-model requirement is not thereby satisfied.
5. **Use a new fully paired snapshot only if the design is explicitly changed.** Never splice current grades/nutrients into the old exposure cohort. No such data were retrieved here.

Using the original 2017/2021 algorithm is not an automatic solution: its favorable component includes nuts and selected oils, unlike the available 2023-named FVL measure, and it still needs coherent category and nutrition inputs. Changing versions would not resolve missing provenance or quantities. No alternative has been selected.

## Existing human image-validation sampling design

The existing sample is a **five-market, five-claim pilot**, not a newly drawn France-only sample of the 17,275 products. Its eligible frame is 61,365 unique numeric-code, assigned-category products with an eligible front-image URL, regardless of grade or label completeness. Seed: **20260927**. A multi-market product is assigned once to a candidate market using a deterministic SHA-256 choice. This artificial `validation_market` is not an exclusive sales market.

Strata are **claim × recorded tagged/untagged status × assigned market × food category**. Markets: France, Germany, Spain, United Kingdom, United States. Categories: breakfast cereals, yogurts, bars, selected packaged snacks. Claims: organic, no-added-sugar, high-protein, low-fat and plant-based. Within each stratum, a separate deterministic seeded hash order selects min(5,N). Sparse strata are not filled using convenience replacements. Each task has selection probability n/N and inverse probability weight N/n. Ambiguous cue cases are outside the two status arms.

The saved sample has **878 claim-review tasks on 864 unique products**. Allocation:

| claim | tag_status | tasks |
|---|---|---|
| high_protein | tagged | 85 |
| high_protein | untagged | 100 |
| low_fat | tagged | 60 |
| low_fat | untagged | 100 |
| no_added_sugar | tagged | 100 |
| no_added_sugar | untagged | 100 |
| organic | tagged | 100 |
| organic | untagged | 100 |
| plant_based | tagged | 33 |
| plant_based | untagged | 100 |

Scope relevant to the current project:

| scope | tasks | unique_products |
|---|---|---|
| all_original_tasks | 878 | 864 |
| two_main_cues_all_markets | 400 | 399 |
| two_main_cues_assigned_France | 80 | 80 |
| two_main_cues_recorded_sold_France | 102 | 102 |
| two_main_cues_in_primary_cohort | 65 | 65 |

The two main cues each have 100 tagged and 100 untagged tasks across the five markets. For each main cue, every category has 25 tagged and 25 untagged tasks across assigned markets; the France-assigned portion has five per status per category. The 80 France-assigned tasks differ from the 102 tasks whose products are recorded sold in France. Only 65 main-cue tasks overlap the provisional primary cohort. This sample does not yet provide a complete validated two-predictor subset: a product-level model needs both cue statuses, whereas tasks are claim-specific.

A deterministic independently selected **176-task subset** (ceil(20% of 878)) is allocated to the blinded second reviewer. The separate technical-image pilot has 100 products, five per assigned market × category cell; accessibility/decodability is not cue validation.

The human-facing sheet supplies `sample_id`, `claim`, `code`, `product_name`, `product_url`, `image_url`. Human reviewers must complete:

- `reviewer`, `review_date`;
- `outcome`: `confirmed_claim`, `no_visible_claim`, `unreadable_image`, `insufficient_package_coverage`, or `inaccessible_image`;
- `visible_text` (exact supporting wording/certification), `language`;
- `package_sides_visible`, `front_legible`, `package_match`;
- `additional_image_urls`, `notes` (coverage, mismatch, access dates and any uncertainty).

A positive needs legible matching evidence. A negative needs adequate predefined package coverage; front-only non-observation is insufficient. A mismatched package leaves status unresolved. Inaccessible/unreadable/incomplete cases are not negatives and are not replaced. Keep tag status, Nutri-Score and sampling key away from human reviewers. The sheet hides explicit status/grade columns, but the existing `sample_id` and `claim` reveal the target cue and product names may reveal wording; describe blinding as to recorded tag status and grade, not complete blinding to product identity or target claim.

Both reviewer sheets currently contain **zero completed outcomes**. No validation outcomes, agreement or kappa were inferred. After independent review, reconcile discrepancies, report assessability and raw agreement/kappa where suitable, and use the saved stratification weights for measurement-reliability summaries.

## Cumulative sparse-cell diagnostics for the planned proportional-odds model

`cumulative_sparse_cells.csv` was regenerated from the untouched provisional cohort and checked equal to the previous verified file. It uses the **exported grades**, not conditional recomputations. There are 64 rows: 4 categories × 2 cues × 2 recorded-cue arms × 4 cutpoints. Flags mean arm N<30 or fewer than five observations on either side of a cumulative split; this is a screening heuristic, not a fitted-model test or a power guarantee.

Flagged rows:

| category | cue | recorded_cue | threshold | n | at_or_below | above | sparse |
|---|---|---|---|---|---|---|---|
| breakfast_cereals | no_added_sugar | 1 | d | 453 | 451 | 2 | True |
| yogurts | organic | 0 | d | 3603 | 3603 | 0 | True |
| yogurts | organic | 1 | d | 1760 | 1760 | 0 | True |
| yogurts | no_added_sugar | 0 | d | 5217 | 5217 | 0 | True |
| yogurts | no_added_sugar | 1 | c | 146 | 146 | 0 | True |
| yogurts | no_added_sugar | 1 | d | 146 | 146 | 0 | True |
| packaged_snacks | no_added_sugar | 1 | d | 111 | 108 | 3 | True |

Interpretation:

- **No-added-sugar cereals:** A–D versus E has only 2 E products in the tagged arm (451 versus 2).
- **Yogurts, both cues and both arms:** A–D versus E has no E observations. These four rows reflect the same absent category tail, not four independent findings.
- **No-added-sugar yogurts:** A–C versus D/E has 146 versus 0 in the tagged arm; its A–D versus E row is also zero on the upper side.
- **No-added-sugar selected snacks:** A–D versus E has 108 versus 3 in the tagged arm.
- **Bars:** no row triggers the <5 rule, but no-added-sugar tagged bars have exactly 5 E observations; organic-tagged bars have only 7 A observations. These are borderline, not evidence of comfortable precision.

All category/cue arms have at least 30 products. Zero tails can create unstable or separating contrasts, but these marginal counts alone do not prove separation of the pooled proportional-odds model or test its proportional-odds assumption. Do not collapse grades or change the model family on this screen alone. Recompute these diagnostics after any approved harmonization changes the retained sample or grades.

## Reproduction and verification

The formula tests can run from the included code. The extraction command additionally requires the local raw export, references and historical auxiliary inputs described in the [data guide](../README.md). Using Python with pandas and numpy:

```sh
python3 code/test_nutriscore2023.py
python3 code/check_nutriscore_feasibility.py --extract
```

Omit `--extract` only to reuse this locally generated snapshot-input cache. Outputs go only to `data/harmonization/`. Input and reference hashes, versions, field/routing screens and explicit no-model/no-later-product-data status are recorded in `run_manifest.json`. Formula tests cover every point threshold, equality, special-category logic, missing versus zero and grade boundaries. Sample membership, untouched exported grades/scores, unique codes, confusion totals and the existing sparse-cell file are checked by assertions.

Contains information from Open Food Facts, available under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The downloaded OFF reference source retains its original license header. The original reference files, run manifest and report-building script remain local.
