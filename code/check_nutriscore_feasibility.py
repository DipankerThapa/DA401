"""Check which snapshot records support a conditional Nutri-Score calculation.
Run --extract to rebuild the input cache; all calculations remain offline.
"""
import argparse,csv,hashlib,json,shutil,sys
from pathlib import Path
from datetime import datetime,timezone
from decimal import Decimal
import pandas as pd
import numpy as np
import off_feasibility as a
from nutriscore2023 import calculate,points
R=Path(__file__).resolve().parents[1]; O=R/'data/harmonization'
SOURCE_URL='https://www.santepubliquefrance.fr/sites/default/files/rdd/document/FAQ-updatedAlgo-V11.pdf'
F={'energy':'energy-kj_100g','sugars':'sugars_100g','saturated_fat':'saturated-fat_100g',
   'salt':'salt_100g','fiber':'fiber_100g','protein':'proteins_100g','fvl':'fruits-vegetables-legumes_100g'}

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
 return h.hexdigest()
def save(df,name):df.to_csv(O/name,index=False)
def md(df):
 return '| '+' | '.join(map(str,df.columns))+' |\n|'+'|'.join(['---']*len(df.columns))+'|\n'+'\n'.join('| '+' | '.join(map(str,r))+' |' for r in df.itertuples(index=False,name=None))
def extract(p):
 fields=['code',*F.values(),'energy-kcal_100g','energy_100g','fat_100g','sodium_100g',
         'ingredients_text','ingredients_tags','additives_tags','categories_tags']
 parts=[];codes=set(p.code)
 for i,c in enumerate(pd.read_csv(a.RAW/'en.openfoodfacts.org.products.csv.gz',sep='\t',quoting=csv.QUOTE_NONE,
                           dtype=str,keep_default_na=False,usecols=fields,chunksize=50000)):
  parts.append(c.loc[c.code.isin(codes)])
  if i%20==0: print('Read', (i+1)*50000,'raw rows',flush=True)
 d=pd.concat(parts,ignore_index=True)
 assert d.code.is_unique and len(d)==len(p)
 z=p[['code','category','organic_cue','no_added_sugar_cue','nutriscore_grade','nutriscore_score']].merge(d,on='code',validate='one_to_one')
 save(z,'snapshot_inputs.csv.gz')
 return z

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--extract',action='store_true');args=parser.parse_args()
 O.mkdir(exist_ok=True)
 paths=[a.RAW/'en.openfoodfacts.org.products.csv.gz',a.RAW/'categories_taxonomy.json',a.RAW/'export_database.pl',
        R/'data/processed/primary_analysis_provisional.csv.gz',R/'data/audit2/validation_sampling_key.csv',
        R/'data/audit2/validation_review_sheet.csv',R/'data/audit2/validation_second_reviewer.csv',
        R/'code/nutriscore2023.py',Path(__file__).resolve()]
 hashes={str(p.relative_to(R)):sha(p) for p in paths}
 assert hashes['data/raw/en.openfoodfacts.org.products.csv.gz']=='f72687ee8bc6522054fe69dbfda6b91902c16af1ec2e043cde27bc6c29ad8176'
 p=pd.read_csv(R/'data/processed/primary_analysis_provisional.csv.gz',dtype=str,keep_default_na=False)
 z=extract(p) if args.extract else pd.read_csv(O/'snapshot_inputs.csv.gz',dtype=str,keep_default_na=False)
 assert len(z)==17275 and z.code.is_unique and set(z.code)==set(p.code)
 for f in ['nutriscore_grade','nutriscore_score','category']:
  assert z.set_index('code')[f].sort_index().equals(p.set_index('code')[f].sort_index())
 v=z[[f for f in z if f.endswith('_100g')]].apply(pd.to_numeric,errors='coerce')
 # Canonical energy_100g is the snapshot's kJ field; fallback only when explicit kJ is blank.
 z['energy_input_source']=np.where(z['energy-kj_100g'].ne(''),'energy-kj_100g','energy_100g')
 z['energy_kj_input']=z['energy-kj_100g'].where(z['energy-kj_100g'].ne(''),z.energy_100g)
 inputs={k:z[f] for k,f in F.items()};inputs['energy']=z.energy_kj_input
 valid={};missing_rows=[]
 for k,x in inputs.items():
  n=pd.to_numeric(x,errors='coerce');upper=4000 if k=='energy' else 100
  valid[k]=np.isfinite(n)&n.between(0,upper)
  z['valid_'+k]=valid[k]
  z[k+'_input']=x
  for cat in ['ALL',*a.GROUPS]:
   mask=pd.Series(True,index=z.index) if cat=='ALL' else z.category.eq(cat)
   missing_rows.append(dict(category=cat,input=k,n=int(mask.sum()),blank=int((mask&x.str.strip().eq('')).sum()),
       invalid_nonblank=int((mask&x.str.strip().ne('')&~valid[k]).sum()),valid=int((mask&valid[k]).sum())))
 complete=pd.DataFrame(valid).all(axis=1)
 z['seven_numeric_inputs_valid']=complete
 # A known high N makes protein unnecessary, without imputing it as zero.
 neg_ok=pd.DataFrame({k:valid[k] for k in ['energy','sugars','saturated_fat','salt']}).all(axis=1)
 npoints=pd.Series(pd.NA,index=z.index,dtype='Int64')
 for i in z.index[neg_ok]:npoints.at[i]=sum(points(inputs[k].at[i],k) for k in ['energy','sugars','saturated_fat','salt'])
 mathematical=neg_ok&valid['fiber']&valid['fvl']&(valid['protein']|npoints.ge(11).fillna(False))
 z['general_arithmetic_possible']=mathematical
 # Review screens, not official branch assignments. Descendants computed once.
 roots={'cheese_overlap':['en:cheeses'],'fat_overlap':['en:fats','en:creams'],
        'meat_overlap':['en:meats'],'supplement_or_sport':['en:dietary-supplements','en:protein-bars','en:energy-bars'],
        'nuts_category':['en:nuts-and-their-products','en:nut-bars','en:seed-bars'],
        'coconut_yogurt':['en:coconut-yogurts','en:coconutmilk-yogurts'],
        'beverage_overlap':['en:beverages','en:yogurt-drinks']}
 cts=z.categories_tags.map(a.tokens)
 for key,rr in roots.items():
  assert all(r in a.CT for r in rr),rr
  ss=a.descendants(a.CT,rr);z[key]=cts.map(lambda s:bool(s&ss))
 # Missing quantities prevent a reliable >50% nuts/seeds routing decision.
 # Exact ingredient token screen only; not an exhaustive ingredient classifier.
 nuts={'en:nut','en:nuts','en:almond','en:hazelnut','en:walnut','en:cashew-nut','en:cashew',
       'en:peanut','en:pistachio','en:pecan-nut','en:brazil-nut','en:macadamia-nut','en:pine-nut',
       'en:coconut','en:coconut-milk','en:coconut-cream','en:desiccated-coconut','en:sesame-seed',
       'en:sesame','en:linseed','en:flax-seed','en:sunflower-seed','en:pumpkin-seed','en:chia-seed',
       'en:hemp-seed','en:poppy-seed','en:mustard-seed'}
 z['nuts_seeds_ingredient_screen']=z.ingredients_tags.map(lambda x:bool(a.tokens(x)&nuts))
 z['salt_sodium_difference_g']=(v.salt_100g-v.sodium_100g*2.5).abs()
 saltpoint=[]
 for s,n in zip(z.salt_100g,z.sodium_100g):
  try:saltpoint.append(points(s,'salt')!=points(Decimal(n)*Decimal('2.5'),'salt'))
  except Exception:saltpoint.append(False)
 z['salt_sodium_point_disagreement']=saltpoint
 z['salt_sodium_difference_gt_0_01g']=z.salt_sodium_difference_g.gt(.01)
 z['energy_fields_disagree']=(v['energy-kj_100g']-v.energy_100g).abs().gt(.000001)
 flags=[*roots,'nuts_seeds_ingredient_screen','salt_sodium_point_disagreement','energy_fields_disagree']
 z['review_flags']=z[flags].apply(lambda r:'|'.join(k for k in flags if r[k]),axis=1)
 z['general_candidate_no_screen_flags']=mathematical&z.review_flags.eq('')
 z['missing_or_invalid_inputs']=pd.DataFrame(valid).apply(lambda r:'|'.join(k for k in valid if not r[k]),axis=1)
 # Conditional arithmetic is deliberately separated from a certified harmonized outcome.
 z['conditional_recomputed_score_2023']=pd.Series(pd.NA,index=z.index,dtype='Int64')
 z['conditional_recomputed_grade_2023']=''
 z['conditional_algorithm_version']=''
 z['conditional_algorithm_branch']=''
 for key in ['negative_points','fiber_points','fvl_points','protein_points_used']:
  z['conditional_'+key]=pd.Series(pd.NA,index=z.index,dtype='Int64')
 for i in z.index[mathematical]:
  r=calculate(**{k:inputs[k].at[i] if valid[k].at[i] else None for k in inputs})
  z.at[i,'conditional_recomputed_score_2023']=r['score'];z.at[i,'conditional_recomputed_grade_2023']=r['grade']
  z.at[i,'conditional_algorithm_version']='2023';z.at[i,'conditional_algorithm_branch']='general_food_assumption'
  for key in ['negative_points','fiber_points','fvl_points','protein_points_used']:z.at[i,'conditional_'+key]=r[key]
 z['harmonized_score_verified']=pd.Series(pd.NA,index=z.index,dtype='Int64')
 z['harmonized_grade_verified']='';z['harmonized_algorithm_version_verified']=''
 z['harmonization_status']='not_certified_FVL_provenance_and_basis_not_exported'
 save(z,'recomputation_feasibility_products.csv.gz');save(pd.DataFrame(missing_rows),'input_availability.csv')
 summary=[];agreements=[];conf=[]
 for cat in ['ALL',*a.GROUPS]:
  q=z if cat=='ALL' else z.loc[z.category.eq(cat)]
  summary.append(dict(category=cat,provisional_n=len(q),seven_numeric_complete=int(q.seven_numeric_inputs_valid.sum()),
       general_arithmetic_possible=int(q.general_arithmetic_possible.sum()),
       lost_if_numeric_complete_required=int((~q.seven_numeric_inputs_valid).sum()),
       numeric_attrition_pct=round(100*(~q.seven_numeric_inputs_valid).mean(),2),
       candidates_without_screen_flags=int(q.general_candidate_no_screen_flags.sum())))
  for scope,mask in [('all_general_arithmetic',q.general_arithmetic_possible),('no_screen_flags',q.general_candidate_no_screen_flags)]:
   s=q.loc[mask];matched=int(s.nutriscore_grade.eq(s.conditional_recomputed_grade_2023).sum())
   agreements.append(dict(category=cat,scenario=scope,n=len(s),agreement_n=matched,agreement_pct=round(100*matched/len(s),2) if len(s) else None))
   for old in 'abcde':
    for new in 'abcde':conf.append(dict(category=cat,scenario=scope,exported_grade=old,conditional_2023_grade=new,
                    n=int((s.nutriscore_grade.eq(old)&s.conditional_recomputed_grade_2023.eq(new)).sum())))
 summary=pd.DataFrame(summary);agreement=pd.DataFrame(agreements)
 save(summary,'recomputation_feasibility_by_category.csv');save(agreement,'conditional_agreement.csv');save(pd.DataFrame(conf),'conditional_confusion_tables.csv')
 save(pd.DataFrame([dict(flag=f,total=int(z[f].sum()),numeric_candidates=int(z.loc[mathematical,f].sum())) for f in flags]),'review_flag_counts.csv')
 save(z.loc[~valid['fvl']&z['fruits-vegetables-legumes_100g'].ne(''),['code','category','fruits-vegetables-legumes_100g','ingredients_text']],'invalid_fvl_examples.csv')
 # Recreate the original exported-outcome cumulative screen from primary data.
 sparse=[]
 for cat in a.GROUPS:
  for cue in ['organic','no_added_sugar']:
   for status in ['0','1']:
    q=z.loc[z.category.eq(cat)&z[cue+'_cue'].eq(status)]
    for j,g in enumerate('abcd'):
     low=int(q.nutriscore_grade.isin(list('abcde')[:j+1]).sum());high=len(q)-low
     sparse.append(dict(category=cat,cue=cue,recorded_cue=int(status),threshold=g,n=len(q),at_or_below=low,above=high,sparse=len(q)<30 or min(low,high)<5))
 sparse=pd.DataFrame(sparse);save(sparse,'cumulative_sparse_cells.csv')
 old=pd.read_csv(R/'data/processed/validation/cumulative_sparse_cells.csv')
 pd.testing.assert_frame_equal(sparse,old)
 # Existing image sample only: do not fetch images or fill reviewer outcomes.
 key=pd.read_csv(R/'data/audit2/validation_sampling_key.csv',dtype=str,keep_default_na=False)
 review=pd.read_csv(R/'data/audit2/validation_review_sheet.csv',dtype=str,keep_default_na=False)
 second=pd.read_csv(R/'data/audit2/validation_second_reviewer.csv',dtype=str,keep_default_na=False)
 alloc=key.groupby(['claim','tag_status']).size().rename('tasks').reset_index();save(alloc,'image_sample_allocation.csv')
 detail=key.groupby(['claim','tag_status','validation_market','category']).size().rename('tasks').reset_index();save(detail,'image_sample_strata.csv')
 image_stats=[]
 fr=key.countries_tags.map(lambda x:'en:france' in a.tokens(x))
 for name,mask in [('all_original_tasks',pd.Series(True,index=key.index)),
                  ('two_main_cues_all_markets',key.claim.isin(['organic','no_added_sugar'])),
                  ('two_main_cues_assigned_France',key.claim.isin(['organic','no_added_sugar'])&key.validation_market.eq('France')),
                  ('two_main_cues_recorded_sold_France',key.claim.isin(['organic','no_added_sugar'])&fr),
                  ('two_main_cues_in_primary_cohort',key.claim.isin(['organic','no_added_sugar'])&key.code.isin(set(z.code)))]:
  q=key.loc[mask];image_stats.append(dict(scope=name,tasks=len(q),unique_products=q.code.nunique()))
 image_stats=pd.DataFrame(image_stats);save(image_stats,'image_sample_scope.csv')
 stats=dict(first_review_tasks=len(review),second_review_tasks=len(second),
            first_completed=int(review.outcome.str.strip().ne('').sum()),second_completed=int(second.outcome.str.strip().ne('').sum()))
 assert len(key)==878 and key.code.nunique()==864 and len(second)==176
 assert np.allclose(pd.to_numeric(key.inclusion_probability)*pd.to_numeric(key.weight),1)
 assert int(z.conditional_recomputed_grade_2023.ne('').sum())==int(mathematical.sum())
 assert sum(c['n'] for c in conf if c['category']=='ALL' and c['scenario']=='all_general_arithmetic')==int(mathematical.sum())
 provenance=dict(run_utc=datetime.now(timezone.utc).isoformat(),client_date='2026-10-14',input_sha256=hashes,
    snapshot_inputs_sha256=sha(O/'snapshot_inputs.csv.gz'),python=sys.version,pandas=pd.__version__,numpy=np.__version__,
    candidate_version='2023',official_specification=SOURCE_URL,models_fitted=False,product_API_calls=0,
    later_product_information_used=False,conditional_scores_are_not_adopted_harmonized_outcomes=True,
    review_roots=roots,ingredient_screen_exact_ids=sorted(nuts),image_review_status=stats)
 provenance['reference_sha256']={f.name:sha(f) for f in (O/'sources').iterdir() if f.is_file()}
 (O/'run_manifest.json').write_text(json.dumps(provenance,indent=2))
 print(summary.to_string(index=False));print(agreement.to_string(index=False));print(image_stats.to_string(index=False));print(stats)
 (O/'report_tables.json').write_text(json.dumps({'summary':summary.to_dict('records'),'agreement':agreement.to_dict('records'),'image':stats},indent=2))

if __name__=='__main__':main()
