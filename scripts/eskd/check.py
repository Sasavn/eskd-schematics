# -*- coding: utf-8 -*-
"""Проверка листа по записанной геометрии (без распознавания картинки). Коды:
  E JUNC  - T-узел / сходятся 3+ линии без точки (или провод упирается в линию УГО)
  W CROSS - узел «крестом» с точкой: ГОСТ 2.721 его допускает, но при копировании точка теряется - развести на два Т
  E DOT   - точка, где ничего не ветвится
  E END   - конец провода ни к чему не подходит (нет вывода, узла, зажима, стрелки, общей точки)
  E THRU  - провод проходит через корпус УГО или блок
  E OVER  - провода наложены друг на друга
  W WIDTH - провод отличается по толщине от стандартной линии связи
  W RASTER- на листе с проводами есть растровая подложка
  W GAP   - параллельные провода ближе 3 мм (ГОСТ 2.701-2008, 5.3.4)
  E TXT   - надпись ближе 0,25 мм к линии или касается УГО
  E TT    - надписи наезжают друг на друга
  W NEAR  - надписи на одной строке вплотную (меньше 1,5 мм) - читаются слитно («XS1» + «1» = «XS11»)
  E OUT   - графика или надпись за рамкой, на основной надписи или графе 26
  E REF   - одно позиционное обозначение у разных элементов
  E LOGARR- стрелка у вывода логического элемента (ГОСТ 2.743-91, 2.1.5)
  W NOARR - связь между блоками функциональной схемы без стрелки
  W BUSEND- линия групповой связи выступает за последний ввод
  W FONT  - нет шрифта GOST type A"""
import math
from collections import defaultdict

import numpy as np

from . import core

EPS = 0.05
CELL = 5.0


def _same(p, q, e=EPS):
    return abs(p[0] - q[0]) < e and abs(p[1] - q[1]) < e


def _on_seg(p, a, b, e=EPS):
    ax, ay = a
    bx, by = b
    L = math.hypot(bx - ax, by - ay)
    if L < 1e-9:
        return False
    t = ((p[0] - ax) * (bx - ax) + (p[1] - ay) * (by - ay)) / (L * L)
    if t * L < e or (1 - t) * L < e:
        return False
    return abs((bx - ax) * (ay - p[1]) - (ax - p[0]) * (by - ay)) / L < e


class _Grid(object):
    def __init__(self, segs):
        self.cells = defaultdict(list)
        for s in segs:
            x0, x1 = sorted((s.a[0], s.b[0]))
            y0, y1 = sorted((s.a[1], s.b[1]))
            for i in range(int(x0 // CELL) - 1, int(x1 // CELL) + 2):
                for j in range(int(y0 // CELL) - 1, int(y1 // CELL) + 2):
                    self.cells[(i, j)].append(s)

    def near(self, p):
        return self.cells.get((int(p[0] // CELL), int(p[1] // CELL)), [])


def _arms(p, grid):
    arms = []
    for s in grid.near(p):
        a, b = s.a, s.b
        if _same(p, a):
            arms.append((math.atan2(b[1] - a[1], b[0] - a[0]), s))
        elif _same(p, b):
            arms.append((math.atan2(a[1] - b[1], a[0] - b[0]), s))
        elif _on_seg(p, a, b):
            arms.append((math.atan2(b[1] - a[1], b[0] - a[0]), s))
            arms.append((math.atan2(a[1] - b[1], a[0] - b[0]), s))
    uniq = []
    for ang, s in arms:
        for u in uniq:
            if abs(math.atan2(math.sin(ang - u[0]), math.cos(ang - u[0]))) < 1e-3:
                u[1].append(s)
                break
        else:
            uniq.append([ang, [s]])
    return uniq


def _inside(p, r, m=0.0):
    x, y, w, h = r[:4]
    return x + m < p[0] < x + w - m and y + m < p[1] < y + h - m


def _on_rect_edge(p, r, e=0.3):
    x, y, w, h = r[:4]
    return ((abs(p[0] - x) < e or abs(p[0] - x - w) < e) and y - e <= p[1] <= y + h + e) or \
           ((abs(p[1] - y) < e or abs(p[1] - y - h) < e) and x - e <= p[0] <= x + w + e)


def check(s, dpi=200, text=True):
    iss = []

    def add(level, code, p, msg):
        iss.append((level, code, round(p[0], 1), round(p[1], 1), msg))

    area = s.area()
    segs = [g for g in s.segs if g.role in ('wire', 'bus', 'sym')]
    # Проверяем фактическую толщину, включая изменения после отрисовки.
    wires = [a for a, role in s.line_artists if role == 'wire' and a.get_visible()]
    for artist in wires:
        width = artist.get_linewidth() / core.MM_PT
        xy = artist.get_xydata()
        if len(xy) >= 2 and not math.isclose(width, core.LINE, abs_tol=1e-6):
            add('W', 'WIDTH', xy[0], f'провод {width:.3f} мм, ожидается {core.LINE:.3f} мм')
    if wires and any(im.get_visible() for im in s.ax.images):
        add('W', 'RASTER', area[:2], 'на листе есть растр: проверьте стыки и толщину линий вручную')
    grid = _Grid(segs)
    dots = [(d[0], d[1]) for d in s.dots if d[3][0] not in ('arrester',)]
    pins = s.pins
    tips = [a[0] for a in s.arrows] + [a[1] for a in s.arrows]

    def in_area(p):
        return area[0] <= p[0] <= area[2] and area[1] <= p[1] <= area[3]

    # ---------------------------------------------------------------- узлы, точки, концы
    cand = []
    for g in segs:
        cand += [g.a, g.b]
    cand += dots
    seen = set()
    for p in cand:
        key = (round(p[0] / 0.1), round(p[1] / 0.1))
        if key in seen:
            continue
        seen.add(key)
        if not in_area(p):
            continue
        uniq = _arms(p, grid)
        nd = len(uniq)
        thick = any(any(x.role == 'bus' for x in u[1]) for u in uniq)
        diag = any(abs(math.sin(2 * u[0])) > 0.5 for u in uniq)
        if thick and diag:
            continue                                   # ввод в линию групповой связи под 45° - без точки
        owners = set(x.own for u in uniq for x in u[1])
        wire = any(x.role in ('wire', 'bus') for u in uniq for x in u[1])
        has_dot = any(math.hypot(d[0] - p[0], d[1] - p[1]) < 0.35 for d in dots)
        wire_dirs = sum(1 for u in uniq if any(x.role in ('wire', 'bus') for x in u[1]))
        at_pin = any(_same(p, q, 0.05) for q in pins)
        sym_owners = set(x.own for u in uniq for x in u[1] if x.role == 'sym')
        if at_pin and wire_dirs <= 1 and len(sym_owners) <= 1:
            nd = min(nd, 2)                            # провод пришёл к выводу УГО (вершина гнезда и т. п.)
        if nd >= 3 and wire and len(owners) > 1:
            if not has_dot:
                add('E', 'JUNC', p, 'сходятся %d линии без точки соединения' % nd)
            elif nd >= 4:
                add('W', 'CROSS', p, 'узел «крестом» с точкой - развести на два Т-узла')
        elif has_dot and nd < 3:
            add('E', 'DOT', p, 'точка, а ветвления нет (линий: %d)' % nd)
        if nd == 1 and wire and all(x.role in ('wire', 'bus') for x in uniq[0][1]):
            ok = any(math.hypot(q[0] - p[0], q[1] - p[1]) < 0.35 for q in pins + tips)
            ok = ok or any(abs(math.hypot(c[0] - p[0], c[1] - p[1]) - c[2]) < 0.35 for c in s.circles)
            ok = ok or any(_on_rect_edge(p, r) for r in s.rects if r[5] in ('block', 'sym'))
            if not ok and not thick:
                add('E', 'END', p, 'конец провода ни к чему не подходит')

    # ---------------------------------------------------------------- провод через корпус
    for g in segs:
        if g.role != 'wire':
            continue
        for r in s.rects:
            if r[5] not in ('sym', 'block') or r[2] * r[3] < 1 or r[4] == g.own:
                continue
            for t in np.linspace(0.03, 0.97, 30):
                q = (g.a[0] + (g.b[0] - g.a[0]) * t, g.a[1] + (g.b[1] - g.a[1]) * t)
                if _inside(q, r, 0.3):
                    add('E', 'THRU', q, 'провод проходит через корпус УГО / блока')
                    break

    # ---------------------------------------------------------------- наложение и сближение проводов
    ws = [g for g in segs if g.role == 'wire']
    for i in range(len(ws)):
        a = ws[i]
        ha = abs(a.a[1] - a.b[1]) < EPS
        va = abs(a.a[0] - a.b[0]) < EPS
        if not (ha or va):
            continue
        for j in range(i + 1, len(ws)):
            b = ws[j]
            hb = abs(b.a[1] - b.b[1]) < EPS
            vb = abs(b.a[0] - b.b[0]) < EPS
            if (ha and hb) or (va and vb):
                k = 1 if ha else 0          # координата, по которой отрезки параллельны
                o = 0 if ha else 1
                lo = max(min(a.a[o], a.b[o]), min(b.a[o], b.b[o]))
                hi = min(max(a.a[o], a.b[o]), max(b.a[o], b.b[o]))
                dist = abs(a.a[k] - b.a[k])
                if hi - lo > 0.3 and dist < EPS:
                    p = ((lo + hi) / 2, a.a[k]) if ha else (a.a[k], (lo + hi) / 2)
                    add('E', 'OVER', p, 'провода наложены друг на друга')
                elif hi - lo > 2.0 and EPS <= dist < 3.0 - 0.01 and a.own != b.own:
                    p = ((lo + hi) / 2, a.a[k]) if ha else (a.a[k], (lo + hi) / 2)
                    add('W', 'GAP', p, 'параллельные линии связи в %.1f мм (нужно не меньше 3)' % dist)

    # ---------------------------------------------------------------- стрелки
    for tip, base, own in s.arrows:
        for x1, y1, x2, y2 in s.logic_pins:
            if _same(tip, (x1, y1), 0.5) or _same(tip, (x2, y2), 0.5) or _on_seg(tip, (x1, y1), (x2, y2), 0.3):
                add('E', 'LOGARR', tip, 'стрелка у вывода логического элемента (ГОСТ 2.743-91, 2.1.5)')
    if s.blocks:
        by_own = defaultdict(list)
        for g in s.segs:
            if g.role == 'wire':
                by_own[g.own].append(g)
        arrowed = set(a[2] for a in s.arrows)
        brect = [(b.x, b.y, b.w, b.h) for b in s.blocks]
        for own, gs in by_own.items():
            cnt = defaultdict(int)
            for g in gs:
                cnt[(round(g.a[0], 2), round(g.a[1], 2))] += 1
                cnt[(round(g.b[0], 2), round(g.b[1], 2))] += 1
            ends = [p for p, c in cnt.items() if c == 1]
            on_blk = [p for p in ends if any(_on_rect_edge(p, r) for r in brect)]
            if len(on_blk) >= 2 and own not in arrowed:
                add('W', 'NOARR', on_blk[-1], 'связь между блоками без стрелки')

    # ---------------------------------------------------------------- шины
    ends = [g.a for g in s.segs if g.role == 'wire'] + [g.b for g in s.segs if g.role == 'wire']
    for pts, own in s.buses:
        for p in (pts[0], pts[-1]):
            if not any(_same(p, q, 0.3) for q in ends + tips):
                add('W', 'BUSEND', p, 'линия групповой связи выступает за последний ввод')

    # ---------------------------------------------------------------- позиционные обозначения
    who = defaultdict(set)
    for ref, own, pos in s.refs:
        if not ref.endswith('*'):
            who[ref].add(own)
    for ref, owns in who.items():
        if len(owns) > 1:
            pos = [r[2] for r in s.refs if r[0] == ref][1]
            add('E', 'REF', pos, 'обозначение %s у %d разных элементов' % (ref, len(owns)))

    # ---------------------------------------------------------------- за пределами поля
    for g in s.segs:
        if g.role in ('frame',):
            continue
        for p in (g.a, g.b):
            if not in_area(p) or any(_inside(p, r) for r in s.forbid):
                add('E', 'OUT', p, 'линия за полем схемы / на основной надписи')
                break

    if text:
        iss += _text_check(s, dpi)
    if not core.FONT.startswith('GOST'):
        iss.append(('W', 'FONT', 0, 0, 'нет шрифта GOST type A - надписи шрифтом %s' % core.FONT))
    out = []
    for it in iss:
        if not any(o[1] == it[1] and abs(o[2] - it[2]) < 0.3 and abs(o[3] - it[3]) < 0.3 for o in out):
            out.append(it)
    return out


def _text_check(s, dpi):
    fig, ax = s.fig, s.ax
    old = fig.get_dpi()
    fig.set_dpi(dpi)
    texts = [t for t in s.texts if t.artist.get_text().strip()]
    arts = [a for a in list(ax.lines) + list(ax.patches)]
    over = set(id(a) for a, role in getattr(s, 'line_artists', []) if role == 'over')

    def layer(show_text):
        for t in texts:
            t.artist.set_visible(show_text)
        for a in arts:
            a.set_visible((not show_text) and id(a) not in over)
        fig.canvas.draw()
        return np.asarray(fig.canvas.buffer_rgba())[:, :, :3].mean(axis=2) < 160

    T, G = layer(True), layer(False)
    for t in texts:
        t.artist.set_visible(True)
    for a in arts:
        a.set_visible(True)
    fig.set_dpi(old)
    k = max(1, int(round(0.25 / 25.4 * dpi)))
    g = G.copy()
    for i in range(1, k + 1):
        g[i:, :] |= G[:-i, :]
        g[:-i, :] |= G[i:, :]
    g2 = g.copy()
    for i in range(1, k + 1):
        g2[:, i:] |= g[:, :-i]
        g2[:, :-i] |= g[:, i:]
    both = T & g2
    H = T.shape[0]
    fig.set_dpi(dpi)
    rn = fig.canvas.get_renderer()
    mm = 25.4 / dpi
    iss, boxes = [], []
    area = s.area()
    for t in texts:
        bb = t.artist.get_window_extent(rn)
        x0, x1 = int(max(0, bb.x0)), int(bb.x1) + 1
        y0, y1 = int(max(0, H - bb.y1)), int(H - bb.y0) + 1
        c = ((bb.x0 + bb.x1) / 2 * mm, (bb.y0 + bb.y1) / 2 * mm)
        ys, xs = np.nonzero(T[y0:y1, x0:x1])
        if len(xs):
            boxes.append((x0 + xs.min(), y0 + ys.min(), x0 + xs.max(), y0 + ys.max(), t, c))
        if t.role == 'frame':
            continue
        n = int(both[y0:y1, x0:x1].sum())
        if n > 3:
            iss.append(('E', 'TXT', round(c[0], 1), round(c[1], 1),
                        'надпись «%s» касается линии или УГО' % t.artist.get_text()))
        if not (area[0] <= c[0] <= area[2] and area[1] <= c[1] <= area[3]) or \
                any(_inside(c, r) for r in s.forbid):
            iss.append(('E', 'OUT', round(c[0], 1), round(c[1], 1),
                        'надпись «%s» за полем схемы' % t.artist.get_text()))
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            ox = min(a[2], b[2]) - max(a[0], b[0])
            oy = min(a[3], b[3]) - max(a[1], b[1])
            if ox > 1 and oy > 1:
                iss.append(('E', 'TT', round(a[5][0], 1), round(a[5][1], 1), 'надписи «%s» и «%s» наезжают'
                            % (a[4].artist.get_text(), b[4].artist.get_text())))
            elif a[4].role != 'frame' and b[4].role != 'frame' and \
                    oy > 0.5 * min(a[3] - a[1], b[3] - b[1]) and -1.5 / mm < ox <= 1:
                iss.append(('W', 'NEAR', round(a[5][0], 1), round(a[5][1], 1), 'надписи «%s» и «%s» вплотную'
                            % (a[4].artist.get_text(), b[4].artist.get_text())))
    fig.set_dpi(old)
    return iss


def utf8_console():
    """Русские сообщения в консоли Windows без кракозябр (иначе нужен python -X utf8)."""
    import sys
    for st in (sys.stdout, sys.stderr):
        try:
            if (st.encoding or '').lower().replace('-', '') != 'utf8':
                st.reconfigure(encoding='utf-8')
        except Exception:
            pass


def report(iss, name=''):
    utf8_console()
    ne = sum(1 for i in iss if i[0] == 'E')
    nw = len(iss) - ne
    print('==== %s: ошибок %d, предупреждений %d' % (name, ne, nw))
    for lv, code, x, y, msg in sorted(iss, key=lambda r: (r[0], r[1], -r[3], r[2])):
        print('  %s %-6s (%6.1f, %6.1f)  %s' % (lv, code, x, y, msg))
    return ne
