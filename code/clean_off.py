"""Build the provisional DA401 cohort using the saved audit definitions."""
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

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'data/processed'
V = OUT / 'validation'
CUES = ['organic', 'no_added_sugar']
FIELDS = ['code','url','product_name','brands','brands_tags','categories_tags','countries_tags',
          'labels','labels_tags','nutriscore_grade','nutriscore_score','image_url',
          'image_ingredients_url','image_nutrition_url','ingredients_text','packaging_tags',
          'quantity','completeness','states_tags','data_quality_errors_tags','owner','brand_owner',
          'created_t','last_modified_t','last_updated_t','last_image_t','no_nutrition_data',
          'fat_100g','carbohydrates_100g','salt_100g',*audit.NUTRIENTS.values()]

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(8*1024*1024), b''):
            h.update(block)
    return h.hexdigest()

def save(df, name, validation=True):
    df.to_csv((V if validation else OUT)/name, index=False)

def md(df):
    return '| ' + ' | '.join(map(str, df.columns)) + ' |\n|' + '|'.join(['---']*len(df.columns)) + '|\n' + '\n'.join('| '+' | '.join(map(str,row))+' |' for row in df.itertuples(index=False,name=None))

def extract():
    counts, codes, parts = Counter(), Counter(), []
    raw = audit.RAW/'en.openfoodfacts.org.products.csv.gz'
    for chunk in pd.read_csv(raw, sep='\t', quoting=csv.QUOTE_NONE, dtype=str,
                             keep_default_na=False, usecols=FIELDS, chunksize=30000):
        chunk['source_row'] = chunk.index + 2  # header is physical line 1
        codes.update(chunk.code)
        counts['full_export'] += len(chunk)
        france = chunk.countries_tags.map(lambda s: 'en:france' in audit.tokens(s))
        counts['sold_in_france'] += int(france.sum())
        z = chunk.loc[france].copy()
        cls = pd.DataFrame([audit.classify(s) for s in z.categories_tags], index=z.index,
            columns=[*['raw_'+g for g in audit.GROUPS], 'category','category_exclusion','broad_snacks'])
        z = pd.concat([z,cls],axis=1)
        target = z[['raw_'+g for g in audit.GROUPS]].any(axis=1)
        counts['france_no_selected_category_match'] += int((~target).sum())
        parts.append(z.loc[target].copy())
        if counts['full_export'] % 300000 == 0:
            print(f"Scanned {counts['full_export']:,} export rows",flush=True)
    d = pd.concat(parts,ignore_index=True)
    repeated = {k:n for k,n in codes.items() if n>1}
    save(pd.DataFrame([{'code':k,'full_export_rows':n,'france_target_rows':int(d.code.eq(k).sum())}
                      for k,n in sorted(repeated.items())]),'duplicate_codes.csv')
    d['full_export_code_count'] = d.code.map(codes)
    d['duplicate_code'] = d.full_export_code_count.gt(1)
    for market,tag in audit.MARKETS.items():
        d['market_'+market] = d.countries_tags.map(lambda s: tag in audit.tokens(s))
    counts.update(distinct_codes=len(codes),repeated_codes=len(repeated),
                  rows_with_repeated_codes=sum(repeated.values()))
    return audit.derive(d), dict(counts)

def main():
    V.mkdir(parents=True,exist_ok=True)
    inputs = [audit.RAW/'en.openfoodfacts.org.products.csv.gz',audit.RAW/'categories_taxonomy.json',
              audit.RAW/'labels_taxonomy.json', ROOT/'code/off_feasibility.py',Path(__file__).resolve(),
              ROOT/'data/audit2/definitions.json',ROOT/'writing/off_feasibility_audit.md',
              ROOT/'data/audit2/validation_review_sheet.csv',ROOT/'data/audit2/validation_second_reviewer.csv']
    hashes = {str(p.relative_to(ROOT)):sha(p) for p in inputs}
    expected=json.loads((ROOT/'data/audit2/run_manifest.json').read_text())
    assert hashes['data/raw/en.openfoodfacts.org.products.csv.gz']==expected['snapshot']['sha256']
    for f,h in expected['taxonomy_hashes'].items():
        assert hashes['data/raw/'+f]==h, 'Pinned taxonomy changed'
    defs=json.loads((ROOT/'data/audit2/definitions.json').read_text())
    assert {k:sorted(v) for k,v in audit.CSETS.items()}==defs['category_expanded']
    assert sorted(audit.CEX)==defs['category_exclusions_expanded']
    for cue in CUES:
        assert sorted(audit.LSETS[cue])==defs['label_included'][cue]
    (OUT/'definitions.json').write_text(json.dumps(defs,indent=2))
    d, totals = extract()
    flow=[dict(stage='full_export',remaining=totals['full_export'],removed=0),
          dict(stage='sold_in_france',remaining=totals['sold_in_france'],removed=totals['full_export']-totals['sold_in_france']),
          dict(stage='selected_category_match',remaining=len(d),removed=totals['france_no_selected_category_match'])]
    keep=pd.Series(True,index=d.index)
    d['primary_exclusion_reason']=''
    gates=[('category_exclusions',d.category_exclusion.ne('explicit_exclusion')),
           ('category_conflicts',d.category_exclusion.ne('conflicting_core_categories')),
           ('valid_unique_code',d.valid_code),('nutriscore_A_E',d.nutriscore),
           ('nutrition_consistency',~d.nutrition_conflict & ~d.no_nutrition_flag),
           ('labels_populated',d.labels_populated),
           ('unambiguous_cues',~d[CUES].eq('ambiguous').any(axis=1))]
    for stage,gate in gates:
        before=int(keep.sum())
        d.loc[keep & ~gate,'primary_exclusion_reason']=stage
        keep &= gate
        flow.append(dict(stage=stage,remaining=int(keep.sum()),removed=before-int(keep.sum())))
    d['primary_eligible']=keep
    assert (keep==(d.likely_sample & ~d[CUES].eq('ambiguous').any(axis=1))).all()
    for cue in CUES:
        d[cue+'_tag_status']=d[cue]
        d[cue+'_cue']=d[cue].map({'tagged':1,'untagged':0}).astype('Int64').where(d.labels_populated)
    d['nutriscore_order']=d.nutriscore_grade.map({g:i+1 for i,g in enumerate('abcde')}).astype('Int64')
    d['nutriscore_version']='unresolved_in_export'
    d['image_validation_status']='pending_manual_review'
    d['organic_validated_cue']=pd.Series(pd.NA,index=d.index,dtype='Int64')
    d['no_added_sugar_validated_cue']=pd.Series(pd.NA,index=d.index,dtype='Int64')
    d['validated_discordance_DE']=pd.Series(pd.NA,index=d.index,dtype='Int64')
    d['validated_discordance_CE']=pd.Series(pd.NA,index=d.index,dtype='Int64')
    # A conservative candidate key only; never arbitrarily choose one of multiple tags.
    bt=d.brands_tags.map(audit.tokens)
    d['brand_tag_count']=bt.map(len)
    d['brand_cluster_candidate']=bt.map(lambda s: next(iter(s)) if len(s)==1 else '')
    non_dairy_ids = audit.descendants(audit.CT, ['en:non-dairy-yogurts'])
    d['yogurt_subtype']=d.categories_tags.map(lambda s: 'non_dairy' if audit.tokens(s)&non_dairy_ids else 'dairy_or_unspecified').where(d.category.eq('yogurts'),'')
    for nutrient,field in audit.NUTRIENTS.items():
        d[nutrient+'_g_per_100g_or_ml']=d['numeric_'+nutrient].where(d['valid_'+nutrient])
    for name,fields in {'sugar_carbohydrate':['sugars_100g','carbohydrates_100g'],
                       'satfat_fat':['saturated-fat_100g','fat_100g'],
                       'macro_sum':['proteins_100g','carbohydrates_100g','fat_100g']}.items():
        values=d[fields].apply(pd.to_numeric,errors='coerce')
        d[name+'_checkable']=np.isfinite(values).all(axis=1)
    p=d.loc[keep].copy()
    for cut,grades in [('DE',['d','e']),('CE',['c','d','e'])]:
        p['recorded_tag_discordance_'+cut]=(p[[c+'_cue' for c in CUES]].eq(1).any(axis=1)&p.nutriscore_grade.isin(grades)).astype(int)
    assert p.code.is_unique and p.code.str.fullmatch('[0-9]+').all()
    assert len(p)==17275, 'Fixed-snapshot count differs from audit: investigate before use'
    save(d,'france_target_cleaning_ledger.csv.gz',False)
    save(p,'primary_analysis_provisional.csv.gz',False)
    sizes=[]
    for nutrient in audit.NUTRIENTS:
        s=p.loc[p['valid_'+nutrient]]
        save(s,'secondary_'+nutrient+'.csv.gz',False)
        sizes.append(dict(outcome=nutrient,n=len(s),excluded_missing_or_invalid=len(p)-len(s)))
    save(pd.DataFrame(sizes),'secondary_sample_counts.csv')
    sens={'L4':p.four_valid,'L5':p.all_five_valid,'front_url_eligible':p.image_front_url,
          'L5_front_url':p.strict_sample,'exclude_bars':p.category.ne('bars'),
          'single_brand_tag_candidate':p.brand_cluster_candidate.ne('')}
    membership=p[['code','category']].copy()
    for name,mask in sens.items(): membership[name]=mask
    membership['image_validated']=False
    save(membership,'sensitivity_membership.csv',False)
    counts=p.groupby('category').size().reindex(audit.GROUPS,fill_value=0).rename('n').reset_index()
    save(counts,'category_counts.csv')
    cue_rows=[]; cells=[]; sparse=[]
    for cat in audit.GROUPS:
        z=p.loc[p.category.eq(cat)]
        for cue in CUES:
            for state in [0,1]:
                q=z.loc[z[cue+'_cue'].eq(state)]
                cue_rows.append(dict(category=cat,cue=cue,recorded_cue=state,n=len(q),denominator=len(z),pct=round(100*len(q)/len(z),3)))
                for grade in 'abcde':
                    cells.append(dict(category=cat,cue=cue,recorded_cue=state,grade=grade,n=int(q.nutriscore_grade.eq(grade).sum())))
                for cut in range(1,5):
                    low=int(q.nutriscore_order.le(cut).sum()); high=len(q)-low
                    sparse.append(dict(category=cat,cue=cue,recorded_cue=state,threshold='abcde'[cut-1],n=len(q),at_or_below=low,above=high,sparse=len(q)<30 or min(low,high)<5))
    cues=pd.DataFrame(cue_rows); save(cues,'cue_counts.csv')
    save(pd.DataFrame(cells),'cue_category_grade_cells.csv')
    save(pd.DataFrame(sparse),'cumulative_sparse_cells.csv')
    joint_index=pd.MultiIndex.from_product([audit.GROUPS,[0,1],[0,1]],names=['category','organic_cue','no_added_sugar_cue'])
    joint=p.groupby(['category','organic_cue','no_added_sugar_cue']).size().reindex(joint_index,fill_value=0).rename('n').reset_index()
    save(joint,'cue_cooccurrence.csv')
    idx=pd.MultiIndex.from_product([audit.GROUPS,[0,1],[0,1],list('abcde')],names=['category','organic_cue','no_added_sugar_cue','nutriscore_grade'])
    save(p.groupby(list(idx.names)).size().reindex(idx,fill_value=0).rename('n').reset_index(),'joint_cue_category_grade_cells.csv')
    grades=pd.crosstab(p.category,p.nutriscore_grade).reindex(index=audit.GROUPS,columns=list('abcde'),fill_value=0).reset_index()
    save(grades,'grade_counts.csv')
    missing=[]
    for cohort,z in [('assigned',d.loc[d.assigned]),('primary_provisional',p)]:
        for cat in ['ALL',*audit.GROUPS]:
            q=z if cat=='ALL' else z.loc[z.category.eq(cat)]
            for val,n in q.nutriscore_grade.replace('','<blank>').value_counts().items():
                missing.append(dict(cohort=cohort,category=cat,field='nutriscore_grade',state=val,n=int(n),denominator=len(q)))
            for nutrient,field in audit.NUTRIENTS.items():
                raw=q[field].str.strip(); num=pd.to_numeric(raw,errors='coerce')
                states=np.select([raw.eq(''),num.isna(),~np.isfinite(num),~q['valid_'+nutrient]],['blank','nonnumeric','nonfinite','out_of_range'],default='valid')
                for state in ['blank','nonnumeric','nonfinite','out_of_range','valid']:
                    missing.append(dict(cohort=cohort,category=cat,field=field,state=state,n=int((states==state).sum()),denominator=len(q)))
    save(pd.DataFrame(missing),'missingness.csv')
    brand=[]
    for cat in ['ALL',*audit.GROUPS]:
        q=p if cat=='ALL' else p.loc[p.category.eq(cat)]
        sizes_b=q.loc[q.brand_cluster_candidate.ne('')].groupby('brand_cluster_candidate').size()
        brand.append(dict(category=cat,n=len(q),brands_populated=int(q.brand_available.sum()),brands_pct=round(100*q.brand_available.mean(),2),
                          single_tag=int(q.brand_tag_count.eq(1).sum()),multiple_tags=int(q.brand_tag_count.gt(1).sum()),
                          missing_tags=int(q.brand_tag_count.eq(0).sum()),candidate_clusters=len(sizes_b),
                          singleton_clusters=int(sizes_b.eq(1).sum()),largest_cluster=int(sizes_b.max()) if len(sizes_b) else 0))
    brands=pd.DataFrame(brand); save(brands,'brand_coverage.csv')
    design=pd.DataFrame({cue:p[cue+'_cue'].astype(int) for cue in CUES})
    for cat in audit.GROUPS[1:]:
        design['category_'+cat]=p.category.eq(cat).astype(int)
        for cue in CUES: design[cue+'_x_'+cat]=design[cue]*design['category_'+cat]
    rank=int(np.linalg.matrix_rank(design.to_numpy(dtype=float)))
    save(pd.concat([p[['code']].reset_index(drop=True),design.reset_index(drop=True)],axis=1),'primary_design_matrix.csv.gz',False)
    reviews=[]
    for fn in ['validation_review_sheet.csv','validation_second_reviewer.csv']:
        r=pd.read_csv(ROOT/'data/audit2'/fn,dtype=str,keep_default_na=False)
        reviews.append(dict(file=fn,tasks=len(r),completed_outcome=int(r.outcome.str.strip().ne('').sum())))
    assert sum(r['completed_outcome'] for r in reviews)==0, 'Manual reviews now exist; integrate adjudicated evidence before rebuilding'
    save(pd.DataFrame(reviews),'image_validation_status.csv')
    quality=[]
    for flag in ['duplicate_code','sugar_gt_carbs','satfat_gt_fat','macros_gt_105','support_nutrient_invalid',
                 'invalid_observed_nutrient','no_nutrition_flag','quality_error_recorded',
                 'sugar_carbohydrate_checkable','satfat_fat_checkable','macro_sum_checkable']:
        quality.append(dict(flag=flag,assigned_n=int(d.loc[d.assigned,flag].sum()),primary_n=int(p[flag].sum())))
    save(pd.DataFrame(quality),'quality_flags.csv')
    flow=pd.DataFrame(flow); save(flow,'sample_flow.csv')
    # Reconcile the new independent raw extraction to the existing audit.
    assert counts.n.tolist()==[4740,5363,1140,6032]
    assert totals['full_export']==4535553 and totals['repeated_codes']==60
    assert flow.removed.sum()+len(p)==totals['full_export']
    assert rank==11 and len(design.columns)==11
    assert all(p[c+'_cue'].isin([0,1]).all() for c in CUES)
    assert all(p.loc[p[f].str.strip().eq(''),n+'_g_per_100g_or_ml'].isna().all() for n,f in audit.NUTRIENTS.items())
    reread=pd.read_csv(OUT/'primary_analysis_provisional.csv.gz',dtype=str,keep_default_na=False)
    assert reread.code.tolist()==p.code.tolist() and len(reread)==len(p)
    manifest=dict(run_utc=datetime.now(timezone.utc).isoformat(),python=sys.version,pandas=pd.__version__,numpy=np.__version__,
                  input_sha256=hashes,full_export=totals,primary_n=len(p),design_columns=list(design),design_rank=rank,
                  reference_category='breakfast_cereals',reference_cue=0,outcome_order=list('ABCDE'),
                  model_ready=False,models_fitted=False,random_steps='none',
                  blockers=['Nutri-Score algorithm unresolved','Manual package-cue validation incomplete'])
    (OUT/'cleaning_log.json').write_text(json.dumps(manifest,indent=2))
    (V/'verification.json').write_text(json.dumps(dict(status='passed',unique_codes=True,full_export_duplicate_scan=True,
             frozen_input_hashes=True,audit_counts_reproduced=True,sample_flow_reconciled=True,
             blanks_preserved=True,output_code_roundtrip=True,design_rank=rank),indent=2))
    report='''# DA401 cleaned-data validation report\n\n**Cleaning completed; primary modeling is not ready under the research design. No model was fitted.**\n\nThis run rebuilds the France cohort from the full fixed September 24, 2026 export, independently of the old pickle caches. The pinned inputs match the original audit hashes. The exact taxonomy and consistency functions are reused from `code/off_feasibility.py`; the scope and reference categories are unchanged. See `writing/cleaning_implementation_review.md` for the initial inventory and gap analysis.\n\n## Sample flow\n\n'''+md(flow)+ '\n\n## Final provisional category counts\n\n'+md(counts)+'\n\n## Recorded cues by category\n\nZero means no matching cue in populated label tags, **not verified package absence**. Percentages use each retained category as denominator; blank-label products are excluded.\n\n'+md(cues)+'\n\n## Cue co-occurrence\n\n'+md(joint)+'\n\n## Nutri-Score grades\n\n'+md(grades)+'\n\n## Secondary outcomes\n\nAvailable-case datasets are nested within the provisional primary cohort (audit L). They require only the individual outcome, not complete fiber/all nutrients. Units are grams per 100 g or 100 ml, including sodium. No transformation, zero imputation or model fitting is performed.\n\n'+md(pd.DataFrame(sizes))+'\n\n## Brand coverage\n\n'+md(brands)+f'''\n\nA single normalized brand tag supplies a **candidate** cluster key. Multiple tags remain unresolved; raw brands, tags, brand owner and owner are preserved. Missing brands are not grouped as one artificial brand. Candidate cluster definitions require review before the sensitivity model.\n\n## Duplicates and row accounting\n\nFull export: {totals['distinct_codes']:,} distinct codes; {totals['repeated_codes']} repeated codes spanning {totals['rows_with_repeated_codes']} rows. All occurrences of repeated codes are excluded, even if another occurrence lies outside France or the target categories. The assigned France frame has {int(d.loc[d.assigned,'duplicate_code'].sum())} duplicate-coded rows. `validation/duplicate_codes.csv` lists full-export and France-target multiplicities. `france_target_cleaning_ledger.csv.gz` records source line, first primary exclusion reason, all nutrient flags and eligibility for every France target match. The flow accounts for earlier market/category nonmatches in aggregate.\n\n## Missingness, quality and sparse cells\n\n`validation/missingness.csv` separates blank, nonnumeric, nonfinite and out-of-range nutrients and every observed grade token, before cleaning and in the retained cohort, overall and by category. Unknown/not-applicable grades are not valid outcomes. Missing comparator nutrients leave consistency checks unverified; `quality_flags.csv` reports checkable counts. Recorded OFF quality-error tags are retained as flags, not an additional undocumented exclusion.\n\nThe specified predictor matrix has {len(design.columns)} columns and rank {rank}; breakfast cereals and zero recorded cues are references. This does not establish proportional odds, absence of separation or adequate precision. Yogurts have zero E outcomes and only 52 D outcomes. `cumulative_sparse_cells.csv` flags arms with fewer than 30 records or fewer than five on either side of a cumulative split. Marginal and joint cue/category/grade tables include explicit zero cells. No grade levels were collapsed.\n\n## Outstanding specification requirements\n\n1. **Nutri-Score version:** all {len(p):,} retained grades are exported grades of unresolved version. The CSV has no algorithm field. The prior saved API probe found both versions 2021 and 2023, including barcode 3560781190965 with exported B versus computed 2023 A. These later probes cannot harmonize the historical cohort. Obtain contemporaneous version-specific data, or explicitly agree on a new paired snapshot; do not silently mix later grades with old labels/nutrients.\n2. **Package validation:** both existing reviewer sheets have zero completed outcomes. URL eligibility is only a technical flag. The validated cue fields and validated D/E and C–E discordance remain missing; an image-validated subset cannot yet be generated. Existing stratified review sheets and sampling weights remain untouched. Blinded second review, agreement and kappa remain pending.\n3. **Bars:** only 1,555/3,444 assigned bars have A–E grades, versus 1,140 bars retained. The saved bar-subtype audit shows strong inapplicability among protein/energy bars. The no-bars sensitivity membership is prepared; these data do not support treating scorable bars as representative of all bars.\n4. **Measurement and selection:** populated labels do not guarantee complete recording. Preparation basis, non-dairy yogurt composition, package/image age and unobserved uncategorized products remain limitations. Neither France tags nor this sample establish national representativeness.\n\n## Sensitivity preparation\n\n'''+md(pd.DataFrame([dict(subset=k,n=int(v.sum())) for k,v in sens.items()]))+'''\n\nThe `front_url_eligible` and `L5_front_url` branches do not assert image usability. `sensitivity_membership.csv` records reproducible membership. Recorded-tag D/E and C–E discordance indicators are explicitly provisional proxies; the design's validated-cue discordance fields remain missing. No planned sensitivity is silently removed.\n\n## Verification and decision\n\nPassed input hashes, frozen taxonomy expansion comparisons, full-export duplicate checks, sample-flow reconciliation, expected audit category counts, unique retained codes, missing-value preservation, predictor rank and output barcode round-trip checks. The software/input manifest is `cleaning_log.json`; machine-readable checks are in `validation/verification.json`.\n\n**Ready for descriptive review and validation work; not yet ready for the specified primary model.** Resolve algorithm version and cue validation, review brand clustering and sparse tails, then rerun cleaning and review resulting attrition before fitting.\n'''
    (OUT/'validation_report.md').write_text(report)
    print(json.dumps(dict(primary_n=len(p),secondary=sizes,rank=rank,model_ready=False),indent=2))

if __name__=='__main__':
    main()
