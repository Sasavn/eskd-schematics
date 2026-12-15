# -*- coding: utf-8 -*-
"""Просмотр листа кусками - чтобы смотреть чертёж глазами, не набивая контекст десятками картинок.

    python -m eskd.view tiles sheet.png out_dir [--size 95] [--bottom 60] - плитки поля схемы (A4 - 6-9 штук)
    python -m eskd.view crop sheet.png x0 y0 x1 y1 out.png [--px 900]   - вырезка по мм листа (y вверх)
    python -m eskd.view spots sheet.png out.png x:y[:подпись] ...       - сетка вырезок 30x30 мм вокруг точек
                                                                          (координаты из замечаний check)"""
import argparse
import os

from PIL import Image, ImageDraw

FMT = {'A4': (210, 297), 'A3': (420, 297)}


def _open(path, fmt):
    im = Image.open(path).convert('RGB')
    W, H = FMT[fmt] if fmt else ((210, 297) if im.size[0] < im.size[1] else (420, 297))
    return im, im.size[0] / float(W), H


def crop(path, x0, y0, x1, y1, out, px=900, fmt=None):
    im, k, H = _open(path, fmt)
    c = im.crop((int(x0 * k), int((H - y1) * k), int(x1 * k), int((H - y0) * k)))
    if max(c.size) > px:
        f = px / float(max(c.size))
        c = c.resize((int(c.size[0] * f), int(c.size[1] * f)), Image.LANCZOS)
    c.save(out)
    return out


def tiles(path, outdir, size=95, overlap=10, fmt=None, px=760, bottom=60):
    """Плитки только по полю схемы (над основной надписью: bottom=60 для листа 1, 20 для следующих).
    A4 - 6-9 плиток."""
    im, k, H = _open(path, fmt)
    W = im.size[0] / k
    os.makedirs(outdir, exist_ok=True)
    res = []
    step = size - overlap
    y = H - 5
    r = 0
    while y > bottom + overlap:
        x = 20
        c = 0
        while x < W - 5 - overlap:
            out = os.path.join(outdir, 't_r%dc%d.png' % (r, c))
            crop(path, x, max(bottom, y - size), min(W - 5, x + size), y, out, px, fmt)
            res.append(out)
            x += step
            c += 1
        y -= step
        r += 1
    return res


def spots(path, out, pts, size=30, cell=300, cols=4, fmt=None):
    im, k, H = _open(path, fmt)
    rows = (len(pts) + cols - 1) // cols
    M = Image.new('RGB', (cols * cell, rows * (cell + 20)), 'white')
    d = ImageDraw.Draw(M)
    for i, p in enumerate(pts):
        x, y, lab = p[0], p[1], (p[2] if len(p) > 2 else '')
        h = size / 2.0
        c = im.crop((int((x - h) * k), int((H - y - h) * k), int((x + h) * k), int((H - y + h) * k)))
        c = c.resize((cell, cell), Image.LANCZOS)
        cd = ImageDraw.Draw(c)
        cd.ellipse((cell / 2 - 9, cell / 2 - 9, cell / 2 + 9, cell / 2 + 9), outline=(255, 0, 0), width=2)
        r, col = divmod(i, cols)
        M.paste(c, (col * cell, r * (cell + 20) + 20))
        d.text((col * cell + 4, r * (cell + 20) + 4), '%d (%g, %g) %s' % (i + 1, x, y, lab), fill=(0, 0, 160))
    M.save(out)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['tiles', 'crop', 'spots'])
    ap.add_argument('png')
    ap.add_argument('rest', nargs='*')
    ap.add_argument('--size', type=float, default=95)
    ap.add_argument('--px', type=int, default=760)
    ap.add_argument('--bottom', type=float, default=60, help='верх основной надписи: 60 (лист 1) или 20')
    ap.add_argument('--fmt', default=None)
    a = ap.parse_args()
    if a.cmd == 'tiles':
        for t in tiles(a.png, a.rest[0], a.size, fmt=a.fmt, px=a.px, bottom=a.bottom):
            print(t)
    elif a.cmd == 'crop':
        x0, y0, x1, y1 = map(float, a.rest[:4])
        print(crop(a.png, x0, y0, x1, y1, a.rest[4], a.px, a.fmt))
    else:
        pts = []
        for s in a.rest[1:]:
            v = s.split(':')
            pts.append((float(v[0]), float(v[1]), v[2] if len(v) > 2 else ''))
        print(spots(a.png, a.rest[0], pts, fmt=a.fmt))


if __name__ == '__main__':
    main()
