# Panduan Lengkap Memahami & Menjelaskan Proyek 2 (Dari Nol sampai Siap Tanya-Jawab Dosen)

Dokumen ini disusun dengan **Teknik Feynman**: setiap konsep dijelaskan dengan **analogi sehari-hari yang sederhana**, lalu langsung dikunci dengan **definisi teknis dan angka nyata** dari kode yang kita jalankan—sehingga tidak ada *gray zone* (pemahaman yang mengambang) saat ditanya dosen atau anggota kelompok.

---

## 1. Gambaran Besar: Apa yang Sebenarnya Kita Bangun?

Bayangkan kamu punya 3 kedai kopi (*Hell's Kitchen*, *Astoria*, *Lower Manhattan*). Setiap hari ratusan orang datang membeli kopi, teh, dan roti. Semua transaksi dicatat mesin kasir dalam satu file besar (`Coffee_Shop_Sales.csv`, berisi **149.116 transaksi** selama 6 bulan: `2023-01-01` s.d. `2023-06-30`).

Tugas kita di **Proyek 2** adalah menjawab dua pertanyaan bisnis:
1. **Halaman 1 Dashboard (*Business Overview*):** *"Selama 6 bulan kemarin, kondisi bisnis kita seperti apa?"* (Total omzet, jumlah transaksi, cabang paling ramai, jam paling sibuk, kategori paling laku).
2. **Halaman 2 Dashboard (*Analytics & Insights — Sales Forecasting*):** *"Bulan depan (Juli 2023) kira-kira laku berapa, model tebakan mana yang paling akurat, dan kapan kita harus pesan stok ulang ke suplier?"*

Hubungannya dengan **Proyek 1 (SaaS F&B)**:
Di Proyek 1, aplikasi kita punya fitur **Alert Stok Minimum & 1-Click Reorder** ke suplier. Angka kapan harus *reorder* itu tidak boleh dikarang—**Proyek 2 inilah otak matematikanya** yang menghitung prediksi penjualan dan titik *reorder* (*Reorder Point*).

---

## 2. Kamus Istilah Wajib (Analogi + Definisi Presisi)

### A. Istilah Data & Validasi
* **Time-Series (Data Runtut Waktu):** Data yang urutannya berdasarkan waktu (hari ke-1, hari ke-2, ..., hari ke-181). Berbeda dengan data acak, di *time-series* **urutan tidak boleh diacak** karena penjualan hari ini dipengaruhi oleh penjualan kemarin dan minggu lalu.
* **Data Leakage (Kebocoran Data):** Kesalahan fatal saat model "mengintip" jawaban masa depan waktu latihan.
  * *Contoh analogi:* Kamu latihan soal ujian pakai kunci jawaban yang sudah ditempel di soal, lalu saat ujian betulan nilaimu hancur.
  * *Cara kita mencegahnya:* Kita membagi data secara kronologis (**Out-of-Time Split**): **Januari–Mei 2023 (151 hari)** murni untuk melatih model, dan **Juni 2023 (30 hari)** disembunyikan sebagai "ujian" (*holdout test set*).
* **Walk-Forward Cross-Validation (TimeSeriesSplit):** Alih-alih menguji model hanya di satu bulan (Juni), kita juga menguji model di **3 jendela waktu berbeda** di dalam data latih (masing-masing 14 hari ke depan) dengan data latih yang terus bertambah (*expanding window*). Tujuannya memastikan model tidak cuma "kebetulan hoki" di bulan Juni, tapi memang stabil (*robust*).

### B. Istilah Metrik Error (Cara Mengukur Seberapa Pintar Model)
Semua metrik error mengukur selisih antara **Nilai Asli (`y`)** dan **Tebakan Model (`ŷ`)**. Semakin kecil angkanya, semakin akurat modelnya.
* **MAE (*Mean Absolute Error*):** Rata-rata kesalahan mutlak per hari.
  * *Rumus:* `MAE = (1 / n) × Σ |y - ŷ|`
  * *Artinya di data kita:* MAE Ridge Regression = **$319.66/hari**. Artinya rata-rata tebakan omzet harian kita meleset sekitar $319 dari omzet asli (padahal omzet harian rata-rata sekitar $5.500).
* **RMSE (*Root Mean Squared Error*):** Akar dari rata-rata kuadrat error. Karena error-nya dikuadratkan dulu sebelum dirata-rata, **error yang besar dihukum lebih berat**. Jika RMSE jauh lebih besar daripada MAE, berarti ada beberapa hari di mana tebakan meleset cukup jauh.
* **WAPE (*Weighted Absolute Percentage Error*):** Total seluruh kesalahan mutlak dibagi total seluruh penjualan asli, dikali 100%.
  * *Rumus:* `WAPE = (Σ |y - ŷ| / Σ |y|) × 100%`
  * *Kenapa WAPE lebih bagus dari MAPE untuk bisnis?* Karena di WAPE, hari yang omzetnya besar punya bobot lebih besar daripada hari yang sepi, dan tidak akan error/tak terhingga jika ada hari yang penjualannya `0`. WAPE Ridge Regression kita = **5.76%** (artinya akurasi agregat ~94.24%).
* **MAPE (*Mean Absolute Percentage Error*):** Rata-rata persentase error per hari: `MAPE = (1 / n) × Σ (|y - ŷ| / |y|) × 100%`.

### C. Istilah Bisnis & Inventori
* **Prediction Interval (80% & 95% PI):** Rentang batas atas dan batas bawah di sekitar garis prediksi. Prediksi tunggal (*point forecast*) hampir pasti tidak tepat 100% sampai ke koma; maka kita beri "koridor aman" tempat nilai asli kemungkinan besar akan jatuh (80% atau 95% keyakinan).
* **Safety Stock (Stok Pengaman):** Stok cadangan ekstra di gudang untuk berjaga-jaga kalau tiba-tiba pembeli membludak atau kiriman suplier terlambat.
* **Reorder Point (ROP):** Titik jumlah stok di mana pemilik **harus segera memesan ulang** ke suplier agar stok tidak keburu habis selama menunggu barang datang (*lead time*).

---

## 3. Bedah Kode File demi File (Line-by-Line Logic)

### File 1: `src/01_data_cleaning_eda.py` — Membersihkan & Menyiapkan Data

1. **Membaca & Audit Data Mentah (`load_and_clean_data`):**
   * `df_raw = pd.read_csv(raw_path)` membaca 149.116 baris dan 11 kolom.
   * Mengecek `isnull().sum()`, `duplicated().sum()`, `transaction_id` duplikat, serta memastikan tidak ada `transaction_qty <= 0` atau `unit_price <= 0`. Hasil audit: data bersih sempurna (0 null, 0 duplikat, 0 nilai negatif).
2. **Parsing Tanggal (`format="%d-%m-%Y"`):**
   * Di file CSV mentah, tanggal ditulis sebagai teks `"01-01-2023"` sampai `"30-06-2023"`. Jika tidak di-parse ke tipe `datetime` dengan format `hari-bulan-tahun`, komputer akan mengurutkan `"31-05-2023"` setelah `"30-06-2023"` (salah urutan abjad!).
3. **Feature Engineering (Membuat Kolom Baru yang Berguna):**
   * `df["total_revenue"] = (df["transaction_qty"] * df["unit_price"]).round(2)` → Menghitung uang yang masuk per baris transaksi.
   * `day_of_week`, `is_weekend`, `hour`, `time_of_day` → Untuk melihat pola hari kerja vs akhir pekan dan jam sibuk (*Morning 06–10*, *Midday 11–14*, *Afternoon 15–17*, *Evening 18–21*).
4. **Agregasi Harian & `reindex(full_range)` (`build_daily_overall`):**
   * Data transaksi kasir dikelompokkan per tanggal (`groupby("transaction_date")`) menjadi 1 baris per hari.
   * `pd.date_range(min, max, freq="D")` lalu `reindex(full_range).fillna(0.0)`: ini wajib dalam *time-series* untuk memastikan **tidak ada tanggal yang bolong** di kalender (terbukti lengkap 181 hari berturut-turut).

---

### File 2: `src/02_sales_forecasting_models.py` — Otak Prediksi & Evaluasi

#### A. Fitur yang Dibuat untuk Model Machine Learning (`make_calendar_features` & `build_ml_training_frame`)
Model ML seperti *Ridge* dan *LightGBM* tidak otomatis mengerti konsep "hari Senin" atau "minggu lalu". Jadi kita terjemahkan waktu menjadi angka:
1. **`t` (Tren Waktu):** Angka `0, 1, 2, ..., 180` (berapa hari sejak `2023-01-01`). Ini membantu model menangkap tren naik atau turun jangka panjang.
2. **Fitur Siklikal Fourier (`dow_sin`, `dow_cos`, `dom_sin`, `dom_cos`):**
   * *Analogi Feynman:* Hari dalam seminggu itu berputar seperti jam (Minggu dekat dengan Senin, bukan jauh seperti angka 6 dan 0). Dengan mengubah hari menjadi koordinat lingkaran (`sin` dan `cos`), model tahu bahwa Minggu (`6`) bersebelahan dengan Senin (`0`), dan akhir bulan bersebelahan dengan awal bulan berikutnya.
3. **Fitur Lag (`lag_1`, `lag_2`, `lag_3`, `lag_7`, `lag_14`):**
   * `lag_1` = omzet kemarin; `lag_7` = omzet di hari yang sama minggu lalu (misal Senin lalu).
4. **Fitur Rolling (`roll_mean_7`, `roll_std_7`, `roll_mean_14`):**
   * Rata-rata omzet 7 hari & 14 hari terakhir, plus standar deviasi omzet 7 hari terakhir — semuanya dihitung dari data **sebelum hari yang ditebak** (`.shift(1)` dipakai agar hari ini tidak ikut dihitung—mencegah *data leakage*!).

#### B. Recursive Multi-Step Forecasting (`recursive_ml_forecast`)
Saat memprediksi 30 hari ke depan (misal 1–30 Juni), untuk tanggal 1 Juni kita punya `lag_1` asli (31 Mei). Tapi untuk tanggal 2 Juni, kita **tidak boleh** mengintip data asli 1 Juni! Jadi model memasukkan **hasil tebakannya sendiri** untuk 1 Juni sebagai `lag_1` untuk menebak 2 Juni, dan seterusnya berantai sampai 30 hari. Inilah cara simulasi dunia nyata yang jujur.

#### C. Penjelasan 6 Model yang Dibandingkan
1. **Seasonal Naive (7d) — Baseline:**
   * *Cara kerja:* Menebak omzet Senin depan = persis omzet Senin minggu lalu.
   * *Hasil:* **WAPE 14.20%**. Ini patokan minimum; model yang lebih canggih wajib mengalahkan angka ini.
2. **Holt-Winters Exponential Smoothing (ETS):**
   * *Analogi:* Seperti merangkum tren dan pola mingguan dengan memberi bobot lebih besar pada data terbaru dibanding data lama.
   * *Hasil:* Bagus di CV (`9.77%`), tapi di bulan Juni (`14.62%`) agak meleset karena tren kenaikan Juni sedikit berubah kecepatannya.
3. **SARIMAX (Weekly, `seasonal_periods=7`):**
   * *Cara kerja:* Model statistik klasik yang menggabungkan *AutoRegressive* (hubungan dengan hari lalu), *Integrated* (selisih/differencing agar stabil), dan *Moving Average* (koreksi error masa lalu) plus komponen musiman 7 harian. Kita memilih kombinasi orde terbaik otomatis berdasarkan nilai **AIC** terendah.
   * *Hasil:* **WAPE 13.31%**.
4. **Ridge Regression (Model Terbaik Kita!):**
   * *Analogi Feynman:* Bayangkan menarik satu garis lurus tren yang miring ke atas, lalu menambahkan gelombang naik-turun untuk hari Senin–Minggu dan awal–akhir bulan. Kata *"Ridge"* berarti ada rem pengaman (*L2 regularization*, `alpha=10.0`) supaya model tidak terlalu agresif bereaksi terhadap satu hari yang kebetulan sangat ramai/sepi (*overfitting*), dan `StandardScaler()` menyamakan skala semua fitur sebelum dihitung.
   * *Hasil:* **WAPE 5.76% (Revenue)** dan **5.32% (Quantity)** — terbaik di Holdout Test maupun di Walk-Forward CV (`8.47%`).
5. **LightGBM Regressor:**
   * *Cara kerja:* Kumpulan ratusan pohon keputusan (*decision trees*) yang belajar berurutan memperbaiki kesalahan pohon sebelumnya.
   * *Hasil:* **WAPE 8.90%** (peringkat 2).
   * *Insight Penting untuk Dosen — **Kenapa Ridge Mengalahkan LightGBM?*** Model berbasis pohon (*tree*) hanya bisa memprediksi nilai di dalam rentang angka yang pernah ia lihat saat latihan (*ceiling effect*). Karena penjualan kedai kopi kita terus **tumbuh naik menembus rekor baru** dari bulan ke bulan, *Ridge Regression* bisa mengekstrapolasi tren naik tersebut dengan mulus, sedangkan *LightGBM* tertahan oleh nilai maksimum di data latih!
6. **Robust Ensemble (Top-3):**
   * *Cara kerja:* Menggabungkan 3 model terbaik di Cross-Validation (`Ridge`, `Holt-Winters`, `SARIMAX`) dengan bobot berbanding terbalik dengan error CV-nya (`1 / CV_WAPE`). Ini berguna sebagai jaring pengaman (*hedge*) agar tidak bergantung pada satu keluarga model saja.

#### D. Menghitung Prediction Interval (`80%` & `95%`)
* Kita mengukur standar deviasi kesalahan (*residual std*, `σ`) model terbaik pada periode uji Juni 2023.
* Untuk 80% keyakinan, batas atas/bawahnya adalah: `ŷ ± 1.2816 × σ × √(1 + 0.015 × h)`.
* Untuk 95% keyakinan, pengalinya adalah `1.9600`.
* Faktor `√(1 + 0.015 × h)` membuat koridor ketidakpastian **sedikit melebar** semakin jauh hari yang diprediksi (`h = 0 ... 29`), karena menebak 30 hari lagi pasti lebih tidak pasti daripada menebak besok.

#### E. Menghitung Safety Stock & Reorder Point (`forecast_subseries`)
Untuk setiap kategori produk (*Coffee*, *Tea*, *Bakery*, *Drinking Chocolate*, *Flavours*), kita asumsikan waktu tunggu suplier (*lead time*, `L`) = **2 hari** dan target ketersediaan barang (*service level*) = **95%** (`z = 1.645`):
* `Safety Stock = z × σ_error × √L`
* `Reorder Point (ROP) = (Rata-rata Forecast Harian × L) + Safety Stock`
* *Contoh nyata pada kategori **Coffee**:* Rata-rata proyeksi harian = **731.9 unit**, Safety Stock = **168 unit**, maka **ROP = 1.631 unit**. Artinya, begitu stok bahan kopi di sistem SaaS (Proyek 1) turun menyentuh angka setara **1.631 porsi**, sistem langsung mengirim alert *"Klik untuk Reorder ke Suplier"*.
* **Dari porsi ke bahan baku:** kolom tambahan `rop_2d_lead_*` pada CSV mengonversi ROP porsi langsung ke kebutuhan bahan (Coffee 1.631 porsi ≈ **29,4 kg biji kopi + 97,9 L susu**) memakai `CATEGORY_BOM` — estimasi edukatif per unit menu; di SaaS Proyek 1 angka ini diganti resep bahan asli per menu.

---

### File 3: `src/03_generate_charts.py` & `dashboard/app.py`
* `03_generate_charts.py` menghasilkan 5 gambar PNG di `outputs/charts/` (untuk ditempel langsung di PPT) serta 1 file HTML interaktif mandiri (`outputs/Dashboard_BI_Proyek2_Standalone.html`) yang bisa dibuka di browser mana saja **tanpa install Python maupun koneksi internet** (plotly.js tertanam di file), kini lengkap dengan **tabel metrik error (MAE/RMSE/WAPE)** dan **tabel Safety Stock & Reorder Point**.
* `dashboard/app.py` adalah aplikasi **Streamlit 2 Halaman** yang memenuhi seluruh syarat `Proyek Akhir BI 2026.pdf`:
  * **Halaman 1 (*Business Overview*):** Filter tanggal/toko/kategori, 4 KPI utama, tren harian + *7-Day Moving Average*, bar chart bulanan, perbandingan antar cabang, kategori produk, dan pola jam sibuk.
  * **Halaman 2 (*Analytics & Insights*):** Tabel perbandingan 6 model, grafik interaktif *Actual vs Forecast* Juni 2023, grafik prediksi 30 hari Juli 2023 dengan koridor 80% & 95%, tabel proyeksi per toko, tabel *Safety Stock & Reorder Point* per kategori, serta ringkasan rekomendasi bisnis.

---

## 4. Simulasi Pertanyaan Kritis Dosen & Cara Menjawabnya

1. **Dosen:** *"Datanya tahun 2023, sekarang sudah 2026. Memangnya valid?"*
   * **Jawab:** *"Secara metodologi time-series valid, Pak/Bu, karena kami memprediksi bulan berikutnya secara berurutan (Jan–Mei untuk menguji Juni, lalu memprediksi Juli 2023) sebagai studi kasus historis untuk membuktikan arsitektur modelnya (WAPE 5.76%). Dalam implementasi nyata SaaS Proyek 1 di tahun 2026, pipeline ini akan di-retrain secara rolling menggunakan data transaksi 3–6 bulan terbaru dari masing-masing UMKM."*
2. **Dosen:** *"Kenapa tidak pakai Deep Learning atau kenapa Ridge Regression bisa mengalahkan LightGBM?"*
   * **Jawab:** *"Data harian selama 181 hari tergolong medium-small time series dengan tren pertumbuhan linear yang kuat. Model berbasis pohon seperti LightGBM punya keterbatasan ekstrapolasi di atas nilai maksimum data latih (ceiling effect), sedangkan Ridge Regression dengan fitur tren, Fourier siklikal, dan lag mampu mengekstrapolasi tren naik secara akurat tanpa overfitting."*
3. **Dosen:** *"Kenapa pakai WAPE, bukan hanya MAPE atau R²?"*
   * **Jawab:** *"Untuk forecasting penjualan bisnis, WAPE lebih representatif karena memberi bobot proporsional sesuai volume omzet harian dan tahan terhadap nilai penjualan nol, sesuai juga dengan metrik yang disarankan di panduan tugas (MAE/RMSE/WAPE)."*
4. **Dosen:** *"Dari mana muncul angka Reorder Point 1.631 unit untuk Coffee?"*
   * **Jawab:** *"Dari hasil forecast rata-rata harian Juli sebesar 731.9 unit/hari dikali lead time suplier 2 hari (1.464 unit), lalu ditambah Safety Stock sebesar 168 unit yang dihitung dari standar deviasi error model pada tingkat layanan 95% (z = 1.645)."*
