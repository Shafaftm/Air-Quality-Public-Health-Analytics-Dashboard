"""
Script: src/09_eda_t5_network.py
Tujuan: Evaluasi kecukupan dan optimasi jaringan stasiun pemantau AQMS (Tujuan 5):
- Jarak Haversine ke stasiun terdekat (nearest neighbor distance)
- Korelasi spasial antar stasiun berdekatan (analisis redundansi)
- Kepadatan stasiun per pulau dan per wilayah
- Identifikasi wilayah prioritas penambahan titik pemantauan baru
- Visualisasi peta jaringan dan radius cakupan (300 DPI)
"""

import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns

def haversine_km(lat1, lon1, lat2, lon2):
    """Menghitung jarak lingkaran besar (great-circle distance) dalam kilometer"""
    R = 6371.0 # Radius bumi dalam km
    phi1, phi2 = np.radians(lat1), np.radians(lat2)
    dphi = np.radians(lat2 - lat1)
    dlambda = np.radians(lon2 - lon1)
    
    a = np.sin(dphi / 2.0)**2 + np.cos(phi1) * np.cos(phi2) * np.sin(dlambda / 2.0)**2
    c = 2.0 * np.arctan2(np.sqrt(a), np.sqrt(1.0 - a))
    return R * c

def main():
    print("=== T5: EVALUASI KECUKUPAN JARINGAN PEMANTAUAN ===")
    os.makedirs('outputs/eda', exist_ok=True)
    sns.set_theme(style='whitegrid', font='sans-serif')

    df_st = pd.read_csv('data/clean/station_master.csv')
    df_daily = pd.read_parquet('data/clean/aqms_daily.parquet')

    # 1. Matriks Jarak Haversine & Nearest Neighbor
    print("1. Menghitung Matriks Jarak Haversine Antar Stasiun...")
    n = len(df_st)
    dist_matrix = np.zeros((n, n))
    
    for i in range(n):
        for j in range(n):
            if i == j:
                dist_matrix[i, j] = 0.0
            else:
                dist_matrix[i, j] = haversine_km(
                    df_st.loc[i, 'latitude_dd'], df_st.loc[i, 'longitude_dd'],
                    df_st.loc[j, 'latitude_dd'], df_st.loc[j, 'longitude_dd']
                )

    df_dist = pd.DataFrame(dist_matrix, index=df_st['station_code'], columns=df_st['station_code']).round(1)
    df_dist.to_csv('outputs/eda/t5_distance_matrix_km.csv')

    # Cari stasiun terdekat (Nearest Neighbor) untuk setiap stasiun
    nn_list = []
    for i in range(n):
        st_code = df_st.loc[i, 'station_code']
        dists = dist_matrix[i, :]
        dists[i] = np.inf # ignore self
        nearest_idx = np.argmin(dists)
        nearest_code = df_st.loc[nearest_idx, 'station_code']
        min_dist = dists[nearest_idx]
        
        nn_list.append({
            'station_code': st_code,
            'nama_sensor': df_st.loc[i, 'nama_sensor'],
            'pulau': df_st.loc[i, 'pulau'],
            'provinsi': df_st.loc[i, 'provinsi_buku'],
            'stasiun_terdekat': nearest_code,
            'provinsi_terdekat': df_st.loc[nearest_idx, 'provinsi_buku'],
            'jarak_terdekat_km': round(min_dist, 1),
            'status_jaringan': 'Padat / Clustered (< 50 km)' if min_dist < 50 else ('Moderat (50 - 250 km)' if min_dist <= 250 else 'Terisolasi (> 250 km)')
        })
    df_nn = pd.DataFrame(nn_list).sort_values(by='jarak_terdekat_km', ascending=False).reset_index(drop=True)
    df_nn.to_csv('outputs/eda/t5_nearest_neighbor_stations.csv', index=False)
    print("Top 5 Stasiun Paling Terisolasi (Jarak Terjauh ke Stasiun Terdekat):")
    print(df_nn.head(5)[['station_code', 'provinsi', 'stasiun_terdekat', 'jarak_terdekat_km', 'status_jaringan']])

    # 2. Korelasi Spasial Antar Stasiun Berdekatan (Analisis Redundansi)
    print("\n2. Analisis Redundansi Spasial Stasiun Berdekatan (< 60 km)...")
    # Pivot PM2.5 harian
    pivot_pm = df_daily.pivot_table(index='date', columns='station_code', values='pm25_mean')
    corr_pm = pivot_pm.corr(method='spearman')
    
    close_pairs = []
    for i in range(n):
        for j in range(i + 1, n):
            d = dist_matrix[i, j]
            if d < 100.0: # Pasangan dalam radius 100 km
                st1 = df_st.loc[i, 'station_code']
                st2 = df_st.loc[j, 'station_code']
                r_val = corr_pm.loc[st1, st2] if st1 in corr_pm.columns and st2 in corr_pm.columns else np.nan
                close_pairs.append({
                    'stasiun_1': st1,
                    'stasiun_2': st2,
                    'wilayah': df_st.loc[i, 'region_group_site'],
                    'jarak_km': round(d, 1),
                    'korelasi_pm25': round(r_val, 3),
                    'evaluasi_redundansi': 'Potensi Redundansi Tinggi (r > 0.85)' if r_val > 0.85 else 'Komplementer / Menangkap Pola Lokal'
                })
    df_close = pd.DataFrame(close_pairs).sort_values(by='jarak_km')
    df_close.to_csv('outputs/eda/t5_spatial_redundancy_pairs.csv', index=False)
    print("Pasangan Stasiun Berdekatan (< 100 km):")
    print(df_close)

    # 3. Kepadatan Stasiun per Pulau & Identifikasi Blank Spots
    print("\n3. Menghitung Kepadatan Jaringan Stasiun per Pulau...")
    island_density = df_st.groupby('pulau').agg({
        'station_code': 'count',
        'provinsi_buku': 'nunique'
    }).reset_index()
    island_density.columns = ['pulau', 'jumlah_stasiun', 'jumlah_provinsi_tercakup']
    
    # Hitung rata-rata jarak nearest neighbor per pulau
    avg_nn_island = df_nn.groupby('pulau')['jarak_terdekat_km'].agg(['mean', 'max']).round(1).reset_index()
    avg_nn_island.columns = ['pulau', 'rata2_jarak_terdekat_km', 'jarak_terjauh_km']
    
    df_network_summary = island_density.merge(avg_nn_island, on='pulau').sort_values(by='rata2_jarak_terdekat_km', ascending=False)
    df_network_summary.to_csv('outputs/eda/t5_network_density_summary.csv', index=False)
    print("Ringkasan Kepadatan Jaringan per Pulau:")
    print(df_network_summary)

    # ================= VISUALISASI =================
    print("\nMembuat Visualisasi T5 (300 DPI)...")

    # Visualisasi 1: Peta Jaringan Pemantauan & Garis Koneksi Nearest Neighbor
    plt.figure(figsize=(16, 8))
    
    # Gambar garis koneksi nearest neighbor
    for idx, r in df_nn.iterrows():
        st1_code = r['station_code']
        st2_code = r['stasiun_terdekat']
        row1 = df_st[df_st['station_code'] == st1_code].iloc[0]
        row2 = df_st[df_st['station_code'] == st2_code].iloc[0]
        plt.plot(
            [row1['longitude_dd'], row2['longitude_dd']],
            [row1['latitude_dd'], row2['latitude_dd']],
            color='darkgray',
            linestyle=':',
            linewidth=1.2,
            zorder=1
        )

    # Scatter titik stasiun berdasarkan status isolasi
    colors = {'Padat / Clustered (< 50 km)': '#2ecc71', 'Moderat (50 - 250 km)': '#3498db', 'Terisolasi (> 250 km)': '#e74c3c'}
    
    for status, grp in df_nn.groupby('status_jaringan'):
        sub_pts = df_st[df_st['station_code'].isin(grp['station_code'])]
        plt.scatter(
            sub_pts['longitude_dd'],
            sub_pts['latitude_dd'],
            s=120,
            color=colors[status],
            edgecolors='black',
            linewidth=1.5,
            label=f"{status} (n={len(sub_pts)})",
            zorder=2
        )

    # Label nama stasiun
    for idx, r in df_st.iterrows():
        plt.annotate(
            r['station_code'],
            (r['longitude_dd'], r['latitude_dd']),
            fontsize=8,
            xytext=(5, 5),
            textcoords='offset points',
            fontweight='bold',
            zorder=3
        )

    plt.title('Evaluasi Spasial Jaringan Stasiun AQMS Indonesia:\nJarak ke Stasiun Terdekat & Kesenjangan Cakupan Wilayah (Blank Spots)', fontsize=13, fontweight='bold', pad=15)
    plt.xlabel('Bujur (Longitude °E)', fontsize=11)
    plt.ylabel('Lintang (Latitude °S/°N)', fontsize=11)
    plt.xlim(94, 142)
    plt.ylim(-11, 7)
    plt.legend(title='Tingkat Kepadatan Jaringan', loc='lower right', frameon=True)
    plt.tight_layout()
    plt.savefig('outputs/eda/t5_network_topology_map.png', dpi=300)
    plt.close()

    # Visualisasi 2: Bar Chart Jarak Terdekat per Stasiun
    plt.figure(figsize=(14, 7))
    sns.barplot(
        data=df_nn,
        x='station_code',
        y='jarak_terdekat_km',
        hue='pulau',
        palette='Set2'
    )
    plt.axhline(y=250.0, color='red', linestyle='--', linewidth=1.5, label='Batas Wilayah Terisolasi (> 250 km)')
    plt.axhline(y=50.0, color='green', linestyle='--', linewidth=1.5, label='Batas Jaringan Padat (< 50 km)')
    plt.title('Jarak ke Stasiun Pemantau Terdekat (Nearest Neighbor Distance) per Stasiun AQMS', fontsize=13, fontweight='bold', pad=15)
    plt.xlabel('Stasiun Pemantau AQMS', fontsize=11)
    plt.ylabel('Jarak ke Stasiun Terdekat (km)', fontsize=11)
    plt.xticks(rotation=45, ha='right', fontsize=9)
    plt.legend(title='Pulau & Ambang', loc='upper right', frameon=True)
    plt.tight_layout()
    plt.savefig('outputs/eda/t5_nearest_neighbor_bar.png', dpi=300)
    plt.close()

    print("T5 selesai dengan sukses. Seluruh CSV dan PNG tersimpan di outputs/eda/.")

if __name__ == '__main__':
    main()
