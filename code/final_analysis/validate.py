"""Compare revision outputs with unchanged references and independent calculations."""
from pathlib import Path
import json,hashlib,sys
import numpy as np
import pandas as pd
from scipy.stats import chi2,f
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'code'))
from workflow_safety import check_output_path, validate_cohort
out=check_output_path(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'results/final-analysis')
if not out.is_dir():
 raise FileNotFoundError('Run analyze.py first into a new output directory')
ref=ROOT/'data/final_analysis/reference'
d=pd.read_csv(ROOT/'data/processed/primary_analysis_provisional.csv.gz',dtype={'code':str})
validate_cohort(d)
checks=[]
def check(label,expected,actual,tol=1e-8):
 ok=bool(np.isclose(expected,actual,atol=tol,rtol=tol));checks.append(dict(check=label,expected=float(expected),reproduced=float(actual),passed=ok))
check('unique cohort',17275,d.code.nunique())
for cat,n in [('breakfast_cereals',4740),('yogurts',5363),('bars',1140),('packaged_snacks',6032)]:check(cat,n,sum(d.category==cat))
comparisons=[]
for path in sorted(ref.glob('*.csv')):
 a=pd.read_csv(path);b=pd.read_csv(out/path.name)
 pd.testing.assert_frame_equal(a,b,check_dtype=False,check_exact=False,rtol=1e-5,atol=1e-7)
 comparisons.append({'file':path.name,'rows':len(b),'passed':True,'rtol':1e-5,'atol':1e-7})
for name in ['fig1.png','fig2.png','fig3.png']:assert (out/name).is_file()
# Independently derive the four interaction variances from disjoint cell means.
wald=[]
tests=pd.read_csv(out/'interaction_tests.csv').set_index('nutrient')
for nutrient in ['sugar','sodium','saturated_fat','fiber','protein']:
 field=nutrient+'_g_per_100g_or_ml';g=d.dropna(subset=[field]);W=0;maxerror=0
 for cat,group in g.groupby('category'):
  cells=group.groupby(['organic_cue','no_added_sugar_cue'])[field]
  means=cells.mean();sizes=cells.size();variances=cells.var()/(sizes-1)
  gamma=means[1,1]-means[1,0]-means[0,1]+means[0,0]
  variance=variances.sum()
  o,s=group[['organic_cue','no_added_sugar_cue']].to_numpy().T
  X=np.column_stack([np.ones(len(group)),o,s,o*s]);bread=np.linalg.inv(X.T@X)
  beta=np.linalg.lstsq(X,group[field],rcond=None)[0];e=group[field].to_numpy()-X@beta;h=((X@bread)*X).sum(axis=1)
  scores=(X@bread)*(e/(1-h))[:,None];V=scores.T@scores
  maxerror=max(maxerror,abs(V[3,3]-variance));assert abs(V[3,3]-variance)<1e-8
  W+=gamma**2/variance
 check(nutrient+' Wald',tests.loc[nutrient,'wald_chi2'],W)
 wald.append(dict(nutrient=nutrient,W=W,F=W/4,df1=4,df2=len(g)-16,chi2_p=chi2.sf(W,4),F_p=f.sf(W/4,4,len(g)-16),max_covariance_error=maxerror))
pd.DataFrame(wald).to_csv(out/'wald_reference_comparison.csv',index=False)
for cue,status,count,n in [('no_added_sugar_cue',1,37,87),('no_added_sugar_cue',0,806,1053),('organic_cue',1,219,303),('organic_cue',0,624,837)]:
 g=d[(d.category=='bars')&(d[cue]==status)];check(cue+str(status)+' N',n,len(g));check(cue+str(status)+' DE',count,g.nutriscore_grade.isin(['d','e']).sum())
g=d[(d.organic_cue==1)|(d.no_added_sugar_cue==1)];check('either tag N',6169,len(g));check('either tag DE',1611,g.nutriscore_grade.isin(['d','e']).sum())
h=pd.read_csv(ROOT/'data/harmonization/recomputation_feasibility_products.csv.gz',dtype={'code':str});h=h[h.conditional_recomputed_grade_2023.notna()];check('conditional N',11379,len(h));check('conditional agreement',11297,(h.nutriscore_grade==h.conditional_recomputed_grade_2023).sum())
n=pd.read_csv(out/'nutrients.csv');b=n[n['sample']=='brand'];hc=(b.hc3_lo*b.hc3_hi>0);cl=(b.cluster_lo*b.cluster_hi>0);check('HC3 excludes zero',74,hc.sum());check('cluster includes zero after HC3 exclusion',16,(hc&~cl).sum())
y=pd.read_csv(out/'yogurt_firth.csv').iloc[0]
for label,expected_value,actual in [('yogurt N',5363,y['n']),('yogurt DE',52,y.events),('yogurt NAS N',146,y.tagged),('yogurt NAS DE',0,y.tagged_events)]:check(label,expected_value,actual)
check('Firth OR',.3163,y.OR,tol=.0001)
check('Firth lower',.0025,y.profile_low,tol=.0001)
check('Firth upper',2.22,y.profile_high,tol=.01)
for cat,values in [('breakfast_cereals',[-8.92,-2.43]),('yogurts',[-5.57,-5.00]),('bars',[-11.15,1.76]),('packaged_snacks',[-1.94,.85])]:
 for other,target in enumerate(values):
  row=n[(n['sample']=='all')&(n.model=='interacted')&(n.nutrient=='sugar')&(n.category==cat)&(n.cue=='no_added_sugar_cue')&(n.other==other)].iloc[0]
  check(cat+' conditional sugar '+str(other),target,row.estimate,tol=.005)
summary=[]
for cat,g in d.groupby('category'):
 for cue in ['organic_cue','no_added_sugar_cue']:
  for status,group in g.groupby(cue):
   row=dict(category=cat,cue=cue,tagged=status,N=len(group))
   for label,grades in [('AB','ab'),('DE','de'),('CE','cde')]:
    count=group.nutriscore_grade.isin(list(grades)).sum();row[label+'_n']=count;row[label+'_percent']=100*count/len(group)
   summary.append(row)
pd.DataFrame(summary).to_csv(out/'grade_comparisons.csv',index=False)
expected=json.loads((ROOT/'data/final_analysis/reference_sha256.json').read_text())
for name,digest in expected.items():assert hashlib.sha256((ref/name).read_bytes()).hexdigest()==digest
pd.DataFrame(checks).to_csv(out/'validation.csv',index=False)
assert all(x['passed'] for x in checks)
(out/'verification.json').write_text(json.dumps({'reference_comparisons':comparisons,'all_targets_pass':True,'references_unchanged':True,'nine_outputs_present':True},indent=2))
print('Reference comparisons and independent checks passed.')
