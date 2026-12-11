import os
import glob
import numpy as np
import pandas as pd

def run_preprocessing_v2():
    print("==========================================================")
    print("EKSEKUSI PREPROCESSING & PERBAIKAN DATASET (FASE 2 V2)")
    print("Dashboard Analysis Gelar Rasa 2026")
    print("==========================================================")

    # 1. Load Master Metadata
    print("\n1. Membaca data master...")
    station_master = pd.read_csv('data/clean/station_master.csv')
    file_meta_dict = station_master.set_index('file_name').to_dict('index')

    # 2. Konstanta Baku Mutu & Breakpoint
    # PP No. 22 Tahun 2021 Lampiran VII (24 Jam)
    BM_PM25 = 55.0
    BM_PM10 = 75.0
    BM_SO2  = 75.0
    BM_NO2  = 65.0
    BM_CO   = 4000.0  # 8 jam / referensi baku mutu 24 jam
    BM_O3   = 100.0   # 8 jam

    # Permen LHK No. 14 Tahun 2020 Lampiran I (Breakpoints [Ia, Ib, Xa, Xb])
    BREAKPOINTS = {
        'pm10': [(50, 0, 50, 0), (100, 51, 150, 51), (200, 101, 350, 151), (300, 201, 420, 351), (500, 301, 500, 421)],
        'pm25': [(50, 0, 15.5, 0), (100, 51, 55.4, 15.6), (200, 101, 150.4, 55.5), (300, 201, 250.4, 150.5), (500, 301, 500, 250.5)],
        'so2':  [(50, 0, 52, 0), (100, 51, 180, 53), (200, 101, 400, 181), (300, 201, 800, 401), (500, 301, 1200, 801)],
        'co':   [(50, 0, 4000, 0), (100, 51, 8000, 4001), (200, 101, 15000, 8001), (300, 201, 30000, 15001), (500, 301, 45000, 30001)],
        'o3':   [(50, 0, 120, 0), (100, 51, 235, 121), (200, 101, 400, 236), (300, 201, 800, 401), (500, 301, 1000, 801)],
        'no2':  [(50, 0, 80, 0), (100, 51, 200, 81), (200, 101, 1130, 201), (300, 201, 2260, 1131), (500, 301, 3000, 2261)]
    }

    def calc_ispu_sub(val, param):
        if pd.isnull(val): return np.nan
        if val < 0: return 0.0
        for ia, ib, xa, xb in BREAKPOINTS[param]:
            if val <= xa:
                return ((ia - ib) / (xa - xb)) * (val - xb) + ib
        ia, ib, xa, xb = BREAKPOINTS[param][-1]
        return min(500.0, 301.0 + ((val - xb) / (xa - xb)) * 199.0)

    def get_ispu_kategori(ispu_val):
        if pd.isnull(ispu_val): return 'Data Tidak Cukup'
        if ispu_val <= 50: return 'Baik'
        elif ispu_val <= 100: return 'Sedang'
        elif ispu_val <= 200: return 'Tidak Sehat'
        elif ispu_val <= 300: return 'Sangat Tidak Sehat'
        else: return 'Berbahaya'

    # Konversi Gas Ideal 25°C, 1 atm (Molar volume = 24.45 L/mol)
    MOLAR_WEIGHTS = {
        'co': 28.01,
        'no2': 46.01,
        'so2': 64.07,
        'o3': 48.00
    }

    # 3. Proses 27 File Mentah AQMS Per Jam
    print("\n2. Memproses 27 stasiun AQMS per jam...")
    aqms_files = sorted(glob.glob('*_AQMS.csv'))
    hourly_clean_list = []

    for fpath in aqms_files:
        fname = os.path.basename(fpath)
        df_raw = pd.read_csv(fpath, low_memory=False)
        st_prefix = fname.split('_')[0]

        meta = file_meta_dict.get(fname, {})
        st_code = meta.get('station_code', f'AQMS-{st_prefix}')
        sens_id = meta.get('sensor_id', df_raw['sensor_id'].iloc[0] if 'sensor_id' in df_raw.columns else 'SENS-UNKNOWN')
        loc_id = meta.get('location_id', 'LOC-UNKNOWN')
        hosp_id = meta.get('hospital_id', 'HOSP-UNKNOWN')
        pulau = meta.get('pulau', 'Lainnya')
        region_grp = meta.get('region_group_site', 'Lainnya')
        site_type = meta.get('site_type', 'Urban')
        tz = meta.get('zona_waktu', 'WIB')

        # Drop duplikat timestamp persis
        df_raw = df_raw.drop_duplicates(subset=['timestamp_start'], keep='first').reset_index(drop=True)
        df_raw['dt_start'] = pd.to_datetime(df_raw['timestamp_start'], errors='coerce')
        df_raw['dt_end'] = pd.to_datetime(df_raw['timestamp_end'], errors='coerce')

        # Eliminasi timestamp cacat (NaT atau anomali 1970-01-01)
        df_raw = df_raw.dropna(subset=['dt_start']).reset_index(drop=True)
        df_raw = df_raw[df_raw['dt_start'] >= '2024-01-01'].reset_index(drop=True)

        # Standardisasi nama kolom polutan & cuaca
        col_rename = {}
        is_ppm_station = any('_ppm' in c for c in df_raw.columns)
        for c in df_raw.columns:
            if c.startswith('pm25_'): col_rename[c] = 'pm25'
            elif c.startswith('pm10_'): col_rename[c] = 'pm10'
            elif c.startswith('so2_'): col_rename[c] = 'so2'
            elif c.startswith('co_'): col_rename[c] = 'co'
            elif c.startswith('o3_'): col_rename[c] = 'o3'
            elif c.startswith('no2_'): col_rename[c] = 'no2'
            elif c.startswith('temperature_'): col_rename[c] = 'temperature_c'
            elif c.startswith('humidity_'): col_rename[c] = 'humidity_pct'
            elif c.startswith('wind_speed_'): col_rename[c] = 'wind_speed_ms'
            elif c.startswith('wind_direction_'): col_rename[c] = 'wind_direction_deg'
        df_raw = df_raw.rename(columns=col_rename)

        # KHUSUS PLB-01: Vectorized Downsampling 15-menit ke 1-jam dengan Aturan 75%
        if st_prefix == 'PLB-01':
            print("  -> Memproses agregasi resolusi 15-menit PLB-01 (vektorisasi cepat)...")
            df_raw['hour_bin'] = df_raw['dt_start'].dt.floor('h')
            num_vars_plb = ['pm25', 'pm10', 'so2', 'co', 'o3', 'no2', 'temperature_c', 'humidity_pct', 'wind_speed_ms', 'wind_direction_deg']
            
            is_valid_15 = (df_raw['qc_flag'] == 'VALID')
            plb_clean_sub = df_raw.copy()
            for v in num_vars_plb:
                if v in plb_clean_sub.columns:
                    plb_clean_sub[v] = pd.to_numeric(plb_clean_sub[v], errors='coerce')
                    plb_clean_sub.loc[~is_valid_15, v] = np.nan
            
            plb_clean_sub['is_valid_int'] = is_valid_15.astype(int)
            agg_dict = {v: 'mean' for v in num_vars_plb if v in plb_clean_sub.columns}
            agg_dict['is_valid_int'] = ['sum', 'count']
            agg_dict['measurement_id'] = 'first'
            agg_dict['sensor_id'] = 'first'

            res_plb = plb_clean_sub.groupby('hour_bin').agg(agg_dict)
            res_plb.columns = ['_'.join(c).strip('_') for c in res_plb.columns]
            res_plb = res_plb.reset_index()

            # Syarat 75%: Jika jam terdiri dari banyak interval (>1), butuh >= 3 valid
            multi_int = res_plb['is_valid_int_count'] > 1
            pass_75 = (~multi_int & (res_plb['is_valid_int_sum'] >= 1)) | (multi_int & (res_plb['is_valid_int_sum'] >= 3))

            res_plb['qc_flag'] = np.where(pass_75, 'VALID', 'SUSPECT')
            for v in num_vars_plb:
                if f'{v}_mean' in res_plb.columns:
                    res_plb[v] = res_plb[f'{v}_mean']
                    res_plb.loc[~pass_75, v] = np.nan

            res_plb['dt_start'] = res_plb['hour_bin']
            res_plb['dt_end'] = res_plb['hour_bin'] + pd.Timedelta(hours=1)
            res_plb['timestamp_start'] = res_plb['dt_start'].dt.strftime('%Y-%m-%d %H:%M:%S')
            res_plb['timestamp_end'] = res_plb['dt_end'].dt.strftime('%Y-%m-%d %H:%M:%S')
            res_plb['measurement_id'] = res_plb['measurement_id_first']
            res_plb['sensor_id'] = res_plb['sensor_id_first']

            df_raw = res_plb[['measurement_id', 'sensor_id', 'timestamp_start', 'timestamp_end', 'dt_start', 'dt_end', 'qc_flag'] + [v for v in num_vars_plb if v in res_plb.columns]]

        # Bangun Dataframe Bersih Per Jam
        df_clean = pd.DataFrame()
        df_clean['measurement_id'] = df_raw['measurement_id'].astype(str)
        df_clean['station_code'] = str(st_code)
        df_clean['sensor_id'] = str(sens_id)
        df_clean['location_id'] = str(loc_id)
        df_clean['hospital_id'] = str(hosp_id)
        df_clean['pulau'] = str(pulau)
        df_clean['region_group'] = str(region_grp)
        df_clean['site_type'] = str(site_type)
        df_clean['zona_waktu'] = str(tz)

        df_clean['timestamp_start'] = df_raw['timestamp_start'].astype(str)
        df_clean['timestamp_end'] = df_raw['timestamp_end'].astype(str)
        df_clean['dt_start'] = df_raw['dt_start']
        df_clean['waktu_lokal'] = df_clean['dt_start']

        df_clean['date'] = df_clean['dt_start'].dt.strftime('%Y-%m-%d')
        df_clean['year'] = df_clean['dt_start'].dt.year
        df_clean['month'] = df_clean['dt_start'].dt.month
        df_clean['hour'] = df_clean['dt_start'].dt.hour
        df_clean['dow'] = df_clean['dt_start'].dt.dayofweek
        df_clean['is_weekend'] = df_clean['dow'].isin([5, 6]).astype(int)
        df_clean['musim'] = df_clean['month'].apply(lambda m: 'Kemarau' if 5 <= m <= 9 else 'Hujan')

        df_clean['qc_flag'] = df_raw['qc_flag'].astype(str)

        target_vars = ['pm25', 'pm10', 'so2', 'co', 'o3', 'no2', 'temperature_c', 'humidity_pct', 'wind_speed_ms', 'wind_direction_deg']
        unit_suf = {
            'pm25': 'ug_m3', 'pm10': 'ug_m3', 'so2': 'ug_m3', 'co': 'ug_m3', 'o3': 'ug_m3', 'no2': 'ug_m3',
            'temperature_c': '', 'humidity_pct': '', 'wind_speed_ms': '', 'wind_direction_deg': ''
        }

        for var in target_vars:
            col_raw_name = f'{var}_{unit_suf[var]}_raw' if unit_suf[var] else f'{var}_raw'
            col_clean_name = f'{var}_{unit_suf[var]}' if unit_suf[var] else var

            if var in df_raw.columns:
                df_clean[col_raw_name] = df_raw[var]
                clean_series = pd.to_numeric(df_raw[var], errors='coerce').copy()

                if is_ppm_station:
                    if var in ['pm25', 'pm10']:
                        clean_series = clean_series * 1000.0
                    elif var in MOLAR_WEIGHTS:
                        mw = MOLAR_WEIGHTS[var]
                        clean_series = (clean_series * mw / 24.45) * 1000.0

                if st_prefix == 'MER-01' and var == 'temperature_c':
                    mask_f = clean_series > 50.0
                    clean_series.loc[mask_f] = (clean_series.loc[mask_f] - 32.0) * (5.0 / 9.0)

                clean_series.loc[clean_series < 0] = np.nan
                clean_series.loc[clean_series >= 999.0] = np.nan
                clean_series.loc[df_clean['qc_flag'] != 'VALID'] = np.nan

                df_clean[col_clean_name] = clean_series
            else:
                df_clean[col_raw_name] = np.nan
                df_clean[col_clean_name] = np.nan

        pm_inversion = (df_clean['pm25_ug_m3'] > df_clean['pm10_ug_m3']) & df_clean['pm25_ug_m3'].notnull() & df_clean['pm10_ug_m3'].notnull()
        df_clean.loc[pm_inversion, 'pm25_ug_m3'] = np.nan
        df_clean.loc[pm_inversion, 'pm10_ug_m3'] = np.nan

        hourly_clean_list.append(df_clean)

    aqms_hourly_clean = pd.concat(hourly_clean_list, ignore_index=True)

    # FILTER KETAT PERIODE LOMBA: 2024-01-01 s.d. 2026-10-14
    print("\n3. Menerapkan filter rentang tanggal ketat (2024-01-01 s.d. 2026-10-14)...")
    aqms_hourly_clean = aqms_hourly_clean[
        (aqms_hourly_clean['date'] >= '2024-01-01') & 
        (aqms_hourly_clean['date'] <= '2026-10-14')
    ].reset_index(drop=True)
    print(f"  -> Total baris aqms_hourly_clean: {len(aqms_hourly_clean):,} baris.")

    # 4. Agregasi Harian Cepat & Vectorized
    print("\n4. Agregasi Harian & ISPU Multi-Parameter (Permen LHK 14/2020)...")
    group_keys = ['station_code', 'sensor_id', 'hospital_id', 'location_id', 'pulau', 'region_group', 'site_type', 'date']

    agg_spec = {
        'pm25_ug_m3': ['count', 'mean', 'max', lambda x: x.quantile(0.95), lambda x: (x > BM_PM25).sum()],
        'pm10_ug_m3': ['count', 'mean'],
        'so2_ug_m3':  ['count', 'mean'],
        'co_ug_m3':   ['count', 'mean'],
        'o3_ug_m3':   ['count', 'mean'],
        'no2_ug_m3':  ['count', 'mean'],
        'temperature_c': ['count', 'mean'],
        'humidity_pct':  ['count', 'mean'],
        'wind_speed_ms': ['count', 'mean'],
        'measurement_id': 'count'
    }

    daily_agg = aqms_hourly_clean.groupby(group_keys).agg(agg_spec)
    daily_agg.columns = [
        'pm25_valid_hours', 'pm25_mean', 'pm25_max', 'pm25_p95', 'pm25_hours_exceed_bm',
        'pm10_valid_hours', 'pm10_mean',
        'so2_valid_hours',  'so2_mean',
        'co_valid_hours',   'co_mean',
        'o3_valid_hours',   'o3_mean',
        'no2_valid_hours',  'no2_mean',
        'temp_valid_hours', 'temp_mean',
        'hum_valid_hours',  'humidity_mean',
        'wind_valid_hours', 'wind_speed_mean',
        'total_hours'
    ]
    aqms_daily = daily_agg.reset_index()

    # Rule 75% Coverage (Permen LHK 14/2020 Pasal 7 ayat 3)
    aqms_daily['pm25_coverage'] = (aqms_daily['pm25_valid_hours'] / 24.0).round(4)
    aqms_daily['meets_75pct_criteria'] = (aqms_daily['pm25_valid_hours'] >= 18).astype(int)

    # Kalender
    dt_series = pd.to_datetime(aqms_daily['date'])
    aqms_daily['year'] = dt_series.dt.year
    aqms_daily['month'] = dt_series.dt.month
    aqms_daily['dow'] = dt_series.dt.dayofweek
    aqms_daily['is_weekend'] = aqms_daily['dow'].isin([5, 6]).astype(int)
    aqms_daily['musim'] = aqms_daily['month'].apply(lambda m: 'Kemarau' if 5 <= m <= 9 else 'Hujan')

    # Masking hari yang tidak memenuhi kriteria 75%
    not_75 = aqms_daily['meets_75pct_criteria'] == 0
    aqms_daily.loc[not_75, ['pm25_mean', 'pm25_max', 'pm25_p95', 'pm25_hours_exceed_bm']] = np.nan
    for p in ['pm10', 'so2', 'co', 'o3', 'no2']:
        invalid_p = (aqms_daily[f'{p}_valid_hours'] < 18) | not_75
        aqms_daily.loc[invalid_p, f'{p}_mean'] = np.nan

    # Exceed Baku Mutu PP 22/2021
    aqms_daily['exceed_baku_mutu'] = np.where(aqms_daily['pm25_mean'].notnull(), (aqms_daily['pm25_mean'] > BM_PM25).astype(int), np.nan)

    # Hitung ISPU Sub-Indeks Multi-Parameter
    print("  -> Menghitung ISPU sub-indeks & parameter kritis...")
    for p in ['pm25', 'pm10', 'so2', 'co', 'o3', 'no2']:
        aqms_daily[f'ispu_{p}'] = aqms_daily[f'{p}_mean'].apply(lambda v: calc_ispu_sub(v, p)).round(1)

    ispu_sub_cols = ['ispu_pm25', 'ispu_pm10', 'ispu_so2', 'ispu_co', 'ispu_o3', 'ispu_no2']
    aqms_daily['ispu_max'] = aqms_daily[ispu_sub_cols].max(axis=1)

    # Parameter Kritis
    def find_crit_param(row):
        if pd.isnull(row['ispu_max']): return np.nan
        m = row['ispu_max']
        for p in ['pm25', 'pm10', 'so2', 'co', 'o3', 'no2']:
            if row[f'ispu_{p}'] == m:
                return p.upper()
        return np.nan

    aqms_daily['parameter_kritis'] = aqms_daily.apply(find_crit_param, axis=1)
    aqms_daily['ispu_kategori_max'] = aqms_daily['ispu_max'].apply(get_ispu_kategori)
    aqms_daily.loc[not_75, 'ispu_kategori_max'] = 'Data Tidak Cukup'

    # Drop intermediate valid hours
    aqms_daily = aqms_daily.drop(columns=[c for c in aqms_daily.columns if c.endswith('_valid_hours') and c != 'pm25_valid_hours'])
    print(f"  -> Total baris aqms_daily: {len(aqms_daily):,} baris.")

    # 5. Proses Health Data Bersih
    print("\n5. Memproses data kesehatan (health_daily_clean)...")
    health_raw = pd.read_csv('HLT-01_health_outcomes_daily.csv')
    health_raw['dt'] = pd.to_datetime(health_raw['date'], errors='coerce')
    health_raw['date'] = health_raw['dt'].dt.strftime('%Y-%m-%d')
    health_raw = health_raw[
        (health_raw['date'] >= '2024-01-01') & 
        (health_raw['date'] <= '2026-10-14')
    ].reset_index(drop=True)
    health_raw = health_raw.drop(columns=['dt'])
    print(f"  -> Total baris health_daily_clean: {len(health_raw):,} baris.")

    # 6. Bangun Tabel Gabungan analytic_daily.csv (dengan Normalisasi Kapasitas Bed)
    print("\n6. Menggabungkan analytic_daily & menghitung tingkat admisi per 100 tempat tidur...")
    analytic_daily = pd.merge(
        aqms_daily,
        health_raw,
        on=['date', 'hospital_id'],
        how='inner',
        suffixes=('_aqms', '_hlt')
    )

    hosp_bed_dict = station_master.set_index('hospital_id')['kapasitas_tempat_tidur'].to_dict()
    analytic_daily['kapasitas_tempat_tidur'] = analytic_daily['hospital_id'].map(hosp_bed_dict)

    # Normalisasi tingkat admisi per 100 tempat tidur
    analytic_daily['admisi_per_100_bed'] = ((analytic_daily['resp'] / analytic_daily['kapasitas_tempat_tidur']) * 100.0).round(2)
    analytic_daily['under5_per_100_bed'] = ((analytic_daily['resp_admissions_under5'] / analytic_daily['kapasitas_tempat_tidur']) * 100.0).round(2)
    analytic_daily['over60_per_100_bed'] = ((analytic_daily['resp_admissions_over60'] / analytic_daily['kapasitas_tempat_tidur']) * 100.0).round(2)

    # Fitur Time-Lag & Paparan Kumulatif PM2.5 per Rumah Sakit
    analytic_daily = analytic_daily.sort_values(by=['hospital_id', 'date']).reset_index(drop=True)
    for lag in range(1, 8):
        analytic_daily[f'pm25_lag_{lag}'] = analytic_daily.groupby('hospital_id')['pm25_mean'].shift(lag)

    analytic_daily['pm25_ma_0_1'] = analytic_daily.groupby('hospital_id')['pm25_mean'].transform(lambda x: x.rolling(2, min_periods=1).mean())
    analytic_daily['pm25_ma_0_3'] = analytic_daily.groupby('hospital_id')['pm25_mean'].transform(lambda x: x.rolling(4, min_periods=2).mean())
    analytic_daily['pm25_ma_0_6'] = analytic_daily.groupby('hospital_id')['pm25_mean'].transform(lambda x: x.rolling(7, min_periods=4).mean())

    print(f"  -> Total baris analytic_daily: {len(analytic_daily):,} baris.")

    # 7. Hitung IKU Tahunan Resmi (Permen LHK No. 27 Tahun 2021)
    print("\n7. Menghitung Indeks Kualitas Udara (IKU) Tahunan Permen LHK 27/2021...")
    valid_daily = aqms_daily[aqms_daily['meets_75pct_criteria'] == 1].copy()
    annual_gas = valid_daily.groupby(['station_code', 'pulau', 'site_type', 'year'])[['so2_mean', 'no2_mean']].mean().reset_index()

    BM_EU_SO2 = 20.0
    BM_EU_NO2 = 40.0

    annual_gas['indeks_so2'] = annual_gas['so2_mean'] / BM_EU_SO2
    annual_gas['indeks_no2'] = annual_gas['no2_mean'] / BM_EU_NO2
    annual_gas['i_eu'] = (annual_gas['indeks_so2'] + annual_gas['indeks_no2']) / 2.0
    annual_gas['iku'] = 100.0 - (50.0 * (annual_gas['i_eu'] - 0.1)) / 0.9
    annual_gas['iku'] = annual_gas['iku'].clip(lower=0, upper=100).round(2)

    def get_iku_kategori(val):
        if val >= 90: return 'Sangat Baik'
        elif val >= 70: return 'Baik'
        elif val >= 50: return 'Sedang'
        elif val >= 25: return 'Kurang'
        else: return 'Sangat Kurang'

    annual_gas['iku_kategori'] = annual_gas['iku'].apply(get_iku_kategori)

    # 8. Tabel Agregat Dashboard Tableau
    print("\n8. Memperbarui tabel agregat ringan dashboard...")
    profil_jam_site = aqms_hourly_clean.groupby(['site_type', 'hour'])[[
        'pm25_ug_m3', 'pm10_ug_m3', 'no2_ug_m3', 'co_ug_m3', 'temperature_c'
    ]].mean().reset_index()

    bulan_stasiun = aqms_daily.groupby(['station_code', 'pulau', 'site_type', 'year', 'month'])[[
        'pm25_mean', 'ispu_max', 'exceed_baku_mutu'
    ]].mean().reset_index()

    daily_high = aqms_daily[aqms_daily['pm25_mean'] > 100.0]
    high_by_date = daily_high.groupby('date').agg({
        'station_code': ['count', lambda x: ', '.join(sorted(list(x)))],
        'pm25_mean': 'mean',
        'pulau': lambda x: ', '.join(sorted(list(set(x))))
    }).reset_index()
    high_by_date.columns = ['date', 'num_stations', 'stations_affected', 'avg_pm25_spike', 'islands_affected']
    episode_table = high_by_date[high_by_date['num_stations'] >= 2].sort_values(by='date').reset_index(drop=True)

    def classify_severity(row):
        if row['num_stations'] >= 5 and row['avg_pm25_spike'] >= 150.0:
            return 'Bencana Masif Regional'
        elif row['num_stations'] >= 3 or row['avg_pm25_spike'] >= 150.0:
            return 'Episode Waspada Tinggi'
        else:
            return 'Episode Karhutla Lokal'

    episode_table['kategori_keparahan'] = episode_table.apply(classify_severity, axis=1)

    # 9. Simpan Semua File Bersih ke data/clean/
    print("\n9. Menyimpan seluruh file CSV hasil pembaruan ke data/clean/...")
    aqms_hourly_clean.to_csv('data/clean/aqms_hourly_clean.csv', index=False)
    aqms_daily.to_csv('data/clean/aqms_daily.csv', index=False)
    health_raw.to_csv('data/clean/health_daily_clean.csv', index=False)
    analytic_daily.to_csv('data/clean/analytic_daily.csv', index=False)
    annual_gas.to_csv('data/clean/dashboard_iku_tahunan.csv', index=False)
    profil_jam_site.to_csv('data/clean/dashboard_profil_jam_site.csv', index=False)
    bulan_stasiun.to_csv('data/clean/dashboard_bulan_stasiun.csv', index=False)
    episode_table.to_csv('data/clean/dashboard_episode_asap.csv', index=False)

    print("\nSELURUH DATASET BERSIH BERHASIL DIPERBARUI SECARA PARIPURNA!")

if __name__ == '__main__':
    run_preprocessing_v2()
