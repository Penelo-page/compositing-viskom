"""Anotasi alpha acuan 200x200 dan hitung SAD/MSE di wilayah unknown."""

import argparse
import csv
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent
SIZE = 200
ZOOM = 3
CROPS = {"boneka": ("IMG_1521", 180, 305), "vas": ("IMG_1523", 238, 774)}
LABELS = {ord("1"): 255, ord("2"): 0, ord("3"): 128}


def crop(array, name):
    _, x, y = CROPS[name]
    region = array[y:y + SIZE, x:x + SIZE]
    if region.shape[:2] != (SIZE, SIZE):
        raise ValueError(f"Ukuran crop {name} tidak sesuai.")
    return region


def load(path, flags):
    image = cv2.imread(str(path), flags)
    if image is None:
        raise FileNotFoundError(path)
    return image


def annotate(name, folder):
    image_id, _, _ = CROPS[name]
    original = crop(load(ROOT / "data/working" / f"{image_id}.png", cv2.IMREAD_COLOR), name)
    view = cv2.resize(original, None, fx=ZOOM, fy=ZOOM, interpolation=cv2.INTER_NEAREST)
    target = folder / f"{name}_alpha_acuan.png"
    shape = view.shape[:2]
    highres = np.zeros(shape, np.uint8)
    if target.exists():
        highres = cv2.resize(load(target, cv2.IMREAD_GRAYSCALE), shape[::-1],
                             interpolation=cv2.INTER_NEAREST)
    points = []
    history = []
    value = 255
    overlay = True
    window = f"Alpha acuan {name}"
    cv2.namedWindow(window)

    def add_vertex(event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN:
            points.append((x, y))

    cv2.setMouseCallback(window, add_vertex)
    print("Klik keliling objek, lalu Enter untuk mengisi poligon. Gunakan tepi foto sebagai batas bila objek terpotong.")
    print("1=objek, 2=latar/lubang, 3=semitransparan; Backspace=hapus titik, U=undo, V=overlay, S=simpan, Q=keluar.")
    try:
        while True:
            frame = view.copy()
            if overlay:
                shade = highres[..., None].astype(np.float32) / 255 * 0.40
                frame = np.rint(frame * (1-shade) + np.array([70, 235, 75]) * shade).astype(np.uint8)
            for i, point in enumerate(points):
                if i:
                    cv2.line(frame, points[i-1], point, (0, 220, 255), 1)
                cv2.circle(frame, point, 3, (0, 220, 255), -1)
            cv2.imshow(window, frame)
            key = cv2.waitKey(25) & 0xff
            if key in LABELS:
                value = LABELS[key]
            elif key in (8, 127) and points:
                points.pop()
            elif key in (10, 13) and len(points) >= 3:
                history.append(highres.copy())
                cv2.fillPoly(highres, [np.array(points, dtype=np.int32)], value)
                points.clear()
            elif key == ord("u") and history:
                highres = history.pop()
            elif key == ord("v"):
                overlay = not overlay
            elif key == ord("s"):
                if points:
                    print("Tekan Enter dulu untuk mengisi poligon yang sedang dibuat.")
                    continue
                alpha = cv2.resize(highres, (SIZE, SIZE), interpolation=cv2.INTER_AREA)
                if alpha.min() == alpha.max():
                    print("Crop perlu berisi objek dan latar sebelum disimpan.")
                    continue
                folder.mkdir(parents=True, exist_ok=True)
                if not cv2.imwrite(str(target), alpha):
                    raise OSError(f"Gagal menulis {target}")
                print(f"Tersimpan: {target.relative_to(ROOT)}")
            elif key in (27, ord("q")) or cv2.getWindowProperty(window, cv2.WND_PROP_VISIBLE) < 1:
                break
    finally:
        cv2.destroyAllWindows()


def measure(folder, reference_dir):
    rows = []
    for name, (image_id, x, y) in CROPS.items():
        reference = load(reference_dir / f"{name}_alpha_acuan.png", cv2.IMREAD_GRAYSCALE) / 255.0
        predicted = crop(np.load(ROOT / "results/matting" / image_id / "alpha.npy"), name)
        trimap = load(ROOT / "data/trimaps" / f"{image_id}.png", cv2.IMREAD_GRAYSCALE)
        unknown = crop(trimap, name) == 128
        if reference.shape != (SIZE, SIZE) or not unknown.any():
            raise ValueError(f"Crop {name} harus berukuran 200x200 dan memuat wilayah unknown.")
        diff = predicted[unknown] - reference[unknown]
        sad = np.abs(diff).sum()
        rows.append({"crop": name, "image": image_id, "x": x, "y": y,
                     "unknown_pixels": int(unknown.sum()), "sad": float(sad),
                     "sad_per_1000": float(sad / 1000), "mse": float(np.mean(diff**2))})
    folder.mkdir(parents=True, exist_ok=True)
    output = folder / "alpha_metrics.csv"
    with output.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(output.read_text(), end="")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--annotate", choices=CROPS)
    mode.add_argument("--measure", action="store_true")
    args = parser.parse_args()
    reference_dir = ROOT / "data/alpha_reference"
    if args.measure:
        measure(ROOT / "results/alpha_evaluation", reference_dir)
    else:
        annotate(args.annotate, reference_dir)


if __name__ == "__main__":
    main()
