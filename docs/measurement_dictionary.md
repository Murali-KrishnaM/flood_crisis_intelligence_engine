# Measurement dictionary

Checked 17 December 2026 for the Phase I files at `03515bd` with the P0-B quality policy. The [external source register](p0c/sources.json) identifies the reviewed bytes. R1 and R2 were captured on 16 December. The [P0-B record](p0b-quality.json) and [independent arithmetic check](p0c/measurements.json) identify local inputs. All physical units in analytical use remain **unknown**. No conversion or replacement was applied.

## Source fields and allowed use

| ID | Source field and representation | Physical unit or interval accepted by CIE | Evidence assessment and restriction |
|---|---|---|---|
| M01 | RTFF ARG `dailyrainfall` → `source_daily_rainfall_raw` and eligible daily `rainfall_value` | Unknown | **Partially supported**. R2 binds the historical daily field to a rainfall column. Current site labels suggest millimetres, with no unit attached to this historical column. Use finite, nonnegative source values only. |
| M02 | ARG `h09_30` … `h23_30`, `h00_30` … `h08_30` → `source_hour_label`, `rainfall_raw` | Unknown | **Partially supported**. Twenty-four slots are present. The display does not establish amount versus rate, timezone or exact slot bounds. Keep raw values and analytical exclusions. |
| M03 | ARG `date_val` and `source_hour_index` | Daily accumulation start, end and timezone unknown | **Contradicted** for a one-to-one header-to-slot chronology in R2. Keep date labels and field order. No slot-based daily reconstruction. |
| M04 | Historical Chennai CSV `Rainfall`, keyed by `District`, `Station` and `Date` | Unknown | **Unverified**. These four headers contain no physical unit or time basis. Retain separate raw, audited and analytical views. Excluded from the model. |
| M05 | RTFF reservoir `waterlevel` | Unknown | **Partially supported**. R2 displays the unscaled branch under m. Gauge zero, vertical datum and the historical unit contract remain unresolved. |
| M06 | Reservoir `storage` | Unknown | **Partially supported**. R2 labels its unscaled branch mcm. No independent field contract establishes the archive's volume scale. |
| M07 | Reservoir `inflow_total` | Unknown | **Partially supported**. R2 labels the unscaled branch cusec. Flow basis, averaging period and archive definition remain open. |
| M08 | Reservoir `outflow_total` | Unknown | **Partially supported**. Same display mapping and unresolved semantics as M07. No discharge or volume inference. |
| M09 | Reservoir `date` and `time` → `observation_date` and `observation_time` | Source calendar and wall clock only | **Supported** for ordering 8,913 retained observations. Timezone, availability time and revision order are **Unverified**. Preserve disputed versions and the cutoff rules. |
| M10 | Reservoir reference datum | Unknown | **Unverified**. No tank-specific benchmark or gauge-to-datum relation was established. The isolated commented MSL label in R2 at line 31999 cannot supply that relation. |
| M11 | Negative rainfall values | Meaning unknown | **Supported** for occurrence, **Unverified** for cause. P0-B traced 69 raw slots, 62 consolidated slots and one negative daily value. Exclude negatives without replacing them by zero. |
| M12 | Derived daily mean, lags, sums and stress cutoffs | Same unverified source scale as M01 | **Supported** for arithmetic only. The internal rainy-day cutoff 2.5 and training quantiles have no verified physical or regulatory interpretation. |
| M13 | Model scores, classification, persistence | Probability in [0, 1], binary decision and consecutive observation count | **Supported** as computational outputs. Calibration and trigger performance are evaluated separately. No flood probability is produced. |

## What the public displays establish

The [Chennai Flood Monitor dashboard](https://chennaifloodmonitor.tn.gov.in/HomePage/Dashboard) is first-party display evidence. References below count lines from one in the R2 capture. No site scripts are executed by CIE.

- **M01–M03.** The ARG history call at line 10148 matches the collector endpoint. Lines 10175–10190 start the previous-day headers at 09:30 and end the present-day headers at 08:30. Lines 10202–10212 iterate the response fields from 10 through 23, then 00 through 09. The printed header order is offset from the actual value order. The nearby `mm` at line 10245 is a PDF page unit. Live rainfall labels at 6739–6777 concern another view.
- **M05–M08.** History handlers start at lines 22049, 24132, 26224, 28464 and 30697 for Po001, TNCH-07-T0726, RD001, Cho001 and TK-001. Check the toggle strings, table headers and unscaled values at 22055–22115, 24182–24185, 26275–26278, 28513–28516 and 30746–30749. The website scales different fields in different branches. This is evidence of presentation intent only. The collector and archived files carry no corresponding versioned measurement declaration.
- **M09–M11.** See the [record-level findings](data_quality.md) for the disputed instants, 7 April 2023 Cholavaram reading and 7 February 2023 NIOT record. A scale label cannot resolve an anomalous observation.

The [project background](https://chennaifloodmonitor.tn.gov.in/Master/AboutUs) describes acquisition equipment. The [IMD Chennai report](https://mausam.imd.gov.in/imd_latest/contents/Todaysweather_mc.php?id=26) identifies its own 08:30 IST report and rainfall column. These two references were checked on 17 December 2026 for context. Neither supplies the historical RTFF field contract or links the independent CSV to that report. Redistribution rights have not been established.

## Arithmetic consistency check

**M14 · Supported.** `scripts/measurement_audit.py` verifies the two P0-B table hashes, joins on source file and zero-based record index and requires exactly one of each 24 expected slot labels. Of 5,244 retained station-days, 3,629 have a usable daily measurement and all 24 eligible slots. The other 1,615 are excluded from this comparison only. Within an absolute tolerance of 0.000001 source units, 3,409 agree and 220 differ. The tolerance guards numerical roundoff and does not describe instrument accuracy.

| Station | Differences |
|---|---:|
| CHN13Z178WG | 66 |
| ARG_NIOT_Pallikaranai | 53 |
| Anna_University | 52 |
| CHN_TARAMANI | 49 |

`arithmetic_differences.csv` contains the source pointers and signed daily value minus slot sum. The counts reconcile independently with `arg_days.csv` on the same complete records. Agreement cannot establish the unit, time base or a correction. The [reproduction instructions](reproducibility.md) keep these outputs separate.

**BLOCKED** until the responsible provider supplies versioned historical field definitions, accumulation endpoints and timezone, negative-value semantics, gauge benchmarks and authenticated corrections. The same requirement applies separately to the historical CSV. Continue displaying source units without conversion.
