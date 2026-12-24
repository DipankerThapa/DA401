"""Reproduce quantitative revision tables and figures from the archived DA401 cohort."""
import argparse
import sys
import json
import hashlib
import importlib.metadata
from datetime import datetime, timezone
from diagnostics import interaction_tests, yogurt_profile
from matplotlib.patches import Patch
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from workflow_safety import validate_cohort, prepare_output_directory
import numpy as np
import pandas as pd
from scipy.special import expit
from scipy.stats import norm, false_discovery_control
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

CATS = ['breakfast_cereals','yogurts','bars','packaged_snacks']
NAMES = ['Cereals','Yogurts','Bars','Snacks']
CUES = ['organic_cue','no_added_sugar_cue']
NUTRIENTS = ['sugar','sodium','saturated_fat','fiber','protein']

def nutrient_models(data, sample, scenario='observed'):
    results = []
    for nutrient in NUTRIENTS:
        field = nutrient+'_g_per_100g_or_ml'
        d = data.dropna(subset=[field]).copy()
        if sample == 'brand':
            d = d.loc[d.brand_tag_count.eq(1) & d.brand_cluster_candidate.notna()]
        for mode in ['additive','interacted']:
            for category in CATS:
                g = d[d.category.eq(category)]
                o,s = g[CUES].to_numpy().T
                x = np.column_stack([np.ones(len(g)),o,s]+([o*s] if mode=='interacted' else []))
                y = g[field].to_numpy()*(1000 if nutrient=='sodium' else 1)
                inv = np.linalg.inv(x.T@x)
                b = inv@x.T@y
                e = y-x@b
                h = ((x@inv)*x).sum(axis=1)
                scores = (x@inv)*(e/(1-h))[:,None]
                hc3 = scores.T@scores
                if sample=='brand':
                    u = pd.DataFrame((x@inv)*e[:,None],index=g.brand_cluster_candidate).groupby(level=0).sum()
                    G = d.brand_cluster_candidate.nunique()
                    cluster = u.T.to_numpy()@u.to_numpy()*G/(G-1)*(len(d)-1)/(len(d)-len(b)*len(CATS))
                for k,cue in enumerate(CUES,1):
                    for level in ([0,1] if mode=='interacted' else [-1]):
                        a = np.zeros(len(b))
                        a[k]=1
                        if len(b)==4: a[3]=level
                        v = float(a@b)
                        row = dict(scenario=scenario,sample=sample,model=mode,nutrient=nutrient,category=category,cue=cue,other=level,estimate=v,n=len(g))
                        for key,cov in [('hc3',hc3)]+([('cluster',cluster)] if sample=='brand' else []):
                            se = np.sqrt(a@cov@a)
                            row.update({key+'_lo':v-1.959964*se,key+'_hi':v+1.959964*se,key+'_p':2*norm.sf(abs(v/se))})
                        results.append(row)
    return pd.DataFrame(results)

def cutoff_fits(d):
    rows=[]
    for category,g in d.groupby('category'):
        for cutoff in 'abcd':
            y = g.nutriscore_grade.gt(cutoff).astype(int)
            # A cue level with a single outcome separates that cue's coefficient.
            # The remaining yogurt organic contrast at cutoff C is the likelihood
            # limit among no-added-sugar-untagged products.
            variable = list(CUES)
            keep = pd.Series(True,index=g.index)
            if y.nunique()>1:
                for cue in CUES:
                    sep = [level for level in [0,1] if y[g[cue].eq(level)].nunique()==1]
                    if sep:
                        variable.remove(cue)
                        keep &= ~g[cue].isin(sep)
            else: variable=[]
            fits={}
            if variable:
                x = np.column_stack([np.ones(keep.sum()), g.loc[keep,variable]])
                target=y[keep].to_numpy()
                b=np.zeros(x.shape[1])
                for _ in range(100):
                    p=expit(x@b)
                    info=x.T@(x*(p*(1-p))[:,None])
                    step=np.linalg.solve(info,x.T@(target-p))
                    b+=step
                    if abs(step).max()<1e-10: break
                else: raise ValueError('Binary fit did not converge')
                se=np.sqrt(np.diag(np.linalg.inv(info)))
                for k,cue in enumerate(variable,1):
                    fits[cue]=np.exp([b[k],b[k]-1.959964*se[k],b[k]+1.959964*se[k]])
            for cue in CUES:
                odds,lo,hi=fits.get(cue,[np.nan]*3)
                rows.append([category,cutoff.upper(),cue,len(g),int(y.sum()),odds,lo,hi])
    return pd.DataFrame(rows,columns=['category','cutoff','cue','n','worse_count','OR','low','high'])

def figures(d,n,j,out):
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'savefig.facecolor':'white','font.family':'DejaVu Sans'})
    colors=['#176C60','#79B8A5','#F1D081','#DD9167','#934653']
    fig,axes=plt.subplots(2,2,figsize=(8.3,5.4),sharex=True)
    for ax,cat,name in zip(axes.flat,CATS,NAMES):
        g=d[d.category.eq(cat)]
        for y,(cue,level) in enumerate([(CUES[0],1),(CUES[0],0),(CUES[1],1),(CUES[1],0)]):
            dist=g.loc[g[cue].eq(level),'nutriscore_grade'].value_counts(normalize=True)
            left=0
            for grade,color in zip('abcde',colors):
                w=100*dist.get(grade,0)
                ax.barh(y,w,left=left,color=color,height=.69)
                if w>=13: ax.text(left+w/2,y,grade.upper(),ha='center',va='center',fontsize=9,color='white' if grade in 'ae' else '#172F31',weight='bold')
                left+=w
        ax.set(title=name,yticks=range(4),yticklabels=['Organic +','Organic −','No added sugar +','No added sugar −'],xlim=(0,100),xticks=[0,25,50,75,100])
        ax.invert_yaxis()
    fig.supxlabel('Share of products within each group (%)',fontsize=11)
    legend = [Patch(facecolor=color, label=letter) for letter, color in zip('ABCDE', colors)]
    fig.legend(handles=legend, loc='upper center', ncol=5, frameon=False)
    fig.tight_layout(rect=[0,.033,1,.93]);fig.savefig(out/'fig1.png',dpi=230);plt.close(fig)
    fig,axes=plt.subplots(2,2,figsize=(8.3,5.9),sharex=True,sharey=True)
    for ax,cat,name in zip(axes.flat,CATS,NAMES):
        ax.axvline(1,c='#858E94',lw=1)
        for off,cue,color,marker in [(-.13,'organic','#0E665E','o'),(.13,'no_added_sugar','#9B4C22','s')]:
            z=j[(j.category==cat)&(j.cue==cue)].set_index('cutoff').reindex(list('ABCD'))
            y=np.arange(4)+off
            ok=z.OR.notna()
            ax.errorbar(z.OR[ok],y[ok],xerr=[(z.OR-z.CI_low)[ok],(z.CI_high-z.OR)[ok]],fmt=marker,c=color,ms=5,lw=1.4,capsize=2)
        ax.set(xscale='log',xlim=(.023,4.4),ylim=(3.55,-.55),yticks=range(4),yticklabels=['B–E vs A','C–E vs A–B','D–E vs A–C','E vs A–D'],title=name)
        if cat=='yogurts':
            ax.text(.029,2.34,'Sugar tag: NE',fontsize=8)
            ax.text(.029,3.16,'Both cues: NE',fontsize=8)
        ax.set_xticks([.05,.1,.25,.5,1,2,4],labels=['.05','.1','.25','.5','1','2','4'])
        ax.grid(axis='x',alpha=.15)
    fig.legend([Line2D([],[],marker='o',color='#0E665E'),Line2D([],[],marker='s',color='#9B4C22')],['Organic','No added sugar'],loc='upper center',ncol=2,frameon=False)
    fig.supxlabel('Odds ratio for the less favorable grades (log scale)',fontsize=11)
    fig.tight_layout(rect=[0,.04,1,.93]);fig.savefig(out/'fig2.png',dpi=230);plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(8.3,3.8),sharex=True,sharey=True)
    for ax,cue,title in zip(axes,CUES,['Organic contrast','No-added-sugar contrast']):
        ax.axvline(0,c='#858E94',lw=1)
        for level,off,color,m in [(0,-.15,'#0E665E','o'),(1,.15,'#9B4C22','s')]:
            z=n.query("sample=='all' and model=='interacted' and nutrient=='sugar' and cue==@cue and other==@level").set_index('category').loc[CATS]
            ax.errorbar(z.estimate,np.arange(4)+off,xerr=[z.estimate-z.hc3_lo,z.hc3_hi-z.estimate],fmt=m,c=color,capsize=3)
        ax.set(title=title,yticks=range(4),yticklabels=NAMES,ylim=(3.5,-.5),xticks=[-15,-10,-5,0,5,10,15,20])
        ax.grid(axis='x',alpha=.15)
    fig.legend([Line2D([],[],marker='o',color='#0E665E'),Line2D([],[],marker='s',color='#9B4C22')],['Other tag absent from record','Other tag recorded'],loc='upper center',ncol=2,frameon=False)
    fig.supxlabel('Difference in total sugar (g per 100 g or 100 ml)',fontsize=11)
    fig.tight_layout(rect=[0,.055,1,.87]);fig.savefig(out/'fig3.png',dpi=230);plt.close(fig)

def main():
    parser=argparse.ArgumentParser()
    root = Path(__file__).resolve().parents[2]
    parser.add_argument('cohort',type=Path,nargs='?',default=root/'data/processed/primary_analysis_provisional.csv.gz')
    parser.add_argument('--output',type=Path,default=root/'results/final-analysis')
    args=parser.parse_args()
    out=prepare_output_directory(args.output)
    d=pd.read_csv(args.cohort,dtype={'code':str},low_memory=False)
    validate_cohort(d)
    interaction_tests(d, NUTRIENTS).to_csv(out/'interaction_tests.csv', index=False)
    yogurt_profile(d).to_csv(out/'yogurt_firth.csv', index=False)
    fits=cutoff_fits(d);fits.to_csv(out/'binary_cutoffs.csv',index=False)
    overall=nutrient_models(d,'all')
    mask=overall.model.eq('additive')
    overall.loc[mask,'bh_p']=false_discovery_control(overall.loc[mask,'hc3_p'])
    brand=nutrient_models(d,'brand')
    pd.concat([overall,brand]).to_csv(out/'nutrients.csv',index=False)
    flags={'0096619452811':.275,'3583787200018':.008,'4770140195404':.84}
    scenarios=[]
    for scenario in ['omit_flags','conditional_panel']:
        alt=d.copy()
        alt.loc[alt.code.eq('5425006843959'),'fiber_g_per_100g_or_ml']=np.nan
        for code,value in flags.items():
            alt.loc[alt.code.eq(code),'sodium_g_per_100g_or_ml']=value if scenario=='conditional_panel' else np.nan
        z=nutrient_models(alt,'all',scenario)
        scenarios.append(z[z.nutrient.isin(['sodium','fiber'])])
    pd.concat(scenarios).to_csv(out/'flag_sensitivity.csv',index=False)
    grade=pd.concat([d.groupby(['category',cue,'nutriscore_grade']).size().rename('count').reset_index().rename(columns={cue:'tagged'}).assign(cue=cue) for cue in CUES],ignore_index=True)
    grade.to_csv(out/'grade_counts.csv',index=False)
    joint=pd.read_csv(root/'data/partial_po/tables/cutoff_cue_associations.csv')
    figures(d,overall,joint,out)
    inputs = [args.cohort, root/'data/partial_po/tables/cutoff_cue_associations.csv']
    manifest = {
        'created_utc': datetime.now(timezone.utc).isoformat(),
        'python': sys.version.split()[0],
        'packages': {name: importlib.metadata.version(name) for name in ['numpy','pandas','scipy','matplotlib']},
        'inputs': {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs},
        'figure_2': 'Rendered from archived joint estimates; not refitted by this script',
    }
    (out/'run_manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')

if __name__=='__main__':
    main()
