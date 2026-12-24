# Implementation review before cleaning

I based the cleaning decisions on `Dipanker_Thapa_RDFinal.pdf` (October 4, 2026), read in full and stored separately from this repository. Its research question, A–E order, breakfast-cereal and cue-absence references, two interactions, proportional-odds model, secondary linear models and planned sensitivities are preserved. No model is fitted.

## Files available when I planned the cleaning

This is a historical inventory. Supporting audit files and earlier helper scripts remain local and are not all included in the smaller repository.

- Raw fixed export: `data/raw/en.openfoodfacts.org.products.csv.gz`, 4,535,553 rows, 211 fields; literal-quote TSV inside gzip.
- Pinned graphs: `data/raw/categories_taxonomy.json` and `labels_taxonomy.json`, with retrieval headers. `labels_taxonomy.txt` is also present, but the audit uses the JSON graphs.
- Audit reports: `writing/off_initial_inspection.md`, `writing/off_feasibility_audit.md`; supporting tables, manifests, image technical checks and blank reviewer sheets in `data/audit/` and `data/audit2/`.
- Python: `inspect_off.py`, `report_off.py`, `off_feasibility.py`, `off_audit2_diagnostics.py`, `check_off_images.py`, `report_off_feasibility.py` in `code/`.
- Existing processed audit caches (historically stored under raw): `off_audit2_target_cache.pkl.gz` and `off_audit2_derived_cache.pkl.gz`. These are not finalized analysis files and the new pipeline does not read or overwrite them.

## Documented rules

The second audit already implements exact category descendants, exclusions before assignment, exclusion of conflicts among cereals/yogurts/bars, and precedence of a single specific family over selected snacks. Excluded roots are baby foods, beverages, frozen foods, porridge, yogurt drinks, meal replacements and cheese puff pastries, plus exact legacy `en:drinkable-yogurts`. Yogurts include non-dairy alternatives. Category and cue expansions are frozen in `data/audit2/definitions.json`.

Duplicate detection covers the full export; unresolved repeated codes are excluded, and remaining codes must be numeric strings. The provisional L cohort requires exact a–e grades, populated labels, no observed nutrition conflict and no affirmative no-nutrition flag. Missing nutrients remain missing. Recorded invalid target/support nutrients fail consistency; bounds are 0–100 g for sugar, saturated fat, fiber, protein, fat and carbohydrate, and 0–40 g for sodium. Sugar cannot exceed carbohydrate by >0.5 g; saturated fat cannot exceed fat by >0.5 g; protein+carbohydrate+fat cannot exceed 105 g. Missing comparison fields mean uncheckable, not verified consistency.

Exact organic/no-added-sugar label roots and descendants are used. Organic plus non-organic is ambiguous. Blank labels cannot become verified cue-negative controls; nonblank labels without a cue are recorded-tag negatives only. L4, L5 and eligible-front-URL branches are already specified. Nutrient-specific samples are available cases within L, consistent with the audit's sensitivity-cohort framework.

## Missing implementation and unresolved requirements

Dedicated primary/secondary files, row-level rejection reasons, a focused validation report and a documented analysis schema are needed. No statistical model or completed manual image validation exists. A technically accessible image is not a validated cue or adequate package coverage.

**Why the cohort was still provisional:** the design requires one Nutri-Score algorithm before modeling, but the fixed export has no version field. Saved later API probes contain both 2021 and 2023 and cannot establish each historical row's version. Cleaning can produce a provisional exported-grade cohort, but cannot truthfully produce a version-harmonized, model-ready cohort. No version is inferred, no new grade is spliced into the old snapshot, and the requirement is not waived.

The two reviewer sheets have no completed outcomes. Thus the image-validated subset and validated-cue discordance cannot yet be populated; recorded-tag discordance can be reported separately as provisional. Brand fields require an explicit clustering key and review of multiple brands. Bars have major applicability-related selection; yogurt outcome tails are sparse. Reference level zero will mean recorded cue not tagged until measurement validation supports the intended package-absence interpretation.
