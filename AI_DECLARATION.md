# Deklarasi Penggunaan AI

| Kolom | Isi |
|---|---|
| Alat | ChatGPT/Codex 6.1 Sol |
| Tujuan | Memahami ketentuan tugas, menyiapkan skrip pengolahan dan evaluasi, serta membantu merapikan dokumentasi, PPT, dan hasil. |
| Prompt utama | “Jelasin ketentuan tugas visi komputer berikut” "Buatkan skrip Python `run_matting.py` untuk memisahkan objek dari latar menggunakan closed-form matting dari PyMatting. Masukannya foto PNG dan trimap yang sudah saya buat manual: hitam untuk latar, putih untuk objek, dan abu-abu untuk area tepi yang belum pasti. Hitung alpha matte dan estimasi warna objek" |
| Bagian dari AI | Draf skrip `prepare_data.py` (1–48), `make_trimap.py` (1–89), `run_matting.py` (1–70), `run_blending.py` (1–248), `evaluate_composites.py` (1–88), `evaluate_mattes.py` (1–135), `run_ablation.py` (1–111), `build_report_assets.py` (1–182), `run_all.py` (1–64), dan `demo_input.py` (1–136). |
| Yang saya ubah | Saya memilih foto dan pasangan objek–latar, membuat trimap serta anotasi alpha acuan secara manual, dan menyetel ukuran serta posisi objek. Saya mengganti pilihan survei dari Lab penuh menjadi alpha + Lab 25% karena penyesuaian penuh mengubah warna asli objek terlalu jauh. |

## Contoh saran AI yang kurang tepat

Skrip awal yang dibantu AI memakai `feather_sigma = 1` sebagai nilai default. Saya cek lagi karena alpha matte dari PyMatting sudah memiliki transparansi bertingkat di tepi, dan blur tambahan bisa membuat detail tipis seperti batang bunga makin samar. Saya akhirnya pakai `sigma = 1` untuk pasangan 1–2 dan `sigma = 0` untuk pasangan 3–5 agar tiga pasangan terakhir memakai alpha matte tanpa blur tambahan.

AI sempat menyebut harmonization Lab 100% wajib. Saya mengeceknya dengan membaca kembali PDF halaman 5, 13, dan 14. PDF meminta pencocokan mean dan standar deviasi per kanal Lab, pengukuran sebelum–sesudah, dan penilaian responden, tanpa menetapkan angka 100% untuk survei. Saya mempertahankan Lab penuh sebagai pembanding eksperimen dan menggunakan varian 25% dalam survei.

AI sempat menyarankan agar saya menyesuaikan posisi foto acuan supaya lebih sejajar dengan hasil komposit. Setelah dicoba, penyesuaian itu menimbulkan area hitam di tepi. Kalau area itu ikut dinilai, skor bisa berubah karena piksel tambahan dari proses penyesuaian. Saya akhirnya memakai foto acuan semula dan mencatat bahwa perbedaan sudut kamera juga bisa memengaruhi PSNR, SSIM, dan LPIPS. Karena itu, saya membaca skor bersama kolase visual.
