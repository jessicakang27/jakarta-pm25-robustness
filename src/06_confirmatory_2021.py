"""Confirmatory test on 2021. Run once, AFTER the plan is registered on OSF.
Usage: python src/06_confirmatory_2021.py path/to/2021_file.csv --registration https://osf.io/xxxxx"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
import argparse, hashlib, json
from datetime import datetime, timezone
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, numpy as np
from spec_core import ROOT, SETS, hypotheses, load_2021, load_known, run, valid_days, with_2021
a = argparse.ArgumentParser(); a.add_argument('file'); a.add_argument('--registration', required=True, help='link to the OSF registration'); a = a.parse_args()
X21, info = load_2021(a.file)
if X21 is None or (valid_days(X21) >= 251).sum() < 4: raise SystemExit('The data check does not pass. Run 05_data_check_2021.py.')
data = with_2021(X21, load_known()); pairs = [(2021, 2024), (2021, 2025)]
report = dict(registration=a.registration, run_at=datetime.now(timezone.utc).isoformat(timespec='seconds'), file_sha256=hashlib.sha256(open(a.file, 'rb').read()).hexdigest(), valid_days={f'DKI{k}': int(v) for k, v in valid_days(X21).items()})
for frac, tag in [(0.75, 'primary'), (0.50, 'sensitivity')]:
    R, out = run(*data, pairs, frac); R.to_csv(ROOT/f'results/confirmatory_2021_{tag}.csv', index=False)
    report[tag] = dict(hypotheses={f'{x}-{y}': hypotheses(out, f'{x}-{y}') for x, y in pairs}, summary=out)
    if tag == 'primary': main, S = R, out
json.dump(report, open(ROOT/'results/confirmatory_2021_summary.json', 'w'), indent=1)
for x, y in pairs:
    print(f'\n{x} to {y}:', report['primary']['hypotheses'][f'{x}-{y}'])
    for k, s in S.items():
        if k.startswith(f'{x}-{y}'):
            verdict = 'descriptive only (7- and 30-day blocks disagree)' if (s['p7'] < .05) != (s['p30'] < .05) else ('distinguishable from no change' if s['p7'] < .05 else 'not distinguishable from no change')
            print(f"  {k.split('|', 1)[1]}: n={s['n']}, median {s['median']:+.2f}, {s['share']:.0%} same sign, p7={s['p7']:.4f}, p30={s['p30']:.4f} -> {verdict}")
names = dict(all5='All five stations', drop1='Without DKI1', drop2='Without DKI2', drop3='Without DKI3', drop4='Without DKI4', drop5='Without DKI5')
order = ['all5', 'drop1', 'drop2', 'drop3', 'drop4', 'drop5']; fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.5), sharey=True)
for ax, (x, y) in zip(axes, pairs):
    for i, sn in enumerate(order):
        for kind, mk, off in [('mean', 'o', -.17), ('max', '^', .17)]:
            v = np.sort(main[(main.pair == f'{x}-{y}') & (main.stations == sn) & (main.indicator == kind)].d_unh_pp.values)
            ax.scatter(v, i+off+np.linspace(-.1, .1, len(v)), s=14, marker=mk, lw=.8, color='#C2410C' if sn == 'drop4' else '#3B6EA5', facecolor='white' if kind == 'max' else None, label={'mean': 'Mean of stations', 'max': 'Highest station'}[kind] if i == 0 else None)
    ax.axvline(0, color='black', lw=.8); ax.set_title(f'{x} to {y}', loc='left'); ax.set_xlabel('Change in days above ISPU 100\n(percentage points)')
axes[0].set_yticks(range(6), [names[k] for k in order]); axes[0].set_ylim(5.5, -.5); fig.tight_layout(rect=(0, .07, 1, 1))
fig.legend(*axes[0].get_legend_handles_labels(), loc='lower center', ncols=2, frameon=False); fig.savefig(ROOT/'figures/figure3_confirmatory_2021.png', dpi=300)
print('\nSaved: results/confirmatory_2021_*.csv, results/confirmatory_2021_summary.json, figures/figure3_confirmatory_2021.png')
