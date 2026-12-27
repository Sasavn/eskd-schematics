# -*- coding: utf-8 -*-
"""Лист схемы по ЕСКД: формат, рамка, основная надпись (ГОСТ Р 2.104-2023), дополнительные графы, примитивы.

Координаты - миллиметры листа, начало - левый нижний угол, ось y вверх. Каждая линия, точка, стрелка, окружность,
прямоугольник и надпись записываются в списки листа с «владельцем» (провод или конкретный экземпляр УГО) -
по ним check.py ищет узлы без точек, концы линий в воздухе, надписи на линиях и т. п."""
import functools
import math
import os
import warnings
from collections import namedtuple
from contextlib import contextmanager

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.font_manager import FontProperties, findfont  # noqa: E402
from matplotlib.patches import Circle, Polygon, Rectangle  # noqa: E402
from matplotlib.textpath import TextPath  # noqa: E402

MM_PT = 72 / 25.4
LINE = 0.35      # линии связи и УГО, мм (ГОСТ 2.701-2008, 5.5.1: 0,2-1,0; рекомендуется 0,3-0,4)
THICK = 0.7      # рамка, основная надпись, линия групповой связи
THIN = 0.2
H_REF, H_VAL, H_PIN = 3.5, 2.5, 2.5   # позиционные обозначения / прочие надписи (ГОСТ 2.304: ряд 2,5; 3,5; 5; 7)
TXT_GAP = 1.1    # зазор от линии до надписи над ней, мм
SHEET_BREAK_ARROWS = False   # ГОСТ 2.701, 5.5.3: переход на другой лист - обрыв БЕЗ стрелки (True - со стрелкой)

FORMATS = {'A4': (210, 297), 'A3': (420, 297)}   # A4 - только книжный (ГОСТ Р 2.104-2023, Б.5)

Seg = namedtuple('Seg', 'a b own role lw')
Txt = namedtuple('Txt', 'artist own role')


def _pick_font():
    for name in ('GOST type A', 'GOST Common', 'osifont'):
        try:
            findfont(FontProperties(family=name), fallback_to_default=False)
            return name
        except Exception:
            continue
    warnings.warn('Шрифт GOST type A не найден - надписи будут шрифтом DejaVu Sans (шире и не по ГОСТ 2.304)')
    return 'DejaVu Sans'


FONT = _pick_font()
FAMILY = [FONT, 'DejaVu Sans']          # недостающие глифы (–, ≥, ▷, ∞) берутся из DejaVu Sans
_CAP = TextPath((0, 0), 'H', size=100, prop=FontProperties(family=FONT)).get_extents().height / 100.0


def fs(h):
    """Кегль (pt) по высоте прописной буквы h, мм."""
    return h / _CAP * MM_PT


def fix_glyphs(s):
    """В GOST type A знак «×» нарисован как «Ч» - заменяем на «x»."""
    return s.replace('×', 'x') if FONT.startswith('GOST') else s


def text_w(s, h):
    """Ширина надписи, мм (по контурам глифов)."""
    if not s.strip():
        return len(s) * h * 0.3
    tp = TextPath((0, 0), fix_glyphs(s), size=fs(h), prop=FontProperties(family=FONT))
    return tp.get_extents().x1 / MM_PT


def symbol(fn):
    """Метод рисует один экземпляр УГО: все его линии получают общего владельца (для проверки узлов)."""
    @functools.wraps(fn)
    def w(self, *a, **k):
        if self._own:
            return fn(self, *a, **k)
        self._cid += 1
        self._own.append((fn.__name__, self._cid))
        try:
            return fn(self, *a, **k)
        finally:
            self._own.pop()
    return w


class Sheet(object):
    """Лист схемы. fmt: 'A4' (книжный) или 'A3' (альбомный). sheet == 1 - основная надпись по форме 1 (185x55),
    иначе - по форме 2а (185x15). stamp=False - лист без рамки (например, рисунок-фрагмент)."""

    def __init__(self, code='', title='', org='', dev='', chk='', sheet=1, sheets=1, fmt='A4', lit='',
                 stamp=True, first_use='', form=1):
        self.W, self.H = FORMATS[fmt]
        self.fmt, self.code, self.title, self.org = fmt, code, title, org
        self.dev, self.chk, self.n, self.total, self.lit = dev, chk, sheet, sheets, lit
        self.form = form           # 1 - графический документ (схема), 2 - текстовый (перечень элементов)
        self.fig = plt.figure(figsize=(self.W / 25.4, self.H / 25.4))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, self.W)
        self.ax.set_ylim(0, self.H)
        self.ax.set_aspect('equal')
        self.ax.axis('off')
        self.segs, self.arrows, self.dots, self.circles, self.rects, self.texts = [], [], [], [], [], []
        self.pins, self.refs, self.logic_pins, self.blocks, self.buses = [], [], [], [], []
        self.line_artists = []
        self._own, self._cid, self._wid = [], 0, 0
        self.forbid = []           # прямоугольники, куда нельзя заходить схеме (основная надпись, графа 26)
        self.top = 5
        if stamp:
            with self._frame():
                self._draw_frame(first_use or (code.split(' ')[0] if code else ''))

    # ------------------------------------------------------------------ владельцы
    @contextmanager
    def _frame(self):
        self._own.append(('frame', 0))
        try:
            yield
        finally:
            self._own.pop()

    @contextmanager
    def group(self, name='group'):
        """Составное УГО, нарисованное своими средствами (например, триггер из прямоугольника и линий)."""
        if self._own:
            yield
            return
        self._cid += 1
        self._own.append((name, self._cid))
        try:
            yield
        finally:
            self._own.pop()

    def _owner(self):
        if self._own:
            return self._own[-1]
        self._wid += 1
        return ('wire', self._wid)

    def _role(self, role):
        if role:
            return role
        if self._own:
            return 'frame' if self._own[-1][0] == 'frame' else 'sym'
        return 'wire'

    # ------------------------------------------------------------------ примитивы
    def line(self, pts, lw=LINE, ls='-', role=None):
        own, role = self._owner(), self._role(role)
        if ls not in ('-', 'solid') and role in ('wire', 'sym'):
            role = 'deco'
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        art = self.ax.plot(xs, ys, color='k', lw=lw * MM_PT, ls=ls, solid_capstyle='butt', solid_joinstyle='miter',
                           dash_capstyle='butt')[0]
        self.line_artists.append((art, role))
        for a, b in zip(pts, pts[1:]):
            a, b = (float(a[0]), float(a[1])), (float(b[0]), float(b[1]))
            if math.hypot(b[0] - a[0], b[1] - a[1]) > 1e-9:
                self.segs.append(Seg(a, b, own, role, lw))
        return own

    def normalize_wires(self):
        """Привести уже нарисованные провода к LINE. Шины, УГО и рамку не менять."""
        for artist, role in self.line_artists:
            if role == 'wire':
                artist.set_linewidth(LINE * MM_PT)
        self.segs[:] = [g._replace(lw=LINE) if g.role == 'wire' else g for g in self.segs]

    def wire(self, *pts):
        """Линия электрической связи (провод)."""
        saved, self._own = self._own, []
        try:
            return self.line(list(pts), role='wire')
        finally:
            self._own = saved

    def rect(self, x, y, w, h, lw=LINE, ls='-', role=None, fill=False):
        own, role = self._owner(), self._role(role)
        if ls not in ('-', 'solid') and role == 'sym':
            role = 'outline'
        self.ax.add_patch(Rectangle((x, y), w, h, fill=fill, fc='k' if fill else 'w', ec='k', lw=lw * MM_PT, ls=ls))
        self.rects.append((x, y, w, h, own, role))

    def circle(self, x, y, r, lw=LINE, fill=False):
        own = self._owner()
        self.ax.add_patch(Circle((x, y), r, fill=fill, fc='k' if fill else 'w', ec='k', lw=lw * MM_PT))
        self.circles.append((x, y, r, own, fill))

    def dot(self, x, y, r=0.75):
        """Точка электрического соединения (ГОСТ 2.721-74, табл. 6в, п. 6)."""
        own = self._owner()
        self.ax.add_patch(Circle((x, y), r, fc='k', ec='k', lw=0))
        self.dots.append((x, y, r, own))

    def arrow(self, a, b, head=2.5, lw=LINE, role=None):
        """Отрезок a-b с залитой стрелкой в точке b."""
        own = self.line([a, b], lw=lw, role=role)
        self._head(a, b, head, own)

    def _head(self, a, b, head, own):
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        p1 = (b[0] - head * math.cos(ang - 0.3), b[1] - head * math.sin(ang - 0.3))
        p2 = (b[0] - head * math.cos(ang + 0.3), b[1] - head * math.sin(ang + 0.3))
        self.ax.add_patch(Polygon([tuple(b), p1, p2], closed=True, fc='k', ec='k', lw=0))
        self.arrows.append((tuple(b), (b[0] - head * math.cos(ang), b[1] - head * math.sin(ang)), own))

    def text(self, x, y, s, h=H_VAL, ha='center', va='center', rot=0, role=None):
        """Надпись; (x, y) - середина высоты прописных букв (va='center') или линия шрифта (va='baseline').
        Многострочная (\\n) - строки с шагом 1,6 h, блок по центру y."""
        s = fix_glyphs(str(s))
        lines = s.split('\n')
        n = len(lines)
        own = self._owner()
        for k, ln in enumerate(lines):
            dy = ((n - 1) / 2.0 - k) * 1.6 * h
            t = math.radians(rot)
            bx = x - math.sin(t) * dy
            by = y + math.cos(t) * dy
            if va == 'center':
                bx += math.sin(t) * h / 2
                by -= math.cos(t) * h / 2
            art = self.ax.text(bx, by, ln, fontsize=fs(h), ha=ha, va='baseline', rotation=rot,
                               rotation_mode='anchor', fontfamily=FAMILY)
            self.texts.append(Txt(art, own, role or ('frame' if own[0] == 'frame' else 'text')))

    def name(self, x, y, s, h=H_VAL, ha='left'):
        """Имя цепи / метка; «~» - черта сверху над следующей частью: '~OE', 'PB2/~SS'."""
        if '~' not in s:
            self.text(x, y, s, h=h, ha=ha)
            return
        a, b = s.split('~', 1)
        full = a + b
        self.text(x, y, full, h=h, ha=ha)
        wf, wb = text_w(full, h), text_w(b, h)
        x0 = x if ha == 'left' else (x - wf if ha == 'right' else x - wf / 2)
        self.line([(x0 + wf - wb + 0.1, y + h / 2 + 0.6), (x0 + wf, y + h / 2 + 0.6)], lw=LINE * 0.7, role='over')

    def label_above(self, x, y, s, ha='left', h=H_VAL):
        """Надпись над горизонтальной линией y (зазор TXT_GAP)."""
        self.name(x, y + TXT_GAP + h / 2, s, h=h, ha=ha)

    def pin(self, p, own=None):
        """Регистрирует вывод УГО (конец, к которому подходит провод)."""
        self.pins.append((float(p[0]), float(p[1])))

    def ref(self, s, x, y):
        if s:
            self.refs.append((s, self._owner(), (x, y)))

    # ------------------------------------------------------------------ рамка, основная надпись, графы
    def _draw_frame(self, first_use):
        t, th = THICK, THIN
        W, H = self.W, self.H
        self.rect(20, 5, W - 25, H - 10, lw=t)
        x0, y0 = W - 5 - 185, 5
        if self.n == 1 and self.form == 2:
            self._form2(x0, y0, t, th)
        elif self.n == 1:
            self._form1(x0, y0, t, th)
        else:
            self._form2a(x0, y0, t, th)
        self.forbid.append((x0 - 1, y0, 186, self.top - y0 + 1))
        # графы 19-23 на поле подшивки
        self.rect(8, 5, 12, 145, lw=t)
        self.line([(13, 5), (13, 150)], lw=t)
        yy = 5
        for hgt, s in ((25, 'Инв. № подл.'), (35, 'Подп. и дата'), (25, 'Взам. инв. №'), (25, 'Инв. № дубл.'),
                       (35, 'Подп. и дата')):
            self.text(10.5, yy + hgt / 2, s, h=2.5, rot=90)
            yy += hgt
            self.line([(8, yy), (20, yy)], lw=t)
        if self.n == 1:
            self.rect(8, 172, 12, 120, lw=t)
            self.line([(13, 172), (13, 292)], lw=t)
            self.line([(8, 232), (20, 232)], lw=t)
            self.text(10.5, 262, 'Перв. примен.', h=2.5, rot=90)
            self.text(10.5, 202, 'Справ. №', h=2.5, rot=90)
            if first_use:
                self.text(16.5, 262, first_use, h=2.5, rot=90)
        if self.form != 2:
            # графа 26 (только графические документы): обозначение, повёрнутое на 180° (ГОСТ Р 2.104-2023)
            self.rect(20, H - 19, 70, 14, lw=t)
            self.text(55, H - 12, self.code, h=5, rot=180)
            self.forbid.append((20, H - 20, 71, 15))
        self.text(W - 93, 2.4, 'Копировал', h=2.5)
        self.text(W - 30, 2.4, 'Формат ' + self.fmt.replace('A', 'А'), h=2.5)

    def _form1(self, x0, y0, t, th):
        self.rect(x0, y0, 185, 55, lw=t)
        for i in range(1, 11):
            self.line([(x0, y0 + i * 5), (x0 + 65, y0 + i * 5)], lw=t if i in (6, 7) else th)
        for c in (7, 17, 40, 55):
            self.line([(x0 + c, y0 + 30), (x0 + c, y0 + 55)], lw=t)
        for c in (17, 40, 55, 65):
            self.line([(x0 + c, y0), (x0 + c, y0 + 30)], lw=t)
        self.line([(x0 + 65, y0), (x0 + 65, y0 + 55)], lw=t)
        for c, s in zip([3.5, 12, 28.5, 47.5, 60], ['Изм.', 'Лист', '№ докум.', 'Подп.', 'Дата']):
            self.text(x0 + c, y0 + 32.5, s, h=2.5)
        for i, (s, nm) in enumerate([('Разраб.', self.dev), ('Пров.', self.chk), ('Т. контр.', ''), ('', ''),
                                     ('Н. контр.', ''), ('Утв.', '')]):
            y = y0 + 27.5 - i * 5
            self.text(x0 + 1, y, s, h=2.5, ha='left')
            self.text(x0 + 18, y, nm, h=2.5, ha='left')
        xr = x0 + 65
        self.line([(xr, y0 + 40), (x0 + 185, y0 + 40)], lw=t)
        self.line([(xr, y0 + 15), (x0 + 185, y0 + 15)], lw=t)
        self.line([(xr + 70, y0), (xr + 70, y0 + 40)], lw=t)
        self.text(xr + 60, y0 + 47.5, self.code, h=5)
        lines = self.title.split('\n') if self.title else []
        for k, s in enumerate(lines):
            self.text(xr + 35, y0 + 27.5 + (len(lines) - 1) * 2.5 - k * 5, s, h=3.5)
        xl = xr + 70
        self.line([(xl, y0 + 35), (x0 + 185, y0 + 35)], lw=t)
        self.line([(xl, y0 + 20), (x0 + 185, y0 + 20)], lw=t)
        self.line([(xl + 15, y0 + 20), (xl + 15, y0 + 40)], lw=t)
        self.line([(xl + 32, y0 + 20), (xl + 32, y0 + 40)], lw=t)
        for c in (5, 10):
            self.line([(xl + c, y0 + 20), (xl + c, y0 + 35)], lw=th)
        self.text(xl + 7.5, y0 + 37.5, 'Лит.', h=2.5)
        self.text(xl + 23.5, y0 + 37.5, 'Масса', h=2.5)
        self.text(xl + 41, y0 + 37.5, 'Масштаб', h=2.5)
        if self.lit:
            self.text(xl + 2.5, y0 + 27.5, self.lit, h=3.5)
        self.line([(xl + 20, y0 + 15), (xl + 20, y0 + 20)], lw=t)
        self.text(xl + 10, y0 + 17.5, 'Лист %d' % self.n, h=2.5)
        self.text(xl + 35, y0 + 17.5, 'Листов %d' % self.total, h=2.5)
        org = self.org.split('\n') if self.org else []
        for k, s in enumerate(org):
            self.text(xl + 25, y0 + 7.5 + (len(org) - 1) * 2.2 - k * 4.4, s, h=3.5)
        self.top = y0 + 55

    def _form2(self, x0, y0, t, th):
        """Форма 2 (185x40) - первый лист текстового документа."""
        self.rect(x0, y0, 185, 40, lw=t)
        for i in range(1, 8):
            self.line([(x0, y0 + i * 5), (x0 + 65, y0 + i * 5)], lw=t if i in (4, 5) else th)
        for c in (7, 17, 40, 55):
            self.line([(x0 + c, y0 + 20), (x0 + c, y0 + 40)], lw=t)
        for c in (17, 40, 55, 65):
            self.line([(x0 + c, y0), (x0 + c, y0 + 20)], lw=t)
        self.line([(x0 + 65, y0), (x0 + 65, y0 + 40)], lw=t)
        for c, s in zip([3.5, 12, 28.5, 47.5, 60], ['Изм.', 'Лист', '№ докум.', 'Подп.', 'Дата']):
            self.text(x0 + c, y0 + 22.5, s, h=2.5)
        for i, (s, nm) in enumerate([('Разраб.', self.dev), ('Пров.', self.chk), ('Н. контр.', ''), ('Утв.', '')]):
            y = y0 + 17.5 - i * 5
            self.text(x0 + 1, y, s, h=2.5, ha='left')
            self.text(x0 + 18, y, nm, h=2.5, ha='left')
        xr = x0 + 65
        self.line([(xr, y0 + 25), (x0 + 185, y0 + 25)], lw=t)
        self.text(xr + 60, y0 + 32.5, self.code, h=5)
        self.line([(xr + 70, y0), (xr + 70, y0 + 25)], lw=t)
        lines = self.title.split('\n') if self.title else []
        for k, s in enumerate(lines):
            self.text(xr + 35, y0 + 12.5 + (len(lines) - 1) * 2.5 - k * 5, s, h=3.5)
        xl = xr + 70
        self.line([(xl, y0 + 20), (x0 + 185, y0 + 20)], lw=t)
        self.line([(xl, y0 + 15), (x0 + 185, y0 + 15)], lw=t)
        for c in (15, 30):
            self.line([(xl + c, y0 + 15), (xl + c, y0 + 25)], lw=t)
        for c in (5, 10):
            self.line([(xl + c, y0 + 15), (xl + c, y0 + 20)], lw=th)
        self.text(xl + 7.5, y0 + 22.5, 'Лит.', h=2.5)
        self.text(xl + 22.5, y0 + 22.5, 'Лист', h=2.5)
        self.text(xl + 40, y0 + 22.5, 'Листов', h=2.5)
        if self.lit:
            self.text(xl + 2.5, y0 + 17.5, self.lit, h=2.5)
        self.text(xl + 22.5, y0 + 17.5, str(self.n), h=2.5)
        self.text(xl + 40, y0 + 17.5, str(self.total), h=2.5)
        org = self.org.split('\n') if self.org else []
        for k, s in enumerate(org):
            self.text(xl + 25, y0 + 7.5 + (len(org) - 1) * 2.2 - k * 4.4, s, h=3.5)
        self.top = y0 + 40

    def _form2a(self, x0, y0, t, th):
        self.rect(x0, y0, 185, 15, lw=t)
        for i in (1, 2):
            self.line([(x0, y0 + i * 5), (x0 + 65, y0 + i * 5)], lw=t if i == 1 else th)
        for c in (7, 17, 40, 55, 65):
            self.line([(x0 + c, y0), (x0 + c, y0 + 15)], lw=t)
        for c, s in zip([3.5, 12, 28.5, 47.5, 60], ['Изм.', 'Лист', '№ докум.', 'Подп.', 'Дата']):
            self.text(x0 + c, y0 + 2.5, s, h=2.5)
        self.line([(x0 + 175, y0), (x0 + 175, y0 + 15)], lw=t)
        self.line([(x0 + 175, y0 + 8), (x0 + 185, y0 + 8)], lw=t)
        self.text(x0 + 120, y0 + 7.5, self.code, h=5)
        self.text(x0 + 180, y0 + 11.5, 'Лист', h=2.5)
        self.text(x0 + 180, y0 + 4, str(self.n), h=3.5)
        self.top = y0 + 15

    def area(self):
        """Поле схемы: внутри рамки, над основной надписью."""
        return (20.5, self.top + 0.5, self.W - 5.5, self.H - 5.5)

    def notes(self, lines, x=24, h=H_VAL, step=None):
        """Технические указания над основной надписью (ГОСТ 2.316): нижняя строка - на 3 мм выше надписи."""
        step = step or h * 1.85
        y0 = self.top + 3 + h / 2 + step * (len(lines) - 1)
        for i, s in enumerate(lines):
            self.text(x, y0 - i * step, s, h=h, ha='left')
        return y0 + h / 2

    # ------------------------------------------------------------------ сохранение
    def save(self, path, dpi=300, check=True, pdf=True, crop=False, quiet=False):
        """PNG (и PDF в натуральную величину). check=True - перед сохранением проверка листа (check.py);
        crop=True - ещё *_c.png без полей вокруг рамки (для вставки в записку). Возвращает список замечаний."""
        issues = []
        if check:
            from . import check as _check
            issues = _check.check(self)
            if not quiet:
                _check.report(issues, os.path.basename(path))
        root, _ = os.path.splitext(path)
        tmp = root + '.tmp.png'
        self.fig.savefig(tmp, dpi=dpi)
        os.replace(tmp, root + '.png')
        if pdf:
            matplotlib.rcParams['pdf.fonttype'] = 42
            self.fig.savefig(root + '.tmp.pdf')
            os.replace(root + '.tmp.pdf', root + '.pdf')
        if crop:
            from PIL import Image
            im = Image.open(root + '.png')
            k = im.size[0] / float(self.W)
            box = (int(6.5 * k), int(3.5 * k), int((self.W - 3.5) * k), int((self.H - 0.4) * k))
            im.crop(box).save(root + '_c.tmp.png')
            os.replace(root + '_c.tmp.png', root + '_c.png')
        plt.close(self.fig)
        return issues
