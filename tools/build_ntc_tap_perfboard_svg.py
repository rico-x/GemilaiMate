#!/usr/bin/env python3
"""Perfboard drawing for the NTC tap and the changeover relays in docs/gemilai-3007-ntc-tap.md.

The shared layout describes the physical cut and all retained and stripped pads.
This tool generates the assembly drawing and the CSV list of pads to strip before assembly.

ISO1540 module geometry follows the Adafruit 4903 board files (adafruit/Adafruit-ISO1540-PCB): header rows 12.7 mm
apart, side 1 VCC SCL SDA GND, side 2 VCC SCL SDA GND, 10 kOhm pull-ups on both sides.
"""
import argparse, csv, io, sys
from pathlib import Path
from html import escape

import ntc_tap_perfboard_layout as L
from ntc_tap_perfboard_layout import COLS, ROWS, ref, expand

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / 'docs/gemilai-3007-ntc-tap-perfboard.svg'
COPPER_CSV = REPO / 'hardware/ntc-tap-perfboard/remove-copper.csv'

P = 22
W, H = 1800, 1250
VIEW = {'top': (262, 176), 'bottom': (1150, 176)}
MAINS_C = '#9b2d20'
COLOR = {'V5': '#d23a2e', 'V3': '#d23a2e', 'P5': '#d23a2e', 'PR': '#e0703a', 'GND': '#1d2125', 'GND2': '#1d2125',
         'KG': '#1d2125', 'KD': '#6b7177', 'SCL': '#2f62b0', 'SDA': '#2f62b0', 'SCL2': '#2f62b0', 'SDA2': '#2f62b0',
         'A0': '#7a3fa6', 'A1': '#7a3fa6', 'A2': '#b0570e', 'A3': '#b0570e', 'KC': '#2e6b30', 'KIN': '#2e6b30',
         'KB': '#2e6b30', 'G5': '#0f7c86', 'QG': '#0f7c86', 'ALRT': '#8a9096'}
COLOR.update({n: MAINS_C for n in L.MAINS})
o = []
add = o.append


def xy(view, c, r):
    ox, oy = VIEW[view]
    return ox + ((COLS - 1 - c) if view == 'bottom' else c) * P, oy + r * P


def text(x, y, s, cls='t', anchor='start', rot=None, fill=None):
    t = f' transform="rotate({rot} {x:.1f} {y:.1f})"' if rot else ''
    f = f' fill="{fill}"' if fill else ''
    if cls in ('pl', 'smdl', 'pn'):      # white outline drawn first: cairosvg ignores paint-order
        add(f'<text x="{x:.1f}" y="{y:.1f}" class="{cls} halo" text-anchor="{anchor}"{t}>{escape(s)}</text>')
    add(f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" text-anchor="{anchor}"{t}{f}>{escape(s)}</text>')


def rect_cr(view, c0, r0, c1, r1, cls, rx=3):
    (xa, ya), (xb, yb) = xy(view, c0, r0), xy(view, c1, r1)
    add(f'<rect x="{min(xa, xb):.1f}" y="{min(ya, yb):.1f}" width="{abs(xb - xa):.1f}" height="{abs(yb - ya):.1f}" '
        f'rx="{rx}" class="{cls}"/>')


def board(view, title):
    left, top, right, bottom = L.EDGE
    rect_cr(view, left, top, right, bottom, 'pcb', 2)
    rect_cr(view, left, L.MAINS_ROW - 0.5, right, bottom, 'mains', 2)
    c0, c1, r1 = L.LV_BARRIER
    rect_cr(view, c0 - 0.5, top, c1 + 0.5, r1 + 0.5, 'gap', 2)
    x, y = xy(view, (left + right) / 2, top)
    text(x, y - 25, title, 'h2', 'middle')
    for c in range(L.EDGE_COL + 1):
        x, y = xy(view, c, top)
        text(x, y - 7, L.col_name(c), 'idx', 'middle')
    stripped = L.stripped_pads()
    for c, r in L.HOLES:
        x, y = xy(view, c, r)
        if view == 'bottom' and (c, r) in stripped:
            add(f'<circle cx="{x}" cy="{y}" r="6.6" class="stripped"/>')
        if view == 'bottom' and (c, r) not in stripped:
            add(f'<circle cx="{x}" cy="{y}" r="6.6" class="pad"/>')
        add(f'<circle cx="{x}" cy="{y}" r="2.6" class="drill"/>')


def row_numbers(view):
    """Drawn last, on a white tag, so the harness wires pass behind them."""
    xa, xb = sorted(xy(view, c, 0)[0] for c in (0, L.EDGE_COL))
    for r in range(L.TOP_ROW, L.BOTTOM_ROW + 1):
        _, y = xy(view, 0, r)
        for x in (xa - 1.1 * P, xb + 1.1 * P):
            add(f'<rect x="{x - 7:.1f}" y="{y - 6.5:.1f}" width="14" height="13" rx="2" class="bg"/>')
            text(x, y + 3.5, str(r + 1), 'idx', 'middle')


def zones(view):
    x, y = xy(view, L.EDGE_COL / 2, L.EDGE[3] + 1.05)
    text(x, y, f'СЕТЬ 230 В · убрать пятаки по маске и CSV', 'zl', 'middle', fill=MAINS_C)
    for c, label, color in ((L.CA + 1, 'сторона штатной платы', '#a3281c'), (L.CS + 1, 'сторона Compact', '#2e6b30')):
        x, y = xy(view, c, -0.15)
        add(f'<rect x="{x - 66:.1f}" y="{y - 8:.1f}" width="132" height="11" rx="2" class="bg" opacity=".85"/>')
        text(x, y + 1, label, 'zt', 'middle', fill=color)


def wire_stub(view, label, c, r, net, side):
    x, y = xy(view, c, r)
    left = (side == 'L') == (view == 'top')
    edge = xy(view, 0 if side == 'L' else L.EDGE_COL, r)[0] + (-1 if left else 1) * 1.9 * P
    add(f'<polyline points="{edge:.1f},{y} {x},{y}" class="wire" stroke="{COLOR[net]}"/>')
    add(f'<circle cx="{x}" cy="{y}" r="5" fill="{COLOR[net]}"/>')
    text(edge + (-6 if left else 6), y + 4, label, 's', 'end' if left else 'start')


def relay_top(name):
    k = L.relays[name]
    c0, r0, c1, r1 = L.relay_body(name)
    rect_cr('top', c0, r0, c1, r1, 'relay', 4)
    xa, ya = xy('top', (c0 + c1) / 2, k['r'] + 3.6)
    text(xa, ya, name, 'mod', 'middle')
    text(xa, ya + 16, k['model'], 'tw', 'middle')
    text(xa, ya + 30, 'катушка 5 В', 'tw', 'middle')
    for pin, c, r, net in L.relay_pins(name):
        x, y = xy('top', c, r)
        add(f'<rect x="{x - 3.5}" y="{y - 3.5}" width="7" height="7" class="rpin"/>')
        right = c > k['c']
        text(x + (-7 if right else 7), y + 3.5, pin, 'plw', 'end' if right else 'start')


def terminal_top(name):
    t = L.terminals[name]
    c0, r0, c1, r1 = L.terminal_body(name)
    rect_cr('top', c0, r0, c1, r1, 'term', 3)
    x, y = xy('top', (c0 + c1) / 2, r0 - 0.45)
    text(x, y, name, 'smdl', 'middle')
    for pin, c, r, net in L.terminal_pins(name):
        x, y = xy('top', c, r)
        add(f'<rect x="{x - 3.5}" y="{y - 3.5}" width="7" height="7" class="rpin"/>')
        text(x - 8, y + 3.5, pin, 'pl', 'end')


def top_view():
    board('top', 'Вид сверху: модули, реле, клеммники, гребёнки, провода жгутов')
    zones('top')
    for name, c0, r0, c1, r1 in L.bodies:
        rect_cr('top', c0, r0, c1, r1, 'ads' if name.startswith('ADS') else 'iso', 4)
    xa, ya = xy('top', L.CA + 3.6, L.R0 + 9.4)
    text(xa, ya, 'ADS1115 · U1', 'mod', 'middle')
    xa, ya = xy('top', (L.CI + L.CS) / 2, L.R0 + 6.9)
    text(xa, ya, 'ISO1540 · U2', 'mod', 'middle')
    xa, ya = xy('top', (L.CI + L.CS) / 2, L.R0 + 5.9)
    text(xa, ya, 'барьер', 'tw', 'middle')
    for name in L.relays:
        relay_top(name)
    for name in L.terminals:
        terminal_top(name)
    for part in L.HEADERS:
        hp = [(c, r) for p, _, c, r, _ in L.pins if p == part]
        (ca, ra), (cb, rb) = hp[0], hp[-1]
        rect_cr('top', ca - 0.42, ra - 0.45, cb + 0.42, rb + 0.45, 'hdr', 1.5)
    for part, pin, c, r, net in L.pins:
        x, y = xy('top', c, r)
        add(f'<rect x="{x - 4}" y="{y - 4}" width="8" height="8" class="pin"/>')
        if part == 'U1':
            text(x + 9, y + 3.5, pin, 'plw')
        elif part == 'U2':
            text(x + (9 if pin.endswith('1') else -9), y + 3.5, pin, 'plw', 'start' if pin.endswith('1') else 'end')
        elif part == 'X3':
            edge = xy('top', L.EDGE_COL, r)[0] + 1.9 * P
            text(edge + 6, y + 3.5, L.J18[int(pin) - 1], 's')
            add(f'<polyline points="{x + 6},{y} {edge},{y}" class="dup"/>')
    jp_col, jp_row = next((c, r) for part, pin, c, r, _ in L.pins if part == 'JP1' and pin == '1')
    jx, jy = xy('top', jp_col, jp_row + 0.5)
    add(f'<rect x="{jx - 6}" y="{jy - 15}" width="12" height="30" rx="2" class="cap"/>')
    text(jx - 10, jy + 4, 'JP1', 'smdl', 'end')
    x4_col, x4_row = next((c, r) for part, _, c, r, _ in L.pins if part == 'X4')
    x, y = xy('top', x4_col, x4_row)
    edge = xy('top', L.EDGE_COL, x4_row)[0] + 1.9 * P
    add(f'<polyline points="{x + 6},{y} {edge},{y}" class="dup"/>')
    text(edge + 6, y + 3.5, 'X4 · Dupont к J18.3 GPIO5', 's')
    edge = xy('top', L.EDGE_COL, 0)[0] + 1.9 * P
    text(edge + 6, xy('top', 0, L.R0 + 0.2)[1], 'X3 · Dupont к J18', 'tiny')
    for w in L.wires:
        wire_stub('top', *w)
    row_numbers('top')


def sot(view, name, q):
    (p1, _), (p2, _), (p3, _) = q['pads']
    (x1, y1), (x2, y2), (x3, y3) = xy(view, *p1), xy(view, *p2), xy(view, *p3)
    side = 1 if y3 > y1 else -1
    mx, lead = (x1 + x2) / 2, (x1 - x2) / abs(x1 - x2) * 9        # leads 1.9 mm apart, 8.7 px per mm
    by = y1 + side * 8
    add(f'<polyline points="{mx},{by + side * 10} {x3},{y3}" class="blob"/>')
    add(f'<rect x="{mx - 14:.1f}" y="{by - 6:.1f}" width="28" height="12" rx="1.5" class="sot"/>')
    for x in (mx + lead, mx - lead):
        add(f'<rect x="{x - 2.5:.1f}" y="{y1 - 2.5:.1f}" width="5" height="5" class="lead"/>')
    add(f'<rect x="{mx - 2.5:.1f}" y="{by + side * 6 - 2.5:.1f}" width="5" height="5" class="lead"/>')
    a, b, c = q['names']
    text(mx + lead, y1 - side * 9 + 3, a, 'pn', 'middle')
    text(mx - lead, y1 - side * 9 + 3, b, 'pn', 'middle')
    text(mx + 8, by + side * 12 + 3, c, 'pn')
    if side > 0:                    # pin 3 below: the pad right of the body belongs to a relay coil
        text(min(x1, x2) - 9, y1 + 13, name, 'smdl', 'end')
    else:
        text(max(x1, x2) + 12, y1 + 4, name, 'smdl')


def bottom_view():
    board('bottom', 'Вид снизу (зеркально): перемычки, сетевые связи, SMD')
    zones('bottom')
    for net, pts in L.runs:
        cells = expand(pts)
        path = ' '.join(f'{x},{y}' for x, y in (xy('bottom', c, r) for c, r in cells))
        add(f'<polyline points="{path}" class="{"mtrace" if net in L.MAINS else "trace"}" stroke="{COLOR[net]}"/>')
    joints = [(c, r) for part, _, c, r, _ in L.pins]
    joints += [(c, r) for k in L.relays for _, c, r, _ in L.relay_pins(k)]
    joints += [(c, r) for t in L.terminals for _, c, r, _ in L.terminal_pins(t)]
    for c, r in joints:
        x, y = xy('bottom', c, r)
        add(f'<circle cx="{x}" cy="{y}" r="6" class="joint"/>')
    for part, pin, c, r, net in L.pins:
        x, y = xy('bottom', c, r)
        if part == 'U1':
            text(x - 9, y + 3.5, pin, 'pl', 'end')
        elif part == 'U2':
            side1 = pin.endswith('1')
            text(x + (-9 if side1 else 9), y + 3.5, pin, 'pl', 'end' if side1 else 'start')
    for name in L.relays:
        for pin, c, r, net in L.relay_pins(name):
            x, y = xy('bottom', c, r)
            if pin in ('1', '8'):           # coil pins sit between D1 and Q2: label above
                text(x, y - 9, f'{name}.{pin}', 'pn', 'middle')
            else:
                text(x + 8, y - 6, f'{name}.{pin}', 'pn')
    for name in L.terminals:
        for pin, c, r, net in L.terminal_pins(name):
            x, y = xy('bottom', c, r)
            text(x + 8, y - 6, f'{name}.{pin}', 'pn')
    for part in L.HEADERS:
        for p, pin, c, r, net in L.pins:
            if p == part:
                x, y = xy('bottom', c, r)
                text(x + 8, y - 6, f'{part}.{pin}', 'pn')
    for name, _, a, b in L.jumpers:
        _, ya = xy('bottom', *a)
        xb, yb = xy('bottom', *b)
        route = ' '.join(f'{x},{y}' for x, y in (xy('bottom', *p) for p in L.jumper_route(a, b)))
        add(f'<polyline points="{route}" class="insulated"/>')
        text(xb - 8, (ya + yb) / 2, name, 'pn', 'end')
    for name, value, (pa, _), (pb, _), optional, _ in L.smd:
        (xa, ya), (xb, yb) = xy('bottom', *pa), xy('bottom', *pb)
        cx, cy = (xa + xb) / 2, (ya + yb) / 2
        w, h = (18, 10) if ya == yb else (10, 18)
        add(f'<rect x="{cx - w / 2:.1f}" y="{cy - h / 2:.1f}" width="{w}" height="{h}" rx="1.5" '
            f'class="{"smd opt" if optional else "smd"}"/>')
        if ya == yb:
            text(cx, cy - 8, name, 'pn', 'middle')
        else:
            text(cx + 8, cy + 3, name, 'pn')
    for name, value, (pk, _), (pa, _) in L.diodes:
        (xk, yk), (xa, ya) = xy('bottom', *pk), xy('bottom', *pa)
        cx, cy = (xk + xa) / 2, (yk + ya) / 2
        vertical = xk == xa
        w, h = (14, 34) if vertical else (34, 14)
        add(f'<rect x="{cx - w / 2:.1f}" y="{cy - h / 2:.1f}" width="{w}" height="{h}" rx="1.5" class="sot"/>')
        bx, by = (cx - w / 2, yk + (5 if yk < ya else -9)) if vertical else (xk + (5 if xk < xa else -9), cy - h / 2)
        add(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{w if vertical else 4}" height="{4 if vertical else h}" '
            f'class="band"/>')
        text(cx + 11, min(yk, ya) - 4 if vertical else cy - 11, f'{name} {value}', 'smdl')
    for name, q in L.sots.items():
        sot('bottom', name, q)
    for w in L.wires:
        wire_stub('bottom', *w)
    row_numbers('bottom')


def legend(x, y):
    items = [('#d23a2e', '5 В / 3,3 В'), ('#e0703a', '+5 В катушек после JP1'), ('#6b7177', 'возврат катушек'),
             ('#1d2125', 'GND'), ('#2f62b0', 'I²C'), ('#7a3fa6', 'NTC, A0–A1'), ('#b0570e', 'кнопки и ручка, A2–A3'),
             ('#2e6b30', 'ключ SSR'), ('#0f7c86', 'GPIO5, затвор Q2')]
    for i, (color, label) in enumerate(items):
        xx, yy = x + (i % 5) * 238, y + (i // 5) * 22
        add(f'<polyline points="{xx},{yy} {xx + 30},{yy}" class="trace" stroke="{color}"/>')
        text(xx + 40, yy + 4, label, 's')
    xx, yy = x + 4 * 238, y + 22
    add(f'<polyline points="{xx},{yy} {xx + 30},{yy}" class="mtrace" stroke="{MAINS_C}"/>')
    text(xx + 40, yy + 4, 'сеть: медь 1–1,5 мм²', 's')
    yy = y + 48
    add(f'<rect x="{x}" y="{yy - 5}" width="18" height="10" rx="1.5" class="smd"/>')
    text(x + 26, yy + 4, 'SMD 0805 под платой', 's')
    add(f'<rect x="{x + 238}" y="{yy - 5}" width="18" height="10" rx="1.5" class="smd opt"/>')
    text(x + 264, yy + 4, 'по месту: если на модуле нет подтяжек', 's')
    add(f'<rect x="{x + 600}" y="{yy - 7}" width="30" height="14" class="mains" rx="2"/>')
    text(x + 638, yy + 4, 'сетевая зона. Красное кольцо — снять медь', 's')


def terminal_table(x, y):
    text(x, y, 'Клеммники 5,08 мм, вертикальные, с ответной вилкой', 'h3')
    for i, name in enumerate(L.terminals):
        t = L.terminals[name]
        yy = y + 22 + i * 18
        rest = ' · '.join(f'{j + 1} — {lab}' for j, lab in enumerate(t['labels']))
        text(x, yy, f'{name}:', 's b')
        text(x + 34, yy, rest, 's')


def tap_inset(x, y):
    """How each tap is made on the harness, before the wire reaches the board."""
    text(x, y, 'Отвод на жгуте, у разъёма штатной платы', 'h3')
    y += 34
    add(f'<rect x="{x}" y="{y - 16}" width="96" height="32" rx="3" class="stock"/>')
    text(x + 48, y + 4, 'штатная плата', 's', 'middle')
    add(f'<rect x="{x + 96}" y="{y - 9}" width="14" height="18" class="hdr"/>')
    add(f'<polyline points="{x + 110},{y} {x + 330},{y}" class="wire" stroke="#7a3fa6"/>')
    text(x + 340, y + 4, 'к датчику или панели', 's')
    add(f'<circle cx="{x + 160}" cy="{y}" r="4.5" fill="#7a3fa6"/>')
    add(f'<polyline points="{x + 160},{y} {x + 160},{y + 40} {x + 196},{y + 40}" class="wire" stroke="#7a3fa6"/>')
    add(f'<rect x="{x + 190}" y="{y + 30}" width="78" height="20" rx="9" class="shrink"/>')
    add(f'<rect x="{x + 219}" y="{y + 35}" width="20" height="10" class="smd"/>')
    add(f'<polyline points="{x + 262},{y + 40} {x + 330},{y + 40}" class="wire" stroke="#7a3fa6"/>')
    text(x + 340, y + 44, 'к макетке', 's')
    text(x + 229, y + 66, '10 кОм (NTC) или 100 кОм (кнопки, SW) в термоусадке', 'tiny', 'middle')
    text(x, y + 92, 'Резистор стоит у точки отвода: замыкание провода к макетке почти не сдвигает показания', 's')
    text(x, y + 108, 'и кнопки штатной платы. На макетке этих резисторов нет.', 's')


def notes(x, y):
    text(x, y, 'Порядок сборки', 'h3')
    q1, q2 = L.sots['Q1']['pads'][2][0], L.sots['Q2']['pads'][2][0]
    lines = [
        f'1. Снять {len(L.stripped_pads())} медных колец по CSV, включая кольца на краях. Отверстия реле и клеммников — 1,5 мм.',
        f'2. Снизу: SMD 0805, D1, Q1 и Q2. Вывод 3: Q1 — {ref(*q1)}, Q2 — {ref(*q2)}. W2 E6–E10 и W3 B1–C11 — изолированные провода.',
        '    длинные — лужёным проводом 0,5 мм с пайкой к каждому пятаку, сетевые — медной жилой 1–1,5 мм².',
        '3. Сверху: гребёнки X3, X4, JP1, модули ADS1115 и ISO1540, затем K1, K2 и клеммники X5–X7.',
        f'4. Провода жгутов сверху в отверстия столбцов {L.col_name(L.wires[0][1])} и {L.col_name(L.wires[-1][1])}, у края закрепить стяжкой.',
        '5. Прозвонить: стороны барьера не соединены, клеммники',
        '    X5–X7 не соединены ни с одной низковольтной цепью, 5 В и GND каждой стороны не замкнуты.',
    ]
    for i, s in enumerate(lines):
        text(x, y + 24 + 17 * i, s, 's')


def render():
    errors, _, _ = L.verify()
    if errors:
        sys.exit('layout check failed:\n  ' + '\n  '.join(errors))
    add(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
        f'aria-label="Макетная плата отвода NTC и реле переключения {COLS} на {ROWS} отверстий: вверху слева ADS1115 и '
        'входы со штатной платы, в центре изолятор ISO1540 с барьером, справа гребёнка к J18, ключ SSR на J10 и '
        'драйвер реле на GPIO5; внизу сетевая зона с реле K1, K2 и клеммниками X5–X7; вид сверху и зеркальный вид '
        'снизу.">')
    add('''<style>
.t{font:12px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.s{font:11px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.b{font-weight:700}
.tw{font:10px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#fff}
.tiny{font:10px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#3b4046}
.idx{font:9px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#6b7177}
.pl{font:700 8.5px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.pn{font:700 7.5px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.plw{font:700 8.5px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#fff}
.smdl{font:700 10.5px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.halo{fill:#fff;stroke:#fff;stroke-width:3px;stroke-linejoin:round}
.mod{font:700 13px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#fff}
.h1{font:700 21px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.h2{font:700 14px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.h3{font:700 13px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.zl{font:700 11px "Helvetica Neue",Helvetica,Arial,sans-serif}
.zt{font:700 9.5px "Helvetica Neue",Helvetica,Arial,sans-serif}
.bg{fill:#fff}
.pcb{fill:#e9e4cf;stroke:#8a7d4a;stroke-width:1.5}
.mains{fill:#f6d9d3;stroke:#c0503f;stroke-width:1;stroke-dasharray:6 3;opacity:.85}
.pad{fill:#e2c48a;stroke:#a8843f;stroke-width:.8}
.stripped{fill:none;stroke:#c0503f;stroke-width:1.6}
.insulated{fill:none;stroke:#5b4199;stroke-width:4;stroke-dasharray:7 3}
.drill{fill:#fff;stroke:#b9b29a;stroke-width:.6}
.gap{fill:#e8def3;stroke:#7a5aa6;stroke-width:1;stroke-dasharray:5 3;opacity:.9}
.ads{fill:#3d5a80;stroke:#22344d;stroke-width:1.2;opacity:.82}
.iso{fill:#5b4a7a;stroke:#33284a;stroke-width:1.2;opacity:.8}
.relay{fill:#2c3034;stroke:#111;stroke-width:1.2;opacity:.86}
.term{fill:#4f9e68;stroke:#2c5c3b;stroke-width:1.2;opacity:.85}
.hdr{fill:#2c3034;stroke:#111;stroke-width:1}
.cap{fill:#111;stroke:#000;stroke-width:1;opacity:.85}
.pin{fill:#c9a227;stroke:#5c4a10;stroke-width:.8}
.rpin{fill:#d9dcdf;stroke:#5f6468;stroke-width:.8}
.joint{fill:#b9bdc1;stroke:#6f757a;stroke-width:1}
.trace{fill:none;stroke-width:6;stroke-linecap:round;stroke-linejoin:round;opacity:.8}
.mtrace{fill:none;stroke-width:9;stroke-linecap:round;stroke-linejoin:round;opacity:.85}
.wire{fill:none;stroke-width:3;stroke-linecap:round}
.dup{fill:none;stroke:#6b7177;stroke-width:2;stroke-dasharray:4 3}
.smd{fill:#f4f1ea;stroke:#1d2125;stroke-width:1.3}
.opt{stroke-dasharray:3 2;fill:#fff}
.sot{fill:#2c3034}
.band{fill:#d9dcdf}
.lead{fill:#b9bdc1;stroke:#6f757a;stroke-width:.6}
.blob{fill:none;stroke:#9aa0a6;stroke-width:5;stroke-linecap:round}
.shrink{fill:#2c3034;opacity:.25;stroke:#2c3034}
.stock{fill:#efe8dc;stroke:#6b5a3e;stroke-width:1.4}
</style>''')
    add(f'<rect x="0" y="0" width="{W}" height="{H}" class="bg"/>')
    text(30, 40, 'Отвод NTC и реле переключения: раскладка на макетной плате 2,54 мм', 'h1')
    text(30, 64, f'Контур {L.WIDTH_MM:.2f} × {L.HEIGHT_MM:.2f} мм. Резать между отверстиями. '
         'Ряд 0, ряды 26–27 и столбец W входят в контур.', 't')
    text(30, 82, 'По виду снизу снять медь в отмеченных отверстиях, сверяясь с CSV. '
         'W2 и W3 — изолированные провода на стороне пайки.', 't')
    top_view()
    bottom_view()
    legend(60, 900)
    terminal_table(60, 975)
    tap_inset(60, 1060)
    notes(930, 975)
    add('</svg>')
    return '\n'.join(o) + '\n'



def removal_csv():
    contents = io.StringIO(newline='')
    writer = csv.writer(contents, lineterminator='\n')
    writer.writerow(['Отверстие (вид сверху)', 'Столбец', 'Ряд', 'Краевой ряд или столбец'])
    for c, r in sorted(L.stripped_pads(), key=lambda p: (p[1], p[0])):
        writer.writerow([ref(c, r), L.col_name(c), r + 1,
                         'да' if c == L.EDGE_COL or not 0 <= r < L.ROWS else ''])
    return contents.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='fail on a stale SVG or copper removal CSV')
    check = parser.parse_args().check
    for path, contents in ((OUT, render()), (COPPER_CSV, removal_csv())):
        if check:
            if not path.exists() or path.read_text() != contents:
                sys.exit(f'{path.relative_to(REPO)} is stale: run tools/build_ntc_tap_perfboard_svg.py')
            print(f'PASS {path.relative_to(REPO)}')
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(contents)
            print('written', path.relative_to(REPO))


if __name__ == '__main__':
    main()
