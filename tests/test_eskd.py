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
