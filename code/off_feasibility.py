"""Reproducible feasibility audit of the fixed 2026-09-24 OFF TSV snapshot.

Run with bundled/system Python + pandas + numpy. No statistical model is fitted.
Run --extract once, then rerun without it to reuse the reduced local cache.
"""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
import itertools
import json
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlparse

import numpy as np
import pandas as pd

# Source files and study definitions
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data/raw'
OUT = ROOT / 'data/audit2'
OUT.mkdir(exist_ok=True)
MARKETS = {
    'United States': 'en:united-states',
    'France': 'en:france',
    'Germany': 'en:germany',
    'Spain': 'en:spain',
    'United Kingdom': 'en:united-kingdom'
}
GROUPS = ['breakfast_cereals', 'yogurts', 'bars', 'packaged_snacks']
CLAIMS = ['high_protein', 'low_fat', 'no_added_sugar', 'organic', 'plant_based']
NUTRIENTS = {
    'sugar': 'sugars_100g',
    'sodium': 'sodium_100g',
    'saturated_fat': 'saturated-fat_100g',
    'fiber': 'fiber_100g',
    'protein': 'proteins_100g'
}
CAT_ROOTS = {
    'breakfast_cereals': ['en:breakfast-cereals'],
    'yogurts': ['en:yogurts', 'en:non-dairy-yogurts'],
    'bars': [
        'en:cereal-bars',
        'en:protein-bars',
        'en:energy-bars',
        'en:nut-bars',
        'en:seed-bars',
        'fr:barres-aux-fruits'
    ],
    'packaged_snacks': [
        'en:crisps',
        'en:crackers-appetizers',
        'en:puffed-salty-snacks',
        'en:popcorn',
        'en:extruded-crispbreads'
    ]
}
CAT_EXCLUSIONS = [
    'en:baby-foods',
    'en:beverages',
    'en:frozen-foods',
    'en:porridge',
    'en:yogurt-drinks',
    'en:meal-replacements',
    'en:cheese-puff-pastries'
]
# Exact legacy token observed in the saved export; unrecognized in the live taxonomy.
LEGACY_EXCLUSIONS = ['en:drinkable-yogurts']
LABEL_ROOTS = {
    'high_protein': ['en:high-proteins'],
    'low_fat': ['en:low-fat'],
    'no_added_sugar': ['en:no-added-sugar'],
    'organic': ['en:organic'],
    'plant_based': ['en:plant-based', 'en:certified-plant-based']
}


# Category and recorded-cue rules
def tokens(value):
    return set((t.strip() for t in str(value).split(',') if t.strip()))


def descendants(tax, roots):
    """Traverse exact parent links; fail if a configured root is not canonical."""
    children = {}
    for (token, node) in tax.items():
        for parent in node.get('parents', []):
            children.setdefault(parent, set()).add(token)
    assert all((r in tax for r in roots)), roots
    (result, todo) = (set(), list(roots))
    while todo:
        node = todo.pop()
        if node not in result:
            result.add(node)
            todo.extend(children.get(node, []))
    return result
CT = json.loads((RAW / 'categories_taxonomy.json').read_text())
LT = json.loads((RAW / 'labels_taxonomy.json').read_text())
CSETS = {k: descendants(CT, v) for (k, v) in CAT_ROOTS.items()}
CEX = descendants(CT, CAT_EXCLUSIONS) | set(LEGACY_EXCLUSIONS)
LSETS = {k: descendants(LT, v) for (k, v) in LABEL_ROOTS.items()}
REDUCED_FAT = descendants(LT, ['en:reduced-fat'])
# Reduced-fat descendants can inherit low-fat. Keep those cases ambiguous.
LSETS['low_fat'] -= REDUCED_FAT
CONFLICTS = {'organic': {'en:non-organic'}, 'plant_based': {'en:non-vegan'}}


def classify(category_text):
    category_tokens = tokens(category_text)
    flags = [bool(category_tokens & CSETS[k]) for k in GROUPS]
    reason = ''
    category = ''
    if any(flags):
        if category_tokens & CEX:
            reason = 'explicit_exclusion'
        elif sum(flags[:3]) > 1:
            reason = 'conflicting_core_categories'
        else:
            category = next((k for (k, present) in zip(GROUPS, flags) if present))
    return (*flags, category, reason, bool(category_tokens & descendants_cache['snacks']))
descendants_cache = {'snacks': descendants(CT, ['en:snacks'])}


def label_status(text, claim):
    label_tokens = tokens(text)
    if claim == 'low_fat' and label_tokens & REDUCED_FAT:
        return 'ambiguous'
    has_cue = bool(label_tokens & LSETS[claim])
    if has_cue and label_tokens & CONFLICTS.get(claim, set()):
        return 'ambiguous'
    return 'tagged' if has_cue else 'untagged'


def image_kind(value):
    """A URL eligibility check, NOT an assertion of readability or availability."""
    try:
        p = urlparse(value)
        safe = (
            p.scheme in {'http', 'https'}
            and p.hostname in {'images.openfoodfacts.org', 'static.openfoodfacts.org'}
        )
        if not safe or not re.search('\\.(jpg|jpeg|png|webp)$', p.path, re.I):
            return 'invalid_or_missing'
        return 'front_url' if re.search(
            '/front_[a-z_-]+\\.\\d+\\.(\\d+|full)\\.(jpg|jpeg|png|webp)$',
            p.path,
            re.I
        ) else 'other_image_url'
    except ValueError:
        return 'invalid_or_missing'


def write_definitions():
    definitions = dict(
        category_roots=CAT_ROOTS,
        category_exclusion_roots=CAT_EXCLUSIONS,
        legacy_exclusions=LEGACY_EXCLUSIONS,
        category_expanded={k: sorted(v) for (k, v) in CSETS.items()},
        category_exclusions_expanded=sorted(CEX),
        label_roots=LABEL_ROOTS,
        label_included={k: sorted(v) for (k, v) in LSETS.items()},
        low_fat_ambiguous=sorted(REDUCED_FAT),
        label_contradictions=CONFLICTS
    )
    # Convert sets in contradictions to ordinary lists.
    definitions['label_contradictions'] = {k: sorted(v) for (k, v) in CONFLICTS.items()}
    (OUT / 'definitions.json').write_text(json.dumps(definitions, indent=2, ensure_ascii=False))
    rows = []
    for (kind, tax, sets) in [('category', CT, CSETS), ('label', LT, LSETS)]:
        for (group, members) in sets.items():
            for token in sorted(members):
                rows.append(dict(
                    kind=kind,
                    variable=group,
                    token=token,
                    name=tax[token].get('name', {}).get('en', ''),
                    parents='|'.join(tax[token].get('parents', []))
                ))
    pd.DataFrame(rows).to_csv(OUT / 'taxonomy_token_manifest.csv', index=False)
    label_table = []
    for token in sorted(set(LT) | set(pd.read_csv(ROOT / 'data/audit/label_tags.csv').tag)):
        row = {'token': token, 'canonical_in_taxonomy': token in LT}
        for claim in CLAIMS:
            row[claim] = label_status(token, claim)
        label_table.append(row)
    pd.DataFrame(label_table).to_csv(OUT / 'label_token_inclusion_exclusion.csv', index=False)


# Extract candidate products
def extract():
    fields = [
        'code',
        'url',
        'product_name',
        'brands',
        'brands_tags',
        'categories_tags',
        'countries_tags',
        'labels',
        'labels_tags',
        'nutriscore_grade',
        'nutriscore_score',
        'image_url',
        'image_ingredients_url',
        'image_nutrition_url',
        'ingredients_text',
        'packaging_tags',
        'quantity',
        'completeness',
        'states_tags',
        'data_quality_errors_tags',
        'owner',
        'brand_owner',
        'created_t',
        'last_modified_t',
        'last_updated_t',
        'last_image_t',
        'no_nutrition_data',
        'fat_100g',
        'carbohydrates_100g',
        'salt_100g',
        *NUTRIENTS.values()
    ]
    records = []
    totals = Counter()
    market_counts = {k: Counter() for k in ['ALL', *MARKETS]}
    overlaps = Counter()
    seen = set()
    duplicates = set()
    t0 = time.monotonic()
    for chunk in pd.read_csv(
        RAW / 'en.openfoodfacts.org.products.csv.gz',
        sep='\t',
        quoting=csv.QUOTE_NONE,
        dtype=str,
        keep_default_na=False,
        usecols=fields,
        chunksize=30000
    ):
        totals['full_rows'] += len(chunk)
        for code in chunk.code:
            if code in seen:
                duplicates.add(code)
            seen.add(code)
        classified = pd.DataFrame(
            [classify(x) for x in chunk.categories_tags],
            columns=[
                *['raw_' + g for g in GROUPS],
                'category',
                'category_exclusion',
                'broad_snacks'
            ],
            index=chunk.index
        )
        chunk = pd.concat([chunk, classified], axis=1)
        mts = chunk.countries_tags.map(tokens)
        for (market, tag) in MARKETS.items():
            chunk['market_' + market] = mts.map(lambda x: tag in x)
        any_market = chunk[['market_' + m for m in MARKETS]].any(axis=1)
        raw_target = chunk[['raw_' + g for g in GROUPS]].any(axis=1)
        assigned = chunk.category.ne('')
        for market in market_counts:
            m = pd.Series(True, index=chunk.index) if market == 'ALL' else chunk['market_' + market]
            market_counts[market].update(dict(
                all_products=int(m.sum()),
                categories_populated=int((m & chunk.categories_tags.ne('')).sum()),
                broad_snacks=int((m & chunk.broad_snacks).sum()),
                raw_target=int((m & raw_target).sum()),
                assigned=int((m & assigned).sum()),
                explicit_exclusion=int((m & chunk.category_exclusion.eq('explicit_exclusion')).sum()),
                conflicting_core_categories=int((m & chunk.category_exclusion.eq('conflicting_core_categories')).sum())
            ))
        for (mask_name, mask) in [
            ('global', pd.Series(True, index=chunk.index)),
            ('five_market_union', any_market)
        ]:
            for (a, b) in itertools.combinations(GROUPS + ['broad_snacks'], 2):
                av = chunk[a if a == 'broad_snacks' else 'raw_' + a]
                bv = chunk[b if b == 'broad_snacks' else 'raw_' + b]
                overlaps[mask_name, a, b] += int((mask & av & bv).sum())
        totals['five_market_union'] += int(any_market.sum())
        totals['five_market_union_categories_populated'] += int((any_market & chunk.categories_tags.ne('')).sum())
        totals['five_market_union_raw_target'] += int((any_market & raw_target).sum())
        totals['five_market_union_assigned'] += int((any_market & assigned).sum())
        records.append(chunk.loc[raw_target].copy())
        if totals['full_rows'] % 300000 == 0:
            print(
                f"Extracted through {totals['full_rows']:,} rows, {time.monotonic() - t0:.0f}s",
                flush=True
            )
    totals['unique_codes'] = len(seen)
    totals['duplicate_codes'] = len(duplicates)
    products = pd.concat(records, ignore_index=True)
    products['duplicate_code'] = products.code.isin(duplicates)
    products.to_pickle(RAW / 'off_audit2_target_cache.pkl.gz')
    # Local self-generated cache only; never load an untrusted pickle.
    (OUT / 'extraction_summary.json').write_text(json.dumps(
        dict(totals=totals, seconds=round(time.monotonic() - t0, 1), rows_cached=len(products)),
        indent=2
    ))
    pd.DataFrame([dict(country=k, **v) for (k, v) in market_counts.items()]).to_csv(OUT / 'country_universe.csv', index=False)
    pd.DataFrame([dict(scope=k[0], category_a=k[1], category_b=k[2], overlap=n) for (k, n) in overlaps.items()]).to_csv(OUT / 'category_overlaps.csv', index=False)
    return products


# Apply definitions and nutrient checks
def derive(products):
    products = products.copy()
    products['market_n'] = products[['market_' + m for m in MARKETS]].sum(axis=1)
    products['assigned'] = products.category.ne('')
    products['valid_code'] = products.code.str.fullmatch('[0-9]+') & ~products.duplicate_code
    products['nutriscore'] = products.nutriscore_grade.isin(list('abcde'))
    products['labels_populated'] = products.labels_tags.str.strip().ne('')
    products['image_kind'] = products.image_url.map(image_kind)
    products['image_url_eligible'] = products.image_kind.ne('invalid_or_missing')
    products['image_front_url'] = products.image_kind.eq('front_url')
    for (key, field) in NUTRIENTS.items():
        num = pd.to_numeric(products[field], errors='coerce')
        products['numeric_' + key] = num
        products['valid_' + key] = np.isfinite(num) & num.between(0, 40 if key == 'sodium' else 100)
    fat = pd.to_numeric(products.fat_100g, errors='coerce')
    carbs = pd.to_numeric(products.carbohydrates_100g, errors='coerce')
    products['sugar_gt_carbs'] = np.isfinite(carbs) & (products.numeric_sugar > carbs + 0.5)
    products['satfat_gt_fat'] = np.isfinite(fat) & (products.numeric_saturated_fat > fat + 0.5)
    products['macros_gt_105'] = (
        np.isfinite(fat)
        & np.isfinite(carbs)
        & (fat + carbs + products.numeric_protein > 105)
    )
    products['support_nutrient_invalid'] = (
        products.fat_100g.ne('')
        & (~np.isfinite(fat)
        | ~fat.between(0, 100))
        | products.carbohydrates_100g.ne('')
        & (~np.isfinite(carbs)
        | ~carbs.between(0, 100))
    )
    products['invalid_observed_nutrient'] = False
    for (key, field) in NUTRIENTS.items():
        products['invalid_observed_nutrient'] |= products[field].str.strip().ne('') & ~products['valid_' + key]
    products['nutrition_conflict'] = products[[
        'sugar_gt_carbs',
        'satfat_gt_fat',
        'macros_gt_105',
        'support_nutrient_invalid',
        'invalid_observed_nutrient'
    ]].any(axis=1)
    products['no_nutrition_flag'] = products.no_nutrition_data.str.strip().str.lower().isin(['on', '1', 'true', 'yes'])
    products['all_five_valid'] = products[['valid_' + k for k in NUTRIENTS]].all(axis=1)
    products['four_valid'] = products[['valid_' + k for k in ['sugar', 'sodium', 'saturated_fat', 'protein']]].all(axis=1)
    products['base'] = (
        products.assigned
        & products.valid_code
        & products.nutriscore
        & products.four_valid
        & ~products.nutrition_conflict
        & ~products.no_nutrition_flag
    )
    # Primary outcome availability does not require every supplementary nutrient.
    products['likely_sample'] = (
        products.assigned
        & products.valid_code
        & products.nutriscore
        & products.labels_populated
        & ~products.nutrition_conflict
        & ~products.no_nutrition_flag
    )
    products['four_nutrient_sample'] = products.base & products.labels_populated
    products['likely_with_images'] = products.likely_sample & products.image_front_url
    products['likely_all_five'] = products.likely_sample & products.all_five_valid
    products['strict_sample'] = products.likely_all_five & products.image_front_url
    products['brand_available'] = products.brands.str.strip().ne('')
    products['ingredients_available'] = products.ingredients_text.str.strip().ne('')
    products['nutrition_image_available'] = products.image_nutrition_url.map(image_kind).ne('invalid_or_missing')
    products['packaging_available'] = products.packaging_tags.str.strip().ne('')
    products['quantity_available'] = products.quantity.str.strip().ne('')
    products['owner_available'] = products.owner.str.strip().ne('')
    products['brand_owner_available'] = products.brand_owner.str.strip().ne('')
    products['quality_error_recorded'] = products.data_quality_errors_tags.str.strip().ne('')
    products['completeness_numeric'] = pd.to_numeric(products.completeness, errors='coerce').where(lambda x: np.isfinite(x))
    products['completeness_over_one'] = products.completeness_numeric.gt(1)
    products['completeness_capped'] = products.completeness_numeric.clip(0, 1)
    for field in ['last_modified_t', 'last_image_t']:
        products[field + '_date'] = pd.to_datetime(
            pd.to_numeric(products[field], errors='coerce'),
            unit='s',
            errors='coerce',
            utc=True
        )
    products['modified_since_2025'] = products.last_modified_t_date.ge(pd.Timestamp('2025-01-01', tz='UTC'))
    products['image_since_2025'] = products.last_image_t_date.ge(pd.Timestamp('2025-01-01', tz='UTC'))
    products['image_over_two_years_before_modification'] = (products.last_modified_t_date - products.last_image_t_date).dt.days > 730
    for claim in CLAIMS:
        products[claim] = products.labels_tags.map(lambda x: label_status(x, claim))
    return products


# Compare coverage and provisional samples
def summarize(products):
    unique_products = products.loc[products.assigned & products.market_n.gt(0)].copy()
    metric_names = [
        'nutriscore',
        *['valid_' + k for k in NUTRIENTS],
        'all_five_valid',
        'four_valid',
        'labels_populated',
        'image_url_eligible',
        'image_front_url',
        'base',
        'likely_sample',
        'likely_with_images',
        'four_nutrient_sample',
        'likely_all_five',
        'strict_sample',
        'nutrition_conflict'
    ]
    (coverage, claims, grades, flows, attrition) = ([], [], [], [], [])
    for market in [*MARKETS, 'Five-country union']:
        m = unique_products if market == 'Five-country union' else unique_products.loc[unique_products['market_' + market]]
        for category in GROUPS:
            cell = m.loc[m.category.eq(category)]
            row = dict(country=market, category=category, n=len(cell))
            for metric in metric_names:
                row[metric + '_n'] = int(cell[metric].sum())
                row[metric + '_pct'] = 100 * row[metric + '_n'] / len(cell) if len(cell) else None
            coverage.append(row)
            for claim in CLAIMS:
                raw_pos = cell.loc[cell[claim].eq('tagged')]
                ar = dict(
                    country=market,
                    category=category,
                    claim=claim,
                    tagged_total=len(raw_pos),
                    tagged_grade_A_E=int(raw_pos.nutriscore.sum()),
                    tagged_grade_not_applicable=int(raw_pos.nutriscore_grade.eq('not-applicable').sum()),
                    tagged_grade_unknown_or_blank=int(raw_pos.nutriscore_grade.isin(['unknown', '']).sum()),
                    tagged_valid_four=int(raw_pos.four_valid.sum()),
                    tagged_nutrition_conflict=int(raw_pos.nutrition_conflict.sum()),
                    tagged_likely=int(raw_pos.likely_sample.sum())
                )
                attrition.append(ar)
                pool = cell.loc[cell.likely_sample]
                tagged = pool.loc[pool[claim].eq('tagged')]
                untagged_products = pool.loc[pool[claim].eq('untagged')]
                rec = dict(
                    country=market,
                    category=category,
                    claim=claim,
                    n_category=len(cell),
                    n_likely=len(pool),
                    tagged_n=len(tagged),
                    untagged_n=len(untagged_products),
                    ambiguous_n=int(pool[claim].eq('ambiguous').sum()),
                    pair_usable_n=len(tagged) + len(untagged_products),
                    tagged_with_front_url=int(tagged.image_front_url.sum()),
                    untagged_with_front_url=int(untagged_products.image_front_url.sum()),
                    tagged_all_five=int(tagged.all_five_valid.sum()),
                    untagged_all_five=int(untagged_products.all_five_valid.sum()),
                    tagged_four_nutrients=int(tagged.four_valid.sum()),
                    untagged_four_nutrients=int(untagged_products.four_valid.sum())
                )
                for grade in 'abcde':
                    rec['tagged_' + grade] = int(tagged.nutriscore_grade.eq(grade).sum())
                    rec['untagged_' + grade] = int(untagged_products.nutriscore_grade.eq(grade).sum())
                # Sparse-cell checks are diagnostics, not a power calculation.
                rec['tagged_grade_levels'] = tagged.nutriscore_grade.nunique()
                rec['untagged_grade_levels'] = untagged_products.nutriscore_grade.nunique()
                rec['minimum_cumulative_side'] = min(
                    [min(
                        int(x.nutriscore_grade.isin(list('abcde')[:cut]).sum()),
                        int((~x.nutriscore_grade.isin(list('abcde')[:cut])).sum())
                    ) for x in [tagged, untagged_products] for cut in range(1, 5)],
                    default=0
                )
                rec['screen'] = (
                    'no_within_category_contrast' if min(len(tagged), len(untagged_products)) == 0 else 'sparse' if min(len(tagged), len(untagged_products)) < 30
                    or rec['minimum_cumulative_side'] < 5 else 'count_support_only'
                )
                claims.append(rec)
            for (cohort, mask) in [
                ('all_assigned', cell.assigned),
                ('likely_sample', cell.likely_sample),
                ('strict_sample', cell.strict_sample)
            ]:
                for grade in [*'abcde', 'unknown', 'not-applicable', '<blank>']:
                    vals = cell.loc[mask, 'nutriscore_grade'].replace('', '<blank>')
                    grades.append(dict(
                        country=market,
                        category=category,
                        cohort=cohort,
                        grade=grade,
                        n=int(vals.eq(grade).sum())
                    ))
        steps = [
            ('assigned_target', pd.Series(True, index=m.index)),
            ('valid_unique_code', m.valid_code),
            ('nutriscore_A_E', m.nutriscore),
            ('no_nutrition_conflict', ~m.nutrition_conflict & ~m.no_nutrition_flag),
            ('labels_populated', m.labels_populated)
        ]
        keep = pd.Series(True, index=m.index)
        previous = len(m)
        for (step, mask) in steps:
            keep &= mask
            n = int(keep.sum())
            flows.append(dict(
                country=market,
                step=step,
                remaining=n,
                removed_this_step=previous - n
            ))
            previous = n
        assert int(keep.sum()) == int(m.likely_sample.sum())
    pd.DataFrame(coverage).to_csv(OUT / 'country_category_coverage.csv', index=False)
    pd.DataFrame(claims).to_csv(OUT / 'claim_country_category.csv', index=False)
    pd.DataFrame(attrition).to_csv(OUT / 'claim_attrition.csv', index=False)
    pd.DataFrame(grades).to_csv(OUT / 'nutriscore_distributions.csv', index=False)
    pd.DataFrame(flows).to_csv(OUT / 'inclusion_flow.csv', index=False)
    # Documentation selection comparisons retain fixed country/category denominators.
    docs = [
        'brand_available',
        'ingredients_available',
        'nutrition_image_available',
        'image_front_url',
        'labels_populated',
        'packaging_available',
        'quantity_available',
        'owner_available',
        'brand_owner_available',
        'quality_error_recorded',
        'modified_since_2025',
        'image_since_2025',
        'image_over_two_years_before_modification',
        'all_five_valid',
        'nutrition_conflict',
        'completeness_over_one'
    ]
    selection = []
    for (dimension, levels) in [
        ('overall', ['Five-country union']),
        ('country', list(MARKETS)),
        ('category', GROUPS)
    ]:
        for level in levels:
            sub = unique_products if dimension == 'overall' else unique_products.loc[unique_products['market_' + level]] if dimension == 'country' else unique_products.loc[unique_products.category.eq(level)]
            for status in ['retained', 'excluded']:
                z = sub.loc[sub.likely_sample.eq(status == 'retained')]
                row = dict(
                    dimension=dimension,
                    level=level,
                    status=status,
                    n=len(z),
                    completeness_n=int(z.completeness_numeric.notna().sum()),
                    completeness_mean=z.completeness_numeric.mean(),
                    completeness_capped_mean=z.completeness_capped.mean(),
                    completeness_median=z.completeness_numeric.median()
                )
                for metric in docs:
                    row[metric + '_n'] = int(z[metric].sum())
                    row[metric + '_pct'] = 100 * z[metric].mean() if len(z) else None
                selection.append(row)
    pd.DataFrame(selection).to_csv(OUT / 'retained_vs_excluded.csv', index=False)
    # Complete cross-cell comparison, plus normalized brand tag retention (brands can overlap).
    detail = []
    for market in MARKETS:
        for category in GROUPS:
            sub = (
                unique_products.loc[unique_products['market_' + market]
                & unique_products.category.eq(category)]
            )
            for status in ['retained', 'excluded']:
                z = sub.loc[sub.likely_sample.eq(status == 'retained')]
                detail.append(dict(
                    country=market,
                    category=category,
                    status=status,
                    n=len(z),
                    completeness_mean=z.completeness_numeric.mean(),
                    brand_pct=100 * z.brand_available.mean(),
                    image_pct=100 * z.image_front_url.mean(),
                    ingredients_pct=100 * z.ingredients_available.mean(),
                    quality_error_pct=100 * z.quality_error_recorded.mean()
                ))
    pd.DataFrame(detail).to_csv(OUT / 'selection_by_country_category.csv', index=False)
    brand_counts = {}
    for row in unique_products.itertuples():
        for brand in tokens(row.brands_tags):
            c = brand_counts.setdefault(brand, [0, 0])
            c[0] += 1
            c[1] += int(row.likely_sample)
    pd.DataFrame([dict(
        brand_tag=k,
        total=v[0],
        retained=v[1],
        retained_pct=100 * v[1] / v[0]
    ) for (k, v) in sorted(brand_counts.items(), key=lambda x: -x[1][0])]).to_csv(OUT / 'brand_retention.csv', index=False)
    # Explicit taxonomy flags and a broad-parent sensitivity.
    taxonomy_checks = []
    for (group, roots) in CAT_ROOTS.items():
        member = unique_products.categories_tags.map(lambda x: bool(tokens(x) & CSETS[group]))
        direct = unique_products.categories_tags.map(lambda x: bool(tokens(x) & set(roots)))
        taxonomy_checks.append(dict(
            group=group,
            matched_by_any_descendant=int(member.sum()),
            matched_by_roots=int(direct.sum()),
            descendant_only=int((member & ~direct).sum())
        ))
    pd.DataFrame(taxonomy_checks).to_csv(OUT / 'taxonomy_match_checks.csv', index=False)
    issues = Counter((t for value in unique_products.data_quality_errors_tags for t in tokens(value)))
    pd.DataFrame(issues.most_common(), columns=['error_tag', 'products']).to_csv(OUT / 'quality_error_frequencies.csv', index=False)
    unknown_labels = Counter((t for value in unique_products.labels_tags for t in tokens(value) if t not in LT))
    pd.DataFrame(
        unknown_labels.most_common(),
        columns=['unrecognized_label_token', 'products']
    ).to_csv(OUT / 'unrecognized_label_tokens.csv', index=False)
    # Pairwise market overlaps help avoid treating duplicate-market rows as independent.
    overlaps = []
    for (a, b) in itertools.combinations(MARKETS, 2):
        z = unique_products.loc[unique_products['market_' + a] & unique_products['market_' + b]]
        overlaps.append(dict(
            country_a=a,
            country_b=b,
            assigned=len(z),
            likely=int(z.likely_sample.sum())
        ))
    pd.DataFrame(overlaps).to_csv(OUT / 'market_overlaps.csv', index=False)
    # Co-occurrence among predictors: not mutually exclusive claims.
    co = []
    for scope in ['Five-country union', *MARKETS]:
        z = (
            unique_products.loc[unique_products.likely_sample] if scope == 'Five-country union' else unique_products.loc[unique_products.likely_sample
            & unique_products['market_' + scope]]
        )
        for (a, b) in itertools.combinations(CLAIMS, 2):
            co.append(dict(
                country=scope,
                claim_a=a,
                claim_b=b,
                both_tagged=int((z[a].eq('tagged') & z[b].eq('tagged')).sum())
            ))
    pd.DataFrame(co).to_csv(OUT / 'claim_cooccurrence.csv', index=False)
    # Separate blank, nonnumeric, nonfinite, and outside-range nutrient failures.
    nutrient_rows = []
    for scope in ['Five-country union', *MARKETS]:
        z = unique_products if scope == 'Five-country union' else unique_products.loc[unique_products['market_' + scope]]
        for category in GROUPS:
            cell = z.loc[z.category.eq(category)]
            for (key, field) in NUTRIENTS.items():
                blank = cell[field].str.strip().eq('')
                num = pd.to_numeric(cell[field], errors='coerce')
                nutrient_rows.append(dict(
                    country=scope,
                    category=category,
                    nutrient=key,
                    n=len(cell),
                    blank=int(blank.sum()),
                    nonnumeric=int((~blank & num.isna()).sum()),
                    nonfinite=int((num.notna() & ~np.isfinite(num)).sum()),
                    out_of_range=int((np.isfinite(num) & ~num.between(0, 40 if key == 'sodium' else 100)).sum()),
                    valid=int(cell['valid_' + key].sum())
                ))
    pd.DataFrame(nutrient_rows).to_csv(OUT / 'nutrient_missingness_reasons.csv', index=False)
    composition = []
    dairy = descendants(CT, ['en:yogurts'])
    nondairy = descendants(CT, ['en:non-dairy-yogurts'])
    for scope in ['Five-country union', *MARKETS]:
        z = unique_products if scope == 'Five-country union' else unique_products.loc[unique_products['market_' + scope]]
        for row in ['all_assigned', 'likely_sample']:
            sub = z if row == 'all_assigned' else z.loc[z.likely_sample]
            ys = sub.loc[sub.category.eq('yogurts'), 'categories_tags'].map(tokens)
            composition.append(dict(
                country=scope,
                cohort=row,
                yogurts=len(ys),
                dairy=int(ys.map(lambda t: bool(t & dairy)).sum()),
                nondairy=int(ys.map(lambda t: bool(t & nondairy)).sum()),
                both=int(ys.map(lambda t: bool(t & dairy) and bool(t & nondairy)).sum())
            ))
    pd.DataFrame(composition).to_csv(OUT / 'yogurt_composition.csv', index=False)
    # Save unique likely-sample rows for later summaries.
    unique_products.to_pickle(RAW / 'off_audit2_derived_cache.pkl.gz')
    return unique_products


# Select reproducible review samples
def samples(unique_products):
    seed = 20260927
    frame = (
        unique_products.loc[unique_products.valid_code
        & unique_products.image_front_url].copy().sort_values('code')
    )

    def assign_market(row):
        options = [m for m in MARKETS if row['market_' + m]]
        return options[int(
            hashlib.sha256((str(seed) + '|market|' + row.code).encode()).hexdigest(),
            16
        ) % len(options)]
    frame['validation_market'] = frame.apply(assign_market, axis=1)
    sampled = []
    strata = []
    for (claim, status, market, category) in itertools.product(CLAIMS, ['tagged', 'untagged'], MARKETS, GROUPS):
        sub = (
            frame.loc[frame[claim].eq(status)
            & frame.validation_market.eq(market)
            & frame.category.eq(category)].copy()
        )
        # Uniform pseudorandom order; stable under data order changes.
        sub['random_rank'] = sub.code.map(lambda code: hashlib.sha256(f'{seed}|{claim}|{status}|{market}|{category}|{code}'.encode()).hexdigest())
        sub = sub.sort_values('random_rank')
        n = min(5, len(sub))
        strata.append(dict(
            claim=claim,
            tag_status=status,
            validation_market=market,
            category=category,
            frame_n=len(sub),
            sample_n=n
        ))
        for row in sub.head(n).itertuples():
            sampled.append(dict(
                sample_id=f'{claim}_{row.code}',
                claim=claim,
                tag_status=status,
                validation_market=market,
                category=category,
                code=row.code,
                product_name=row.product_name,
                product_url=row.url,
                image_url=row.image_url,
                countries_tags=row.countries_tags,
                labels_populated=row.labels_populated,
                likely_sample=row.likely_sample,
                nutriscore_grade=row.nutriscore_grade,
                frame_n=len(sub),
                sample_n=n,
                inclusion_probability=n / len(sub),
                weight=len(sub) / n
            ))
    sample = pd.DataFrame(sampled)
    sample.to_csv(OUT / 'validation_sampling_key.csv', index=False)
    pd.DataFrame(strata).to_csv(OUT / 'validation_strata.csv', index=False)
    blind = sample[[
        'sample_id',
        'claim',
        'code',
        'product_name',
        'product_url',
        'image_url'
    ]].copy()
    for field in [
        'reviewer',
        'review_date',
        'outcome',
        'visible_text',
        'language',
        'package_sides_visible',
        'front_legible',
        'package_match',
        'additional_image_urls',
        'notes'
    ]:
        blind[field] = ''
    blind.to_csv(OUT / 'validation_review_sheet.csv', index=False)
    # Independent stratified technical image check: five per country-assigned category.
    checks = []
    for ((market, category), sub) in frame.groupby(['validation_market', 'category']):
        sub = sub.copy()
        sub['rank'] = sub.code.map(lambda code: hashlib.sha256(f'{seed}|image-check|{code}'.encode()).hexdigest())
        for row in sub.sort_values('rank').head(5).itertuples():
            checks.append(dict(
                code=row.code,
                image_url=row.image_url,
                product_url=row.url,
                validation_market=market,
                category=category,
                frame_n=len(sub),
                sample_n=min(5, len(sub))
            ))
    pd.DataFrame(checks).to_csv(OUT / 'image_check_sample.csv', index=False)
    # Dual-coding subset chosen before any review results are seen.
    blind['rank'] = blind.sample_id.map(lambda x: hashlib.sha256(f'{seed}|second-review|{x}'.encode()).hexdigest())
    blind.sort_values('rank').head(int(np.ceil(0.2 * len(blind)))).drop(columns='rank').to_csv(OUT / 'validation_second_reviewer.csv', index=False)
    (OUT / 'sampling_summary.json').write_text(json.dumps(
        dict(
            seed=seed,
            eligible_unique_products=len(frame),
            claim_review_tasks=len(sample),
            unique_sampled_products=sample.code.nunique(),
            technical_image_checks=len(checks)
        ),
        indent=2
    ))


# Check category and cue edge cases
def check_rules():
    assert label_status('en:vegan', 'plant_based') == 'untagged'
    assert label_status('en:plant-based-packaging', 'plant_based') == 'untagged'
    assert label_status('en:low-fat,en:reduced-fat', 'low_fat') == 'ambiguous'
    assert label_status('en:source-of-proteins', 'high_protein') == 'untagged'
    assert label_status('en:rich-in-vegetable-protein', 'high_protein') == 'tagged'
    assert label_status('en:organic,en:non-organic', 'organic') == 'ambiguous'
    assert classify('en:protein-bars')[4] == 'bars'
    assert classify('en:bars')[4] == ''
    assert classify('en:breakfast-cereals,en:yogurts')[5] == 'conflicting_core_categories'
    assert classify('en:yogurts,en:yogurt-drinks')[5] == 'explicit_exclusion'
    assert classify('en:non-dairy-yogurts')[4] == 'yogurts'
    assert classify('en:potato-fries')[4] == ''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--extract', action='store_true')
    args = parser.parse_args()
    check_rules()
    write_definitions()
    products = extract() if args.extract else pd.read_pickle(RAW / 'off_audit2_target_cache.pkl.gz')
    unique_products = summarize(derive(products))
    samples(unique_products)
    for market in MARKETS:
        z = unique_products.loc[unique_products['market_' + market]]
        print(market, len(z), int(z.likely_sample.sum()), flush=True)
    hashes = {}
    for name in ['categories_taxonomy.json', 'labels_taxonomy.json']:
        hashes[name] = hashlib.sha256((RAW / name).read_bytes()).hexdigest()
    (OUT / 'run_manifest.json').write_text(json.dumps(
        dict(
            run_utc=datetime.now(timezone.utc).isoformat(),
            python=sys.version,
            pandas=pd.__version__,
            numpy=np.__version__,
            taxonomy_hashes=hashes,
            snapshot=json.loads((ROOT / 'data/audit/summary.json').read_text()),
            assigned_five_country_union=len(unique_products),
            likely_five_country_union=int(unique_products.likely_sample.sum())
        ),
        indent=2
    ))


if __name__ == '__main__':
    main()
