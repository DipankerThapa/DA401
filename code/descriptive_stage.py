"""France primary-cohort image sampling and descriptive statistics; no inferential tests."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import itertools
import html

from workflow_safety import protect_review_sheets

import pandas as pd
import numpy as np

# Data locations and fixed sampling seed
ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / 'data/descriptive_stage'
IMAGE_REVIEW_DIR = OUTPUT_DIR / 'image_validation'
TABLES_DIR = OUTPUT_DIR / 'tables'
SEED = 20261016
CATEGORIES = ['breakfast_cereals', 'yogurts', 'bars', 'packaged_snacks']
LABELS = dict(zip(
    CATEGORIES,
    ['Breakfast cereals', 'Yogurts', 'Bars', 'Selected packaged snacks']
))
CUES = ['organic', 'no_added_sugar']
NUTRIENTS = ['sugar', 'sodium', 'saturated_fat', 'fiber', 'protein']
PRIMARY_DATA_PATH = ROOT / 'data/processed/primary_analysis_provisional.csv.gz'
FEASIBILITY_DATA_PATH = ROOT / 'data/harmonization/recomputation_feasibility_products.csv.gz'


def file_sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(8 * 1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


def rank(namespace, code):
    return hashlib.sha256(f'{SEED}|{namespace}|{code}'.encode()).hexdigest()


def write(df, path):
    df.to_csv(path, index=False, float_format='%.10g')


# Select a blinded sample and independent second-review subset
def sample(analysis_data):
    protect_review_sheets(IMAGE_REVIEW_DIR)
    parts = []
    strata = []
    for cat, organic_status, no_added_sugar_status in itertools.product(
        CATEGORIES, ['0', '1'], ['0', '1']
    ):
        stratum_products = analysis_data.loc[
            analysis_data.category.eq(cat)
            & analysis_data.organic_cue.eq(organic_status)
            & analysis_data.no_added_sugar_cue.eq(no_added_sugar_status)
        ].copy()
        stratum_products['selection_rank'] = stratum_products.code.map(
            lambda c: rank(f'select|{cat}|{organic_status}|{no_added_sugar_status}', c)
        )
        stratum_products = stratum_products.sort_values(
            ['selection_rank', 'code']
        ).head(min(10, len(stratum_products)))
        stratum_size = int((
            (analysis_data.category == cat)
            & (analysis_data.organic_cue == organic_status)
            & (analysis_data.no_added_sugar_cue == no_added_sugar_status)
        ).sum())
        sample_size = len(stratum_products)
        stratum_products['stratum_N'] = stratum_size
        stratum_products['sample_n'] = sample_size
        stratum_products['selection_probability'] = sample_size / stratum_size
        stratum_products['sampling_weight'] = stratum_size / sample_size
        parts.append(stratum_products)
        strata.append(dict(
            category=cat,
            organic_cue=organic_status,
            no_added_sugar_cue=no_added_sugar_status,
            frame_n=stratum_size,
            sample_n=sample_size,
            inclusion_probability=sample_size / stratum_size,
            weight=stratum_size / sample_size
        ))
    sampled_products = pd.concat(parts, ignore_index=True)
    # Independently hash-order reviewer sheets so order does not reveal sampling blocks.
    sampled_products['review_order'] = sampled_products.code.map(lambda c: rank('review-order', c))
    sampled_products = sampled_products.sort_values('review_order').reset_index(drop=True)
    sampled_products['sample_id'] = sampled_products.code.map(lambda c: 'FR26-' + rank('opaque-id', c)[:12])
    second_codes = set(
        sampled_products.assign(
            second_rank=sampled_products.code.map(lambda c: rank('second-selection', c))
        ).sort_values('second_rank').head(32).code
    )
    sampled_products['second_review_selected'] = sampled_products.code.isin(second_codes)
    sampling_key = sampled_products[[
        'sample_id',
        'code',
        'category',
        'organic_cue',
        'no_added_sugar_cue',
        'stratum_N',
        'sample_n',
        'selection_probability',
        'sampling_weight',
        'second_review_selected'
    ]].copy()
    sampling_key['second_review_probability_given_sample'] = 32 / 160
    sampling_key['second_review_joint_probability'] = sampling_key.selection_probability * (32 / 160)
    write(sampling_key, IMAGE_REVIEW_DIR / 'ANALYST_ONLY_sampling_key.csv')
    write(pd.DataFrame(strata), IMAGE_REVIEW_DIR / 'ANALYST_ONLY_strata.csv')
    fields = [
        'outcome',
        'visible_supporting_text',
        'package_sides_visible',
        'package_match',
        'notes'
    ]
    review_sheet = sampled_products[[
        'sample_id',
        'code',
        'product_name',
        'url',
        'image_url',
        'image_ingredients_url',
        'image_nutrition_url'
    ]].rename(columns={'url': 'product_url'}).copy()
    for field in ['reviewer', 'review_date', 'additional_image_urls', 'image_access_date']:
        review_sheet[field] = ''
    for cue in CUES:
        for field in fields:
            review_sheet[f'{cue}_{field}'] = ''
    second_review_sheet = review_sheet.loc[review_sheet.code.isin(second_codes)].copy()
    second_review_sheet['_order'] = second_review_sheet.code.map(lambda c: rank('second-review-order', c))
    second_review_sheet = second_review_sheet.sort_values('_order').drop(columns='_order')
    write(review_sheet, IMAGE_REVIEW_DIR / 'reviewer_1.csv')
    write(second_review_sheet, IMAGE_REVIEW_DIR / 'reviewer_2.csv')
    assert (
        len(review_sheet) == 160
        and review_sheet.code.is_unique
        and (len(second_review_sheet) == 32)
    )
    assert not any((c in review_sheet.columns for c in [
        'organic_cue',
        'no_added_sugar_cue',
        'nutriscore_grade',
        'category',
        'sampling_weight'
    ]))
    assert set(second_review_sheet.code) <= set(review_sheet.code)
    assert all((review_sheet[c].eq('').all() for c in review_sheet if c.endswith('_outcome')))
    assert np.isclose(sampling_key.sampling_weight.sum(), len(analysis_data))
    return (review_sheet, second_review_sheet, sampling_key)


# Describe the full provisional cohort
def summarize(analysis_data):
    n = len(analysis_data)
    tables = {}
    tables['01_category_sample_size'] = pd.DataFrame([dict(
        category=c,
        N=int(analysis_data.category.eq(c).sum()),
        percent=100 * analysis_data.category.eq(c).mean()
    ) for c in CATEGORIES])
    prevalence_rows = []
    cooccurrence_rows = []
    grade_rows = []
    cue_grade_rows = []
    nutrient_rows = []
    for cat in CATEGORIES:
        category_products = analysis_data[analysis_data.category == cat]
        for cue in CUES:
            tagged_count = category_products[cue + '_cue'].eq('1').sum()
            prevalence_rows.append(dict(
                category=cat,
                cue=cue,
                N=len(category_products),
                tagged_n=int(tagged_count),
                untagged_n=int(len(category_products) - tagged_count),
                tagged_percent=100 * tagged_count / len(category_products)
            ))
            for state in ['0', '1']:
                group_products = category_products[category_products[cue + '_cue'] == state]
                for g in 'abcde':
                    cue_grade_rows.append(dict(
                        category=cat,
                        cue=cue,
                        recorded_cue=int(state),
                        N=len(group_products),
                        grade=g.upper(),
                        n=int(group_products.nutriscore_grade.eq(g).sum()),
                        percent=100 * group_products.nutriscore_grade.eq(g).mean()
                    ))
        for (org, nas) in itertools.product(['0', '1'], repeat=2):
            mask = (
                category_products.organic_cue.eq(org)
                & category_products.no_added_sugar_cue.eq(nas)
            )
            cooccurrence_rows.append(dict(
                category=cat,
                organic_cue=int(org),
                no_added_sugar_cue=int(nas),
                N=len(category_products),
                n=int(mask.sum()),
                percent=100 * mask.mean()
            ))
        for g in 'abcde':
            grade_rows.append(dict(
                category=cat,
                N=len(category_products),
                grade=g.upper(),
                n=int(category_products.nutriscore_grade.eq(g).sum()),
                percent=100 * category_products.nutriscore_grade.eq(g).mean()
            ))
        groups = [('all', 'all', category_products)] + [(
            cue,
            state,
            category_products[category_products[cue + '_cue'] == state]
        ) for cue in CUES for state in ['0', '1']]
        for (cue, state, group_products) in groups:
            for nutrient in NUTRIENTS:
                nutrient_values = pd.to_numeric(group_products[nutrient + '_g_per_100g_or_ml'], errors='coerce').dropna()
                nutrient_rows.append(dict(
                    category=cat,
                    cue=cue,
                    recorded_cue=state,
                    nutrient=nutrient,
                    group_N=len(group_products),
                    N=len(nutrient_values),
                    missing_n=len(group_products) - len(nutrient_values),
                    mean=nutrient_values.mean(),
                    SD=nutrient_values.std(ddof=1),
                    median=nutrient_values.median(),
                    Q1=nutrient_values.quantile(0.25, interpolation='linear'),
                    Q3=nutrient_values.quantile(0.75, interpolation='linear'),
                    unit='g per 100 g or 100 ml'
                ))
    tables['02_recorded_cue_prevalence'] = pd.DataFrame(prevalence_rows)
    tables['03_cue_cooccurrence'] = pd.DataFrame(cooccurrence_rows)
    tables['04_exported_grade_by_category'] = pd.DataFrame(grade_rows)
    tables['05_exported_grade_by_cue_category'] = pd.DataFrame(cue_grade_rows)
    tables['06_nutrient_summaries'] = pd.DataFrame(nutrient_rows)
    for (name, table) in tables.items():
        write(table, TABLES_DIR / (name + '.csv'))
    assert tables['01_category_sample_size'].N.sum() == 17275
    assert tables['03_cue_cooccurrence'].n.sum() == 17275
    assert tables['04_exported_grade_by_category'].n.sum() == 17275
    assert tables['05_exported_grade_by_cue_category'].n.sum() == 2 * 17275
    for (_, g) in tables['05_exported_grade_by_cue_category'].groupby(['category', 'cue', 'recorded_cue']):
        assert g.n.sum() == g.N.iloc[0]
    assert (tables['06_nutrient_summaries'].N + tables['06_nutrient_summaries'].missing_n == tables['06_nutrient_summaries'].group_N).all()
    return tables

# Presentation templates
CSS = 'body{font-family:Arial,sans-serif;color:#172c3d;margin:0;background:#eef2f5;font-size:14px}.page{background:white;max-width:1120px;margin:24px auto;padding:40px 48px;box-shadow:0 2px 10px #ccd3da}h1{font-size:30px;line-height:1.2}h2{font-size:23px;margin:0 0 10px}h3{font-size:16px}p{line-height:1.5}.eyebrow{color:#467c81;font-weight:bold;letter-spacing:1px;font-size:12px}.note{font-size:12px;color:#465a69;line-height:1.5}table{border-collapse:collapse;width:100%;margin:18px 0;font-size:13px}th{text-align:left;background:#163d50;color:white;padding:9px 8px}td{padding:8px;border-bottom:1px solid #d8e1e7}tr:nth-child(even){background:#f0f5f7}td:not(:first-child){font-variant-numeric:tabular-nums}a{color:#146275}footer{margin-top:25px;border-top:2px solid #4d9190;padding-top:12px;font-size:11px;color:#465a69}@media print{body{background:white}.page{box-shadow:none;margin:0;max-width:none;padding:0;page-break-after:always}table{font-size:10px}td,th{padding:6px}tr{break-inside:avoid}h2{font-size:20px}@page{size:A4 landscape;margin:14mm}}'
NOTE = 'Snapshot: 24 September 2026. Full provisional France cohort, N = 17,275. Original exported Nutri-Score; algorithm version unresolved. Cues are recorded OFF tags, not image-validated package presence/absence. Descriptive statistics only; no tests or models.'


def cell(count, percent):
    return f'{int(count):,} ({percent:.1f}%)'


def page(title, df, note=''):
    return f'<section class="page"><p class="eyebrow">DA401 · DESCRIPTIVE RESULTS · 16 OCTOBER 2026</p><h2>{title}</h2>' + df.to_html(index=False, escape=True, border=0) + f'<p class="note">{note}</p><footer>{NOTE}</footer></section>'


def presentations(tables):
    pages = []
    exports = {}
    presentation_table = tables['01_category_sample_size'].copy()
    presentation_table.category = presentation_table.category.map(LABELS)
    presentation_table['N'] = presentation_table.N.map(lambda x: f'{x:,}')
    presentation_table['percent'] = presentation_table.percent.map(lambda x: f'{x:.1f}%')
    presentation_table.columns = ['Food category', 'Products, N', 'Share of cohort']
    exports['01'] = presentation_table
    pages.append(page(
        '1. Sample size by food category',
        presentation_table,
        'Percent denominator: all 17,275 provisional products.'
    ))
    source_table = tables['02_recorded_cue_prevalence']
    presentation_rows = []
    for cat in CATEGORIES:
        category_rows = source_table[source_table.category == cat]
        presentation_rows.append({
            'Food category': LABELS[cat],
            'N': int(category_rows.N.iloc[0]),
            'Organic, n (%)': cell(
                category_rows[category_rows.cue == 'organic'].tagged_n.iloc[0],
                category_rows[category_rows.cue == 'organic'].tagged_percent.iloc[0]
            ),
            'No added sugar, n (%)': cell(
                category_rows[category_rows.cue == 'no_added_sugar'].tagged_n.iloc[0],
                category_rows[category_rows.cue == 'no_added_sugar'].tagged_percent.iloc[0]
            )
        })
    presentation_table = pd.DataFrame(presentation_rows)
    exports['02'] = presentation_table
    pages.append(page(
        '2. Recorded-cue prevalence',
        presentation_table,
        'Percent denominators are category totals. Products may carry both recorded cues.'
    ))
    source_table = tables['03_cue_cooccurrence']
    presentation_rows = []
    for cat in CATEGORIES:
        category_rows = source_table[source_table.category == cat]
        r = {'Food category': LABELS[cat]}
        for (o, n, label) in [
            (0, 0, 'Neither recorded'),
            (1, 0, 'Organic only'),
            (0, 1, 'No added sugar only'),
            (1, 1, 'Both recorded')
        ]:
            a = (
                category_rows[(category_rows.organic_cue == o)
                & (category_rows.no_added_sugar_cue == n)].iloc[0]
            )
            r[label] = cell(a.n, a.percent)
        presentation_rows.append(r)
    presentation_table = pd.DataFrame(presentation_rows)
    exports['03'] = presentation_table
    pages.append(page(
        '3. Cue co-occurrence',
        presentation_table,
        'Cells are n (% within category). The four combinations are mutually exclusive.'
    ))
    for (name, title, by) in [
        ('04_exported_grade_by_category', '4. Exported Nutri-Score by category', ['category']),
        (
            '05_exported_grade_by_cue_category',
            '5. Exported Nutri-Score by cue and category',
            ['category', 'cue', 'recorded_cue']
        )
    ]:
        source_table = tables[name]
        presentation_rows = []
        for (keys, category_rows) in source_table.groupby(by, sort=False):
            keys = keys if isinstance(keys, tuple) else (keys,)
            r = {'Food category': LABELS[keys[0]]}
            if len(keys) > 1:
                r.update(
                    Cue=keys[1].replace('_', ' ').title(),
                    Status='Tagged' if keys[2] == 1 else 'Untagged'
                )
            r['N'] = int(category_rows.N.iloc[0])
            for g in 'ABCDE':
                a = category_rows[category_rows.grade == g].iloc[0]
                r[g] = cell(a.n, a.percent)
            presentation_rows.append(r)
        presentation_table = pd.DataFrame(presentation_rows)
        exports[name[:2]] = presentation_table
        pages.append(page(
            title,
            presentation_table,
            'Cells are n (% within the row). Each cue is tabulated marginally: products appear in both cue panels. A is most favorable; E least favorable.'
        ))
    source_table = tables['06_nutrient_summaries']
    for nutrient in NUTRIENTS:
        category_rows = source_table[source_table.nutrient == nutrient].copy()
        presentation_table = pd.DataFrame({
            'Food category': category_rows.category.map(LABELS),
            'Cue grouping': category_rows.apply(
                lambda r: 'All products' if r.cue == 'all' else r.cue.replace('_', ' ').title() + (' · tagged' if r.recorded_cue == '1' else ' · untagged'),
                axis=1
            ),
            'N': category_rows.N,
            'Missing': category_rows.missing_n
        })
        for field in ['mean', 'SD', 'median', 'Q1', 'Q3']:
            presentation_table[field] = category_rows[field].map(lambda x: f'{x:.3f}' if nutrient == 'sodium' else f'{x:.2f}')
        exports['06_' + nutrient] = presentation_table
        pages.append(page(
            '6. ' + nutrient.replace('_', ' ').title() + ' by category and recorded cue',
            presentation_table,
            'Units: g per 100 g or 100 ml (including sodium). Available cases; no zero imputation. SD uses N−1; Q1/Q3 use linear-interpolated sample quantiles. Cue groups overlap across cues; do not sum their N.'
        ))
    (OUTPUT_DIR / 'presentation_tables.html').write_text('<!doctype html><html lang="en"><meta charset="utf-8"><title>DA401 descriptive results</title><style>' + CSS + '</style>' + ''.join(pages) + '</html>')
    for (name, presentation_table) in exports.items():
        write(presentation_table, TABLES_DIR / ('presentation_' + name + '.csv'))
    return pages


def reviewer_html(df, which):
    # Only the already-blinded table is embedded. No analyst data or hidden grade fields.
    data = json.dumps(df.to_dict('records'), ensure_ascii=False).replace('<', '\\u003c')
    fields = json.dumps(list(df.columns))
    template = '''<!doctype html><html lang="en"><meta charset="utf-8"><title>DA401 package review __WHICH__</title>
<style>body{font:15px Arial,sans-serif;background:#eef2f5;color:#172c3d;max-width:1100px;margin:auto;padding:24px}header,article{background:white;padding:24px;margin:18px 0;border:1px solid #ccd9df;border-radius:8px}h1{font-size:26px}h2{font-size:18px}.cues{display:grid;grid-template-columns:1fr 1fr;gap:20px}fieldset{border:1px solid #b3c9cc}label{display:block;margin:12px 0;font-size:13px}input,select,textarea{display:block;width:96%;padding:7px;margin-top:4px;font:14px Arial}textarea{min-height:48px}a{color:#146275;margin-right:15px}button{background:#164e63;color:white;border:0;padding:12px 18px;border-radius:4px;cursor:pointer}.note{font-size:13px;line-height:1.5}.nav{position:sticky;top:0;background:#eef2f5;padding:10px;z-index:1}@media(max-width:700px){.cues{grid-template-columns:1fr}}</style>
<header><h1>France primary-cohort package review · Reviewer __WHICH__</h1><p>Evaluate <b>both cues independently</b> for each product. Recorded database cue statuses and Nutri-Score grades are not supplied. Product names and visible packaging may naturally reveal wording.</p><p class="note">Use confirmed cue only with legible matching evidence. No visible cue requires adequate, readable package coverage; a front image alone cannot establish absence elsewhere. Preserve unreadable, insufficient-coverage and inaccessible cases. A package mismatch leaves the cue unresolved. Do not replace products. Record exact supporting text, visible package sides and access dates. These are existing snapshot links, not a certification of historical image content: note newer images or uncertain formulation matches. Do not consult the analyst key or the other reviewer’s responses.</p><p class="note">Answers save locally in this browser when supported; export CSV regularly and before changing browsers/devices. No responses are uploaded. Local files may have browser-specific storage restrictions. Outcomes start blank; no image results have been inferred.</p></header>
<div class="nav"><button id="export">Download completed review CSV</button> <span id="status"></span></div><main id="cards"></main>
<script>
const initial=__DATA__, columns=__FIELDS__, storageKey='DA401-20261016-reviewer-__WHICH__';
let records=initial, storageOK=true;try{const old=JSON.parse(localStorage.getItem(storageKey)||'null');if(old&&old.length===initial.length&&old.every((r,i)=>r.sample_id===initial[i].sample_id))records=old;}catch(e){storageOK=false;}
const outcomes=[['','Choose an outcome'],['confirmed_cue','Confirmed cue'],['no_visible_cue_adequate_coverage','No visible cue — adequate coverage'],['unreadable','Unreadable'],['insufficient_package_coverage','Insufficient package coverage'],['inaccessible','Inaccessible']];
const editable=['reviewer','review_date','additional_image_urls','image_access_date',...['organic','no_added_sugar'].flatMap(c=>['outcome','visible_supporting_text','package_sides_visible','package_match','notes'].map(f=>c+'_'+f))];
function save(){try{localStorage.setItem(storageKey,JSON.stringify(records));}catch(e){storageOK=false;}status();}
function status(){const n=records.filter(r=>r.organic_outcome&&r.no_added_sugar_outcome).length;document.getElementById('status').textContent=n+' / '+records.length+' products have both outcomes entered. '+(storageOK?'Saved locally.':'Export to save; local storage unavailable.');}
function field(parent,label,key,r,i,kind='input'){const wrap=document.createElement('label');wrap.textContent=label;let el=document.createElement(kind==='outcome'||kind==='match'?'select':kind);if(kind==='outcome'||kind==='match'){const opts=kind==='outcome'?outcomes:[['','Choose'],['yes','Yes'],['no','No'],['uncertain','Uncertain']];for(const [val,text] of opts){const op=document.createElement('option');op.value=val;op.textContent=text;el.append(op);}}el.value=r[key]||'';el.addEventListener('input',()=>{records[i][key]=el.value;save();});wrap.append(el);parent.append(wrap);}
records.forEach((r,i)=>{const card=document.createElement('article');const h=document.createElement('h2');h.textContent=(i+1)+'. '+r.product_name;card.append(h);const p=document.createElement('p');p.textContent='Product code: '+r.code+' · Review ID: '+r.sample_id;card.append(p);for(const [key,label] of [['image_url','Package/front image'],['image_ingredients_url','Ingredients image'],['image_nutrition_url','Nutrition image'],['product_url','Product page (may expose database ratings)']]){if(/^https?:\\/\\//.test(r[key]||'')){const a=document.createElement('a');a.href=r[key];a.target='_blank';a.rel='noreferrer';a.textContent=label;card.append(a);}}field(card,'Reviewer', 'reviewer',r,i);field(card,'Review date (YYYY-MM-DD)','review_date',r,i);field(card,'Image access date (YYYY-MM-DD)','image_access_date',r,i);field(card,'Additional image URLs','additional_image_urls',r,i,'textarea');const grids=document.createElement('div');grids.className='cues';for(const [cue,title] of [['organic','Organic'],['no_added_sugar','No added sugar']]){const box=document.createElement('fieldset');const legend=document.createElement('legend');legend.textContent=title;box.append(legend);field(box,'Outcome',cue+'_outcome',r,i,'outcome');field(box,'Visible supporting text / certification',cue+'_visible_supporting_text',r,i,'textarea');field(box,'Package sides visible',cue+'_package_sides_visible',r,i);field(box,'Package matches this product and formulation?',cue+'_package_match',r,i,'match');field(box,'Notes, uncertainty, evidence and coverage',cue+'_notes',r,i,'textarea');grids.append(box);}card.append(grids);document.getElementById('cards').append(card);});
document.getElementById('export').onclick=()=>{const esc=x=>'"'+String(x??'').replaceAll('"','""')+'"';const csv=[columns,...records.map(r=>columns.map(k=>r[k]))].map(r=>r.map(esc).join(',')).join('\\r\\n');const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\\uFEFF',csv],{type:'text/csv;charset=utf-8'}));a.download='reviewer___WHICH___completed.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);};status();
</script></html>'''
    # Product page can reveal grade: omit it from the reviewer-facing links and CSV entirely.
    template = template.replace(
        "['product_url','Product page (may expose database ratings)']",
        "['unused_hidden_link','']"
    )
    (IMAGE_REVIEW_DIR / f'reviewer_{which}.html').write_text(template.replace('__DATA__', data).replace('__FIELDS__', fields).replace('__WHICH__', str(which)))


# Run sampling and descriptive summaries
def main():
    for d in [OUTPUT_DIR, IMAGE_REVIEW_DIR, TABLES_DIR]:
        d.mkdir(parents=True, exist_ok=True)
    analysis_data = pd.read_csv(PRIMARY_DATA_PATH, dtype=str, keep_default_na=False)
    h = pd.read_csv(FEASIBILITY_DATA_PATH, dtype=str, keep_default_na=False)
    assert len(analysis_data) == 17275 and analysis_data.code.is_unique
    assert analysis_data.nutriscore_grade.isin(list('abcde')).all()
    before = {str(x.relative_to(ROOT)): file_sha256(x) for x in [PRIMARY_DATA_PATH, FEASIBILITY_DATA_PATH]}
    (b, b2, key) = sample(analysis_data)
    # Use direct images for review; keep product-page links in the analyst key.
    for (df, name) in [(b, 'reviewer_1'), (b2, 'reviewer_2')]:
        df.drop(columns=['product_url'], inplace=True)
        write(df, IMAGE_REVIEW_DIR / (name + '.csv'))
        reviewer_html(df, 1 if name.endswith('1') else 2)
    tabs = summarize(analysis_data)
    presentations(tabs)
    sens = h[h.conditional_recomputed_grade_2023.ne('')][[
        'code',
        'conditional_recomputed_score_2023',
        'conditional_recomputed_grade_2023',
        'conditional_algorithm_version',
        'conditional_algorithm_branch',
        'review_flags'
    ]].copy()
    assert len(sens) == 11379 and set(sens.code) <= set(analysis_data.code)
    sens['intended_role'] = 'future_sensitivity_only'
    sens['validation_status'] = 'conditional_not_fully_verified_or_harmonized'
    write(sens, OUTPUT_DIR / 'conditional_2023_sensitivity_reference.csv.gz')
    meta = dict(
        stage='descriptive_only_no_tests_no_models',
        decision_date='2026-10-16',
        snapshot_date='2026-09-24',
        primary_outcome='original_exported_nutriscore_grade_A_B_C_D_E',
        primary_algorithm_version='unresolved',
        cue_interpretation='recorded_OFF_tag_status_not_validated_package_absence',
        sensitivity='conditional_2023_general_food_calculation_11379_future_sensitivity_only_not_verified_or_harmonized',
        seed=SEED,
        primary_N=len(analysis_data),
        image_sample_N=len(b),
        second_review_N=len(b2),
        second_review_strategy='independent_hash_simple_random_subset_32_of_160',
        selection='10_per_category_x_organic_x_no_added_sugar_from_entire_primary_cohort_no_image_filter',
        nutrient_units='grams_per_100g_or_100ml_including_sodium',
        SD_ddof=1,
        quantiles='pandas_linear_interpolation',
        missing='available_case_no_imputation',
        python=sys.version if False else __import__('sys').version,
        pandas=pd.__version__,
        numpy=np.__version__,
        input_sha256=before
    )
    after = {str(x.relative_to(ROOT)): file_sha256(x) for x in [PRIMARY_DATA_PATH, FEASIBILITY_DATA_PATH]}
    assert before == after
    outputs = {}
    for path in sorted(OUTPUT_DIR.rglob('*')):
        if path.is_file() and path.name not in ['manifest.json', 'verification.json']:
            outputs[str(path.relative_to(OUTPUT_DIR))] = {
                'sha256': file_sha256(path),
                'primary_algorithm_version': 'unresolved',
                'snapshot_date': '2026-09-24'
            }
    meta['outputs'] = outputs
    (OUTPUT_DIR / 'manifest.json').write_text(json.dumps(meta, indent=2))
    (OUTPUT_DIR / 'verification.json').write_text(json.dumps(
        dict(
            input_files_unchanged=True,
            sample_unique_160=True,
            all_16_strata_have_10=True,
            second_review_unique_subset_32=True,
            reviewer_statuses_blank=True,
            reviewer_files_no_recorded_cues_or_scores=True,
            weighted_frame_total_17275=True,
            descriptive_denominators_reconciled=True,
            conditional_sensitivity_preserved_11379=True,
            no_models_or_tests=True
        ),
        indent=2
    ))
    print(json.dumps(
        {
            'sample_n': len(b),
            'second_n': len(b2),
            'sensitivity_n': len(sens),
            'tables': {k: len(v) for (k, v) in tabs.items()}
        },
        indent=2
    ))


if __name__ == '__main__':
    main()
