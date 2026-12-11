# Airscape Indonesia: Air Quality & Public Health Analytics Dashboard

A decision-ready Google Looker Studio dashboard and Python analytics pipeline built for the **Gelar Rasa 2026 Data Analytics Competition** (*"From Roots to Clarity, Revealing Meaningful Insight Through Data"*). The project evaluates ambient air quality across Indonesia—from raw sensor telemetry and regulatory compliance to meteorological/spatial drivers, respiratory health outcomes, and monitoring network adequacy—helping stakeholders pinpoint where pollution concentrates, what drives it, who is most vulnerable, and where new monitoring stations should be prioritized.

Dashboard link: https://datastudio.google.com/u/0/reporting/07a8fa65-d71e-43cb-aa74-858d81bc3d9c
---

## 1. Introduction

Air quality management is not only about tracking average pollutant levels. It is about understanding **when** and **where** extreme exposure occurs, **what** structural or environmental factors drive it, **how** it translates into public health burdens after exposure, and **whether** existing monitoring infrastructure adequately covers high-risk populations.

This project integrates multi-station Air Quality Monitoring System (AQMS) telemetry, meteorological observations, spatial road-traffic metadata, and daily referral hospital records into an end-to-end **Python data auditing/preprocessing pipeline** and a **5-page interactive Google Looker Studio report** (`Airscape Indonesia Dashboard`). The result is a structured analytical story covering baseline compliance, critical temporal & haze episodes, pollutant drivers, vulnerable population health impacts, and strategic sensor network expansion.

---

## 2. Problem Statement

Guided by the competition case study and national environmental regulations, this project answers five core analytical questions:

1. **Spatial & Temporal Air Quality Baseline:** What is the condition of ambient air quality across Indonesian stations and islands, and how compliant is it with national standards (**PP No. 22 Tahun 2021**) and health indices (**Permen LHK No. 14 Tahun 2020** & **Permen LHK No. 27 Tahun 2021**)?
2. **Critical Pollution Windows & Haze Episodes:** When and where do the worst pollution spikes occur across hourly (diurnal), weekday-versus-weekend, and seasonal cycles—and how do forest/peatland haze episodes differ across urban, industrial, roadside, peatland-buffer, and clean-background sites?
3. **Environmental & Spatial Drivers:** How strongly do meteorology (temperature, humidity, wind speed), road proximity, traffic intensity, site typology, and co-pollutants ($\text{NO}_2$, $\text{CO}$, $\text{SO}_2$, $\text{O}_3$) relate to $\text{PM}_{2.5}$ variations?
4. **Public Health & Vulnerable Groups Impact:** How do rising $\text{PM}_{2.5}$ concentrations correlate with respiratory admissions (ISPA, asthma, COPD), cardiovascular disease, and mortality—including lag effects and susceptibility differences between toddlers (under-5) and the elderly (over-60)?
5. **Monitoring Network Adequacy:** How evenly distributed is the current 27-station AQMS network across Indonesia's 38 provinces, which stations suffer from operational reliability gaps, and which regions should be prioritized for new station deployment?

---

## 3. Skills Demonstrated

* **End-to-End Data Auditing & Cleaning (Python):** Automated detection and remediation of 124 data quality issues across 695,000+ raw records (`Pandas`, `NumPy`).
* **Statistical & Time-Series Modeling:** Non-parametric **Mann-Kendall** trend testing (`PyMannKendall`), **Spearman rank correlation**, **Mann-Whitney U** weekday/weekend testing, and dose-response / lag health evaluation (`SciPy`, `Statsmodels`).
* **Environmental Regulatory Mapping:** Operationalization of **PP No. 22 Tahun 2021** (24-hour $\text{PM}_{2.5}$ limit: $55\ \mu\text{g/m}^3$), **Permen LHK No. 14 Tahun 2020** (ISPU classification & 75% / 18-hour daily validity rule), and **Permen LHK No. 27 Tahun 2021** (annual IKU index).
* **Geospatial & Network Adequacy Analysis:** Geodesic nearest-neighbor distance computation, spatial redundancy clustering ($<20\text{ km}$), and sensor uptime auditing.
* **BI Dashboard Design (Google Looker Studio):** 5-page analytical storytelling (`1280 × 800 px`) featuring executive KPI scorecards, cascading cross-filters, geo bubble maps, heatmaps, scatter-bubble plots, and combo charts.
* **Policy Translation:** Converting statistical findings into actionable environmental, urban planning, and public health interventions.

---

## 4. Data Sourcing

The project utilizes the **Synthetic Metropolitan AQMS & Public Health Dataset** (Gelar Rasa 2026), covering **January 1, 2024 – October 14, 2026** (1,018 calendar days) across **33 raw CSV files** (>695,000 rows).

| Dataset Group / File | Content |
| :--- | :--- |
| **Air Quality Telemetry (`27 files`)** | `667,981` raw pollutant and weather observations from 27 AQMS stations across 21 provinces and 5 major islands (hourly resolution for 26 stations; 15-minute resolution for Palembang `PLB-01`). |
| **Daily Health Outcomes (`HLT-01_health_outcomes_daily.csv`)** | `27,491` daily records from 27 referral hospitals (`RSUD`), covering respiratory admissions (`resp`), under-5 & over-60 ISPA cases, emergency asthma, COPD, cardiovascular admissions (`cvd`), and all-cause mortality (`death`). |
| **Master Tables (`sites.csv`, `sensors.csv`, `hospitals.csv`)** | Station coordinates (`latitude_dd`, `longitude_dd`), site typology, distance to road (`m`), traffic intensity (`veh/h`), hospital class (`Tipe B` / `Tipe C`), and bed capacity. |
| **Metadata (`metadata_sensors.csv`, `metadata_dates.csv`)** | Instrument specifications, reporting units (`ug/m3` vs `ppm`), observation windows, and telemetry recording modes. |

Key measured variables include:
* **Pollutants & QC:** $\text{PM}_{2.5}$, $\text{PM}_{10}$, $\text{SO}_2$, $\text{NO}_2$, $\text{CO}$, $\text{O}_3$, and sensor `qc_flag`.
* **Meteorology & Morphology:** Air temperature (`temp_c`), relative humidity (`humidity_pct`), wind speed (`wind_speed_ms`), wind direction, `site_type`, and `distance_to_road_m`.
* **Public Health:** `resp_admissions_under5`, `resp_admissions_over60`, `asthma_emergency_cases`, `copd_admissions`, `resp`, `cvd`, `death`, and hospital bed capacity.

---

## 5. Data Transformation

Before connecting to Google Looker Studio, raw CSV files were audited and processed in Python without modifying original source files. A pre-cleaning audit uncovered **124 data quality issues**, resolved through six standardized preprocessing stages:

1. **Unit Harmonization:** Stations reporting gas concentrations in `ppm`—Banjarbaru (`BJB-01`), Medan (`MDN-01`), and Pesawaran (`PSW-01`)—were converted to standardized $\mu\text{g/m}^3$ so all 27 stations share comparable physical units.
2. **Sensor QC Flag Filtering:** Non-valid flags (`SUSPECT`, `INVALID`, `CALIBRATION`) were masked as missing (`NaN`). Notably, Muaro Jambi (`JMB-02`) was flagged with **99.5% invalid/error readings**.
3. **Sentinel & Physical Anomaly Remediation:** Sentinel values (`999.0`) and impossible negative concentrations were removed. At Merauke (`MER-01`), **749 Fahrenheit temperature anomalies** and **3,467 records where $\text{PM}_{2.5} > \text{PM}_{10}$** were systematically handled.
4. **Temporal Resolution Standardization (`PLB-01`):** Palembang's 15-minute telemetry was aggregated to hourly intervals requiring **$\ge 3$ out of 4 valid sub-hourly readings** per hour, producing **24,432 standardized hourly records**.
5. **Daily Aggregation & Completeness Rule:** Hourly data was aggregated to daily averages only when **$\ge 18$ valid hours per day (75% completeness rule)** were present, aligned with **Permen LHK No. 14 Tahun 2020**.
6. **Multi-Source Calendar Alignment:** A complete **1,018-day calendar** (Jan 1, 2024 – Oct 14, 2026) was constructed while preserving local timezones (`WIB`/`WITA`/`WIT`), joining daily AQMS metrics with paired referral hospital outcomes.

### Key Analytical Calculations & Regulatory Metrics
* **National Daily Standard Exceedance Rate:** Proportion of valid station-days with daily $\text{PM}_{2.5} > 55\ \mu\text{g/m}^3$ (**PP No. 22 Tahun 2021**).
* **ISPU Category Distribution:** Daily categorization across 6 available parameters (`PM2.5`, `PM10`, `SO2`, `CO`, `O3`, `NO2`) per **Permen LHK No. 14 Tahun 2020** (*Baik, Sedang, Tidak Sehat, Sangat Tidak Sehat, Berbahaya*).
* **Annual Air Quality Index (IKU):** Computed from annual mean $\text{SO}_2$ and $\text{NO}_2$ concentrations per **Permen LHK No. 27 Tahun 2021** to identify stations with *Kurang* (Poor) status.
* **Weekend Effect Ratio:** $\frac{\text{Mean PM}_{2.5\text{ (Weekend)}}}{\text{Mean PM}_{2.5\text{ (Weekday)}}} - 1$ to test anthropogenic traffic drops on Saturdays–Sundays.

---

## 6. Modeling & Analytical Architecture

The cleaned outputs were structured into analysis-ready fact and summary tables (`analytic_daily.csv`, `aqms_daily.csv`, `aqms_hourly_clean.csv`, `health_daily_clean.csv`, `station_master.csv`, plus pre-aggregated dashboard & EDA views) consolidated into a multi-sheet workbook (`Dataset_Dashboard_Gelar_Rasa_2026_Gabungan.xlsx`) for Google Looker Studio:

* **`station_master` & `station_hospital_map`:** Geographic coordinates, site classifications, road distance, traffic load, and 1-to-1 station-hospital linkages.
* **`aqms_daily` & `dashboard_bulan_stasiun`:** Daily & monthly pollutant time series, ISPU classifications, and national threshold exceedance flags.
* **`dashboard_iku_tahunan`:** Station- and island-level annual IKU scores based on $\text{SO}_2$ and $\text{NO}_2$.
* **`dashboard_profil_jam_site` & `dashboard_episode_asap`:** 24-hour diurnal profiles by site typology and multi-station haze episode logs.
* **`analytic_daily` & `health_daily_clean`:** Merged air-quality and daily referral hospital counts across disease categories and age brackets.
* **`t1_*` to `t5_*` EDA Summary Tables:** Statistical test outputs (Mann-Kendall trends, Spearman correlations, dose-response matrices, geodesic nearest-neighbor distances, and sensor uptime audits).

---

## 7. Analysis & Visualization

The Looker Studio report (`1280 × 800 px`) is organized into **five interactive pages** (`OVERVIEW`, `POLLUTION`, `IMPACT`, `VULNERABILITY`, `NETWORK`) equipped with cross-filtering and global filters (`Tahun`, `Pulau`, `Tipe Kawasan`, `Status Sensor`).

### Page 1 (`OVERVIEW`): Air Quality Baseline & Regulatory Compliance
<img width="962" height="596" alt="Page 1 Dashboard" src="https://github.com/user-attachments/assets/40d8d228-3c4e-4228-b132-159f70af85af" />

* **Visuals & Purpose:** Four executive KPI cards, ISPU category 100% stacked bar chart by island, monthly $\text{PM}_{2.5}$ trend line (Jan 2024 – Jul 2026), and horizontal bar rankings by island and AQMS station.
* **Key Insights:**
  * Overall mean $\text{PM}_{2.5}$ stands at **$41.34\ \mu\text{g/m}^3$**, with **$16.95\%$** of observation days categorized as Unhealthy or worse and **$17.10\%$** exceeding the **$55\ \mu\text{g/m}^3$** national daily standard. Three stations fall into the *Kurang* (Poor) annual IKU category.
  * **Kalimantan** records the highest island average (**$61.3\ \mu\text{g/m}^3$**, $25.9\%$ days exceeding standard), followed by **Jawa** (**$37.9\ \mu\text{g/m}^3$**) and **Sumatera** (**$37.5\ \mu\text{g/m}^3$**), while **Sulawesi** (**$24.0\ \mu\text{g/m}^3$**) and **Papua** (**$18.4\ \mu\text{g/m}^3$**) remain comparatively clean.
  * The top three most polluted stations are **`AQMS-BJB-01`** (**$102.1\ \mu\text{g/m}^3$**), **`AQMS-PLB-01`** (**$63.1\ \mu\text{g/m}^3$**), and **`AQMS-JKT-02`** (**$60.1\ \mu\text{g/m}^3$**), with mid-2026 monthly peaks reaching $\sim 140\ \mu\text{g/m}^3$.

### Page 2 (`POLLUTION`): Critical Temporal Patterns & Haze Episodes
<img width="962" height="593" alt="Page 2 Dashboard" src="https://github.com/user-attachments/assets/021d6766-6593-4df3-8021-9a0e25c7819a" />

* **Visuals & Purpose:** Critical-hour & extreme-peak KPI cards, `Island × Site Type` heatmap, 24-hour diurnal line chart by site typology, `Island × Month` calendar heatmap, and Aug–Oct dry-season haze escalation bar chart.
* **Key Insights:**
  * National peak pollution occurs at **07:00 WIB** (**$49.12\ \mu\text{g/m}^3$**, $+22.5\%$ above the daily mean), driven by morning commuter traffic and nocturnal thermal inversion across 5 of 6 site typologies.
  * **419 unique calendar days** ($41.2\%$ of the 1,018-day span; 1,192 station-days) experienced extreme haze episodes—100% concentrated in **Kalimantan (408 days)** and **Sumatera (179 days)**, with $85.1\%$ occurring in **August–October**. The highest single spike reached **$867.49\ \mu\text{g/m}^3$** on October 6, 2026 at **`AQMS-KTG-02` (Sampit)**.
  * Kalimantan surges to **$85.39\ \mu\text{g/m}^3$** in August and **$170.08\ \mu\text{g/m}^3$** in October, with dry-season haze station-days escalating year-over-year from **126 (2024)** to **361 (2025)** and **527 (2026)**.
  * **Weekend Effect is negligible ($+0.17\%$):** Weekend mean ($41.39\ \mu\text{g/m}^3$) vs. weekday mean ($41.32\ \mu\text{g/m}^3$) shows no significant drop, proving pollution is heavily sustained by continuous industrial emissions and smoldering peatland fires.

### Page 3 (`Drivers` / Pollutant Determinants): Spatial, Traffic & Meteorological Factors
<img width="962" height="594" alt="Page 3 Dashboard" src="https://github.com/user-attachments/assets/d16c0497-14c3-43e6-a3f1-1e5b3bceadec" />

* **Visuals & Purpose:** Ranked factor-correlation bar chart (`|r_s|` with significance coding), multivariate `Distance to Road × Traffic Intensity vs. PM2.5` bubble-scatter plot, `Site Type` Mean vs. Median bar/combo chart, and inter-pollutant correlation bar chart.
* **Key Insights:**
  * **Road proximity is the strongest spatial driver (`|r_s| = 0.60`, $r_s = -0.602, p = 0.0011$)**, followed by **traffic intensity (`|r_s| = 0.49`, $p = 0.011$)**. Stations within **$\le 40\text{ m}$** of major roads average **$48.1\ \mu\text{g/m}^3$** compared to **$32.6\ \mu\text{g/m}^3$** at $>40\text{ m}$ ($1.48\times$ higher).
  * **0 of 3 surface weather variables are statistically significant** across stations (wind speed $r_s = -0.31, p = 0.119$; temperature $r_s = +0.26, p = 0.192$; humidity $r_s = -0.04, p = 0.859$) due to Indonesia's relatively homogeneous tropical island climate.
  * **Peatland / Airport Buffer** sites record the highest mean (**$56.85\ \mu\text{g/m}^3$**) alongside a **$23.6\ \mu\text{g/m}^3$ gap** above their median ($33.3\ \mu\text{g/m}^3$), proving their annual average is skewed by severe seasonal haze rather than baseline levels.
  * $\text{PM}_{2.5}$ correlates moderately-to-strongly with combustion gases **$\text{NO}_2$ ($r_s = 0.511$)**, **$\text{CO}$ ($r_s = 0.452$)**, and **$\text{SO}_2$ ($r_s = 0.422$)**, while showing near-zero correlation with surface **$\text{O}_3$ ($r_s = 0.062$)** due to urban ozone titration ($\text{NO} + \text{O}_3 \rightarrow \text{NO}_2 + \text{O}_2$).

### Page 4 (`IMPACT` / `VULNERABILITY`): Public Health & Vulnerable Groups
<img width="963" height="592" alt="Page 4 Dashboard" src="https://github.com/user-attachments/assets/53c2287b-621b-49db-8918-eac55881d698" />

* **Visuals & Purpose:** Total deaths & ISPA KPI scorecards, geographic map of hospital respiratory case volume, Under-5 vs. Over-60 ISPA bar chart across $\text{PM}_{2.5}$ tiers, and multi-disease dose-response curve.
* **Key Insights:**
  * Across the 27 referral hospitals, **411,284 ISPA cases** (under-5 & over-60) and **54,630 deaths** were recorded ($\sim 7.5$ ISPA cases per death).
  * Daily ISPA admissions per hospital rise monotonically with $\text{PM}_{2.5}$: **toddlers (under-5)** jump **$4.4\times$** from **$3.2$** ($\text{PM}_{2.5} \le 15$) to **$6.3$** ($15–55$) and **$14.1$** ($>55\ \mu\text{g/m}^3$), while **elderly (over-60)** rise **$4.0\times$** from **$4.1$** to **$7.8$** and **$16.6$** cases/day.
  * Asthma, ISPA, and COPD cases climb up to **$\sim 5\times$ higher** at $\text{PM}_{2.5} \ge 100\ \mu\text{g/m}^3$ compared to the $0–10\ \mu\text{g/m}^3$ baseline, whereas cardiovascular admissions exhibit a gentler slope. *(Note: Findings represent observational facility-level associations rather than individual causal proof.)*

### Page 5 (`NETWORK`): Monitoring Network Adequacy & Expansion Roadmap
<img width="965" height="593" alt="Page 5 Dashboard" src="https://github.com/user-attachments/assets/b02169cd-cde8-466c-9ab3-d5009b526445" />

* **Visuals & Purpose:** National coverage & sparsity KPI cards, AQMS spatial coverage map, nearest-neighbor distance bar chart (with $50\text{ km}$ WMO benchmark line), expansion priority chart, and sensor operational reliability matrix (`% Valid Days` vs. `Mean Valid Hours/Day`).
* **Key Insights:**
  * The network covers only **55.3% of Indonesia's provinces** (21 of 38 provinces, leaving **17 blind-spot provinces**) with a mean nearest-neighbor distance of **266.62 km**—far exceeding the **$50\text{ km}$** WMO representativeness reference.
  * Severe geographic imbalance exists: **Merauke (`AQMS-MER-01`)** is isolated **1,318.7 km** from Sorong (with Medan at $425\text{ km}$, Makassar $378\text{ km}$, Palu $360\text{ km}$), whereas **4 redundant proximity clusters ($<20\text{ km}$)** are concentrated in Jabodetabek (e.g., Gambir–Kelapa Gading $10.7\text{ km}$, Cilincing–Gambir $16.7\text{ km}$).
  * Operational reliability lags outside Java: **Muaro Jambi (`JMB-02`)** logged **0% valid days** ($0.1\text{ hr/day}$) and **Merauke (`MER-01`)** only **0.2% valid days** ($4.8\text{ hr/day}$), compared to $>90\%$ uptime across most Javanese stations.

> **Interactive Dashboard:** Explore the live Google Looker Studio report here: [Airscape Indonesia Dashboard (Looker Studio)](https://datastudio.google.com/reporting/07a8fa65-d71e-43cb-aa74-858d81bc3d9c)

---

## 8. Conclusion

Indonesia's ambient air pollution burden exhibits a dual crisis: **chronic year-round transport and industrial emissions** in urban Java and **escalating seasonal peatland haze** in Kalimantan and Sumatera (growing nearly $4.2\times$ from 126 station-days in 2024 to 527 in 2026). Because near-road proximity ($\le 40\text{ m}$) elevates $\text{PM}_{2.5}$ by $1.48\times$ and weekends show virtually no reduction ($+0.17\%$), traffic-only holiday restrictions are insufficient. Meanwhile, rising $\text{PM}_{2.5}$ significantly amplifies respiratory morbidity—especially a $4.4\times$ surge in toddler ISPA admissions—yet **17 provinces lack any AQMS monitoring** and key outer-island sensors suffer severe operational downtime.

---

## 9. Recommendation

1. **Pre-Season Peatland Rewetting & Cross-Province Haze Governance:** Execute proactive peatland hydrological restoration (*rewetting*) across Kalimantan and Sumatera prior to the August–October dry season rather than reactive suppression during peak spikes.
2. **Urban Roadside Buffers & Industrial Emission Controls:** Enforce **40–50 meter vegetative green-buffer zones** along high-traffic arterial corridors and apply continuous stack-emission enforcement for industrial/power facilities.
3. **Jabodetabek Moratorium & Strategic 10-Station Expansion (2027–2030):** Freeze new sensor procurement within redundant Jabodetabek clusters ($<20\text{ km}$) and deploy **10 priority AQMS stations**—5 along Sumatera/Kalimantan haze corridors and 5 in Eastern Indonesia blind spots (Central Papua, Maluku, Nusa Tenggara) to cut isolation below $250\text{ km}$.
4. **Dedicated Maintenance & Early-Warning Health Integration:** Allocate preventive maintenance and spare-parts budgets to restore `JMB-02` and `MER-01` above the **75% daily validity threshold**, issue **06:00–08:00 WIB** outdoor advisories for toddlers and the elderly, and integrate AQMS alerts with satellite hotspot feeds and **Kemenkes SatuSehat**.

---

## Project Contents
* `src/` — Modular Python pipeline scripts (`01_audit.py` through `10_generate_findings.py`) for data auditing, cleaning, post-clean verification, and statistical EDA.
* `/Dataset_Dashboard_Gelar_Rasa_2026_Gabungan.xlsx` — Multi-sheet workbook feeding Google Looker Studio.
* dashboard/ — Dashboard screenshot.
* `README.md` — Portfolio documentation.
