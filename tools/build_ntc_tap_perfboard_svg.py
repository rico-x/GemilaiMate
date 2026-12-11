#!/usr/bin/env python3
"""Perfboard layout for the NTC tap in docs/gemilai-3007-ntc-tap.md.

2.54 mm board with separate pads: modules, header and harness wires on top, links and SMD parts underneath.
The script checks that every net is one connected piece, that no pad joins two nets, that every part pin sits on
its net and that the stock-board side keeps five pitches from the Compact side. --check also fails when the committed
SVG is stale.

ISO1540 module geometry follows the Adafruit 4903 board files (adafruit/Adafruit-ISO1540-PCB): header rows 12.7 mm
apart, side 1 VCC SCL SDA GND, side 2 VCC SCL SDA GND, 10 kOhm pull-ups on both sides.
"""
import argparse, sys
from pathlib import Path
from html import escape

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / 'docs/gemilai-3007-ntc-tap-perfboard.svg'
COLS, ROWS = 21, 15                      # holes used, top view: column 0 on the left, row 0 at the top
STOCK = {'V5', 'GND', 'SCL', 'SDA', 'A0', 'A1', 'A2', 'A3', 'ALRT'}


def ref(c, r):
    return f'{chr(65 + r)}{c + 1}'


# ---------------------------------------------------------------- design, top-view coordinates
# Module pins: (part, pin, column, row, net)
ADS = ['VDD', 'GND', 'SCL', 'SDA', 'ADDR', 'ALRT', 'A0', 'A1', 'A2', 'A3']
ADS_NET = ['V5', 'GND', 'SCL', 'SDA', 'GND', 'ALRT', 'A0', 'A1', 'A2', 'A3']
CA, R0 = 3, 3                            # ADS1115 header column, VDD row
CI, CS, CX = 11, 16, 18                  # ISO1540 side 1, side 2, header to J18
pins = [('U1', n, CA, R0 + i, ADS_NET[i]) for i, n in enumerate(ADS)]
pins += [('U2', n + '1', CI, R0 + 1 + i, net) for i, (n, net) in enumerate(zip(['VCC', 'SCL', 'SDA', 'GND'],
                                                                               ['V5', 'SCL', 'SDA', 'GND']))]
pins += [('U2', n + '2', CS, R0 + 1 + i, net) for i, (n, net) in enumerate(zip(['VCC', 'SCL', 'SDA', 'GND'],
                                                                               ['V3', 'SCL2', 'SDA2', 'GND2']))]
J18 = ['J18.1 3V3', 'J18.5 SCL', 'J18.4 SDA', 'J18.2 GND']
pins += [('X3', str(i + 1), CX, R0 + 1 + i, net) for i, net in enumerate(['V3', 'SCL2', 'SDA2', 'GND2'])]

# Harness wires soldered from the top: (label, column, row, net, side of the board the wire leaves from)
wires = [
    ('5 В PCB-D', 1, 3, 'V5', 'L'),
    ('NTC1 через 10 кОм', 1, 9, 'A0', 'L'),
    ('NTC2 через 10 кОм', 1, 10, 'A1', 'L'),
    ('кнопки через 100 кОм', 1, 11, 'A2', 'L'),
    ('SW через 100 кОм', 1, 12, 'A3', 'L'),
    ('GND PCB-D', 1, 14, 'GND', 'L'),
    ('J10.1 +5 В', 20, 9, 'P5', 'R'),
    ('SSR вход +', 20, 10, 'P5', 'R'),
    ('SSR вход −', 20, 11, 'KC', 'R'),
    ('J10.3 IN', 20, 13, 'KIN', 'R'),
    ('J10.2 GND', 20, 14, 'KG', 'R'),
]

# Links under the board: corner points, each leg horizontal or vertical
runs = [
    ('V5', [(0, 13), (0, 3), (CI, 3), (CI, 4)]),
    ('V5', [(0, 13), (2, 13)]),
    ('GND', [(CA, 4), (2, 4), (2, 7), (CI, 7)]),
    ('GND', [(5, 7), (5, 14), (1, 14)]),
    ('SCL', [(CA, 5), (CI, 5)]),
    ('SDA', [(CA, 6), (CI, 6)]),
    ('A0', [(1, 9), (4, 9)]),
    ('A1', [(1, 10), (4, 10)]),
    ('A2', [(1, 11), (4, 11)]),
    ('A3', [(1, 12), (4, 12)]),
    ('V3', [(CS, 4), (19, 4), (19, 5)]),
    ('SCL2', [(CS, 5), (CX, 5)]),
    ('SDA2', [(CS, 6), (19, 6)]),
    ('GND2', [(CS, 7), (CX, 7)]),
    ('P5', [(20, 9), (20, 10)]),
    ('KC', [(20, 11), (18, 11)]),
    ('KIN', [(20, 13), (19, 13)]),
    ('KB', [(18, 12), (18, 13)]),
    ('KG', [(20, 14), (17, 14), (17, 12)]),
]

# SMD parts under the board: (ref, value, (pad, net), (pad, net), optional)
smd = [
    ('C1', '100 нФ', ((4, 9), 'A0'), ((5, 9), 'GND'), False),
    ('C2', '100 нФ', ((4, 10), 'A1'), ((5, 10), 'GND'), False),
    ('C3', '10 нФ', ((4, 11), 'A2'), ((5, 11), 'GND'), False),
    ('C4', '10 нФ', ((4, 12), 'A3'), ((5, 12), 'GND'), False),
    ('R5', '100 кОм', ((2, 12), 'A3'), ((2, 13), 'V5'), False),
    ('R7', '1 кОм', ((19, 13), 'KIN'), ((18, 13), 'KB'), False),
    ('R9', '4,7 кОм', ((17, 4), 'V3'), ((17, 5), 'SCL2'), True),
    ('R8', '4,7 кОм', ((19, 5), 'V3'), ((19, 6), 'SDA2'), True),
]
# MMBT3904, SOT-23 under the board: B and E on neighbouring pads, C bridged with solder to the pad above B
Q1 = {'B': ((18, 12), 'KB'), 'E': ((17, 12), 'KG'), 'C': ((18, 11), 'KC')}

# Module bodies seen from the top, in pitches: (label, c0, r0, c1, r1). ADS1115: pin row 1.78 mm from the edge,
# body 28 x 17 mm; ISO1540: 25.4 x 17.78 mm, header rows 2.54 mm in from the edges.
bodies = [('ADS1115 · U1', CA - 1.78 / 2.54, R0 - 2.57 / 2.54, CA + 15.22 / 2.54, R0 + 9 + 2.57 / 2.54),
          ('ISO1540 · U2', CI - 1, R0 + 1 - 3.5, CS + 1, R0 + 4 + 3.5)]
BARRIER = (CI + 1, CS - 1)               # columns kept empty under the isolator

# Schematic the layout must realise: net -> terminals
schematic = {
    'V5': {'U1.VDD', 'U2.VCC1', 'R5', 'w:5 В PCB-D'},
    'GND': {'U1.GND', 'U1.ADDR', 'U2.GND1', 'C1', 'C2', 'C3', 'C4', 'w:GND PCB-D'},
    'SCL': {'U1.SCL', 'U2.SCL1'}, 'SDA': {'U1.SDA', 'U2.SDA1'},
    'A0': {'U1.A0', 'C1', 'w:NTC1 через 10 кОм'}, 'A1': {'U1.A1', 'C2', 'w:NTC2 через 10 кОм'},
    'A2': {'U1.A2', 'C3', 'w:кнопки через 100 кОм'}, 'A3': {'U1.A3', 'C4', 'R5', 'w:SW через 100 кОм'},
    'V3': {'U2.VCC2', 'X3.1', 'R8', 'R9'}, 'SCL2': {'U2.SCL2', 'X3.2', 'R9'},
    'SDA2': {'U2.SDA2', 'X3.3', 'R8'}, 'GND2': {'U2.GND2', 'X3.4'},
    'P5': {'w:J10.1 +5 В', 'w:SSR вход +'}, 'KC': {'w:SSR вход −', 'Q1.C'},
    'KIN': {'w:J10.3 IN', 'R7'}, 'KB': {'R7', 'Q1.B'}, 'KG': {'w:J10.2 GND', 'Q1.E'},
}


# ---------------------------------------------------------------- checks
def expand(pts):
    out = [pts[0]]
    for (c0, r0), (c1, r1) in zip(pts, pts[1:]):
        assert c0 == c1 or r0 == r1, f'diagonal leg {ref(c0, r0)}-{ref(c1, r1)}'
        dc, dr = (c1 > c0) - (c1 < c0), (r1 > r0) - (r1 < r0)
        c, r = c0, r0
        while (c, r) != (c1, r1):
            c, r = c + dc, r + dr
            out.append((c, r))
    return out


def verify():
    errors = []
    owner, term = {}, {}

    def claim(pad, net, what):
        c, r = pad
        if not (0 <= c < COLS and 0 <= r < ROWS):
            errors.append(f'{what} at {pad} is off the board')
        if owner.setdefault(pad, net) != net:
            errors.append(f'{ref(*pad)}: {what} puts {net} on a pad of {owner[pad]}')

    for part, pin, c, r, net in pins:
        claim((c, r), net, f'{part}.{pin}')
        term.setdefault(net, []).append((f'{part}.{pin}', (c, r)))
    for label, c, r, net, _ in wires:
        claim((c, r), net, label)
        term.setdefault(net, []).append((f'w:{label}', (c, r)))
    parent = {}

    def find(p):
        while parent.setdefault(p, p) != p:
            p = parent[p]
        return p

    for net, pts in runs:
        cells = expand(pts)
        for p in cells:
            claim(p, net, f'link {net}')
        for a, b in zip(cells, cells[1:]):
            parent[find(a)] = find(b)
    for name, _, (pa, na), (pb, nb), _ in smd:
        if abs(pa[0] - pb[0]) + abs(pa[1] - pb[1]) != 1:
            errors.append(f'{name}: pads {ref(*pa)} and {ref(*pb)} are not neighbours')
        for p, n in ((pa, na), (pb, nb)):
            claim(p, n, name)
            term.setdefault(n, []).append((name, p))
    (b, nb), (e, ne), (cp, nc) = Q1['B'], Q1['E'], Q1['C']
    if abs(b[0] - e[0]) != 1 or b[1] != e[1] or cp != (b[0], b[1] - 1):
        errors.append('Q1: B and E must sit on neighbouring pads of one row, C on the pad above B')
    for pin, (p, n) in Q1.items():
        claim(p, n, f'Q1.{pin}')
        term.setdefault(n, []).append((f'Q1.{pin}', p))
    if (e[0], e[1] - 1) in owner:
        errors.append(f'Q1: pad {ref(e[0], e[1] - 1)} next to C must stay free')
    for net, want in schematic.items():
        got = {t for t, _ in term.get(net, [])}
        if got != want:
            errors.append(f'{net}: terminals {sorted(got)} differ from schematic {sorted(want)}')
        roots = {find(p) for _, p in term.get(net, [])}
        if len(roots) > 1:
            errors.append(f'{net}: split into {len(roots)} pieces')
    extra = set(term) - set(schematic) - {'ALRT'}
    if extra:
        errors.append(f'nets not in the schematic: {sorted(extra)}')
    hot = [p for p, n in owner.items() if n in STOCK]
    cold = [p for p, n in owner.items() if n not in STOCK]
    gap = min(((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5 for a in hot for b in cold)
    if gap < CS - CI:
        errors.append(f'stock side comes {gap} pitches from the Compact side, need {CS - CI}')
    for p, n in owner.items():
        if BARRIER[0] <= p[0] <= BARRIER[1]:
            errors.append(f'{ref(*p)} ({n}) is inside the isolation gap')
    top = [(label, c, r) for label, c, r, _, _ in wires]
    top += [(f'X3.{pin}', c, r) for part, pin, c, r, _ in pins if part == 'X3']
    for label, c, r in top:
        for name, c0, r0, c1, r1 in bodies:
            if c0 - 0.5 < c < c1 + 0.5 and r0 - 0.5 < r < r1 + 0.5:
                errors.append(f'{label} at {ref(c, r)} is under or against {name}')
    return errors, owner


# ---------------------------------------------------------------- drawing
P = 24
W, H = 1660, 820
VIEW = {'top': (200, 150), 'bottom': (980, 150)}
COLOR = {'V5': '#d23a2e', 'V3': '#d23a2e', 'P5': '#d23a2e', 'GND': '#1d2125', 'GND2': '#1d2125', 'KG': '#1d2125',
         'SCL': '#2f62b0', 'SDA': '#2f62b0', 'SCL2': '#2f62b0', 'SDA2': '#2f62b0', 'A0': '#7a3fa6', 'A1': '#7a3fa6',
         'A2': '#b0570e', 'A3': '#b0570e', 'KC': '#2e6b30', 'KIN': '#2e6b30', 'KB': '#2e6b30', 'ALRT': '#8a9096'}
o = []
add = o.append


def xy(view, c, r):
    ox, oy = VIEW[view]
    return ox + ((COLS - 1 - c) if view == 'bottom' else c) * P, oy + r * P


def text(x, y, s, cls='t', anchor='start', rot=None, fill=None):
    t = f' transform="rotate({rot} {x:.1f} {y:.1f})"' if rot else ''
    f = f' fill="{fill}"' if fill else ''
    if cls in ('pl', 'smdl'):            # white outline drawn first: cairosvg ignores paint-order
        add(f'<text x="{x:.1f}" y="{y:.1f}" class="{cls} halo" text-anchor="{anchor}"{t}>{escape(s)}</text>')
    add(f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" text-anchor="{anchor}"{t}{f}>{escape(s)}</text>')


def board(view, title):
    x0, y0 = xy(view, 0, 0)
    x1, y1 = xy(view, COLS - 1, ROWS - 1)
    lx, rx = min(x0, x1), max(x0, x1)
    add(f'<rect x="{lx - 0.8 * P:.1f}" y="{y0 - 0.8 * P:.1f}" width="{rx - lx + 1.6 * P:.1f}" '
        f'height="{y1 - y0 + 1.6 * P:.1f}" rx="6" class="pcb"/>')
    text((lx + rx) / 2, y0 - 2.6 * P, title, 'h2', 'middle')
    for c in range(COLS):
        x, _ = xy(view, c, 0)
        text(x, y0 - 1.15 * P, str(c + 1), 'idx', 'middle')
    for c in range(COLS):
        for r in range(ROWS):
            x, y = xy(view, c, r)
            add(f'<circle cx="{x}" cy="{y}" r="7.2" class="pad"/><circle cx="{x}" cy="{y}" r="2.6" class="drill"/>')


def row_letters(view):
    """Drawn last, on a white tag, so the harness wires pass behind them."""
    xa, xb = sorted(xy(view, c, 0)[0] for c in (0, COLS - 1))
    for r in range(ROWS):
        _, y = xy(view, 0, r)
        for x in (xa - 1.15 * P, xb + 1.15 * P):
            add(f'<rect x="{x - 6:.1f}" y="{y - 7:.1f}" width="12" height="14" rx="2" class="bg"/>')
            text(x, y + 3.5, chr(65 + r), 'idx', 'middle')


def barrier(view):
    xa, y0 = xy(view, BARRIER[0] - 0.5, -0.6)
    xb, y1 = xy(view, BARRIER[1] + 0.5, ROWS - 0.4)
    add(f'<rect x="{min(xa, xb):.1f}" y="{y0:.1f}" width="{abs(xb - xa):.1f}" height="{y1 - y0:.1f}" class="gap"/>')
    for c, label in ((CA + 1, 'сторона штатной платы'), (CS + 2, 'сторона Compact')):
        x, y = xy(view, c, ROWS - 1)
        text(x, y + 1.45 * P, label, 'zl', 'middle', fill='#a3281c' if c < CI else '#2e6b30')


def wire_stub(view, label, c, r, net, side):
    x, y = xy(view, c, r)
    left = (side == 'L') == (view == 'top')
    edge = xy(view, 0 if side == 'L' else COLS - 1, r)[0] + (-1 if left else 1) * 1.9 * P
    add(f'<polyline points="{edge:.1f},{y} {x},{y}" class="wire" stroke="{COLOR[net]}"/>')
    add(f'<circle cx="{x}" cy="{y}" r="5" fill="{COLOR[net]}"/>')
    text(edge + (-6 if left else 6), y + 4, label, 's', 'end' if left else 'start')


def top_view():
    board('top', 'Вид сверху: модули, гребёнка, провода жгутов')
    barrier('top')
    for name, c0, r0, c1, r1 in bodies:
        xa, ya = xy('top', c0, r0)
        xb, yb = xy('top', c1, r1)
        cls = 'ads' if name.startswith('ADS') else 'iso'
        add(f'<rect x="{xa:.1f}" y="{ya:.1f}" width="{xb - xa:.1f}" height="{yb - ya:.1f}" rx="4" class="{cls}"/>')
    xa, ya = xy('top', CA + 3.6, R0 + 9.55)
    text(xa, ya, 'ADS1115 · U1', 'mod', 'middle')
    xa, ya = xy('top', (CI + CS) / 2, R0 + 6.8)
    text(xa, ya, 'ISO1540 · U2', 'mod', 'middle')
    xa, ya = xy('top', (CI + CS) / 2, R0 + 5.9)
    text(xa, ya, 'барьер', 'tiny', 'middle', fill='#5c3a8a')
    xa, ya = xy('top', CI + 1.2, R0 - 1.7)
    text(xa, ya, 'сторона 1 · 5 В', 'tiny', 'middle', fill='#fff')
    xa, ya = xy('top', CS - 1.2, R0 - 0.75)
    text(xa, ya, 'сторона 2 · 3,3 В', 'tiny', 'middle', fill='#fff')
    xa, ya = xy('top', CX - 0.42, R0 + 0.55)
    xb, yb = xy('top', CX + 0.42, R0 + 4.45)
    add(f'<rect x="{xa:.1f}" y="{ya:.1f}" width="{xb - xa:.1f}" height="{yb - ya:.1f}" class="hdr"/>')
    for part, pin, c, r, net in pins:
        x, y = xy('top', c, r)
        add(f'<rect x="{x - 4}" y="{y - 4}" width="8" height="8" class="pin"/>')
        if part == 'U1':
            text(x + 9, y + 3.5, pin, 'plw')
        elif part == 'U2':
            text(x + (9 if pin.endswith('1') else -9), y + 3.5, pin, 'plw', 'start' if pin.endswith('1') else 'end')
        else:
            edge = xy('top', COLS - 1, r)[0] + 1.9 * P
            text(edge + 6, y + 3.5, J18[int(pin) - 1], 's')
            add(f'<polyline points="{x + 6},{y} {edge},{y}" class="dup"/>')
    edge = xy('top', COLS - 1, 0)[0] + 1.9 * P
    text(edge + 6, xy('top', CX, R0 + 0.2)[1], 'X3 → Dupont к J18'.replace('→', '·'), 'tiny')
    for w in wires:
        wire_stub('top', *w)
    row_letters('top')


def bottom_view(owner):
    board('bottom', 'Вид снизу (зеркально): перемычки и SMD')
    barrier('bottom')
    for net, pts in runs:
        cells = expand(pts)
        path = ' '.join(f'{x},{y}' for x, y in (xy('bottom', c, r) for c, r in cells))
        add(f'<polyline points="{path}" class="trace" stroke="{COLOR[net]}"/>')
    for part, pin, c, r, net in pins:
        x, y = xy('bottom', c, r)
        add(f'<circle cx="{x}" cy="{y}" r="6.4" class="joint"/>')
        if part == 'U1':
            text(x - 10, y + 3.5, pin, 'pl', 'end')
        elif part == 'U2':
            side1 = pin.endswith('1')
            text(x + (-10 if side1 else 10), y + 3.5, pin, 'pl', 'end' if side1 else 'start')
    for name, value, (pa, _), (pb, _), optional in smd:
        (xa, ya), (xb, yb) = xy('bottom', *pa), xy('bottom', *pb)
        cx, cy = (xa + xb) / 2, (ya + yb) / 2
        w, h = (20, 11) if ya == yb else (11, 20)
        cls = 'smd opt' if optional else 'smd'
        add(f'<rect x="{cx - w / 2:.1f}" y="{cy - h / 2:.1f}" width="{w}" height="{h}" rx="1.5" class="{cls}"/>')
        text(cx + (0 if ya == yb else 3), cy + (3 if ya == yb else 0), name, 'ref', 'middle',
             rot=None if ya == yb else -90)
    (b, _), (e, _), (cp, _) = Q1['B'], Q1['E'], Q1['C']
    (xb, yb), (xe, ye), (xc, yc) = xy('bottom', *b), xy('bottom', *e), xy('bottom', *cp)
    mx, lead = (xb + xe) / 2, (xe - xb) / abs(xe - xb) * 9      # SOT-23 leads 1.9 mm apart, 9.45 px per mm
    add(f'<polyline points="{mx},{yb - 18} {xc},{yc}" class="blob"/>')
    add(f'<rect x="{mx - 14:.1f}" y="{yb - 15:.1f}" width="28" height="12" rx="1.5" class="sot"/>')
    for x in (mx - lead, mx + lead):
        add(f'<rect x="{x - 2.5:.1f}" y="{yb - 4:.1f}" width="5" height="5" class="lead"/>')
    add(f'<rect x="{mx - 2.5:.1f}" y="{yb - 20:.1f}" width="5" height="5" class="lead"/>')
    text(mx - lead, yb + 12, 'B', 'pl', 'middle')
    text(mx + lead, yb + 12, 'E', 'pl', 'middle')
    text(mx + 6, yb - 20, 'C', 'pl')
    text(max(xb, xe) + 14, yb - 5, 'Q1', 'smdl')
    x0, y0 = xy('bottom', COLS - 1, ROWS - 1)
    text(x0 - 0.8 * P, y0 + 2.4 * P, 'C1, C2 — 100 нФ · C3, C4 — 10 нФ NP0 · R5 — 100 кОм 1 % · R7 — 1 кОм · '
         'R8, R9 — 4,7 кОм · Q1 — MMBT3904', 's')
    for w in wires:
        wire_stub('bottom', *w)
    row_letters('bottom')


def legend(y):
    x = 200
    items = [('#d23a2e', '5 В / 3,3 В'), ('#1d2125', 'GND'), ('#2f62b0', 'I²C'), ('#7a3fa6', 'NTC, A0–A1'),
             ('#b0570e', 'кнопки и ручка, A2–A3'), ('#2e6b30', 'ключ SSR')]
    for color, label in items:
        add(f'<polyline points="{x},{y} {x + 34},{y}" class="trace" stroke="{color}"/>')
        text(x + 44, y + 4, label, 's')
        x += 64 + 7.2 * len(label)
    x += 10
    add(f'<rect x="{x}" y="{y - 5.5}" width="20" height="11" rx="1.5" class="smd"/>')
    text(x + 28, y + 4, 'SMD 0805 под платой', 's')
    x += 190
    add(f'<rect x="{x}" y="{y - 5.5}" width="20" height="11" rx="1.5" class="smd opt"/>')
    text(x + 28, y + 4, 'по месту: только если на модуле нет подтяжек', 's')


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
    lines = [
        '1. Под платой: SMD 0805 и Q1, затем перемычки. Длинные ряды — лужёным проводом 0,5 мм с пайкой к каждому',
        f'    пятаку, короткие — каплей припоя. Q1: B и E на соседние пятаки, вывод C каплей на пятак {ref(*Q1["C"][0])}.',
        '2. Сверху: гребёнка X3, затем ADS1115 и ISO1540 на своих штырях.',
        f'3. Провода жгутов сверху в отверстия столбцов {wires[0][1] + 1} и {wires[-1][1] + 1}, у края закрепить стяжкой.',
        f'4. Столбцы {BARRIER[0] + 1}–{BARRIER[1] + 1} под изолятором не трогать. Прозвонить: цепи слева и справа '
        'от барьера',
        '    не соединены, 5 В и GND каждой стороны не замкнуты.',
    ]
    for i, s in enumerate(lines):
        text(x, y + 24 + 17 * i, s, 's')


def render():
    errors, owner = verify()
    if errors:
        sys.exit('layout check failed:\n  ' + '\n  '.join(errors))
    add(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
        'aria-label="Макетная плата отвода NTC 21 на 15 отверстий: слева ADS1115 и входы со штатной платы, в центре '
        'изолятор ISO1540 с барьером, справа гребёнка к J18 и NPN-ключ SSR на J10; вид сверху и зеркальный вид '
        'снизу с перемычками и SMD.">')
    add('''<style>
.t{font:12px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.s{font:11px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.tiny{font:10px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#3b4046}
.idx{font:9.5px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#6b7177}
.pl{font:700 8.5px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.plw{font:700 8.5px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#fff}
.smdl{font:700 11px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.halo{fill:#fff;stroke:#fff;stroke-width:3px;stroke-linejoin:round}
.ref{font:700 8px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.mod{font:700 13px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#fff}
.h1{font:700 21px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.h2{font:700 15px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.zl{font:700 12px "Helvetica Neue",Helvetica,Arial,sans-serif}
.h3{font:700 13px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.bg{fill:#fff}
.pcb{fill:#e3ecd9;stroke:#5d7a4a;stroke-width:1.5}
.pad{fill:#e2c48a;stroke:#a8843f;stroke-width:.8}
.drill{fill:#fff}
.gap{fill:#e8def3;stroke:#7a5aa6;stroke-width:1;stroke-dasharray:5 3;opacity:.9}
.ads{fill:#3d5a80;stroke:#22344d;stroke-width:1.2;opacity:.82}
.iso{fill:#5b4a7a;stroke:#33284a;stroke-width:1.2;opacity:.8}
.hdr{fill:#2c3034;stroke:#111;stroke-width:1}
.pin{fill:#c9a227;stroke:#5c4a10;stroke-width:.8}
.joint{fill:#b9bdc1;stroke:#6f757a;stroke-width:1}
.trace{fill:none;stroke-width:7;stroke-linecap:round;stroke-linejoin:round;opacity:.78}
.wire{fill:none;stroke-width:3;stroke-linecap:round}
.dup{fill:none;stroke:#6b7177;stroke-width:2;stroke-dasharray:4 3}
.smd{fill:#f4f1ea;stroke:#1d2125;stroke-width:1.3}
.opt{stroke-dasharray:3 2;fill:#fff}
.sot{fill:#2c3034}
.lead{fill:#b9bdc1;stroke:#6f757a;stroke-width:.6}
.blob{fill:none;stroke:#9aa0a6;stroke-width:5;stroke-linecap:round}
.shrink{fill:#2c3034;opacity:.25;stroke:#2c3034}
.stock{fill:#efe8dc;stroke:#6b5a3e;stroke-width:1.4}
</style>''')
    add(f'<rect x="0" y="0" width="{W}" height="{H}" class="bg"/>')
    text(30, 40, 'Отвод NTC: раскладка на макетной плате 2,54 мм', 'h1')
    text(30, 64, f'Прототип, не собран. Занято {COLS} × {ROWS} отверстий ({COLS * 2.54:.0f} × {ROWS * 2.54:.0f} мм), '
         'плата с отдельными пятаками, например 5 × 7 см. Буква — ряд, число — столбец, как на виде сверху.', 't')
    top_view()
    bottom_view(owner)
    legend(580)
    tap_inset(200, 635)
    notes(900, 635)
    add('</svg>')
    return '\n'.join(o) + '\n'


ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('--check', action='store_true', help='fail if the layout is broken or the committed SVG is stale')
svg = render()
if ap.parse_args().check:
    if not OUT.exists() or OUT.read_text() != svg:
        sys.exit(f'{OUT.relative_to(REPO)} is stale: run tools/build_ntc_tap_perfboard_svg.py')
    print(f'PASS {OUT.relative_to(REPO)}: nets connected, no shorts, barrier {CS - CI} pitches')
else:
    OUT.write_text(svg)
    print('written', OUT.relative_to(REPO))
