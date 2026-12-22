"""Run matting and compositing on a new image and its trimap or binary mask."""

import argparse
import json
import os
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps
from pillow_heif import register_heif_opener

from run_blending import (
    composite, harmonize_lab, partial_harmonization, poisson_composite,
    save_comparison, save_improvement_grid,
)
from run_matting import estimate_matting, save_matting_outputs


ROOT = Path(__file__).resolve().parent
DEFAULT_BACKGROUND = ROOT / "data/raw/utama/IMG_1547.HEIC"


def load_photo(path, limit):
    with Image.open(path) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")
        size = image.size
        image.thumbnail((limit, limit), Image.Resampling.LANCZOS)
        if profile := source.info.get("icc_profile"):
            import io
            from PIL import ImageCms

            image = ImageCms.profileToProfile(
                image, ImageCms.ImageCmsProfile(io.BytesIO(profile)),
                ImageCms.createProfile("sRGB"), outputMode="RGB",
            )
        return image, size


def load_trimap(path, original_size, working_size, radius):
    with Image.open(path) as source:
        mask = ImageOps.exif_transpose(source).convert("L")
        if mask.size not in (original_size, working_size):
            raise ValueError(
                f"Ukuran mask {mask.size} harus sama dengan foto {original_size} "
                f"atau salinan kerja {working_size} setelah orientasi EXIF."
            )
        mask = np.array(mask.resize(working_size, Image.Resampling.NEAREST))

    values = set(np.unique(mask).tolist())
    if values in ({0, 1}, {0, 255}):
        binary = np.uint8(mask > 0)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * radius + 1, 2 * radius + 1))
        eroded = cv2.erode(binary, kernel)
        dilated = cv2.dilate(binary, kernel)
        trimap = np.full(mask.shape, 128, np.uint8)
        trimap[dilated == 0] = 0
        trimap[eroded > 0] = 255
        kind = "mask biner"
    elif values <= {0, 127, 128, 255} and {0, 255} <= values:
        trimap = mask
        trimap[trimap == 127] = 128
        kind = "trimap"
    else:
        raise ValueError("Pakai mask biner 0/255 (atau 0/1) atau trimap 0/128/255 dalam PNG.")

    if set(np.unique(trimap).tolist()) != {0, 128, 255}:
        raise ValueError(
            "Trimap perlu memiliki objek, latar, dan tepi unknown. "
            "Untuk mask biner, coba perkecil --mask-radius."
        )
    return trimap, kind


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", required=True, type=Path, help="Foto objek baru")
    parser.add_argument("--mask", required=True, type=Path, help="PNG putih=objek, hitam=latar")
    parser.add_argument("--background", type=Path, default=DEFAULT_BACKGROUND)
    parser.add_argument("--out", type=Path, default=ROOT / "results/demo_input")
    parser.add_argument("--max-side", type=int, default=1024)
    parser.add_argument("--mask-radius", type=int, default=5, help="Lebar zona tepi mask biner, dalam piksel kerja")
    parser.add_argument("--feather-sigma", type=float, default=1, help="Kekuatan pelembutan tepi")
    parser.add_argument("--lab-strength", type=float, default=0.25, help="Kekuatan penyesuaian warna 0 sampai 1")
    parser.add_argument("--width-percent", type=float, default=35, help="Lebar objek sebagai persen lebar latar")
    args = parser.parse_args()
    if not 0 <= args.lab_strength <= 1 or not 0 <= args.feather_sigma <= 10:
        parser.error("--lab-strength harus 0 sampai 1 dan --feather-sigma 0 sampai 10.")
    if not 1 <= args.width_percent <= 100 or not 1 <= args.mask_radius <= 100 or args.max_side < 64:
        parser.error("Periksa --width-percent (1–100), --mask-radius (1–100), dan --max-side (minimal 64).")

    os.environ.setdefault("NUMBA_CACHE_DIR", str(ROOT / ".venv/numba-cache"))
    register_heif_opener()
    try:
        photo, original_size = load_photo(args.image, args.max_side)
        bg_photo, _ = load_photo(args.background, args.max_side)
        trimap, kind = load_trimap(args.mask, original_size, photo.size, args.mask_radius)
        print(f"Masukan: {args.image.name}, {kind} {args.mask.name}, latar {args.background.name}.", flush=True)
        image = np.array(photo, dtype=np.float64) / 255
        background = np.array(bg_photo, dtype=np.float32) / 255
        alpha, foreground = estimate_matting(image, trimap)
        cutout = np.rint(np.clip(np.dstack((foreground, alpha)), 0, 1) * 255).astype(np.uint8)
        ys, xs = np.nonzero(cutout[..., 3])
        if not len(xs):
            raise ValueError("Tidak ada objek pada alpha matte.")
        rgba = cutout[ys.min():ys.max()+1, xs.min():xs.max()+1].astype(np.float32) / 255
        settings = {"width_percent": args.width_percent, "x_percent": 50,
                    "bottom_percent": 80, "feather_sigma": args.feather_sigma}
        alpha_result = composite(background, rgba, settings)
        poisson = poisson_composite(background, rgba, settings)
        matched, _ = harmonize_lab(background, rgba, settings)
        lab_full = composite(background, matched, settings)
        lab_result = composite(background, partial_harmonization(rgba, matched, args.lab_strength), settings)
    except (OSError, ValueError, cv2.error) as error:
        parser.error(str(error))

    args.out.mkdir(parents=True, exist_ok=True)
    save_matting_outputs(args.out, alpha, foreground)
    Image.fromarray(trimap).save(args.out / "trimap.png")
    for name, result in (("alpha_blending", alpha_result), ("poisson_normal", poisson),
                         ("alpha_harmonized", lab_full), ("alpha_lab_partial", lab_result)):
        Image.fromarray(result).save(args.out / f"{name}.png")
    save_comparison(alpha_result, poisson, args.out / "comparison.png")
    save_improvement_grid([alpha_result, lab_full, lab_result], args.lab_strength,
                          args.out / "improvement_comparison.png")
    (args.out / "demo_settings.json").write_text(json.dumps({
        "image": str(args.image), "mask": str(args.mask), "mask_type": kind,
        "background": str(args.background), "settings": settings,
        "lab_strength": args.lab_strength, "mask_radius": args.mask_radius,
        "max_side": args.max_side,
    }, indent=2) + "\n")
    print(f"Hasil: {args.out.resolve()}")


if __name__ == "__main__":
    main()
