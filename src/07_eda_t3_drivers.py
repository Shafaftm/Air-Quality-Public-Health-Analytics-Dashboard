"""
Script: src/07_eda_t3_drivers.py
Tujuan: Menganalisis faktor-faktor penentu konsentrasi polutan (Tujuan 3):
- Korelasi Spearman polutan vs meteorologi (suhu, kelembapan, kecepatan angin)
- Pemodelan Machine Learning (Gradient Boosting) + Permutation Feature Importance
- Uji Multikolinearitas (VIF)
- Analisis pengaruh spasial: Lalu Lintas & Jarak ke Jalan (n=26 stasiun valid)
- Visualisasi Pollution Rose & Feature Importance (300 DPI)
"""

import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.inspection import permutation_importance
from statsmodels.stats.outliers_influence import variance_inflation_factor

def main():
    print("=== T3: ANALISIS FAKTOR PENENTU POLUSI ===")
    os.makedirs('outputs/eda', exist_ok=True)
    sns.set_theme(style='whitegrid', font='sans-serif')

    df_hourly = pd.read_parquet('data/clean/aqms_hourly_clean.parquet')
    df_st = pd.read_csv('data/clean/station_master.csv')

    df_model = df_hourly.dropna(subset=['pm25_ug_m3', 'temperature_c', 'humidity_pct', 'wind_speed_ms', 'wind_direction_deg']).copy()
    print(f"Total baris jam valid untuk analisis faktor penentu: {len(df_model)}")

    # 1. Korelasi Spearman Polutan vs Cuaca
    print("1. Menghitung Korelasi Spearman...")
    corr_vars = ['pm25_ug_m3', 'pm10_ug_m3', 'so2_ug_m3', 'co_ug_m3', 'no2_ug_m3', 'o3_ug_m3', 'temperature_c', 'humidity_pct', 'wind_speed_ms']
    corr_df = df_model[corr_vars].corr(method='spearman').round(3)
    corr_df.to_csv('outputs/eda/t3_spearman_correlation_matrix.csv')
    print("Korelasi Spearman terhadap PM2.5:")
    print(corr_df['pm25_ug_m3'])

    # 2. Uji Multikolinearitas (VIF - Variance Inflation Factor)
    print("\n2. Menghitung VIF untuk Prediktor Cuaca...")
    vif_features = ['temperature_c', 'humidity_pct', 'wind_speed_ms']
    X_vif = df_model[vif_features].dropna()
    vif_data = pd.DataFrame()
    vif_data["Variabel"] = vif_features
    vif_data["VIF"] = [round(variance_inflation_factor(X_vif.values, i), 2) for i in range(len(vif_features))]
    vif_data.to_csv('outputs/eda/t3_vif_analysis.csv', index=False)
    print("Hasil VIF:")
    print(vif_data)

    # 3. Model Non-Linear (Gradient Boosting) + Permutation Importance
    print("\n3. Melatih Model Gradient Boosting untuk Menilai Pengaruh Relatif...")
    df_merged = df_model.merge(df_st[['station_code', 'distance_to_road_m', 'traffic_intensity_per_h']], on='station_code', how='left')
    
    features = ['temperature_c', 'humidity_pct', 'wind_speed_ms', 'wind_direction_deg', 'hour', 'month', 'is_weekend', 'traffic_intensity_per_h', 'distance_to_road_m']
    X = df_merged[features].fillna(df_merged[features].median())
    y = df_merged['pm25_ug_m3']

    train_mask = df_merged['year'] < 2026
    test_mask = df_merged['year'] >= 2026

    X_train, y_train = X[train_mask], y[train_mask]
    X_test, y_test = X[test_mask], y[test_mask]

    model = HistGradientBoostingRegressor(random_state=42, max_iter=100)
    model.fit(X_train, y_train)

    train_r2 = model.score(X_train, y_train)
    test_r2 = model.score(X_test, y_test)
    print(f"Model Performance: Train R² = {train_r2:.3f}, Test R² = {test_r2:.3f}")

    perm_imp = permutation_importance(model, X_test, y_test, n_repeats=5, random_state=42, scoring='r2')
    df_imp = pd.DataFrame({
        'Fitur': features,
        'Importance_Mean': perm_imp.importances_mean,
        'Importance_Std': perm_imp.importances_std
    }).sort_values(by='Importance_Mean', ascending=False).reset_index(drop=True)
    df_imp.to_csv('outputs/eda/t3_feature_importance.csv', index=False)
    print("Permutation Feature Importance (Top 5):")
    print(df_imp.head(5))

    # 4. Analisis Spasial: Lalu Lintas & Jarak ke Jalan (n=26 stasiun valid)
    print("\n4. Analisis Lintas-Stasiun: Pengaruh Lalu Lintas & Jarak Jalan (n=26)...")
    st_agg = df_merged.groupby('station_code').agg({
        'pm25_ug_m3': 'mean',
        'traffic_intensity_per_h': 'first',
        'distance_to_road_m': 'first',
        'site_type': 'first',
        'pulau': 'first'
    }).reset_index()
    st_agg_valid = st_agg[st_agg['station_code'] != 'AQMS-JMB-02'].dropna()
    
    r_traf, p_traf = stats.spearmanr(st_agg_valid['traffic_intensity_per_h'], st_agg_valid['pm25_ug_m3'])
    r_dist, p_dist = stats.spearmanr(st_agg_valid['distance_to_road_m'], st_agg_valid['pm25_ug_m3'])

    spatial_corr = pd.DataFrame([
        {'Variabel': 'Intensitas Lalu Lintas (kendaraan/jam)', 'Spearman_r': round(r_traf, 3), 'p_value': round(p_traf, 4), 'Keterangan': 'Signifikan positif' if p_traf < 0.05 else 'Tidak signifikan (n=26)'},
        {'Variabel': 'Jarak ke Jalan Raya (meter)', 'Spearman_r': round(r_dist, 3), 'p_value': round(p_dist, 4), 'Keterangan': 'Signifikan negatif' if p_dist < 0.05 else 'Tidak signifikan (n=26)'}
    ])
    spatial_corr.to_csv('outputs/eda/t3_spatial_traffic_distance_effects.csv', index=False)
    print("Korelasi Lintas Stasiun:")
    print(spatial_corr)

    # ================= VISUALISASI =================
    print("\nMembuat Visualisasi T3 (300 DPI)...")

    # Visualisasi 1: Heatmap Korelasi Spearman
    plt.figure(figsize=(10, 8))
    sns.heatmap(corr_df, annot=True, fmt='.2f', cmap='coolwarm', vmin=-1, vmax=1, linewidths=0.5)
    plt.title('Matriks Korelasi Spearman Antara Polutan dan Parameter Cuaca', fontsize=13, fontweight='bold', pad=15)
    plt.tight_layout()
    plt.savefig('outputs/eda/t3_spearman_correlation_heatmap.png', dpi=300)
    plt.close()

    # Visualisasi 2: Feature Importance Bar Chart
    plt.figure(figsize=(10, 6))
    sns.barplot(
        data=df_imp,
        x='Importance_Mean',
        y='Fitur',
        hue='Fitur',
        palette='viridis',
        legend=False
    )
    plt.title('Tingkat Kepentingan Prediktor terhadap Variasi PM2.5\n(Permutation Feature Importance - Out of Time Validation)', fontsize=13, fontweight='bold', pad=15)
    plt.xlabel('Penurunan R² Test Saat Fitur Diacak (Permutation Importance)', fontsize=11)
    plt.ylabel('Variabel Penjelas', fontsize=11)
    plt.tight_layout()
    plt.savefig('outputs/eda/t3_feature_importance.png', dpi=300)
    plt.close()

    # Visualisasi 3: Scatter Plot Lintas Stasiun (Lalu Lintas vs PM2.5)
    plt.figure(figsize=(9, 6))
    sns.regplot(
        data=st_agg_valid,
        x='traffic_intensity_per_h',
        y='pm25_ug_m3',
        scatter_kws={'s': 80, 'alpha': 0.8},
        line_kws={'color': 'crimson', 'linewidth': 2}
    )
    for idx, r in st_agg_valid.iterrows():
        plt.annotate(r['station_code'], (r['traffic_intensity_per_h'], r['pm25_ug_m3']), fontsize=8, xytext=(4, 4), textcoords='offset points')
    plt.title(f'Hubungan Intensitas Lalu Lintas Terhadap Rata-Rata PM2.5 Lintas Stasiun (n={len(st_agg_valid)})\n(Spearman r = {r_traf:.2f}, p = {p_traf:.3f})', fontsize=12, fontweight='bold', pad=15)
    plt.xlabel('Perkiraan Lalu Lintas (kendaraan/jam)', fontsize=11)
    plt.ylabel('Rata-Rata PM2.5 (µg/m³)', fontsize=11)
    plt.tight_layout()
    plt.savefig('outputs/eda/t3_traffic_vs_pm25.png', dpi=300)
    plt.close()

    # Visualisasi 4: Pollution Rose Polar Plot untuk Stasiun Representatif (JKT-01 Gambir)
    print("Membuat Pollution Rose untuk JKT-01...")
    df_jkt1 = df_model[df_model['station_code'] == 'AQMS-JKT-01'].copy()
    if len(df_jkt1) > 0:
        n_bins = 16
        angles = np.linspace(0, 360, n_bins + 1)
        df_jkt1['sector'] = pd.cut(df_jkt1['wind_direction_deg'], bins=angles, labels=False, include_lowest=True)
        avg_pm = df_jkt1.groupby('sector', observed=False)['pm25_ug_m3'].mean().reindex(range(n_bins), fill_value=0.0)

        theta = np.linspace(0, 2*np.pi, n_bins, endpoint=False)
        width = 2*np.pi / n_bins

        fig, ax = plt.subplots(figsize=(8, 8), subplot_kw={'projection': 'polar'})
        ax.set_theta_direction(-1)
        ax.set_theta_zero_location('N')
        bars = ax.bar(theta, avg_pm.values, width=width, bottom=0.0, color='coral', edgecolor='black', alpha=0.8)
        ax.set_title('Pollution Rose: Konsentrasi PM2.5 Rata-Rata Berdasarkan Arah Angin\n(Stasiun JKT-01 Gambir, Jakarta Pusat)', fontsize=12, fontweight='bold', pad=20)
        plt.tight_layout()
        plt.savefig('outputs/eda/t3_pollution_rose_jkt01.png', dpi=300)
        plt.close()

    print("T3 selesai dengan sukses. Seluruh CSV dan PNG tersimpan di outputs/eda/.")

if __name__ == '__main__':
    main()
