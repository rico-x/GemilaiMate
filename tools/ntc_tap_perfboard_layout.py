"""18x24 isolated-pad study. Coordinates A1..R24 as viewed from the relay side.
Physical model uses nominal edges half a pitch beyond the outer centres.
"""
from heapq import heapify, heappop, heappush
from itertools import product
from math import hypot

PITCH = 2.54

COLS, ROWS = 18,24
EDGE_COL = 17
TOP_ROW,BOTTOM_ROW = 0,23
EDGE = (-0.5, TOP_ROW - 0.5, EDGE_COL + 0.5, BOTTOM_ROW + 0.5)
WIDTH_MM = (EDGE[2] - EDGE[0]) * PITCH
HEIGHT_MM = (EDGE[3] - EDGE[1]) * PITCH
HOLES = tuple(product(range(EDGE_COL + 1), range(TOP_ROW, BOTTOM_ROW + 1)))
PAD = 2.0                                 # perfboard pad diameter, mm

STOCK = {'V5', 'GND', 'SCL', 'SDA', 'A0', 'A1', 'A2', 'A3', 'ALRT'}
MAINS = {'PNC', 'PC', 'PNO', 'VNC', 'VC', 'VNO', 'HNC', 'HC', 'HNO'}

MAINS_ROW = 13
def in_barrier(p):
    return p[0]<=8 and 2<=p[1]<=5
HOT_COLD_GAP = 5                          # pitches between stock-side and Compact-side pads
MAINS_GAP = 5                             # pitches from mains to low-voltage copper
MAINS_NET_GAP = 2                         # pitches between different mains nets: 2 * 2.54 - 2.0 = 3.1 mm
INTERNAL = {'HNO'}                        # joined only inside the relay (K2 pins 4 and 5), nothing connects to it
ISOLATION_GAP_MM = round(HOT_COLD_GAP * PITCH - PAD, 2)
MAINS_TO_LV_MM = round(MAINS_GAP * PITCH - PAD, 2)
MAINS_NET_GAP_MM = round(MAINS_NET_GAP * PITCH - PAD, 2)
SHORT_ISLAND_GAP_MM = 1.5                 # do not count tiny gaps as insulation between islands

def col_name(c):
    return chr(65 + c)


def ref(c, r):
    return f'{col_name(c)}{r + 1}'


# ---------------------------------------------------------------- modules and headers: (part, pin, column, row, net)
ADS = ['VDD', 'GND', 'SCL', 'SDA', 'ADDR', 'ALRT', 'A0', 'A1', 'A2', 'A3']
ADS_NET = ['V5', 'GND', 'SCL', 'SDA', 'GND', 'ALRT', 'A0', 'A1', 'A2', 'A3']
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

wires = [
    ('5 В PCB-D', 1, 0, 'V5', 'L'),
    ('NTC1 через 10 кОм', 1, 0 + 6, 'A0', 'L'),
    ('NTC2 через 10 кОм', 1, 0 + 7, 'A1', 'L'),
    ('кнопки через 100 кОм', 1, 0 + 8, 'A2', 'L'),
    ('SW через 100 кОм', 1, 0 + 9, 'A3', 'L'),
    ('GND PCB-D', 1, 0 + 4, 'GND', 'L'),
    ('J10.1 +5 В', 21, 7, 'P5', 'R'),
    ('SSR вход +', 21, 8, 'P5', 'R'),
    ('SSR вход −', 21, 9, 'KC', 'R'),
    ('J10.3 IN', 21, 10, 'KIN', 'R'),
    ('J10.2 GND', 21, 11, 'KG', 'R'),
]

# ---------------------------------------------------------------- SMD parts under the board
# 0805 between neighbouring pads: (ref, value, (pad, net), (pad, net), optional, kind)
smd = [
    *((name, value, ((4, 0 + 6 + i), net), ((5, 0 + 6 + i), 'GND'), False, 'C')
      for i, (name, value, net) in enumerate((
          ('C1', '100 нФ', 'A0'), ('C2', '100 нФ', 'A1'), ('C3', '10 нФ', 'A2'), ('C4', '10 нФ', 'A3')))),
    ('R5', '100 кОм', ((2, 0 + 9), 'A3'), ((2, 0 + 10), 'V5'), False, 'R'),
    ('R7', '1 кОм', ((19, 10), 'KIN'), ((18, 10), 'KB'), False, 'R'),
    ('R9', '4,7 кОм', ((17, 3), 'V3'), ((17, 4), 'SCL2'), True, 'R'),
    ('R8', '4,7 кОм', ((19, 4), 'V3'), ((19, 5), 'SDA2'), True, 'R'),
    ('R10', '100 Ом', ((19, 12), 'G5'), ((18, 12), 'QG'), False, 'R'),
    ('R11', '100 кОм', ((18, 13), 'QG'), ((19, 13), 'KG'), False, 'R'),
    ('R12', '1 МОм', ((3, 5), 'ALRT'), ((4, 5), 'A3'), False, 'R'),
]
sots = {
    'Q1': dict(part='MMBT3904', names=('B', 'E', 'C'), pads=(((18, 10), 'KB'), ((17, 10), 'KG'), ((18, 9), 'KC'))),
    'Q2': dict(part='AO3400A', names=('G', 'S', 'D'), pads=(((18, 14), 'QG'), ((19, 14), 'KG'), ((18, 15), 'KD'))),
}

def relay_pins(name):
    k = relays[name]
    return [(pin, k['c'] + dc, k['r'] + dr, k['nets'][pin]) for pin, (dc, dr) in RELAY_PINS.items()]


def relay_body(name):
    k = relays[name]
    c0, r0, c1, r1 = RELAY_BODY
    return k['c'] + c0, k['r'] + r0, k['c'] + c1, k['r'] + r1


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


def verify_original():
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
        if in_barrier(p):
            errors.append(f'{ref(*p)} ({n}) is inside the isolation gap')

    stripped = stripped_pads()
    for p in stripped - set(HOLES):
        errors.append(f'{ref(*p)}: pad to remove is outside the cut')
    for p in stripped & owner.keys():
        errors.append(f'{ref(*p)}: pad to remove is connected to {owner[p]}')

    for p in HOLES:
        c, r = p
        if in_barrier(p) and p not in stripped:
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
def p(s):
    return ord(s[0])-65, int(s[1:])-1

pins=[('U1',name,7+i,1,ADS_NET[i]) for i,name in enumerate(ADS)]
for i,s in enumerate(('VCC','SCL','SDA','GND')):
    n=['V3','SCL2','SDA2','GND2'][i]
    pins.extend([('U2',s+'1',6-i,1,['V5','SCL','SDA','GND'][i]),('U2',s+'2',6-i,6,n),('X3',str(i+1),6-i,8,n)])
pins += [('X4','1',*p('J12'),'G5'),('JP1','1',*p('H9'),'P5'),('JP1','2',*p('H10'),'PR')]
bodies = [('ADS1115',7-2.57/PITCH,1-1.78/PITCH,16+2.57/PITCH,1+15.22/PITCH),('ISO1540',-.5,0,9.5,7)]
for k,pos in zip(relays,['E12','N10']):
    relays[k].update(zip(['c','r'],p(pos)))
for k,pos,angle in zip(terminals,['B18','K18','O23'],[-90,90,0]):
    x,y=p(pos)
    terminals[k].update(c=x,r=y,deg=angle)
def terminal_pins(name):
    t=terminals[name]
    return [(str(i+1),t['c']+(2*i if t['deg']==0 else 0),t['r']+(2*i if t['deg'] else 0),n) for i,n in enumerate(t['nets'])]
def terminal_body(name):
    t=terminals[name]
    x,y=t['c'],t['r']
    a,l,b,h=TERMINAL_BODY
    if t['deg']==-90: a,b=-b,-a
    if not t['deg']: return x+l,y+a,x+2+h,y+b
    return x+a,y+l,x+b,y+4+h
def all_bodies():
    return [bodies[1]]+[(k,*relay_body(k)) for k in relays]+[(k,*terminal_body(k)) for k in terminals]
wires=[(l,*p(s),net,'U') for (l,_,_,net,d),s in zip(wires,'L3 N3 O3 P3 Q3 L5 I9 J10 C10 C12 B11'.split())]
smdloc=dict(C1='N4 N5',C2='O4 O5',C3='P4 P5',C4='Q4 Q5',R5='L4 L3',R12='M3 M4',
             R7='D11 C11',R10='J11 K11',R11='K10 L10',R8='F10 E10',R9='G8 F8')
smd=[(k,v,(p(smdloc[k].split()[0]),a),(p(smdloc[k].split()[1]),b),o,t) for k,v,(_,a),(_,b),o,t in smd]
diodes=[('D1','SS14',(p('N11'),'PR'),(p('P11'),'KD'))]
for k,ss in zip(sots,['C11 B11 C10','K11 L11 K12']):
    sots[k]['pads']=tuple((p(s),n) for s,(_,n) in zip(ss.split(),sots[k]['pads']))
runs=[]
for line in """
V5 G2 H2
GND L5 Q5
ALRT M2 M3
A0 N2 N4
A1 O2 O4
A2 P2 P4
A3 Q2 Q4
A3 L4 M4
GND2 D7 D9
SDA2 E7 E10
SCL2 F7 F9
V3 G7 G10 F10
P5 H9 I9 I10 J10
KIN D11 D12 C12
PR H10 H12 I12
PR N10 N11
KD E12 E13 I13
KD P11 Q11 Q10
G5 J12 J11
QG K10 K11
KG L10 L11
PNC B18 E18
PC B20 E20
PNO B22 E22
VNC H18 K18
VC H20 K20
VNO H22 K22
HNC N16 Q16
HC N18 Q18
""".strip().splitlines():
    n,*pts=line.split()
    runs.append((n,list(map(p,pts))))
paths={}
jumpers=[]
for i,line in enumerate("""
GND D2 D1 I1 I2
SDA E2 E1 K1 K2
SCL F2 F1 J1 J2
V5 H2 H3 L3
GND I2 I1 L1 L2
GND L2 M2 M5 L5
A3 M4 Q4
KG B11 L11 L10
PR I12 I11 N11
KD I13 J13 J12 K12
KD K12 L12 L11 P11
HNC O16 O23
HC P18 P22 Q22 Q23
""".strip().splitlines(),2):
    n,*ss=line.split()
    pts=tuple(map(p,ss))
    if i==4: pts=(pts[0],(5,.55),(9,.55),pts[-1])
    if i==5: pts=(pts[0],(7,1.4),(10,1.4),(10,2),pts[-1])
    paths[pts[0],pts[-1]]=pts
    jumpers.append(('W'+str(i),n,pts[0],pts[-1]))
def jumper_route(a,b):
    return paths[a,b]
def stripped_pads():
    return {p(s) for s in STRIP}
STRIP="""


A3 B3 C3 D3 E3 F3 G3 H3 I3
A4 B4 C4 D4 E4 F4 G4 H4 I4 J4
A5 B5 C5 D5 E5 F5 G5 H5 I5 J5 K5
A6 B6 C6 D6 E6 F6 G6 H6 I6 J6 K6 L6 M6 N6 O6 P6 Q6 R6
H7 I7 J7 K7 L7 M7 N7 O7 P7 Q7 R7
I8 J8 K8 L8 M8 N8 O8 P8 Q8 R8
J9 K9 L9 M9 N9 O9 P9 Q9 R9


L12 M12 N12 O12 P12 Q12 R12
A13 B13 C13 D13 J13 K13 L13 M13 N13 O13 P13 Q13 R13
D14 E14 F14 G14 H14 I14 J14 K14 L14 M14 N14 O14 P14 Q14 R14
A15 B15 C15 D15 E15 F15 G15 H15 I15 J15 K15 L15 M15 N15 O15 P15 Q15 R15
A16 B16 C16 D16 E16 F16 G16 H16 I16 J16 K16 L16 M16
A17 B17 C17 D17 E17 F17 G17 H17 I17 J17 K17 L17 M17 N17 O17 P17 Q17 R17
F18 M18
A19 B19 C19 D19 E19 F19 G19 H19 I19 J19 K19 L19 M19 N19 O19 P19 Q19 R19
G20 L20 M20
A21 B21 C21 D21 E21 F21 G21 H21 I21 J21 K21 L21 N21
G22 L22 N22 O22 P22 Q22 R22
G23 L23 M23 N23 P23
G24 L24 O24 P24
""".split()
def verify():
    e,owner,term=verify_original()
    x0,y0,x1,y1=bodies[0][1:]
    assert EDGE[0]<=x0<x1<=EDGE[2] and EDGE[1]<=y0<y1<=EDGE[3]
    assert len(set((x,y) for _,_,x,y,_ in pins))==len(pins)
    return e,owner,term
wire_depth={'W2':2.35,'W3':3.3,'W4':4.3,'W5':3.3,'W6':5.3,'W7':3.35,'W8':2.4,'W9':3.35,'W10':4.35,'W11':3.20,'W12':5.4,'W13':7.6,'W14':5.3}
