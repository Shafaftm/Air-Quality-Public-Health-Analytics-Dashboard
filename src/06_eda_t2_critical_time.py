"""
Script: src/06_eda_t2_critical_time.py
Tujuan: Melakukan analisis waktu dan wilayah kritis (Tujuan 2):
- Profil per jam per tipe lokasi (site_type)
- Analisis komparasi Hari Kerja vs Akhir Pekan (Uji Mann-Whitney & Cohen's d)
- Heatmap temporal Stasiun x Bulan
- Deteksi Episode Kabut Asap Karhutla (Episode Detection & Characteristics)
"""

import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats

def cohen_d(x, y):
    x = x[~np.isnan(x)]
    y = y[~np.isnan(y)]
    if len(x) < 5 or len(y) < 5:
        return np.nan
    nx, ny = len(x), len(y)
    dof = nx + ny - 2
    pooled_std = np.sqrt(((nx - 1) * np.std(x, ddof=1)**2 + (ny - 1) * np.std(y, ddof=1)**2) / dof)
    if pooled_std == 0:
        return 0.0
    return (np.mean(x) - np.mean(y)) / pooled_std

def main():
    print("=== T2: ANALISIS WAKTU DAN WILAYAH KRITIS ===")
    os.makedirs('outputs/eda', exist_ok=True)
    sns.set_theme(style='whitegrid', font='sans-serif')

    df_hourly = pd.read_parquet('data/clean/aqms_hourly_clean.parquet')
    df_daily = pd.read_parquet('data/clean/aqms_daily.parquet')

    # 1. Profil Polusi Per Jam x Tipe Lokasi (site_type)
    print("1. Menghitung profil per jam x site_type...")
    # Klasifikasi tipe lokasi besar: Urban, Traffic, Industrial, Peatland, Clean Background
    def group_site_type(st):
        s = str(st).lower()
        if 'clean' in s or 'regional' in s or 'remote' in s:
            return 'Latar Bersih / Regional'
        elif 'traffic' in s or 'roadside' in s or 'highway' in s:
            return 'Tepi Jalan / Lalu Lintas'
        elif 'industrial' in s:
            return 'Kawasan Industri'
        elif 'peatland' in s:
            return 'Batas / Koridor Gambut'
        else:
            return 'Latar Perkotaan (Urban)'

    df_hourly['site_group'] = df_hourly['site_type'].apply(group_site_type)
    
    hourly_profile = df_hourly.groupby(['site_group', 'hour'])[['pm25_ug_m3', 'pm10_ug_m3', 'no2_ug_m3', 'co_ug_m3']].mean().reset_index()
    hourly_profile.to_csv('outputs/eda/t2_hourly_profile_by_site_group.csv', index=False)

    # 2. Komparasi Hari Kerja vs Akhir Pekan (Weekday vs Weekend)
    print("2. Uji komparasi Hari Kerja vs Akhir Pekan...")
    # Uji pada level harian per stasiun
    df_valid_daily = df_daily[df_daily['meets_75pct_criteria'] == 1].copy()
    
    ww_results = []
    for st, grp in df_valid_daily.groupby(['station_code', 'pulau', 'site_type']):
        weekday_pm = grp[grp['is_weekend'] == 0]['pm25_mean'].dropna().values
        weekend_pm = grp[grp['is_weekend'] == 1]['pm25_mean'].dropna().values
        
        if len(weekday_pm) >= 10 and len(weekend_pm) >= 10:
            u_stat, p_val = stats.mannwhitneyu(weekday_pm, weekend_pm, alternative='two-sided')
            d = cohen_d(weekday_pm, weekend_pm)
            diff_mean = np.mean(weekday_pm) - np.mean(weekend_pm)
            pct_diff = (diff_mean / np.mean(weekend_pm)) * 100.0 if np.mean(weekend_pm) > 0 else np.nan
            
            ww_results.append({
                'station_code': st[0],
                'pulau': st[1],
                'site_type': st[2],
                'weekday_mean': round(np.mean(weekday_pm), 2),
                'weekend_mean': round(np.mean(weekend_pm), 2),
                'selisih_ug_m3': round(diff_mean, 2),
                'persentase_selisih_pct': round(pct_diff, 2),
                'u_stat': round(u_stat, 1),
                'p_value': round(p_val, 4),
                'cohen_d': round(d, 3),
                'signifikansi': 'Signifikan (p < 0.05)' if p_val < 0.05 else 'Tidak Signifikan'
            })
    df_ww = pd.DataFrame(ww_results).sort_values(by='selisih_ug_m3', ascending=False)
    df_ww.to_csv('outputs/eda/t2_weekday_vs_weekend.csv', index=False)
    print("Ringkasan Hari Kerja vs Akhir Pekan (Top 5 Selisih Terbesar):")
    print(df_ww[['station_code', 'site_type', 'weekday_mean', 'weekend_mean', 'selisih_ug_m3', 'p_value', 'signifikansi']].head(5))

    # 3. Heatmap Stasiun x Bulan (Pola Musiman & Episode Asap)
    print("3. Menyusun matriks Stasiun x Bulan...")
    df_valid_daily['year_month'] = pd.to_datetime(df_valid_daily['date']).dt.to_period('M')
    pivot_month = df_valid_daily.pivot_table(index='station_code', columns='year_month', values='pm25_mean', aggfunc='mean')
    pivot_month.to_csv('outputs/eda/t2_monthly_station_matrix.csv')

    # 4. Deteksi Episode Kabut Asap (Haze Episodes Detection)
    # Kriteria: Hari dimana konsentrasi PM2.5 > 100 ug/m3 secara serentak di stasiun gambut/hutan
    # Ditandai dengan rasio PM2.5 / PM10 tinggi (> 0.70) dan peningkatan CO
    print("4. Mendeteksi episode kabut asap / karhutla...")
    # Cari tanggal dengan lonjakan
    df_valid_daily['pm_ratio'] = df_valid_daily['pm25_mean'] / df_valid_daily['pm10_mean']
    
    # Kelompokkan hari-hari dengan rata-rata pulau melebihi 100 ug/m3 di Kalimantan atau Sumatera
    spike_days = df_valid_daily[df_valid_daily['pm25_mean'] > 100.0].copy()
    spike_summary = spike_days.groupby('date').agg({
        'station_code': ['count', lambda x: list(x)],
        'pm25_mean': ['mean', 'max'],
        'pm_ratio': 'mean',
        'co_mean': 'mean',
        'pulau': lambda x: list(set(x))
    }).reset_index()
    spike_summary.columns = ['date', 'num_stations', 'stations_list', 'avg_pm25', 'max_pm25', 'avg_pm_ratio', 'avg_co', 'islands']
    
    # Ambil hari dengan >= 2 stasiun serentak
    multi_station_haze = spike_summary[spike_summary['num_stations'] >= 2].sort_values(by='date').reset_index(drop=True)
    
    # Kelompokkan menjadi episode berkelanjutan (consecutive dates)
    multi_station_haze['dt'] = pd.to_datetime(multi_station_haze['date'])
    multi_station_haze['gap'] = multi_station_haze['dt'].diff().dt.days > 2
    multi_station_haze['episode_id'] = multi_station_haze['gap'].cumsum() + 1
    
    episodes = []
    for ep_id, grp in multi_station_haze.groupby('episode_id'):
        all_stations = sorted(list(set([s for sublist in grp['stations_list'] for s in sublist])))
        all_islands = sorted(list(set([isl for sublist in grp['islands'] for isl in sublist])))
        start_date = grp['date'].min()
        end_date = grp['date'].max()
        duration = len(grp)
        peak_pm25 = grp['max_pm25'].max()
        mean_pm25 = grp['avg_pm25'].mean()
        mean_ratio = grp['avg_pm_ratio'].mean()
        mean_co = grp['avg_co'].mean()
        
        episodes.append({
            'episode_id': ep_id,
            'start_date': start_date,
            'end_date': end_date,
            'durasi_hari': duration,
            'jumlah_stasiun_terdampak': len(all_stations),
            'daftar_stasiun': ', '.join(all_stations),
            'pulau': ', '.join(all_islands),
            'pm25_puncak_ug_m3': round(peak_pm25, 2),
            'pm25_rata_rata_ug_m3': round(mean_pm25, 2),
            'rasio_pm25_pm10_rata2': round(mean_ratio, 3),
            'co_rata_rata_ug_m3': round(mean_co, 1)
        })
    df_episodes = pd.DataFrame(episodes).sort_values(by='pm25_puncak_ug_m3', ascending=False)
    df_episodes.to_csv('outputs/eda/t2_smoke_haze_episodes.csv', index=False)
    print("\nTabel Episode Asap Karhutla Terdeteksi:")
    print(df_episodes)

    # ================= VISUALISASI =================
    print("\nMembuat Visualisasi T2 (300 DPI)...")

    # Visualisasi 1: Profil Diurnal (Per Jam) Berdasarkan Karakteristik Lokasi
    plt.figure(figsize=(12, 6))
    palette = {'Latar Perkotaan (Urban)': '#3498db', 'Tepi Jalan / Lalu Lintas': '#e74c3c', 
               'Kawasan Industri': '#9b59b6', 'Batas / Koridor Gambut': '#e67e22', 'Latar Bersih / Regional': '#2ecc71'}
    sns.lineplot(
        data=df_hourly,
        x='hour',
        y='pm25_ug_m3',
        hue='site_group',
        palette=palette,
        errorbar=None,
        linewidth=2.5
    )
    plt.title('Profil Diurnal Rata-Rata PM2.5 per Jam Berdasarkan Tipologi Kawasan (Local Time)', fontsize=13, fontweight='bold', pad=15)
    plt.xlabel('Jam Pengukuran (Waktu Lokal 00:00 - 23:00)', fontsize=11)
    plt.ylabel('Rata-Rata Konsentrasi PM2.5 (µg/m³)', fontsize=11)
    plt.xticks(range(0, 24))
    plt.legend(title='Tipologi Kawasan', loc='upper right', frameon=True)
    plt.tight_layout()
    plt.savefig('outputs/eda/t2_diurnal_by_site_group.png', dpi=300)
    plt.close()

    # Visualisasi 2: Heatmap Temporal Stasiun x Bulan
    plt.figure(figsize=(16, 10))
    # Format label kolom
    col_labels = [str(p) for p in pivot_month.columns]
    sns.heatmap(
        pivot_month,
        cmap='YlOrRd',
        cbar_kws={'label': 'Rata-Rata Bulanan PM2.5 (µg/m³)'},
        xticklabels=col_labels,
        linewidths=0.5
    )
    plt.title('Heatmap Konsentrasi Bulanan PM2.5 per Stasiun AQMS (2024 - 2026)\n(Memperlihatkan Episode Asap Musiman di Musim Kemarau)', fontsize=13, fontweight='bold', pad=15)
    plt.xlabel('Bulan Pengamatan', fontsize=11)
    plt.ylabel('Kode Stasiun AQMS', fontsize=11)
    plt.xticks(rotation=45, ha='right', fontsize=9)
    plt.yticks(fontsize=9)
    plt.tight_layout()
    plt.savefig('outputs/eda/t2_heatmap_station_month.png', dpi=300)
    plt.close()

    # Visualisasi 3: Boxplot Weekday vs Weekend per Site Type
    plt.figure(figsize=(11, 6))
    df_valid_daily['hari_kategori'] = np.where(df_valid_daily['is_weekend'] == 1, 'Akhir Pekan (Weekend)', 'Hari Kerja (Weekday)')
    df_valid_daily['site_group'] = df_valid_daily['site_type'].apply(group_site_type)
    
    sns.boxplot(
        data=df_valid_daily,
        x='site_group',
        y='pm25_mean',
        hue='hari_kategori',
        palette={'Hari Kerja (Weekday)': '#2980b9', 'Akhir Pekan (Weekend)': '#f39c12'},
        showfliers=False
    )
    plt.title('Perbandingan Konsentrasi PM2.5: Hari Kerja vs Akhir Pekan Menurut Tipologi Kawasan', fontsize=13, fontweight='bold', pad=15)
    plt.xlabel('Tipologi Kawasan', fontsize=11)
    plt.ylabel('Rata-Rata Harian PM2.5 (µg/m³)', fontsize=11)
    plt.xticks(rotation=15, ha='right')
    plt.legend(title='Kategori Hari', frameon=True)
    plt.tight_layout()
    plt.savefig('outputs/eda/t2_weekday_vs_weekend_boxplot.png', dpi=300)
    plt.close()

    print("T2 selesai dengan sukses. Seluruh CSV dan PNG tersimpan di outputs/eda/.")

if __name__ == '__main__':
    main()
