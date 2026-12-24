"""Check which snapshot records support a conditional Nutri-Score calculation.
Run --extract to rebuild the input cache; all calculations remain offline.
"""
import argparse
import csv
import hashlib
import json
import shutil
import sys
from pathlib import Path
from datetime import datetime, timezone
from decimal import Decimal

import pandas as pd
import numpy as np
import off_feasibility as audit
from nutriscore2023 import calculate, points

# Snapshot inputs and output locations
ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / 'data/harmonization'
SOURCE_URL = 'https://www.santepubliquefrance.fr/sites/default/files/rdd/document/FAQ-updatedAlgo-V11.pdf'
INPUT_FIELDS = {
    'energy': 'energy-kj_100g',
    'sugars': 'sugars_100g',
    'saturated_fat': 'saturated-fat_100g',
    'salt': 'salt_100g',
    'fiber': 'fiber_100g',
    'protein': 'proteins_100g',
    'fvl': 'fruits-vegetables-legumes_100g'
}


def file_sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(8 * 1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


def save(df, name):
    df.to_csv(OUTPUT_DIR / name, index=False)


def markdown_table(df):
    return (
        '| ' + ' | '.join(map(str, df.columns)) + ' |\n|'
        + '|'.join(['---'] * len(df.columns)) + '|\n'
        + '\n'.join(
            '| ' + ' | '.join(map(str, r)) + ' |'
            for r in df.itertuples(index=False, name=None)
        )
    )


# Match fixed-snapshot inputs to the provisional cohort
def extract(analysis_data):
    fields = [
        'code',
        *INPUT_FIELDS.values(),
        'energy-kcal_100g',
        'energy_100g',
        'fat_100g',
        'sodium_100g',
        'ingredients_text',
        'ingredients_tags',
        'additives_tags',
        'categories_tags'
    ]
    parts = []
    codes = set(analysis_data.code)
    for (i, c) in enumerate(pd.read_csv(
        audit.RAW / 'en.openfoodfacts.org.products.csv.gz',
        sep='\t',
        quoting=csv.QUOTE_NONE,
        dtype=str,
        keep_default_na=False,
        usecols=fields,
        chunksize=50000
    )):
        parts.append(c.loc[c.code.isin(codes)])
        if i % 20 == 0:
            print('Read', (i + 1) * 50000, 'raw rows', flush=True)
    d = pd.concat(parts, ignore_index=True)
    assert d.code.is_unique and len(d) == len(analysis_data)
    feasibility_data = analysis_data[[
        'code',
        'category',
        'organic_cue',
        'no_added_sugar_cue',
        'nutriscore_grade',
        'nutriscore_score'
    ]].merge(d, on='code', validate='one_to_one')
    save(feasibility_data, 'snapshot_inputs.csv.gz')
    return feasibility_data


# Check inputs, calculate conditional grades and summarize feasibility
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--extract', action='store_true')
    args = parser.parse_args()
    OUTPUT_DIR.mkdir(exist_ok=True)
    paths = [
        audit.RAW / 'en.openfoodfacts.org.products.csv.gz',
        audit.RAW / 'categories_taxonomy.json',
        audit.RAW / 'export_database.pl',
        ROOT / 'data/processed/primary_analysis_provisional.csv.gz',
        ROOT / 'data/audit2/validation_sampling_key.csv',
        ROOT / 'data/audit2/validation_review_sheet.csv',
        ROOT / 'data/audit2/validation_second_reviewer.csv',
        ROOT / 'code/nutriscore2023.py',
        Path(__file__).resolve()
    ]
    hashes = {str(input_path.relative_to(ROOT)): file_sha256(input_path) for input_path in paths}
    assert hashes['data/raw/en.openfoodfacts.org.products.csv.gz'] == 'f72687ee8bc6522054fe69dbfda6b91902c16af1ec2e043cde27bc6c29ad8176'
    analysis_data = pd.read_csv(
        ROOT / 'data/processed/primary_analysis_provisional.csv.gz',
        dtype=str,
        keep_default_na=False
    )
    feasibility_data = extract(analysis_data) if args.extract else pd.read_csv(
        OUTPUT_DIR / 'snapshot_inputs.csv.gz',
        dtype=str,
        keep_default_na=False
    )
    assert (
        len(feasibility_data) == 17275
        and feasibility_data.code.is_unique
        and (set(feasibility_data.code) == set(analysis_data.code))
    )
    for f in ['nutriscore_grade', 'nutriscore_score', 'category']:
        assert feasibility_data.set_index('code')[f].sort_index().equals(analysis_data.set_index('code')[f].sort_index())
    numeric_inputs = feasibility_data[[f for f in feasibility_data if f.endswith('_100g')]].apply(pd.to_numeric, errors='coerce')
    # Canonical energy_100g is the snapshot's kJ field; fallback only when explicit kJ is blank.
    feasibility_data['energy_input_source'] = np.where(
        feasibility_data['energy-kj_100g'].ne(''),
        'energy-kj_100g',
        'energy_100g'
    )
    feasibility_data['energy_kj_input'] = feasibility_data['energy-kj_100g'].where(
        feasibility_data['energy-kj_100g'].ne(''),
        feasibility_data.energy_100g
    )
    inputs = {k: feasibility_data[f] for (k, f) in INPUT_FIELDS.items()}
    inputs['energy'] = feasibility_data.energy_kj_input
    valid = {}
    missing_rows = []
    for (k, x) in inputs.items():
        n = pd.to_numeric(x, errors='coerce')
        upper = 4000 if k == 'energy' else 100
        valid[k] = np.isfinite(n) & n.between(0, upper)
        feasibility_data['valid_' + k] = valid[k]
        feasibility_data[k + '_input'] = x
        for cat in ['ALL', *audit.GROUPS]:
            mask = pd.Series(True, index=feasibility_data.index) if cat == 'ALL' else feasibility_data.category.eq(cat)
            missing_rows.append(dict(
                category=cat,
                input=k,
                n=int(mask.sum()),
                blank=int((mask & x.str.strip().eq('')).sum()),
                invalid_nonblank=int((mask & x.str.strip().ne('') & ~valid[k]).sum()),
                valid=int((mask & valid[k]).sum())
            ))
    complete = pd.DataFrame(valid).all(axis=1)
    feasibility_data['seven_numeric_inputs_valid'] = complete
    # A known high N makes protein unnecessary, without imputing it as zero.
    negative_inputs_valid = pd.DataFrame({k: valid[k] for k in ['energy', 'sugars', 'saturated_fat', 'salt']}).all(axis=1)
    negative_points = pd.Series(pd.NA, index=feasibility_data.index, dtype='Int64')
    for i in feasibility_data.index[negative_inputs_valid]:
        negative_points.at[i] = sum((points(inputs[k].at[i], k) for k in ['energy', 'sugars', 'saturated_fat', 'salt']))
    arithmetic_possible = (
        negative_inputs_valid
        & valid['fiber']
        & valid['fvl']
        & (valid['protein']
        | negative_points.ge(11).fillna(False))
    )
    feasibility_data['general_arithmetic_possible'] = arithmetic_possible
    # Review screens, not official branch assignments. Descendants computed once.
    # Category screens identify records needing review; they do not assign official branches.
    roots = {
        'cheese_overlap': ['en:cheeses'],
        'fat_overlap': ['en:fats', 'en:creams'],
        'meat_overlap': ['en:meats'],
        'supplement_or_sport': ['en:dietary-supplements', 'en:protein-bars', 'en:energy-bars'],
        'nuts_category': ['en:nuts-and-their-products', 'en:nut-bars', 'en:seed-bars'],
        'coconut_yogurt': ['en:coconut-yogurts', 'en:coconutmilk-yogurts'],
        'beverage_overlap': ['en:beverages', 'en:yogurt-drinks']
    }
    category_tokens = feasibility_data.categories_tags.map(audit.tokens)
    for (key, category_roots) in roots.items():
        assert all((r in audit.CT for r in category_roots)), category_roots
        descendant_tags = audit.descendants(audit.CT, category_roots)
        feasibility_data[key] = category_tokens.map(lambda s: bool(s & descendant_tags))
    # Missing quantities prevent a reliable >50% nuts/seeds routing decision.
    # Exact ingredient token screen only; not an exhaustive ingredient classifier.
    nuts = {
        'en:nut',
        'en:nuts',
        'en:almond',
        'en:hazelnut',
        'en:walnut',
        'en:cashew-nut',
        'en:cashew',
        'en:peanut',
        'en:pistachio',
        'en:pecan-nut',
        'en:brazil-nut',
        'en:macadamia-nut',
        'en:pine-nut',
        'en:coconut',
        'en:coconut-milk',
        'en:coconut-cream',
        'en:desiccated-coconut',
        'en:sesame-seed',
        'en:sesame',
        'en:linseed',
        'en:flax-seed',
        'en:sunflower-seed',
        'en:pumpkin-seed',
        'en:chia-seed',
        'en:hemp-seed',
        'en:poppy-seed',
        'en:mustard-seed'
    }
    feasibility_data['nuts_seeds_ingredient_screen'] = (
        feasibility_data.ingredients_tags.map(lambda x: bool(audit.tokens(x)
        & nuts))
    )
    feasibility_data['salt_sodium_difference_g'] = (numeric_inputs.salt_100g - numeric_inputs.sodium_100g * 2.5).abs()
    saltpoint = []
    for (s, n) in zip(feasibility_data.salt_100g, feasibility_data.sodium_100g):
        try:
            saltpoint.append(points(s, 'salt') != points(Decimal(n) * Decimal('2.5'), 'salt'))
        except Exception:
            saltpoint.append(False)
    feasibility_data['salt_sodium_point_disagreement'] = saltpoint
    feasibility_data['salt_sodium_difference_gt_0_01g'] = feasibility_data.salt_sodium_difference_g.gt(0.01)
    feasibility_data['energy_fields_disagree'] = (numeric_inputs['energy-kj_100g'] - numeric_inputs.energy_100g).abs().gt(1e-06)
    flags = [
        *roots,
        'nuts_seeds_ingredient_screen',
        'salt_sodium_point_disagreement',
        'energy_fields_disagree'
    ]
    feasibility_data['review_flags'] = feasibility_data[flags].apply(lambda r: '|'.join((k for k in flags if r[k])), axis=1)
    feasibility_data['general_candidate_no_screen_flags'] = (
        arithmetic_possible
        & feasibility_data.review_flags.eq('')
    )
    feasibility_data['missing_or_invalid_inputs'] = pd.DataFrame(valid).apply(lambda r: '|'.join((k for k in valid if not r[k])), axis=1)
    # Conditional arithmetic is deliberately separated from a certified harmonized outcome.
    feasibility_data['conditional_recomputed_score_2023'] = pd.Series(pd.NA, index=feasibility_data.index, dtype='Int64')
    feasibility_data['conditional_recomputed_grade_2023'] = ''
    feasibility_data['conditional_algorithm_version'] = ''
    feasibility_data['conditional_algorithm_branch'] = ''
    for key in ['negative_points', 'fiber_points', 'fvl_points', 'protein_points_used']:
        feasibility_data['conditional_' + key] = pd.Series(pd.NA, index=feasibility_data.index, dtype='Int64')
    for i in feasibility_data.index[arithmetic_possible]:
        r = calculate(**{k: inputs[k].at[i] if valid[k].at[i] else None for k in inputs})
        feasibility_data.at[i, 'conditional_recomputed_score_2023'] = r['score']
        feasibility_data.at[i, 'conditional_recomputed_grade_2023'] = r['grade']
        feasibility_data.at[i, 'conditional_algorithm_version'] = '2023'
        feasibility_data.at[i, 'conditional_algorithm_branch'] = 'general_food_assumption'
        for key in ['negative_points', 'fiber_points', 'fvl_points', 'protein_points_used']:
            feasibility_data.at[i, 'conditional_' + key] = r[key]
    feasibility_data['harmonized_score_verified'] = pd.Series(pd.NA, index=feasibility_data.index, dtype='Int64')
    feasibility_data['harmonized_grade_verified'] = ''
    feasibility_data['harmonized_algorithm_version_verified'] = ''
    feasibility_data['harmonization_status'] = 'not_certified_FVL_provenance_and_basis_not_exported'
    save(feasibility_data, 'recomputation_feasibility_products.csv.gz')
    save(pd.DataFrame(missing_rows), 'input_availability.csv')
    summary = []
    agreements = []
    conf = []
    for cat in ['ALL', *audit.GROUPS]:
        q = feasibility_data if cat == 'ALL' else feasibility_data.loc[feasibility_data.category.eq(cat)]
        summary.append(dict(
            category=cat,
            provisional_n=len(q),
            seven_numeric_complete=int(q.seven_numeric_inputs_valid.sum()),
            general_arithmetic_possible=int(q.general_arithmetic_possible.sum()),
            lost_if_numeric_complete_required=int((~q.seven_numeric_inputs_valid).sum()),
            numeric_attrition_pct=round(100 * (~q.seven_numeric_inputs_valid).mean(), 2),
            candidates_without_screen_flags=int(q.general_candidate_no_screen_flags.sum())
        ))
        for (scope, mask) in [
            ('all_general_arithmetic', q.general_arithmetic_possible),
            ('no_screen_flags', q.general_candidate_no_screen_flags)
        ]:
            s = q.loc[mask]
            matched = int(s.nutriscore_grade.eq(s.conditional_recomputed_grade_2023).sum())
            agreements.append(dict(
                category=cat,
                scenario=scope,
                n=len(s),
                agreement_n=matched,
                agreement_pct=round(100 * matched / len(s), 2) if len(s) else None
            ))
            for old in 'abcde':
                for new in 'abcde':
                    conf.append(dict(
                        category=cat,
                        scenario=scope,
                        exported_grade=old,
                        conditional_2023_grade=new,
                        n=int((s.nutriscore_grade.eq(old) & s.conditional_recomputed_grade_2023.eq(new)).sum())
                    ))
    summary = pd.DataFrame(summary)
    agreement = pd.DataFrame(agreements)
    save(summary, 'recomputation_feasibility_by_category.csv')
    save(agreement, 'conditional_agreement.csv')
    save(pd.DataFrame(conf), 'conditional_confusion_tables.csv')
    save(
        pd.DataFrame([dict(
            flag=f,
            total=int(feasibility_data[f].sum()),
            numeric_candidates=int(feasibility_data.loc[arithmetic_possible, f].sum())
        ) for f in flags]),
        'review_flag_counts.csv'
    )
    save(
        feasibility_data.loc[
            ~valid['fvl'] & feasibility_data['fruits-vegetables-legumes_100g'].ne(''),
            ['code', 'category', 'fruits-vegetables-legumes_100g', 'ingredients_text']
        ],
        'invalid_fvl_examples.csv'
    )
    # Recreate the original exported-outcome cumulative screen from primary data.
    sparse = []
    for cat in audit.GROUPS:
        for cue in ['organic', 'no_added_sugar']:
            for status in ['0', '1']:
                q = (
                    feasibility_data.loc[feasibility_data.category.eq(cat)
                    & feasibility_data[cue + '_cue'].eq(status)]
                )
                for (j, g) in enumerate('abcd'):
                    low = int(q.nutriscore_grade.isin(list('abcde')[:j + 1]).sum())
                    high = len(q) - low
                    sparse.append(dict(
                        category=cat,
                        cue=cue,
                        recorded_cue=int(status),
                        threshold=g,
                        n=len(q),
                        at_or_below=low,
                        above=high,
                        sparse=len(q) < 30 or min(low, high) < 5
                    ))
    sparse = pd.DataFrame(sparse)
    save(sparse, 'cumulative_sparse_cells.csv')
    old = pd.read_csv(ROOT / 'data/processed/validation/cumulative_sparse_cells.csv')
    pd.testing.assert_frame_equal(sparse, old)
    # Existing image sample only: do not fetch images or fill reviewer outcomes.
    key = pd.read_csv(
        ROOT / 'data/audit2/validation_sampling_key.csv',
        dtype=str,
        keep_default_na=False
    )
    review = pd.read_csv(
        ROOT / 'data/audit2/validation_review_sheet.csv',
        dtype=str,
        keep_default_na=False
    )
    second = pd.read_csv(
        ROOT / 'data/audit2/validation_second_reviewer.csv',
        dtype=str,
        keep_default_na=False
    )
    alloc = key.groupby(['claim', 'tag_status']).size().rename('tasks').reset_index()
    save(alloc, 'image_sample_allocation.csv')
    detail = key.groupby(['claim', 'tag_status', 'validation_market', 'category']).size().rename('tasks').reset_index()
    save(detail, 'image_sample_strata.csv')
    image_stats = []
    fr = key.countries_tags.map(lambda x: 'en:france' in audit.tokens(x))
    for (name, mask) in [
        ('all_original_tasks', pd.Series(True, index=key.index)),
        ('two_main_cues_all_markets', key.claim.isin(['organic', 'no_added_sugar'])),
        (
            'two_main_cues_assigned_France',
            key.claim.isin(['organic', 'no_added_sugar']) & key.validation_market.eq('France')
        ),
        ('two_main_cues_recorded_sold_France', key.claim.isin(['organic', 'no_added_sugar']) & fr),
        (
            'two_main_cues_in_primary_cohort',
            key.claim.isin(['organic', 'no_added_sugar']) & key.code.isin(set(feasibility_data.code))
        )
    ]:
        q = key.loc[mask]
        image_stats.append(dict(scope=name, tasks=len(q), unique_products=q.code.nunique()))
    image_stats = pd.DataFrame(image_stats)
    save(image_stats, 'image_sample_scope.csv')
    stats = dict(
        first_review_tasks=len(review),
        second_review_tasks=len(second),
        first_completed=int(review.outcome.str.strip().ne('').sum()),
        second_completed=int(second.outcome.str.strip().ne('').sum())
    )
    assert len(key) == 878 and key.code.nunique() == 864 and (len(second) == 176)
    assert np.allclose(pd.to_numeric(key.inclusion_probability) * pd.to_numeric(key.weight), 1)
    assert int(feasibility_data.conditional_recomputed_grade_2023.ne('').sum()) == int(arithmetic_possible.sum())
    assert (
        sum((c['n'] for c in conf if c['category'] == 'ALL'
        and c['scenario'] == 'all_general_arithmetic')) == int(arithmetic_possible.sum())
    )
    provenance = dict(
        run_utc=datetime.now(timezone.utc).isoformat(),
        client_date='2026-10-14',
        input_sha256=hashes,
        snapshot_inputs_sha256=file_sha256(OUTPUT_DIR / 'snapshot_inputs.csv.gz'),
        python=sys.version,
        pandas=pd.__version__,
        numpy=np.__version__,
        candidate_version='2023',
        official_specification=SOURCE_URL,
        models_fitted=False,
        product_API_calls=0,
        later_product_information_used=False,
        conditional_scores_are_not_adopted_harmonized_outcomes=True,
        review_roots=roots,
        ingredient_screen_exact_ids=sorted(nuts),
        image_review_status=stats
    )
    provenance['reference_sha256'] = {f.name: file_sha256(f) for f in (OUTPUT_DIR / 'sources').iterdir() if f.is_file()}
    (OUTPUT_DIR / 'run_manifest.json').write_text(json.dumps(provenance, indent=2))
    print(summary.to_string(index=False))
    print(agreement.to_string(index=False))
    print(image_stats.to_string(index=False))
    print(stats)
    (OUTPUT_DIR / 'report_tables.json').write_text(json.dumps(
        {
            'summary': summary.to_dict('records'),
            'agreement': agreement.to_dict('records'),
            'image': stats
        },
        indent=2
    ))


if __name__ == '__main__':
    main()
