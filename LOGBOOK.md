# Logbook

## 15 Desember 2026 - Pengumpulan data
- Mengambil 10 foto utama, 1 foto acuan, dan 11 foto bukti NRP.
- Menyimpan foto HEIC asli di `data/raw/` sesuai kategorinya.
- Menentukan lima pasangan objek dan latar, lalu mencatatnya di `data/pairs.csv`.

## 15 Desember 2026 - Persiapan pengerjaan lokal
- Memilih pengerjaan lokal dan menyiapkan environment `.venv`.
- Menyiapkan `prepare_data.py` untuk membuat salinan PNG dengan sisi terpanjang 1024 piksel, tanpa mengubah foto asli.
- Menyiapkan `make_trimap.py` untuk menandai objek, latar, dan bagian tepi secara manual.

## 15 Desember 2026 - Percobaan matting pertama
- Membuat trimap manual untuk foto boneka `IMG_1521`.
- Menjalankan closed-form matting melalui `run_matting.py`.
- Proses selesai sekitar 19,8 detik, termasuk pemuatan library dan kompilasi awal.
- Memeriksa hasil pemisahan boneka. Hasilnya sudah cukup baik untuk dilanjutkan ke tahap compositing.
- Menyimpan hasil di `results/matting/IMG_1521/`.


## 15 Desember 2026 - Percobaan alpha blending
- Mencoba alpha blending boneka IMG_1521 pada latar halaman IMG_1547.
- Menyiapkan run_blending.py untuk mengatur ukuran, posisi, dan feathering.
- Render awal berhasil dengan pengaturan default. Posisi dan ukuran akhir masih perlu dipilih.

## 15 Desember 2026 - Perbandingan dan perbaikan warna
- Membandingkan alpha blending dan Poisson pada pasangan pertama; hasil Poisson terlihat kehijauan.
- Mencoba pencocokan warna Lab penuh, tetapi warna boneka ikut berubah mengikuti rumput.
- Mengurangi kekuatan Lab menjadi 25%; warna hijau berkurang dan warna asli boneka lebih terjaga.


## 15 Desember 2026 - Pasangan kedua
- Membuat trimap dan menjalankan matting IMG_1525; hasil pemisahan sudah diperiksa dan cukup baik.
- Mengatur penempatan objek pada latar IMG_1531, lalu menyimpan dan memeriksa hasil blending serta harmonization.
- Melanjutkan pasangan ketiga sampai terakhir


## 22 Desember 2026 - Ablation kekuatan Lab
- Menguji kekuatan Lab 0%, 25%, 50%, dan 100% pada pasangan 5 dengan posisi dan ukuran vas yang sama.
- PSNR tertinggi pada 25%, SSIM tertinggi pada 100%, dan LPIPS terendah pada 50%. Selisih hasil antarnilai kecil.


## 22 Desember 2026 - Penilaian responden
- Merekap 40 suara dari 8 responden pada 5 pasangan. Alpha blending mendapat 24 suara, alpha + Lab 25% mendapat 13, dan Poisson mendapat 3.


## Demo input baru
- Menyiapkan demo yang menerima foto dan mask baru, lalu mengujinya dengan trimap dan mask biner.
