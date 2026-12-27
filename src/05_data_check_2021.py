"""Blind check of the 2021 file: counts only, no PM2.5 value is shown.
Usage: python src/05_data_check_2021.py path/to/2021_file.csv"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
import sys
from spec_core import load_2021, valid_days
if len(sys.argv) != 2: raise SystemExit(__doc__)
X, info = load_2021(sys.argv[1]); print('File check:', info)
if X is None: raise SystemExit('STOP: the file has a problem listed above. Do not open it to look; fix the reading step first.')
n = valid_days(X); print('Days with a PM2.5 value, 1 January to 30 November 2021 (334 days):')
for s, k in n.items(): print(f'  DKI{s}: {k} ({k/334:.0%})')
print('GATE PASSED: run 06_confirmatory_2021.py' if (n >= 251).sum() >= 4 else 'GATE FAILED: fewer than 4 stations have 251 or more days. No confirmatory claim.')
