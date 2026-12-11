"""
Script: src/05_eda_t1_spatiotemporal.py
Tujuan: Melakukan analisis spasial & temporal (Tujuan 1):
- Ranking stasiun dan pulau
- Evaluasi Baku Mutu PP 22/2021 (55 ug/m3) & Kategori ISPU Permen LHK 14/2020
- Uji tren Mann-Kendall dan Sen's Slope
- Visualisasi peta sebaran spasial stasiun
"""

import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats

def mann_kendall_test(x):
    """Menghitung statistik Mann-Kendall S, varians, z-score, p-value, dan Sen's slope"""
    x = np.asarray(x, dtype=float)
    x = x[~np.isnan(x)]
    n = len(x)
    if n < 10:
        return np.nan, np.nan, np.nan
    
    # S statistic
    s = 0
    slopes = []
    for k in range(n - 1):
        for j in range(k + 1, n):
            s += np.sign(x[j] - x[k])
            slopes.append((x[j] - x[k]) / (j - k))
            
    # Varians S
    unique_x, counts = np.unique(x, return_counts=True)
    tie_term = np.sum(counts * (counts - 1) * (2 * counts + 5))
    var_s = (n * (n - 1) * (2 * n + 5) - tie_term) / 18.0
    
    if s > 0:
        z = (s - 1) / np.sqrt(var_s)
    elif s < 0:
        z = (s + 1) / np.sqrt(var_s)
    else:
        z = 0.0
        
    p_val = 2.0 * (1.0 - stats.norm.cdf(abs(z)))
    sen_slope = np.median(slopes)
    return z, p_val, sen_slope

def main():
    print("=== T1: ANALISIS KONDISI WAKTU DAN RUANG ===")
    os.makedirs('outputs/eda', exist_ok=True)
    sns.set_theme(style='whitegrid', font='sans-serif')
    
    # Load clean daily data
    df_daily = pd.read_parquet('data/clean/aqms_daily.parquet')
    df_st = pd.read_csv('data/clean/station_master.csv')
    
    # Filter stasiun yang memiliki data valid cukup (eksklusi JMB-02 dari ranking karena 99.5% error)
    df_valid = df_daily[df_daily['meets_75pct_criteria'] == 1].copy()
    
    # 1. Ranking Stasiun Berdasarkan PM2.5
    st_rank = df_valid.groupby(['station_code', 'pulau', 'region_group', 'site_type']).agg({
        'pm25_mean': ['mean', 'median', 'std', 'max', 'count'],
        'exceed_baku_mutu': lambda x: (x == 1).mean() * 100.0,
        'ispu_kategori': lambda x: (x.isin(['Tidak Sehat', 'Sangat Tidak Sehat', 'Berbahaya'])).mean() * 100.0
    }).reset_index()
    
    st_rank.columns = [
        'station_code', 'pulau', 'region_group', 'site_type',
        'pm25_mean', 'pm25_median', 'pm25_std', 'pm25_max', 'valid_days',
        'pct_days_exceed_bm', 'pct_days_unhealthy_ispu'
    ]
    st_rank = st_rank.sort_values(by='pm25_mean', ascending=False).reset_index(drop=True)
    st_rank['rank_pm25'] = range(1, len(st_rank) + 1)
    st_rank.to_csv('outputs/eda/t1_station_ranking.csv', index=False)
    print("\nTop 5 Stasiun Paling Tercemar (PM2.5):")
    print(st_rank[['rank_pm25', 'station_code', 'pulau', 'site_type', 'pm25_mean', 'pct_days_exceed_bm']].head(5))
    
    # 2. Ranking Pulau
    island_rank = df_valid.groupby('pulau').agg({
        'pm25_mean': ['mean', 'median', 'std'],
        'exceed_baku_mutu': lambda x: (x == 1).mean() * 100.0,
        'station_code': 'nunique'
    }).reset_index()
    island_rank.columns = ['pulau', 'pm25_mean', 'pm25_median', 'pm25_std', 'pct_days_exceed_bm', 'num_stations']
    island_rank = island_rank.sort_values(by='pm25_mean', ascending=False).reset_index(drop=True)
    island_rank.to_csv('outputs/eda/t1_island_ranking.csv', index=False)
    print("\nRanking Pulau:")
    print(island_rank)
    
    # 3. Distribusi Kategori ISPU per Pulau
    ispu_dist = pd.crosstab(df_valid['pulau'], df_valid['ispu_kategori'], normalize='index') * 100.0
    ispu_dist = ispu_dist.round(2)
    ispu_dist.to_csv('outputs/eda/t1_ispu_distribution_island.csv')
    print("\nDistribusi Kategori ISPU per Pulau (%):")
    print(ispu_dist)

    # 4. Uji Tren Mann-Kendall + Sen's Slope per Stasiun
    print("\nMenghitung Uji Tren Mann-Kendall...")
    mk_results = []
    # Resample bulanan untuk tren agar tidak terdistorsi autokorelasi lag pendek
    df_valid['dt'] = pd.to_datetime(df_valid['date'])
    df_valid['year_month'] = df_valid['dt'].dt.to_period('M')
    monthly_st = df_valid.groupby(['station_code', 'pulau', 'year_month'])['pm25_mean'].mean().reset_index()
    
    for st, grp in monthly_st.groupby('station_code'):
        grp_sorted = grp.sort_values('year_month')
        vals = grp_sorted['pm25_mean'].values
        z, p, slope = mann_kendall_test(vals)
        trend_label = 'Meningkat Signifikan' if p < 0.05 and slope > 0 else ('Menurun Signifikan' if p < 0.05 and slope < 0 else 'Tidak Ada Tren Signifikan')
        mk_results.append({
            'station_code': st,
            'z_stat': round(z, 3) if not np.isnan(z) else np.nan,
            'p_value': round(p, 4) if not np.isnan(p) else np.nan,
            'sen_slope_ug_per_month': round(slope, 3) if not np.isnan(slope) else np.nan,
            'sen_slope_annual_ug': round(slope * 12.0, 3) if not np.isnan(slope) else np.nan,
            'interpretasi_tren': trend_label
        })
    df_mk = pd.DataFrame(mk_results).sort_values(by='sen_slope_ug_per_month', ascending=False)
    df_mk.to_csv('outputs/eda/t1_mann_kendall_trends.csv', index=False)
    print(df_mk.head(5))
    
    # ================= VISUALISASI =================
    print("\nMembuat Visualisasi T1 (300 DPI)...")
    
    # Visualisasi 1: Bar Chart Ranking Stasiun
    plt.figure(figsize=(14, 8))
    sns.barplot(
        data=st_rank,
        x='pm25_mean',
        y='station_code',
        hue='pulau',
        dodge=False,
        palette='Set2'
    )
    plt.axvline(x=55.0, color='red', linestyle='--', linewidth=2, label='Baku Mutu PP 22/2021 (55 µg/m³)')
    plt.axvline(x=15.0, color='green', linestyle=':', linewidth=2, label='Standar Tahunan PP 22/2021 (15 µg/m³)')
    plt.title('Ranking Rata-Rata Konsentrasi PM2.5 per Stasiun AQMS (2024 - 2026)', fontsize=14, fontweight='bold', pad=15)
    plt.xlabel('Rata-Rata Konsentrasi PM2.5 (µg/m³)', fontsize=12)
    plt.ylabel('Stasiun Pemantau', fontsize=12)
    plt.legend(title='Pulau & Ambang', loc='lower right', frameon=True)
    plt.tight_layout()
    plt.savefig('outputs/eda/t1_station_ranking.png', dpi=300)
    plt.close()
    
    # Visualisasi 2: Peta Sebaran Spasial Stasiun Kualitas Udara (Scatter Map)
    df_map_plot = st_rank.merge(df_st[['station_code', 'latitude_dd', 'longitude_dd', 'nama_sensor']], on='station_code', how='left')
    plt.figure(figsize=(15, 7))
    scatter = plt.scatter(
        df_map_plot['longitude_dd'],
        df_map_plot['latitude_dd'],
        c=df_map_plot['pm25_mean'],
        s=df_map_plot['pct_days_exceed_bm'] * 8 + 60,
        cmap='YlOrRd',
        edgecolors='black',
        alpha=0.85
    )
    cbar = plt.colorbar(scatter)
    cbar.set_label('Rata-rata PM2.5 (µg/m³)', fontsize=11)
    
    # Anotasi nama stasiun kunci
    for idx, r in df_map_plot.iterrows():
        # Beri label pada stasiun kritis / representatif
        if r['pm25_mean'] > 45 or r['pm25_mean'] < 12 or r['pulau'] in ['Papua', 'Sulawesi']:
            plt.annotate(
                r['station_code'],
                (r['longitude_dd'], r['latitude_dd']),
                fontsize=8,
                xytext=(5, 5),
                textcoords='offset points',
                fontweight='semibold'
            )
            
    plt.title('Sebaran Geografis Jaringan Stasiun AQMS di Indonesia & Tingkat Polusi PM2.5\n(Ukuran Titik = % Hari Melebihi Baku Mutu 55 µg/m³)', fontsize=13, fontweight='bold', pad=15)
    plt.xlabel('Bujur (Longitude °E)', fontsize=11)
    plt.ylabel('Lintang (Latitude °S/°N)', fontsize=11)
    plt.xlim(94, 142)
    plt.ylim(-11, 7)
    plt.tight_layout()
    plt.savefig('outputs/eda/t1_spatial_map_aqms.png', dpi=300)
    plt.close()

    # Visualisasi 3: Stacked Bar Kategori ISPU per Pulau
    plt.figure(figsize=(10, 6))
    cat_order = ['Baik', 'Sedang', 'Tidak Sehat', 'Sangat Tidak Sehat', 'Berbahaya']
    available_cats = [c for c in cat_order if c in ispu_dist.columns]
    colors = {'Baik': '#2ecc71', 'Sedang': '#3498db', 'Tidak Sehat': '#f39c12', 'Sangat Tidak Sehat': '#e74c3c', 'Berbahaya': '#2c3e50'}
    sub_colors = [colors[c] for c in available_cats]
    
    ispu_dist[available_cats].plot(kind='bar', stacked=True, color=sub_colors, figsize=(11, 6), edgecolor='black', alpha=0.9)
    plt.title('Distribusi Kategori ISPU (Permen LHK No. 14/2020) Berdasarkan Pulau', fontsize=13, fontweight='bold', pad=15)
    plt.xlabel('Pulau', fontsize=11)
    plt.ylabel('Persentase Hari (%)', fontsize=11)
    plt.legend(title='Kategori ISPU', bbox_to_anchor=(1.02, 1), loc='upper left')
    plt.xticks(rotation=0)
    plt.tight_layout()
    plt.savefig('outputs/eda/t1_ispu_distribution_island.png', dpi=300)
    plt.close()

    print("T1 selesai dengan sukses. Seluruh CSV dan PNG tersimpan di outputs/eda/.")

if __name__ == '__main__':
    main()
