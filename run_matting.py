"""Closed-form alpha matting dari foto dan trimap manual, tanpa mengubah input."""

import argparse
import time
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent


def estimate_matting(image, raw_trimap):
    print('Memuat PyMatting (pemanggilan pertama bisa memerlukan kompilasi)...', flush=True)
    from pymatting import estimate_alpha_cf, estimate_foreground_ml

    print('Menghitung alpha matte...', flush=True)
    alpha = np.clip(estimate_alpha_cf(image, raw_trimap.astype(np.float64) / 255.0), 0, 1)
    print('Mengestimasi warna foreground untuk mengurangi warna latar pada tepi...', flush=True)
    foreground = np.clip(estimate_foreground_ml(image, alpha), 0, 1)
    return alpha, foreground


def save_matting_outputs(out, alpha, foreground):
    out.mkdir(parents=True, exist_ok=True)

    def save(array, filename):
        Image.fromarray(np.rint(np.clip(array, 0, 1) * 255).astype(np.uint8)).save(out / filename)

    np.save(out / 'alpha.npy', alpha)
    save(alpha, 'alpha.png')
    save(np.dstack((foreground, alpha)), 'cutout.png')
    rows, cols = np.indices(alpha.shape)
    checker = np.where(((rows // 20 + cols // 20) % 2)[..., None] == 0, 0.75, 0.95)
    preview = foreground * alpha[..., None] + checker * (1-alpha[..., None])
    save(preview, 'preview.png')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', required=True, help='Nama foto tanpa ekstensi')
    args = parser.parse_args()
    name = args.image
    if Path(name).name != name:
        parser.error('--image harus nama foto, bukan path')
    photo_path = ROOT / 'data/working' / f'{name}.png'
    trimap_path = ROOT / 'data/trimaps' / f'{name}.png'
    for path in (photo_path, trimap_path):
        if not path.is_file():
            parser.error(f'File tidak ditemukan: {path}')
    image = np.array(Image.open(photo_path).convert('RGB'), dtype=np.float64) / 255.0
    raw_trimap = np.array(Image.open(trimap_path).convert('L'))
    if image.shape[:2] != raw_trimap.shape:
        parser.error('Ukuran foto dan trimap berbeda')
    if not np.isin(raw_trimap, [0, 128, 255]).all():
        parser.error('Trimap harus berisi nilai 0, 128, 255 saja')
    if not all(np.any(raw_trimap == value) for value in (0, 128, 255)):
        parser.error('Trimap harus memiliki latar, unknown, dan objek')

    start = time.perf_counter()
    alpha, foreground = estimate_matting(image, raw_trimap)
    out = ROOT / 'results/matting' / name
    save_matting_outputs(out, alpha, foreground)
    elapsed = time.perf_counter() - start
    print(f'Selesai dalam {elapsed:.1f} detik (termasuk import/kompilasi awal).', flush=True)
    print(f'Hasil: {out}')


if __name__ == '__main__':
    main()
