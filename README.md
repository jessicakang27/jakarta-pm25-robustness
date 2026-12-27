# Do Jakarta's PM2.5 trends depend on data-processing choices?

An independent, open-data project by Jessica Anastasya Kang.

**Main finding (exploratory):** the apparent 2023 to 2024 improvement in Jakarta's PM2.5 index rests on one station. Of 56 processing versions, 52 show fewer days above ISPU 100. The other four are the only ones that leave out Lubang Buaya (DKI4), and all four show an increase.

![Change in days above 100, by station left out](figures/figure1_station_choice.png)

Lubang Buaya also drifted against its neighbours through 2024, jumped back close to its earlier level in May 2025, then fell again. The cause is unverified: it could be the instrument or a real local change.

![Lubang Buaya relative to its neighbours](figures/figure2_dki4_drift.png)

## Run it

```
pip install -r requirements.txt
python src/01_qc_flags.py
python src/02_specification_curve.py 0.75
python src/02_specification_curve.py 0.50
python src/03_station_influence.py
python src/04_figures.py
```

The whole run takes about a minute. Seeds are fixed, so the numbers should repeat.

## The 2021 test (only after the plan is registered)

```
python src/test_core.py
python src/05_data_check_2021.py path/to/2021_file.csv
python src/06_confirmatory_2021.py path/to/2021_file.csv --registration https://osf.io/xxxxx
```

The first command checks that the shared code repeats the 2023-2025 results. The second prints counts only. The third runs the test and saves tables, a summary and a figure. No real 2021 value has been used so far.

## What is here

| Path | Content |
|---|---|
| `data/` | Daily PM2.5 ISPU, five stations, December 2022 to November 2025 |
| `src/` | The scripts above, and `spec_core.py` with the rules they share for 2021 |
| `results/specs_min75.csv` | Every version at the primary 75% coverage threshold (`specs_min50.csv`: sensitivity) |
| `results/summary_min75.json` | Medians, p-values, imputation tests and variance shares |
| `results/station_influence.csv` | Change per station, and the network mean without DKI4 |
| `docs/preregistration_draft.md` | Plan for the confirmatory test on 2021 (not yet registered) |

Column names: `d_unh_pp` is the change in the share of days above 100 (percentage points), `chg_pct` is the change in mean ISPU (%), and `p7` / `p30` use 7-day and 30-day blocks.

## Data source

Dinas Lingkungan Hidup DKI Jakarta, through Satu Data Jakarta: "Data ISPU di Provinsi DKI Jakarta" for 2023 and for 2024-2025. The pages are labelled open data but show no licence text, so cite the source when you reuse the file.

The CSV here is already merged from the two downloads. Two edits were made before merging: values of zero or below were set to missing, and Kebon Jeruk (DKI5) for September 2025 was set to missing because the source had 31 values for 30 days. December 2023 is not published.

## Limits

- All 2023-2025 results are exploratory. The station-influence check was added after the disagreement was seen.
- Anomaly flags mark statistical patterns, not confirmed errors.
- ISPU is an index, not a concentration, and five stations do not represent the whole city.
- The analysis describes differences between years and makes no claim about policy effects.
