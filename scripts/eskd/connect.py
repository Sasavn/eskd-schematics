# -*- coding: utf-8 -*-
"""Соединения (миксин к Sheet): подвод питания, общая точка, обрывы линий, переход на другой лист, линии групповой
связи, зажимы, соединитель таблицей."""
from .core import H_REF, H_VAL, LINE, SHEET_BREAK_ARROWS, THICK, TXT_GAP, symbol
from . import core as _core

DIRS = {'r': (1, 0), 'l': (-1, 0), 'u': (0, 1), 'd': (0, -1)}


class Connect(object):
    # ------------------------------------------------------------------ питание и общая точка
    @symbol
    def power(self, x, y, label, d='u', length=6):
        """Подвод питания: линия со стрелкой на конце, за стрелкой - напряжение («+5 В»).
        Не черта и не кружок - это первое, что ловит преподаватель."""
        dx, dy = DIRS[d]
        tip = (x + dx * length, y + dy * length)
        self.arrow((x, y), tip, head=2.6)
        self.pin((x, y))
        if dy:
            self.text(x, tip[1] + dy * (1.0 + H_VAL / 2), label, h=H_VAL)
        else:
            self.text(tip[0] + dx * 1.0, y, label, h=H_VAL, ha='left' if dx > 0 else 'right')

    @symbol
    def gnd(self, x, y, d='d'):
        """«Общая точка» - соединение с корпусом (массой), ГОСТ 2.721-74, табл. 6б, п. 4: без наклонных штрихов,
        горизонтальная черта утолщённая. Не путать с заземлением (earth)."""
        s = -1 if d == 'd' else 1
        self.line([(x, y), (x, y + s * 3.5)])
        self.line([(x - 2.8, y + s * 3.5), (x + 2.8, y + s * 3.5)], lw=LINE * 2.6)
        self.pin((x, y))

    @symbol
    def earth(self, x, y):
        """Заземление, общее обозначение (ГОСТ 2.721-74, табл. 6б, п. 1) - только если это действительно земля."""
        self.line([(x, y), (x, y - 2.5)])
        for k, w in enumerate((3.0, 2.0, 1.0)):
            self.line([(x - w, y - 2.5 - k * 1.0), (x + w, y - 2.5 - k * 1.0)])
        self.pin((x, y))

    # ------------------------------------------------------------------ обрывы
    @symbol
    def brk(self, x, y, d, text='', inward=False, head=2.4, tx=None):
        """Обрыв линии в пределах листа (ГОСТ 2.701-2008, 5.5.4): стрелка, около неё - куда идёт линия.
        (x, y) - конец провода; d - направление от схемы наружу. inward=True - стрелка внутрь (вход)."""
        dx, dy = DIRS[d]
        if inward:
            self.arrow((x, y), (x - dx * head, y - dy * head), head=head)
        else:
            self.arrow((x - dx * head, y - dy * head), (x, y), head=head)
        self.pin((x, y))
        if text:
            if dx:
                xx = tx if tx is not None else (x if not inward else x)
                self.text(xx, y + TXT_GAP + H_VAL / 2, text, h=H_VAL, ha='right' if dx > 0 else 'left')
            else:
                self.text(x + 1.6, y, text, h=H_VAL, ha='left')

    def off(self, p, x, name, sheet=None, d='r', fmt='{name} (лист {sheet})', arrow=None):
        """Линия уходит на другой лист / в другой документ (ГОСТ 2.701-2008, 5.5.3): обрыв ЗА изображением схемы,
        БЕЗ стрелки, рядом - имя линии и в скобках номер листа (или обозначение документа).
        p - откуда, x - координата обрыва по горизонтали (d='r'/'l'). arrow=None - по SHEET_BREAK_ARROWS."""
        arrow = _core.SHEET_BREAK_ARROWS if arrow is None else arrow
        y = p[1]
        self.wire(p, (x, y))
        txt = fmt.format(name=name, sheet=sheet) if sheet is not None else name
        if arrow:
            self.brk(x, y, d, '')
        else:
            self.pin((x, y))
        dx = 1 if d == 'r' else -1
        self.name(x - dx * 0.5, y + TXT_GAP + H_VAL / 2, txt, ha='right' if dx > 0 else 'left')

    def into(self, x, y, p, name, sheet=None, fmt='{name} (лист {sheet})', arrow=None):
        """Линия приходит с другого листа: обрыв в x слева, имя и лист над линией."""
        arrow = _core.SHEET_BREAK_ARROWS if arrow is None else arrow
        self.wire((x, y), p)
        if arrow:
            self.brk(x, y, 'l', '', inward=True)
        else:
            self.pin((x, y))
        txt = fmt.format(name=name, sheet=sheet) if sheet is not None else name
        self.name(x + 0.5, y + TXT_GAP + H_VAL / 2, txt, ha='left')

    # ------------------------------------------------------------------ связи со стрелкой (функциональные схемы)
    def apath(self, pts, head=2.5):
        """Связь со стрелкой у входа принимающего блока. Последний отрезок длиннее стрелки хотя бы на 1 мм - иначе
        стрелка «садится» на излом. К контуру логических элементов (&, 1, T, RG ...) стрелки НЕ ставят
        (ГОСТ 2.743-91, 2.1.5) - туда вести обычный wire()."""
        a, b = pts[-2], pts[-1]
        L = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
        if L < head + 1.0:
            raise ValueError('apath: последний отрезок %.1f мм короче стрелки %.1f + 1 мм - сдвиньте излом' % (L, head))
        saved, self._own = self._own, []
        try:
            own = self.line(list(pts), role='wire')
        finally:
            self._own = saved
        self._head(a, b, head, own)
        return own

    # ------------------------------------------------------------------ линии групповой связи
    def bus(self, pts):
        """Линия групповой связи (утолщённая, ГОСТ 2.721, табл. 6в, п. 1). Каждую линию на входе помечают
        одним и тем же именем у обоих концов; шина не выступает за последний ввод."""
        saved, self._own = self._own, []
        try:
            own = self.line(pts, lw=THICK, role='bus')
        finally:
            self._own = saved
        self.buses.append((list(pts), own))

    def bus_join(self, x, y, xb, up=False, name=''):
        """Ввод одиночной линии из (x, y) в вертикальную шину x = xb под 45° (точка не ставится)."""
        s = 1 if xb > x else -1
        dyy = 2 if up else -2
        self.wire((x, y), (xb - s * 2, y), (xb, y + dyy))
        if name:
            self.label_above(x + s * 1.5 if s > 0 else x - 1.5, y, name, ha='left' if s > 0 else 'right')
        return (xb, y + dyy)

    def bus_tap(self, x, y, yb, right=False, name=''):
        """Ввод вертикальной линии из (x, y) в горизонтальную шину y = yb под 45°."""
        s = 1 if yb > y else -1
        dxx = 2 if right else -2
        self.wire((x, y), (x, yb - s * 2), (x + dxx, yb))
        if name:
            self.text(x + 1.2, y + s * 3.5, name, h=H_VAL, ha='left')
        return (x + dxx, yb)

    # ------------------------------------------------------------------ зажимы, соединители
    @symbol
    def term(self, x, y, num='', side='u', r=1.2):
        """Контакт разборного соединения (зажим) - окружность (ГОСТ 2.755); num - номер контакта."""
        self.circle(x, y, r)
        self.pin((x, y))
        if num:
            off = {'u': (0, r + 0.8 + H_VAL / 2), 'd': (0, -r - 0.8 - H_VAL / 2), 'r': (r + 0.8, 0),
                   'l': (-r - 0.8, 0)}[side]
            self.text(x + off[0], y + off[1], str(num), h=H_VAL, ha={'r': 'left', 'l': 'right'}.get(side, 'center'))

    def term_ref(self, x, y, ref):
        """Обозначение у разнесённой части (ГОСТ 2.702-2011, 5.3.14: у КАЖДОЙ составной части)."""
        self.ref(ref + '*', x, y)
        self.text(x, y, ref, h=H_REF)

    @symbol
    def socket(self, x, y, d='r', ref=''):
        """Гнездо (ГОСТ 2.755): угол, раскрытый по d; (x, y) - вершина на линии."""
        dx = 1 if d == 'r' else -1
        self.line([(x + dx * 2.2, y + 2.0), (x, y), (x + dx * 2.2, y - 2.0)])
        self.pin((x, y))
        if ref:
            self.ref(ref, x, y)
            self.text(x + dx * 3.6, y, ref, h=H_REF, ha='left' if dx > 0 else 'right')

    @symbol
    def jumper(self, x, y_top, ref='', length=10):
        """Перемычка съёмная на вертикальном проводе: два контакта и скоба; верхний контакт на 3,3 мм ниже узла,
        чтобы точка узла не сливалась с окружностью."""
        a = y_top - 3.3
        b = a - (length - 5)
        self.line([(x, y_top), (x, a + 1.0)])
        self.circle(x, a, 1.0)
        self.circle(x, b, 1.0)
        self.line([(x - 1.0, a), (x - 3.2, a), (x - 3.2, b), (x - 1.0, b)], lw=LINE * 1.6)
        self.line([(x, b - 1.0), (x, y_top - length)])
        self.pin((x, y_top))
        self.pin((x, y_top - length))
        if ref:
            self.ref(ref, x, y_top)
            self.text(x + 2.2, (a + b) / 2, ref, h=H_REF, ha='left')
        return (x, y_top - length)

    @symbol
    def conn(self, x, y, ref, rows, side='r', wc=20, wn=8, plen=5, lab='u', note=''):
        """Соединитель таблицей вместо УГО (ГОСТ 2.702-2011, 5.3.25-5.3.26): графы «Конт.» и «Цепь»;
        (x, y) - левый верхний угол, выводы со стороны side. rows: [(номер, цепь)]. Возвращает {номер: конец}."""
        w, h = wc + wn, 5 * (len(rows) + 1)
        pins = self._contact_table(x, y, rows, side, wc, wn, plen)
        up = lab == 'u'
        yt = y + 1.2 + H_REF / 2 if up else y - h - 1.2 - H_REF / 2
        self.ref(ref, x + w / 2, yt)
        self.text(x + w / 2, yt, ref, h=H_REF)
        if note:
            dd = H_REF / 2 + 1.0 + H_VAL / 2
            self.text(x + w / 2, yt + (dd if up else -dd), note, h=H_VAL)
        return pins

    def _contact_table(self, x, y, rows, side, wc, wn, plen, inside=False):
        w, h = wc + wn, 5 * (len(rows) + 1)
        if inside:
            # Внешняя сторона уже нарисована контуром модуля.
            outer, inner = (x, x + w) if side == 'l' else (x + w, x)
            self.line([(outer, y), (inner, y), (inner, y - h), (outer, y - h)])
        else:
            self.rect(x, y - h, w, h)
        xn = x + wc if side == 'r' else x
        xc = x if side == 'r' else x + wn
        xs = x + wc if side == 'r' else x + wn
        self.line([(xs, y), (xs, y - h)])
        self.line([(x, y - 5), (x + w, y - 5)])
        self.text(xn + wn / 2, y - 2.5, 'Конт.', h=H_VAL)
        self.text(xc + wc / 2, y - 2.5, 'Цепь', h=H_VAL)
        pins = {}
        for i, (num, net) in enumerate(rows):
            yp = y - 7.5 - 5 * i
            if i:
                self.line([(x, yp + 2.5), (x + w, yp + 2.5)], lw=LINE * 0.6)
            self.text(xn + wn / 2, yp, str(num), h=H_VAL)
            self.name(xc + wc / 2, yp, net, ha='center')
            a, b = ((x + w, yp), (x + w + plen, yp)) if side == 'r' else ((x, yp), (x - plen, yp))
            if plen:
                self.line([a, b])
            self.pin(b)
            pins[str(num)] = b
        return pins

    @symbol
    def unit_table(self, x, y, left_rows, right_rows, ref='', typ='', gap=4, cw=8, nw=20, plen=5,
                   top_pad=6, bot_pad=7):
        """Устройство/модуль (блок питания, плата) с таблицами «Конт. | Цепь» и «Цепь | Конт.»
        по ГОСТ 2.702-2011 (ГОСТ 2.701-2008). (x, y) - левый верхний угол внешнего контура.
        Возвращает ({номер: (px, py)}, w, h)."""
        tw = cw + nw
        w = 2 * tw + gap
        n_rows = max(len(left_rows), len(right_rows))
        h = top_pad + 5 * (n_rows + 1) + bot_pad
        ty = y - top_pad
        yb = y - h
        self.rect(x, yb, w, h)
        pins = self._contact_table(x, ty, left_rows, 'l', nw, cw, plen, inside=True)
        pins.update(self._contact_table(x + tw + gap, ty, right_rows, 'r', nw, cw, plen, inside=True))
        if ref:
            self.ref(ref, x + w / 2.0, y)
            self.text(x + w / 2.0, y + 1.5 + H_REF / 2, ref, h=H_REF)
        if typ:
            self.text(x + w / 2.0, yb + bot_pad / 2.0, typ, h=H_VAL)
        return pins, w, h
