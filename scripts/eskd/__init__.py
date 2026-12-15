# -*- coding: utf-8 -*-
"""eskd - схемы электрические (Э1-Э3) по ЕСКД скриптом на Python + проверка листа.

    from eskd import Sheet
    s = Sheet('АБВГ.123456.001 Э3', 'Блок питания\nСхема электрическая\nпринципиальная', org='...', dev='...')
    p1, p2 = s.res(40, 200, 'r', 'R1', '10 к')
    ...
    s.save('out/e3.png')          # печатает замечания проверки (check.py) и пишет PNG + PDF
"""
from . import core
from .chips import Block, Chips
from .connect import Connect
from .core import FONT, H_PIN, H_REF, H_VAL, LINE, THICK, TXT_GAP, text_w
from .symbols import Symbols


class Sheet(Symbols, Connect, Chips, core.Sheet):
    """Лист схемы со всеми УГО (см. core.Sheet, symbols.Symbols, connect.Connect, chips.Chips)."""


def run(builders, outdir, names=None, crop=False, pe=None):
    """Строит листы {имя: функция(путь_png) -> Sheet}, проверяет, сохраняет PNG+PDF и печатает итог.
    pe - строки перечня элементов: тогда перечень сверяется со всеми построенными листами (check_pe),
    расхождения считаются ошибками. Возвращает число ошибок (E) - удобно для sys.exit."""
    import os
    from .check import utf8_console
    from .pe import check_pe
    utf8_console()
    os.makedirs(outdir, exist_ok=True)
    total, sheets = 0, []
    for nm in names or list(builders):
        s = builders[nm](os.path.join(outdir, nm + '.png'))
        res = s.save(os.path.join(outdir, nm + '.png'), crop=crop)
        sheets.append(s)
        total += sum(1 for i in (res or []) if i[0] == 'E')
    if pe is not None:
        msgs = check_pe(pe, sheets)
        print('==== перечень элементов: %d расхождений' % len(msgs))
        for m in msgs:
            print('  E PE     ' + m)
        total += len(msgs)
    print('ИТОГО ошибок: %d' % total)
    return total
