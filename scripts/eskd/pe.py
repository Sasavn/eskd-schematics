# -*- coding: utf-8 -*-
"""Перечень элементов (ПЭ3) по ГОСТ 2.701-2008, 5.7: строки, сверка со схемой, таблица Markdown и лист A4.

Строки (сверху вниз):
    ('H', 'Конденсаторы')                              - заголовок группы одного типа (тип в строках не повторяют)
    ('C1, C2', 'К10-17б 22 пФ ± 5 %', 2, '')           - элемент / несколько подряд: 'R3, R4', 'C8–C12'
    ('U', 'A1', 'Плата усилителя АБВГ.468332.002', 1, '')  - устройство со СВОЕЙ схемой: одна позиция, как элемент
                                                            (ГОСТ 2.701-2008, 5.3.8), без подчёркивания
    ('G', 'A2', 'Узел индикации', 1, '')                  - устройство БЕЗ своей схемы / функциональная группа:
                                                            подчёркнутый заголовок, ниже - его элементы (5.7.7)
Порядок: группы по алфавиту буквенных кодов, внутри - по возрастанию номеров (5.7.6); устройства без своей схемы
и функциональные группы - после остальных элементов (5.7.7, примечание 2). Графы: «Поз. обозначение»,
«Наименование», «Кол.», «Примечание»; наименования - по левому краю (не по центру!)."""
import re

DASH = '–'


def expand(ref):
    """'R3, R4, C8–C12' -> ['R3', 'R4', 'C8', 'C9', 'C10', 'C11', 'C12']."""
    out = []
    for part in [p.strip() for p in ref.split(',') if p.strip()]:
        m = re.match(r'^([A-Z]+)(\d+)\s*[-–]\s*([A-Z]+)?(\d+)$', part)
        if m:
            pre, a, b = m.group(1), int(m.group(2)), int(m.group(4))
            out += ['%s%d' % (pre, k) for k in range(a, b + 1)]
        else:
            out.append(part)
    return out


def _key(ref):
    m = re.match(r'^([A-Z]+)(\d+)', ref)
    return (m.group(1), int(m.group(2))) if m else (ref, 0)


def check_pe(rows, sheets):
    """Сверка перечня со схемой: каждое обозначение со схемы есть в перечне и наоборот, «Кол.» = числу
    обозначений, порядок по ГОСТ 2.701 (5.7.6). sheets - листы eskd.Sheet (их .refs). Возвращает список строк."""
    on_sch = set()
    for s in sheets:
        for ref, own, pos in s.refs:
            r = ref.rstrip('*')
            if r and not re.search(r'\.\d+$', r):
                on_sch.add(r)
            elif r:
                on_sch.add(r.split('.')[0])
    in_pe, msgs, order = set(), [], []
    for r in rows:
        if r[0] == 'H':
            continue
        ref, q = (r[1], r[3]) if r[0] in ('U', 'G') else (r[0], r[2])
        refs = expand(ref)
        in_pe.update(refs)
        order.append(refs[0])
        if r[0] != 'U' and q != len(refs):
            msgs.append('%s: в графе «Кол.» %s, а обозначений %d' % (ref, q, len(refs)))
    for x in sorted(on_sch - in_pe, key=_key):
        msgs.append('%s есть на схеме, но нет в перечне' % x)
    for x in sorted(in_pe - on_sch, key=_key):
        msgs.append('%s есть в перечне, но нет на схеме' % x)
    body = [r for r in rows if r[0] != 'H']
    stop = next((i for i, r in enumerate(body) if r[0] == 'G'), len(body))
    main = order[:stop]
    for a, b in zip(main, main[1:]):
        if _key(b) < _key(a):
            msgs.append('порядок: %s после %s (ГОСТ 2.701-2008, 5.7.6)' % (b, a))
    return msgs


def pe_markdown(rows):
    """Таблица Markdown: графы влево, «Кол.» по центру, заголовок группы - в графе «Наименование»."""
    out = ['| Поз. обозначение | Наименование | Кол. | Примечание |', '|:--|:--|:-:|:--|']
    for r in rows:
        if r[0] == 'H':
            out.append('|  | %s |  |  |' % r[1])
        elif r[0] in ('U', 'G'):
            out.append('| %s | %s | %d | %s |' % (r[1], r[2], r[3], r[4]))
        else:
            out.append('| %s | %s | %d | %s |' % (r[0], r[1], r[2], r[3]))
    return '\n'.join(out)


def pe_sheets(rows, code, title, org='', dev='', chk='', path_tpl='pe_%d.png', lit=''):
    """Перечень отдельным документом на листах A4 (ГОСТ 2.701-2008, 5.7.4): графы 20 | 110 | 10 | 45 мм,
    головка 15 мм, строки 8 мм. Код документа - «П» + код схемы (ПЭ3). Возвращает пути PNG."""
    from . import Sheet
    from .core import H_VAL
    W = (20, 110, 10, 45)
    pages, cur = [], []
    first_rows, next_rows = 27, 31
    for r in rows:
        lim = first_rows if not pages else next_rows
        if len(cur) == lim:
            pages.append(cur)
            cur = []
        cur.append(r)
    pages.append(cur)
    paths = []
    for n, page in enumerate(pages, 1):
        s = Sheet(code, title, org=org, dev=dev, chk=chk, sheet=n, sheets=len(pages), form=2, lit=lit)
        x0, ytop = 20, 292
        ybot = s.top
        xs = [x0]
        for w in W:
            xs.append(xs[-1] + w)
        s.line([(x0, ytop - 15), (x0 + 185, ytop - 15)], lw=0.7, role='frame')
        for x in xs[1:-1]:
            s.line([(x, ytop), (x, ybot)], lw=0.7, role='frame')
        for k, head in enumerate(('Поз.\nобозна-\nчение', 'Наименование', 'Кол.', 'Приме-\nчание')):
            s.text((xs[k] + xs[k + 1]) / 2.0, ytop - 7.5, head, h=H_VAL)
        y = ytop - 15
        for r in page:
            yc = y - 4
            if r[0] == 'H':
                s.text(xs[1] + 2, yc, r[1], h=H_VAL * 1.4, ha='left')
            else:
                ref, nm, q, note = (r[1], r[2], r[3], r[4]) if r[0] in ('U', 'G') else r
                s.text(xs[0] + 2, yc, ref, h=H_VAL * 1.4, ha='left')
                s.text(xs[1] + 2, yc, nm, h=H_VAL * 1.4, ha='left')
                if r[0] == 'G':
                    from .core import text_w
                    w = min(106, text_w(nm, H_VAL * 1.4))
                    s.line([(xs[1] + 2, yc - 2.6), (xs[1] + 2 + w, yc - 2.6)], role='frame')
                s.text((xs[2] + xs[3]) / 2.0, yc, str(q), h=H_VAL * 1.4)
                s.text(xs[3] + 2, yc, note, h=H_VAL * 1.4, ha='left')
                for txt, col in ((ref, 0), (nm, 1), (note, 3)):
                    from .core import text_w as _tw
                    if txt and _tw(txt, H_VAL * 1.4) > W[col] - 3:
                        print('  W PE     «%s» шире графы (%d мм) - сократить или перенести' % (txt, W[col]))
            y -= 8
            s.line([(x0, y), (x0 + 185, y)], lw=0.2, role='frame')
        p = path_tpl % n
        s.save(p, check=False)
        paths.append(p)
    return paths
