# -*- coding: utf-8 -*-
"""Пример: схема электрическая принципиальная (Э3), схема функциональная (Э2) и каталог УГО библиотеки.
Запуск: python examples/demo.py [e3 e2 symbols] - листы в examples/out/, замечания проверки - в консоль."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts'))

import eskd  # noqa: E402
from eskd import Sheet  # noqa: E402

OUT = os.path.join(HERE, 'out')
CODE = 'АБВГ.468332.001'
ORG = 'Организация\nгруппа'
DEV, CHK = 'Иванов И.И.', 'Петров П.П.'


def e3(path):
    s = Sheet(CODE + ' Э3', 'Блок управления реле\nСхема электрическая\nпринципиальная', org=ORG, dev=DEV, chk=CHK,
              lit='У')
    # --- питание: XT1 -> FU1 -> C1 -> DA1 (+5 В)
    ya, yg = 250, 215
    s.term(28, ya, '1', side='l')
    s.term(28, yg, '2', side='l')
    s.text(28, ya + 5.5, 'XT1', h=3.5)
    s.text(28, yg - 5.5, 'XT1', h=3.5)
    s.wire((29.2, ya), (35, ya))
    s.fuse(35, ya, 'r', 'FU1', '0,5 А')
    s.wire((50, ya), (85, ya))
    s.dot(55, ya)
    s.power(55, ya, '+12 В')
    s.dot(62, ya)
    s.cap(62, ya, 'd', 'C1', '100 мк x 25 В', pol=True, lab='l')
    s.wire((62, ya - 15), (62, yg))
    # LM7805 в TO-220: 1 - вход, 2 - общий, 3 - выход (по даташиту, а не «как у похожей»)
    p, _ = s.ic(90, ya + 8.5, [('VIN', 1), None, ('GND', 2)], [('OUT', 3)], lw_=12, mw=0, rw=12, seps=False,
                ref='DA1', typ='LM7805')
    s.wire(p['2'], (82, p['2'][1]), (82, yg))
    s.wire(p['3'], (140, p['3'][1]))
    s.dot(130, p['3'][1])
    s.cap(130, p['3'][1], 'd', 'C2', '0,1 мк')
    s.wire((130, p['3'][1] - 15), (130, yg))
    s.power(140, p['3'][1], '+5 В', d='r')
    s.wire((29.2, yg), (130, yg))
    for x in (62, 82):
        s.dot(x, yg)
    s.dot(45, yg)
    s.gnd(45, yg)
    # --- микроконтроллер
    L = [('RST', 1), None, ('XTAL1', 9), None, None, None, None, ('XTAL2', 10), None, ('GND', 8)]
    R = [('PB0', 14), None, ('PD3/OC2B', 5), None, None, None, ('PB2/~SS', 16)]
    q, h = s.ic(80, 192, L, R, lw_=16, mw=14, rw=22, title='MCU', ref='DD1', typ='ATmega328P-PU')
    yr = q['1'][1]
    s.wire(q['1'], (72, yr), (72, yr + 5))
    s.res(72, yr + 5, 'l', 'R1', '10 к')
    s.wire((57, yr + 5), (52, yr + 5))
    s.power(52, yr + 5, '+5 В')
    x9, y9 = q['9']
    x10, y10 = q['10']
    s.wire(q['9'], (66, y9))
    s.wire(q['10'], (66, y10))
    s.dot(66, y9)
    s.dot(66, y10)
    s.crystal(66, y9, 'd', 'ZQ1', '16 МГц', length=y9 - y10, lab='l')
    s.cap(66, y9, 'l', 'C3', '22', lab='u')
    s.cap(66, y10, 'l', 'C4', '22', lab='d')
    s.wire((51, y9), (44, y9), (44, y10), (51, y10))
    s.dot(44, y10)
    s.gnd(44, y10)
    s.wire(q['8'], (70, q['8'][1]))
    s.gnd(70, q['8'][1])
    # --- светодиод HL1 (вывод PB0 работает на ток втекающий)
    xo, yo = q['14']
    s.wire((xo, yo), (150, yo))
    s.res(150, yo, 'u', 'R2', '330')
    s.diode(150, yo + 30, 'd', 'HL1', kind='led')
    s.power(150, yo + 30, '+5 В')
    # --- ключ реле K1 на VT1, VD1 - гасящий диод обмотки
    xb, ybb = q['5']
    s.res(xb, ybb, 'r', 'R3', '1 к', lab='d')
    t = s.bjt(185, ybb, 'npn', 'VT1', 'КТ315Б')
    s.wire((xb + 15, ybb), t['b'])
    s.gnd(*t['e'])
    xc, yc = t['c']
    s.wire((xc, yc), (xc, yc + 4))
    s.dot(xc, yc + 4)
    s.coil(xc, yc + 4, 'u', 'K1')
    s.wire((xc, yc + 19), (xc, yc + 23))
    s.dot(xc, yc + 23)
    s.power(xc, yc + 23, '+12 В')
    s.wire((xc, yc + 4), (176, yc + 4))
    s.diode(176, yc + 4, 'u', 'VD1', '1N4148', length=19, lab='l')
    s.wire((176, yc + 23), (xc, yc + 23))
    # --- выход на другой лист
    s.off(q['16'], 200, 'LOAD', 2)
    s.notes(['1. Обрыв линии LOAD - переход на лист 2 (ГОСТ 2.701-2008, 5.5.3).',
             '2. C2 - у выводов питания DD1.'])
    return s


def e2(path):
    s = Sheet(CODE + ' Э2', 'Блок управления реле\nСхема функциональная', org=ORG, dev=DEV, chk=CHK, lit='У')
    kb = s.block(28, 220, 32, 22, 'Клавиатура')
    op = s.block(80, 220, 32, 22, 'Опрос\nклавиатуры')
    s.apath([kb.r, op.l])
    tm = s.block(28, 180, 32, 18, 'Таймер\n10 мс')
    ins, out = s.logic(85, 200, '&', 2, inv_in=(1,))
    s.wire(op.b, (96, 205), (78, 205), (78, ins[0][1]), ins[0])
    s.wire(tm.r, (70, tm.r[1]), (70, ins[1][1]), ins[1])
    tr = s.trigger(112, 176, note='Пере-\nдача')
    s.wire(out, (105, out[1]), (105, tr['S'][1]), tr['S'])
    sh = s.block(150, 220, 40, 22, 'Шифратор\nкоманды')
    s.apath([op.r, sh.l])
    s.apath([tr['Q'], (170, tr['Q'][1]), (170, sh.y)])
    s.notes(['1. К выводам логических элементов линии подводят без стрелок (ГОСТ 2.743-91, 2.1.5).'])
    return s


def symbols(path):
    s = Sheet(CODE + ' Э3', 'Каталог УГО\nбиблиотеки eskd', org=ORG, dev=DEV, chk=CHK)
    x0, y = 30, 262
    items = [
        lambda x, y: s.res(x, y, 'r', 'R1', '10 к'),
        lambda x, y: s.res(x, y, 'r', 'RK1', '10 к', kind='ntc'),
        lambda x, y: s.pot(x + 7, y + 6, 'd', 'R2', '10 к'),
        lambda x, y: s.trim(x + 7, y + 6, 'd', 'R3', '1 к'),
        lambda x, y: s.cap(x, y, 'r', 'C1', '0,1 мк'),
        lambda x, y: s.cap(x, y, 'r', 'C2', '100 мк', pol=True),
        lambda x, y: s.diode(x, y, 'r', 'VD1', '1N4148'),
        lambda x, y: s.diode(x, y, 'r', 'VD2', 'КС156А', kind='zener'),
        lambda x, y: s.diode(x, y, 'r', 'VD3', 'SMBJ15CA', kind='zener2'),
        lambda x, y: s.diode(x, y, 'r', 'VD4', '1N5819', kind='schottky'),
        lambda x, y: s.diode(x, y, 'r', 'HL1', kind='led'),
        lambda x, y: s.fuse(x, y, 'r', 'FU1', '1 А'),
        lambda x, y: s.inductor(x, y, 'r', 'L1', '68 мкГн'),
        lambda x, y: s.crystal(x, y, 'r', 'ZQ1', '16 МГц'),
        lambda x, y: s.arrester(x, y, 'r', 'FV1', '90 В'),
        lambda x, y: s.button(x, y, 'r', 'SB1', legend='ПУСК'),
        lambda x, y: s.contact(x, y, 'r', 'K1.1', kind='no', lab='u'),
        lambda x, y: s.contact(x, y, 'r', 'K1.2', kind='nc', lab='u'),
        lambda x, y: s.coil(x + 7, y + 6, 'd', 'K1', lab='r'),
        lambda x, y: s.bjt(x + 11, y, 'npn', 'VT1'),
        lambda x, y: s.bjt(x + 11, y, 'pnp', 'VT2'),
        lambda x, y: s.mosfet(x + 11, y, 'n', 'VT3'),
        lambda x, y: s.mosfet(x + 11, y, 'p', 'VT4'),
        lambda x, y: s.opamp(x + 17, y, 'DA1.1'),
    ]
    col_w, row_h = 45, 30
    for i, f in enumerate(items):
        r, c = divmod(i, 4)
        f(x0 + c * col_w, y - r * row_h)
    yb = y - 6 * row_h
    s.gnd(35, yb)
    s.power(50, yb, '+5 В')
    s.earth(65, yb)
    s.term(80, yb, '1', side='u')
    s.socket(90, yb, 'r', 'XS1')
    s.res(104, yb, 'r', 'R9', '1 к')
    s.wire((119, yb), (125, yb))
    s.brk(125, yb, 'r', 'к X3:1')
    ins, out = s.logic(140, yb + 5, '&', 2)
    t = s.trigger(165, yb - 8, nq=True)
    return s


SHEETS = {'e3': e3, 'e2': e2, 'symbols': symbols}

if __name__ == '__main__':
    sys.exit(1 if eskd.run(SHEETS, OUT, sys.argv[1:] or None) else 0)
