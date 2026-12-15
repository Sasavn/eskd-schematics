# -*- coding: utf-8 -*-
"""УГО элементов (миксин к Sheet). Двухвыводные элементы: вывод p1 в (x, y), направление d = 'r'|'l'|'u'|'d',
длина по умолчанию 15 мм (сетка 5 мм). Возвращают концы выводов; надписи - позиционное обозначение (3,5 мм) и
номинал (2,5 мм) справа или над УГО (ГОСТ 2.702-2011, 5.3.11; ГОСТ 2.701-2008, 5.6.1)."""
import math

from matplotlib.patches import Arc, Polygon

from .core import H_PIN, H_REF, H_VAL, LINE, symbol

DIRS = {'r': (1, 0), 'l': (-1, 0), 'u': (0, 1), 'd': (0, -1)}


class Symbols(object):
    # ------------------------------------------------------------------ надписи у элемента
    def labels(self, cx, cy, ref, val, horiz, half, side):
        """side: 'u' (над, номинал ближе к УГО), 'd' (под), 'ud' (обозначение над, номинал под),
        'r' / 'l' (справа / слева от вертикального УГО). half - полутолщина УГО поперёк оси."""
        if ref:
            self.ref(ref, cx, cy)
        if horiz:
            if side == 'ud':
                if ref:
                    self.text(cx, cy + half + 1.2 + H_REF / 2, ref, h=H_REF)
                if val:
                    self.text(cx, cy - half - 1.2 - H_VAL / 2, val, h=H_VAL)
                return
            s = 1 if side != 'd' else -1
            near, far = (val, ref) if s > 0 else (ref, val)
            hn, hf = (H_VAL, H_REF) if s > 0 else (H_REF, H_VAL)
            y = cy + s * (half + 1.2)
            if near:
                self.text(cx, y + s * hn / 2, near, h=hn)
                y += s * (hn + 1.0)
            if far:
                self.text(cx, y + s * hf / 2, far, h=hf)
        else:
            s = 1 if side in ('r', 'u', 'ud') else -1
            ha = 'left' if s > 0 else 'right'
            x = cx + s * (half + 1.5)
            if ref and val:
                blk = H_REF + 1.2 + H_VAL
                self.text(x, cy + blk / 2 - H_REF / 2, ref, h=H_REF, ha=ha)
                self.text(x, cy - blk / 2 + H_VAL / 2, val, h=H_VAL, ha=ha)
            elif ref or val:
                self.text(x, cy, ref or val, h=H_REF if ref else H_VAL, ha=ha)

    @staticmethod
    def _ends(x, y, d, length):
        dx, dy = DIRS[d]
        return (x, y), (x + dx * length, y + dy * length), dx, dy

    def _two(self, p1, p2):
        self.pin(p1)
        self.pin(p2)
        return p1, p2

    # ------------------------------------------------------------------ резисторы, конденсаторы (ГОСТ 2.728-74)
    @symbol
    def res(self, x, y, d='r', ref='', val='', length=15, lab=None, kind=''):
        """Резистор постоянный 10x4. kind: 'ntc' / 'ptc' - терморезистор (RK; наклонная черта с полкой и «t°»,
        для ntc ещё «-»), 'varistor' - варистор (RU; наклонная черта с полкой и «U») (ГОСТ 2.728-74, табл. 1)."""
        p1, p2, dx, dy = self._ends(x, y, d, length)
        cx, cy = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        if dx:
            self.rect(cx - 5, cy - 2, 10, 4)
        else:
            self.rect(cx - 2, cy - 5, 4, 10)
        self.line([p1, (cx - 5 * dx, cy - 5 * dy)])
        self.line([(cx + 5 * dx, cy + 5 * dy), p2])
        half = 2
        if kind:
            a, b = (cx - 4.5, cy - 4.5), (cx + 4.5, cy + 4.5)
            self.line([(a[0] - 2.5, a[1]), a, b])
            mark = {'ntc': '-t°', 'ptc': 't°', 'varistor': 'U'}[kind]
            self.text(a[0] - 2.5, a[1] - 1.0 - H_VAL / 2, mark, h=H_VAL, ha='left')
            half = 7.0
        self.labels(cx, cy, ref, val, bool(dx), half, lab or ('u' if dx else 'r'))
        return self._two(p1, p2)

    @symbol
    def pot(self, x, y, d='d', ref='', val='', length=15, lab=None, side=1):
        """Резистор переменный (ГОСТ 2.728, табл. 1, п. 4): стрелка - подвижный контакт, остриём к корпусу.
        side: +1 - движок справа (вертикальный) / снизу (горизонтальный), -1 - с другой стороны.
        Возвращает p1, p2, w (вывод движка)."""
        p1, p2 = self.res(x, y, d, '', '', length)
        dx, dy = DIRS[d]
        cx, cy = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        if dx:
            w = (cx, cy - side * 7)
            self.arrow(w, (cx, cy - side * 2), head=2.2)
            self.labels(cx, cy, ref, val, True, 2, lab or ('u' if side > 0 else 'd'))
        else:
            w = (cx + side * 7, cy)
            self.arrow(w, (cx + side * 2, cy), head=2.2)
            self.labels(cx, cy, ref, val, False, 2, lab or ('l' if side > 0 else 'r'))
        self.pin(w)
        return p1, p2, w

    @symbol
    def trim(self, x, y, d='d', ref='', val='', length=15, lab=None, side=1, tap=1, tap_len=6):
        """Резистор подстроечный (ГОСТ 2.728, табл. 1, п. 9; размеры - табл. 6, п. 5): от корпуса - стойка 4 мм,
        вывод подвижного контакта отходит от стойки на 2 мм от корпуса параллельно корпусу.
        side - сторона стойки (+1 справа/снизу), tap - куда идёт вывод (+1 к p2, -1 к p1). Возвращает p1, p2, w."""
        p1, p2 = self.res(x, y, d, '', '', length)
        dx, dy = DIRS[d]
        cx, cy = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        if dx:
            e = cy - side * 2
            self.line([(cx, e), (cx, e - side * 4)])
            j = (cx, e - side * 2)
            w = (cx + dx * tap * tap_len, j[1])
            self.labels(cx, cy, ref, val, True, 2, lab or ('u' if side > 0 else 'd'))
        else:
            e = cx + side * 2
            self.line([(e, cy), (e + side * 4, cy)])
            j = (e + side * 2, cy)
            w = (j[0], cy + dy * tap * tap_len)
            self.labels(cx, cy, ref, val, False, 2, lab or ('l' if side > 0 else 'r'))
        self.line([j, w])
        self.pin(w)
        return p1, p2, w

    @symbol
    def cap(self, x, y, d='r', ref='', val='', length=15, pol=False, lab=None):
        """Конденсатор: обкладки 8 мм, зазор 1,5 мм, той же толщины, что линии связи (ГОСТ 2.728, п. 7).
        pol=True - электролитический поляризованный: положительная обкладка (у p1) - прямоугольник 1,5 мм, «+»."""
        p1, p2, dx, dy = self._ends(x, y, d, length)
        cx, cy = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        g, pl, t = 0.75, 4.0, 1.5
        gp = g + (t if pol else 0)
        self.line([p1, (cx - gp * dx, cy - gp * dy)])
        self.line([(cx + g * dx, cy + g * dy), p2])
        if dx:
            self.line([(cx + g * dx, cy - pl), (cx + g * dx, cy + pl)])
            if pol:
                self.rect(min(cx - g * dx, cx - gp * dx), cy - pl, t, 2 * pl)
                self.text(cx - (gp + 1.8) * dx, cy + 2.6, '+', h=H_VAL)
            else:
                self.line([(cx - g * dx, cy - pl), (cx - g * dx, cy + pl)])
        else:
            self.line([(cx - pl, cy + g * dy), (cx + pl, cy + g * dy)])
            if pol:
                self.rect(cx - pl, min(cy - g * dy, cy - gp * dy), 2 * pl, t)
                self.text(cx - 2.0, cy - (gp + 2.0) * dy, '+', h=H_VAL)
            else:
                self.line([(cx - pl, cy - g * dy), (cx + pl, cy - g * dy)])
        self.labels(cx, cy, ref, val, bool(dx), pl, lab or ('u' if dx else 'r'))
        return self._two(p1, p2)

    # ------------------------------------------------------------------ полупроводники (ГОСТ 2.730-73)
    def _tri(self, cx, cy, dx, dy, s=2.5, hgt=4.4):
        px, py = -dy, dx
        tip = (cx + dx * hgt / 2, cy + dy * hgt / 2)
        base = (cx - dx * hgt / 2, cy - dy * hgt / 2)
        self.ax.add_patch(Polygon([(base[0] + px * s, base[1] + py * s), (base[0] - px * s, base[1] - py * s), tip],
                                  closed=True, fill=False, ec='k', lw=LINE * 72 / 25.4, joinstyle='miter'))
        self.rects.append((min(base[0] + px * s, base[0] - px * s, tip[0]), min(base[1] + py * s, base[1] - py * s,
                                                                                 tip[1]), 0, 0, self._owner(), 'tri'))
        return tip, px, py

    @symbol
    def diode(self, x, y, d='r', ref='', val='', length=15, kind='', lab=None):
        """Диод: линия связи проходит через треугольник (ГОСТ 2.730, табл. 5). Анод p1, катод p2.
        kind: '' диод, 'led' светоизлучающий, 'schottky' Шоттки, 'zener' стабилитрон, 'zener2' двусторонний
        (ограничитель напряжения)."""
        p1, p2, dx, dy = self._ends(x, y, d, length)
        cx, cy = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        s, hgt = 2.5, 4.4
        self.line([p1, p2])
        if kind == 'zener2':
            self._tri(cx - dx * hgt / 2, cy - dy * hgt / 2, dx, dy, s, hgt)
            _, px, py = self._tri(cx + dx * hgt / 2, cy + dy * hgt / 2, -dx, -dy, s, hgt)
            a, b = (cx + px * s, cy + py * s), (cx - px * s, cy - py * s)
            self.line([(a[0] + dx * 1.3, a[1] + dy * 1.3), a, b, (b[0] - dx * 1.3, b[1] - dy * 1.3)])
        else:
            tip, px, py = self._tri(cx, cy, dx, dy, s, hgt)
            a, b = (tip[0] + px * s, tip[1] + py * s), (tip[0] - px * s, tip[1] - py * s)
            if kind == 'schottky':
                self.line([(a[0] + dx * 0.9 - px * 1.3, a[1] + dy * 0.9 - py * 1.3), (a[0] + dx * 0.9, a[1] + dy * 0.9),
                           a, b, (b[0] - dx * 0.9, b[1] - dy * 0.9),
                           (b[0] - dx * 0.9 + px * 1.3, b[1] - dy * 0.9 + py * 1.3)])
            elif kind == 'zener':
                self.line([a, b, (b[0] - dx * 1.3, b[1] - dy * 1.3)])     # флажок внизу, к аноду
            else:
                self.line([a, b])
            if kind == 'led':
                for o in (-0.6, 1.6):
                    st = (cx + px * (s + 0.6) + dx * o, cy + py * (s + 0.6) + dy * o)
                    self.arrow(st, (st[0] + px * 2.6 + dx * 2.6, st[1] + py * 2.6 + dy * 2.6), head=1.5, role='deco')
        half = s
        if lab is None:
            lab = 'u' if dx else 'r'
            if kind == 'led':
                lab = 'd' if dx else 'l'
        if kind == 'led' and {'u': 1, 'r': 1, 'd': -1, 'l': -1}.get(lab, 0) == (1 if (py if dx else px) > 0 else -1):
            half = s + 5
        self.labels(cx, cy, ref, val, bool(dx), half, lab)
        return self._two(p1, p2)

    @symbol
    def bjt(self, x, y, kind='npn', ref='', val='', lab='r', mirror=False):
        """Биполярный транзистор в корпусе (ГОСТ 2.730): окружность D12, база слева, коллектор вверху, эмиттер
        внизу (эмиттер со стрелкой: NPN - от базы, PNP - к базе). (x, y) - центр. Возвращает {'b','c','e'}."""
        m = -1 if mirror else 1
        self.circle(x, y, 6)
        bx = x - 2 * m
        self.line([(bx, y - 4), (bx, y + 4)], lw=LINE * 1.8)
        b = (x - 11 * m, y)
        self.line([b, (bx, y)])
        ang = math.radians(60)
        L = 5.0 / math.sin(ang)
        cj, ej = (bx, y + 1.5), (bx, y - 1.5)
        ce = (cj[0] + m * L * math.sin(ang), cj[1] + L * math.cos(ang))
        ee = (ej[0] + m * L * math.sin(ang), ej[1] - L * math.cos(ang))
        self.line([cj, ce, (ce[0], y + 11)])
        if kind == 'npn':
            self.arrow(ej, ee, head=2.0)
        else:
            self.arrow(ee, ej, head=2.0)
        self.line([ee, (ee[0], y - 11)])
        pins = {'b': b, 'c': (ce[0], y + 11), 'e': (ee[0], y - 11)}
        for p in pins.values():
            self.pin(p)
        self.labels(x + (8 - 6) * m, y, ref, val, False, 6, lab if not mirror else ('l' if lab == 'r' else lab))
        return pins

    @symbol
    def mosfet(self, x, y, kind='n', ref='', val='', lab='r'):
        """МОП-транзистор с индуцированным каналом, подложка соединена с истоком (ГОСТ 2.730): затвор слева,
        сток вверху, исток внизу; стрелка подложки: n - к каналу, p - от канала. Возвращает {'g','d','s'}."""
        self.circle(x, y, 6)
        gx, chx = x - 3.2, x - 1.6
        self.line([(gx, y - 3.5), (gx, y + 3.5)])
        g = (x - 11, y - 2.5)
        self.line([g, (gx, y - 2.5)])
        for y0 in (2.2, -1.0, -4.2):
            self.line([(chx, y + y0), (chx, y + y0 + 2.0)], lw=LINE * 1.6)
        xr = x + 2.5
        self.line([(chx, y + 3.2), (xr, y + 3.2), (xr, y + 11)])
        self.line([(chx, y - 3.2), (xr, y - 3.2), (xr, y - 11)])
        if kind == 'n':
            self.arrow((xr, y), (chx + 0.1, y), head=2.0)
        else:
            self.arrow((chx, y), (xr - 0.1, y), head=2.0)
        self.line([(xr, y), (xr, y - 3.2)])
        pins = {'g': g, 'd': (xr, y + 11), 's': (xr, y - 11)}
        for p in pins.values():
            self.pin(p)
        self.labels(x + 2, y, ref, val, False, 6, lab)
        return pins

    # ------------------------------------------------------------------ прочие двухвыводные
    @symbol
    def fuse(self, x, y, d='r', ref='', val='', length=15, lab=None):
        """Предохранитель плавкий (ГОСТ 2.727): прямоугольник 10x4, линия проходит насквозь."""
        p1, p2, dx, dy = self._ends(x, y, d, length)
        cx, cy = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        if dx:
            self.rect(cx - 5, cy - 2, 10, 4)
        else:
            self.rect(cx - 2, cy - 5, 4, 10)
        self.line([p1, p2])
        self.labels(cx, cy, ref, val, bool(dx), 2, lab or ('u' if dx else 'r'))
        return self._two(p1, p2)

    @symbol
    def inductor(self, x, y, d='r', ref='', val='', length=20, core=True, lab=None):
        """Катушка, дроссель (ГОСТ 2.723): 4 полуокружности; core - ферромагнитный магнитопровод."""
        p1, p2, dx, dy = self._ends(x, y, d, length)
        cx, cy = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        n, r = 4, 1.6
        span = 2 * r * n
        st = (cx - dx * span / 2, cy - dy * span / 2)
        self.line([p1, st])
        self.line([(cx + dx * span / 2, cy + dy * span / 2), p2])
        for k in range(n):
            c = (st[0] + dx * r * (2 * k + 1), st[1] + dy * r * (2 * k + 1))
            t1, t2 = (0, 180) if dx else ((-90, 90) if dy < 0 else (90, 270))
            self.ax.add_patch(Arc(c, 2 * r, 2 * r, theta1=t1, theta2=t2, lw=LINE * 72 / 25.4))
        if core:
            if dx:
                self.line([(st[0], cy + r + 1.0), (st[0] + dx * span, cy + r + 1.0)])
            else:
                self.line([(cx - r - 1.0, st[1]), (cx - r - 1.0, st[1] + dy * span)])
        self.labels(cx, cy, ref, val, bool(dx), r + (2.2 if core else 0.4), lab or ('u' if dx else 'r'))
        return self._two(p1, p2)

    @symbol
    def crystal(self, x, y, d='d', ref='', val='', length=15, lab=None):
        """Резонатор пьезоэлектрический (ГОСТ 2.736). Код по ГОСТ 2.710: BQ (пьезоэлемент); ZQ - фильтр кварцевый,
        но в журнале «Радио» для резонатора часто пишут ZQ - выбрать одно и держать во всех документах."""
        p1, p2, dx, dy = self._ends(x, y, d, length)
        cx, cy = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        self.line([p1, (cx - 2.4 * dx, cy - 2.4 * dy)])
        self.line([(cx + 2.4 * dx, cy + 2.4 * dy), p2])
        if dx:
            for sx in (-2.4, 2.4):
                self.line([(cx + sx, cy - 3.8), (cx + sx, cy + 3.8)])
            self.rect(cx - 1.3, cy - 3.2, 2.6, 6.4)
        else:
            for sy in (-2.4, 2.4):
                self.line([(cx - 3.8, cy + sy), (cx + 3.8, cy + sy)])
            self.rect(cx - 3.2, cy - 1.3, 6.4, 2.6)
        self.labels(cx, cy, ref, val, bool(dx), 3.8, lab or ('u' if dx else 'r'))
        return self._two(p1, p2)

    @symbol
    def arrester(self, x, y, d='d', ref='', val='', length=15, lab=None):
        """Разрядник газонаполненный (ГОСТ 2.727)."""
        p1, p2, dx, dy = self._ends(x, y, d, length)
        cx, cy = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        self.circle(cx, cy, 3.6)
        g = 0.9
        self.line([p1, (cx - dx * g, cy - dy * g)])
        self.line([(cx + dx * g, cy + dy * g), p2])
        px, py = -dy, dx
        for sgn in (-1, 1):
            c = (cx + sgn * dx * g, cy + sgn * dy * g)
            self.line([(c[0] - px * 2.0, c[1] - py * 2.0), (c[0] + px * 2.0, c[1] + py * 2.0)], lw=LINE * 1.5)
        self.ax.add_patch(Polygon([(cx + px * 2.3 - 0.45, cy + py * 2.3), (cx + px * 2.3, cy + py * 2.3 + 0.45),
                                   (cx + px * 2.3 + 0.45, cy + py * 2.3), (cx + px * 2.3, cy + py * 2.3 - 0.45)],
                                  closed=True, fc='k', ec='k', lw=0))
        self.labels(cx, cy, ref, val, bool(dx), 3.6, lab or ('u' if dx else 'r'))
        return self._two(p1, p2)

    @symbol
    def button(self, x, y, d='r', ref='', length=15, legend='', lab=None):
        """Кнопочный выключатель с замыкающим контактом с самовозвратом (ГОСТ 2.755, ГОСТ 2.721 табл. 6 п. 13):
        толкатель - со стороны +perp (горизонтальная - сверху, вертикальная - слева)."""
        p1, p2, dx, dy = self._ends(x, y, d, length)
        cx, cy = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        px, py = (-dy, dx) if dx else (-1, 0)
        a, b = (cx - dx * 3, cy - dy * 3), (cx + dx * 3, cy + dy * 3)
        self.line([p1, a])
        self.line([b, p2])
        self.line([a, (b[0] + dx * 0.4 + px * 2.4, b[1] + dy * 0.4 + py * 2.4)])
        m1, m2 = (cx + px * 1.2, cy + py * 1.2), (cx + px * 4.2, cy + py * 4.2)
        self.line([m1, m2], ls=(0, (1.2, 0.8)))
        q1, q2 = (m2[0] - dx * 1.6, m2[1] - dy * 1.6), (m2[0] + dx * 1.6, m2[1] + dy * 1.6)
        self.line([(q1[0] - px * 0.8, q1[1] - py * 0.8), q1, q2, (q2[0] - px * 0.8, q2[1] - py * 0.8)])
        if ref:
            self.ref(ref, cx, cy)
        if dx:
            if ref:
                self.text(cx, cy - 1.2 - H_REF / 2, ref, h=H_REF)
            if legend:
                self.text(cx, cy + 4.2 + 1.0 + H_VAL / 2, legend, h=H_VAL)
        else:
            if ref:
                self.text(cx + 1.6, cy + (2.0 if legend else 0), ref, h=H_REF, ha='left')
            if legend:
                self.text(cx + 1.6, cy - 2.6, legend, h=H_VAL, ha='left')
        return self._two(p1, p2)

    @symbol
    def contact(self, x, y, d='d', ref='', length=15, kind='no', lab='r'):
        """Контакт (ГОСТ 2.755): kind 'no' - замыкающий, 'nc' - размыкающий."""
        p1, p2, dx, dy = self._ends(x, y, d, length)
        cx, cy = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        px, py = -dy, dx
        a, b = (cx - dx * 3, cy - dy * 3), (cx + dx * 3, cy + dy * 3)
        self.line([p1, a])
        self.line([b, p2])
        if kind == 'nc':
            hook = (b[0] + px * 2.0, b[1] + py * 2.0)
            self.line([b, hook])
            self.line([a, (a[0] + dx * 6.9 + px * 2.3, a[1] + dy * 6.9 + py * 2.3)])
        else:
            self.line([a, (b[0] + px * 2.6 + dx * 0.4, b[1] + py * 2.6 + dy * 0.4)])
        self.labels(cx, cy, ref, '', bool(dx), 2.6, lab)
        return self._two(p1, p2)

    @symbol
    def coil(self, x, y, d='d', ref='', val='', length=15, lab=None, w=12, h=6):
        """Катушка электромеханического устройства, обмотка реле (ГОСТ 2.756-76, табл. 1 п. 1; размеры 12x6):
        выводы подходят к ДЛИННЫМ сторонам прямоугольника (иначе это резистор)."""
        p1, p2, dx, dy = self._ends(x, y, d, length)
        cx, cy = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        if dy:
            self.rect(cx - w / 2, cy - h / 2, w, h)
        else:
            self.rect(cx - h / 2, cy - w / 2, h, w)
        self.line([p1, (cx - h / 2 * dx, cy - h / 2 * dy)])
        self.line([(cx + h / 2 * dx, cy + h / 2 * dy), p2])
        self.labels(cx, cy, ref, val, bool(dx), (h if dx else w) / 2, lab or ('u' if dx else 'r'))
        return self._two(p1, p2)

    @symbol
    def transformer(self, x, y, h=20, ref='', val='', n=4, core=True):
        """Трансформатор (ГОСТ 2.723); (x, y) - центр. Выводы: '1'/'2' - первичная (слева), '3'/'4' - вторичная."""
        r = h / (2.0 * n)
        xl, xr = x - 4.5, x + 4.5
        for k in range(n):
            cy = y + h / 2 - r - 2 * r * k
            self.ax.add_patch(Arc((xl, cy), 2 * r, 2 * r, theta1=-90, theta2=90, lw=LINE * 72 / 25.4))
            self.ax.add_patch(Arc((xr, cy), 2 * r, 2 * r, theta1=90, theta2=270, lw=LINE * 72 / 25.4))
        if core:
            self.line([(x, y - h / 2 - 1), (x, y + h / 2 + 1)])
        if ref:
            self.ref(ref, x, y)
            self.text(x, y + h / 2 + 2.5 + H_REF / 2, ref, h=H_REF)
        if val:
            self.text(x, y - h / 2 - 2 - H_VAL / 2, val, h=H_VAL)
        pins = {'1': (xl, y + h / 2), '2': (xl, y - h / 2), '3': (xr, y + h / 2), '4': (xr, y - h / 2)}
        for p in pins.values():
            self.pin(p)
        return pins
