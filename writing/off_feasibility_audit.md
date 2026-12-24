# Open Food Facts feasibility audit 2

Snapshot: **September 24, 2026**. Audit and live technical checks: **September 27, 2026**.

## 1. Decisions supported by this audit

**I chose France as the primary market and narrowed the question to organic and no-added-sugar cues.** France has 29,916 records in the defined categories and 17,275 provisional records for an analysis of recorded tags and the exported Nutri-Score. Germany is a useful extension; the United States is not ruled out geographically, but its recorded nutrition-claim support and nutrient documentation are materially weaker. These are OFF coverage decisions, not claims about national food markets.

**I decided against fitting the originally proposed five-claim × four-category model.** In France its predictor matrix has rank 21 for 23 columns; zero low-fat/bar and plant-based/bar cells make parts of the model non-identifiable. Pooling all five markets still leaves a zero low-fat/bar interaction. Organic and no-added-sugar have much stronger within-category contrasts, although sparse outcome tails and measurement error still need attention.

**The eventual final sample is not yet established.** The CSV does not identify the Nutri-Score version, and the live probe returned both 2021 and 2023 versions. Package-claim validation is also still pending. The counts below are reproducible feasibility counts, not a claim that every retained product has a validated package cue or a comparable versioned outcome. No statistical model was fitted.

The core tables, full token lists, review sheets and verification output remain local in `data/audit2/`; they are not included in the smaller repository. The first audit remains [off_initial_inspection.md](off_initial_inspection.md).

## 2. Data, units, and taxonomy rules

The fixed gzip contains **4,535,553 records and 211 columns**, with SHA-256 `f72687ee8bc6522054fe69dbfda6b91902c16af1ec2e043cde27bc6c29ad8176`. The full scan found **4,535,493 distinct codes**, including 60 repeated codes. The default unit is one product code, not a person, purchase, brand, or country-product pair. Rows sharing a code are excluded from candidate analysis until reconciled; they are not silently merged by name or assigned a preferred revision.

The [official category taxonomy](https://static.openfoodfacts.org/data/taxonomies/categories.json) and [official label taxonomy](https://static.openfoodfacts.org/data/taxonomies/labels.json) were retrieved September 27. Both servers reported September 24 last-modified timestamps around 14:20 UTC, approximately 85 minutes after the export's 12:55 UTC timestamp. The exact retrieved graphs and hashes are saved; they are not assumed to be a perfectly synchronized historical taxonomy. Matching uses exact IDs and graph descendants, never substrings of product names or labels.

`D(root)` means the root and all descendants reached through canonical `parents` relationships. Full expansions are saved in definitions.json (`../data/audit2/definitions.json`, local historical supporting file) and taxonomy_token_manifest.csv (`../data/audit2/taxonomy_token_manifest.csv`, local historical supporting file).

| Category | Included roots, with descendants | Expanded IDs before exclusions | Direct parent relationships |
|---|---|---|---|
| Cereals | `en:breakfast-cereals` | 135 | `en:breakfast-cereals` ← `en:breakfasts`, `en:cereals-and-their-products` |
| Yogurts | `en:yogurts`; `en:non-dairy-yogurts` | 113 | `en:yogurts` ← `en:fermented-dairy-desserts`; `en:non-dairy-yogurts` ← `en:non-dairy-desserts`, `en:non-dairy-fermented-foods` |
| Bars | `en:cereal-bars`; `en:protein-bars`; `en:energy-bars`; `en:nut-bars`; `en:seed-bars`; `fr:barres-aux-fruits` | 25 | `en:cereal-bars` ← `en:bars`; `en:protein-bars` ← `en:bodybuilding-supplements`; `en:energy-bars` ← `en:bars`, `en:bodybuilding-supplements`; `en:nut-bars` ← `en:bars`, `en:nuts-and-their-products`; `en:seed-bars` ← `en:bars`; `fr:barres-aux-fruits` ← `en:bars` |
| Selected snacks | `en:crisps`; `en:crackers-appetizers`; `en:puffed-salty-snacks`; `en:popcorn`; `en:extruded-crispbreads` | 75 | `en:crisps` ← `en:appetizers`, `en:chips-and-fries`; `en:crackers-appetizers` ← `en:appetizers`, `en:biscuits-and-crackers`; `en:puffed-salty-snacks` ← `en:appetizers`; `en:popcorn` ← `en:snacks`; `en:extruded-crispbreads` ← `en:cereals-and-potatoes`, `en:snacks` |

The useful branch relationships are:

```text
breakfasts + cereals-and-their-products → breakfast-cereals → mueslis, cereal-flakes, porridge, ...
fermented-dairy-desserts → yogurts → fruit-yogurts, greek-style-yogurts, yogurt-drinks, ...
non-dairy-desserts + non-dairy-fermented-foods → non-dairy-yogurts
snacks → sweet-snacks → bars → cereal-bars, energy-bars, nut-bars, seed-bars, fruit bars, ...
dietary-supplements → bodybuilding-supplements → protein-bars, energy-bars
protein-bars + energy-bars → protein-energy-bars
snacks → salty-snacks → appetizers → crisps, crackers-appetizers, puffed-salty-snacks
snacks → popcorn; snacks + cereals-and-potatoes → extruded-crispbreads
crackers-appetizers → pretzel (different from bread-pretzels)
```

**Recommended category boundaries.** Cereals are the breakfast-cereals family excluding porridge, to reduce dry/prepared ambiguity; this does not prove every remaining cereal is ready-to-eat. Yogurts explicitly include dairy and non-dairy alternatives, permitting the plant-based question rather than defining it away. Preserve a dairy/non-dairy subtype for later composition checks. Bars include the six listed food forms; neither the entire supplement branch nor the generic bars branch is sufficient, because the latter also includes candy and frozen bars. The fourth group should be named **selected packaged snack types**, not all packaged snacks. It includes crisps, cracker-type snacks, puffed snacks, popcorn and extruded crispbreads. It excludes unselected sweets, cakes, nuts, fries and prepared appetizers. Packaging metadata is not required because its absence does not establish that a product is unpackaged.

**Apply exclusions first:** descendants of `en:baby-foods`, `en:beverages`, `en:frozen-foods`, `en:porridge`, `en:yogurt-drinks`, `en:meal-replacements`, and `en:cheese-puff-pastries`. The exact observed legacy token `en:drinkable-yogurts` is also excluded, although it is absent from the current canonical graph. Generic `en:snack-bars`, `en:crackers`, and `en:pretzels` are not substituted for canonical IDs. Unrecognized tags do not become inclusions through approximate matching.

After exclusions, records assigned to more than one of cereals, yogurts, and bars are excluded as category conflicts. Otherwise that specific family takes precedence over a snack membership. A remaining selected-snack match goes to the snack group. This produces mutually exclusive analysis categories. The broad `en:snacks` branch is used only for audit comparisons, not as a fourth category that double-counts bars. Category assignment remains recorded OFF classification, not independently verified package identity.

Observed overlaps **before exclusions/precedence**, among records sold in at least one candidate market:

| Family A | Family B | Overlapping records |
|---|---|---|
| breakfast_cereals | yogurts | 22 |
| breakfast_cereals | bars | 121 |
| breakfast_cereals | packaged_snacks | 9 |
| breakfast_cereals | broad_snacks | 267 |
| yogurts | bars | 1 |
| yogurts | broad_snacks | 50 |
| bars | packaged_snacks | 1 |
| bars | broad_snacks | 5,743 |
| packaged_snacks | broad_snacks | 24,133 |

The five-market raw target union has 72,173 records. Explicit exclusions remove 3,283, and remaining core-category conflicts remove 137, leaving 68,753 assigned records. These totals are not the sum of overlapping country rows. The broad-snack comparison and global overlaps are in category_overlaps.csv (`../data/audit2/category_overlaps.csv`, local historical supporting file).

Some duplicate-coded records have only one copy inside the target frame; duplicate detection therefore uses the full export. The assigned five-market frame contains 10 duplicate-coded rows across 6 codes. All are excluded from the likely sample. A final analysis has one row per code.

## 3. Definitions of valid fields and candidate samples

All percentages in the country × category tables use the **N assigned records in that cell**, after category exclusions and precedence but before code/data eligibility filters. The same product can appear under multiple market tags. All five-country union rows count each source record once; retained analytical records have unique codes.

| Measure | Operational definition |
|---|---|
| Nutri-Score available | Exact `nutriscore_grade` in a, b, c, d, e. Unknown, blank and not-applicable are separate non-outcome states. Version consistency is not yet verified. |
| Sugar, saturated fat, fiber, protein valid | Numeric, finite and within 0–100 g per 100 g/ml, inclusive. Zero is retained. Blank is never imputed as zero. |
| Sodium valid | Numeric, finite and within 0–40 g per 100 g/ml, inclusive. These are grams, not milligrams. This generous plausibility bound is an audit rule, not a nutrition-claim threshold. |
| Cross-field conflicts | Sugar > carbohydrate + 0.5 g, saturated fat > fat + 0.5 g, or protein + carbohydrate + fat > 105 g, when the necessary fields are present. Recorded nonnumeric/nonfinite/out-of-range target nutrients, or invalid recorded fat/carbohydrate values, are also flagged. Missing comparison fields do not pass as verified consistent; they simply cannot be checked. |
| Labels populated | `labels_tags` is nonblank. This is a documentation criterion, not proof that every claim was recorded. |
| Eligible front-image URL | HTTP(S), known OFF image host, image extension and a selected `front_<language>.<revision>.<resolution>` filename. This verifies URL structure, not network access, package match or readability. |
| Likely sample L | Assigned category, unique numeric code, A–E grade, populated labels, no observed nutrition conflict, and no affirmative `no_nutrition_data` flag. L supports a conditional recorded-tag analysis after version/measurement validation. |
| L4 | L plus valid sugar, sodium, saturated fat and protein. Fiber is not required. |
| L5 | L plus all five valid nutrients. |
| LI | L plus eligible front-image URL. |
| Strict sensitivity subset | L5 plus eligible front-image URL. |

The primary ordinal outcome does not require all supplementary nutrients. Use outcome-specific available-case samples for individual nutrients; show L4/L5 sensitivity results later rather than discarding products solely because fiber is absent. The `_100g` convention can represent 100 g or 100 ml; the category exclusions reduce but cannot fully verify preparation/basis differences. Numeric plausibility does not confirm transcription accuracy, measured versus inferred values, or algorithm inputs. The CSV's four-nutrient gaps can be export/documentation gaps rather than a product lacking nutrition facts.

The label criterion restricts inference to products with some recorded labels. It reduces the most obvious all-blank ambiguity but does **not** create clean claim-negative controls. An alternative that retains blank labels requires a different missing-exposure treatment or package validation; those products must not silently become verified negatives.

## 4. Country × category coverage

Each entry below is **count (percentage of N)**. “Image” is eligible front-image URL; actual usability is assessed separately in Section 8.

| Market | Category | N | A–E grade | Labels | Image URL | Likely L |
|---|---|---|---|---|---|---|
| United States | Cereals | 3,561 | 3,054 (85.8%) | 1,832 (51.4%) | 3,405 (95.6%) | 1,593 (44.7%) |
| United States | Yogurts | 6,019 | 5,709 (94.8%) | 1,294 (21.5%) | 1,952 (32.4%) | 1,209 (20.1%) |
| United States | Bars | 2,114 | 1,148 (54.3%) | 1,112 (52.6%) | 1,710 (80.9%) | 521 (24.6%) |
| United States | Selected snacks | 7,397 | 6,644 (89.8%) | 2,910 (39.3%) | 5,844 (79.0%) | 2,577 (34.8%) |
| France | Cereals | 7,020 | 6,385 (91.0%) | 5,158 (73.5%) | 6,871 (97.9%) | 4,740 (67.5%) |
| France | Yogurts | 9,101 | 8,033 (88.3%) | 5,796 (63.7%) | 8,874 (97.5%) | 5,363 (58.9%) |
| France | Bars | 3,444 | 1,555 (45.2%) | 2,225 (64.6%) | 3,344 (97.1%) | 1,140 (33.1%) |
| France | Selected snacks | 10,351 | 9,763 (94.3%) | 6,276 (60.6%) | 10,131 (97.9%) | 6,032 (58.3%) |
| Germany | Cereals | 3,064 | 2,786 (90.9%) | 2,386 (77.9%) | 2,996 (97.8%) | 2,218 (72.4%) |
| Germany | Yogurts | 3,220 | 2,911 (90.4%) | 1,973 (61.3%) | 3,119 (96.9%) | 1,865 (57.9%) |
| Germany | Bars | 1,405 | 612 (43.6%) | 989 (70.4%) | 1,375 (97.9%) | 488 (34.7%) |
| Germany | Selected snacks | 2,737 | 2,539 (92.8%) | 1,556 (56.9%) | 2,679 (97.9%) | 1,488 (54.4%) |
| Spain | Cereals | 2,261 | 1,996 (88.3%) | 1,485 (65.7%) | 2,249 (99.5%) | 1,350 (59.7%) |
| Spain | Yogurts | 2,612 | 2,408 (92.2%) | 1,419 (54.3%) | 2,601 (99.6%) | 1,332 (51.0%) |
| Spain | Bars | 748 | 387 (51.7%) | 440 (58.8%) | 740 (98.9%) | 252 (33.7%) |
| Spain | Selected snacks | 2,512 | 2,321 (92.4%) | 1,396 (55.6%) | 2,505 (99.7%) | 1,321 (52.6%) |
| United Kingdom | Cereals | 1,611 | 1,400 (86.9%) | 912 (56.6%) | 1,571 (97.5%) | 815 (50.6%) |
| United Kingdom | Yogurts | 1,399 | 1,187 (84.8%) | 657 (47.0%) | 1,330 (95.1%) | 578 (41.3%) |
| United Kingdom | Bars | 872 | 402 (46.1%) | 583 (66.9%) | 843 (96.7%) | 292 (33.5%) |
| United Kingdom | Selected snacks | 2,644 | 2,293 (86.7%) | 1,261 (47.7%) | 2,497 (94.4%) | 1,141 (43.2%) |

Individual nutrient validity, with the same denominators:

| Market | Category | Sugar | Sodium | Sat. fat | Fiber | Protein | All five |
|---|---|---|---|---|---|---|---|
| United States | Cereals | 3,345 (93.9%) | 3,212 (90.2%) | 3,245 (91.1%) | 3,060 (85.9%) | 3,370 (94.6%) | 2,832 (79.5%) |
| United States | Yogurts | 5,821 (96.7%) | 5,724 (95.1%) | 5,663 (94.1%) | 5,272 (87.6%) | 5,858 (97.3%) | 5,122 (85.1%) |
| United States | Bars | 771 (36.5%) | 769 (36.4%) | 770 (36.4%) | 759 (35.9%) | 782 (37.0%) | 735 (34.8%) |
| United States | Selected snacks | 1,690 (22.8%) | 1,729 (23.4%) | 1,731 (23.4%) | 1,644 (22.2%) | 1,759 (23.8%) | 1,550 (21.0%) |
| France | Cereals | 6,458 (92.0%) | 6,274 (89.4%) | 6,441 (91.8%) | 5,305 (75.6%) | 6,469 (92.2%) | 5,155 (73.4%) |
| France | Yogurts | 8,131 (89.3%) | 7,959 (87.5%) | 8,104 (89.0%) | 3,925 (43.1%) | 8,171 (89.8%) | 3,858 (42.4%) |
| France | Bars | 3,252 (94.4%) | 3,167 (92.0%) | 3,244 (94.2%) | 2,405 (69.8%) | 3,264 (94.8%) | 2,326 (67.5%) |
| France | Selected snacks | 9,775 (94.4%) | 9,724 (93.9%) | 9,777 (94.5%) | 7,134 (68.9%) | 9,812 (94.8%) | 7,063 (68.2%) |
| Germany | Cereals | 2,949 (96.2%) | 2,825 (92.2%) | 2,936 (95.8%) | 2,604 (85.0%) | 2,962 (96.7%) | 2,516 (82.1%) |
| Germany | Yogurts | 3,045 (94.6%) | 2,950 (91.6%) | 3,017 (93.7%) | 1,253 (38.9%) | 3,063 (95.1%) | 1,232 (38.3%) |
| Germany | Bars | 1,356 (96.5%) | 1,312 (93.4%) | 1,351 (96.2%) | 1,068 (76.0%) | 1,365 (97.2%) | 1,027 (73.1%) |
| Germany | Selected snacks | 2,597 (94.9%) | 2,566 (93.8%) | 2,601 (95.0%) | 1,992 (72.8%) | 2,620 (95.7%) | 1,957 (71.5%) |
| Spain | Cereals | 2,103 (93.0%) | 2,013 (89.0%) | 2,106 (93.1%) | 1,355 (59.9%) | 2,115 (93.5%) | 1,302 (57.6%) |
| Spain | Yogurts | 2,450 (93.8%) | 2,420 (92.6%) | 2,435 (93.2%) | 686 (26.3%) | 2,460 (94.2%) | 668 (25.6%) |
| Spain | Bars | 712 (95.2%) | 701 (93.7%) | 712 (95.2%) | 449 (60.0%) | 717 (95.9%) | 437 (58.4%) |
| Spain | Selected snacks | 2,367 (94.2%) | 2,350 (93.6%) | 2,378 (94.7%) | 1,322 (52.6%) | 2,389 (95.1%) | 1,285 (51.2%) |
| United Kingdom | Cereals | 1,489 (92.4%) | 1,432 (88.9%) | 1,489 (92.4%) | 1,344 (83.4%) | 1,497 (92.9%) | 1,291 (80.1%) |
| United Kingdom | Yogurts | 1,273 (91.0%) | 1,208 (86.3%) | 1,266 (90.5%) | 813 (58.1%) | 1,286 (91.9%) | 773 (55.3%) |
| United Kingdom | Bars | 814 (93.3%) | 778 (89.2%) | 809 (92.8%) | 749 (85.9%) | 819 (93.9%) | 712 (81.7%) |
| United Kingdom | Selected snacks | 2,403 (90.9%) | 2,347 (88.8%) | 2,399 (90.7%) | 2,099 (79.4%) | 2,423 (91.6%) | 2,030 (76.8%) |

Nested sample counts make the cost of additional requirements explicit:

| Market | Category | L | L4 | L5 | LI | Strict |
|---|---|---|---|---|---|---|
| United States | Cereals | 1,593 | 1,589 | 1,475 | 1,569 | 1,451 |
| United States | Yogurts | 1,209 | 1,152 | 1,048 | 807 | 653 |
| United States | Bars | 521 | 168 | 166 | 489 | 166 |
| United States | Selected snacks | 2,577 | 886 | 846 | 2,421 | 838 |
| France | Cereals | 4,740 | 4,600 | 3,971 | 4,679 | 3,916 |
| France | Yogurts | 5,363 | 5,231 | 2,882 | 5,326 | 2,865 |
| France | Bars | 1,140 | 1,109 | 966 | 1,119 | 948 |
| France | Selected snacks | 6,032 | 5,965 | 4,888 | 5,985 | 4,853 |
| Germany | Cereals | 2,218 | 2,218 | 2,034 | 2,208 | 2,025 |
| Germany | Yogurts | 1,865 | 1,862 | 856 | 1,847 | 853 |
| Germany | Bars | 488 | 488 | 423 | 484 | 420 |
| Germany | Selected snacks | 1,488 | 1,485 | 1,224 | 1,475 | 1,212 |
| Spain | Cereals | 1,350 | 1,335 | 959 | 1,347 | 956 |
| Spain | Yogurts | 1,332 | 1,318 | 472 | 1,331 | 471 |
| Spain | Bars | 252 | 250 | 185 | 248 | 181 |
| Spain | Selected snacks | 1,321 | 1,320 | 914 | 1,318 | 911 |
| United Kingdom | Cereals | 815 | 814 | 757 | 807 | 750 |
| United Kingdom | Yogurts | 578 | 575 | 375 | 569 | 368 |
| United Kingdom | Bars | 292 | 292 | 278 | 286 | 273 |
| United Kingdom | Selected snacks | 1,141 | 1,139 | 1,043 | 1,122 | 1,024 |
| Five-country union | Cereals | 9,503 | 9,358 | 8,078 | 9,400 | 7,983 |
| Five-country union | Yogurts | 9,649 | 9,457 | 5,252 | 9,185 | 4,831 |
| Five-country union | Bars | 2,371 | 1,988 | 1,736 | 2,308 | 1,709 |
| Five-country union | Selected snacks | 11,399 | 9,637 | 7,870 | 11,170 | 7,802 |

Full precision and numeric missingness reasons are in country_category_coverage.csv (`../data/audit2/country_category_coverage.csv`, local historical supporting file) and nutrient_missingness_reasons.csv (`../data/audit2/nutrient_missingness_reasons.csv`, local historical supporting file). “All five valid” is joint completeness, not the average of the five percentages.

## 5. Exact candidate claim/cue variables

Each variable has three machine-recorded states: **tagged**, **untagged**, or **ambiguous**. Untagged means no included token found, not a verified absence from packaging. Brand, product-name, ingredient-inference, nutrient thresholds and category membership are not used as claim evidence.

| Variable | Included exact tokens | Exclusions and ambiguity |
|---|---|---|
| High protein | `en:high-proteins`, `en:rich-in-vegetable-protein` | `en:source-of-proteins` alone does not qualify. Protein-bar categories and protein content do not establish a package claim. |
| Low fat | `en:low-fat`, only when no reduced-fat-family token occurs | Any of the 13 reduced-fat tokens below makes status ambiguous, even if low-fat is present. `en:no-fat` and the broad `en:low-or-no-fat` parent alone do not qualify. |
| No added sugar | `en:no-added-sugar` | Low sugar, sugar-free (`en:no-sugar`), no added sweeteners, and measured zero sugar are not interchangeable claims. |
| Organic | `en:organic` plus all 1,571 descendant IDs in the pinned label graph, including certification codes | A simultaneous `en:non-organic` tag is ambiguous. Bio in a name, a brand, or an unrecognized token is not sufficient. Certification ancestry records a cue, not independent certification verification. |
| Plant-based | `en:plant-based`, `en:certified-plant-based` | Vegan, vegetarian, plant-based food categories, ingredient-derived vegan status, `en:100-vegetable`, and plant-based packaging do not qualify. A simultaneous `en:non-vegan` tag is ambiguous. |

The 13 low-fat ambiguity tokens are `en:reduced-fat`, `en:10-less-fat`, `en:15-less-fat`, `en:20-less-fat`, `en:25-less-fat`, `en:30-less-fat`, `en:35-less-fat`, `en:40-less-fat`, `en:45-less-fat`, `en:50-less-fat`, `en:55-less-fat`, `en:60-less-fat`, and `en:65-less-fat`.

This matters because OFF's hierarchy places reduced fat below low fat. A low-fat ancestor can therefore be generated from reduced-fat information. Excluding those records from the strict low-fat contrast is conservative and can discard packages carrying both statements; image review is needed to resolve them. Broadening to low/reduced/no-fat would change the research question and should be a separately named sensitivity definition, not a way to inflate the original exposure count.

Organic has a large descendant set because national and certifier IDs sit below organic parents. The complete **included and excluded token-by-variable decisions** for every canonical or observed label token are saved in label_token_inclusion_exclusion.csv (`../data/audit2/label_token_inclusion_exclusion.csv`, local historical supporting file). Unknown/concatenated tokens remain untagged by these rules, with a separate unrecognized-token audit (`../data/audit2/unrecognized_label_tokens.csv`, local historical supporting file); they are not silently corrected by substring matching. Multilingual normalization is inherited from OFF's pinned canonical taxonomy, not performed by translating free text in this audit.

## 6. Usable counts for every claim × category × market

Cells below are **tagged / untagged / ambiguous within L**. A claim-specific contrast uses tagged + untagged records and excludes ambiguous ones. Neither the denominator nor its untagged component has yet been validated as package truth. Claims can co-occur, so columns must not be added.

### United States

| Category | High protein | Low fat | No added sugar | Organic | Plant-based |
|---|---|---|---|---|---|
| Cereals | 3 / 1,590 / 0 | 8 / 1,585 / 0 | 73 / 1,520 / 0 | 376 / 1,217 / 0 | 2 / 1,591 / 0 |
| Yogurts | 1 / 1,208 / 0 | 4 / 1,205 / 0 | 39 / 1,170 / 0 | 505 / 704 / 0 | 1 / 1,208 / 0 |
| Bars | 1 / 520 / 0 | 0 / 521 / 0 | 8 / 513 / 0 | 89 / 432 / 0 | 1 / 520 / 0 |
| Selected snacks | 0 / 2,577 / 0 | 4 / 2,565 / 8 | 9 / 2,568 / 0 | 397 / 2,180 / 0 | 3 / 2,574 / 0 |

### France

| Category | High protein | Low fat | No added sugar | Organic | Plant-based |
|---|---|---|---|---|---|
| Cereals | 54 / 4,686 / 0 | 41 / 4,691 / 8 | 453 / 4,287 / 0 | 2,409 / 2,331 / 0 | 2 / 4,738 / 0 |
| Yogurts | 117 / 5,246 / 0 | 29 / 5,321 / 13 | 146 / 5,217 / 0 | 1,760 / 3,603 / 0 | 3 / 5,360 / 0 |
| Bars | 8 / 1,132 / 0 | 0 / 1,139 / 1 | 87 / 1,053 / 0 | 303 / 837 / 0 | 0 / 1,140 / 0 |
| Selected snacks | 18 / 6,014 / 0 | 12 / 5,946 / 74 | 111 / 5,921 / 0 | 1,348 / 4,684 / 0 | 1 / 6,031 / 0 |

### Germany

| Category | High protein | Low fat | No added sugar | Organic | Plant-based |
|---|---|---|---|---|---|
| Cereals | 11 / 2,207 / 0 | 6 / 2,209 / 3 | 180 / 2,038 / 0 | 1,177 / 1,041 / 0 | 0 / 2,218 / 0 |
| Yogurts | 31 / 1,834 / 0 | 27 / 1,838 / 0 | 99 / 1,766 / 0 | 682 / 1,183 / 0 | 5 / 1,860 / 0 |
| Bars | 1 / 487 / 0 | 0 / 488 / 0 | 83 / 405 / 0 | 173 / 315 / 0 | 0 / 488 / 0 |
| Selected snacks | 9 / 1,479 / 0 | 2 / 1,471 / 15 | 30 / 1,458 / 0 | 353 / 1,135 / 0 | 0 / 1,488 / 0 |

### Spain

| Category | High protein | Low fat | No added sugar | Organic | Plant-based |
|---|---|---|---|---|---|
| Cereals | 6 / 1,344 / 0 | 16 / 1,334 / 0 | 108 / 1,242 / 0 | 496 / 854 / 0 | 1 / 1,349 / 0 |
| Yogurts | 34 / 1,298 / 0 | 25 / 1,305 / 2 | 80 / 1,252 / 0 | 246 / 1,085 / 1 | 1 / 1,331 / 0 |
| Bars | 1 / 251 / 0 | 0 / 252 / 0 | 29 / 223 / 0 | 40 / 212 / 0 | 0 / 252 / 0 |
| Selected snacks | 3 / 1,318 / 0 | 0 / 1,312 / 9 | 14 / 1,307 / 0 | 156 / 1,165 / 0 | 0 / 1,321 / 0 |

### United Kingdom

| Category | High protein | Low fat | No added sugar | Organic | Plant-based |
|---|---|---|---|---|---|
| Cereals | 12 / 803 / 0 | 16 / 799 / 0 | 127 / 688 / 0 | 72 / 743 / 0 | 2 / 813 / 0 |
| Yogurts | 44 / 534 / 0 | 26 / 549 / 3 | 82 / 496 / 0 | 91 / 487 / 0 | 1 / 577 / 0 |
| Bars | 4 / 288 / 0 | 0 / 292 / 0 | 39 / 253 / 0 | 21 / 271 / 0 | 2 / 290 / 0 |
| Selected snacks | 9 / 1,132 / 0 | 2 / 1,117 / 22 | 24 / 1,117 / 0 | 31 / 1,110 / 0 | 0 / 1,141 / 0 |

### Five-country union

| Category | High protein | Low fat | No added sugar | Organic | Plant-based |
|---|---|---|---|---|---|
| Cereals | 75 / 9,428 / 0 | 68 / 9,424 / 11 | 845 / 8,658 / 0 | 4,094 / 5,409 / 0 | 6 / 9,497 / 0 |
| Yogurts | 179 / 9,470 / 0 | 68 / 9,566 / 15 | 392 / 9,257 / 0 | 3,095 / 6,553 / 1 | 8 / 9,641 / 0 |
| Bars | 14 / 2,357 / 0 | 0 / 2,370 / 1 | 210 / 2,161 / 0 | 559 / 1,812 / 0 | 3 / 2,368 / 0 |
| Selected snacks | 39 / 11,360 / 0 | 18 / 11,262 / 119 | 153 / 11,246 / 0 | 2,138 / 9,261 / 0 | 4 / 11,395 / 0 |

The complete claim_country_category.csv (`../data/audit2/claim_country_category.csv`, local historical supporting file) also contains image-supported and nutrient-complete counts, separate A–E counts for each tag state, and cumulative-threshold sparsity diagnostics. claim_attrition.csv (`../data/audit2/claim_attrition.csv`, local historical supporting file) distinguishes absent grades from lost nutrient or documentation eligibility.

### Why the bar results need special interpretation

| France bar subtype (overlapping) | All assigned | A–E | Not applicable | Likely L |
|---|---|---|---|---|
| en:protein-bars | 1,532 | 2 | 1,530 | 2 |
| en:energy-bars | 392 | 1 | 391 | 1 |
| en:cereal-bars | 1,525 | 1,336 | 115 | 957 |
| en:nut-bars | 246 | 200 | 33 | 169 |
| en:seed-bars | 0 | 0 | 0 | 0 |
| fr:barres-aux-fruits | 115 | 92 | 16 | 77 |

Across the five-market frame, 218 bars have a high-protein tag; 203 have a not-applicable grade, only 15 have A–E, and 14 enter L. This is exposure-related outcome availability, not merely a small random loss. OFF places protein bars under a supplement branch; the data are consistent with category-related score inapplicability, although the CSV cannot establish the reason for every product.

Keep the broad bar category for descriptive and nutrient coverage work, but describe any Nutri-Score comparison as **scorable snack bars**, not all protein bars. Do not manufacture scores or override OFF's category exclusions to increase N. If the research question must retain protein bars as a central group, nutrient-level outcomes are a more defensible backup than assuming that the scored subset represents them.

## 7. Missingness and selection

Within the 68,753-record assigned five-market frame, 32,922 are retained in L and 35,831 excluded. This comparison conditions on having recognizable target-category information; it cannot characterize uncategorized products that truly belong in the study.

| Documentation measure | Retained (N=32,922) | Excluded (N=35,831) |
|---|---|---|
| Brand recorded | 30,641 (93.1%) | 28,329 (79.1%) |
| Ingredients recorded | 26,344 (80.0%) | 22,528 (62.9%) |
| Nutrition-image URL | 29,256 (88.9%) | 23,485 (65.5%) |
| Front-image URL | 32,063 (97.4%) | 29,312 (81.8%) |
| Packaging tags | 12,226 (37.1%) | 5,502 (15.4%) |
| Quantity recorded | 24,603 (74.7%) | 16,190 (45.2%) |
| Owner field | 4,127 (12.5%) | 984 (2.7%) |
| Brand-owner field | 2,486 (7.6%) | 6,916 (19.3%) |
| Any quality-error tag | 1,226 (3.7%) | 1,673 (4.7%) |
| Image dated 2025 or later | 8,954 (27.2%) | 6,857 (19.1%) |
| Image >2 years before last modification | 20,169 (61.3%) | 19,239 (53.7%) |
| All five nutrients valid | 22,936 (69.7%) | 16,865 (47.1%) |
| Completeness mean (as recorded) | 0.722 | 0.576 |
| Completeness median | 0.688 | 0.575 |

Retention and completeness by market and category:

| Stratum | Retained | Excluded | Retained % | Completeness retained/excluded | Brand recorded retained/excluded |
|---|---|---|---|---|---|
| United States | 5,900 | 13,191 | 30.9% | 0.615 / 0.524 | 87.9% / 70.3% |
| France | 17,275 | 12,641 | 57.7% | 0.760 / 0.609 | 93.7% / 80.5% |
| Germany | 6,059 | 4,367 | 58.1% | 0.774 / 0.667 | 98.1% / 93.6% |
| Spain | 4,255 | 3,878 | 52.3% | 0.692 / 0.562 | 95.1% / 89.8% |
| United Kingdom | 2,826 | 3,700 | 43.3% | 0.725 / 0.607 | 93.3% / 85.9% |
| Cereals | 9,503 | 6,337 | 60.0% | 0.706 / 0.581 | 93.5% / 82.7% |
| Yogurts | 9,649 | 11,651 | 45.3% | 0.762 / 0.562 | 94.7% / 73.6% |
| Bars | 2,371 | 5,328 | 30.8% | 0.717 / 0.608 | 96.2% / 87.2% |
| Selected snacks | 11,399 | 12,515 | 47.7% | 0.702 / 0.572 | 90.7% / 78.8% |

Retained products are more documented on several dimensions. Completeness partly incorporates the information used in selection, so its difference is partly mechanical and should not be interpreted as an independent causal effect. It is not automatically an appropriate regression control. **989** assigned records have completeness above 1 (maximum 1.1). Means above use the raw recorded score; capped-at-one sensitivity means are also saved. Do not describe this score as a verified percentage complete.

The full comparisons include country × category documentation (`../data/audit2/selection_by_country_category.csv`, local historical supporting file), brand-tag retention (`../data/audit2/brand_retention.csv`, local historical supporting file), claim-status retention (`../data/audit2/selection_by_claim_status.csv`, local historical supporting file), and quality-error frequencies (`../data/audit2/quality_error_frequencies.csv`, local historical supporting file). Brand tags and markets can overlap. Missing owner/source fields cannot distinguish crowdsourcing from producer submissions with certainty. Modification dates often reflect database maintenance; they are not package dates, and an old image may not represent the formulation used for the current nutrition record.

**Missing-data recommendation:** do not assume MCAR, do not impute unrecorded claims as absent, and do not impute fiber as zero. Report complete flow and field-specific denominators. Use nutrient-specific available-case analyses, with L4/L5 and LI sensitivity cohorts. Keep a labeled untagged comparator for a study of recorded tags; if the intended estimand is actual package claims, collect validated exposures or use an explicitly justified measurement-error analysis. The audit does not identify the missingness mechanism, and a large sample cannot remove this selection bias.

## 8. Image availability and reproducible claim-validation plan

All 61,375 front-image URL records in the assigned union pass the structural rule, but **the number with genuinely usable claim imagery remains unknown**. A separate stratified technical check selected five unique eligible products per assigned market × category cell, for 100 images. **99/100 were accessible and decodable**; one returned HTTP 404. The images were not manually rated for claim readability or complete package coverage. Smallest observed dimensions included 112-pixel width and 103-pixel height, so successful decoding is not a readability guarantee. The 99/100 result is a pilot description, not an exact population-wide usability percentage.

See image_check_results.csv (`../data/audit2/image_check_results.csv`, local historical supporting file) for timestamps, URLs, response status and dimensions. [OFF image documentation](https://openfoodfacts.github.io/openfoodfacts-server/api/how-to-download-images/) describes selected front images and the full-resolution/source-image metadata needed for later review. A front crop alone cannot establish absence from the rest of the package.

| Assigned market | Images checked | Accessible/decodable |
|---|---|---|
| France | 20 | 20 |
| Germany | 20 | 20 |
| Spain | 20 | 20 |
| United Kingdom | 20 | 19 |
| United States | 20 | 20 |

### Actual sampling performed

The eligible validation frame is **61,365 unique products** in the assigned five-market categories with a front-image URL, regardless of grade or whether labels are populated. This allows evaluation of untagged products with blank label fields and of products excluded from L.

Seed: **20260927**. Multi-market products are assigned once to one of their recorded candidate markets using a deterministic SHA-256 pseudorandom assignment. This “validation market” is a stratification device, not an inferred exclusive sales market. Within each claim × tagged/untagged status × category × assigned-market stratum, take the first min(5, N) products in an independently seeded hash order. Each frame product has a known n/N inclusion probability for its claim; weights are N/n. Empty or small positive strata are retained as such, not filled with handpicked products.

This produced **878 claim-review tasks on 864 unique products**. The same product can support more than one claim task. The files contain actual sampled codes and image/product links, not just a proposed plan.

| Claim | Tagged frame | Tagged sampled | Untagged frame | Untagged sampled |
|---|---|---|---|---|
| High protein | 525 | 85 | 60,840 | 100 |
| Low fat | 163 | 60 | 61,053 | 100 |
| No added sugar | 2,058 | 100 | 59,307 | 100 |
| Organic | 10,503 | 100 | 50,861 | 100 |
| Plant-based | 34 | 33 | 61,331 | 100 |

Use validation_review_sheet.csv (`../data/audit2/validation_review_sheet.csv`, local historical supporting file) for the first reviewer; it hides tag status and Nutri-Score. Keep validation_sampling_key.csv (`../data/audit2/validation_sampling_key.csv`, local historical supporting file) separate. An independently chosen 20% subset is in validation_second_reviewer.csv (`../data/audit2/validation_second_reviewer.csv`, local historical supporting file) for blinded duplicate coding. Full stratum sizes are in validation_strata.csv (`../data/audit2/validation_strata.csv`, local historical supporting file).

### Coding protocol

1. Verify package/product identity and record language, image dates when available, visible sides and whether the image matches the formulation. Inspect the front first. If needed, follow the product link and retrieve existing full-resolution or additional package views; save their URLs and access dates. Do not search selectively for evidence only when the tag is positive.
2. Record the exact visible phrase or certification mark supporting the focal claim. High protein is distinct from source of protein; low fat from reduced/no fat; no added sugar from sugar-free; organic is a broader cue; plant-based wording/certification is distinct from vegan. Do not infer claims from nutrient values or ingredient composition. If language cannot be reliably interpreted, record it as unreadable/unassessable rather than guessing.
3. Use one primary outcome from the table below, plus notes and the observed text. A clear positive can be confirmed from a partial package image, but a negative assessment requires the predefined coverage to be complete. For this project, the target is package claims, so a legible front alone is insufficient to establish absence elsewhere.
4. Preserve inaccessible and unassessable selections. Do not replace them with convenient, clearer products. Recheck transient access failures on a documented later date, preserving both outcomes.
5. Reconcile the duplicate-coding disagreements after independent review. Report raw agreement and a chance-adjusted measure such as Cohen's kappa for assessable binary coding; report the five-way outcome agreement and unassessable rates separately. A rare claim can make kappa unstable, so it should not be the sole reliability result.

| Review outcome | Definition |
|---|---|
| confirmed_claim | Explicit matching text/mark is legible on the matching package; record evidence and side. |
| no_visible_claim | No matching cue in the predefined, fully covered and readable package views; describes those views, not an absolute guarantee about all versions. |
| unreadable_image | Relevant text/marks or language cannot be reliably read/interpreted. |
| insufficient_package_coverage | Readable views exist, but parts needed to assess absence are missing; no positive found in visible areas. |
| inaccessible_image | Image cannot be retrieved after documented checks; preserve HTTP/network result. |

If the package itself cannot be matched to the record, use insufficient_package_coverage with a package-mismatch note and leave the binary truth unresolved.

### Reliability estimands and limits

First report each review outcome by recorded status, claim and category, plus unassessable fractions. Among conclusive assessments, estimate (with sampling weights) the proportion of tagged products confirmed by imagery and the proportion of **untagged** products with a visible claim. The latter is an omission proportion conditional on being untagged; it is **not** the conventional false-negative rate.

For a weighted sensitivity estimate, combine both sampled tag states: weighted confirmed claims among tagged / weighted confirmed claims across tagged and untagged. The conventional false-negative rate is its complement. Specificity needs weighted no-visible-claim cases across both arms. These estimates apply only to the eligible, unambiguous, image-bearing frame and sufficiently assessable package views; they cannot establish reliability for products without images. Analyze blank-label and populated-label untagged products separately where counts permit. Do not count inaccessible, unreadable or incomplete coverage as negatives.

Use strata-aware bootstrap intervals, clustering repeated tasks by product for combined analyses. Pilot strata of five have poor precision; use the pilot to estimate assessability and size a larger validation effort before relying on fine category/country-specific error rates. Ambiguous low-fat or contradictory-label records are excluded from these two sampling arms and need a separate targeted adjudication if that exposure remains in the study.

## 9. Geographic recommendation and inclusion flow

| Market | Assigned target records | Likely L | Retained % | L4 | LI | High protein tags in L | No-added-sugar tags | Organic tags | Plant-based tags |
|---|---|---|---|---|---|---|---|---|---|
| United States | 19,091 | 5,900 | 30.9% | 3,795 | 5,286 | 5 | 129 | 1,367 | 7 |
| France | 29,916 | 17,275 | 57.7% | 16,905 | 17,109 | 197 | 797 | 5,820 | 6 |
| Germany | 10,426 | 6,059 | 58.1% | 6,053 | 6,014 | 52 | 392 | 2,385 | 5 |
| Spain | 8,133 | 4,255 | 52.3% | 4,223 | 4,244 | 44 | 231 | 938 | 2 |
| United Kingdom | 6,526 | 2,826 | 43.3% | 2,820 | 2,784 | 69 | 272 | 215 | 5 |
| Five-country union | 68,753 | 32,922 | 47.9% | 30,440 | 32,063 | 307 | 1,600 | 9,886 | 21 |

**Primary recommendation: products recorded as sold in France.** This provides 17,275 provisional records across all four categories, 17,109 with front-image URLs, 797 no-added-sugar tags and 5,820 organic tags. France has much larger absolute support than Germany with a similar retention rate. It also avoids duplicating multi-market products across regression rows. This recommendation comes from observed coverage, not the student's residence or an a priori Europe-only rule.

**Tradeoffs:** France alone limits geographic interpretation and will require French-language package review. It does not solve weak low-fat/plant-based recording, selective bar scoring, or algorithm-version inconsistencies. Germany offers additional usable data but adds language and market-overlap handling. Spain and the UK can support secondary coverage comparisons, with smaller claim-specific cells. The U.S. has substantial category counts and A–E coverage, so U.S.-only is possible for a narrower recorded-organic question; it is poorly supported for the original five-claim interaction question. In the U.S., only 5 high-protein tags enter L across all categories, and requiring the four core nutrients reduces L from 5,900 to 3,795. This is an export-specific coverage finding, not evidence that U.S. packages lack those claims.

Pooling is an optional sensitivity analysis, not a cure for rare claims: the five-market union has only 21 plant-based tags in L and zero low-fat tags among bars. Countries denote markets of sale, not manufacture. A product sold in multiple countries must stay one analytical row; use market-membership indicators or a prespecified market rule rather than expanding rows. market_overlaps.csv (`../data/audit2/market_overlaps.csv`, local historical supporting file) records the overlaps.

| Proposed flow step | Remaining | Meaning |
|---|---|---|
| Full export | 4,535,553 | Starting records |
| Recorded France market | 1,263,854 | Market membership; not French manufacture |
| France raw target-family union | 31,791 | Exact root/descendant matching |
| After explicit category exclusions | 30,006 | Remove excluded food forms |
| After remaining core-category conflicts | 29,916 | Mutually exclusive category assignment |
| valid_unique_code | 29,906 | 10 removed at this step |
| nutriscore_A_E | 25,727 | 4,179 removed at this step |
| no_nutrition_conflict | 25,684 | 43 removed at this step |
| labels_populated | 17,275 | 8,409 removed at this step |
| Claim-specific ambiguous status removal | Varies by claim | Use the claim-specific table; do not silently set ambiguous to zero |
| Common Nutri-Score algorithm/version | Pending | Counts can change after versioned data extraction |
| Package-claim validation/measurement qualification | Pending | No claim absence inferred from untagged status |

The other-country and union flows are saved in inclusion_flow.csv (`../data/audit2/inclusion_flow.csv`, local historical supporting file). 636,319 of 1,263,854 France-market records have any category tags; the number of true target-category products hidden among uncategorized records is unknown. L5 (12,707), LI (17,109) and the strict subset (12,582) are parallel sensitivity branches after L, not extra mandatory steps for the primary ordinal analysis.

## 10. Outcome provenance and ordinal-model feasibility

### Resolve score version before interpreting differences

The live probe attempted 20 products, one per assigned market/category cell. It obtained 17 product records: 16 declared version 2023 and one version 2021. Three requests were rate-limited and remain unresolved; no missing provenance was imputed. The probe found no returned `tags_sources` field on successful records, which does not establish that no provenance exists elsewhere. See api_snapshot_comparison.csv (`../data/audit2/api_snapshot_comparison.csv`, local historical supporting file) and the saved API payloads.

A concrete example is barcode **3560781190965**: the CSV and live top-level field report **B**, with live `nutriscore_version=2021`, while the same API record's computed `nutriscore["2023"]["grade"]` is **A**. This demonstrates why the top-level CSV grade cannot simply be called the 2023 algorithm. Live metadata does not retrospectively prove the version of every September 24 record.

**Before final analysis:** obtain version-specific grades and applicability/computation flags from a versioned bulk source or a bounded enrichment of the chosen cohort, preferably from a contemporaneous full snapshot. Select one algorithm (2023 is a defensible candidate), retain provenance, and rerun coverage/attrition. If using live enrichment, freeze a new paired nutrition/label/score snapshot rather than silently combining new grades with old nutrition records. Do not infer grades for not-applicable products from sparse CSV inputs. The published [OFF Nutri-Score documentation](https://openfoodfacts.github.io/openfoodfacts-server/api/tutorials/get-the-nutriscore/) also distinguishes score versions and computation requirements.

### Observed grade distributions in France L

| Category | A | B | C | D | E |
|---|---|---|---|---|---|
| Cereals | 1,136 | 408 | 1,586 | 1,392 | 218 |
| Yogurts | 778 | 1,038 | 3,495 | 52 | 0 |
| Bars | 42 | 24 | 231 | 612 | 231 |
| Selected snacks | 187 | 169 | 1,249 | 3,246 | 1,181 |

The ordered A–E structure still makes ordinal regression a reasonable candidate for adequately supported contrasts, but does not itself establish proportional odds. French yogurts have no E outcomes in this cohort and few D outcomes. Sparse tails need inspection even when total N is large.

The full proposed design has 5 claim terms + 3 category indicators + 15 interactions = 23 predictor columns (plus four ordinal thresholds). Rank was checked without fitting a model, after removing ambiguous predictor statuses. A focused organic/no-added-sugar design has 11 predictor columns. Country adjustment, brand dependence and additional covariates were not included in this rank check.

| Scope | Claim set | N with unambiguous predictors | Columns | Rank |
|---|---|---|---|---|
| United States | all_five_claims | 5,892 | 23 | 21 |
| United States | organic_and_no_added_sugar | 5,900 | 11 | 11 |
| France | all_five_claims | 17,179 | 23 | 21 |
| France | organic_and_no_added_sugar | 17,275 | 11 | 11 |
| Germany | all_five_claims | 6,041 | 23 | 19 |
| Germany | organic_and_no_added_sugar | 6,059 | 11 | 11 |
| Spain | all_five_claims | 4,243 | 23 | 19 |
| Spain | organic_and_no_added_sugar | 4,254 | 11 | 11 |
| United Kingdom | all_five_claims | 2,801 | 23 | 21 |
| United Kingdom | organic_and_no_added_sugar | 2,826 | 11 | 11 |
| Five-country union | all_five_claims | 32,775 | 23 | 22 |
| Five-country union | organic_and_no_added_sugar | 32,921 | 11 | 11 |

**Recommended model scope:** retain organic and no-added-sugar as the main candidates for category interactions in a France-market analysis, conditional on version harmonization and claim validation. Both have contrasts in each category and their design has full column rank. This is a feasibility result, not a power calculation or proof of well-behaved estimates. High protein can remain descriptive or be considered separately in cereals/yogurts after validation; bars and snacks have weak support. Low fat and plant-based should remain descriptive/pilot variables under the strict definitions. Do not combine vegan with plant-based or reduced-fat with low-fat solely to solve sparse cells.

The CSV diagnostics mark a cell as sparse when either tag arm has fewer than 30 records or any A versus B–E, A–B versus C–E, A–C versus D–E, or A–D versus E split has fewer than five on a side. These are transparent screening heuristics, not universal adequacy thresholds. A zero outcome tail within a category does not by itself prove separation of a pooled proportional-odds model, but it warrants checking. By contrast, a zero predictor interaction column is directly non-identifiable.

Before fitting later, inspect exposure co-occurrence, brands/product variants, grade distributions and the actual version-harmonized cell sizes. Check proportional odds, convergence, separation, coefficient uncertainty and influential observations. Do not add all nutrients as controls for a nutrient-derived score; that would change the estimand and create mechanical dependencies. Partial proportional odds or multinomial models require more information and cannot repair a missing exposure contrast. If score availability excludes the products central to the question, use a prespecified nutrient-level backup or narrow the exposure/category question, rather than opportunistically collapsing grades.

“Marketing–nutrition discordance” can remain a descriptive sensitivity definition: a recorded/validated favorable cue with D/E, and a broader C/D/E definition. discordance_candidate_counts.csv (`../data/audit2/discordance_candidate_counts.csv`, local historical supporting file) gives the observed counts without significance tests. These cutoffs should be fixed after harmonizing score version, and do not imply a false claim, deception, consumer response or causal effect.

## 11. Dataset citation, license, and redistribution

Recommended citation, following the format in OFF's [official research guidance](https://raw.githubusercontent.com/openfoodfacts/openfoodfacts-web/main/lang/en/texts/scientific-publications.html):

> Open Food Facts. (2026). *Open Food Facts Database* [Data set; September 24, 2026 snapshot]. Retrieved September 24, 2026, from https://world.openfoodfacts.org/data. Export: https://static.openfoodfacts.org/data/en.openfoodfacts.org.products.csv.gz.

Record the snapshot hash and taxonomy retrieval details alongside the citation. No dataset DOI has been invented.

OFF's [official reuse terms](https://raw.githubusercontent.com/openfoodfacts/openfoodfacts-web/main/lang/en/texts/terms-of-use.html) and [licensing guidance](https://openfoodfacts.github.io/openfoodfacts-server/api/tutorials/license-be-on-the-legal-side/) specify **ODbL 1.0** for the database, **DbCL 1.0** for individual data contents, and **CC BY-SA 3.0** for product images. Academic analysis is permitted under these licenses; separate permission is not required for the licensed use. Attribution should identify Open Food Facts and link to the database, or the relevant product page for product-specific material.

For a publicly redistributed cleaned/subset database, preserve notices and include the ODbL license/link and source attribution. Publicly used derivative databases are subject to share-alike. ODbL also requires offering the derivative database or a machine-readable alteration file/method, including additional contents, when publicly using the derivative or a produced work from it. A paper or figure is a produced work and is not automatically required to use ODbL for its prose, but source/license attribution still applies; private internal analysis differs from public reuse. See [ODbL §§4.2–4.6](https://opendatacommons.org/licenses/odbl/1-0/).

Suggested notice: “Contains information from Open Food Facts, available under the Open Database License (ODbL) 1.0.” Link the database name and license. Preserve code/product links and the transformation recipe when distributing a cleaned dataset. Images have their separate [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) attribution/share-alike conditions; retained product links provide contributor attribution under OFF's terms. The image license does not remove independent rights in package artwork or trademarks. This audit distributes URLs and review sheets rather than republishing package photographs.

DATA_ATTRIBUTION.md (`../data/audit2/DATA_ATTRIBUTION.md`, local historical supporting file) accompanies the tabular audit outputs. No publication, external upload, or contact with OFF was performed.

## 12. Reproducibility, checks, and what remains

The historical audit used `off_feasibility.py --extract`, `check_off_images.py` and local diagnostic/report scripts. The included source scripts still need the archived raw export, taxonomies and auxiliary inputs. This stage cannot be reconstructed from GitHub alone; see the [data guide](../data/README.md).

The image checker additionally uses Pillow and network access, and pauses between requests. Its live results can change; retain this run's responses rather than treating a later check as identical. The script now stops API probing on HTTP 429; three rate-limited requests in the recorded first run remain documented. The offline audit can be rerun without `--extract` from the locally generated reduced cache. The script reads only that trusted local cache. Taxonomy files and the original snapshot must remain fixed to reproduce these numbers.

Verified: snapshot SHA-256; actual graph roots; exact-token edge cases (including inherited low-fat and excluded protein-source/vegan proxies); unique retained codes; country/category coverage reconciliation; tagged/untagged/ambiguous and A–E totals; valid sampling probabilities; and consistency of image-check frames. verification.json (`../data/audit2/verification.json`, local historical supporting file) records these checks. Python/package versions and taxonomy hashes are in run_manifest.json (`../data/audit2/run_manifest.json`, local historical supporting file).

The remaining substantive work is **score-version harmonization and manual package validation**, followed by rerunning the final inclusion counts. The audit is sufficient to explain the current feasibility constraints and recommend a narrower scope; it is not sufficient to claim measured tag reliability, nationally representative prevalence, uniform-version Nutri-Score results, or a validated final statistical model.
