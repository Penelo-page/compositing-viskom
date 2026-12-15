"""Editor trimap manual: putih=foreground, hitam=background, abu-abu=unknown."""

import argparse
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', required=True, help='Nama foto tanpa ekstensi, misalnya IMG_1521')
    args = parser.parse_args()
    source = ROOT / 'data/working' / f'{args.image}.png'
    image = cv2.imread(str(source))
    if image is None:
        parser.error(f'Foto belum tersedia: {source}. Jalankan prepare_data.py dahulu.')
    target = ROOT / 'data/trimaps' / f'{args.image}.png'
    target.parent.mkdir(parents=True, exist_ok=True)
    mask = cv2.imread(str(target), cv2.IMREAD_GRAYSCALE) if target.exists() else None
    if mask is None:
        mask = np.full(image.shape[:2], 128, dtype=np.uint8)
    if mask.shape != image.shape[:2]:
        parser.error('Ukuran trimap lama berbeda; gunakan ukuran working image yang sama.')
    if not np.isin(mask, [0, 128, 255]).all():
        parser.error('Trimap lama mengandung nilai selain 0, 128, 255.')
    state = {'value': 255, 'radius': 20, 'drawing': False, 'previous': None}
    undo = []

    def paint(event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN:
            undo.append(mask.copy())
            del undo[:-15]
            state['drawing'] = True
            state['previous'] = (x, y)
        if state['drawing'] and event in (cv2.EVENT_LBUTTONDOWN, cv2.EVENT_MOUSEMOVE):
            cv2.line(mask, state['previous'], (x, y), state['value'], state['radius'] * 2)
            cv2.circle(mask, (x, y), state['radius'], state['value'], -1)
            state['previous'] = (x, y)
        if event == cv2.EVENT_LBUTTONUP:
            state['drawing'] = False

    window = 'Trimap - manual annotation'
    cv2.namedWindow(window, cv2.WINDOW_AUTOSIZE)
    cv2.setMouseCallback(window, paint)
    print('1=putih/objek, 2=hitam/latar, 3=abu/unknown; [ dan ]=ukuran kuas')
    print('Klik-seret untuk mewarnai. U=undo, S=simpan, Q=keluar.')
    print('Isi putih di bagian dalam objek, hitam di latar, sisakan abu-abu di tepi.')
    try:
        while True:
            colors = np.zeros_like(image)
            colors[mask == 0] = (180, 60, 20)
            colors[mask == 128] = (0, 190, 190)
            colors[mask == 255] = (50, 190, 50)
            view = cv2.addWeighted(image, 0.7, colors, 0.3, 0)
            label = {0: 'BACKGROUND', 128: 'UNKNOWN', 255: 'FOREGROUND'}[state['value']]
            cv2.putText(view, f'{label} r={state["radius"]} | 1/2/3 [/] U S Q',
                        (8, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 3)
            cv2.putText(view, f'{label} r={state["radius"]} | 1/2/3 [/] U S Q',
                        (8, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            cv2.imshow(window, view)
            key = cv2.waitKey(20) & 0xFF
            if key in (ord('1'), ord('2'), ord('3')):
                state['value'] = {ord('1'): 255, ord('2'): 0, ord('3'): 128}[key]
            elif key == ord('['):
                state['radius'] = max(1, state['radius'] - 5)
            elif key == ord(']'):
                state['radius'] = min(200, state['radius'] + 5)
            elif key == ord('u') and undo:
                mask[:] = undo.pop()
            elif key == ord('s'):
                if all(np.any(mask == value) for value in [0, 128, 255]):
                    if not cv2.imwrite(str(target), mask):
                        raise OSError(f'Gagal menyimpan {target}')
                    print(f'Tersimpan: {target}')
                else:
                    print('Belum disimpan: trimap harus memiliki putih, hitam, dan abu-abu.')
            elif key in (ord('q'), 27):
                break
            if cv2.getWindowProperty(window, cv2.WND_PROP_VISIBLE) < 1:
                break
    finally:
        cv2.destroyAllWindows()


if __name__ == '__main__':
    main()
