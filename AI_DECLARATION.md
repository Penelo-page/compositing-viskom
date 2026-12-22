# Deklarasi Penggunaan AI

| Kolom | Isi |
|---|---|
| Alat | ChatGPT/Codex 6.1 Sol |
| Tujuan | Memahami ketentuan tugas, menyiapkan skrip pengolahan dan evaluasi, serta membantu merapikan dokumentasi, PPT, dan hasil. |
| Prompt utama | “Jelasin ketentuan tugas visi komputer berikut” |
| Bagian dari AI | Draf skrip `prepare_data.py` (1–48), `make_trimap.py` (1–89), `run_matting.py` (1–70), `run_blending.py` (1–248), `evaluate_composites.py` (1–88), `evaluate_mattes.py` (1–135), `run_ablation.py` (1–111), `build_report_assets.py` (1–182), `run_all.py` (1–64), dan `demo_input.py` (1–136). |
| Yang saya ubah | Saya memilih foto dan pasangan objek–latar, membuat trimap serta anotasi alpha acuan secara manual, dan menyetel ukuran serta posisi objek. Saya mengganti pilihan survei dari Lab penuh menjadi alpha + Lab 25% karena penyesuaian penuh mengubah warna asli objek terlalu jauh. |

## Contoh saran AI yang kurang tepat

AI sempat menyebut harmonization Lab 100% wajib. Saya mengeceknya dengan membaca kembali PDF halaman 5, 13, dan 14. PDF meminta pencocokan mean dan standar deviasi per kanal Lab, pengukuran sebelum–sesudah, dan penilaian responden, tanpa menetapkan angka 100% untuk survei. Saya mempertahankan Lab penuh sebagai pembanding eksperimen dan menggunakan varian 25% dalam survei.
