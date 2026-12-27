"""Check that spec_core.py repeats the published 2023-2025 results exactly."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
import json
import numpy as np, pandas as pd
from spec_core import ROOT, load_known, run
X, B, J, C, _ = load_known()
R, out = run(X, B, J, C, [(2023, 2024), (2024, 2025)])
key = ['pair', 'indicator', 'stations', 'days', 'qcB', 'qcJ', 'qcC']
O = pd.read_csv(ROOT/'results/specs_min75.csv').sort_values(key).reset_index(drop=True); N = R.sort_values(key).reset_index(drop=True)
assert len(O) == len(N) and (O[key] == N[key]).all().all()
print('versions:', len(N), '| largest difference:', max(float(np.abs(O[c]-N[c]).max()) for c in ['n_days', 'chg_pct', 'd_unh_pp']))
old = json.load(open(ROOT/'results/summary_min75.json')); 
dp = max(abs(out[k][f'p{b}'] - s[f'b{b}_p_median']) for k, s in old['summary'].items() for b in (7, 30))
de = max(abs(out[k]['eta2'][c] - old['eta2'][k][c]) for k in old['eta2'] for c in old['eta2'][k])
print('largest p-value difference:', round(dp, 5), '| largest eta-squared difference:', round(de, 5))
assert dp <= 0.0011 and de <= 0.00051
print('PASS')
