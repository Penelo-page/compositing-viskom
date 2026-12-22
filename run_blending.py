"""Atur penempatan objek; bandingkan alpha blending dan Poisson NORMAL_CLONE."""

import argparse
import csv
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent


def placed_layer(background, rgba, settings):
    """Resize premultiplied foreground untuk menghindari pinggir gelap."""
    h, w = background.shape[:2]
    oh, ow = rgba.shape[:2]
    scale = min(w * settings['width_percent'] / 100 / ow, h / oh)
    nw, nh = max(1, round(ow * scale)), max(1, round(oh * scale))
    alpha = cv2.resize(rgba[..., 3], (nw, nh), interpolation=cv2.INTER_LINEAR)
    premult = cv2.resize(rgba[..., :3] * rgba[..., 3:4], (nw, nh), interpolation=cv2.INTER_LINEAR)
    color = np.divide(premult, alpha[..., None], out=np.zeros_like(premult),
                      where=alpha[..., None] > 1e-8)
    sigma = settings['feather_sigma']
    if sigma > 0:
        # Padding memastikan pinggir hasil blur tidak terpotong.
        pad = int(np.ceil(3 * sigma))
        alpha = np.pad(alpha, pad)
        color = np.pad(color, ((pad, pad), (pad, pad), (0, 0)), mode='edge')
        alpha = cv2.GaussianBlur(alpha, (0, 0), sigma)
    else:
        pad = 0
    left = int(np.clip(round(w * settings['x_percent'] / 100 - nw / 2), 0, w - nw)) - pad
    top = int(np.clip(round(h * settings['bottom_percent'] / 100 - nh), 0, h - nh)) - pad
    ah, aw = alpha.shape
    x0, y0, x1, y1 = max(0, left), max(0, top), min(w, left+aw), min(h, top+ah)
    sx, sy = x0-left, y0-top
    a = alpha[sy:sy+y1-y0, sx:sx+x1-x0, None]
    fg = color[sy:sy+y1-y0, sx:sx+x1-x0]
    return fg, a, (x0, y0, x1, y1)


def composite(background, rgba, settings):
    fg, a, (x0, y0, x1, y1) = placed_layer(background, rgba, settings)
    result = background.copy()
    result[y0:y1, x0:x1] = fg * a + background[y0:y1, x0:x1] * (1-a)
    return np.rint(np.clip(result, 0, 1) * 255).astype(np.uint8)


def poisson_composite(background, rgba, settings):
    fg, a, (x0, y0, x1, y1) = placed_layer(background, rgba, settings)
    destination = np.rint(np.clip(background, 0, 1) * 255).astype(np.uint8)
    source = destination.copy()
    source[y0:y1, x0:x1] = np.rint(np.clip(fg, 0, 1) * 255).astype(np.uint8)
    mask = np.zeros(background.shape[:2], dtype=np.uint8)
    # seamlessClone membutuhkan mask biner, bukan alpha transparan.
    mask[y0:y1, x0:x1] = (a[..., 0] >= 0.5).astype(np.uint8) * 255
    if np.any(mask[0]) or np.any(mask[-1]) or np.any(mask[:, 0]) or np.any(mask[:, -1]):
        raise ValueError('Objek menyentuh batas gambar. Perkecil atau geser objek ke dalam sebelum Poisson blending.')
    x, y, width, height = cv2.boundingRect(mask)
    if width < 3 or height < 3:
        raise ValueError('Mask terlalu kecil untuk Poisson. Perbesar objek.')
    # Pusat bounding box mempertahankan penempatan objek yang sama persis.
    center = (x + width // 2, y + height // 2)
    bgr = cv2.seamlessClone(cv2.cvtColor(source, cv2.COLOR_RGB2BGR),
                           cv2.cvtColor(destination, cv2.COLOR_RGB2BGR),
                           mask, center, cv2.NORMAL_CLONE)
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


def harmonize_lab(background, rgba, settings):
    """Cocokkan mean/std Lab objek dengan latar di sekitar penempatannya."""
    _, a, (x0, y0, x1, y1) = placed_layer(background, rgba, settings)
    support = np.zeros(background.shape[:2], dtype=np.uint8)
    support[y0:y1, x0:x1] = (a[..., 0] > 0.01).astype(np.uint8)
    radius = max(10, round(min(x1-x0, y1-y0) * 0.2))
    expanded = cv2.dilate(support, np.ones((2*radius+1, 2*radius+1), np.uint8))
    region = (expanded > 0) & (support == 0)
    if not region.any():
        raise ValueError('Tidak tersedia wilayah latar di sekitar objek untuk harmonization.')
    foreground_region = rgba[..., 3] >= 0.95
    if not foreground_region.any():
        raise ValueError('Tidak ada bagian objek yang cukup opak untuk statistik warna.')
    fg_lab = cv2.cvtColor(np.ascontiguousarray(rgba[..., :3]), cv2.COLOR_RGB2LAB)
    bg_lab = cv2.cvtColor(np.ascontiguousarray(background), cv2.COLOR_RGB2LAB)
    fg_mean, fg_std = fg_lab[foreground_region].mean(axis=0), fg_lab[foreground_region].std(axis=0)
    bg_mean, bg_std = bg_lab[region].mean(axis=0), bg_lab[region].std(axis=0)
    gain = np.divide(bg_std, fg_std, out=np.ones(3, np.float32), where=fg_std > 1e-6)
    matched = (fg_lab - fg_mean) * gain + bg_mean
    color = np.clip(cv2.cvtColor(matched.astype(np.float32), cv2.COLOR_LAB2RGB), 0, 1)
    result = np.dstack((color, rgba[..., 3]))
    actual_lab = cv2.cvtColor(np.ascontiguousarray(color), cv2.COLOR_RGB2LAB)
    after_mean = actual_lab[foreground_region].mean(axis=0)
    after_std = actual_lab[foreground_region].std(axis=0)
    stats = {
        'channels': ['L*', 'a*', 'b*'],
        'foreground_sampling': 'alpha >= 0.95 pada foreground sebelum resize',
        'background_sampling': 'ring sekitar objek; area support alpha > 0.01 dikecualikan',
        'ring_radius_pixels': radius,
        'foreground_pixels': int(foreground_region.sum()), 'background_pixels': int(region.sum()),
        'foreground_before_mean': fg_mean.tolist(), 'foreground_before_std': fg_std.tolist(),
        'background_mean': bg_mean.tolist(), 'background_std': bg_std.tolist(),
        'foreground_after_mean': after_mean.tolist(), 'foreground_after_std': after_std.tolist(),
        'absolute_mean_difference_before': np.abs(fg_mean-bg_mean).tolist(),
        'absolute_mean_difference_after': np.abs(after_mean-bg_mean).tolist(),
        'absolute_std_difference_before': np.abs(fg_std-bg_std).tolist(),
        'absolute_std_difference_after': np.abs(after_std-bg_std).tolist(),
    }
    return result, stats


def partial_harmonization(original, matched, strength):
    """Campur warna RGB asli dan hasil Lab; alpha tidak berubah."""
    if not 0 <= strength <= 1:
        raise ValueError('Kekuatan harmonization harus berada pada 0 sampai 1.')
    result = original.copy()
    result[..., :3] = (1-strength) * original[..., :3] + strength * matched[..., :3]
    return result


def save_improvement_grid(images, strength, target):
    h, w = images[0].shape[:2]
    grid = Image.new('RGB', (w*3, h+36), 'white')
    draw = ImageDraw.Draw(grid)
    titles = ['Alpha: tanpa Lab', 'Alpha: Lab penuh (100%)', f'Alpha: Lab parsial ({strength:.0%})']
    for i, (image, title) in enumerate(zip(images, titles)):
        grid.paste(Image.fromarray(image), (i*w, 36))
        draw.text((i*w+12, 10), title, fill='black')
    grid.save(target)


def save_harmonization_grid(images, target):
    h, w = images[0].shape[:2]
    grid = Image.new('RGB', (w*2, (h+36)*2), 'white')
    draw = ImageDraw.Draw(grid)
    titles = ['Alpha - sebelum Lab', 'Poisson - sebelum Lab',
              'Alpha - setelah Lab', 'Poisson - setelah Lab']
    for i, (image, title) in enumerate(zip(images, titles)):
        x, y = (i%2)*w, (i//2)*(h+36)
        grid.paste(Image.fromarray(image), (x, y+36))
        draw.text((x+12, y+10), title, fill='black')
    grid.save(target)


def save_comparison(alpha, poisson, target):
    h, w = alpha.shape[:2]
    grid = Image.new('RGB', (w * 2, h + 36), 'white')
    grid.paste(Image.fromarray(alpha), (0, 36))
    grid.paste(Image.fromarray(poisson), (w, 36))
    draw = ImageDraw.Draw(grid)
    draw.text((12, 10), 'Alpha blending + feathering', fill='black')
    draw.text((w + 12, 10), 'Poisson NORMAL_CLONE', fill='black')
    grid.save(target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pair', default='1', help='ID pasangan pada data/pairs.csv')
    parser.add_argument('--render', action='store_true', help='Render tanpa jendela, memakai pengaturan tersimpan atau default')
    parser.add_argument('--lab-strength', type=float, default=None, help='Kekuatan perbaikan Lab 0 sampai 1; default awal 0.25')
    args = parser.parse_args()
    if args.lab_strength is not None and not 0 <= args.lab_strength <= 1:
        parser.error('--lab-strength harus 0 sampai 1')
    with (ROOT / 'data/pairs.csv').open(newline='') as stream:
        pair = next((row for row in csv.DictReader(stream) if row['id'] == args.pair), None)
    if pair is None:
        parser.error('ID pasangan tidak ditemukan')
    fg_name = Path(pair['foreground']).stem
    bg_name = Path(pair['background']).stem
    fg_path = ROOT / 'results/matting' / fg_name / 'cutout.png'
    bg_path = ROOT / 'data/working' / f'{bg_name}.png'
    for path in (fg_path, bg_path):
        if not path.exists():
            parser.error(f'File belum tersedia: {path}')
    rgba = np.array(Image.open(fg_path).convert('RGBA'), dtype=np.float32) / 255
    yy, xx = np.where(rgba[..., 3] > 0)
    if not len(xx):
        parser.error('Alpha objek kosong')
    # Gunakan seluruh support alpha, tidak memotong bulu transparan.
    rgba = rgba[yy.min():yy.max()+1, xx.min():xx.max()+1]
    background = np.array(Image.open(bg_path).convert('RGB'), dtype=np.float32) / 255
    config_path = ROOT / 'data/placements' / f'pair_{args.pair}.json'
    settings = {'width_percent': 35, 'x_percent': 50, 'bottom_percent': 80, 'feather_sigma': 1}
    config = json.loads(config_path.read_text()) if config_path.exists() else {}
    settings.update(config.get('settings', {}))
    strength = args.lab_strength if args.lab_strength is not None else config.get('lab_strength', 0.25)
    out = ROOT / 'results/blending' / f'pair_{args.pair}'

    def save():
        out.mkdir(parents=True, exist_ok=True)
        config_path.parent.mkdir(parents=True, exist_ok=True)
        alpha_result = composite(background, rgba, settings)
        poisson_result = poisson_composite(background, rgba, settings)
        Image.fromarray(alpha_result).save(out / 'alpha_blending.png')
        Image.fromarray(poisson_result).save(out / 'poisson_normal.png')
        save_comparison(alpha_result, poisson_result, out / 'comparison.png')
        harmonized, stats = harmonize_lab(background, rgba, settings)
        alpha_lab = composite(background, harmonized, settings)
        poisson_lab = poisson_composite(background, harmonized, settings)
        Image.fromarray(alpha_lab).save(out / 'alpha_harmonized.png')
        Image.fromarray(poisson_lab).save(out / 'poisson_harmonized.png')
        save_harmonization_grid([alpha_result, poisson_result, alpha_lab, poisson_lab],
                                out / 'harmonization_comparison.png')
        partial = partial_harmonization(rgba, harmonized, strength)
        alpha_partial = composite(background, partial, settings)
        Image.fromarray(alpha_partial).save(out / 'alpha_lab_partial.png')
        save_improvement_grid([alpha_result, alpha_lab, alpha_partial], strength,
                              out / 'improvement_comparison.png')
        (out / 'lab_stats.json').write_text(json.dumps(stats, indent=2) + '\n')
        if not args.render or not config_path.exists() or args.lab_strength is not None:
            config_path.write_text(json.dumps({'pair': args.pair, 'foreground': pair['foreground'],
                'background': pair['background'], 'settings': settings, 'lab_strength': strength}, indent=2) + '\n')
        print(f'Tersimpan: {out} (hasil blending, perbandingan Lab, dan statistik warna)', flush=True)

    if args.render:
        save()
        return
    window = 'Alpha blending - S save, Q quit'
    cv2.namedWindow(window, cv2.WINDOW_AUTOSIZE)
    labels = [('Width %', 'width_percent', 100), ('Position X %', 'x_percent', 100),
              ('Bottom Y %', 'bottom_percent', 100), ('Feather sigma', 'feather_sigma', 10)]
    for label, key, limit in labels:
        cv2.createTrackbar(label, window, settings[key], limit, lambda value: None)
    print('Geser slider untuk mengatur ukuran/posisi. S=simpan, Q=keluar.', flush=True)
    try:
        while True:
            for label, key, _ in labels:
                settings[key] = cv2.getTrackbarPos(label, window)
            settings['width_percent'] = max(1, settings['width_percent'])
            rgb = composite(background, rgba, settings)
            cv2.imshow(window, cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
            key = cv2.waitKey(30) & 0xFF
            if key == ord('s'):
                try:
                    save()
                except ValueError as error:
                    print(f'Belum disimpan: {error}', flush=True)
            elif key in (ord('q'), 27):
                break
            if cv2.getWindowProperty(window, cv2.WND_PROP_VISIBLE) < 1:
                break
    finally:
        cv2.destroyAllWindows()


if __name__ == '__main__':
    main()
