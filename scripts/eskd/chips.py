# -*- coding: utf-8 -*-
"""Микросхемы (ГОСТ 2.743-91), ОУ (ГОСТ 2.759-82), логические элементы и блоки функциональных схем (миксин)."""
from matplotlib.patches import Polygon

from .core import H_PIN, H_REF, H_VAL, LINE, MM_PT, symbol


class Block(object):
    """Прямоугольник функциональной схемы; at('l', 0.25) - точка на стороне (доля длины снизу/слева)."""

    def __init__(self, x, y, w, h):
        self.x, self.y, self.w, self.h = x, y, w, h
        self.l, self.r = (x, y + h / 2.0), (x + w, y + h / 2.0)
        self.t, self.b = (x + w / 2.0, y + h), (x + w / 2.0, y)

    def at(self, side, frac=0.5):
        if side in ('l', 'r'):
            return (self.x if side == 'l' else self.x + self.w, self.y + self.h * frac)
        return (self.x + self.w * frac, self.y + self.h if side == 't' else self.y)

    def __getitem__(self, k):
        return getattr(self, k)


class Chips(object):
    @symbol
    def ic(self, x, y, left, right, lw_=16, mw=14, rw=16, title='', ref='', typ='', pitch=5, top_pad=6, bot_pad=3,
           title_h=3.5, plen=5, seps=True):
        """Микросхема: основное поле (функция: MCU, RG, DC, ▷ ...) и поля меток. (x, y) - левый верхний угол.
        left/right: [(метка, номер[, флаги]) | None (пустой шаг)] сверху вниз. Метка '~X' - инверсный вывод
        (указатель - кружок), 'PB2/~SS' - черта над частью метки. Флаги: 'd' - динамический вход,
        'o' - открытый выход L-типа (открытый коллектор n-p-n). Номер вывода - над линией у корпуса.
        Входы - слева, выходы - справа (ГОСТ 2.743-91, 2.1.4); стрелок у контура не ставят (2.1.5).
        plen - длина выводов (или пара (слева, справа)): номер «36-53» на 5 мм не помещается.
        Покупной модуль (плата) - тот же ic() с ref='A1' и типом модуля.
        Возвращает ({номер: конец вывода}, высота)."""
        pl_l, pl_r = plen if isinstance(plen, (tuple, list)) else (plen, plen)
        n = max(len(left), len(right))
        h = top_pad + n * pitch + bot_pad
        w = lw_ + mw + rw
        self.rect(x, y - h, w, h)
        if lw_ and seps:
            self.line([(x + lw_, y), (x + lw_, y - h)])
        if rw and seps:
            self.line([(x + lw_ + mw, y), (x + lw_ + mw, y - h)])
        for k, s in enumerate(title.split('\n') if title else []):
            self.text(x + lw_ + mw / 2.0, y - 3.5 - k * (title_h + 1.2), s, h=title_h)
        if ref:
            self.ref(ref, x + w / 2.0, y)
            self.text(x + w / 2.0, y + 1.5 + H_REF / 2 + (H_VAL + 1.0 if typ else 0), ref, h=H_REF)
        if typ:
            self.text(x + w / 2.0, y + 1.2 + H_VAL / 2, typ, h=H_VAL)
        pins = {}
        for side, lst in (('l', left), ('r', right)):
            for i, item in enumerate(lst):
                if item is None:
                    continue
                name, num = item[0], item[1]
                flags = item[2] if len(item) > 2 else ''
                yp = y - top_pad - pitch * (i + 0.5)
                inv = name.startswith('~')
                name = name[1:] if inv else name
                s = -1 if side == 'l' else 1
                plen = pl_l if side == 'l' else pl_r
                edge = x if side == 'l' else x + w
                end = edge + s * plen
                self.line([(edge + s * (1.6 if inv else 0), yp), (end, yp)])
                if inv:
                    self.circle(edge + s * 0.8, yp, 0.8)
                if 'd' in flags:                         # динамический вход - «>» на контуре
                    self.line([(edge, yp + 1.2), (edge - s * 1.6, yp), (edge, yp - 1.2)])
                lx = edge - s * (1.0 + (1.8 if 'd' in flags else 0))
                if 'o' in flags:                         # открытый выход L-типа: ромб с чертой снизу
                    cx = edge - s * 2.2
                    self.ax.add_patch(Polygon([(cx - 1, yp), (cx, yp + 1), (cx + 1, yp), (cx, yp - 1)], closed=True,
                                              fill=False, ec='k', lw=LINE * MM_PT * 0.8))
                    self.line([(cx - 1, yp - 1.3), (cx + 1, yp - 1.3)], lw=LINE * 0.8)
                    lx = edge - s * 4.0
                if name:
                    self.name(lx, yp, name, h=H_PIN, ha='left' if side == 'l' else 'right')
                nx = plen / 2.0 + (1.1 if inv else 0)
                ny = yp + (1.3 if inv else 0.8) + H_PIN / 2
                self.text(edge + s * nx, ny, str(num), h=H_PIN)
                self.pin((end, yp))
                pins[str(num)] = (end, yp)
        return pins, h

    @symbol
    def opamp(self, x, y, ref='', pins=('3', '2', '1'), w=12, h=15, inv_top=False, supply=None):
        """ОУ (ГОСТ 2.759-82, табл. 4, п. 1.1): прямоугольник, «▷∞», инвертирующий вход - с кружком.
        (x, y) - центр сигнальной части. supply=('8', '4') добавляет поле питания
        снизу и выводы V+ и V- справа, сохраняя координаты входов и выхода."""
        bottom = y - h / 2.0
        if supply is not None:
            vplus, vminus = supply
            if w < 12:
                raise ValueError('ОУ с полем питания требует ширины от 12 мм')
            right = x + w / 2.0
            self.rect(x - w / 2.0, bottom - 10, w, h + 10)
            self.line([(right - 8, bottom - 10), (right - 8, bottom), (right, bottom)])
        else:
            self.rect(x - w / 2.0, bottom, w, h)
        self.text(x, y + h / 2.0 - 3.6, '▷∞', h=3.0)
        yt, yb = y + 2.5, y - 2.5
        yn, yi = (yb, yt) if inv_top else (yt, yb)
        p = {'+': (x - w / 2.0 - 5, yn), '-': (x - w / 2.0 - 5, yi), 'o': (x + w / 2.0 + 5, y)}
        self.line([p['+'], (x - w / 2.0, yn)])
        self.line([p['-'], (x - w / 2.0 - 1.6, yi)])
        self.circle(x - w / 2.0 - 0.8, yi, 0.8)
        self.line([(x + w / 2.0, y), p['o']])
        self.text(x - w / 2.0 - 3.0, yn + 0.8 + H_PIN / 2, pins[0], h=H_PIN)
        self.text(x - w / 2.0 - 3.6, yi + 1.3 + H_PIN / 2, pins[1], h=H_PIN)
        self.text(x + w / 2.0 + 2.5, y + 0.8 + H_PIN / 2, pins[2], h=H_PIN)
        if supply is not None:
            for key, label, num, offset in [('V+', '+U', vplus, 2.5), ('V-', '-U', vminus, 7.5)]:
                yp = bottom - offset
                p[key] = (right + 5, yp)
                self.line([(right, yp), p[key]])
                self.text(right - 4, yp, label, h=H_PIN)
                self.text(right + 2.5, yp + 0.8 + H_PIN / 2, str(num), h=H_PIN)
        for q in p.values():
            self.pin(q)
        if ref:
            self.ref(ref, x, y)
            self.text(x, y + h / 2.0 + 1.2 + H_REF / 2, ref, h=H_REF)
        return p

    @symbol
    def opamp_power(self, x, y, ref, vplus, typ='', top_pin='8', bot_pin='4'):
        """Выводы питания многоэлементного ОУ отдельной частью: прямоугольник 12x15, (x, y) - центр."""
        self.rect(x - 6, y - 7.5, 12, 15)
        self.ref(ref + '*', x, y)
        self.text(x, y + 1.2, ref, h=H_REF)
        if typ:
            self.text(x, y - 3.2, typ, h=H_VAL)
        self.line([(x, y + 7.5), (x, y + 12.5)])
        self.text(x + 1.2, y + 10, top_pin, h=H_PIN, ha='left')
        self.power(x, y + 12.5, vplus)
        self.line([(x, y - 7.5), (x, y - 12.5)])
        self.text(x + 1.2, y - 10, bot_pin, h=H_PIN, ha='left')
        self.gnd(x, y - 12.5)

    @symbol
    def logic(self, x, y, sym, n_in=2, w=10, pitch=5, ref='', inv_in=(), inv_out=False, plen=3):
        """Логический элемент (ГОСТ 2.743): прямоугольник с функцией ('&', '1', '=1'). (x, y) - левый верх.
        Выводы длиной plen; inv_in - номера инверсных входов (с 0). Возвращает (входы, выход) - концы выводов.
        К ним подводят wire() без стрелок."""
        h = max(n_in, 2) * pitch
        self.rect(x, y - h, w, h)
        self.text(x + w / 2.0, y - 2.8, sym, h=2.8)
        if ref:
            self.ref(ref, x + w / 2.0, y)
            self.text(x + w / 2.0, y + 1.2 + H_REF / 2, ref, h=H_REF)
        ins = []
        for i in range(n_in):
            yp = y - pitch * (i + 0.5)
            inv = i in inv_in
            self.line([(x - plen, yp), (x - (1.6 if inv else 0), yp)])
            if inv:
                self.circle(x - 0.8, yp, 0.8)
            ins.append((x - plen, yp))
            self.logic_pins.append((x - plen, yp, x, yp))
        yo = y - h / 2.0
        self.line([(x + w + (1.6 if inv_out else 0), yo), (x + w + plen, yo)])
        if inv_out:
            self.circle(x + w + 0.8, yo, 0.8)
        out = (x + w + plen, yo)
        self.logic_pins.append((x + w, yo, x + w + plen, yo))
        for q in ins + [out]:
            self.pin(q)
        return ins, out

    @symbol
    def trigger(self, x, y, w=18, h=24, kind='RS', note='', nq=True, plen=3):
        """RS-триггер (ГОСТ 2.743: функция T). (x, y) - левый НИЖНИЙ угол. Возвращает {'S','R','Q','nQ'} -
        концы выводов длиной plen. nq=False - инверсный выход не рисуется (если не используется)."""
        self.rect(x, y, w, h)
        self.line([(x + 5, y), (x + 5, y + h)])
        self.line([(x + w - 5, y), (x + w - 5, y + h)])
        self.text(x + w / 2.0, y + h - 3, 'T', h=2.6)
        if note:
            self.text(x + w / 2.0, y + h / 2.0 - 2, note, h=2.0)
        p = {}
        for lab, yy in (('S', y + h - 5), ('R', y + 5)):
            self.text(x + 2.5, yy, lab, h=2.2)
            self.line([(x - plen, yy), (x, yy)])
            p[lab] = (x - plen, yy)
            self.logic_pins.append((x - plen, yy, x, yy))
        self.line([(x + w, y + h - 5), (x + w + plen, y + h - 5)])
        p['Q'] = (x + w + plen, y + h - 5)
        self.logic_pins.append((x + w, y + h - 5, x + w + plen, y + h - 5))
        if nq:
            self.circle(x + w + 0.8, y + 5, 0.8)
            self.line([(x + w + 1.6, y + 5), (x + w + plen + 1.6, y + 5)])
            p['nQ'] = (x + w + plen + 1.6, y + 5)
            self.logic_pins.append((x + w, y + 5, x + w + plen + 1.6, y + 5))
        for q in p.values():
            self.pin(q)
        return p

    @symbol
    def block(self, x, y, w, h, title, h_txt=2.5, ref=''):
        """Функциональная часть прямоугольником (ГОСТ 2.702-2011, 5.2.2); (x, y) - левый нижний угол.
        Надписи всех блоков листа - одним размером шрифта (по ряду ГОСТ 2.304: 2,5 или 3,5)."""
        self.rect(x, y, w, h, role='block')
        self.text(x + w / 2.0, y + h / 2.0, title, h=h_txt)
        if ref:
            self.ref(ref, x, y + h)
            self.text(x + 1.0, y + h + 1.2 + H_REF / 2, ref, h=H_REF, ha='left')
        b = Block(x, y, w, h)
        self.blocks.append(b)
        return b

    @symbol
    def unit(self, x, y, w, h, ref, name='', code=''):
        """Устройство со своей принципиальной схемой (готовый блок, плата) - прямоугольник СПЛОШНОЙ линией,
        обозначение A<n> (ГОСТ 2.701-2008, 5.3.5; ГОСТ 2.702-2011, 5.3.7). Его элементы показывают на его
        собственной схеме, в перечне блок - одной строкой."""
        self.rect(x, y, w, h, role='block')
        self.ref(ref, x, y + h)
        self.text(x - 1.5, y + h + 2.5, ref, h=H_REF, ha='right')
        lines = [s for s in (name, code) if s]
        for k, s in enumerate(lines):
            self.text(x + w / 2.0, y + h / 2.0 + (len(lines) - 1) * 2.8 - k * 5.6, s,
                      h=H_REF if k == 0 else H_VAL)
        return Block(x, y, w, h)

    @symbol
    def conn_table(self, x, y, rows, ref='', side='l', cw=10, nw=14, step=6):
        """Разъём/клеммник в виде таблицы «Конт. | Цепь» (ГОСТ 2.702-2011).
        (x, y) - левый верхний угол; rows = [(номер, цепь), ...]; side='l'|'r' - сторона выводов.
        Возвращает {номер: (px, py)}."""
        left = (side == 'l')
        w = cw + nw
        right = x + w
        sep = x + (cw if left else nw)
        h = step * (len(rows) + 1)
        self.rect(x, y - h, w, h)
        self.line([(sep, y), (sep, y - h)])
        if ref:
            self.ref(ref, x + w / 2.0, y)
            self.text(x + w / 2.0, y + 1.5 + H_REF / 2, ref, h=H_REF)
        pins = {}
        for i, (pin, net) in enumerate([('Конт.', 'Цепь')] + list(rows)):
            yy = y - i * step
            if i:
                self.line([(x, yy), (right, yy)])
            yc = yy - step / 2.0
            a, b = (str(pin), str(net)) if left else (str(net), str(pin))
            self.text((x + sep) / 2.0, yc, a, h=H_PIN)
            self.text((right + sep) / 2.0, yc, b, h=H_PIN)
            if i:
                pt = (x if left else right, yc)
                self.pin(pt)
                pins[str(pin)] = pt
        return pins

    @symbol
    def unit_table(self, x, y, left_rows, right_rows, ref='', typ='', gap=4, cw=10, nw=14, step=6,
                   top_pad=6, bot_pad=7):
        """Устройство/модуль (блок питания, плата) с таблицами «Конт. | Цепь» и «Цепь | Конт.»
        по ГОСТ 2.702-2011 (ГОСТ 2.701-2008). (x, y) - левый верхний угол внешнего контура.
        Возвращает ({номер: (px, py)}, w, h)."""
        tw = cw + nw
        w = 2 * tw + gap
        n_rows = max(len(left_rows), len(right_rows))
        h = top_pad + step * (n_rows + 1) + bot_pad
        ty = y - top_pad
        self.line([(x, ty), (x, y), (x + w, y), (x + w, ty)])
        yb = y - h
        tl_bot = ty - step * (len(left_rows) + 1)
        tr_bot = ty - step * (len(right_rows) + 1)
        self.line([(x, tl_bot), (x, yb), (x + w, yb), (x + w, tr_bot)])
        pins = {}
        for side, sx, rows in (('l', x, left_rows), ('r', x + tw + gap, right_rows)):
            left = (side == 'l')
            right = sx + tw
            sep = sx + (cw if left else nw)
            th = step * (len(rows) + 1)
            self.rect(sx, ty - th, tw, th)
            self.line([(sep, ty), (sep, ty - th)])
            for i, (pin, net) in enumerate([('Конт.', 'Цепь')] + list(rows)):
                yy = ty - i * step
                if i:
                    self.line([(sx, yy), (right, yy)])
                yc = yy - step / 2.0
                a, b = (str(pin), str(net)) if left else (str(net), str(pin))
                self.text((sx + sep) / 2.0, yc, a, h=H_PIN)
                self.text((right + sep) / 2.0, yc, b, h=H_PIN)
                if i:
                    pt = (sx if left else right, yc)
                    self.pin(pt)
                    pins[str(pin)] = pt
        if ref:
            self.ref(ref, x + w / 2.0, y)
            self.text(x + w / 2.0, y + 1.5 + H_REF / 2, ref, h=H_REF)
        if typ:
            self.text(x + w / 2.0, yb + bot_pad / 2.0, typ, h=H_VAL)
        return pins, w, h

    @symbol
    def outline(self, x, y, w, h, ref=''):
        """Функциональная группа / устройство без своей схемы - штрихпунктирный контур (ГОСТ 2.701-2008, 5.3.6)."""
        self.rect(x, y, w, h, ls=(0, (8, 1.5, 1, 1.5)), lw=LINE * 0.8, role='outline')
        if ref:
            self.ref(ref, x, y + h)
            self.text(x + 1.5, y + h - 1.2 - H_REF / 2, ref, h=H_REF, ha='left')
