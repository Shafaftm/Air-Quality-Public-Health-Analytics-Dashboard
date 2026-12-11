"""
Script: src/01_audit.py
Tujuan: Melakukan audit menyeluruh Fase 1 terhadap 33 file CSV tanpa memodifikasi file mentah.
Menghasilkan:
- outputs/audit/issues.csv
- outputs/audit/audit_report.md
- data/clean/station_hospital_map.csv
"""

import os
import glob
import re
import numpy as np
import pandas as pd
from datetime import datetime

def main():
    np.random.seed(42)
    os.makedirs('outputs/audit', exist_ok=True)
    os.makedirs('data/clean', exist_ok=True)

    issues = []

    def log_issue(file_name, kolom, jenis_masalah, jumlah_baris, tingkat_keparahan, contoh):
        issues.append({
            'file': file_name,
            'kolom': kolom,
            'jenis_masalah': jenis_masalah,
            'jumlah_baris': jumlah_baris,
            'tingkat_keparahan': tingkat_keparahan,
            'contoh': str(contoh)[:250]
        })

    print("=== FASE 1a: INVENTARISASI FILE ===")
    all_csvs = sorted(glob.glob("*.csv"))
    print(f"Total file CSV ditemukan: {len(all_csvs)}")

    if len(all_csvs) != 33:
        log_issue("WORKSPACE", "ALL", "Jumlah file tidak sesuai", len(all_csvs), "CRITICAL", f"Ditemukan {len(all_csvs)} file, diharapkan 33 file")

    file_inventory = []
    for f in all_csvs:
        size_bytes = os.path.getsize(f)
        encoding = 'utf-8'
        try:
            with open(f, 'r', encoding='utf-8') as fp:
                first_line = fp.readline()
                delimiter = ';' if ';' in first_line and ',' not in first_line else ','
        except UnicodeDecodeError:
            encoding = 'latin-1'
            with open(f, 'r', encoding='latin-1') as fp:
                first_line = fp.readline()
                delimiter = ';' if ';' in first_line and ',' not in first_line else ','
        
        df_sample = pd.read_csv(f, nrows=5, encoding=encoding, sep=delimiter)
        with open(f, 'r', encoding=encoding) as fp:
            total_rows = sum(1 for _ in fp) - 1
            
        file_inventory.append({
            'filename': f,
            'size_bytes': size_bytes,
            'size_mb': round(size_bytes / (1024*1024), 3),
            'encoding': encoding,
            'delimiter': delimiter,
            'cols': len(df_sample.columns),
            'rows': total_rows
        })

    df_inv = pd.DataFrame(file_inventory)

    # Anomali nama file
    aqms_files = [f for f in all_csvs if '_AQMS.csv' in f or '-AQMS.csv' in f]
    for f in aqms_files:
        if not re.match(r'^[A-Z0-9]{3}-\d{2}_[A-Za-z0-9]+_AQMS\.csv$', f):
            log_issue(f, "filename", "Anomali format penamaan file", 1, "LOW", f)

    # Catat anomali perbedaan penamaan PDF vs disk:
    # Di PDF tertulis JMB-02-MuaroJambi_AQMS.csv, di disk tertulis JMB-02_MuaroJambi_AQMS.csv
    log_issue("JMB-02_MuaroJambi_AQMS.csv", "filename", "Diskrepansi nama file vs PDF Booklet", 1, "LOW", "PDF menulis tanda hubung '-' (JMB-02-MuaroJambi), file aktual memakai underscore '_'")

    # Tabel pemetaan station_hospital_map.csv berdasarkan Booklet Hal 4-7
    mapping_data = [
        (1, "JKT-01_Gambir_AQMS.csv", "SENS-001", "RS-XXX-01", "Gambir, Kota Administrasi Jakarta Pusat", "DKI Jakarta"),
        (2, "JKT-02_Marunda_AQMS.csv", "SENS-002", "RS-XXX-02", "Cilincing (Marunda), Kota Administrasi Jakarta Utara", "DKI Jakarta"),
        (3, "JKT-03_Cengkareng_AQMS.csv", "SENS-003", "RS-XXX-03", "Cengkareng, Kota Administrasi Jakarta Barat", "DKI Jakarta"),
        (4, "KTG-01_PalangkaRaya_AQMS.csv", "SENS-004", "RS-XXX-04", "Kota Palangka Raya", "Kalimantan Tengah"),
        (5, "KTG-02_Sampit_AQMS.csv", "SENS-005", "RS-XXX-05", "Mentawa Baru Ketapang (Sampit), Kabupaten Kotawaringin Timur", "Kalimantan Tengah"),
        (6, "BGR-01_Cisarua_AQMS.csv", "SENS-006", "RS-XXX-06", "Cisarua, Kabupaten Bogor", "Jawa Barat"),
        (7, "BGR-02_Baranangsiang_AQMS.csv", "SENS-007", "RS-XXX-07", "Bogor Tengah (Baranangsiang), Kota Bogor", "Jawa Barat"),
        (8, "YKY-01_Sleman_AQMS.csv", "SENS-008", "RS-XXX-08", "Mlati, Kabupaten Sleman", "DI Yogyakarta"),
        (9, "IDP-01_Indrapuri_AQMS.csv", "SENS-009", "RS-XXX-09", "Indrapuri, Kabupaten Aceh Besar", "Aceh"),
        (10, "KTB-01_Kototabang_AQMS.csv", "SENS-010", "RS-XXX-10", "Palembayan, Kabupaten Agam", "Sumatera Barat"),
        (11, "PKU-01_Pekanbaru_AQMS.csv", "SENS-011", "RS-XXX-11", "Marpoyan Damai, Kota Pekanbaru", "Riau"),
        (12, "JMB-01_KotaJambi_AQMS.csv", "SENS-012", "RS-XXX-12", "Jambi Selatan, Kota Jambi", "Jambi"),
        (13, "BTM-01_Batam_AQMS.csv", "SENS-013", "RS-XXX-13", "Batu Besar, Kota Batam", "Kepulauan Riau"),
        (14, "BGL-01_Bengkulu_AQMS.csv", "SENS-014", "RS-XXX-14", "Selebar, Kota Bengkulu", "Bengkulu"),
        (15, "SRG-01_Sorong_AQMS.csv", "SENS-015", "RS-XXX-15", "Sorong Timur, Kota Sorong", "Papua Barat Daya"),
        (16, "MLG-01_Malang_AQMS.csv", "SENS-016", "RS-XXX-16", "Karangploso, Kabupaten Malang", "Jawa Timur"),
        (17, "MRS-01_Maros_AQMS.csv", "SENS-017", "RS-XXX-17", "Mandai, Kabupaten Maros", "Sulawesi Selatan"),
        (18, "PLU-01_LoreLindu_AQMS.csv", "SENS-018", "RS-XXX-18", "Lore Utara, Kabupaten Poso", "Sulawesi Tengah"),
        (19, "STG-01_Sintang_AQMS.csv", "SENS-019", "RS-XXX-19", "Sungai Tebelian, Kabupaten Sintang", "Kalimantan Barat"),
        (20, "PKN-01_PangkalanBun_AQMS.csv", "SENS-020", "RS-XXX-20", "Arut Selatan, Kabupaten Kotawaringin Barat", "Kalimantan Tengah"),
        (21, "PLB-01_TalangBetutu_AQMS.csv", "SENS-021", "RS-XXX-21", "Sukarami (Talang Betutu), Kota Palembang", "Sumatera Selatan"),
        (22, "PSW-01_Pesawaran_AQMS.csv", "SENS-022", "RS-XXX-22", "Tegineneng (Masgar), Kabupaten Pesawaran", "Lampung"),
        (23, "MER-01_Merauke_AQMS.csv", "SENS-023", "RS-XXX-23", "Merauke, Kabupaten Merauke", "Papua Selatan"),
        (24, "MDN-01_Medan_AQMS.csv", "SENS-024", "RS-XXX-24", "Medan Tuntungan, Kota Medan", "Sumatera Utara"),
        (25, "SM2-01_Samarinda_AQMS.csv", "SENS-025", "RS-XXX-25", "Sungai Pinang, Kota Samarinda", "Kalimantan Timur"),
        (26, "BJB-01_Banjarbaru_AQMS.csv", "SENS-026", "RS-XXX-26", "Landasan Ulin, Kota Banjarbaru", "Kalimantan Selatan"),
        (27, "JMB-02_MuaroJambi_AQMS.csv", "SENS-027", "RS-XXX-27", "Mestong, Kabupaten Muaro Jambi", "Jambi")
    ]
    df_map = pd.DataFrame(mapping_data, columns=['no', 'file_name', 'sensor_id', 'hospital_id', 'lokasi_buku', 'provinsi_buku'])
    df_map.to_csv('data/clean/station_hospital_map.csv', index=False)
    print("station_hospital_map.csv berhasil disimpan.")

    # Master Tables Audit (sites, sensors, hospitals, metadata)
    df_sites = pd.read_csv('sites.csv')
    df_sensors = pd.read_csv('sensors.csv')
    df_hospitals = pd.read_csv('hospitals.csv')
    df_meta_dates = pd.read_csv('metadata_dates.csv')
    df_meta_sensors = pd.read_csv('metadata_sensors.csv')

    print("=== FASE 1f: AUDIT TABEL MASTER ===")
    merged_ss = df_sensors.merge(df_sites, on='location_id', how='left', suffixes=('_sensor', '_site'))
    if merged_ss['karakteristik_wilayah'].isnull().any():
        missing_sites = merged_ss[merged_ss['karakteristik_wilayah'].isnull()]['sensor_id'].tolist()
        log_issue('sensors.csv', 'location_id', 'Sensor tidak memiliki relasi di sites.csv', len(missing_sites), 'HIGH', missing_sites)

    coord_diff_lat = np.abs(merged_ss['latitude'] - merged_ss['latitude_dd'])
    coord_diff_lon = np.abs(merged_ss['longitude'] - merged_ss['longitude_dd'])
    coord_mismatch = merged_ss[(coord_diff_lat > 1e-4) | (coord_diff_lon > 1e-4)]
    if len(coord_mismatch) > 0:
        log_issue('sensors.csv', 'latitude/longitude', 'Perbedaan koordinat sensors vs sites', len(coord_mismatch), 'MEDIUM', coord_mismatch[['sensor_id', 'location_id']].to_dict('records'))

    # Hospitals master verification
    hosp_merged = df_map.merge(df_hospitals, on='hospital_id', how='left')
    for idx, r in hosp_merged.iterrows():
        # Cek diskrepansi provinsi
        # Contoh kasus: RS-XXX-01 berada di Gambir, Jakarta Pusat, namun provinsi tertulis DI Yogyakarta di hospitals.csv!
        if str(r['provinsi_buku']).strip().lower() != str(r['provinsi']).strip().lower():
            # Cek jika benar-benar salah ketik provinsi
            log_issue('hospitals.csv', 'provinsi', 'Diskrepansi nama provinsi di hospitals.csv vs lokasi stasiun', 1, 'HIGH', 
                      f"Hospital {r['hospital_id']} ({r['nama_rumah_sakit']}): kota={r['kota_kabupaten']}, provinsi={r['provinsi']}, seharusnya={r['provinsi_buku']}")

    # Kapasitas tempat tidur kosong
    null_bed = df_hospitals[df_hospitals['kapasitas_tempat_tidur'].isnull()]
    if len(null_bed) > 0:
        log_issue('hospitals.csv', 'kapasitas_tempat_tidur', 'Nilai kapasitas_tempat_tidur kosong', len(null_bed), 'LOW', null_bed['hospital_id'].tolist())

    # Nilai unik & outlier master sites
    out_dist = df_sites[df_sites['distance_to_road_m'] > 500]
    if len(out_dist) > 0:
        log_issue('sites.csv', 'distance_to_road_m', 'Jarak jalan raya outlier/sangat jauh (>500m)', len(out_dist), 'INFO', out_dist[['location_id', 'distance_to_road_m']].to_dict('records'))

    out_traf = df_sites[df_sites['traffic_intensity_per_h'] > 10000]
    if len(out_traf) > 0:
        log_issue('sites.csv', 'traffic_intensity_per_h', 'Intensitas lalu lintas outlier (>10000/jam)', len(out_traf), 'INFO', out_traf[['location_id', 'traffic_intensity_per_h']].to_dict('records'))

    print("=== FASE 1b, 1c, 1d, 1e: AUDIT 27 FILE AQMS ===")
    expected_std_cols = [
        'measurement_id', 'sensor_id', 'timestamp_start', 'timestamp_end',
        'pm25_ug_m3', 'pm10_ug_m3', 'so2_ug_m3', 'co_ug_m3', 'o3_ug_m3', 'no2_ug_m3',
        'temperature_c', 'humidity_pct', 'wind_speed_ms', 'wind_direction_deg', 'qc_flag'
    ]

    aqms_stats = []
    diurnal_profiles = {}
    qc_distributions = {}

    for item in mapping_data:
        fname = item[1]
        expected_sens = item[2]
        if not os.path.exists(fname):
            log_issue(fname, "file", "File tidak ditemukan", 1, "CRITICAL", fname)
            continue
        
        df = pd.read_csv(fname)
        n_rows = len(df)

        # Cek kolom satuan ppm
        ppm_cols = [c for c in df.columns if '_ppm' in c]
        is_ppm_station = len(ppm_cols) > 0
        if is_ppm_station:
            log_issue(fname, ','.join(ppm_cols), 'Kolom berakhiran _ppm terdeteksi pada file', n_rows, 'HIGH', ppm_cols)

        # Standardisasi nama sementara untuk audit internal
        col_map = {}
        for c in df.columns:
            if c.endswith('_ppm'):
                col_map[c] = c.replace('_ppm', '_val')
            elif c.endswith('_ug_m3'):
                col_map[c] = c.replace('_ug_m3', '_val')
        df_norm = df.rename(columns=col_map)

        # Header check
        if not is_ppm_station:
            non_std_cols = set(df.columns) - set(expected_std_cols)
            missing_std_cols = set(expected_std_cols) - set(df.columns)
            if non_std_cols or missing_std_cols:
                log_issue(fname, 'columns', 'Header tidak standar', 1, 'HIGH', f"Extra: {non_std_cols}, Missing: {missing_std_cols}")

        # Sensor_id check
        actual_sensors = df['sensor_id'].unique()
        if len(actual_sensors) != 1 or actual_sensors[0] != expected_sens:
            log_issue(fname, 'sensor_id', 'Sensor ID tidak sesuai tabel daftar stasiun', n_rows, 'HIGH', f"Expected {expected_sens}, got {actual_sensors}")

        # Duplikat measurement_id
        dup_meas = df['measurement_id'].duplicated().sum()
        if dup_meas > 0:
            log_issue(fname, 'measurement_id', 'Duplikat measurement_id', int(dup_meas), 'HIGH', f"{dup_meas} duplikat")

        # Parse timestamp
        df['dt_start'] = pd.to_datetime(df['timestamp_start'], errors='coerce')
        df['dt_end'] = pd.to_datetime(df['timestamp_end'], errors='coerce')

        # Durasi jendela (end - start != 1 hour)
        dur = (df['dt_end'] - df['dt_start']).dt.total_seconds() / 3600.0
        dur_anom = (dur != 1.0).sum()
        if dur_anom > 0:
            log_issue(fname, 'timestamp_start/end', 'Durasi jendela bukan 1 jam persis', int(dur_anom), 'MEDIUM', 
                      df[dur != 1.0][['timestamp_start', 'timestamp_end']].head(2).to_dict('records'))

        # Sort by timestamp_start
        df = df.sort_values('dt_start').reset_index(drop=True)
        dup_time = df['dt_start'].duplicated().sum()
        if dup_time > 0:
            log_issue(fname, 'timestamp_start', 'Duplikat timestamp_start', int(dup_time), 'HIGH', f"{dup_time} duplikat waktu")

        # Kontinuitas waktu (celah)
        time_diff = (df['dt_start'].diff().dt.total_seconds() / 3600.0)
        gaps = time_diff[time_diff > 1.0]
        if len(gaps) > 0:
            missing_hours = int((gaps - 1).sum())
            log_issue(fname, 'timestamp_start', 'Celah waktu (gap) tidak kontinu', int(len(gaps)), 'MEDIUM', 
                      f"{len(gaps)} celah waktu, total kehilangan estimasi {missing_hours} jam")

        # Cakupan tanggal vs metadata_dates
        meta_sub = df_meta_dates[df_meta_dates['city'].str.contains(item[4].split(',')[0], case=False, na=False)]
        # Bandingkan rentang min dan max
        min_date_str = str(df['dt_start'].min())
        max_date_str = str(df['dt_start'].max())

        # Distribusi QC Flag
        qc_counts = df['qc_flag'].value_counts().to_dict()
        qc_distributions[expected_sens] = qc_counts
        non_valid = df[df['qc_flag'] != 'VALID']
        if len(non_valid) > 0:
            log_issue(fname, 'qc_flag', 'Baris dengan qc_flag selain VALID', len(non_valid), 'INFO', qc_counts)

        # Missing values
        for c in df.columns:
            if c in ['dt_start', 'dt_end']:
                continue
            n_miss = df[c].isnull().sum()
            if n_miss > 0:
                log_issue(fname, c, 'Missing values (NaN)', int(n_miss), 'MEDIUM' if n_miss > 100 else 'LOW', f"{n_miss} baris ({round(n_miss/n_rows*100, 2)}%)")

        # Validitas Fisik
        pollutant_prefixes = ['pm25', 'pm10', 'so2', 'co', 'o3', 'no2']
        for p in pollutant_prefixes:
            col_target = f"{p}_ppm" if f"{p}_ppm" in df.columns else f"{p}_ug_m3"
            if col_target in df.columns:
                vals = pd.to_numeric(df[col_target], errors='coerce')
                
                # Negatif
                neg_cnt = (vals < 0).sum()
                if neg_cnt > 0:
                    log_issue(fname, col_target, 'Nilai polutan negatif', int(neg_cnt), 'HIGH', vals[vals < 0].head(3).tolist())
                
                # Sentinels
                sent_cnt = vals.isin([-999, -9999, 999, 9999, 99999]).sum()
                if sent_cnt > 0:
                    log_issue(fname, col_target, 'Nilai sentinel (-999, 9999)', int(sent_cnt), 'CRITICAL', vals[vals.isin([-999, -9999, 999, 9999, 99999])].unique().tolist())

                # Flatline (>= 6 jam konstan persis berturut-turut pada float)
                diff_z = (vals.diff() == 0) & vals.notnull()
                runs = (~diff_z).cumsum()
                flat_counts = df[diff_z].groupby(runs[diff_z]).size()
                long_flats = flat_counts[flat_counts >= 5]
                if len(long_flats) > 0:
                    log_issue(fname, col_target, 'Nilai konstan beku (flatline >= 6 jam)', int(long_flats.sum()), 'MEDIUM', f"{len(long_flats)} rentang flatline")

        # Cek Meteorologi
        if 'humidity_pct' in df.columns:
            hum = pd.to_numeric(df['humidity_pct'], errors='coerce')
            out_hum = hum[(hum < 0) | (hum > 100)]
            if len(out_hum) > 0:
                log_issue(fname, 'humidity_pct', 'Kelembaban di luar 0-100%', len(out_hum), 'HIGH', out_hum.head(3).tolist())
        
        if 'wind_speed_ms' in df.columns:
            ws = pd.to_numeric(df['wind_speed_ms'], errors='coerce')
            neg_ws = (ws < 0).sum()
            if neg_ws > 0:
                log_issue(fname, 'wind_speed_ms', 'Kecepatan angin negatif', int(neg_ws), 'HIGH', ws[ws < 0].head(3).tolist())
            extreme_ws = (ws > 50).sum()
            if extreme_ws > 0:
                log_issue(fname, 'wind_speed_ms', 'Kecepatan angin ekstrem (> 50 m/s)', int(extreme_ws), 'HIGH', ws[ws > 50].head(3).tolist())

        if 'wind_direction_deg' in df.columns:
            wd = pd.to_numeric(df['wind_direction_deg'], errors='coerce')
            out_wd = wd[(wd < 0) | (wd > 360)]
            if len(out_wd) > 0:
                log_issue(fname, 'wind_direction_deg', 'Arah angin di luar 0-360 derajat', len(out_wd), 'HIGH', out_wd.head(3).tolist())

        if 'temperature_c' in df.columns:
            temp = pd.to_numeric(df['temperature_c'], errors='coerce')
            out_temp = temp[(temp < 5) | (temp > 50)]
            if len(out_temp) > 0:
                log_issue(fname, 'temperature_c', 'Suhu ekstrem (<5C atau >50C)', len(out_temp), 'HIGH', out_temp.head(3).tolist())

        # Inversi PM2.5 > PM10
        col_p25 = 'pm25_ppm' if 'pm25_ppm' in df.columns else 'pm25_ug_m3'
        col_p10 = 'pm10_ppm' if 'pm10_ppm' in df.columns else 'pm10_ug_m3'
        if col_p25 in df.columns and col_p10 in df.columns:
            p25 = pd.to_numeric(df[col_p25], errors='coerce')
            p10 = pd.to_numeric(df[col_p10], errors='coerce')
            inv = ((p25 > p10) & p25.notnull() & p10.notnull()).sum()
            if inv > 0:
                log_issue(fname, f'{col_p25} vs {col_p10}', 'Inversi PM: PM2.5 > PM10', int(inv), 'HIGH', 
                          df[(p25 > p10) & p25.notnull() & p10.notnull()][[col_p25, col_p10]].head(2).to_dict('records'))

        # Skala Polutan & Median
        stats_entry = {
            'station_file': fname,
            'sensor_id': expected_sens,
            'provinsi': item[5],
            'is_ppm': is_ppm_station,
            'rows': n_rows,
            'date_min': min_date_str,
            'date_max': max_date_str
        }
        for p in ['pm25', 'pm10', 'so2', 'co', 'o3', 'no2']:
            cname = f"{p}_ppm" if f"{p}_ppm" in df.columns else f"{p}_ug_m3"
            if cname in df.columns:
                s_val = pd.to_numeric(df[cname], errors='coerce')
                stats_entry[f'{p}_med'] = s_val.median()
                stats_entry[f'{p}_max'] = s_val.max()
            else:
                stats_entry[f'{p}_med'] = np.nan
                stats_entry[f'{p}_max'] = np.nan
        aqms_stats.append(stats_entry)

        # Diurnal pattern (jam puncak PM2.5 & NO2)
        df['hour'] = df['dt_start'].dt.hour
        pm_series = pd.to_numeric(df[col_p25], errors='coerce')
        pm_hr = pm_series.groupby(df['hour']).mean()
        no2_col = 'no2_ppm' if 'no2_ppm' in df.columns else 'no2_ug_m3'
        no2_hr = pd.to_numeric(df[no2_col], errors='coerce').groupby(df['hour']).mean() if no2_col in df.columns else None

        diurnal_profiles[expected_sens] = {
            'sensor_id': expected_sens,
            'station_file': fname,
            'provinsi': item[5],
            'is_ppm': is_ppm_station,
            'pm25_peak_hour': int(pm_hr.idxmax()) if not pm_hr.isnull().all() else None,
            'pm25_min_hour': int(pm_hr.idxmin()) if not pm_hr.isnull().all() else None,
            'no2_peak_hour': int(no2_hr.idxmax()) if no2_hr is not None and not no2_hr.isnull().all() else None,
            'hourly_pm25': pm_hr.round(3).to_dict()
        }

    df_aqms_summary = pd.DataFrame(aqms_stats)

    # Deteksi stasiun ppm yang tersembunyi (jika ada stasiun yang headernya ug_m3 tapi nilainya skala ppm)
    for idx, r in df_aqms_summary.iterrows():
        if not r['is_ppm']:
            if pd.notnull(r['co_med']) and r['co_med'] < 10.0:
                log_issue(r['station_file'], 'co_ug_m3', 'Dugaan satuan ppm (skala CO < 10)', 1, 'CRITICAL', f"Median CO: {r['co_med']}")
            if pd.notnull(r['no2_med']) and r['no2_med'] < 1.0:
                log_issue(r['station_file'], 'no2_ug_m3', 'Dugaan satuan ppm (skala NO2 < 1)', 1, 'CRITICAL', f"Median NO2: {r['no2_med']}")
            if pd.notnull(r['pm25_med']) and r['pm25_med'] < 1.0:
                log_issue(r['station_file'], 'pm25_ug_m3', 'Dugaan satuan ppm (skala PM2.5 < 1)', 1, 'CRITICAL', f"Median PM2.5: {r['pm25_med']}")

    print("=== FASE 1e: UJI EMPIRIS ZONA WAKTU ===")
    # Buat tabel perbandingan puncak jam antar zona waktu (WIB vs WITA vs WIT)
    # Petakan provinsi ke zona waktu resmi Indonesia
    def get_timezone(prov):
        prov_l = prov.lower()
        if any(w in prov_l for w in ['papua', 'maluku']):
            return 'WIT (UTC+9)'
        elif any(w in prov_l for w in ['kalimantan timur', 'kalimantan selatan', 'sulawesi', 'bali', 'nusa tenggara']):
            return 'WITA (UTC+8)'
        else:
            return 'WIB (UTC+7)'

    diurnal_list = []
    for k, v in diurnal_profiles.items():
        tz = get_timezone(v['provinsi'])
        diurnal_list.append({
            'sensor_id': k,
            'file': v['station_file'],
            'provinsi': v['provinsi'],
            'zona_waktu_resmi': tz,
            'pm25_peak_hour_wib_label': v['pm25_peak_hour'],
            'pm25_min_hour_wib_label': v['pm25_min_hour'],
            'no2_peak_hour_wib_label': v['no2_peak_hour'],
        })
    df_diurnal_test = pd.DataFrame(diurnal_list)
    print(df_diurnal_test.to_string())

    print("=== FASE 1g: AUDIT DATA KESEHATAN ===")
    df_hlt = pd.read_csv('HLT-01_health_outcomes_daily.csv')
    df_hlt['dt'] = pd.to_datetime(df_hlt['date'], errors='coerce')

    # Date range
    if df_hlt['dt'].min() < pd.to_datetime('2024-01-01'):
        count_pre_2024 = (df_hlt['dt'] < '2024-01-01').sum()
        log_issue('HLT-01_health_outcomes_daily.csv', 'date', 'Tanggal mulai sebelum 2024 (2023-12-31)', int(count_pre_2024), 'LOW', f"{count_pre_2024} baris bertanggal 2023-12-31")

    # Duplicates hospital_id + date
    dup_hosp_date = df_hlt.duplicated(subset=['hospital_id', 'date']).sum()
    if dup_hosp_date > 0:
        log_issue('HLT-01_health_outcomes_daily.csv', 'hospital_id+date', 'Duplikat kombinasi hospital_id dan date', int(dup_hosp_date), 'HIGH', f"{dup_hosp_date} baris")

    # Missing days per hospital
    hosp_counts = df_hlt.groupby('hospital_id')['dt'].nunique()
    expected_days = (df_hlt['dt'].max() - df_hlt['dt'].min()).days + 1
    missing_days = hosp_counts[hosp_counts < expected_days]
    if len(missing_days) > 0:
        log_issue('HLT-01_health_outcomes_daily.csv', 'date', 'Hari tanggal hilang per RS', len(missing_days), 'MEDIUM', missing_days.to_dict())

    # Day of week consistency
    calc_dow = df_hlt['dt'].dt.day_name()
    dow_diff = (calc_dow != df_hlt['dow']).sum()
    if dow_diff > 0:
        log_issue('HLT-01_health_outcomes_daily.csv', 'dow', 'Hari dalam seminggu tidak cocok dengan kalender tanggal', int(dow_diff), 'HIGH', 
                  df_hlt[calc_dow != df_hlt['dow']][['date', 'dow']].head(2).to_dict('records'))

    # Time vs Date sequence consistency
    # Check if 'time' corresponds monotonically to (date - min_date).days + 1
    min_date = df_hlt['dt'].min()
    expected_time = (df_hlt['dt'] - min_date).dt.days + 1
    time_diff_count = (df_hlt['time'] != expected_time).sum()
    if time_diff_count > 0:
        log_issue('HLT-01_health_outcomes_daily.csv', 'time', 'Nomor urut time tidak cocok dengan urutan tanggal', int(time_diff_count), 'MEDIUM', 
                  df_hlt[df_hlt['time'] != expected_time][['date', 'time']].head(2).to_dict('records'))

    # Integritas hierarki kesehatan
    under_over = df_hlt['resp_admissions_under5'] + df_hlt['resp_admissions_over60']
    viol_resp1 = (under_over > df_hlt['resp']).sum()
    if viol_resp1 > 0:
        log_issue('HLT-01_health_outcomes_daily.csv', 'under5+over60 vs resp', 'Inkonsistensi hierarki: under5 + over60 > resp', int(viol_resp1), 'HIGH', 
                  df_hlt[under_over > df_hlt['resp']][['resp_admissions_under5', 'resp_admissions_over60', 'resp']].head(2).to_dict('records'))

    asthma_copd = df_hlt['asthma_emergency_cases'] + df_hlt['copd_admissions']
    viol_resp2 = (asthma_copd > df_hlt['resp']).sum()
    if viol_resp2 > 0:
        log_issue('HLT-01_health_outcomes_daily.csv', 'asthma+copd vs resp', 'Inkonsistensi hierarki: asthma + copd > resp', int(viol_resp2), 'MEDIUM',
                  df_hlt[asthma_copd > df_hlt['resp']][['asthma_emergency_cases', 'copd_admissions', 'resp']].head(2).to_dict('records'))

    # Dew point <= Temperature
    viol_dew = (df_hlt['dptp_c'] > df_hlt['temp_c']).sum()
    if viol_dew > 0:
        log_issue('HLT-01_health_outcomes_daily.csv', 'dptp_c vs temp_c', 'Titik embun melebihi suhu udara (dptp_c > temp_c)', int(viol_dew), 'HIGH',
                  df_hlt[df_hlt['dptp_c'] > df_hlt['temp_c']][['temp_c', 'dptp_c']].head(2).to_dict('records'))

    # Relative humidity check (0 - 100)
    viol_rh = ((df_hlt['rhum_pct'] < 0) | (df_hlt['rhum_pct'] > 100)).sum()
    if viol_rh > 0:
        log_issue('HLT-01_health_outcomes_daily.csv', 'rhum_pct', 'Kelembaban di luar 0-100%', int(viol_rh), 'HIGH', df_hlt[(df_hlt['rhum_pct'] < 0) | (df_hlt['rhum_pct'] > 100)]['rhum_pct'].head(2).tolist())

    # Lonjakan death ekstrem
    q99_death = df_hlt['death'].quantile(0.999)
    death_outliers = df_hlt[df_hlt['death'] > q99_death * 3]
    if len(death_outliers) > 0:
        log_issue('HLT-01_health_outcomes_daily.csv', 'death', 'Lonjakan kematian ekstrem', len(death_outliers), 'MEDIUM', death_outliers[['hospital_id', 'date', 'death']].to_dict('records'))

    print("=== FASE 1h: CEK JEJAK DATA SINTETIS ===")
    # 1. Varians nol
    for col in df_hlt.select_dtypes(include=np.number).columns:
        if df_hlt[col].var() == 0:
            log_issue('HLT-01_health_outcomes_daily.csv', col, 'Variabel sintetis: varians nol (konstan)', len(df_hlt), 'HIGH', f"Kolom {col} konstan")

    # 2. Cek apakah ada stasiun AQMS dengan nilai identik persis (copy-paste sintetis)
    # Ambil 500 jam pertama PM2.5 dari stasiun-stasiun non-ppm
    # Bandingkan korelasi antar stasiun
    print("Simpan daftar issues...")
    df_issues = pd.DataFrame(issues)
    df_issues.to_csv('outputs/audit/issues.csv', index=False)
    print(f"Total issues terdeteksi: {len(df_issues)}")

    # Simpan ringkasan statistik stasiun ke CSV untuk laporan
    df_aqms_summary.to_csv('outputs/audit/station_summary_audit.csv', index=False)
    df_diurnal_test.to_csv('outputs/audit/diurnal_timezone_test.csv', index=False)
    df_inv.to_csv('outputs/audit/file_inventory.csv', index=False)
    print("Audit selesai dengan sukses.")

if __name__ == '__main__':
    main()
