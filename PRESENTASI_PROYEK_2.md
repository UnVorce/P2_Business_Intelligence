# Materi Presentasi Proyek 2 — Analisis Data & Dashboard BI (Kelompok 7)

> Disusun sesuai struktur wajib **11 Slide PPT Proyek 2** pada `acuanAwal/Proyek Akhir BI 2026.pdf`.

---

## Slide 1: Cover dan Judul Analisis
* **Judul:** *Sales & Demand Forecasting untuk Optimalisasi Stok Bahan Baku dan Penentuan Titik Reorder pada Bisnis F&B*
* **Kelompok 7** — Mata Kuliah Business Intelligence 2026
* **Keterkaitan dengan Proyek 1:** Mendukung modul *Alert Stok & 1-Click Reorder* pada platform SaaS F&B.

---

## Slide 2: Latar Belakang dan Masalah Bisnis
* **Masalah:** Bisnis F&B (kafe/warung/katering) menghadapi fluktuasi permintaan harian yang tinggi. Tanpa prediksi penjualan yang akurat, pemilik sering mengalami *stockout* (kehilangan omzet) pada jam/hari ramai atau *overstock* (bahan mudah rusak/basi).
* **Pertanyaan Bisnis yang Dijawab:**
  1. Bagaimana kondisi dan tren penjualan bisnis secara umum (per bulan, lokasi toko, kategori, dan jam sibuk)?
  2. Model *forecasting* mana yang paling akurat dan stabil (*robust*) untuk memprediksi penjualan & permintaan item harian?
  3. Berapa proyeksi penjualan 30 hari ke depan dan berapa ambang batas *Safety Stock* serta *Reorder Point* (ROP) per kategori?

---

## Slide 3: Dataset dan Deskripsi Variabel
* **Sumber Dataset Awal:** *Maven Analytics — Coffee Shop Sales Dataset* (publik, file: `data/raw/Coffee_Shop_Sales.csv`).
* **Ukuran Data:** **149.116 baris transaksi** dan **11 kolom asli**, mencakup **181 hari berturut-turut** (`2023-01-01` s.d. `2023-06-30`) di **3 lokasi toko** (*Hell's Kitchen*, *Astoria*, *Lower Manhattan*).
* **Variabel Penting:**
  * `transaction_id`, `transaction_date`, `transaction_time` (identitas & waktu transaksi)
  * `transaction_qty`, `unit_price` (kuantitas & harga satuan)
  * `store_location` (lokasi cabang), `product_category`, `product_type`, `product_detail` (hierarki produk)

---

## Slide 4: Data Cleaning & Preprocessing
* **Audit Kualitas Data (`01_data_cleaning_eda.py`):**
  * Missing values: **0** | Duplikat baris / ID transaksi: **0** | Qty/harga tidak valid (≤ 0): **0**.
* **Tahapan Preprocessing & Feature Engineering:**
  1. Parsing `transaction_date` (`%d-%m-%Y`) dan penggabungan ke `transaction_datetime`.
  2. Standardisasi teks (`strip` spasi berlebih pada nama toko/kategori).
  3. Pembuatan variabel turunan: `total_revenue = transaction_qty * unit_price`, `year_month`, `day_of_week`, `is_weekend`, `hour`, dan `time_of_day`.
  4. Agregasi *time-series* harian kontinu (`daily_sales_overall.csv`, `daily_sales_by_store.csv`, `daily_sales_by_category.csv`) dari `2023-01-01` hingga `2023-06-30` (181 hari).

---

## Slide 5: Metode Analisis / Algoritma (*Robust Forecasting Pipeline*)
* **Strategi Validasi Anti-Leakage (`02_sales_forecasting_models.py`):**
  * **Out-of-Time Holdout Split:** Train (Jan–Mei 2023, 151 hari) vs Test (Jun 2023, 30 hari).
  * **3-Fold Walk-Forward Cross-Validation** pada data latih (horizon 14 hari per fold) untuk menguji stabilitas model.
  * Model ML menggunakan *recursive multi-step forecasting* (fitur lag 1, 2, 3, 7, 14, rolling mean 7 & 14 hari + rolling std 7 hari — semuanya di-*shift(1)* anti-leakage, serta fitur kalender & Fourier mingguan/bulanan).
* **6 Model yang Dibandingkan:**
  1. *Seasonal Naive (7d)* — Baseline mingguan
  2. *Holt-Winters Exponential Smoothing (ETS)* — Trend + seasonal aditif 7 hari
  3. *SARIMAX (Weekly)* — Pemilihan orde terbaik berdasarkan AIC
  4. *Ridge Regression* — Regresi linear terregularisasi dengan fitur tren, Fourier, lag, & rolling
  5. *LightGBM Regressor* — Gradient boosting tree
  6. *Robust Ensemble (Top-3)* — Rata-rata tertimbang berdasarkan *inverse CV WAPE*

---

## Slide 6: Hasil Analisis & Perbandingan Model
* **Evaluasi Revenue Forecasting (Test Set Juni 2023):**

| Model | MAE ($) | RMSE ($) | WAPE (%) | MAPE (%) | CV WAPE (%) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Ridge Regression (Terbaik)** | **319.66** | **398.37** | **5.76%** | **5.93%** | **8.47%** |
| LightGBM Regressor | 494.17 | 545.22 | 8.90% | 8.77% | 12.01% |
| Robust Ensemble (Top-3) | 562.64 | 639.77 | 10.14% | 9.85% | 9.68% |
| SARIMAX (Weekly) | 738.41 | 825.14 | 13.31% | 12.88% | 11.16% |
| Seasonal Naive (7d) | 787.81 | 979.75 | 14.20% | 13.82% | 12.85% |
| Holt-Winters (ETS) | 811.51 | 908.83 | 14.62% | 14.09% | 9.77% |

* **Quantity Forecasting (Demand):** *Ridge Regression* juga terbaik dengan **WAPE 5.32%** (MAE **90.36 unit/hari** vs Seasonal Naive **13.08%**).
* **Mengapa Ridge Unggul?** Data memiliki tren pertumbuhan naik yang konsisten disertai pola musiman mingguan/bulanan; Ridge mengekstrapolasi tren secara mulus tanpa batas atas (*ceiling effect*) seperti model berbasis pohon (*tree*).
* *Gunakan grafik:* `outputs/charts/02_model_comparison.png` dan `outputs/charts/03_actual_vs_forecast_test.png`.

---

## Slide 7: Tampilan Dashboard Halaman 1 — *Business Overview*
* Menampilkan ringkasan kondisi bisnis Januari–Juni 2023:
  * **Total Revenue:** `$698,812.33` | **Total Transaksi:** `149,116` | **Total Item Terjual:** `214,470`
  * Tren harian & *7-Day Moving Average* menunjukkan kenaikan konsisten dari Januari ke Juni.
  * Perbandingan 3 cabang relatif seimbang (*Hell's Kitchen* tertinggi dengan 50.735 transaksi).
  * Kategori dominan: *Coffee*, *Tea*, dan *Bakery*.
* *Gunakan grafik:* `outputs/charts/01_business_overview.png` atau demo langsung `dashboard/app.py`.

---

## Slide 8: Tampilan Dashboard Halaman 2 — *Analytics & Insights*
* Menampilkan hasil *Sales Forecasting* 30 hari ke depan (1–30 Juli 2023) beserta *80% & 95% Prediction Interval*:
  * **Proyeksi Revenue Juli 2023:** **`$181,847.14`** (rata-rata **`$6,061.57/hari`**, naik **+9.2%** dibanding aktual Juni sebesar `$166,485.88`).
  * **Proyeksi Permintaan Item Juli 2023:** **`55,773 unit`** (rata-rata **`1,859.1 unit/hari`**).
* *Gunakan grafik:* `outputs/charts/04_future_30d_forecast.png` dan `outputs/charts/05_category_reorder_points.png`.

---

## Slide 9: Insight Utama yang Ditemukan
1. **Akurasi Tinggi & Terbukti Stabil:** *Ridge Regression* memangkas error *WAPE* lebih dari setengahnya dibanding *baseline* (`5.76%` vs `14.20%` untuk revenue; `5.32%` vs `13.08%` untuk kuantitas).
2. **Pertumbuhan Permintaan Berkelanjutan:** Permintaan diproyeksikan tumbuh **+9.2%** di bulan Juli 2023, sehingga stok bahan baku tidak boleh lagi mengacu pada rata-rata bulan-bulan awal.
3. **Konsentrasi Permintaan:** Tiga kategori utama (*Coffee*, *Tea*, *Bakery*) menyumbang mayoritas volume harian, dengan kebutuhan proyeksi Juli masing-masing **21.958**, **17.007**, dan **6.193 unit**.

---

## Slide 10: Rekomendasi Keputusan / Tindakan Bisnis
1. **Terapkan Reorder Point (ROP) Berbasis Forecast (Lead Time 2 Hari, Service Level 95%):**
   * **Coffee:** Safety Stock `168 unit` → **Reorder Point `1.631 unit`** (rata-rata 731,9 unit/hari).
   * **Tea:** Safety Stock `121 unit` → **Reorder Point `1.255 unit`** (rata-rata 566,9 unit/hari).
   * **Bakery:** Safety Stock `44 unit` → **Reorder Point `457 unit`** (rata-rata 206,4 unit/hari).
   * **Drinking Chocolate:** Safety Stock `47 unit` → **Reorder Point `322 unit`**.
   * **Konversi ke Bahan Baku:** kolom `rop_2d_lead_*` di `category_reorder_recommendations.csv` mengonversi ROP porsi ke kebutuhan bahan memakai BOM estimasi per unit — mis. Coffee 1.631 porsi ≈ **29,4 kg biji kopi + 97,9 L susu** (di SaaS Proyek 1 diganti resep asli per menu).
2. **Integrasi ke SaaS Proyek 1:** Angka ROP ini menjadi pemicu otomatis fitur *Alert Stok Minimum & 1-Click Reorder* ke suplier.
3. **Penjadwalan Shift & Persiapan Dapur:** Prioritaskan *prep* bahan baku sebelum pukul **07:00** untuk mengantisipasi lonjakan transaksi pagi.

---

## Slide 11: Kesimpulan
* Pipeline *Sales Forecasting* berhasil dibangun menggunakan data transaksi nyata (**149.116 baris**) dengan validasi *out-of-time* dan *walk-forward CV* yang ketat.
* Model terpilih (**Ridge Regression**) memberikan error sangat rendah (**WAPE 5.76%** revenue, **5.32%** kuantitas) dan menghasilkan proyeksi 30 hari ke depan serta rekomendasi *Safety Stock* & *Reorder Point* yang siap langsung dipakai untuk pengambilan keputusan operasional F&B.

---

## Cara Menjalankan Dashboard Saat Presentasi
1. **Opsi 1 — Dashboard Interaktif Lengkap (Streamlit):**
   ```powershell
   streamlit run dashboard/app.py
   ```
2. **Opsi 2 — Langsung Buka di Browser (Tanpa Server, Tanpa Internet):**
   Buka file `outputs/Dashboard_BI_Proyek2_Standalone.html` di Chrome/Edge — plotly.js tertanam di dalam file (offline penuh), sudah memuat **tabel metrik MAE/RMSE/WAPE** dan **tabel Safety Stock & Reorder Point**.
