"""Buat salinan PNG untuk bekerja; foto HEIC asli tidak diubah."""

import argparse
import csv
from pathlib import Path

from PIL import Image, ImageOps
from pillow_heif import register_heif_opener

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--max-side', type=int, default=1024)
    args = parser.parse_args()
    if args.max_side < 200:
        parser.error('--max-side minimal 200 piksel')
    register_heif_opener()
    with (ROOT / 'data/pairs.csv').open(newline='') as stream:
        pairs = list(csv.DictReader(stream))
    output = ROOT / 'data/working'
    output.mkdir(parents=True, exist_ok=True)
    for pair in pairs:
        for role in ('foreground', 'background', 'reference'):
            relative = pair[role].strip()
            if not relative:
                continue
            source = ROOT / 'data' / relative
            target = output / (source.stem + '.png')
            with Image.open(source) as original:
                image = ImageOps.exif_transpose(original).convert('RGB')
                image.thumbnail((args.max_side, args.max_side), Image.Resampling.LANCZOS)
                # Normalisasi profil warna agar angka RGB konsisten untuk pengolahan.
                profile = original.info.get('icc_profile')
                if profile:
                    import io
                    from PIL import ImageCms
                    image = ImageCms.profileToProfile(
                        image, ImageCms.ImageCmsProfile(io.BytesIO(profile)),
                        ImageCms.createProfile('sRGB'), outputMode='RGB')
                image.save(target)
            print(f'{source.name} -> {target.relative_to(ROOT)} ({image.width}x{image.height})')
    print('Selesai. Salinan PNG tersedia di data/working/.')


if __name__ == '__main__':
    main()
