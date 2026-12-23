---
name: tableau-twbx-qa
description: >-
  Audit, build, and QA Python-generated Tableau .twb/.twbx workbooks. Use this
  skill whenever creating, updating, reviewing, or debugging a Tableau workbook
  generator script, verifying exported data marts for Tableau, or validating
  dashboard storytelling, visual consistency, and Tableau Desktop XML compliance.
---

# Tableau `.twbx` Build & QA Guide

Panduan terstandar untuk membangun, mengaudit, dan memvalidasi workbook Tableau
(`.twb` / `.twbx`) yang dihasilkan melalui skrip Python agar data akurat,
visual konsisten, alur storytelling terjaga, dan file terbuka bersih di Tableau
Desktop tanpa error DTD/XML.

---

## 1. Aturan Data & Logika

Pastikan seluruh prasyarat data di bawah ini sudah dihitung di SQL/Python
sebelum masuk ke generator `.twbx`:

1. **Deduplikasi Market Basket Pairs (Undirected):**
   - Normalisasi pasangan item secara terurut (`item_a < item_b`) sebelum
     agregasi agar pasangan `(A, B)` dan `(B, A)` tidak terhitung ganda.
   - Batasi tampilan chart/tabel (mis. Top 10 atau Top 12 berdasarkan
     co-occurrence / lift / revenue proxy) agar pas di kanvas tanpa scrollbar
     internal.
2. **Standardisasi Label Geografis & Short Label:**
   - Petakan kode negara/wilayah non-standar ke nama tampilan yang konsisten
     (contoh: `EIRE` -> `Ireland`) di kolom display (`country_display`), sambil
     tetap mempertahankan nilai mentah (`country`) untuk audit.
   - Sediakan kolom `short_label` (ringkas, mis. maks. 28 karakter) untuk sumbu
     chart produk/entitas panjang, dan tampilkan nama penuh (`canonical_description`)
     di tooltip.
3. **Pemisahan Penanda Periode Parsial:**
   - Tambahkan kolom boolean/status eksplisit (mis. `is_partial_period` dan
     `period_status`, contoh: `2011-12` = `Partial (s.d. 9 Des)`) pada mart time
     series.
   - Bedakan periode parsial secara visual (hollow/dashed marker atau warna
     pembeda) disertai anotasi/keterangan eksplisit agar pembaca tidak salah
     menafsirkan penurunan ujung grafik sebagai penurunan performa riil.
   - Pada cohort retention heatmap, kecualikan atau tandai aktivitas bulan
     parsial serta beri catatan eksplisit untuk left-censored cohort (mis.
     `2009-12`) dan right-censored tail.
4. **KPI Card Wajib Berkekonteks (Anti KPI Yatim):**
   - Setiap KPI card harus menyertakan pembanding/delta, target, atau konteks
     cakupan (mis. YoY %, MoM delta, rate tanpa outlier, atau proporsi
     teridentifikasi), bukan angka tunggal berdiri sendiri.
   - Pre-compute seluruh delta dan angka callout di SQL/Python dari sumber
     database yang sama agar angka banner, KPI card, dan grafik selalu 100%
     rekonsiliasi (selisih 0).

---

## 2. Konsistensi Visual & Layout

1. **Kontrak Design Token & Palet Semantik Lintas Chart:**
   - Kunci satu tabel warna (design tokens) di awal skrip generator.
   - Terapkan pemetaan warna semantik yang identik di seluruh chart yang
     membagikan dimensi sama, khususnya segmen RFM:
     - `Champions` = warna utama/aksen kuat (mis. Navy / Royal Blue gelap).
     - `Loyal Customers` / `Potential Loyalist` = turunan aksen primer/sekunder
       (mis. Royal Blue / Teal).
     - `At Risk` / status peringatan & outlier = warna alert (Amber / Merah).
     - `Hibernating` / `Others` / baseline = warna netral (Slate / Abu-abu).
2. **Format Tanggal & Hierarki Banner:**
   - Seragamkan format periode/tanggal lintas semua chart dan tooltip (mis.
     `YYYY-MM`).
   - Pisahkan **Judul Utama** (takeaway/kesimpulan) dengan **Subtitle**
     (konteks angka/cakupan) pada baris dan ukuran/warna font berbeda di dalam
     banner agar tidak bertabrakan atau terpotong.
   - Gunakan font UI yang bersih (mis. `Segoe UI`) dengan ukuran font integer
     (hindari desimal seperti `9.5` karena ditolak schema XML Tableau).
3. **Fixed Desktop Canvas & Clean Container:**
   - Gunakan fixed desktop canvas (mis. `1366x768` atau `1440x900`) untuk semua
     dashboard dan storyboard agar posisi elemen stabil saat presentasi.
   - Minimalkan border tebal; ganti dengan kontras latar kanvas tipis (mis.
     `#f3f5f8`), kartu putih (`#ffffff`) ber-border halus (`1px solid #e2e8f0`),
     dan padding/margin konsisten.
   - Sembunyikan (`hidden='true'`) worksheet pendukung yang sudah tertanam di
     dashboard agar tab navigasi bawah tetap bersih.

---

## 3. Aturan Teknis XML Tableau (Anti-Error `D2E8DA72` & Blank Sheet)

Saat membangkitkan `.twb` XML dari Python, wajib penuhi aturan DTD berikut:

- **Schema & Metadata:** Setiap `<datasource>` wajib memiliki `<cols><map>`,
  `<metadata-records>`, `<column>`, dan `<layout>` lengkap dengan atribut
  `dim-percentage` dan `measure-percentage`.
- **Dependencies:** Setiap `<worksheet>` wajib mendeklarasikan seluruh
  `<column>` dan `<column-instance>` yang dipakai pada `<rows>`, `<cols>`,
  `<encodings>`, `<filter>`, `<sort>`, dan `<reference-line>` di dalam
  `<datasource-dependencies>` (jika tidak, sheet akan tampil putih kosong).
- **Urutan Elemen `<view>`:** `datasources` -> `datasource-dependencies` ->
  `filter` (harus sebelum `sort`) -> `sort` -> `aggregation`. Gunakan
  `<sort class='computed' ... />` (bukan `<computed-sort>`).
- **Reference Line:** Setiap `<reference-line>` wajib menyertakan
  `value-column='...'` termasuk saat `formula='constant'`.
- **Escaping & Tipe Data:** Escape karakter `&`, `<`, `>` pada seluruh teks
  judul/caption (`&amp;`, `&lt;`, `&gt;`), dan pastikan seluruh `fontsize`
  bernilai bilangan bulat.
- **Dashboard Window:** Setiap `<window class='dashboard'>` wajib berisi
  `<viewpoints>`, `<active id='-1' />`, dan `<device-preview visible='false' />`.

---

## 4. Checklist QA & Validasi `.twbx`

Jalankan audit berikut setiap kali `.twbx` dibangun ulang:

### A. Validasi Otomatis (Wajib Lolos di Skrip Build / Test)
- [ ] **Verifikasi Extract / Data Source:** Semua file CSV/extract yang
  direferensikan di `<datasource>` benar-benar dikemas di dalam arsip `.twbx`
  (folder `Data/...`) dan header CSV cocok 1:1 dengan deklarasi kolom XML.
- [ ] **Anti Double Counting & Join Trap:** Setiap worksheet memakai satu mart
  teragregasi dengan grain yang sesuai; tidak ada join many-to-many yang
  menggandakan metrik (`gross_sales`, `orders`, `customers`). Rekonsiliasi
  total terhadap database sumber (selisih = `0.00`).
- [ ] **Validasi XML & Integritas Paket:** File `.twb` lolos parsing
  `xml.etree.ElementTree.fromstring()` tanpa error, dan ukuran `.twbx` wajar.
- [ ] **Test Suite Proyek:** Seluruh unit test dan data quality test proyek
  tetap lulus (`pytest`, linter `ruff`).

### B. Validasi Visual & Alur Cerita (Di Tableau Desktop)
- [ ] **Urutan Alur Cerita:** Tab/Storyboard mengikuti urutan naratif:
  1. `Overview` (Executive KPI + Tren + Komposisi Pasar)
  2. `Pareto` (Konsentrasi Produk 80/20 + Top Products + Top Basket Pairs)
  3. `RFM / Retention` (Nilai & Jumlah Pelanggan per RFM + Cohort Heatmap)
  4. `Geo / Cancel` (Pasar Ekspor Internasional + Tren & Outlier Pembatalan)
- [ ] **Anti Label Terpotong & Anti Scrollbar:** Tidak ada judul, subtitle,
  angka KPI, label sumbu, atau nama kategori yang terpotong (`...`) dan tidak
  ada scrollbar internal yang tidak perlu pada panel kartu.
- [ ] **Kontras & Keterbacaan:** Anotasi periode parsial, garis referensi 80%,
  dan kotak rekomendasi terbaca jelas dalam <30 detik tanpa membingungkan
  pembaca.

---

## 5. Batas Otomasi Python XML vs. Finishing Manual Tableau Desktop

Saat mereview hasil build, pisahkan secara jujur item yang bisa diotomasi di
skrip Python dari item yang lebih aman diselesaikan manual di Tableau Desktop:

- **Bisa Diotomasi di Python (Termasuk Workaround):**
  - Struktur data mart, pre-computed KPI delta, deduplikasi basket, dan pemetaan
    `country_display` / `short_label` / `is_partial_period`.
  - Palet warna semantik, layout fixed canvas, header 3-tingkat, filter global,
    reference line, dan Storyboard navigation.
  - *Workaround opsional:* auto-generate gambar background canvas PNG
    (`1440x900`) menggunakan Pillow/SVG untuk efek visual kartu (rounded corners,
    drop shadow, left accent bar) lalu menyematkannya ke dashboard jika sheet
    diset transparan; serta membuat worksheet sparkline terpisah atau
    calculated field khusus periode parsial (`is_partial_period`).
- **Sebaiknya Finishing Manual di Tableau Desktop:**
  - `Fit -> Entire View` dan penyembunyian label sumbu/legend minor sesuai
    render runtime Tableau Desktop.
  - Kotak anotasi mengambang dengan garis panah (`Annotate -> Mark/Area`) yang
    sangat sensitif terhadap koordinat layar dan DTD XML.
  - Dual-axis dashed/hollow trailing segment dan kurva halus (spline tidak
    didukung native di Tableau).
