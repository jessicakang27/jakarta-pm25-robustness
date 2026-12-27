"""Shared functions for the 2021 confirmatory test. Same rules as 02_specification_curve.py; test_core.py checks that they agree."""
import re
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.impute import KNNImputer
ROOT = Path(__file__).resolve().parents[1]
DAYS, NPERM = 334, 1999
SETS = {'all5': [1, 2, 3, 4, 5], 'drop5': [1, 2, 3, 4], 'drop1': [2, 3, 4, 5], 'drop2': [1, 3, 4, 5], 'drop3': [1, 2, 4, 5], 'drop4': [1, 2, 3, 5]}
RULES = ['avail_noimp', 'complete_noimp', 'imp_knn']
FACTORS = ['qcB', 'qcJ', 'qcC', 'days', 'stations']

def read(path):
    d = pd.read_csv(path, parse_dates=['date']).set_index('date'); d.columns = [int(c) for c in d.columns]
    return d

def log_ratio(X):
    out = pd.DataFrame(index=X.index, columns=X.columns, dtype=float)
    for s in X.columns:
        o = X.drop(columns=s); out[s] = np.log(X[s] / o.median(axis=1).where(o.notna().sum(axis=1) >= 2))
    return out

def load_known():
    """Station data 2022-12..2025-11 with the flags already used in the exploratory analysis."""
    X = read(ROOT/'data/ispu_pm25_station_daily_2022-12_2025-11.csv')
    F, LR = read(ROOT/'results/qc_flags.csv').astype(bool), read(ROOT/'results/qc_logratio.csv')
    me = X.index.day >= 29; mm = LR[3][me].groupby(X.index[me].to_period('M')).median()
    J = pd.Series(me & X.index.to_period('M').isin(set(mm[mm < -0.35].index)), index=X.index)
    C = pd.Series((X.index >= '2024-11-22') & (X.index <= '2025-04-15'), index=X.index)
    B = F.copy(); B.loc['2024-12-01':'2024-12-31', [1, 3]] = False   # rule A month, outside the January-November window
    return X, B, J, C, LR

def load_2021(path):
    """Read the 2021 station file into a date x station table. Errors name columns only, never values."""
    path = Path(path); d = pd.read_excel(path) if path.suffix.lower() in ('.xlsx', '.xls') else pd.read_csv(path, sep=None, engine='python')
    key = {re.sub('[^a-z0-9]', '', str(c).lower()): c for c in d.columns}
    def pick(names, what):
        for n in names:
            if n in key: return key[n]
        raise SystemExit(f'No {what} column found. Columns in the file: {list(d.columns)}')
    pm = pick(['pm25', 'pmduakomalima', 'pm25ispu'], 'PM2.5'); st = pick(['stasiun', 'lokasispku', 'station', 'spku'], 'station'); tg = pick(['tanggal', 'date'], 'date')
    day = pd.to_numeric(d[tg], errors='coerce')
    if day.notna().all() and day.between(1, 31).all():      # day of month, with the month in a separate YYYYMM column
        per = d[pick(['periodedata', 'periode'], 'period (YYYYMM)')].astype(str).str.replace('[^0-9]', '', regex=True).str[:6]
        date = pd.to_datetime(per + day.astype(int).astype(str).str.zfill(2), format='%Y%m%d', errors='coerce')
    else:
        txt = d[tg].astype(str); iso = txt.str.match('[0-9]{4}-')
        date = pd.to_datetime(txt.str[:10], format='%Y-%m-%d', errors='coerce') if iso.all() else pd.to_datetime(txt, dayfirst=True, errors='coerce')
    s = pd.to_numeric(d[st].astype(str).str.extract(r'DKI\s*-?\s*([1-5])', flags=re.I)[0], errors='coerce')
    v = pd.to_numeric(d[pm], errors='coerce'); v = v.where(v > 0)
    info = dict(rows=len(d), bad_dates=int(date.isna().sum()), bad_stations=int(s.isna().sum()), outside_2021=int((date.dt.year != 2021).sum()),
                duplicates=int(pd.DataFrame(dict(a=date, b=s)).dropna().duplicated().sum()), not_whole=int((v.dropna() % 1 != 0).sum()))
    if any(info[k] for k in info if k != 'rows'): return None, info
    X = pd.DataFrame(dict(date=date, s=s.astype(int), v=v)).pivot(index='date', columns='s', values='v')
    X = X.reindex(index=pd.date_range('2021-01-01', '2021-12-31'), columns=[1, 2, 3, 4, 5]); X.index.name = 'date'
    return X, info

def valid_days(X21):
    return X21.loc['2021-01-01':'2021-11-30'].notna().sum()

def with_2021(X21, known):
    """Add 2021. Rule B uses the 2022-2025 centre and spread (not re-tuned); rules J and C name dated episodes after 2021, so they flag nothing in 2021."""
    X, B, J, C, LR = known
    med = LR.median(); mad = 1.4826*(LR - med).abs().median()
    B21 = (((log_ratio(X21) - med)/mad).abs() > 4).fillna(False)
    off = pd.Series(False, index=X21.index)
    return pd.concat([X21, X]), pd.concat([B21, B]).astype(bool), pd.concat([off, J]).astype(bool), pd.concat([off, C]).astype(bool)

def impute(Q):
    Z = Q.copy(); a = 2*np.pi*Z.index.dayofyear/365.25; Z['s'] = np.sin(a)*50; Z['c'] = np.cos(a)*50
    P = pd.DataFrame(KNNImputer(n_neighbors=5).fit_transform(Z.values)[:, :Q.shape[1]], index=Q.index, columns=Q.columns)
    short = pd.DataFrame(False, index=Q.index, columns=Q.columns)
    for c in Q.columns:
        na = Q[c].isna(); short[c] = na & (na.groupby((na != na.shift()).cumsum()).transform('sum') <= 7)
    return Q.where(~short, P)

def run(X, B, J, C, pairs, min_frac=0.75, blocks=(7, 30)):
    def year(Q, y):
        Z = Q.loc[f'{y}-01-01':f'{y}-11-30']; Z = Z[~((Z.index.month == 2) & (Z.index.day == 29))]
        return Z.set_axis(Z.index.strftime('%m-%d'))
    cal = pd.Index(pd.date_range('2023-01-01', '2023-11-30').strftime('%m-%d')); assert len(cal) == DAYS
    rows, store = [], {}
    for sn, ss in SETS.items():
        for b in (0, 1):
            for j in ((0, 1) if 3 in ss else (0,)):
                for c in ((0, 1) if 4 in ss else (0,)):
                    Q = X.copy()
                    if b: Q = Q.mask(B)
                    if j: Q.loc[J, 3] = np.nan
                    if c: Q.loc[C, 4] = np.nan
                    for rule in RULES:
                        Z = impute(Q[ss]) if rule == 'imp_knn' else Q[ss]
                        for y0, y1 in pairs:
                            p, q = year(Z, y0).align(year(Z, y1), join='inner'); ok = p.notna() & q.notna()
                            keep = ok.sum(axis=1) >= len(ss) - (rule == 'avail_noimp')
                            if keep.sum() < np.ceil(min_frac*DAYS): continue
                            u, v = p[keep].where(ok[keep]).values, q[keep].where(ok[keep]).values
                            for kind, f in [('mean', np.nanmean), ('max', np.nanmax)]:
                                m0, m1 = f(u, axis=1), f(v, axis=1)
                                store[len(rows)] = (u, v, cal.get_indexer(p.index[keep]))
                                rows.append(dict(qcB=b, qcJ=j, qcC=c, days=rule, stations=sn, pair=f'{y0}-{y1}', indicator=kind, n_days=len(m0),
                                                 chg_pct=(m1.mean()/m0.mean()-1)*100, d_unh_pp=((m1 > 100).mean()-(m0 > 100).mean())*100))
    R = pd.DataFrame(rows, columns=FACTORS + ['pair', 'indicator', 'n_days', 'chg_pct', 'd_unh_pp']); out = {}
    for (pair, kind), sub in R.groupby(['pair', 'indicator']):
        f = np.nanmean if kind == 'mean' else np.nanmax
        for metric in ['chg_pct', 'd_unh_pp']:
            v = sub[metric]; s = dict(n=len(v), median=float(v.median()), min=float(v.min()), max=float(v.max()), share_pos=float((v > 0).mean()), share_neg=float((v < 0).mean()))
            s['share'] = max(s['share_pos'], s['share_neg'])
            for block in blocks:
                r = np.random.default_rng(2026); SW = np.zeros((NPERM+1, DAYS), bool)
                SW[1:] = np.repeat(r.random((NPERM, int(np.ceil(DAYS/block)))) < 0.5, block, axis=1)[:, :DAYS]
                est = np.empty((NPERM+1, len(sub)))
                for k, i in enumerate(sub.index):
                    u, w, ix = store[i]; g, h = f(u, axis=1), f(w, axis=1); sw = SW[:, ix]
                    g, h = np.where(sw, h, g), np.where(sw, g, h)
                    est[:, k] = (h.mean(1)/g.mean(1)-1)*100 if metric == 'chg_pct' else ((h > 100).mean(1)-(g > 100).mean(1))*100
                med = np.abs(np.median(est, axis=1)); s[f'p{block}'] = float((1+(med[1:] >= med[0]).sum())/(1+NPERM))
            tot = ((v-v.mean())**2).sum()
            s['eta2'] = {c: float((sub.groupby(c).size()*(sub.groupby(c)[metric].mean()-v.mean())**2).sum()/tot) if tot > 0 else None for c in FACTORS}
            s['set_medians'] = {k: float(x) for k, x in sub.groupby('stations')[metric].median().items()}
            out[f'{pair}|{kind}|{metric}'] = s
    return R, out

def hypotheses(out, pair):
    g = lambda kind, m: out.get(f'{pair}|{kind}|{m}')
    if any(g(k, m) is None for k in ('mean', 'max') for m in ('chg_pct', 'd_unh_pp')): return {h: 'not testable' for h in ('H1', 'H2', 'H3', 'H4')}
    yn = lambda x: 'supported' if x else 'not supported'
    H = dict(H1=yn(all(g(k, 'chg_pct')['share'] >= 0.90 for k in ('mean', 'max'))),
             H2=yn(any(g(k, 'd_unh_pp')['share'] < g(k, 'chg_pct')['share'] for k in ('mean', 'max'))))
    eta = [g(k, 'd_unh_pp')['eta2'] for k in ('mean', 'max')]
    H['H3'] = 'not testable' if any(None in e.values() for e in eta) else yn(all(e['stations'] > max(x for c, x in e.items() if c != 'stations') for e in eta))
    m = g('mean', 'd_unh_pp')['set_medians']; 
    if set(m) != set(SETS): H['H4'] = 'not testable'
    else:
        shift = {k: abs(m[k]-m['all5']) for k in m if k != 'all5'}; H['H4'] = yn(shift['drop4'] > max(x for k, x in shift.items() if k != 'drop4'))
    return H
