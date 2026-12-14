"""KiCad 10 engineering study, 18 by 24 holes. Soldered leads use virtual jumper pads at existing joints."""
import os
import argparse, json, math, re, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ntc_tap_perfboard_layout as L  # noqa: E402
import pcbnew  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / 'hardware/ntc-tap-perfboard'
NAME = 'ntc-tap-perfboard'
P = L.PITCH
X0, Y0 = 100.0, 60.0          # hole A1 on the sheet, mm
LIB = '${KICAD10_3DMODEL_DIR}'
PRJ = '${KIPRJMOD}/3d'
DRILL, DRILL_BIG, PAD = 1.0, 1.5, L.PAD
LV_TRACK, MAINS_TRACK = 0.8, 1.5
NET_COLOR = {'V5': '#d23a2e', 'P5': '#d23a2e', 'GND': '#1d2125', 'KG': '#1d2125', 'A0': '#7a3fa6', 'A1': '#7a3fa6',
             'A2': '#b0570e', 'A3': '#b0570e', 'KC': '#2e6b30', 'KIN': '#2e6b30'}

board = None                   # set in main()
nets = {}


# ---------------------------------------------------------------- helpers
def mm(v):
    return pcbnew.FromMM(v)


def V(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def hole_xy(c, r):
    return X0 + c * P, Y0 + r * P


def layers(*ids):
    ls = pcbnew.LSET()
    for i in ids:
        ls.AddLayer(i)
    return ls


def shape(pad, kind, w, h=None):
    size = V(w, h if h is not None else w)
    try:
        pad.SetShape(pcbnew.F_Cu, kind)
        pad.SetSize(pcbnew.F_Cu, size)
    except TypeError:
        pad.SetShape(kind)
        pad.SetSize(size)


def footprint(ref, value, x, y, fpid):
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference(ref)
    fp.SetValue(value)
    fp.SetFPID(pcbnew.LIB_ID('ntc_tap', fpid))
    fp.SetPosition(V(x, y))
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)
    fp.SetBoardOnly(True)
    return fp


def add_pad(fp, number, lx, ly, kind, net=None, drill=DRILL, size=PAD):
    """Represent both faces, stripped locations, and contacts on mechanically opened holes."""
    if kind=='tht' and drill==DRILL_BIG:
        # After reaming, treat the upper annulus as unconnected. The safety envelope still includes the full ring.
        add_pad(fp,'',lx,ly,'hole',drill=drill)
        add_pad(fp,'',lx,ly,'front',None)
        kind='bottom'
    p = pcbnew.PAD(fp)
    p.SetNumber(number)
    if kind=='tht':
        p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        shape(p, pcbnew.PAD_SHAPE_CIRCLE,size)
        p.SetDrillSize(V(drill,drill))
        p.SetLayerSet(pcbnew.PAD.PTHMask())
    elif kind=='front':
        p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
        shape(p,pcbnew.PAD_SHAPE_CIRCLE,size)
        p.SetLayerSet(layers(pcbnew.F_Cu,pcbnew.F_Mask))
    elif kind == 'bottom':
        p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
        shape(p, pcbnew.PAD_SHAPE_CIRCLE, size)
        p.SetLayerSet(layers(pcbnew.B_Cu, pcbnew.B_Mask))
    elif kind == 'hole':
        p.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
        shape(p, pcbnew.PAD_SHAPE_CIRCLE, drill)
        p.SetDrillSize(V(drill, drill))
        p.SetLayerSet(layers(pcbnew.F_Mask, pcbnew.B_Mask))
    else:                                  # SMD on the front before the footprint is flipped to the bottom
        p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
        shape(p, pcbnew.PAD_SHAPE_CIRCLE, 1.2)
        p.SetLayerSet(layers(pcbnew.F_Cu, pcbnew.F_Mask))
    p.SetFPRelativePosition(V(lx, ly))
    if net:
        p.SetNet(nets[net])
    fp.Add(p)
    return p


def model(fp, path, dx=0.0, dy=0.0, dz=0.0, rz=0.0):
    m = pcbnew.FP_3DMODEL()
    m.m_Filename = path
    m.m_Offset = pcbnew.VECTOR3D(dx, -dy, dz)
    m.m_Rotation = pcbnew.VECTOR3D(0, 0, rz)
    m.m_Scale = pcbnew.VECTOR3D(1, 1, 1)
    fp.Add3DModel(m)


expected = []                              # (ref, pad number, x, y): absolute pad centres to check after placement


def expect(ref, number, c, r):
    expected.append((ref, number, *hole_xy(c, r)))


# ---------------------------------------------------------------- VRML shapes, 1 unit = 0.1 in
def rgb(hexcolor):
    return tuple(int(hexcolor[i:i + 2], 16) / 255 for i in (1, 3, 5))


def vrml_shape(geometry, color, at, rotation=None):
    x, y, z = (v / P for v in at)
    rot = f' rotation {rotation}' if rotation else ''
    r, g, b = color
    return (f'Transform {{ translation {x:.4f} {-y:.4f} {z:.4f}{rot} children [ Shape {{ appearance Appearance {{ '
            f'material Material {{ diffuseColor {r:.3f} {g:.3f} {b:.3f} specularColor 0.2 0.2 0.2 shininess 0.3 }} }} '
            f'geometry {geometry} }} ] }}')


def box(x0, y0, x1, y1, z0, z1, color):
    g = f'Box {{ size {abs(x1 - x0) / P:.4f} {abs(y1 - y0) / P:.4f} {abs(z1 - z0) / P:.4f} }}'
    return vrml_shape(g, color, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))


def rod(a, b, radius, color, sides=8):
    """Wire from a to b, (x, y, z) in footprint mm with y down, along one axis: an octagonal prism, since the KiCad
    VRML reader takes boxes and face sets but no cylinders."""
    axis = next(i for i in range(3) if a[i] != b[i])
    u, v = [i for i in range(3) if i != axis]
    ring = []
    for end in (a, b):
        for k in range(sides):
            q = list(end)
            q[u] += radius * math.cos(2 * math.pi * (k + 0.5) / sides)
            q[v] += radius * math.sin(2 * math.pi * (k + 0.5) / sides)
            ring.append(q)
    pts = ', '.join(f'{x / P:.4f} {-y / P:.4f} {z / P:.4f}' for x, y, z in ring)
    faces = [f'{k} {(k + 1) % sides} {sides + (k + 1) % sides} {sides + k} -1' for k in range(sides)]
    faces.append(' '.join(str(k) for k in reversed(range(sides))) + ' -1')
    faces.append(' '.join(str(sides + k) for k in range(sides)) + ' -1')
    g = (f'IndexedFaceSet {{ solid FALSE creaseAngle 1.0 coord Coordinate {{ point [ {pts} ] }} '
         f'coordIndex [ {" ".join(faces)} ] }}')
    return vrml_shape(g, color, (0, 0, 0))


def write_vrml(name, shapes):
    (OUT / '3d').mkdir(parents=True, exist_ok=True)
    (OUT / '3d' / name).write_text('#VRML V2.0 utf8\n' + '\n'.join(shapes) + '\n')
    return f'{PRJ}/{name}'


# ---------------------------------------------------------------- parts on top
def module_body(name, anchor, color, chip):
    """Module board on its 2.54 mm header spacer, footprint-local mm."""
    label, c0, r0, c1, r1 = next(b for b in L.bodies if b[0].startswith(name))
    ac, ar = anchor
    x0, y0, x1, y1 = (c0 - ac) * P, (r0 - ar) * P, (c1 - ac) * P, (r1 - ar) * P
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    cw, ch = chip
    # Nominal connector envelopes, not manufacturer-specific solid models.
    lower = name == 'ADS1115'
    z = -16.1 if lower else 11.04
    sign = -1 if lower else 1
    shapes = [box(x0,y0,x1,y1,z,z+sign*1.6,color),
              box(cx-cw/2,cy-ch/2,cx+cw/2,cy+ch/2,z+sign*1.6,z+sign*2.86,(.08,.08,.09))]
    if lower and os.getenv("U1_REMOVED"): shapes=[]
    black=(.105,.118,.145)
    gold=(.91,.73,.34)
    for k,pin,c,r,n in L.pins:
        if k != ('U1' if lower else 'U2'): continue
        x,y=(c-ac)*P,(r-ar)*P
        def block(w,a,b):
            return box(x-w/2,y-w/2,x+w/2,y+w/2,a,b,black if w>1 else gold)
        if lower and os.getenv('U1_REMOVED'):
            shapes.extend([block(2.5,0,2.54),block(.64,2.54,-12.6)])
        elif lower:
            shapes.extend([block(2.5,0,2.54),block(.64,2.54,-12.6),block(2.5,z,z+8.5),block(.64,z,z-2.6)])
        else:
            shapes.extend([block(2.5,0,8.5),block(.64,-2.8,0),block(2.5,8.5,z),block(.64,z,z+2.6)])
    return shapes


def place_modules():
    u1 = [(pin, c, r, net) for part, pin, c, r, net in L.pins if part == 'U1']
    c0, r0 = u1[0][1], u1[0][2]
    fp = footprint('U1', 'ADS1115 module', *hole_xy(c0, r0), 'ADS1115_module')
    for pin, c, r, net in u1:
        add_pad(fp, pin, (c - c0) * P, (r - r0) * P, 'tht', net)
        expect('U1', pin, c, r)
    model(fp, write_vrml('ads1115.wrl', module_body('ADS1115', (c0, r0), (0.10, 0.28, 0.62), (3.0, 3.0))))
    board.Add(fp)

    u2 = [(pin, c, r, net) for part, pin, c, r, net in L.pins if part == 'U2']
    c0, r0 = u2[0][1], u2[0][2]
    fp = footprint('U2', 'ISO1540 module', *hole_xy(c0, r0), 'ISO1540_module')
    for pin, c, r, net in u2:
        add_pad(fp, pin, (c - c0) * P, (r - r0) * P, 'tht', net)
        expect('U2', pin, c, r)
    model(fp, write_vrml('iso1540.wrl', module_body('ISO1540', (c0, r0), (0.13, 0.12, 0.30), (5.0, 4.0))))
    board.Add(fp)


def place_headers():
    for ref in L.HEADERS:
        hp = [(pin, c, r, net) for part, pin, c, r, net in L.pins if part == ref]
        c0, r0 = hp[0][1], hp[0][2]
        fp = footprint(ref, L.HEADERS[ref], *hole_xy(c0, r0), f'Header_1x{len(hp):02d}')
        for pin, c, r, net in hp:
            add_pad(fp, pin, (c - c0) * P, (r - r0) * P, 'tht', net)
            expect(ref, pin, c, r)
        model(fp, f'{LIB}/Connector_PinHeader_2.54mm.3dshapes/PinHeader_1x{len(hp):02d}_P2.54mm_Vertical.step')
        if ref=='X3': fp.Models()[-1].m_Rotation=pcbnew.VECTOR3D(0,0,90)
        if ref == 'JP1':                   # jumper cap: relays may engage
            model(fp, write_vrml('jumper.wrl', [box(-1.25, -1.27, 1.25, 3.81, 2.6, 8.6, (0.06, 0.06, 0.07))]))
        board.Add(fp)


def place_relays():
    for ref, k in L.relays.items():
        fp = footprint(ref, k['model'], *hole_xy(k['c'], k['r']), f'Relay_Omron_{k["model"]}')
        number = {'7': '2', '6': '3', '5': '4'} if k['model'] == 'G2RL-1-E' else {}
        for pin, c, r, net in L.relay_pins(ref):
            add_pad(fp, number.get(pin, pin), (c - k['c']) * P, (r - k['r']) * P, 'tht', net, DRILL_BIG)
            expect(ref, number.get(pin, pin), c, r)
        if number:
            fp.SetDuplicatePadNumbersAreJumpers(True)   # G2RL-1-E: pins 2+7, 3+6, 4+5 joined inside
        # the model lies along x: turned to the footprint, coil at the top. Pins 7.5 mm apart and 15/20/25 mm from the
        # coil, the grid holes 7.62 and 15.24/20.32/25.4 mm: the relay sits centred on its holes
        model(fp, f'{LIB}/Relay_THT.3dshapes/Relay_DPDT_Omron_G2RL.step', dx=0.06, dy=0.2, rz=90)
        board.Add(fp)


def place_terminals():
    for ref, t in L.terminals.items():
        n = len(t['nets'])
        rev=t['deg']==90
        ax,ay=(t['c'], t['r']+(2*(n-1) if rev else 0))
        fp=footprint(ref,f'5.08 mm {n}P vertical',*hole_xy(ax,ay),f'Terminal_1x{n:02d}_P5.08mm')
        for pin,c,r,net in L.terminal_pins(ref):
            add_pad(fp,pin,(abs(c-ax)+abs(r-ay))*P,0,'tht',net,DRILL_BIG)
            expect(ref,pin,c,r)
        model(fp, f'{LIB}/Connector_Phoenix_MSTB.3dshapes/'
                  f'PhoenixContact_MSTBVA_2,5_{n}-G-5,08_1x{n:02d}_P5.08mm_Vertical.step')
        fp.SetOrientationDegrees(t['deg'])
        board.Add(fp)


# ---------------------------------------------------------------- parts under the board
NATIVE = {   # pad offsets of the library footprint the 3D model belongs to
    'R': {'1': (-0.9125, 0), '2': (0.9125, 0)},
    'C': {'1': (-0.9125, 0), '2': (0.9125, 0)},
    'D': {'1': (-2.0, 0), '2': (2.0, 0)},
    'Q': {'1': (-0.9375, -0.95), '2': (-0.9375, 0.95), '3': (0.9375, 0)},
}
MODEL = {'R': 'Resistor_SMD.3dshapes/R_0805_2012Metric.step', 'C': 'Capacitor_SMD.3dshapes/C_0805_2012Metric.step',
         'D': 'Diode_SMD.3dshapes/D_SMA.step', 'Q': 'Package_TO_SOT_SMD.3dshapes/SOT-23.step'}


def rot(v, deg):
    """KiCad rotation on screen axes (y down), positive counter-clockwise as seen."""
    a = math.radians(deg)
    x, y = v
    return x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)


def place_bottom(ref, value, kind, pins, centre):
    """pins: {number: ((c, r), net)}; centre: body centre in board mm. The footprint is built mirrored on the front,
    turned to match the library pads and flipped, so its pads land on the grid and its model under the board."""
    target = {n: (hole_xy(*cr)[0] - centre[0], hole_xy(*cr)[1] - centre[1]) for n, (cr, _) in pins.items()}
    mirrored = {n: (-x, y) for n, (x, y) in target.items()}
    best = None
    for deg in (0, 90, 180, 270):
        local = {n: rot(v, -deg) for n, v in mirrored.items()}
        score = sum(local[n][0] * NATIVE[kind][n][0] + local[n][1] * NATIVE[kind][n][1] for n in local)
        nearest = all(min(NATIVE[kind], key=lambda m: math.dist(local[n], NATIVE[kind][m])) == n for n in local)
        if nearest and (best is None or score > best[0]):
            best = (score, deg, local)
    if best is None:
        sys.exit(f'{ref}: no rotation puts the library pins on the grid pads')
    _, deg, local = best
    fp = footprint(ref, value, *centre, {'R': 'R_0805', 'C': 'C_0805', 'D': 'D_SMA', 'Q': 'SOT-23'}[kind])
    for n, (x, y) in local.items():
        add_pad(fp, n, x, y, 'smd', pins[n][1])
        expect(ref, n, *pins[n][0])
    model(fp, f'{LIB}/{MODEL[kind]}')
    fp.SetOrientationDegrees(deg)
    fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    board.Add(fp)


def place_smd():
    for name, value, (pa, na), (pb, nb), _, kind in L.smd:
        a, b = hole_xy(*pa), hole_xy(*pb)
        place_bottom(name, value, kind, {'1': (pa, na), '2': (pb, nb)}, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))
    for name, value, (pk, nk), (pa, na) in L.diodes:
        a, b = hole_xy(*pk), hole_xy(*pa)
        place_bottom(name, value, 'D', {'1': (pk, nk), '2': (pa, na)}, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))
    for name, q in L.sots.items():
        (p1, n1), (p2, n2), (p3, n3) = q['pads']
        a, b, c = hole_xy(*p1), hole_xy(*p2), hole_xy(*p3)
        side = 1 if c[1] > a[1] else -1    # leads 1 and 2 on their row, body towards pin 3 by the lead length
        place_bottom(name, q['part'], 'Q', {'1': (p1, n1), '2': (p2, n2), '3': (p3, n3)},
                     ((a[0] + b[0]) / 2, a[1] + side * 0.95))


# ---------------------------------------------------------------- perfboard, links, harness, outline
def place_perfboard(owner, used):
    fp = footprint('PB1', 'perfboard 2.54 mm, double-sided', *hole_xy(0, 0), 'Perfboard')
    stripped = L.stripped_pads()
    for c, r in L.HOLES:
        if (c, r) in used:
            continue
        kind = 'hole' if (c, r) in stripped else 'tht'
        add_pad(fp, L.ref(c, r), c * P, r * P, kind, owner.get((c, r)))
    board.Add(fp)


def place_jumpers():
    # The two ends are soldered to existing copper, with no second drilling.
    for ref,net,a,b in L.jumpers:
        fp=footprint(ref,'Insulated wire soldered onto existing pads',*hole_xy(*a),'Insulated_jumper')
        dx,dy=(b[0]-a[0])*P,(b[1]-a[1])*P
        add_pad(fp,'1',0,0,'bottom',net,size=1.1)
        add_pad(fp,'1',dx,dy,'bottom',net,size=1.1)
        fp.SetDuplicatePadNumbersAreJumpers(True)
        expect(ref,'1',*a)
        expect(ref,'1',*b)
        power=net in L.MAINS
        color=rgb('#ac4823' if power else '#69459e')
        z=-1.60-L.wire_depth[ref]
        route=[((x-a[0])*P,(y-a[1])*P,z) for x,y in L.jumper_route(a,b)]
        lead=2 if power else 0
        route=[(0,0,-1.6-lead),*route,(dx,dy,-1.6-lead)]
        tips=[rod((x,y,-1.60),(x,y,-1.60-lead),.67,(.72,.72,.68)) for x,y in [(0,0),(dx,dy)]] if power else []
        model(fp,write_vrml('jumper-'+ref+'.wrl',[rod(u,v,1.3 if power else .35,color) for u,v in zip(route,route[1:])]+tips))
        board.Add(fp)


def place_links():
    for net, pts in L.runs:
        width = MAINS_TRACK if net in L.MAINS else LV_TRACK
        for a, b in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(V(*hole_xy(*a)))
            t.SetEnd(V(*hole_xy(*b)))
            t.SetWidth(mm(width))
            t.SetLayer(pcbnew.B_Cu)
            t.SetNet(nets[net])
            board.Add(t)


def place_harness():
    """Harness wires soldered from the top, bent along the board to its edge."""
    shapes = []
    for label, c, r, net, side in L.wires:
        x, y = c * P, r * P
        end = L.EDGE[0] * P - 8 if side == 'L' else L.EDGE[2] * P + 8
        color = rgb(NET_COLOR[net])
        # Short lead stubs, no assumption about loom routing outside this carrier.
        shapes.append(rod((x,y,0),(x,y,8),.64,color))
    fp = footprint('W1', 'harness wires', *hole_xy(0, 0), 'Harness')
    model(fp, write_vrml('harness.wrl', shapes))
    board.Add(fp)


def outline():
    left, top, right, bottom = L.EDGE
    shape = pcbnew.PCB_SHAPE(board)
    shape.SetShape(pcbnew.SHAPE_T_RECT)
    shape.SetStart(V(*hole_xy(left, top)))
    shape.SetEnd(V(*hole_xy(right, bottom)))
    shape.SetLayer(pcbnew.Edge_Cuts)
    shape.SetWidth(mm(0.1))
    board.Add(shape)


def text(s, x, y):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(V(x, y))
    t.SetLayer(pcbnew.F_SilkS)
    t.SetTextSize(V(0.8, 0.8))
    t.SetTextThickness(mm(0.12))
    board.Add(t)


# ---------------------------------------------------------------- project: stackup, net classes, rules
STACKUP = '''	(setup
		(stackup
			(layer "F.SilkS" (type "Top Silk Screen") (color "White"))
			(layer "F.Paste" (type "Top Solder Paste"))
			(layer "F.Mask" (type "Top Solder Mask") (color "#00000000") (thickness 0.01))
			(layer "F.Cu" (type "copper") (thickness 0.035))
			(layer "dielectric 1" (type "core") (color "FR4 natural") (thickness 1.51) (material "FR4")
				(epsilon_r 4.5) (loss_tangent 0.02))
			(layer "B.Cu" (type "copper") (thickness 0.035))
			(layer "B.Mask" (type "Bottom Solder Mask") (color "#00000000") (thickness 0.01))
			(layer "B.Paste" (type "Bottom Solder Paste"))
			(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))
			(copper_finish "HAL lead-free")
			(dielectric_constraints no)
		)
'''

RULES = f'''(version 1)
# A perfboard hole is drilled through its own pad and the links run over holes of their net.
(rule "perfboard holes"
 (condition "A.Pad_Type == 'NPTH, mechanical' || B.Pad_Type == 'NPTH, mechanical'")
 (constraint hole_clearance (min 0mm))
 (severity ignore))
# Mains: relay contacts, terminal blocks and their links. Everything else on the board is low voltage.
(rule "mains to low voltage"
 (condition "A.NetClass == 'Mains' && (B.NetClass == 'Stock' || B.NetClass == 'Compact')")
 (constraint clearance (min {L.MAINS_GAP * P - PAD - 2 * 0.05:.2f}mm)))
(rule "between mains nets"
 (condition "A.NetClass == 'Mains' && B.NetClass == 'Mains'")
 (constraint clearance (min {L.MAINS_NET_GAP_MM - 0.10:.2f}mm)))
# Floating pads have no net. The layout and the generated board are both checked
# for shortest paths through these pads, including all edge holes.
(rule "floating grid pads"
 (condition "A.NetName == '' || B.NetName == ''")
 (constraint clearance (min 0.3mm)))
# A cut midway between the rows leaves 0.27 mm at the retained edge islands.
# All connected copper still uses the board's 0.50 mm edge rule.
(rule "floating grid pads at the cut"
 (condition "(A.Type == 'Pad' && A.NetName == '') || (B.Type == 'Pad' && B.NetName == '')")
 (constraint edge_clearance (min 0.25mm)))
# Stock-board side and Compact side meet only across the ISO1540 barrier.
(rule "stock side to Compact side"
 (condition "A.NetClass == 'Stock' && B.NetClass == 'Compact'")
 (constraint clearance (min {L.HOT_COLD_GAP * P - PAD - 2 * 0.05:.2f}mm)))
'''

IGNORE = ['lib_footprint_issues', 'lib_footprint_mismatch', 'silk_over_copper', 'silk_overlap', 'silk_edge_clearance',
          'courtyards_overlap', 'missing_courtyard', 'text_height', 'text_thickness', 'footprint_type_mismatch',
          'solder_mask_bridge', 'npth_inside_courtyard', 'pth_inside_courtyard', 'footprint_symbol_mismatch']


def project_files():
    pcb = OUT / f'{NAME}.kicad_pcb'
    s = pcb.read_text()
    if '(stackup' not in s:
        s, n = re.subn(r'\t\(setup\n', STACKUP, s, count=1)
        assert n == 1, 'no (setup block in the board file'
        pcb.write_text(s)
    (OUT / f'{NAME}.kicad_dru').write_text(RULES)
    pro_path = OUT / f'{NAME}.kicad_pro'
    pro = json.loads(pro_path.read_text())
    ns = pro.setdefault('net_settings', {})
    default = dict(ns['classes'][0])
    default.update(clearance=0.3, track_width=LV_TRACK)
    classes = [default]
    for i, (name, clearance, width) in enumerate((('Stock', 0.3, LV_TRACK), ('Compact', 0.3, LV_TRACK),
                                                  ('Mains', L.MAINS_NET_GAP_MM - 0.10, MAINS_TRACK))):
        nc = dict(default)
        nc.update(name=name, clearance=clearance, track_width=width, priority=i)
        classes.append(nc)
    ns['classes'] = classes
    ns['netclass_patterns'] = [{'netclass': 'Mains' if n in L.MAINS else 'Stock' if n in L.STOCK else 'Compact',
                                'pattern': n} for n in sorted(nets)]
    sev = pro.setdefault('board', {}).setdefault('design_settings', {}).setdefault('rule_severities', {})
    for k in IGNORE:
        sev[k] = 'ignore'
    pro_path.write_text(json.dumps(pro, indent=2) + '\n')


# ---------------------------------------------------------------- checks and renders
def check_pads():
    got = {}
    for fp in board.GetFootprints():
        for p in fp.Pads():
            got.setdefault((fp.GetReference(), p.GetNumber()), []).append(
                (pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)))
    bad = []
    for ref, n, x, y in expected:
        if not any(math.dist((x, y), q) < 0.001 for q in got.get((ref, n), [])):
            bad.append(f'{ref}.{n}: expected at {x:.2f}, {y:.2f}, found {got.get((ref, n))}')
    return bad


def check_fabrication(saved, owner):
    copper={pcbnew.F_Cu:{},pcbnew.B_Cu:{}}
    holes={}
    large={(x,y) for dic,fn in [(L.terminals,L.terminal_pins),(L.relays,L.relay_pins)] for k in dic for _,x,y,n in fn(k)}
    stripped=L.stripped_pads()
    for fp in saved.GetFootprints():
        for pad in fp.Pads():
            x, y = pcbnew.ToMM(pad.GetPosition().x), pcbnew.ToMM(pad.GetPosition().y)
            cell = round((x - X0) / P), round((y - Y0) / P)
            if math.dist((x, y), hole_xy(*cell)) > 0.001:
                raise ValueError(f'{fp.GetReference()}.{pad.GetNumber()} is outside the grid')
            if pad.GetAttribute() in (pcbnew.PAD_ATTRIB_NPTH,pcbnew.PAD_ATTRIB_PTH):
                assert cell not in holes
                plated=pad.GetAttribute()==pcbnew.PAD_ATTRIB_PTH
                holes[cell]=plated
                assert plated==(cell not in stripped|large)
                diameter=DRILL_BIG if cell in large else DRILL
                assert math.isclose(pcbnew.ToMM(pad.GetDrillSize().x),diameter,abs_tol=1e-5)
                if not plated: continue
            for layer in copper:
                if pad.GetLayerSet().Contains(layer):
                    names,sizes=copper[layer].setdefault(cell,(set(),[]))
                    names.add(pad.GetNetname())
                    sizes.append(pcbnew.ToMM(pad.GetSize(layer).x))
    grid=set(L.HOLES)
    assert set(holes)==grid
    for layer,face in copper.items():
        assert set(face)==grid-stripped
        for cell,(names,sizes) in face.items():
            assert names=={'' if cell in large and layer==pcbnew.F_Cu else owner.get(cell,'')} and math.isclose(max(sizes),PAD,abs_tol=.001), (layer,cell,names,sizes)
    assert all(t.GetLayer()==pcbnew.B_Cu for t in saved.GetTracks())
    print('F.Cu/B.Cu rings:',*[len(face) for face in copper.values()],'PTH:',sum(holes.values()),'enlarged:',len(large))
    outline, = [item for item in saved.GetDrawings() if item.GetLayer() == pcbnew.Edge_Cuts]
    left, top, right, bottom = L.EDGE
    for actual, expected_corner in ((outline.GetStart(), hole_xy(left, top)),
                                    (outline.GetEnd(), hole_xy(right, bottom))):
        if math.dist((pcbnew.ToMM(actual.x), pcbnew.ToMM(actual.y)), expected_corner) > 0.001:
            raise ValueError('the saved board outline does not match the cutting guide')
    measured = L.insulation_distances(owner, stripped)
    print(f'Physical grid {len(grid)} holes, {len(stripped)} stripped, insulation paths (mm): {measured}')


def drc():
    report = OUT / 'drc.json'
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '--severity-all', '--units', 'mm',
                    '--refill-zones', '-o', str(report), str(OUT / f'{NAME}.kicad_pcb')],
                   check=True, capture_output=True)
    d = json.loads(report.read_text())
    items = [(v['severity'], v['type'], v['description'], [i['description'] for i in v['items']])
             for v in d.get('violations', [])]
    unconnected = [(v['description'], [i['description'] for i in v['items']]) for v in d.get('unconnected_items', [])]
    return items, unconnected


VIEWS = {
    'top': (['--side', 'top', '--zoom', '0.86'], 1200, 1440),
    'bottom': (['--side', 'bottom', '--zoom', '0.86'], 1200, 1440),
    'iso-front': (['--rotate', '-50,0,-30', '--perspective', '--zoom', '0.85'], 2000, 1500),
    'iso-back': (['--rotate', '-50,0,150', '--perspective', '--zoom', '0.85'], 2000, 1500),
    'side': (['--side', 'left', '--zoom', '1.04'], 1500, 980),
    'rear': (['--rotate', '130,0,-28', '--perspective', '--zoom', '0.77'], 1500, 1250),
}


def render(names, quality):
    (OUT / 'previews').mkdir(exist_ok=True)
    for name in names:
        args, w, h = VIEWS[name]
        out = OUT / 'previews' / f'{name}.jpg'
        subprocess.run(['kicad-cli', 'pcb', 'render', '--quality', quality, '--background', 'opaque',
                        '--use-board-stackup-colors', '-w', str(w),
                        '-h', str(h), *args, '-o', str(out), str(OUT / f'{NAME}.kicad_pcb')],
                       check=True, capture_output=True)
        print('rendered', out.relative_to(REPO))


def main():
    global board
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--render', nargs='*', choices=list(VIEWS), help='views to render, all when none named')
    ap.add_argument('--quality', default='high', choices=['basic', 'high'])
    args = ap.parse_args()

    errors, owner, _ = L.verify()
    if errors:
        sys.exit('layout check failed:\n  ' + '\n  '.join(errors))
    OUT.mkdir(parents=True, exist_ok=True)
    pcb = OUT / f'{NAME}.kicad_pcb'
    board = pcbnew.NewBoard(str(pcb))
    for net in sorted(set(owner.values())):
        nets[net] = pcbnew.NETINFO_ITEM(board, net)
        board.Add(nets[net])

    used = {(c, r) for part, _, c, r, _ in L.pins}
    used |= {(c, r) for k in L.relays for _, c, r, _ in L.relay_pins(k)}
    used |= {(c, r) for t in L.terminals for _, c, r, _ in L.terminal_pins(t)}

    place_modules()
    place_headers()
    place_relays()
    place_terminals()
    place_smd()
    place_jumpers()
    place_perfboard(owner, used)
    place_links()
    place_harness()
    outline()
    bad = check_pads()
    if bad:
        sys.exit('pads off the grid:\n  ' + '\n  '.join(bad))
    pcbnew.SaveBoard(str(pcb), board)
    project_files()
    check_fabrication(pcbnew.LoadBoard(str(pcb)), owner)

    items, unconnected = drc()
    for sev, kind, desc, what in items:
        print(f'DRC {sev}: {kind}: {desc} | ' + ' / '.join(what))
    for desc, what in unconnected:
        print(f'DRC unconnected: {desc} | ' + ' / '.join(what))
    errors = [i for i in items if i[0] == 'error'] + unconnected
    print(f'DRC: {len(errors)} errors and unconnected items, {len(items) - len(errors) + len(unconnected)} warnings')
    if args.render is not None:
        render(args.render or list(VIEWS), args.quality)
    if errors:
        sys.exit(1)


if __name__ == '__main__':
    main()
