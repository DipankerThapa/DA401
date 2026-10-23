from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import off_feasibility as audit

# Paths and fields
ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / 'data/processed'
VALIDATION_DIR = OUTPUT_DIR / 'validation'
CUES = ['organic', 'no_added_sugar']
FIELDS = [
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
    *audit.NUTRIENTS.values()
]


def file_sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(8 * 1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def save(df, name, validation=True):
    df.to_csv((VALIDATION_DIR if validation else OUTPUT_DIR) / name, index=False)


def markdown_table(df):
    return (
        '| ' + ' | '.join(map(str, df.columns)) + ' |\n|'
        + '|'.join(['---'] * len(df.columns)) + '|\n'
        + '\n'.join(
            '| ' + ' | '.join(map(str, row)) + ' |'
            for row in df.itertuples(index=False, name=None)
        )
    )


# Read France products from the fixed snapshot
def extract():
    (counts, codes, parts) = (Counter(), Counter(), [])
    raw = audit.RAW / 'en.openfoodfacts.org.products.csv.gz'
    for chunk in pd.read_csv(
        raw,
        sep='\t',
        quoting=csv.QUOTE_NONE,
        dtype=str,
        keep_default_na=False,
        usecols=FIELDS,
        chunksize=30000
    ):
        chunk['source_row'] = chunk.index + 2
        # header is physical line 1
        codes.update(chunk.code)
        counts['full_export'] += len(chunk)
        france = chunk.countries_tags.map(lambda s: 'en:france' in audit.tokens(s))
        counts['sold_in_france'] += int(france.sum())
        z = chunk.loc[france].copy()
        cls = pd.DataFrame(
            [audit.classify(s) for s in z.categories_tags],
            index=z.index,
            columns=[
                *['raw_' + g for g in audit.GROUPS],
                'category',
                'category_exclusion',
                'broad_snacks'
            ]
        )
        z = pd.concat([z, cls], axis=1)
        target = z[['raw_' + g for g in audit.GROUPS]].any(axis=1)
        counts['france_no_selected_category_match'] += int((~target).sum())
        parts.append(z.loc[target].copy())
        if counts['full_export'] % 300000 == 0:
            print(f"Scanned {counts['full_export']:,} export rows", flush=True)
    candidate_products = pd.concat(parts, ignore_index=True)
    repeated = {k: n for (k, n) in codes.items() if n > 1}
    save(
        pd.DataFrame([{
            'code': k,
            'full_export_rows': n,
            'france_target_rows': int(candidate_products.code.eq(k).sum())
        } for (k, n) in sorted(repeated.items())]),
        'duplicate_codes.csv'
    )
    candidate_products['full_export_code_count'] = candidate_products.code.map(codes)
    candidate_products['duplicate_code'] = candidate_products.full_export_code_count.gt(1)
    for (market, tag) in audit.MARKETS.items():
        candidate_products['market_' + market] = candidate_products.countries_tags.map(lambda s: tag in audit.tokens(s))
    counts.update(
        distinct_codes=len(codes),
        repeated_codes=len(repeated),
        rows_with_repeated_codes=sum(repeated.values())
    )
    return (audit.derive(candidate_products), dict(counts))


# Build the provisional cohort and record exclusions
def main():
    VALIDATION_DIR.mkdir(parents=True, exist_ok=True)
    inputs = [
        audit.RAW / 'en.openfoodfacts.org.products.csv.gz',
        audit.RAW / 'categories_taxonomy.json',
        audit.RAW / 'labels_taxonomy.json',
        ROOT / 'code/off_feasibility.py',
        Path(__file__).resolve(),
        ROOT / 'data/audit2/definitions.json',
        ROOT / 'writing/off_feasibility_audit.md',
        ROOT / 'data/audit2/validation_review_sheet.csv',
        ROOT / 'data/audit2/validation_second_reviewer.csv'
    ]
    hashes = {str(input_path.relative_to(ROOT)): file_sha256(input_path) for input_path in inputs}
    expected = json.loads((ROOT / 'data/audit2/run_manifest.json').read_text())
    assert hashes['data/raw/en.openfoodfacts.org.products.csv.gz'] == expected['snapshot']['sha256']
    for (f, h) in expected['taxonomy_hashes'].items():
        assert hashes['data/raw/' + f] == h, 'Pinned taxonomy changed'
    defs = json.loads((ROOT / 'data/audit2/definitions.json').read_text())
    assert {k: sorted(v) for (k, v) in audit.CSETS.items()} == defs['category_expanded']
    assert sorted(audit.CEX) == defs['category_exclusions_expanded']
    # Keep recorded tags separate from the pending image review.
    for cue in CUES:
        assert sorted(audit.LSETS[cue]) == defs['label_included'][cue]
    (OUTPUT_DIR / 'definitions.json').write_text(json.dumps(defs, indent=2))
    (candidate_products, source_counts) = extract()
    flow = [
        dict(stage='full_export', remaining=source_counts['full_export'], removed=0),
        dict(
            stage='sold_in_france',
            remaining=source_counts['sold_in_france'],
            removed=source_counts['full_export'] - source_counts['sold_in_france']
        ),
        dict(
            stage='selected_category_match',
            remaining=len(candidate_products),
            removed=source_counts['france_no_selected_category_match']
        )
    ]
    inclusion_mask = pd.Series(True, index=candidate_products.index)
    candidate_products['primary_exclusion_reason'] = ''
    # Apply exclusions in order so each rejected product has one primary reason.
    gates = [
        ('category_exclusions', candidate_products.category_exclusion.ne('explicit_exclusion')),
        (
            'category_conflicts',
            candidate_products.category_exclusion.ne('conflicting_core_categories')
        ),
        ('valid_unique_code', candidate_products.valid_code),
        ('nutriscore_A_E', candidate_products.nutriscore),
        (
            'nutrition_consistency',
            ~candidate_products.nutrition_conflict & ~candidate_products.no_nutrition_flag
        ),
        ('labels_populated', candidate_products.labels_populated),
        ('unambiguous_cues', ~candidate_products[CUES].eq('ambiguous').any(axis=1))
    ]
    for (stage, gate) in gates:
        before = int(inclusion_mask.sum())
        candidate_products.loc[inclusion_mask & ~gate, 'primary_exclusion_reason'] = stage
        inclusion_mask &= gate
        flow.append(dict(
            stage=stage,
            remaining=int(inclusion_mask.sum()),
            removed=before - int(inclusion_mask.sum())
        ))
    candidate_products['primary_eligible'] = inclusion_mask
    assert (
        (inclusion_mask == candidate_products.likely_sample
        & ~candidate_products[CUES].eq('ambiguous').any(axis=1)).all()
    )
    for cue in CUES:
        candidate_products[cue + '_tag_status'] = candidate_products[cue]
        candidate_products[cue + '_cue'] = candidate_products[cue].map({'tagged': 1, 'untagged': 0}).astype('Int64').where(candidate_products.labels_populated)
    candidate_products['nutriscore_order'] = candidate_products.nutriscore_grade.map({g: i + 1 for (i, g) in enumerate('abcde')}).astype('Int64')
    candidate_products['nutriscore_version'] = 'unresolved_in_export'
    candidate_products['image_validation_status'] = 'pending_manual_review'
    candidate_products['organic_validated_cue'] = pd.Series(pd.NA, index=candidate_products.index, dtype='Int64')
    candidate_products['no_added_sugar_validated_cue'] = pd.Series(pd.NA, index=candidate_products.index, dtype='Int64')
    candidate_products['validated_discordance_DE'] = pd.Series(pd.NA, index=candidate_products.index, dtype='Int64')
    candidate_products['validated_discordance_CE'] = pd.Series(pd.NA, index=candidate_products.index, dtype='Int64')
    # A conservative candidate key only; never arbitrarily choose one of multiple tags.
    brand_tags = candidate_products.brands_tags.map(audit.tokens)
    candidate_products['brand_tag_count'] = brand_tags.map(len)
    candidate_products['brand_cluster_candidate'] = brand_tags.map(lambda s: next(iter(s)) if len(s) == 1 else '')
    non_dairy_ids = audit.descendants(audit.CT, ['en:non-dairy-yogurts'])
    candidate_products['yogurt_subtype'] = (
        candidate_products.categories_tags.map(lambda s: 'non_dairy' if audit.tokens(s)
        & non_dairy_ids else 'dairy_or_unspecified').where(candidate_products.category.eq('yogurts'), '')
    )
    for (nutrient, field) in audit.NUTRIENTS.items():
        candidate_products[nutrient + '_g_per_100g_or_ml'] = candidate_products['numeric_' + nutrient].where(candidate_products['valid_' + nutrient])
    for (name, fields) in {
        'sugar_carbohydrate': ['sugars_100g', 'carbohydrates_100g'],
        'satfat_fat': ['saturated-fat_100g', 'fat_100g'],
        'macro_sum': ['proteins_100g', 'carbohydrates_100g', 'fat_100g']
    }.items():
        values = candidate_products[fields].apply(pd.to_numeric, errors='coerce')
        candidate_products[name + '_checkable'] = np.isfinite(values).all(axis=1)
    analysis_data = candidate_products.loc[inclusion_mask].copy()
    for (cut, grades) in [('DE', ['d', 'e']), ('CE', ['c', 'd', 'e'])]:
        analysis_data['recorded_tag_discordance_' + cut] = (
            (analysis_data[[c + '_cue' for c in CUES]].eq(1).any(axis=1)
            & analysis_data.nutriscore_grade.isin(grades)).astype(int)
        )
    assert analysis_data.code.is_unique and analysis_data.code.str.fullmatch('[0-9]+').all()
    assert len(analysis_data) == 17275, 'Fixed-snapshot count differs from audit: investigate before use'
    save(candidate_products, 'france_target_cleaning_ledger.csv.gz', False)
    save(analysis_data, 'primary_analysis_provisional.csv.gz', False)
    sizes = []
    for nutrient in audit.NUTRIENTS:
        s = analysis_data.loc[analysis_data['valid_' + nutrient]]
        save(s, 'secondary_' + nutrient + '.csv.gz', False)
        sizes.append(dict(
            outcome=nutrient,
            n=len(s),
            excluded_missing_or_invalid=len(analysis_data) - len(s)
        ))
    save(pd.DataFrame(sizes), 'secondary_sample_counts.csv')
    sens = {
        'L4': analysis_data.four_valid,
        'L5': analysis_data.all_five_valid,
        'front_url_eligible': analysis_data.image_front_url,
        'L5_front_url': analysis_data.strict_sample,
        'exclude_bars': analysis_data.category.ne('bars'),
        'single_brand_tag_candidate': analysis_data.brand_cluster_candidate.ne('')
    }
    membership = analysis_data[['code', 'category']].copy()
    for (name, mask) in sens.items():
        membership[name] = mask
    membership['image_validated'] = False
    save(membership, 'sensitivity_membership.csv', False)
    counts = analysis_data.groupby('category').size().reindex(audit.GROUPS, fill_value=0).rename('n').reset_index()
    save(counts, 'category_counts.csv')
    cue_rows = []
    cells = []
    sparse = []
    for cat in audit.GROUPS:
        z = analysis_data.loc[analysis_data.category.eq(cat)]
        for cue in CUES:
            for state in [0, 1]:
                group_products = z.loc[z[cue + '_cue'].eq(state)]
                cue_rows.append(dict(
                    category=cat,
                    cue=cue,
                    recorded_cue=state,
                    n=len(group_products),
                    denominator=len(z),
                    pct=round(100 * len(group_products) / len(z), 3)
                ))
                for grade in 'abcde':
                    cells.append(dict(
                        category=cat,
                        cue=cue,
                        recorded_cue=state,
                        grade=grade,
                        n=int(group_products.nutriscore_grade.eq(grade).sum())
                    ))
                for cut in range(1, 5):
                    low = int(group_products.nutriscore_order.le(cut).sum())
                    high = len(group_products) - low
                    sparse.append(dict(
                        category=cat,
                        cue=cue,
                        recorded_cue=state,
                        threshold='abcde'[cut - 1],
                        n=len(group_products),
                        at_or_below=low,
                        above=high,
                        sparse=len(group_products) < 30 or min(low, high) < 5
                    ))
    cues = pd.DataFrame(cue_rows)
    save(cues, 'cue_counts.csv')
    save(pd.DataFrame(cells), 'cue_category_grade_cells.csv')
    save(pd.DataFrame(sparse), 'cumulative_sparse_cells.csv')
    joint_index = pd.MultiIndex.from_product(
        [audit.GROUPS, [0, 1], [0, 1]],
        names=['category', 'organic_cue', 'no_added_sugar_cue']
    )
    joint = analysis_data.groupby(['category', 'organic_cue', 'no_added_sugar_cue']).size().reindex(joint_index, fill_value=0).rename('n').reset_index()
    save(joint, 'cue_cooccurrence.csv')
    idx = pd.MultiIndex.from_product(
        [audit.GROUPS, [0, 1], [0, 1], list('abcde')],
        names=['category', 'organic_cue', 'no_added_sugar_cue', 'nutriscore_grade']
    )
    save(
        analysis_data.groupby(list(idx.names)).size().reindex(idx, fill_value=0).rename('n').reset_index(),
        'joint_cue_category_grade_cells.csv'
    )
    grades = pd.crosstab(analysis_data.category, analysis_data.nutriscore_grade).reindex(index=audit.GROUPS, columns=list('abcde'), fill_value=0).reset_index()
    save(grades, 'grade_counts.csv')
    missing = []
    for (cohort, z) in [
        ('assigned', candidate_products.loc[candidate_products.assigned]),
        ('primary_provisional', analysis_data)
    ]:
        for cat in ['ALL', *audit.GROUPS]:
            group_products = z if cat == 'ALL' else z.loc[z.category.eq(cat)]
            for (val, n) in group_products.nutriscore_grade.replace('', '<blank>').value_counts().items():
                missing.append(dict(
                    cohort=cohort,
                    category=cat,
                    field='nutriscore_grade',
                    state=val,
                    n=int(n),
                    denominator=len(group_products)
                ))
            for (nutrient, field) in audit.NUTRIENTS.items():
                raw = group_products[field].str.strip()
                num = pd.to_numeric(raw, errors='coerce')
                states = np.select(
                    [
                        raw.eq(''),
                        num.isna(),
                        ~np.isfinite(num),
                        ~group_products['valid_' + nutrient]
                    ],
                    ['blank', 'nonnumeric', 'nonfinite', 'out_of_range'],
                    default='valid'
                )
                for state in ['blank', 'nonnumeric', 'nonfinite', 'out_of_range', 'valid']:
                    missing.append(dict(
                        cohort=cohort,
                        category=cat,
                        field=field,
                        state=state,
                        n=int((states == state).sum()),
                        denominator=len(group_products)
                    ))
    save(pd.DataFrame(missing), 'missingness.csv')
    brand = []
    for cat in ['ALL', *audit.GROUPS]:
        group_products = analysis_data if cat == 'ALL' else analysis_data.loc[analysis_data.category.eq(cat)]
        sizes_b = group_products.loc[group_products.brand_cluster_candidate.ne('')].groupby('brand_cluster_candidate').size()
        brand.append(dict(
            category=cat,
            n=len(group_products),
            brands_populated=int(group_products.brand_available.sum()),
            brands_pct=round(100 * group_products.brand_available.mean(), 2),
            single_tag=int(group_products.brand_tag_count.eq(1).sum()),
            multiple_tags=int(group_products.brand_tag_count.gt(1).sum()),
            missing_tags=int(group_products.brand_tag_count.eq(0).sum()),
            candidate_clusters=len(sizes_b),
            singleton_clusters=int(sizes_b.eq(1).sum()),
            largest_cluster=int(sizes_b.max()) if len(sizes_b) else 0
        ))
    brands = pd.DataFrame(brand)
    save(brands, 'brand_coverage.csv')
    design = pd.DataFrame({cue: analysis_data[cue + '_cue'].astype(int) for cue in CUES})
    for cat in audit.GROUPS[1:]:
        design['category_' + cat] = analysis_data.category.eq(cat).astype(int)
        for cue in CUES:
            design[cue + '_x_' + cat] = design[cue] * design['category_' + cat]
    rank = int(np.linalg.matrix_rank(design.to_numpy(dtype=float)))
    save(
        pd.concat(
            [analysis_data[['code']].reset_index(drop=True), design.reset_index(drop=True)],
            axis=1
        ),
        'primary_design_matrix.csv.gz',
        False
    )
    reviews = []
    for fn in ['validation_review_sheet.csv', 'validation_second_reviewer.csv']:
        r = pd.read_csv(ROOT / 'data/audit2' / fn, dtype=str, keep_default_na=False)
        reviews.append(dict(
            file=fn,
            tasks=len(r),
            completed_outcome=int(r.outcome.str.strip().ne('').sum())
        ))
    assert sum((r['completed_outcome'] for r in reviews)) == 0, 'Manual reviews now exist; integrate adjudicated evidence before rebuilding'
    save(pd.DataFrame(reviews), 'image_validation_status.csv')
    quality = []
    for flag in [
        'duplicate_code',
        'sugar_gt_carbs',
        'satfat_gt_fat',
        'macros_gt_105',
        'support_nutrient_invalid',
        'invalid_observed_nutrient',
        'no_nutrition_flag',
        'quality_error_recorded',
        'sugar_carbohydrate_checkable',
        'satfat_fat_checkable',
        'macro_sum_checkable'
    ]:
        quality.append(dict(
            flag=flag,
            assigned_n=int(candidate_products.loc[candidate_products.assigned, flag].sum()),
            primary_n=int(analysis_data[flag].sum())
        ))
    save(pd.DataFrame(quality), 'quality_flags.csv')
    flow = pd.DataFrame(flow)
    save(flow, 'sample_flow.csv')
    # Reconcile the new independent raw extraction to the existing audit.
    assert counts.n.tolist() == [4740, 5363, 1140, 6032]
    assert source_counts['full_export'] == 4535553 and source_counts['repeated_codes'] == 60
    assert flow.removed.sum() + len(analysis_data) == source_counts['full_export']
    assert rank == 11 and len(design.columns) == 11
    assert all((analysis_data[c + '_cue'].isin([0, 1]).all() for c in CUES))
    assert all((analysis_data.loc[analysis_data[f].str.strip().eq(''), n + '_g_per_100g_or_ml'].isna().all() for (n, f) in audit.NUTRIENTS.items()))
    reread = pd.read_csv(
        OUTPUT_DIR / 'primary_analysis_provisional.csv.gz',
        dtype=str,
        keep_default_na=False
    )
    assert reread.code.tolist() == analysis_data.code.tolist() and len(reread) == len(analysis_data)
    manifest = dict(
        run_utc=datetime.now(timezone.utc).isoformat(),
        python=sys.version,
        pandas=pd.__version__,
        numpy=np.__version__,
        input_sha256=hashes,
        full_export=source_counts,
        primary_n=len(analysis_data),
        design_columns=list(design),
        design_rank=rank,
        reference_category='breakfast_cereals',
        reference_cue=0,
        outcome_order=list('ABCDE'),
        model_ready=False,
        models_fitted=False,
        random_steps='none',
        blockers=['Nutri-Score algorithm unresolved', 'Manual package-cue validation incomplete']
    )
    (OUTPUT_DIR / 'cleaning_log.json').write_text(json.dumps(manifest, indent=2))
    (VALIDATION_DIR / 'verification.json').write_text(json.dumps(
        dict(
            status='passed',
            unique_codes=True,
            full_export_duplicate_scan=True,
            frozen_input_hashes=True,
            audit_counts_reproduced=True,
            sample_flow_reconciled=True,
            blanks_preserved=True,
            output_code_roundtrip=True,
            design_rank=rank
        ),
        indent=2
    ))
    report = '# cleaned-data validation report'
    print(json.dumps(
        dict(primary_n=len(analysis_data), secondary=sizes, rank=rank, model_ready=False),
        indent=2
    ))


if __name__ == '__main__':
    main()
