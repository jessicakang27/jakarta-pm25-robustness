"""Which station drives the change? Per-station change on matched calendar days, plus the station-mean with and without DKI4.
Added after the specification curve showed that every dissenting 2023->2024 specification leaves out DKI4 (post hoc, EXPLORATORY).
p: block permutation of year labels, (1+k)/(1+N). 95% interval: circular block bootstrap of calendar days."""
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]; N = 1999
X = pd.read_csv(ROOT/'data/ispu_pm25_station_daily_2022-12_2025-11.csv', parse_dates=['date']).set_index('date')
X.columns = [int(c) for c in X.columns]

def year(y):
    Z = X.loc[f'{y}-01-01':f'{y}-11-30']; Z = Z[~((Z.index.month == 2) & (Z.index.day == 29))]
    return Z.set_axis(Z.index.strftime('%m-%d'))
def change(a, b):
    return np.array([(b.mean()/a.mean()-1)*100, ((b > 100).mean()-(a > 100).mean())*100])

rows = []
for y0, y1 in [(2023, 2024), (2024, 2025)]:
    P, Q = year(y0), year(y1)
    series = {f'DKI{s}': (P[s].values, Q[s].values) for s in X}
    # A day counts when all stations of the set are valid in both years; one may be missing in the set that has DKI5 (no data before Sep 2023)
    for name, ss, miss in [('Mean of DKI1-4', [1, 2, 3, 4], 0), ('Mean without DKI4', [1, 2, 3, 5], 1)]:
        ok = P[ss].notna() & Q[ss].notna(); k = ok.sum(axis=1) >= len(ss) - miss
        series[name] = tuple(Z[ss].where(ok).mean(axis=1).where(k).values for Z in (P, Q))
    for name, (a, b) in series.items():
        ok = np.isfinite(a) & np.isfinite(b); d = change(a[ok], b[ok])
        out = dict(pair=f'{y0}-{y1}', series=name, n_days=int(ok.sum()), chg_pct=d[0], d_unh_pp=d[1],
                   unh0=(a[ok] > 100).mean()*100, unh1=(b[ok] > 100).mean()*100)
        for block in (7, 30):
            r = np.random.default_rng(2026); nb = int(np.ceil(334/block)); hits = np.zeros(2); boot = []
            for _ in range(N):
                sw = np.repeat(r.random(nb) < .5, block)[:334]
                hits += np.abs(change(np.where(sw, b, a)[ok], np.where(sw, a, b)[ok])) >= np.abs(d) - 1e-12
                ix = ((r.integers(0, 334, nb)[:, None] + np.arange(block)) % 334).ravel()[:334]; ix = ix[ok[ix]]
                if len(ix): boot.append(change(a[ix], b[ix]))
            lo, hi = np.percentile(boot, [2.5, 97.5], axis=0)
            for j, m in enumerate(['chg', 'unh']):
                out[f'p{block}_{m}'] = (1+hits[j])/(1+N); out[f'lo{block}_{m}'] = lo[j]; out[f'hi{block}_{m}'] = hi[j]
        rows.append(out)
S = pd.DataFrame(rows).round(4); S.to_csv(ROOT/'results/station_influence.csv', index=False)
print(S[['pair', 'series', 'n_days', 'chg_pct', 'lo7_chg', 'hi7_chg', 'p7_chg', 'p30_chg', 'unh0', 'unh1', 'd_unh_pp', 'lo7_unh', 'hi7_unh', 'p7_unh', 'p30_unh']].round(3).to_string())

# DKI4 relative to DKI1-3: monthly median ratio
r = X.div(X[[1, 2, 3]].mean(axis=1), axis=0).groupby(X.index.to_period('M')).median()
r.index.name = 'month'; r.columns = [f'DKI{c}' for c in r]; r.round(3).to_csv(ROOT/'results/monthly_ratio_to_DKI1-3.csv')
