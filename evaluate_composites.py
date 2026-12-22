"""Compare saved composites against the original reference for a photo pair."""

import argparse
import csv
from pathlib import Path

import lpips
import numpy as np
import torch
from PIL import Image
from skimage.metrics import peak_signal_noise_ratio, structural_similarity


METHODS = {
    "alpha_blending.png": "Alpha blending",
    "poisson_normal.png": "Poisson NORMAL_CLONE",
    "alpha_harmonized.png": "Alpha + Lab penuh",
    "poisson_harmonized.png": "Poisson + Lab penuh",
    "alpha_lab_partial.png": "Alpha + Lab parsial",
}


def load_rgb(path):
    with Image.open(path) as image:
        return np.array(image.convert("RGB"))


def to_tensor(image):
    return torch.from_numpy(image).permute(2, 0, 1)[None].float() / 127.5 - 1


def composite_metrics(reference, reference_tensor, image, metric):
    psnr = peak_signal_noise_ratio(reference, image, data_range=255)
    ssim = structural_similarity(
        reference, image, channel_axis=2, data_range=255,
        gaussian_weights=True, sigma=1.5, use_sample_covariance=False,
    )
    perceptual = metric(reference_tensor, to_tensor(image)).item()
    return {
        "psnr_db": round(float(psnr), 4),
        "ssim": round(float(ssim), 6),
        "lpips_squeeze": round(perceptual, 6),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pair", default="5", help="ID pasangan pada data/pairs.csv")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent

    with (root / "data/pairs.csv").open(newline="") as pairs_file:
        pair = next((row for row in csv.DictReader(pairs_file) if row["id"] == args.pair), None)
    if not pair or not pair["reference"].strip():
        parser.error(f"Pasangan {args.pair} tidak mempunyai foto acuan.")

    reference_path = root / "data/working" / f"{Path(pair['reference']).stem}.png"
    result_dir = root / "results/blending" / f"pair_{args.pair}"
    reference = load_rgb(reference_path)
    composites = {name: load_rgb(result_dir / name) for name in METHODS}
    for name, image in composites.items():
        if image.shape != reference.shape:
            parser.error(f"Ukuran {name} berbeda dari {reference_path.name}.")

    torch.manual_seed(0)
    torch.set_num_threads(min(torch.get_num_threads(), 4))
    metric = lpips.LPIPS(net="squeeze").eval()
    reference_tensor = to_tensor(reference)
    rows = []
    with torch.inference_mode():
        for filename, image in composites.items():
            rows.append({
                "method": METHODS[filename],
                "reference": reference_path.name,
                **composite_metrics(reference, reference_tensor, image, metric),
            })

    output = result_dir / "composite_metrics.csv"
    with output.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(output.relative_to(root))
    print(output.read_text(), end="")


if __name__ == "__main__":
    main()
