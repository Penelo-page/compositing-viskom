"""Rebuild qualitative comparisons and the summary of recorded survey votes."""

import csv
import json
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from run_blending import placed_layer


ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
ALPHA = "Alpha blending"
POISSON = "Poisson NORMAL_CLONE"
PARTIAL = "Alpha + Lab 25%"
METHODS = {ALPHA: "alpha_blending.png", POISSON: "poisson_normal.png",
           PARTIAL: "alpha_lab_partial.png"}
VARIANTS = [(ALPHA, METHODS[ALPHA]), (POISSON, METHODS[POISSON]),
            ("Alpha + Lab penuh", "alpha_harmonized.png"),
            ("Poisson + Lab penuh", "poisson_harmonized.png"),
            (PARTIAL, METHODS[PARTIAL])]


def rgb(path):
    with Image.open(path) as image:
        return image.convert("RGB")


def work_photo(relative):
    return ROOT / "data/working" / (Path(relative).stem + ".png")


def montage(panels, path, columns=3, tile=(310, 450), font_size=17):
    width, height = tile
    rows = (len(panels) + columns - 1) // columns
    grid = Image.new("RGB", (width * columns, height * rows), "#f3f4f6")
    draw = ImageDraw.Draw(grid)
    font = ImageFont.load_default(size=font_size)
    for i, (label, image) in enumerate(panels):
        x, y = i % columns * width, i // columns * height
        image.thumbnail((width - 14, height - 42), Image.Resampling.LANCZOS)
        draw.text((x + 9, y + 7), label, font=font, fill="#171b20")
        grid.paste(image, (x + (width - image.width) // 2, y + 34))
    if path.suffix == ".jpg":
        grid.save(path, quality=86, optimize=True)
    else:
        grid.save(path)



def save_survey_image(panels, path):
    grid = Image.new("RGB", (840, 410), "#f3f4f6")
    draw = ImageDraw.Draw(grid)
    font = ImageFont.load_default(size=28)
    for i, (label, image) in enumerate(panels):
        image.thumbnail((272, 364), Image.Resampling.LANCZOS)
        x = i * 280
        draw.text((x + 9, 4), label, font=font, fill="#161b22")
        grid.paste(image, (x + (280 - image.width)//2, 38))
    grid.save(path, quality=86, optimize=True)


def vote_input():
    with (ROOT / "data/penilaian_responden.csv").open(newline="") as stream:
        return list(csv.DictReader(stream))


def save_survey(pairs):
    votes = vote_input()
    folder = RESULTS / "evaluasi_responden"
    folder.mkdir(parents=True, exist_ok=True)
    ranking = (ALPHA, PARTIAL, POISSON)
    totals = Counter()
    group_totals = []
    with (folder / "rekap_suara.csv").open("w", newline="") as summary, (
        folder / "kunci-rekap-lab25.csv"
    ).open("w", newline="") as key:
        writer, key_writer = csv.writer(summary), csv.writer(key)
        writer.writerow(["kelompok", "suara_A", "suara_B", "suara_C", *ranking, "total"])
        key_writer.writerow(["pasangan", "pilihan", "metode"])
        for pair in pairs:
            group = pair["id"]
            rows = sorted((row for row in votes if row["pasangan"] == group), key=lambda row: row["pilihan"])
            if [r["pilihan"] for r in rows] != list("ABC") or {r["metode"] for r in rows} != set(METHODS):
                raise ValueError(f"Kunci penilaian tidak lengkap untuk pasangan {group}.")
            output = RESULTS / "blending" / f"pair_{group}"
            decoded, panels, counts = Counter(), [], []
            for row in rows:
                letter, method, number = row["pilihan"], row["metode"], int(row["suara"])
                if number < 0:
                    raise ValueError(f"Jumlah suara negatif untuk pasangan {group}, pilihan {letter}.")
                key_writer.writerow([group, letter, method])
                decoded[method] += number
                counts.append(number)
                panels.append((letter, rgb(output / METHODS[method])))
            group_totals.append(sum(counts))
            totals.update(decoded)
            writer.writerow([group, *counts, *(decoded[m] for m in ranking), sum(counts)])
            # Keep the ordering and presentation used in Google Forms.
            save_survey_image(panels, output / "perbandingan_responden.jpg")
        writer.writerow(["TOTAL", "", "", "", *(totals[m] for m in ranking), totals.total()])

    if not totals.total():
        raise ValueError("Belum ada suara responden.")
    fig, ax = plt.subplots(figsize=(8, 3.3), layout="constrained")
    bars = ax.barh(ranking, [totals[m] for m in ranking], color=["#2361A6", "#13756D", "#67717A"])
    ax.invert_yaxis()
    ax.set_xlim(0, max(totals.values()) * 1.25)
    ax.set_axisbelow(True)
    ax.grid(axis="x", color="#e1e5eb")
    ax.set_title("Hasil penilaian realisme", loc="left", weight="bold", pad=14)
    if len(set(group_totals)) == 1:
        ax.set_xlabel(f"Jumlah suara ({group_totals[0]} responden × {len(pairs)} kelompok)")
    else:
        ax.set_xlabel(f"Jumlah suara ({totals.total()} jawaban)")
    for bar, method in zip(bars, ranking):
        value = totals[method]
        pct = f"{value / totals.total():.1%}".replace(".", ",").replace(",0%", "%")
        ax.text(value + .4, bar.get_y() + bar.get_height() / 2, f"{value} ({pct})", va="center")
    ax.spines[["top", "right", "left"]].set_visible(False)
    fig.savefig(folder / "grafik-penilaian-responden.png", dpi=180)
    plt.close(fig)


def save_grid(pair):
    folder = RESULTS / "blending" / f"pair_{pair['id']}"
    variants = [(label, rgb(folder / filename)) for label, filename in VARIANTS]
    panels = [("Masukan: objek", rgb(work_photo(pair["foreground"]))),
              ("Masukan: latar", rgb(work_photo(pair["background"])))]
    if pair["reference"].strip():
        reference = ("Foto acuan", rgb(work_photo(pair["reference"])))
        panels.append(reference)
        montage([reference, *variants], folder / f"pasangan-{pair['id']}-perbandingan-acuan.png")
    montage([*panels, *variants], folder / "evaluasi_kualitatif.png")


def save_failure_zoom(pairs):
    cases = {"1": ("Boneka di rumput", "Poisson", "poisson_normal.png"),
             "3": ("Vas dan batang tipis", "Poisson", "poisson_normal.png"),
             "5": ("Vas di teras", "Alpha + Lab penuh", "alpha_harmonized.png")}
    panels = []
    for pair in pairs:
        group = pair["id"]
        if group not in cases:
            continue
        title, method, filename = cases[group]
        folder = RESULTS / "blending" / f"pair_{group}"
        config = ROOT / "data/placements" / f"pair_{group}.json"
        settings = json.loads(config.read_text())["settings"]
        fg = Path(pair["foreground"]).stem
        with Image.open(RESULTS / "matting" / fg / "cutout.png") as image:
            rgba = np.asarray(image.convert("RGBA"), np.float32) / 255
        bg = np.asarray(rgb(work_photo(pair["background"])), np.float32) / 255
        ys, xs = np.nonzero(rgba[..., 3])
        rgba = rgba[ys.min():ys.max()+1, xs.min():xs.max()+1]
        _, _, (x0, y0, x1, y1) = placed_layer(bg, rgba, settings)
        height, width = bg.shape[:2]
        box = (max(0, x0 - 26), max(0, y0 - 18), min(width, x1 + 26), min(height, y1 + 18))
        panels += [(f"P{group} {title}: Alpha", rgb(folder / METHODS[ALPHA]).crop(box)),
                   (f"P{group} {title}: {method}", rgb(folder / filename).crop(box))]
    if panels:
        montage(panels, RESULTS / "tiga-kasus-gagal.png", columns=2, tile=(365, 370))


def main():
    with (ROOT / "data/pairs.csv").open(newline="") as file:
        pairs = list(csv.DictReader(file))
    for pair in pairs:
        save_grid(pair)
    save_survey(pairs)
    save_failure_zoom(pairs)
    print("Grid, zoom kasus gagal, gambar survei, dan rekap suara tersedia di results/.")


if __name__ == "__main__":
    main()
