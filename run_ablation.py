"""Vary Lab strength while keeping all placement settings fixed."""

import argparse
import csv
import json
from pathlib import Path

import lpips
import matplotlib
import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont

from evaluate_composites import composite_metrics, load_rgb, to_tensor
from run_blending import composite, harmonize_lab, partial_harmonization

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
STRENGTHS = (0.0, 0.25, 0.5, 1.0)


def save_grid(images, target):
    grid = Image.new("RGB", (960, 353), "white")
    draw = ImageDraw.Draw(grid)
    font = ImageFont.load_default(size=19)
    for i, (image, strength) in enumerate(zip(images, STRENGTHS)):
        tile = Image.fromarray(image)
        tile.thumbnail((228, 304), Image.Resampling.LANCZOS)
        x = i * 240
        grid.paste(tile, (x + (240 - tile.width) // 2, 37))
        draw.text((x + 12, 7), f"Lab {strength:.0%}", fill="black", font=font)
    grid.save(target)


def save_plot(rows, target):
    strengths = [row["lab_strength_percent"] for row in rows]
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.3), layout="constrained")
    for ax, (key, title) in zip(axes, (
        ("psnr_db", "PSNR (dB) ↑"),
        ("ssim", "SSIM ↑"),
        ("lpips_squeeze", "LPIPS (SqueezeNet) ↓"),
    )):
        ax.plot(strengths, [row[key] for row in rows], "-o", color="#2563a6")
        ax.set_title(title)
        ax.set_xticks(strengths)
        ax.set_xlabel("Kekuatan Lab (%)")
        ax.ticklabel_format(axis="y", style="plain", useOffset=False)
        ax.grid(axis="y", alpha=0.3)
    fig.savefig(target, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pair", default="5")
    args = parser.parse_args()
    with (ROOT / "data/pairs.csv").open(newline="") as file:
        pair = next((row for row in csv.DictReader(file) if row["id"] == args.pair), None)
    if not pair or not pair["reference"].strip():
        parser.error("Pasangan harus mempunyai foto acuan.")

    settings_path = ROOT / "data/placements" / f"pair_{args.pair}.json"
    settings = json.loads(settings_path.read_text())["settings"]
    foreground_name = Path(pair["foreground"]).stem
    background_name = Path(pair["background"]).stem
    ref_name = Path(pair["reference"]).stem
    with Image.open(ROOT / "results/matting" / foreground_name / "cutout.png") as image:
        rgba = np.array(image.convert("RGBA"), dtype=np.float32) / 255
    yy, xx = np.nonzero(rgba[..., 3] > 0)
    if not len(xx):
        parser.error("Alpha objek kosong.")
    rgba = rgba[yy.min():yy.max()+1, xx.min():xx.max()+1]
    background = load_rgb(ROOT / "data/working" / f"{background_name}.png").astype(np.float32) / 255
    reference = load_rgb(ROOT / "data/working" / f"{ref_name}.png")
    if background.shape != reference.shape:
        parser.error("Ukuran latar dan foto acuan berbeda.")
    matched, _ = harmonize_lab(background, rgba, settings)
    images = [
        composite(background, partial_harmonization(rgba, matched, strength), settings)
        for strength in STRENGTHS
    ]

    torch.manual_seed(0)
    torch.set_num_threads(min(torch.get_num_threads(), 4))
    scorer = lpips.LPIPS(net="squeeze").eval()
    reference_tensor = to_tensor(reference)
    rows = []
    with torch.inference_mode():
        for strength, image in zip(STRENGTHS, images):
            rows.append({
                "lab_strength_percent": round(strength * 100),
                **composite_metrics(reference, reference_tensor, image, scorer),
            })

    out = ROOT / "results/blending" / f"pair_{args.pair}" / "ablation_lab"
    out.mkdir(parents=True, exist_ok=True)
    for row, image in zip(rows, images):
        Image.fromarray(image).save(out / f"lab_{row['lab_strength_percent']:03}.png")
    with (out / "metrics.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    save_grid(images, out / "comparison.png")
    save_plot(rows, out / "metrics.png")
    print((out / "metrics.csv").read_text(), end="")


if __name__ == "__main__":
    main()
