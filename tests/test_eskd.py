# -*- coding: utf-8 -*-
"""Проверка проверяльщика: на листе с намеренными ошибками он находит каждую, на примере - ни одной."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
sys.path.insert(0, os.path.join(ROOT, 'examples'))

from eskd import Sheet, check  # noqa: E402
from eskd.pe import check_pe, expand, pe_markdown  # noqa: E402


def codes(s):
    return {i[1] for i in check.check(s)}


def test_demo_has_no_errors(tmp_path):
    import demo
    for name, fn in demo.SHEETS.items():
        iss = fn(str(tmp_path / (name + '.png'))).save(str(tmp_path / (name + '.png')), pdf=False, quiet=True)
        assert [i for i in iss if i[0] == 'E'] == [], (name, iss)


def test_t_junction_without_dot():
    s = Sheet('X Э3', 'T')
    s.wire((40, 200), (100, 200))
    s.wire((70, 200), (70, 180))
    s.gnd(70, 180)
    s.res(30, 200, 'l', 'R1')
    s.power(100, 200, '+5 В', d='r')
    assert 'JUNC' in codes(s)


def test_dot_without_branch_and_cross():
    s = Sheet('X Э3', 'T')
    s.wire((40, 200), (100, 200))
    s.dot(60, 200)
    s.wire((80, 220), (80, 180))
    s.dot(80, 200)
    c = codes(s)
    assert 'DOT' in c and 'CROSS' in c


def test_dangling_end_and_bus_overrun():
    s = Sheet('X Э3', 'T')
    s.wire((40, 200), (60, 200))
    s.bus([(100, 230), (100, 170)])
    s.bus_join(80, 210, 100)
    c = codes(s)
    assert 'END' in c and 'BUSEND' in c


def test_text_on_line_and_overlap():
    s = Sheet('X Э3', 'T')
    s.wire((40, 200), (120, 200))
    s.text(80, 200.6, 'ШИМ')
    s.text(80, 230, 'AAAA')
    s.text(82, 230.5, 'BBBB')
    c = codes(s)
    assert 'TXT' in c and 'TT' in c


def test_wire_through_body_and_duplicate_ref():
    s = Sheet('X Э3', 'T')
    s.res(50, 200, 'r', 'R1')
    s.res(50, 230, 'r', 'R1')
    s.wire((57, 190), (57, 215))
    c = codes(s)
    assert 'THRU' in c and 'REF' in c


def test_arrow_at_logic_element_and_link_without_arrow():
    s = Sheet('X Э2', 'T')
    b1 = s.block(30, 200, 30, 20, 'A')
    b2 = s.block(100, 200, 30, 20, 'B')
    s.wire(b1.r, b2.l)
    ins, out = s.logic(80, 180, '&', 2)
    s.apath([(60, ins[0][1]), ins[0]])
    c = codes(s)
    assert 'LOGARR' in c and 'NOARR' in c


def test_parallel_lines_too_close():
    s = Sheet('X Э3', 'T')
    s.wire((40, 200), (100, 200))
    s.wire((40, 202), (100, 202))
    assert 'GAP' in codes(s)


def test_pe_cross_check():
    s = Sheet('X Э3', 'T')
    s.res(40, 200, 'r', 'R1')
    s.res(40, 220, 'r', 'R2')
    s.cap(80, 200, 'r', 'C1')
    rows = [('H', 'Резисторы'), ('R1, R2', 'С2-33Н-0,25 10 кОм ± 5 %', 2, ''), ('R3', 'С2-33Н', 1, '')]
    msgs = check_pe(rows, [s])
    assert any('C1' in m for m in msgs) and any('R3' in m for m in msgs)
    assert expand('C8–C10, R3') == ['C8', 'C9', 'C10', 'R3']
    assert pe_markdown(rows).splitlines()[1] == '|:--|:--|:-:|:--|'


def test_socket_pin_is_not_a_junction_and_near_texts():
    s = Sheet('X Э3', 'T')
    s.res(40, 200, 'r', 'R1')
    s.wire((55, 200), (80, 200))
    s.socket(80, 200, 'r', 'XS1')
    s.text(60, 230, 'XS1', h=3.5, ha='right')
    s.text(60.3, 230, '1', h=3.5, ha='left')
    c = codes(s)
    assert 'JUNC' not in c and 'NEAR' in c


def test_run_checks_parts_list(tmp_path):
    import eskd

    def sheet(path):
        s = Sheet('X Э3', 'T')
        s.res(40, 200, 'r', 'R1')
        return s
    n = eskd.run({'a': sheet}, str(tmp_path), pe=[('C1', 'К10-17б', 1, ''), ('R1', 'С2-33Н', 1, '')])
    assert n == 1


def test_normalize_only_signal_wires(tmp_path):
    from eskd import core
    s = Sheet(stamp=False)
    s.line([(40, 100), (55, 100), (55, 115)], lw=0.57)
    wire = s.line_artists[-1][0]
    s.gnd(55, 115)
    s.line([(70, 120), (92, 120)], role='bus', lw=0.8)
    others = [(a, a.get_linewidth()) for a, role in s.line_artists if role != 'wire']
    assert [i[1] for i in check.check(s)].count('WIDTH') == 1
    s.normalize_wires()
    assert wire.get_linewidth() == core.LINE * core.MM_PT
    assert all(g.lw == core.LINE for g in s.segs if g.role == 'wire')
    assert all(a.get_linewidth() == old for a, old in others)
    assert 'WIDTH' not in codes(s)
    wire.set_linewidth(2)
    assert 'WIDTH' in codes(s)
    s.normalize_wires()
    s.save(str(tmp_path / 'wire.png'), dpi=72, quiet=True)
    assert (tmp_path / 'wire.pdf').read_bytes().startswith(b'%PDF')


def test_mixed_raster_warning():
    s = Sheet(stamp=False)
    image = s.ax.imshow([[1]], extent=(30, 95, 140, 180))
    assert 'RASTER' not in codes(s)
    s.wire((40, 150), (72, 150))
    assert 'RASTER' in codes(s)
    image.set_visible(False)
    assert 'RASTER' not in codes(s)


def test_integrated_opamp_supply():
    s = Sheet(stamp=False)
    old = s.opamp(60, 200, 'DA1.2')
    p = s.opamp(60, 150, 'DA1.1', supply=('8', '4'), supply_labels=('+U', '0V'))
    assert set(old) == {'+', '-', 'o'}
    assert all(p[k] == (x, y - 50) for k, (x, y) in old.items() if k != 'o')
    assert p['o'] == (79, 150)
    assert '0V' in [t.get_text() for t in s.ax.texts]
    assert p['V+'] == (79, 140) and p['V-'] == (79, 135)
    s.power(*p['V+'], '+3,3 В', d='r')
    s.gnd(*p['V-'])
    assert not [i for i in check.check(s) if i[0] == 'E']


def test_conn_and_unit_tables():
    s = Sheet(stamp=False)
    xs = s.conn(175, 114, 'XS1', [('1', '+3,3 В'), ('2', 'GND')], side='l')
    assert set(xs) == {'1', '2'}
    s.wire(xs['1'], (xs['1'][0] - 8, xs['1'][1]))
    s.power(xs['1'][0] - 8, xs['1'][1], '+3,3 В', d='l')
    s.wire(xs['2'], (xs['2'][0] - 8, xs['2'][1]))
    s.gnd(xs['2'][0] - 8, xs['2'][1])

    a1, w, h = s.unit_table(
        40, 120,
        [('1', 'AC/L'), ('2', 'AC/N')],
        [('3', '+12 В'), ('4', '0 В')],
        ref='A1', typ='IRM-10-12',
    )
    assert set(a1) == {'1', '2', '3', '4'} and w == 60 and h == 28
    assert a1['1'] == (35, 106.5) and a1['2'] == (35, 101.5)
    s.wire(a1['1'], (a1['1'][0] - 8, a1['1'][1]))
    s.brk(a1['1'][0] - 8, a1['1'][1], 'l', 'L', inward=True)
    s.wire(a1['2'], (a1['2'][0] - 8, a1['2'][1]))
    s.brk(a1['2'][0] - 8, a1['2'][1], 'l', 'N', inward=True)
    s.wire(a1['3'], (a1['3'][0] + 8, a1['3'][1]))
    s.power(a1['3'][0] + 8, a1['3'][1], '+12 В', d='r')
    s.wire(a1['4'], (a1['4'][0] + 8, a1['4'][1]))
    s.gnd(a1['4'][0] + 8, a1['4'][1])
    assert not [i for i in check.check(s) if i[0] == 'E']


def test_supply_field():
    s = Sheet(stamp=False)
    s.opamp(60, 150, supply=('8', '4'))
    assert '−U' in [t.get_text() for t in s.ax.texts]
    assert any(list(line.get_xdata()) == [66, 66] and list(line.get_ydata()) == [132.5, 157.5]
               for line in s.ax.lines)


def test_unit_table_thru():
    for start, end in [((70, 125), (70, 85)), ((35, 118), (105, 118)), ((35, 95), (105, 95))]:
        s = Sheet(stamp=False)
        s.unit_table(40, 120, [('1', '~CS'), ('2', 'GND')], [('3', 'OUT')])
        assert 'CS' in [t.get_text() for t in s.ax.texts]
        s.wire(start, end)
        assert 'THRU' in codes(s)
