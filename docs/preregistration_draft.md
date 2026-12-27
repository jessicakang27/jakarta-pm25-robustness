# Preregistration draft: PM2.5 index in Jakarta, 2021 against 2024 and 2025

Status: DRAFT, not registered. Register on OSF, with the whole project folder attached, before opening any 2021 values.

## What is already known

- All station data from December 2022 to November 2025 have been analysed. Results are exploratory.
- For 2021, only the column structure and row count (1,825 rows) were checked. The first table row was visible when the web page loaded. No 2021 comparison has been computed.
- 2019, 2020 and 2022 are excluded because they list only the critical station per day.
- The test scripts were checked in two ways: they repeat the 2023-2025 results, and they run on a made-up 2021 file. No real 2021 value was used.

## Comparisons

2021 to 2024 and 2021 to 2025, on matched calendar days from 1 January to 30 November (29 February removed). Both are reported whatever the result.

## Data check before the test

`src/05_data_check_2021.py` prints counts only, never a PM2.5 value. It stops if there are unreadable dates or stations, duplicate station-days, dates outside 2021, or values that are not whole numbers. Text such as `---` and values of zero or below count as missing.

The test goes ahead only if at least four stations have 251 or more valid days (75% of 334). Otherwise no confirmatory claim is made.

## Specifications

`src/spec_core.py` holds the rules: six station sets, three anomaly flags (B, J, C) and three missing-day rules, giving 120 versions per comparison and indicator. The primary coverage threshold is 75% of matched days. 50% is a sensitivity check.

- **Rule B** flags 2021 days with the centre and spread estimated from 2022-2025. It is not re-tuned.
- **Rules J and C** describe dated episodes after 2021, so they flag nothing in 2021. They still apply to 2024 and 2025.
- **Imputation** is nearest-neighbour, for gaps of up to 7 days. It uses all available years, 2021 included.

## Hypotheses

Each is judged separately for each comparison, at the 75% threshold.

- **H1.** At least 90% of versions share a sign for the change in mean ISPU, for both indicators.
- **H2.** Sign agreement is lower for the change in days above 100 than for the change in mean ISPU, for at least one indicator.
- **H3.** The station set has the largest eta squared of the five choices for the change in days above 100, for both indicators.
- **H4 (added after the 2023-2024 result).** For the station-mean indicator, leaving out Lubang Buaya (DKI4) moves the median change in days above 100 further from the all-stations median than leaving out any other station.

H1 to H4 are descriptive rules with a yes or no outcome. H4 is "not testable" if any station set has no version that meets the coverage threshold.

## Inference

The absolute median across versions is tested against 1,999 joint block permutations of year labels, p = (1+k)/(1+N), alpha = 0.05, seed 2026. Blocks are 7 days (primary) and 30 days (sensitivity). If the two disagree about 0.05, the result is called descriptive.

There are eight tests (two comparisons, two indicators, two measures). All eight are reported, with no correction for multiple tests, and this is stated beside the results.

## Known weaknesses

- 2024 and 2025 values have been seen, so only the comparisons are new.
- 2021 includes COVID-19 restrictions.
- Station maintenance history is unknown.
