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

**Pernyataan izin:** [Lengkapi setelah memeriksa apakah ada orang lain yang terlihat dalam seluruh foto. Jika ada, catat izin penggunaan fotonya.]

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

Pipeline lengkap `run_all.py` dan perintah demo input baru masih dalam pengembangan.

## Catatan Pengerjaan

- `HIPOTESIS.md`: dugaan awal sebelum eksperimen.
- `LOGBOOK.md`: catatan kegiatan, hasil, dan langkah-langkah.
- `AI_DECLARATION.md`: deklarasi penggunaan AI yang akan dilengkapi sebelum pengumpulan.