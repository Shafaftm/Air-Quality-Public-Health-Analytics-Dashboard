"""
Script: src/08_eda_t4_health.py
Tujuan: Evaluasi dampak kesehatan terhadap kelompok rentan (Tujuan 4):
- Distribusi hitungan kasus & rasio varians/rata-rata (overdispersi)
- Tingkat kasus per kapasitas tempat tidur rumah sakit
- Pola mingguan (day of week) dan musiman
- Korelasi silang efek jeda (Lag 0-7 hari)
- Pemodelan GLM Poisson / Negative Binomial: Estimasi Relative Risk (RR) per 10 ug/m3 PM2.5 beserta 95% CI
- Perbandingan kerentanan Balita vs Lansia
"""

import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
import statsmodels.api as sm
import statsmodels.formula.api as smf

def main():
    print("=== T4: EVALUASI DAMPAK KESEHATAN & KERENTANAN ===")
    os.makedirs('outputs/eda', exist_ok=True)
    sns.set_theme(style='whitegrid', font='sans-serif')

    df_analytic = pd.read_parquet('data/clean/analytic_daily.parquet')
    df_st = pd.read_csv('data/clean/station_master.csv')

    print(f"Total baris analitik harian: {len(df_analytic)}")

    # 1. Distribusi Kasus Kesehatan & Uji Overdispersi (Var / Mean Ratio)
    print("1. Menghitung Distribusi Kasus & Rasio Overdispersi...")
    outcomes = ['resp_admissions_under5', 'resp_admissions_over60', 'asthma_emergency_cases', 'copd_admissions', 'resp', 'cvd', 'death']
    
    overdisp_list = []
    for out in outcomes:
        s = df_analytic[out].dropna()
        m = s.mean()
        v = s.var()
        ratio = v / m if m > 0 else np.nan
        overdisp_list.append({
            'outcome': out,
            'mean': round(m, 3),
            'variance': round(v, 3),
            'var_mean_ratio': round(ratio, 3),
            'tipe_distribusi': 'Overdispersi (Gunakan NegBin)' if ratio > 1.2 else 'Equidispersi (Poisson)'
        })
    df_overdisp = pd.DataFrame(overdisp_list)
    df_overdisp.to_csv('outputs/eda/t4_health_overdispersion.csv', index=False)
    print("Hasil Overdispersi:")
    print(df_overdisp)

    # 2. Tingkat Kasus per Kapasitas Tempat Tidur (Rate per Bed)
    print("\n2. Menghitung Tingkat Kasus per 100 Tempat Tidur...")
    # Gabungkan dengan kapasitas tempat tidur
    df_analytic = df_analytic.merge(df_st[['hospital_id', 'kapasitas_tempat_tidur', 'nama_rumah_sakit', 'kelas_faskes']], on='hospital_id', how='left')
    
    df_analytic['rate_resp_per_100_beds'] = (df_analytic['resp'] / df_analytic['kapasitas_tempat_tidur']) * 100.0
    df_analytic['rate_cvd_per_100_beds'] = (df_analytic['cvd'] / df_analytic['kapasitas_tempat_tidur']) * 100.0
    df_analytic['rate_death_per_100_beds'] = (df_analytic['death'] / df_analytic['kapasitas_tempat_tidur']) * 100.0

    bed_stats = df_analytic.groupby(['hospital_id', 'nama_rumah_sakit', 'kelas_faskes']).agg({
        'kapasitas_tempat_tidur': 'first',
        'resp': 'mean',
        'rate_resp_per_100_beds': 'mean',
        'cvd': 'mean',
        'rate_cvd_per_100_beds': 'mean',
        'death': 'mean',
        'rate_death_per_100_beds': 'mean'
    }).round(2).reset_index()
    bed_stats.to_csv('outputs/eda/t4_hospital_rates_per_bed.csv', index=False)
    print(bed_stats.head(5))

    # 3. Pola Mingguan dan Musiman
    print("\n3. Menghitung Pola Mingguan dan Musiman...")
    if 'dow' not in df_analytic.columns:
        df_analytic['dow'] = df_analytic['dow_hlt'] if 'dow_hlt' in df_analytic.columns else df_analytic['dow_aqms']
    dow_stats = df_analytic.groupby('dow')[outcomes].mean().loc[['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']].round(2)
    dow_stats.to_csv('outputs/eda/t4_weekly_pattern.csv')
    
    season_stats = df_analytic.groupby('musim')[outcomes].mean().round(2)
    season_stats.to_csv('outputs/eda/t4_seasonal_pattern.csv')
    print("Pola Mingguan (Rata-Rata Kasus):")
    print(dow_stats[['resp', 'cvd', 'death']])

    # 4. Analisis Efek Jeda (Lag 0 - 7 Hari) via Cross-Correlation Spearman
    print("\n4. Menghitung Korelasi Silang Efek Jeda (Lag 0-7 hari)...")
    lag_cols = ['pm25_mean'] + [f'pm25_lag_{i}' for i in range(1, 8)]
    
    lag_corr_matrix = []
    for lag_idx, col in enumerate(lag_cols):
        row_dict = {'lag_hari': lag_idx}
        for out in outcomes:
            sub = df_analytic.dropna(subset=[col, out])
            r, p = stats.spearmanr(sub[col], sub[out])
            row_dict[out] = round(r, 4)
        lag_corr_matrix.append(row_dict)
        
    df_lag_corr = pd.DataFrame(lag_corr_matrix)
    df_lag_corr.to_csv('outputs/eda/t4_lag_correlation_spearman.csv', index=False)
    print("Korelasi Spearman per Hari Lag (PM2.5 vs Outcomes):")
    print(df_lag_corr[['lag_hari', 'resp_admissions_under5', 'resp_admissions_over60', 'asthma_emergency_cases', 'death']])

    # 5. Pemodelan GLM Quasi-Poisson / Negative Binomial: Estimasi Relative Risk (RR)
    # Model: log(E[Y]) = beta0 + beta1 * (PM25 / 10) + Temp + DewPoint + dow + TimeTrend + C(hospital_id)
    print("\n5. Estimasi Model GLM Poisson / Quasi-Poisson (RR per 10 ug/m3 PM2.5)...")
    # Siapkan data lengkap
    glm_df = df_analytic.dropna(subset=['pm25_mean', 'temp_c', 'dptp_c', 'time']).copy()
    glm_df['pm25_per_10'] = glm_df['pm25_mean'] / 10.0
    glm_df['time_trend'] = glm_df['time'] / 365.25 # tahunan

    # Lakukan estimasi untuk masing-masing outcome pada Lag 0, Lag 1, Lag 2, Lag 3
    rr_results = []
    for target_out in ['resp_admissions_under5', 'resp_admissions_over60', 'asthma_emergency_cases', 'copd_admissions', 'resp', 'cvd', 'death']:
        for lag in [0, 1, 2, 3]:
            predictor = 'pm25_per_10' if lag == 0 else f'pm25_lag_{lag}'
            if lag > 0:
                glm_df[f'pm25_lag_{lag}_10'] = glm_df[f'pm25_lag_{lag}'] / 10.0
                pred_col = f'pm25_lag_{lag}_10'
            else:
                pred_col = 'pm25_per_10'
                
            formula = f"{target_out} ~ {pred_col} + temp_c + dptp_c + C(dow) + time_trend + C(hospital_id)"
            sub_glm = glm_df.dropna(subset=[target_out, pred_col, 'temp_c', 'dptp_c', 'time_trend'])
            
            try:
                # Fit Poisson GLM
                mod = smf.glm(formula=formula, data=sub_glm, family=sm.families.Poisson()).fit()
                # Scale SE for overdispersion (Quasi-Poisson)
                scale = np.sqrt(mod.pearson_chi2 / mod.df_resid)
                coef = mod.params[pred_col]
                se = mod.bse[pred_col] * max(1.0, scale)
                
                rr = np.exp(coef)
                ci_low = np.exp(coef - 1.96 * se)
                ci_high = np.exp(coef + 1.96 * se)
                p_val = 2.0 * (1.0 - stats.norm.cdf(abs(coef / se)))
                
                rr_results.append({
                    'outcome': target_out,
                    'lag_hari': lag,
                    'koefisien_beta': round(coef, 4),
                    'standard_error': round(se, 4),
                    'relative_risk_RR': round(rr, 4),
                    'rr_ci_low': round(ci_low, 4),
                    'rr_ci_high': round(ci_high, 4),
                    'p_value': round(p_val, 4),
                    'signifikansi': 'Signifikan (p < 0.05)' if p_val < 0.05 else 'Tidak Signifikan'
                })
            except Exception as e:
                print(f"Error modeling {target_out} lag {lag}: {e}")
                
    df_rr = pd.DataFrame(rr_results)
    df_rr.to_csv('outputs/eda/t4_glm_relative_risk_pm25.csv', index=False)
    print("\nHasil Relative Risk (RR) per 10 ug/m3 PM2.5 pada Lag 0:")
    print(df_rr[df_rr['lag_hari'] == 0][['outcome', 'relative_risk_RR', 'rr_ci_low', 'rr_ci_high', 'p_value', 'signifikansi']])

    # ================= VISUALISASI =================
    print("\nMembuat Visualisasi T4 (300 DPI)...")

    # Visualisasi 1: Forest Plot Perbandingan Kerentanan Balita vs Lansia (RR per 10 ug/m3)
    plt.figure(figsize=(9, 5))
    vulnerable_rr = df_rr[df_rr['outcome'].isin(['resp_admissions_under5', 'resp_admissions_over60'])].copy()
    labels = {'resp_admissions_under5': 'Balita (<5 Tahun)', 'resp_admissions_over60': 'Lansia (>60 Tahun)'}
    vulnerable_rr['label'] = vulnerable_rr['outcome'].map(labels)

    for idx, (label, grp) in enumerate(vulnerable_rr.groupby('label')):
        color = '#e74c3c' if 'Balita' in label else '#3498db'
        plt.errorbar(
            grp['lag_hari'] + (idx * 0.1 - 0.05),
            grp['relative_risk_RR'],
            yerr=[grp['relative_risk_RR'] - grp['rr_ci_low'], grp['rr_ci_high'] - grp['relative_risk_RR']],
            fmt='o-',
            capsize=4,
            label=label,
            color=color,
            linewidth=2
        )
    plt.axhline(y=1.0, color='gray', linestyle='--', linewidth=1.5)
    plt.title('Perbandingan Risiko Relatif (Relative Risk) Rawat Inap Respirasi:\nBalita (<5 Tahun) vs Lansia (>60 Tahun) per Peningkatan 10 µg/m³ PM2.5', fontsize=12, fontweight='bold', pad=15)
    plt.xlabel('Efek Jeda Waktu / Lag (Hari Setelah Paparan)', fontsize=11)
    plt.ylabel('Relative Risk (RR) dan 95% Confidence Interval', fontsize=11)
    plt.xticks(range(4))
    plt.legend(title='Kelompok Rentan', frameon=True)
    plt.tight_layout()
    plt.savefig('outputs/eda/t4_vulnerability_under5_vs_over60.png', dpi=300)
    plt.close()

    # Visualisasi 2: Heatmap Efek Jeda Lag 0-7 Hari terhadap Semua Outcome
    plt.figure(figsize=(10, 6))
    lag_pivot = df_lag_corr.set_index('lag_hari')[outcomes].T
    outcome_labels = {
        'resp_admissions_under5': 'ISPA Balita (<5 Thn)',
        'resp_admissions_over60': 'ISPA Lansia (>60 Thn)',
        'asthma_emergency_cases': 'Kasus Darurat Asma (IGD)',
        'copd_admissions': 'Rawat Inap PPOK/COPD',
        'resp': 'Total Rawat Inap Respirasi',
        'cvd': 'Penyakit Kardiovaskular',
        'death': 'Total Kematian'
    }
    lag_pivot.index = lag_pivot.index.map(outcome_labels)
    sns.heatmap(lag_pivot, annot=True, fmt='.3f', cmap='Reds', cbar_kws={'label': 'Korelasi Spearman (r)'}, linewidths=0.5)
    plt.title('Korelasi Silang Konsentrasi PM2.5 terhadap Dampak Kesehatan (Lag 0 - 7 Hari)', fontsize=12, fontweight='bold', pad=15)
    plt.xlabel('Lag Hari Setelah Paparan (Hari ke-0 s/d Hari ke-7)', fontsize=11)
    plt.ylabel('Kategori Dampak Kesehatan', fontsize=11)
    plt.tight_layout()
    plt.savefig('outputs/eda/t4_lag_cross_correlation_heatmap.png', dpi=300)
    plt.close()

    print("T4 selesai dengan sukses. Seluruh CSV dan PNG tersimpan di outputs/eda/.")

if __name__ == '__main__':
    main()
