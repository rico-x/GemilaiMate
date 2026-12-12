"""Perfboard layout of the NTC tap and the changeover relays in docs/gemilai-3007-ntc-tap.md.

One description of the board, shared by the assembly drawing (tools/build_ntc_tap_perfboard_svg.py) and the KiCad
board with DRC and 3D renders (tools/build_ntc_tap_perfboard_kicad.py). Single-sided 2.54 mm perfboard: modules,
relays, terminal blocks, headers and harness wires on top, links, SMD parts and all pads underneath.

Coordinates are top-view grid positions in pitches: column 0 on the left, row 0 at the top. A hole is named by its
column letter and row number, e.g. D4.

Zones: stock board (left), Compact (right) and mains (bottom). The grid includes the extra edge rows and
column left by the physical cut. Retained copper islands are checked as intermediate conductors.

Relay pin numbers follow the Omron G2RL datasheet (bottom view: coil 1 and 8, contacts 2-4 and 7-5). The pins sit on a
2.5 mm grid, so their holes are opened to 1.5 mm and the relay floats by up to 0.2 mm.
"""

from heapq import heapify, heappop, heappush
from itertools import product
from math import hypot

PITCH = 2.54
COLS, ROWS = 22, 25                          # active columns A–V, rows 1–25
EDGE_COL = COLS                              # unused right-hand column W
TOP_ROW, BOTTOM_ROW = -1, ROWS + 1           # physical rows 0, 26, 27 are included
EDGE = (-0.5, TOP_ROW - 0.5, EDGE_COL + 0.5, BOTTOM_ROW + 0.5)
WIDTH_MM = (EDGE[2] - EDGE[0]) * PITCH
HEIGHT_MM = (EDGE[3] - EDGE[1]) * PITCH
HOLES = tuple(product(range(EDGE_COL + 1), range(TOP_ROW, BOTTOM_ROW + 1)))
PAD = 2.0                                 # perfboard pad diameter, mm

STOCK = {'V5', 'GND', 'SCL', 'SDA', 'A0', 'A1', 'A2', 'A3', 'ALRT'}
MAINS = {'PNC', 'PC', 'PNO', 'VNC', 'VC', 'VNO', 'HNC', 'HC', 'HNO'}
MAINS_ROW = 16                            # no connected low-voltage copper from this row down
LV_BARRIER = (12, 15, 9)                 # columns M–P, physical rows 0–10 under the isolator
HOT_COLD_GAP = 5                          # pitches between stock-side and Compact-side pads
MAINS_GAP = 5                             # pitches from mains to low-voltage copper
MAINS_NET_GAP = 2                         # pitches between different mains nets: 2 * 2.54 - 2.0 = 3.1 mm
INTERNAL = {'HNO'}                        # joined only inside the relay (K2 pins 4 and 5), nothing connects to it
ISOLATION_GAP_MM = round(HOT_COLD_GAP * PITCH - PAD, 2)
MAINS_TO_LV_MM = round(MAINS_GAP * PITCH - PAD, 2)
MAINS_NET_GAP_MM = round(MAINS_NET_GAP * PITCH - PAD, 2)
SHORT_ISLAND_GAP_MM = 1.5                 # do not count tiny gaps as insulation between islands

# Remove the listed annular pads from a single-sided perfboard. The row number is as
# seen from the top, including row 0. Unlisted unused pads are left as isolated copper.
REMOVE_COPPER = {
     0: 'M-P',
     1: 'M-P',
     2: 'M-P',
     3: 'M-P',
     4: 'M-P',
     5: 'M-P',
     6: 'M-P',
     7: 'M-P',
     8: 'I-P',
     9: 'H-P',
    10: 'G-P',
    11: 'D-N',
    12: 'A-J',
    13: 'A-I',
    14: 'C-H',
    15: 'C E',
    16: 'C E U-W',
    17: 'C-V',
    18: 'E-W',
    19: 'A-W',
    20: 'B-U W',
    21: 'B G N V',
    22: 'A C-F H-M O-V',
    23: 'B G M-N',
    24: 'B-F H-L O-T',
    25: 'G M-N T',
    26: 'G N S U',
    27: 'G N T',
}


def col_name(c):
    return chr(65 + c)


def ref(c, r):
    return f'{col_name(c)}{r + 1}'


# ---------------------------------------------------------------- modules and headers: (part, pin, column, row, net)
ADS = ['VDD', 'GND', 'SCL', 'SDA', 'ADDR', 'ALRT', 'A0', 'A1', 'A2', 'A3']
ADS_NET = ['V5', 'GND', 'SCL', 'SDA', 'GND', 'ALRT', 'A0', 'A1', 'A2', 'A3']
CA, R0 = 3, 0                             # ADS1115 header column, VDD row
CI, CS, CX = 11, 16, 18                   # ISO1540 side 1, side 2, header X3 to J18
pins = [('U1', n, CA, R0 + i, ADS_NET[i]) for i, n in enumerate(ADS)]
pins += [('U2', n + '1', CI, 3 + i, net) for i, (n, net) in enumerate(zip(['VCC', 'SCL', 'SDA', 'GND'],
                                                                               ['V5', 'SCL', 'SDA', 'GND']))]
pins += [('U2', n + '2', CS, 3 + i, net) for i, (n, net) in enumerate(zip(['VCC', 'SCL', 'SDA', 'GND'],
                                                                               ['V3', 'SCL2', 'SDA2', 'GND2']))]
J18 = ['J18.1 3V3', 'J18.5 SCL', 'J18.4 SDA', 'J18.2 GND']
pins += [('X3', str(i + 1), CX, 3 + i, net) for i, net in enumerate(['V3', 'SCL2', 'SDA2', 'GND2'])]
pins += [('X4', '1', 20, 12, 'G5')]                                   # GPIO5 from J18.3
pins += [('JP1', '1', 11, 11, 'P5'), ('JP1', '2', 11, 12, 'PR')]       # jumper on: relays may engage
HEADERS = {'X3': 'J18 · 1×4', 'X4': 'J18.3 · 1×1', 'JP1': 'перемычка · 1×2'}

# ---------------------------------------------------------------- relays
# Pin offsets (columns, rows) from coil pin 1 for a relay standing with the coil at the top. Contacts at 15, 20 and
# 25 mm below the coil land on rows +6, +8, +10.
RELAY_PINS = {'1': (0, 0), '8': (3, 0), '2': (0, 6), '3': (0, 8), '4': (0, 10), '7': (3, 6), '6': (3, 8), '5': (3, 10)}
RELAY_BODY = (-1.0, -2.3 / PITCH, 4.0, 26.7 / PITCH)      # 12.7 x 29 mm around the pins, pin 1 2.3 mm from the end
relays = {
    # G2RL-2: pole 2-3-4 (NC-COM-NO) switches the pump, pole 7-6-5 the brew valve
    'K1': dict(model='G2RL-2', c=5, r=14, nets={'1': 'KD', '8': 'PR', '2': 'PNC', '3': 'PC', '4': 'PNO',
                                                '7': 'VNC', '6': 'VC', '5': 'VNO'}),
    # G2RL-1-E, 16 A: NC 2+7 and COM 3+6 short the heater SSR output while the coil is off
    'K2': dict(model='G2RL-1-E', c=14, r=14, nets={'1': 'PR', '8': 'KD', '2': 'HNC', '3': 'HC', '4': 'HNO',
                                                   '7': 'HNC', '6': 'HC', '5': 'HNO'}),
}

# ---------------------------------------------------------------- mains terminal blocks, 5.08 mm, vertical
# Pluggable header (2EDGV / MSTBVA class) with the plug's wires entering from the top. Pins down a column from (c, r).
# Body of the Phoenix MSTBVA 2,5 model: 8.6 mm across, 3.54 mm past the end pins, flanged side to the left.
TERMINAL_BODY = (-4.8 / PITCH, -3.54 / PITCH, 3.8 / PITCH, 3.54 / PITCH)  # across, along: mm around the pin row
terminals = {
    'X5': dict(c=2, r=20, nets=['PNC', 'PC', 'PNO'],
               labels=['штатный выход помпы', 'помпа', 'RobotDyn LOAD']),
    'X6': dict(c=11, r=20, nets=['VNC', 'VC', 'VNO'],
               labels=['штатный выход клапана', 'клапан пролива', 'выход SSR клапана, J9']),
    'X7': dict(c=20, r=20, nets=['HNC', 'HC'],
               labels=['SSR нагрева, вывод 1/L1', 'SSR нагрева, вывод 2/T1']),
}

# ---------------------------------------------------------------- harness wires soldered from the top
# (label, column, row, net, edge the wire leaves from)
wires = [
    ('5 В PCB-D', 1, R0, 'V5', 'L'),
    ('NTC1 через 10 кОм', 1, R0 + 6, 'A0', 'L'),
    ('NTC2 через 10 кОм', 1, R0 + 7, 'A1', 'L'),
    ('кнопки через 100 кОм', 1, R0 + 8, 'A2', 'L'),
    ('SW через 100 кОм', 1, R0 + 9, 'A3', 'L'),
    ('GND PCB-D', 1, R0 + 4, 'GND', 'L'),
    ('J10.1 +5 В', 21, 7, 'P5', 'R'),
    ('SSR вход +', 21, 8, 'P5', 'R'),
    ('SSR вход −', 21, 9, 'KC', 'R'),
    ('J10.3 IN', 21, 10, 'KIN', 'R'),
    ('J10.2 GND', 21, 11, 'KG', 'R'),
]

# ---------------------------------------------------------------- links under the board: corner points
runs = [
    ('V5', [(1, R0), (CI, R0), (CI, 3)]),
    ('SCL', [(CA, R0 + 2), (8, R0 + 2), (8, 4), (CI, 4)]),
    ('SDA', [(CA, R0 + 3), (7, R0 + 3), (7, 5), (CI, 5)]),
    ('GND', [(CA, R0 + 1), (2, R0 + 1), (2, R0 + 4), (6, R0 + 4), (6, 6), (CI, 6)]),
    ('GND', [(1, R0 + 4), (2, R0 + 4)]),
    ('GND', [(6, 6), (5, 6), (5, R0 + 9)]),
    *((net, [(1, R0 + 6 + i), (4, R0 + 6 + i)]) for i, net in enumerate(('A0', 'A1', 'A2', 'A3'))),
    ('V3', [(CS, 3), (19, 3), (19, 4)]),
    ('SCL2', [(CS, 4), (CX, 4)]),
    ('SDA2', [(CS, 5), (19, 5)]),
    ('GND2', [(CS, 6), (CX, 6)]),
    ('P5', [(21, 8), (21, 7), (16, 7), (16, 11), (11, 11)]),
    ('KC', [(21, 9), (18, 9)]),
    ('KIN', [(21, 10), (19, 10)]),
    ('KG', [(17, 10), (17, 11), (21, 11), (21, 14), (19, 14), (19, 13)]),
    ('G5', [(20, 12), (19, 12)]),
    ('QG', [(18, 12), (18, 14)]),
    ('PR', [(11, 12), (11, 14), (8, 14)]),
    ('PR', [(11, 14), (14, 14), (14, 13), (16, 13)]),
    ('KD', [(5, 14), (5, 15), (18, 15)]),
    ('KD', [(17, 14), (17, 15)]),
    # Bare solid copper at the mains contacts.
    ('PNC', [(2, 20), (5, 20)]), ('PC', [(2, 22), (5, 22)]), ('PNO', [(2, 24), (5, 24)]),
    ('VNC', [(8, 20), (11, 20)]), ('VC', [(8, 22), (11, 22)]), ('VNO', [(8, 24), (11, 24)]),
    ('HNC', [(14, 20), (20, 20)]), ('HC', [(14, 22), (20, 22)]),
]
MAINS_LINK = 'медная жила 1–1,5 мм², пайка к каждому пятаку'

# ---------------------------------------------------------------- SMD parts under the board
# 0805 between neighbouring pads: (ref, value, (pad, net), (pad, net), optional, kind)
smd = [
    *((name, value, ((4, R0 + 6 + i), net), ((5, R0 + 6 + i), 'GND'), False, 'C')
      for i, (name, value, net) in enumerate((
          ('C1', '100 нФ', 'A0'), ('C2', '100 нФ', 'A1'), ('C3', '10 нФ', 'A2'), ('C4', '10 нФ', 'A3')))),
    ('R5', '100 кОм', ((2, R0 + 9), 'A3'), ((2, R0 + 10), 'V5'), False, 'R'),
    ('R7', '1 кОм', ((19, 10), 'KIN'), ((18, 10), 'KB'), False, 'R'),
    ('R9', '4,7 кОм', ((17, 3), 'V3'), ((17, 4), 'SCL2'), True, 'R'),
    ('R8', '4,7 кОм', ((19, 4), 'V3'), ((19, 5), 'SDA2'), True, 'R'),
    ('R10', '100 Ом', ((19, 12), 'G5'), ((18, 12), 'QG'), False, 'R'),
    ('R11', '100 кОм', ((18, 13), 'QG'), ((19, 13), 'KG'), False, 'R'),
    ('R12', '1 МОм', ((CA, 5), 'ALRT'), ((4, 5), 'A3'), False, 'R'),
]
# Insulated wires below the board cross the analog links.
jumpers = [('W2', 'A3', (4, 5), (4, 9)), ('W3', 'V5', (1, 0), (2, 10))]


def jumper_route(a, b):
    return [a, (b[0], a[1]), b] if a[0] != b[0] and a[1] != b[1] else [a, b]

# SMA diode across two pitches, the pad under its body left free: (ref, value, (cathode pad, net), (anode pad, net))
diodes = [('D1', 'SS14', ((16, 13), 'PR'), ((16, 15), 'KD'))]
# SOT-23 under the board: pins 1 and 2 on neighbouring pads of a row, pin 3 bridged with solder to the pad above or
# below pin 1. Seen from the top, pin 1 is right of pin 2 when pin 3 is above it and left of it when below.
sots = {
    'Q1': dict(part='MMBT3904', names=('B', 'E', 'C'), pads=(((18, 10), 'KB'), ((17, 10), 'KG'), ((18, 9), 'KC'))),
    'Q2': dict(part='AO3400A', names=('G', 'S', 'D'), pads=(((18, 14), 'QG'), ((19, 14), 'KG'), ((18, 15), 'KD'))),
}

# ---------------------------------------------------------------- module bodies seen from the top, in pitches
# ADS1115: pin row 1.78 mm from the edge, board 28 x 17 mm; ISO1540: 25.4 x 17.78 mm, header rows 2.54 mm in.
bodies = [('ADS1115 · U1', CA - 1.78 / PITCH, R0 - 2.57 / PITCH, CA + 15.22 / PITCH, R0 + 9 + 2.57 / PITCH),
          ('ISO1540 · U2', CI - 1, 3 - 3.5, CS + 1, 6 + 3.5)]


def relay_pins(name):
    k = relays[name]
    return [(pin, k['c'] + dc, k['r'] + dr, k['nets'][pin]) for pin, (dc, dr) in RELAY_PINS.items()]


def relay_body(name):
    k = relays[name]
    c0, r0, c1, r1 = RELAY_BODY
    return k['c'] + c0, k['r'] + r0, k['c'] + c1, k['r'] + r1


def terminal_pins(name):
    t = terminals[name]
    return [(str(i + 1), t['c'], t['r'] + 2 * i, net) for i, net in enumerate(t['nets'])]


def terminal_body(name):
    t = terminals[name]
    a0, l0, a1, l1 = TERMINAL_BODY
    return t['c'] + a0, t['r'] + l0, t['c'] + a1, t['r'] + 2 * (len(t['nets']) - 1) + l1


def all_bodies():
    out = list(bodies)
    out += [(f'{n} · {relays[n]["model"]}', *relay_body(n)) for n in relays]
    out += [(f'{n} · клеммник', *terminal_body(n)) for n in terminals]
    return out


# ---------------------------------------------------------------- schematic the layout must realise: net -> terminals
schematic = {
    'V5': {'U1.VDD', 'U2.VCC1', 'R5', 'w:5 В PCB-D'},
    'GND': {'U1.GND', 'U1.ADDR', 'U2.GND1', 'C1', 'C2', 'C3', 'C4', 'w:GND PCB-D'},
    'SCL': {'U1.SCL', 'U2.SCL1'}, 'SDA': {'U1.SDA', 'U2.SDA1'},
    'A0': {'U1.A0', 'C1', 'w:NTC1 через 10 кОм'}, 'A1': {'U1.A1', 'C2', 'w:NTC2 через 10 кОм'},
    'A2': {'U1.A2', 'C3', 'w:кнопки через 100 кОм'}, 'A3': {'U1.A3', 'C4', 'R5', 'R12', 'w:SW через 100 кОм'},
    'ALRT': {'U1.ALRT', 'R12'},
    'V3': {'U2.VCC2', 'X3.1', 'R8', 'R9'}, 'SCL2': {'U2.SCL2', 'X3.2', 'R9'},
    'SDA2': {'U2.SDA2', 'X3.3', 'R8'}, 'GND2': {'U2.GND2', 'X3.4'},
    'P5': {'w:J10.1 +5 В', 'w:SSR вход +', 'JP1.1'}, 'KC': {'w:SSR вход −', 'Q1.C'},
    'KIN': {'w:J10.3 IN', 'R7'}, 'KB': {'R7', 'Q1.B'}, 'KG': {'w:J10.2 GND', 'Q1.E', 'Q2.S', 'R11'},
    'G5': {'X4.1', 'R10'}, 'QG': {'R10', 'R11', 'Q2.G'},
    'PR': {'JP1.2', 'K1.8', 'K2.1', 'D1.K'}, 'KD': {'K1.1', 'K2.8', 'D1.A', 'Q2.D'},
    'PNC': {'K1.2', 'X5.1'}, 'PC': {'K1.3', 'X5.2'}, 'PNO': {'K1.4', 'X5.3'},
    'VNC': {'K1.7', 'X6.1'}, 'VC': {'K1.6', 'X6.2'}, 'VNO': {'K1.5', 'X6.3'},
    'HNC': {'K2.2', 'K2.7', 'X7.1'}, 'HC': {'K2.3', 'K2.6', 'X7.2'}, 'HNO': {'K2.4', 'K2.5'},
}


def stripped_pads():
    pads = set()
    for row, ranges in REMOVE_COPPER.items():
        for segment in ranges.split():
            first, _, last = segment.partition('-')
            for column in range(ord(first), ord(last or first) + 1):
                pads.add((column - ord('A'), row - 1))
    return pads


def _copper_gap(a, b):
    return max(0.0, hypot(a[0] - b[0], a[1] - b[1]) * PITCH - PAD)


def _island_gap(a, b):
    gap = _copper_gap(a, b)
    return gap if gap >= SHORT_ISLAND_GAP_MM else 0.0


def _paths_to_islands(source, islands, limit):
    # Count the surface between metal edges, treating each floating copper pad
    # as a zero-length step. The search stops beyond the largest required gap.
    distances = [min(_island_gap(p, q) for q in source) for p in islands]
    work = [(d, i) for i, d in enumerate(distances) if d < limit]
    heapify(work)
    while work:
        cost, i = heappop(work)
        if cost > distances[i]:
            continue
        for j, p in enumerate(islands):
            next_cost = cost + _island_gap(islands[i], p)
            if next_cost < min(limit, distances[j]):
                distances[j] = next_cost
                heappush(work, (next_cost, j))
    return distances


def insulation_distances(owner, stripped):
    # Orthogonal bare links run from pad to pad and are narrower than the pads.
    # Junctions and projections onto those links lie on the same grid.
    islands = sorted(set(HOLES) - owner.keys() - stripped)
    groups = {
        'Stock': [p for p, net in owner.items() if net in STOCK],
        'Compact': [p for p, net in owner.items() if net not in STOCK | MAINS],
        **{net: [p for p, n in owner.items() if n == net] for net in sorted(MAINS)},
    }
    limit = max(ISOLATION_GAP_MM, MAINS_TO_LV_MM, MAINS_NET_GAP_MM)
    minima = {'stock_compact': float('inf'), 'mains_lv': float('inf'), 'mains_mains': float('inf')}
    for name, points in groups.items():
        paths = _paths_to_islands(points, islands, limit)
        for other, target in groups.items():
            if name >= other:
                continue
            distance = min(_copper_gap(p, q) for p in points for q in target)
            for i, path in enumerate(paths):
                if path < min(limit, distance):
                    distance = min(distance, path + min(_island_gap(islands[i], q) for q in target))
            if name in MAINS and other in MAINS:
                kind = 'mains_mains'
            elif name in MAINS or other in MAINS:
                kind = 'mains_lv'
            else:
                kind = 'stock_compact'
            minima[kind] = min(minima[kind], distance)
    return {key: round(value, 3) for key, value in minima.items()}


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


def _dist(a, b):
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5


def verify():
    """Return (errors, owner pad -> net, terminals net -> [(name, pad)])."""
    errors, owner, term = [], {}, {}

    def claim(pad, net, what):
        c, r = pad
        if not (0 <= c < COLS and 0 <= r < ROWS):
            errors.append(f'{what} at {pad} is off the board')
        if owner.setdefault(pad, net) != net:
            errors.append(f'{ref(*pad)}: {what} puts {net} on a pad of {owner[pad]}')

    def terminal(net, name, pad):
        claim(pad, net, name)
        term.setdefault(net, []).append((name, pad))

    for part, pin, c, r, net in pins:
        terminal(net, f'{part}.{pin}', (c, r))
    for name in relays:
        for pin, c, r, net in relay_pins(name):
            terminal(net, f'{name}.{pin}', (c, r))
    for name in terminals:
        for pin, c, r, net in terminal_pins(name):
            terminal(net, f'{name}.{pin}', (c, r))
    for label, c, r, net, _ in wires:
        terminal(net, f'w:{label}', (c, r))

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
    for name, net, a, b in jumpers:
        claim(a, net, name)
        claim(b, net, name)
        parent[find(a)] = find(b)
    for name, _, (pa, na), (pb, nb), _, _ in smd:
        if _dist(pa, pb) != 1:
            errors.append(f'{name}: pads {ref(*pa)} and {ref(*pb)} are not neighbours')
        terminal(na, name, pa)
        terminal(nb, name, pb)
    for name, _, (pk, nk), (pa, na) in diodes:
        if not ((pk[0] == pa[0] and abs(pk[1] - pa[1]) == 2) or (pk[1] == pa[1] and abs(pk[0] - pa[0]) == 2)):
            errors.append(f'{name}: SMA pads {ref(*pk)} and {ref(*pa)} must be two pitches apart in a line')
        terminal(nk, f'{name}.K', pk)
        terminal(na, f'{name}.A', pa)
    for name, q in sots.items():
        (p1, n1), (p2, n2), (p3, n3) = q['pads']
        side = p3[1] - p1[1]
        if p1[1] != p2[1] or abs(p1[0] - p2[0]) != 1 or p3[0] != p1[0] or abs(side) != 1:
            errors.append(f'{name}: pins 1 and 2 must be neighbours in a row, pin 3 above or below pin 1')
        elif p1[0] - p2[0] != (1 if side < 0 else -1):
            errors.append(f'{name}: pin 1 must be {"right" if side < 0 else "left"} of pin 2 seen from the top')
        for label, (p, n) in zip(q['names'], q['pads']):
            terminal(n, f'{name}.{label}', p)
    # pads that must stay empty, checked once every pad is claimed
    for name, _, (pk, _), (pa, _) in diodes:
        mid = ((pk[0] + pa[0]) // 2, (pk[1] + pa[1]) // 2)
        if mid in owner:
            errors.append(f'{name}: pad {ref(*mid)} under the body must stay free')
    for name, q in sots.items():
        (p1, _), (p2, _), (p3, _) = q['pads']
        if (p2[0], p3[1]) in owner:
            errors.append(f'{name}: pad {ref(p2[0], p3[1])} next to pin 3 must stay free')

    for net, want in schematic.items():
        got = {t for t, _ in term.get(net, [])}
        if got != want:
            errors.append(f'{net}: terminals {sorted(got)} differ from schematic {sorted(want)}')
        roots = {find(p) for _, p in term.get(net, [])}
        if len(roots) > 1 and net not in INTERNAL:
            errors.append(f'{net}: split into {len(roots)} pieces')
    extra = set(term) - set(schematic)
    if extra:
        errors.append(f'nets not in the schematic: {sorted(extra)}')

    hot = [p for p, n in owner.items() if n in STOCK]
    mains = [(p, n) for p, n in owner.items() if n in MAINS]
    cold = [p for p, n in owner.items() if n not in STOCK and n not in MAINS]
    gap = min(_dist(a, b) for a in hot for b in cold)
    if gap < HOT_COLD_GAP:
        errors.append(f'stock side comes {gap:.2f} pitches from the Compact side, need {HOT_COLD_GAP}')
    lv = hot + cold
    gap = min(_dist(a, b) for a, _ in mains for b in lv)
    if gap < MAINS_GAP:
        errors.append(f'mains comes {gap:.2f} pitches from low-voltage copper, need {MAINS_GAP}')
    for i, (a, na) in enumerate(mains):
        for b, nb in mains[i + 1:]:
            if na != nb and _dist(a, b) < MAINS_NET_GAP:
                errors.append(f'{ref(*a)} {na} and {ref(*b)} {nb}: mains nets closer than {MAINS_NET_GAP} pitches')
    for p, n in owner.items():
        if p[1] >= MAINS_ROW and n not in MAINS:
            errors.append(f'{ref(*p)} ({n}) is low-voltage copper in the mains zone')
        if LV_BARRIER[0] <= p[0] <= LV_BARRIER[1] and p[1] <= LV_BARRIER[2]:
            errors.append(f'{ref(*p)} ({n}) is inside the isolation gap')

    stripped = stripped_pads()
    for p in stripped - set(HOLES):
        errors.append(f'{ref(*p)}: pad to remove is outside the cut')
    for p in stripped & owner.keys():
        errors.append(f'{ref(*p)}: pad to remove is connected to {owner[p]}')
    strip_first, strip_last, strip_end = LV_BARRIER
    for p in HOLES:
        c, r = p
        if strip_first <= c <= strip_last and r <= strip_end and p not in stripped:
            errors.append(f'{ref(*p)}: copper remaining under the isolation barrier')
    if not errors:
        measured = insulation_distances(owner, stripped)
        for key, minimum in (('stock_compact', ISOLATION_GAP_MM), ('mains_lv', MAINS_TO_LV_MM),
                             ('mains_mains', MAINS_NET_GAP_MM)):
            if measured[key] < minimum:
                errors.append(f'{key}: {measured[key]:.2f} mm through retained copper, need {minimum:.2f} mm')

    every = all_bodies()
    top = [(label, c, r) for label, c, r, _, _ in wires]
    top += [(f'{part}.{pin}', c, r) for part, pin, c, r, _ in pins if part in HEADERS]
    for label, c, r in top:
        for name, c0, r0, c1, r1 in every:
            if c0 - 0.5 < c < c1 + 0.5 and r0 - 0.5 < r < r1 + 0.5:
                errors.append(f'{label} at {ref(c, r)} is under or against {name}')
    for i, (na, a0, b0, a1, b1) in enumerate(every):
        if not (EDGE[0] <= a0 and a1 <= EDGE[2] and EDGE[1] <= b0 and b1 <= EDGE[3]):
            errors.append(f'{na} overhangs the board edge')
        for nb, c0, d0, c1, d1 in every[i + 1:]:
            if a0 < c1 and c0 < a1 and b0 < d1 and d0 < b1:
                errors.append(f'{na} and {nb} overlap')
    return errors, owner, term
