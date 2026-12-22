# Tugas CPMK 4 — Visi Komputer

Tugas individu computational photography, Institut Teknologi Sepuluh Nopember.

## Identitas

- Nama : **Sitti Aminah**
- NRP : **5054241041**
- Track : **M — Matting & Compositing**

## Penugasan NRP

Tiga digit terakhir NRP : **041**.

- **D1 = 1 (ganjil):** Track M — Matting & Compositing.
- **D2 = 4 (4 mod 3 = 1):** Poisson blending `cv2.NORMAL_CLONE` sebagai pembanding alpha blending dengan feathering.
- **D3 = 0 (0 mod 2 = 0):** Closed-form matting dengan trimap buatan sendiri.
- **Harmonization:** pencocokan mean dan standar deviasi per kanal Lab.

## Data dan Izin Foto

Data terdiri dari 10 foto utama, 1 foto acuan, dan 11 foto pendamping NRP serta tanggal. Foto HEIC asli beserta EXIF disimpan di `data/raw/`; pasangan objek dan latar tercatat di `data/pairs.csv`.

**Pernyataan izin:** Semua foto diambil sendiri di rumah. Tidak ada orang lain yang terlihat dalam foto, sehingga izin pihak lain tidak diperlukan.

## Cara Menjalankan

Untuk instalasi pertama:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Pada terminal baru, aktifkan kembali environment dengan `source .venv/bin/activate`.

Untuk mencoba matting satu foto:

```bash
python prepare_data.py
python make_trimap.py --image IMG_1521
python run_matting.py --image IMG_1521
```

Di editor trimap: `1` = objek, `2` = latar, `3` = unknown, `[`/`]` = ukuran kuas, `U` = undo, `S` = simpan, `Q` = keluar. Simpan trimap sebelum menjalankan matting.

Salinan PNG tersedia di `data/working/`, trimap di `data/trimaps/`, dan hasil pemisahan di `results/matting/IMG_1521/`. Jangan mengubah ukuran salinan PNG setelah membuat trimap.

Untuk mengatur posisi dan ukuran objek pada pasangan pertama:

```bash
python run_blending.py --pair 1
```

Geser slider, lalu tekan `S` untuk menyimpan dan `Q` untuk keluar. Hasil alpha blending, Poisson, dan harmonization tersimpan di `results/blending/pair_1/`; pengaturan penempatan tersimpan di `data/placements/pair_1.json`.

Untuk menghasilkan ulang dengan pengaturan tersimpan tanpa membuka editor:

```bash
python run_blending.py --pair 1 --render
```

Opsi `--lab-strength` mengatur kekuatan harmonization parsial dari 0 sampai 1, misalnya `--lab-strength 0.25`. Hasil harmonization penuh tetap disimpan sebagai pembanding.

Ganti nama foto dan ID pasangan sesuai `data/pairs.csv`. Setiap objek harus memiliki trimap dan hasil matting sebelum menjalankan blending.

## Reproduksi Hasil

Dari folder repo, setelah memasang dependensi:

```bash
python run_all.py
```

Perintah ini membuat ulang salinan kerja dari `data/raw/`, lalu menjalankan matting, blending, harmonization, evaluasi metrik, ablation, dan pembuatan gambar serta rekap survei di `results/`. Trimap, pengaturan penempatan, anotasi alpha acuan, dan jumlah suara adalah masukan yang sudah disimpan di `data/`. Bobot LPIPS diunduh saat diperlukan dan disimpan di cache lokal `.venv/`.

## Demo Input Baru

```bash
python demo_input.py --image "foto-baru.jpg" --mask "mask-baru.png"
```

Gunakan PNG dengan hitam untuk latar dan putih untuk objek. Trimap juga boleh memuat abu-abu (127 atau 128) untuk wilayah tepi. Ukuran mask harus sesuai foto setelah orientasi EXIF atau ukuran salinan kerja yang dipakai. Mask biner otomatis dibuat menjadi trimap. Latar default adalah foto halaman `IMG_1547.HEIC`; gunakan `--background "latar-baru.jpg"` jika ada latar lain.

Hasil ada di `results/demo_input/`. Buka `cutout.png`, `comparison.png`, dan `improvement_comparison.png`. Untuk menunjukkan perubahan parameter, jalankan ulang dengan `--lab-strength 0.5` (penyesuaian warna) atau `--feather-sigma 3` (kelembutan tepi). Pakai `--out "results/demo-variasi"` jika ingin menyimpan percobaan baru di folder lain.

## Catatan Pengerjaan

- `HIPOTESIS.md`: dugaan awal sebelum eksperimen.
- `LOGBOOK.md`: catatan kegiatan, hasil, dan langkah-langkah.
- `AI_DECLARATION.md`: deklarasi penggunaan AI yang akan dilengkapi sebelum pengumpulan.