"""Flag suspected anomalies in daily station PM2.5 ISPU. Flags mark statistical patterns, not confirmed errors; no value is deleted."""
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]
X = pd.read_csv(ROOT/'data/ispu_pm25_station_daily_2022-12_2025-11.csv', parse_dates=['date']).set_index('date')
X.columns = [int(c) for c in X.columns]
flags = pd.DataFrame(False, index=X.index, columns=X.columns)

# Rule A: two stations report identical values for 20 or more consecutive days
for s1 in X.columns:
    for s2 in X.columns:
        if s2 <= s1: continue
        eq = (X[s1] == X[s2]) & X[s1].notna()
        run = eq.groupby((~eq).cumsum()).cumsum()
        for m in sorted(set(run[run >= 20].index.to_period('M'))):
            flags.loc[X.index.to_period('M') == m, [s1, s2]] = True
            print(f'Rule A: DKI{s1} = DKI{s2} in {m}')

# Rule B: robust z-score of the log ratio to the other stations' median, beyond +/-4
lr = pd.DataFrame(index=X.index, columns=X.columns, dtype=float)
for s in X.columns:
    others = X.drop(columns=s)
    med = others.median(axis=1).where(others.notna().sum(axis=1) >= 2)
    lr[s] = np.log(X[s] / med)
z = (lr - lr.median()) / (1.4826 * (lr - lr.median()).abs().median())
flags |= (z.abs() > 4).fillna(False)
print('flagged station-days:', flags.sum().to_dict())

flags.to_csv(ROOT/'results/qc_flags.csv'); lr.to_csv(ROOT/'results/qc_logratio.csv')
# Rule J (DKI3, days 29-31) and rule C (DKI4 level shift) are applied in 02_specification_curve.py.
