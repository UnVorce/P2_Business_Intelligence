# P2_Business_Intelligence — Sales & Demand Forecasting (F&B)

Proyek 2 Mata Kuliah **Business Intelligence (2026)** — Kelompok 7.

**Topik:** *Sales & Demand Forecasting untuk Optimalisasi Stok Bahan Baku dan Penentuan Titik Reorder pada Bisnis F&B*

## Ringkasan Hasil
* **Dataset:** *Maven Analytics Coffee Shop Sales* (`149.116` transaksi, `181` hari berturut-turut Jan–Jun 2023, `3` lokasi toko).
* **Model Terbaik:** **Ridge Regression** dengan fitur tren, Fourier siklikal, lag, dan rolling statistics (validasi *out-of-time* Juni 2023 & *3-fold walk-forward CV* tanpa *data leakage*):
  * **Revenue Forecasting:** `WAPE 5.76%` | `MAE $319.66/hari` | `RMSE $398.37/hari` (mengungguli *LightGBM* `8.90%` dan *Seasonal Naive* `14.20%`).
  * **Quantity Forecasting:** `WAPE 5.32%` | `MAE 90.36 unit/hari`.
* **Proyeksi 30 Hari (Juli 2023):** `$181,847.14` (`+9.2%` vs Juni 2023) dan `55.773` unit permintaan, lengkap dengan rekomendasi *Safety Stock* dan *Reorder Point* per kategori — plus kolom `rop_2d_lead_*` yang mengonversi porsi ke **kebutuhan bahan baku** (BOM estimasi: gr biji kopi, ml susu, dst.).
* **Dashboard Standalone:** `outputs/Dashboard_BI_Proyek2_Standalone.html` kini **offline penuh** (plotly.js tertanam, tanpa internet) dan memuat tabel metrik MAE/RMSE/WAPE + tabel reorder point.

## Struktur Direktori
```text
├── data/
│   ├── raw/                 # Dataset awal (Coffee_Shop_Sales.csv)
│   └── processed/           # Dataset bersih, agregasi harian, metrik & hasil forecast
├── src/
│   ├── 01_data_cleaning_eda.py
│   ├── 02_sales_forecasting_models.py
│   └── 03_generate_charts.py
├── dashboard/
│   └── app.py               # Dashboard BI interaktif 2 halaman (Streamlit + Plotly)
├── outputs/
│   ├── charts/              # 5 grafik PNG resolusi tinggi untuk PPT
│   └── Dashboard_BI_Proyek2_Standalone.html
├── PRESENTASI_PROYEK_2.md   # Materi 11 slide PPT Proyek 2
├── menjelaskan_part2.md     # Panduan teknis & konseptual (Feynman)
└── requirements.txt
```

## Cara Menjalankan
1. Install dependensi:
   ```bash
   pip install -r requirements.txt
   ```
2. Jalankan pipeline (opsional, hasil olahan sudah tersedia di `data/processed/`):
   ```bash
   python src/01_data_cleaning_eda.py
   python src/02_sales_forecasting_models.py
   python src/03_generate_charts.py
   ```
3. Buka Dashboard BI Interaktif:
   ```bash
   streamlit run dashboard/app.py
   ```
   Atau buka langsung `outputs/Dashboard_BI_Proyek2_Standalone.html` di browser.
