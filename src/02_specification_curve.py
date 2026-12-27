"""Specification curve analysis of year-to-year change in PM2.5 ISPU, Jan-Nov 2023/2024/2025. All results are EXPLORATORY.
Usage: python src/02_specification_curve.py 0.75   (primary coverage threshold; 0.50 = sensitivity)
Method: Simonsohn, Simmons & Nelson (2020), with block permutation of year labels."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; RES=ROOT/"results"
import pandas as pd, numpy as np, itertools, json
from sklearn.impute import KNNImputer
rng=np.random.default_rng(1)
X=pd.read_csv(ROOT/'data/ispu_pm25_station_daily_2022-12_2025-11.csv',parse_dates=['date']).set_index('date'); X.columns=[int(c) for c in X.columns]
F=pd.read_csv(RES/'qc_flags.csv',parse_dates=['date']).set_index('date'); F.columns=[int(c) for c in F.columns]
LR=pd.read_csv(RES/'qc_logratio.csv',parse_dates=['date']).set_index('date'); LR.columns=[int(c) for c in LR.columns]
dom=X.index.day>=29
mm=LR[3][dom].groupby(X.index[dom].to_period('M')).median(); bad=set(mm[mm<-0.35].index)
J=pd.Series(dom & X.index.to_period('M').isin(bad),index=X.index)
C=pd.Series((X.index>='2024-11-22')&(X.index<='2025-04-15'),index=X.index)
A=F&False; A.loc['2024-12-01':'2024-12-31',[1,3]]=True
B=F&~A
def qc(a,b,j,c):
    Q=X.copy()
    if a: Q[A]=np.nan
    if b: Q[B]=np.nan
    if j: Q.loc[J,3]=np.nan
    if c: Q.loc[C,4]=np.nan
    return Q
# ---------- imputation validation by artificial masking (on fully QC'd data) ----------
Q0=qc(1,1,1,1)
def imp_ratio(Q):
    R=Q.copy()
    for s in Q.columns:
        oth=Q.drop(columns=s).mean(axis=1); rat=(Q[s]/oth).groupby(Q.index.month).median()
        R[s]=Q[s].fillna(oth*Q.index.month.map(rat).values)
    return R
def imp_knn(Q):
    Z=Q.copy(); Z['doy_s']=np.sin(2*np.pi*Z.index.dayofyear/365.25)*50; Z['doy_c']=np.cos(2*np.pi*Z.index.dayofyear/365.25)*50
    out=KNNImputer(n_neighbors=5).fit_transform(Z.values)
    return pd.DataFrame(out[:,:Q.shape[1]],index=Q.index,columns=Q.columns)
def imp_clim(Q):
    R=Q.copy()
    for s in Q.columns: R[s]=Q[s].fillna(Q[s].groupby(Q.index.month).transform('mean'))
    return R
val={}
for scen in ['random10','block7']:
    res={k:[] for k in ['clim','ratio','knn']}
    for rep in range(10):
        M=Q0.copy(); obs=Q0.notna()
        if scen=='random10':
            mask=obs & (rng.random(Q0.shape)<0.10)
        else:
            mask=pd.DataFrame(False,index=Q0.index,columns=Q0.columns)
            for s in Q0.columns:
                for st in rng.choice(len(Q0)-7,size=len(Q0)//70,replace=False): mask.iloc[st:st+7,mask.columns.get_loc(s)]=True
            mask&=obs
        M[mask]=np.nan
        for k,f in [('clim',imp_clim),('ratio',imp_ratio),('knn',imp_knn)]:
            P=f(M); m=mask.values; t=Q0.values[m]; p=P.values[m]   # only the artificially masked cells
            ok=np.isfinite(p)
            res[k].append((np.mean(np.abs(t[ok]-p[ok])),np.mean(p[ok]-t[ok]),np.mean((t[ok]>100)==(p[ok]>100)),ok.sum()/m.sum()))
    val[scen]={k:dict(MAE=round(float(np.mean([r[0] for r in v])),2),bias=round(float(np.mean([r[1] for r in v])),2),
                     cat_agree=round(float(np.mean([r[2] for r in v])),3),filled=round(float(np.mean([r[3] for r in v])),3)) for k,v in res.items()}
print('IMPUTATION VALIDATION',json.dumps(val))
# prespecified inclusion: MAE <= 0.8*clim MAE, |bias|<2, cat_agree>=0.90, in BOTH scenarios
passing=[k for k in ['ratio','knn'] if all(val[s][k]['MAE']<=0.8*val[s]['clim']['MAE'] and abs(val[s][k]['bias'])<2 and val[s][k]['cat_agree']>=0.90 for s in val)]
best=min(passing,key=lambda k:val['block7'][k]['MAE']) if passing else None
print('passing',passing,'used',best)
IMP={'ratio':imp_ratio,'knn':imp_knn}
# ---------- specifications ----------
SETS={'all5':[1,2,3,4,5],'drop5':[1,2,3,4],'drop1':[2,3,4,5],'drop2':[1,3,4,5],'drop3':[1,2,4,5],'drop4':[1,2,3,5]}
DAYRULE=['avail_noimp','complete_noimp']+([f'imp_{best}'] if best else [])
PAIRS=[('2023','2024'),('2024','2025')]
def yr(Q,y):
    Z=Q.loc[f'{y}-01-01':f'{y}-11-30']; Z=Z[~((Z.index.month==2)&(Z.index.day==29))]
    Z.index=Z.index.strftime('%m-%d'); return Z
cache={}
CAL=pd.Index(yr(X,'2023').index)   # 334 matched calendar days (Jan1-Nov30, no Feb29)
assert len(CAL)==334
def matched(qcv,dr,ss,y0,y1):
    key=(qcv,dr,tuple(ss))
    if key not in cache:
        Q=qc(*qcv)[ss]               # imputation uses only stations in the set -> excluded stations cannot leak in
        if dr.startswith('imp_'):
            P=IMP[best](Q); keep=pd.DataFrame(False,index=Q.index,columns=Q.columns)
            for c in Q.columns:   # impute only gaps <=7 days (the validated masking scenario)
                na=Q[c].isna(); g=(na!=na.shift()).cumsum(); L=na.groupby(g).transform('sum')
                keep[c]=na & (L<=7)
            Q=Q.where(~keep,P)
        cache[key]=Q
    Q=cache[key]
    a=yr(Q,y0)[ss]; b=yr(Q,y1)[ss]; a,b=a.align(b,join='inner')
    both=a.notna()&b.notna()            # station-day valid in both years -> consistent coverage
    k=both.sum(axis=1)
    need=len(ss) if dr!='avail_noimp' else len(ss)-1
    keep=k>=need
    return a[keep].where(both[keep]).values, b[keep].where(both[keep]).values, CAL.get_indexer(a.index[keep])
def ind(arr,kind):
    with np.errstate(all='ignore'):
        v=np.nanmean(arr,axis=1) if kind=='mean' else np.nanmax(arr,axis=1)
    return v
rows=[]; store={}
# Procedural redundancy removed a priori: rule A only touches Dec-2024 (outside Jan-Nov windows); rule J only touches DKI3,
# rule C only DKI4 -> irrelevant (identical procedure) when that station is excluded. No outcome-based de-duplication.
def qc_options(ss):
    return [(0,b,j,c) for b in (0,1) for j in ((0,1) if 3 in ss else (0,)) for c in ((0,1) if 4 in ss else (0,))]
for sn,ss in SETS.items():
  for qcv in qc_options(ss):
    for dr in DAYRULE:
      for y0,y1 in PAIRS:
        a,b,ix=matched(qcv,dr,ss,y0,y1); store[(qcv,dr,sn,y0)]=(a,b,ix)
        for kind in ['mean','max']:
          va,vb=ind(a,kind),ind(b,kind)
          rows.append(dict(qcA=qcv[0],qcB=qcv[1],qcJ=qcv[2],qcC=qcv[3],days=dr,stations=sn,pair=f'{y0}-{y1}',indicator=kind,
               n_days=len(va),level0=va.mean(),level1=vb.mean(),chg_pct=(vb.mean()/va.mean()-1)*100,
               unh0=(va>100).mean()*100,unh1=(vb>100).mean()*100,d_unh_pp=((vb>100).mean()-(va>100).mean())*100))
R=pd.DataFrame(rows)
R.to_csv(RES/'all_specs.csv',index=False)
import sys
MIN_FRAC=float(sys.argv[1]) if len(sys.argv)>1 else 0.75   # primary 0.75 (analogue of 75%/quarter completeness, 40 CFR 50 App.K/N); 0.50 = sensitivity
MIN_DAYS=int(np.ceil(MIN_FRAC*334)); TAG=f'{int(MIN_FRAC*100)}'
print('MIN_DAYS',MIN_DAYS,'excluded:',R[R.n_days<MIN_DAYS].groupby(['pair','stations']).size().to_dict())
R=R[R.n_days>=MIN_DAYS].reset_index(drop=True)
print('outcome-identical rows retained (procedurally distinct):',int(R.round(6).duplicated(subset=['pair','indicator','chg_pct','d_unh_pp']).sum()))
R.to_csv(RES/f'specs_min{TAG}.csv',index=False)
print('specs per pair/indicator:',R.groupby(['pair','indicator']).size().to_dict())
# ---------- joint inference (Simonsohn 2020) ----------
# One swap vector per iteration, defined on the 334-day calendar in contiguous blocks, applied to EVERY specification
# (preserves cross-specification dependence). Under H0 (no difference between the two years' processes on matched calendar
# days) the year labels of a calendar-day pair are exchangeable; swapping whole blocks preserves within-block autocorrelation.
# Exchangeability fails if dependence spans > block length -> block 7 d primary, 30 d sensitivity.
NPERM=1999
def joint(keys,kind,metric,block,seed=2026):
    r=np.random.default_rng(seed); nb=int(np.ceil(334/block))
    SW=np.zeros((NPERM+1,334),bool)
    SW[1:]=np.repeat(r.random((NPERM,nb))<0.5,block,axis=1)[:,:334]
    out=np.empty((NPERM+1,len(keys)))
    for j,key in enumerate(keys):
        a,b,ix=store[key]; sw=SW[:,ix][:,:,None]          # (iter, days, 1)
        A=np.where(sw,b[None],a[None]); B=np.where(sw,a[None],b[None])
        with np.errstate(all='ignore'):
            va=np.nanmean(A,axis=2) if kind=='mean' else np.nanmax(A,axis=2)
            vb=np.nanmean(B,axis=2) if kind=='mean' else np.nanmax(B,axis=2)
        out[:,j]=(vb.mean(1)/va.mean(1)-1)*100 if metric=='chg_pct' else ((vb>100).mean(1)-(va>100).mean(1))*100
    med=np.median(out,axis=1); dom=np.maximum((out>0).mean(1),(out<0).mean(1))
    p=lambda x:float((1+np.sum(x[1:]>=x[0]))/(1+NPERM))
    return dict(median=round(float(med[0]),2),p_median=round(p(np.abs(med)),4),p_dominant_share=round(p(dom),4))
summ={}
for pair in PAIRS:
  for kind in ['mean','max']:
    sub=R[(R.pair==f'{pair[0]}-{pair[1]}')&(R.indicator==kind)]
    keys=[((r.qcA,r.qcB,r.qcJ,r.qcC),r.days,r.stations,pair[0]) for r in sub.itertuples()]
    for metric in ['chg_pct','d_unh_pp']:
        v=sub[metric]; s=dict(n=len(v),min=round(v.min(),2),max=round(v.max(),2),share_pos=round((v>0).mean(),3),share_neg=round((v<0).mean(),3))
        s.update({f'b{bl}_'+k:v for bl in (7,30) for k,v in joint(keys,kind,metric,bl).items() if k!='median' or bl==7})
        top=max(s['share_pos'],s['share_neg']); s['category']='consistent (>=90%)' if top>=0.90 else ('decision-dependent (<75%)' if top<0.75 else 'inconclusive (75-90%)')
        summ[f'{pair[0]}-{pair[1]}|{kind}|{metric}']=s
for k,v in summ.items(): print(k,v)
# eta2 per decision
eta={}
for (pair,kind),sub in R.groupby(['pair','indicator']):
    for tgt in ['chg_pct','d_unh_pp']:
        tot=((sub[tgt]-sub[tgt].mean())**2).sum()
        eta[f'{pair}|{kind}|{tgt}']={f:round(float((sub.groupby(f).size()*(sub.groupby(f)[tgt].mean()-sub[tgt].mean())**2).sum()/tot),3) for f in ['qcB','qcJ','qcC','days','stations']}  # J/C partly nested in station set: descriptive only
for k,v in eta.items(): print('eta2',k,v)
# station ranking on common days (all 5 valid), 2024, by QC variant
rk={}
for qcv in itertools.product([0,1],repeat=4):
    Q=qc(*qcv).loc['2024-01-01':'2024-11-30']; Z=Q[Q.notna().all(axis=1)]
    rk[str(qcv)]=dict(n=len(Z),order=[int(s) for s in Z.mean().sort_values(ascending=False).index])
print('ranking 2024 common days', {k:v for k,v in list(rk.items())[:3]}, 'distinct orders',len({tuple(v['order']) for v in rk.values()}), 'top set',{v['order'][0] for v in rk.values()})
json.dump(dict(min_days=MIN_DAYS,specs=R.groupby(['pair','indicator']).size().to_dict().__repr__(),imputation_validation=val,imputation_used=best,summary=summ,eta2=eta,ranking2024=rk),open(RES/f'summary_min{TAG}.json','w'),indent=1,default=str)
