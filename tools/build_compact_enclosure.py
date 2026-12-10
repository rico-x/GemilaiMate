#!/usr/bin/env python3
"""Two-part printable enclosure for GemilaiMate Compact 0.3.1.

The board sits shield side down: modules, WROOM, USB-C and the BOOT/RESET buttons face the floor, the JST
connectors face up and pass into openings in the lid. All positions come from the KiCad board, so the enclosure
follows the layout. Case coordinates equal KiCad board coordinates in X and Y (the view from above shows the
back of the board); Z goes up from the outer bottom of the base.

Needs build123d, shapely and trimesh; previews also need pyvista and matplotlib:
pip install build123d shapely "trimesh[easy]" pyvista matplotlib
Run: python3 tools/build_compact_enclosure.py [--no-previews]
"""

from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from build123d import (
    Align, Box, Compound, Cone, Cylinder, Part, Plane, Polygon, Pos, RectangleRounded, Rot, Sketch,
    SlotCenterToCenter, Text, chamfer, export_step, export_stl, extrude, mirror,
)

ROOT = Path(__file__).resolve().parents[1]
BOARD_DIR = ROOT / "hardware" / "shield-compact"
PCB_FILE = BOARD_DIR / "gemilaimate-compact.kicad_pcb"
MODEL_DIR = BOARD_DIR / "GemilaiMateCompact.3dshapes"
OUT_DIR = BOARD_DIR / "enclosure"

# ---------------------------------------------------------------- parameters, mm (PETG, 0.4 mm nozzle)
STANDOFF = 20.0        # inner floor to the PCB face that carries the modules (the "2 cm on standoffs");
                       # --standoff 15 gives the low variant, 5 mm less in height
FLOOR = 3.0            # base floor
WALL = 3.0             # side walls
LID = 3.0              # lid plate
LID_GAP = 3.0          # back of the PCB to the underside of the lid: THT tails, about 2 mm
BOARD_GAP = 0.6        # PCB edge to the inner wall
ANTENNA = "slot"       # WROOM-1 antenna, 6.4 mm past the PCB edge: "slot" through the wall, "inside" a longer
                       # case, "none" for WROOM-1U (no overhang)
ANTENNA_GAP = 0.6      # around the antenna in its slot
CORNER_R = 3.5         # outer vertical corners
INNER_R = 0.5          # inner corners, small enough to clear the PCB corners
FIT = 0.3              # lid lip to inner wall
LIP_W, LIP_H = 1.6, 2.0
CONN_GAP = 0.5         # each side of a JST body in its lid opening
POST_D, POST_TOP_D, POST_TOP_H = 7.0, 4.8, 4.0   # PCB posts; the top stays inside the 5 mm copper keep-out
POST_FLARE_D, POST_FLARE_H = 12.0, 4.0
PILOT_D, PILOT_DEPTH = 1.8, 10.0                 # M2 machine screw cuts its own thread in PETG
BOSS_D = 5.0                                     # lid spacers clamp the PCB at the mounting holes
SCREW_D, HEAD_D, HEAD_DEPTH = 2.4, 4.4, 2.2      # M2x12 ISO 4762 / ISO 7380, head flush with the lid
BUTTON_TRAVEL_GAP = 1.0                          # guide tube top to the tallest TL3342 actuator (3.5 mm)
BUTTON_BORE, BUTTON_TUBE_D = 3.0, 6.4
USB_W, USB_H, USB_R = 13.0, 7.5, 2.0             # USB-C plug overmold passes into the wall
TC_SLOT_W = 6.0                                  # thermocouple cable from the MAX31855 terminal
TC_TERMINAL = "under"  # the prototype has the screw terminal re-soldered under the module, facing the main PCB;
                       # "outer" keeps it on the far side of the module as in the KiCad model
MODULE_TOP_PARTS = 2.2 # pins, chips and screw heads on the far face of the plug-in modules (not in the models)
MIN_FLOOR_CLEAR = 1.0  # modules to the floor; below that the floor gets a pocket under them
POCKET_MARGIN = 2.0    # past the module outlines, so a module that sits off its nominal place still clears the rim
TONGUE_GAP = 0.2       # lid tongues in the antenna and thermocouple slots
EAR_T, EAR_L, EAR_W, EAR_R = 4.0, 11.0, 14.0, 3.0   # mounting ears at the bottom, two per side wall
EAR_FROM_END = 12.0                                 # ear centre to the end of the side wall
EAR_SLOT_W, EAR_SLOT_L = 4.4, 8.0                   # M3/M4 screw with 3.6 mm play, or a cable tie up to 4 mm
EAR_GUSSET_T, EAR_GUSSET_H = 2.0, 6.0
WEB_W, WEB_GAP = 4.0, 2.0  # posts and tubes closer than WEB_GAP to a wall are tied to it
TEXT_DEPTH = 0.6
FLOOR_TEXT_AT, FLOOR_TEXT_W = (38.0, 24.0), 50.0   # clear of posts, button tubes and the TC terminal
TITLE = [("GemilaiMate", 6.5, (24.0, 21.0)), ("COMPACT 0.3.1", 3.6, (24.0, 13.0))]  # lid top, over WROOM
LABELS = {  # lid labels, the names from the back silkscreen
    "J4": "5V", "J5": "DISP", "J6": "BAR", "J7": "BTN", "J8": "PUMP", "J9": "VALVE", "J11": "ALT",
    "J12": "TOF", "J13": "ALBA", "J14": "RGBW", "J15": "LIGHT", "J10": "HEAT",
}
FLOOR_TEXT = [
    ("GemilaiMate COMPACT 0.3.1", 4.2),
    ("github.com/Rico-X/GemilaiMate", 3.2),
    ("Rico-X  CC BY-NC-SA 4.0", 3.2),
    ("ENCLOSURE A  PETG  NO MAINS", 3.2),
]
FONTS = [
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]


# ---------------------------------------------------------------- KiCad board
def parse_sexpr(text: str):
    stack: list[list] = [[]]
    for m in re.finditer(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+', text):
        t = m.group(0)
        if t == "(":
            stack.append([])
        elif t == ")":
            node = stack.pop()
            stack[-1].append(node)
        else:
            stack[-1].append(t[1:-1] if t.startswith('"') else t)
    return stack[0][0]


def kids(node, name):
    return [c for c in node if isinstance(c, list) and c and c[0] == name]


def kid(node, name):
    found = kids(node, name)
    return found[0] if found else None


@dataclass
class Footprint:
    ref: str
    side: str                      # "F" or "B"
    x: float
    y: float
    rot: float
    attrs: set
    pads: list                     # (kind, lx, ly)
    fab: tuple | None              # local bbox of the fab outline
    model: str | None
    fab_rects: list = field(default_factory=list)

    def body(self) -> tuple:
        """Local body outline: the largest fab rectangle, else the whole fab outline."""
        if self.fab_rects:
            return max(self.fab_rects, key=lambda r: (r[2] - r[0]) * (r[3] - r[1]))
        return self.fab

    def to_board(self, lx: float, ly: float) -> tuple[float, float]:
        a = math.radians(self.rot)
        return (self.x + lx * math.cos(a) + ly * math.sin(a), self.y - lx * math.sin(a) + ly * math.cos(a))

    def box_to_board(self, x0, y0, x1, y1):
        pts = [self.to_board(px, py) for px in (x0, x1) for py in (y0, y1)]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return min(xs), min(ys), max(xs), max(ys)

    @property
    def dnp(self) -> bool:
        return "dnp" in self.attrs


def load_board():
    pcb = parse_sexpr(PCB_FILE.read_text())
    thickness = float(kid(kid(pcb, "general"), "thickness")[1])
    edges = []
    for g in pcb:
        if isinstance(g, list) and g and g[0] == "gr_line" and kid(g, "layer")[1] == "Edge.Cuts":
            edges += [tuple(map(float, kid(g, "start")[1:3])), tuple(map(float, kid(g, "end")[1:3]))]
    outline = (min(p[0] for p in edges), min(p[1] for p in edges), max(p[0] for p in edges), max(p[1] for p in edges))
    fps = []
    for f in kids(pcb, "footprint"):
        at = kid(f, "at")[1:]
        props = {p[1]: p[2] for p in kids(f, "property")}
        side = kid(f, "layer")[1][0]
        attrs = set(kid(f, "attr")[1:]) if kid(f, "attr") else set()
        pads = []
        for p in kids(f, "pad"):
            px, py = map(float, kid(p, "at")[1:3])
            pads.append((p[2], px, py))
        pts, rects = [], []
        for s in f:
            if not (isinstance(s, list) and s and s[0] in ("fp_line", "fp_rect", "fp_circle", "fp_arc", "fp_poly")):
                continue
            if not kid(s, "layer")[1].endswith("Fab"):
                continue
            if s[0] == "fp_circle":
                cx, cy = map(float, kid(s, "center")[1:3])
                ex, ey = map(float, kid(s, "end")[1:3])
                r = math.hypot(ex - cx, ey - cy)
                pts += [(cx - r, cy - r), (cx + r, cy + r)]
            elif s[0] == "fp_poly":
                pts += [tuple(map(float, xy[1:3])) for xy in kids(kid(s, "pts"), "xy")]
            else:
                pts += [tuple(map(float, kid(s, k)[1:3])) for k in ("start", "mid", "end") if kid(s, k)]
                if s[0] == "fp_rect":
                    (ax, ay), (bx, by) = pts[-2], pts[-1]
                    rects.append((min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)))
        fab = (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)) if pts else None
        model = kid(f, "model")
        fps.append(Footprint(props.get("Reference", "?"), side, float(at[0]), float(at[1]),
                             float(at[2]) if len(at) > 2 else 0.0, attrs, pads, fab,
                             model[1].split("/")[-1] if model else None, rects))
    return thickness, outline, {f.ref: f for f in fps}


def model_boxes(name: str):
    """Model as boxes in footprint-local coordinates: (x0, y0, x1, y1, z0, z1), z out of the mounting face."""
    path = MODEL_DIR / name
    text = path.read_text(errors="ignore")
    if name.endswith(".wrl"):  # nominal envelopes, VRML units of 0.1 in, VRML y = -footprint y
        boxes = []
        for t, s in re.findall(r"translation ([-\d.e ]+?) children .*?size ([-\d.e ]+?) \}", text):
            t = [float(v) * 2.54 for v in t.split()]
            s = [float(v) * 2.54 for v in s.split()]
            boxes.append((t[0] - s[0] / 2, -t[1] - s[1] / 2, t[0] + s[0] / 2, -t[1] + s[1] / 2,
                          t[2] - s[2] / 2, t[2] + s[2] / 2))
        return boxes, None
    pts = [tuple(map(float, m)) for m in re.findall(
        r"CARTESIAN_POINT\s*\(\s*'[^']*'\s*,\s*\(\s*([-\d.E+]+)\s*,\s*([-\d.E+]+)\s*,\s*([-\d.E+]+)\s*\)", text)]
    xs, ys, zs = zip(*pts)
    # STEP y points up on the board view, footprint y points down
    return None, (min(zs), max(zs), min(xs), -max(ys), max(xs), -min(ys))


# ---------------------------------------------------------------- geometry helpers
def font_path() -> str:
    for f in FONTS:
        if Path(f).exists():
            return f
    raise SystemExit("No bold sans font found; add one to FONTS")


def text_sketch(txt: str, size: float) -> Sketch:
    return Text(txt, font_size=size, font_path=font_path(), align=(Align.CENTER, Align.CENTER))


def rrect(x0, y0, x1, y1, r) -> Sketch:
    return Pos((x0 + x1) / 2, (y0 + y1) / 2) * RectangleRounded(x1 - x0, y1 - y0, min(r, (x1 - x0) / 2 - 0.01, (y1 - y0) / 2 - 0.01))


def prism(sketch: Sketch, z0: float, z1: float) -> Part:
    return extrude(Pos(0, 0, z0) * sketch, amount=z1 - z0)


def box(x0, y0, z0, x1, y1, z1) -> Part:
    return Pos(x0, y0, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=(Align.MIN, Align.MIN, Align.MIN))


def cyl(x, y, z0, z1, d) -> Part:
    return Pos(x, y, z0) * Cylinder(d / 2, z1 - z0, align=(Align.CENTER, Align.CENTER, Align.MIN))


def cone(x, y, z0, z1, d0, d1) -> Part:
    return Pos(x, y, z0) * Cone(d0 / 2, d1 / 2, z1 - z0, align=(Align.CENTER, Align.CENTER, Align.MIN))


def y_cutter(sketch_xz: Sketch, y0: float, y1: float) -> Part:
    """Extrude a sketch drawn in X (width) and Y (height, = case Z) along case Y from y0 to y1."""
    solid = Rot(90, 0, 0) * extrude(sketch_xz, amount=y1 - y0)
    return Pos(0, y0 - solid.bounding_box().min.Y, 0) * solid   # independent of the sketch winding


def is_module(boxes) -> bool:
    """Plug-in module models carry a board box well above the socket (USB-C and the like do not)."""
    return any(b[4] > 8.0 for b in boxes)


def module_parts(f):
    """WRL envelopes of a front part as assembled; returns (boxes, screw terminal box or None).

    For plug-in modules a slab of MODULE_TOP_PARTS covers pins, chips and screws on the far face of the module board,
    and the MAX31855 screw terminal moves under the module when TC_TERMINAL is "under"."""
    if not f.model:
        return None, None
    boxes, _ = model_boxes(f.model)
    if boxes is None or f.side != "F" or not is_module(boxes):
        return boxes, None
    board = max((b for b in boxes if b[4] > 8.0), key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))
    out, terminal = [], None
    for b in boxes:
        if b[4] >= board[5] - 1e-6:   # above the module board: the screw terminal
            if TC_TERMINAL == "under":
                b = (*b[:4], board[4] - (b[5] - b[4]), board[4])
            terminal = b
        out.append(b)
    out.append((*board[:4], board[5], board[5] + MODULE_TOP_PARTS))
    return out, terminal


# ---------------------------------------------------------------- enclosure
@dataclass
class Layout:
    thickness: float
    outline: tuple
    fps: dict
    z_floor: float = FLOOR
    z_f: float = 0.0
    z_b: float = 0.0
    z_lid_in: float = 0.0
    z_top: float = 0.0
    inner: tuple = ()
    outer: tuple = ()
    holes: list = field(default_factory=list)
    connectors: list = field(default_factory=list)   # (ref, x0, y0, x1, y1, height)
    buttons: list = field(default_factory=list)      # (ref, x, y)
    usb: tuple = ()
    tc: tuple = ()                                    # thermocouple terminal (x0, y0, x1, y1, zbottom, ztop)
    tc_hole_z: float = 0.0                            # thermocouple cable height at the back wall
    standoff: float = STANDOFF
    populate: tuple = ()                              # DNP parts fitted anyway, e.g. J10 for heater control
    pocket: tuple | None = None                       # floor pocket under the modules (x0, y0, x1, y1, depth)
    antenna: str = ANTENNA
    antenna_slot: tuple | None = None                 # (x0, x1, z0) of the slot in the wall at the PCB's y = 0
    module: tuple = ()                                # WROOM outline on the board (x0, y0, x1, y1) and height
    text_keep_out: list = field(default_factory=list)

    def fitted(self, f) -> bool:
        return not f.dnp or f.ref in self.populate

    def __post_init__(self):
        self.z_f = self.z_floor + self.standoff
        self.z_b = self.z_f + self.thickness
        self.z_lid_in = self.z_b + LID_GAP
        self.z_top = self.z_lid_in + LID
        bx0, by0, bx1, by1 = self.outline
        u1 = self.fps["U1"]
        zr = model_boxes(u1.model)[1]
        self.module = (*u1.box_to_board(*zr[2:]), zr[1])
        mx0, my0, mx1, _, mh = self.module
        y_in = by0 - BOARD_GAP
        if self.antenna == "inside":
            y_in = min(y_in, u1.box_to_board(*u1.fab)[1] - ANTENNA_GAP)
        elif self.antenna == "slot" and my0 < by0:
            self.antenna_slot = (mx0 - ANTENNA_GAP, mx1 + ANTENNA_GAP, self.z_f - mh - ANTENNA_GAP)
        self.inner = (bx0 - BOARD_GAP, y_in, bx1 + BOARD_GAP, by1 + BOARD_GAP)
        x0, y0, x1, y1 = self.inner
        self.outer = (x0 - WALL, y0 - WALL, x1 + WALL, y1 + WALL)
        for f in self.fps.values():
            if f.ref.startswith("H"):
                self.holes.append((f.ref, f.x, f.y))
            elif f.side == "B" and f.ref.startswith("J") and self.fitted(f) and "through_hole" in f.attrs:
                ztop = model_boxes(f.model)[1][1]
                self.connectors.append((f.ref, *f.box_to_board(*f.body()), ztop))
            elif f.ref.startswith("SW"):
                self.buttons.append((f.ref, f.x, f.y))
        usb = self.fps["J1"]
        boxes, _ = model_boxes(usb.model)
        ux0, uy0, ux1, uy1 = usb.box_to_board(*boxes[0][:4])
        self.usb = ((ux0 + ux1) / 2, self.z_f - boxes[0][5] / 2)
        tc = self.fps["J3"]
        _, tb = module_parts(tc)
        self.tc = (*tc.box_to_board(*tb[:4]), self.z_f - tb[5], self.z_f - tb[4])
        self.tc_hole_z = (self.tc[4] + self.tc[5]) / 2

        # plug-in modules: the lowest point decides whether the floor needs a pocket
        lowest, outline = self.z_f, None
        for f in self.fps.values():
            boxes, _ = module_parts(f)
            if f.side != "F" or not self.fitted(f) or not boxes or not is_module(boxes):
                continue
            for b in boxes:
                x0, y0, x1, y1 = f.box_to_board(*b[:4])
                lowest = min(lowest, self.z_f - b[5])
                if b[4] > 8.0:   # module board and what sits on it
                    outline = (x0, y0, x1, y1) if outline is None else (
                        min(outline[0], x0), min(outline[1], y0), max(outline[2], x1), max(outline[3], y1))
        self.module_bottom = lowest
        need = self.z_floor + MIN_FLOOR_CLEAR - lowest
        if need > 0:
            depth = math.ceil(need / 0.2 - 1e-6) * 0.2
            if depth > FLOOR - 1.6:
                raise SystemExit(f"standoff {self.standoff:g} mm: a {depth:.1f} mm floor pocket leaves less than 1.6 mm")
            ox0, oy0, ox1, oy1 = outline
            self.pocket = (ox0 - POCKET_MARGIN, oy0 - POCKET_MARGIN, ox1 + POCKET_MARGIN, oy1 + POCKET_MARGIN, depth)


def build_base(L: Layout) -> Part:
    ox0, oy0, ox1, oy1 = L.outer
    ix0, iy0, ix1, iy1 = L.inner
    shell = prism(rrect(*L.outer, CORNER_R), 0, L.z_lid_in)
    shell = chamfer(shell.edges().group_by()[0], 0.6)          # bottom edge, also against elephant foot
    envelope = shell
    base = shell - prism(rrect(*L.inner, INNER_R), L.z_floor, L.z_lid_in + 1)
    if L.pocket:
        px0, py0, px1, py1, depth = L.pocket
        base -= prism(rrect(px0, py0, px1, py1, 2.0), L.z_floor - depth, L.z_floor + 1)

    neck = L.z_f - POST_TOP_H
    for _, x, y in L.holes:
        post = cone(x, y, L.z_floor, L.z_floor + POST_FLARE_H, POST_FLARE_D, POST_D)
        post += cyl(x, y, 0.01, neck, POST_D) + cone(x, y, neck - 0.6, neck, POST_D, POST_TOP_D)
        post += cyl(x, y, neck, L.z_f, POST_TOP_D)
        if web := webs(L, x, y, POST_D, neck):
            post += web
        base += post & envelope
        base -= cyl(x, y, L.z_f - PILOT_DEPTH, L.z_f + 1, PILOT_D)
        base -= cone(x, y, L.z_f - 0.4, L.z_f + 0.01, PILOT_D, PILOT_D + 0.8)

    tube_top = L.z_f - 3.5 - BUTTON_TRAVEL_GAP
    for ref, x, y in L.buttons:
        tube = cone(x, y, L.z_floor, L.z_floor + 3, BUTTON_TUBE_D + 3.6, BUTTON_TUBE_D) + cyl(x, y, 0.01, tube_top, BUTTON_TUBE_D)
        if web := webs(L, x, y, BUTTON_TUBE_D, tube_top):
            tube += web
        base += tube & envelope
        base -= cyl(x, y, -1, tube_top + 1, BUTTON_BORE)
        base -= cone(x, y, -0.01, 1.5, BUTTON_BORE + 3.0, BUTTON_BORE)    # lead-in for a pin
        label = "RST" if ref == "SW1" else "BOOT"
        sk = mirror(text_sketch(label, 4.0), Plane.YZ)                     # reads correctly from below
        w = sk.bounding_box().size.X
        lx = x + 5.0 + w / 2 if x < (ix0 + ix1) / 2 else x - 5.0 - w / 2
        base -= prism(Pos(lx, y) * sk, -0.01, TEXT_DEPTH)

    ux, uz = L.usb
    base -= y_cutter(Pos(ux, uz) * RectangleRounded(USB_W, USB_H, USB_R), iy1 - 1, oy1 + 1)

    if L.antenna_slot:   # open to the rim so the board drops in; a lid tongue closes it above the antenna
        ax0, ax1, az0 = L.antenna_slot
        base -= box(ax0, oy0 - 1, az0, ax1, iy0 + 1, L.z_lid_in + 1)

    tx = (L.tc[0] + L.tc[2]) / 2
    slot = Pos(tx, L.tc_hole_z) * Rectangle2(TC_SLOT_W, L.z_lid_in + 1 - L.tc_hole_z)
    base -= y_cutter(slot, iy1 - 1, oy1 + 1)
    base -= Pos(tx, iy1 - 1, L.tc_hole_z) * (Rot(-90, 0, 0) * Cylinder(TC_SLOT_W / 2, oy1 - iy1 + 2, align=(Align.CENTER, Align.CENTER, Align.MIN)))

    # project details on the floor: raised, or engraved in the pocket when the modules come close
    cx, cy = FLOOR_TEXT_AT
    max_w = FLOOR_TEXT_W
    if L.pocket:
        px0, py0, px1, py1, depth = L.pocket
        cx, cy, max_w = (px0 + px1) / 2, (py0 + py1) / 2, min(FLOOR_TEXT_W, px1 - px0 - 6.0)
    y = cy + sum(s * 1.6 for _, s in FLOOR_TEXT) / 2
    for txt, size in FLOOR_TEXT:
        sk = text_sketch(txt, size)
        width = sk.bounding_box().size.X
        if width > max_w:
            size *= max_w / width
            sk = text_sketch(txt, size)
        y -= size * 0.8
        if L.pocket:
            floor_top = L.z_floor - L.pocket[4]
            base -= prism(Pos(cx, y) * sk, floor_top - TEXT_DEPTH, floor_top + 0.01)
        else:
            base += prism(Pos(cx, y) * sk, L.z_floor - 0.01, L.z_floor + TEXT_DEPTH)
        y -= size * 0.8
    return base + build_ears(L)


def webs(L: Layout, x: float, y: float, d: float, z1: float) -> Part | None:
    """Tie a post or tube to the walls it nearly touches, so no hairline gap is left to print."""
    ix0, iy0, ix1, iy1 = L.inner
    out = None
    for gap, (wx, wy) in ((x - ix0, (ix0 - 1, None)), (ix1 - x, (ix1 + 1, None)),
                          (y - iy0, (None, iy0 - 1)), (iy1 - y, (None, iy1 + 1))):
        if gap - d / 2 >= WEB_GAP:
            continue
        w = min(WEB_W, d)
        if wx is not None:
            web = box(min(x, wx), y - w / 2, L.z_floor - 0.01, max(x, wx), y + w / 2, z1)
        else:
            web = box(x - w / 2, min(y, wy), L.z_floor - 0.01, x + w / 2, max(y, wy), z1)
        out = web if out is None else out + web
    return out


def build_ears(L: Layout) -> Part:
    """Ears flush with the bottom on both side walls: slot for an M3/M4 screw or a cable tie, two gussets each."""
    ox0, oy0, ox1, oy1 = L.outer
    ears = None
    for side, wall in ((-1, ox0), (1, ox1)):
        for yc in (oy0 + EAR_FROM_END, oy1 - EAR_FROM_END):
            tip, root = wall + side * EAR_L, wall - side * 2.0
            y0, y1 = yc - EAR_W / 2, yc + EAR_W / 2
            ear = prism(rrect(min(tip, wall), y0, max(tip, wall), y1, EAR_R), 0, EAR_T)
            ear += box(min(root, wall + side * EAR_R), y0, 0, max(root, wall + side * EAR_R), y1, EAR_T)
            ear -= prism(Pos(wall + side * (EAR_L / 2 + 0.5), yc) * SlotCenterToCenter(EAR_SLOT_L - EAR_SLOT_W, EAR_SLOT_W), -1, EAR_T + 1)
            tri = Polygon((wall - side * 1.0, EAR_T - 0.01), (wall + side * (EAR_L - 3.0), EAR_T - 0.01),
                          (wall - side * 1.0, EAR_T + EAR_GUSSET_H), align=None)
            for gy in (y0, y1 - EAR_GUSSET_T):
                ear += y_cutter(tri, gy, gy + EAR_GUSSET_T)
            ears = ear if ears is None else ears + ear
    return ears


def Rectangle2(w: float, h: float) -> Sketch:
    """Rectangle w x h with its bottom edge centred on the origin."""
    return Pos(0, h / 2) * RectangleRounded(w, h, 0.01)


def place_labels(L: Layout, extra_keep_out=()):
    """Pick a spot next to each lid opening that collides with nothing; returns (text, x, y, size)."""
    from shapely.geometry import Point, box as sbox
    size = 2.6
    keep_out = [sbox(c[1] - CONN_GAP - 0.8, c[2] - CONN_GAP - 0.8, c[3] + CONN_GAP + 0.8, c[4] + CONN_GAP + 0.8) for c in L.connectors]
    keep_out += [Point(x, y).buffer(HEAD_D / 2 + 1.0) for _, x, y in L.holes]
    keep_out += list(extra_keep_out)
    ox0, oy0, ox1, oy1 = L.outer
    area = sbox(ox0 + 2.0, oy0 + 2.0, ox1 - 2.0, oy1 - 2.0)
    placed = []
    # extra fitted parts (J10) go last, so every other label stays where the standard lid has it
    for ref, x0, y0, x1, y1, _ in sorted(L.connectors, key=lambda c: (c[0] in L.populate, c[0])):
        txt = LABELS.get(ref, ref)
        sk = text_sketch(txt, size)
        bb = sk.bounding_box()
        w, h = bb.size.X, bb.size.Y
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        g = CONN_GAP + 0.9
        cands = [(cx, y1 + g + h / 2), (cx, y0 - g - h / 2), (x0 - g - w / 2, cy), (x1 + g + w / 2, cy),
                 (x0 - g - w / 2, y1 + g + h / 2), (x1 + g + w / 2, y1 + g + h / 2),
                 (x0 - g - w / 2, y0 - g - h / 2), (x1 + g + w / 2, y0 - g - h / 2)]
        for px, py in cands:
            r = sbox(px - w / 2, py - h / 2, px + w / 2, py + h / 2)
            if area.contains(r) and not any(r.intersects(k) for k in keep_out):
                placed.append((txt, px, py, size))
                keep_out.append(r.buffer(0.8))
                break
        else:
            print(f"  no room for the {ref} label")
    return placed, keep_out


def build_lid(L: Layout) -> Part:
    ix0, iy0, ix1, iy1 = L.inner
    ox0, oy0, ox1, oy1 = L.outer
    lid = prism(rrect(*L.outer, CORNER_R), L.z_lid_in, L.z_top)
    lid = chamfer(lid.edges().group_by()[-1], 0.6)              # printed upside down: this edge is on the bed
    lip_out = rrect(ix0 + FIT, iy0 + FIT, ix1 - FIT, iy1 - FIT, max(INNER_R - FIT, 0.05) + 0.3)
    lip_in = rrect(ix0 + FIT + LIP_W, iy0 + FIT + LIP_W, ix1 - FIT - LIP_W, iy1 - FIT - LIP_W, 0.3)
    lid += prism(lip_out, L.z_lid_in - LIP_H, L.z_lid_in + 0.01) - prism(lip_in, L.z_lid_in - LIP_H - 1, L.z_lid_in + 1)

    for _, x, y in L.holes:
        lid += cyl(x, y, L.z_b, L.z_lid_in + 0.01, BOSS_D)
        lid -= cyl(x, y, L.z_b - 1, L.z_top + 1, SCREW_D)
        lid -= cyl(x, y, L.z_top - HEAD_DEPTH, L.z_top + 1, HEAD_D)

    for ref, x0, y0, x1, y1, _ in L.connectors:
        lid -= prism(rrect(x0 - CONN_GAP, y0 - CONN_GAP, x1 + CONN_GAP, y1 + CONN_GAP, 0.6), L.z_lid_in - LIP_H - 1, L.z_top + 1)

    tx = (L.tc[0] + L.tc[2]) / 2
    half = TC_SLOT_W / 2 - TONGUE_GAP
    lid += box(tx - half, iy1, L.tc_hole_z + TC_SLOT_W / 2 + 0.3, tx + half, oy1, L.z_lid_in + 0.01)
    if L.antenna_slot:
        ax0, ax1, _ = L.antenna_slot
        lid += box(ax0 + TONGUE_GAP, oy0, L.z_f + ANTENNA_GAP, ax1 - TONGUE_GAP, iy0, L.z_lid_in + 0.01)

    from shapely.geometry import box as sbox
    ux, _ = L.usb
    texts = [(t, s, xy) for t, s, xy in TITLE] + [("USB", 2.6, (ux, oy1 - 3.4)), ("TC", 2.6, (tx, oy1 - 3.4))]
    fixed = []
    for txt, size, (x, y) in texts:
        sk = text_sketch(txt, size)
        bb = sk.bounding_box()
        fixed.append((txt, x, y, size))
        texts_keep = sbox(x - bb.size.X / 2 - 0.8, y - bb.size.Y / 2 - 0.8, x + bb.size.X / 2 + 0.8, y + bb.size.Y / 2 + 0.8)
        L.text_keep_out.append(texts_keep)
    labels, _ = place_labels(L, L.text_keep_out)
    for txt, x, y, size in fixed + labels:
        lid -= prism(Pos(x, y) * text_sketch(txt, size), L.z_top - TEXT_DEPTH, L.z_top + 1)
    return lid


# ---------------------------------------------------------------- board assembly for the fit check
def board_assembly(L: Layout) -> list[tuple[str, Part]]:
    parts = []
    bx0, by0, bx1, by1 = L.outline
    pcb = box(bx0, by0, L.z_f, bx1, by1, L.z_b)
    for _, x, y in L.holes:
        pcb -= cyl(x, y, L.z_f - 1, L.z_b + 1, 2.2)
    parts.append(("PCB", pcb))
    for f in L.fps.values():
        if not f.model or not L.fitted(f):
            continue
        boxes, zr = model_boxes(f.model)
        if boxes is not None:
            boxes = list(module_parts(f)[0])                  # a copy: tails get appended below
        if boxes is None:
            # front parts take the STEP outline (fab outlines carry pin-1 marks); back parts the fab body,
            # since their models are flipped
            outline = zr[2:] if f.side == "F" else f.body()
            boxes = [(*outline, max(zr[0], 0.0), zr[1])]
            if zr[0] < -L.thickness:                          # THT tails through to the other side
                for kind, px, py in f.pads:
                    if kind == "thru_hole":
                        boxes.append((px - 0.5, py - 0.5, px + 0.5, py + 0.5, zr[0], 0.0))
        elif "through_hole" in f.attrs:                       # nominal module sockets: tails about 2 mm
            for kind, px, py in f.pads:
                if kind == "thru_hole":
                    boxes.append((px - 0.5, py - 0.5, px + 0.5, py + 0.5, -L.thickness - 2.0, 0.0))
        for i, (x0, y0, x1, y1, z0, z1) in enumerate(boxes):
            bx = f.box_to_board(x0, y0, x1, y1)
            if f.side == "F":
                zlo, zhi = L.z_f - z1, L.z_f - z0
            else:
                zlo, zhi = L.z_b + z0, L.z_b + z1
            if zhi - zlo < 1e-3:
                continue
            if f.ref == "U1" and L.antenna == "none":     # WROOM-1U ends at the PCB edge
                bx = (bx[0], max(bx[1], by0 - 0.1), bx[2], bx[3])
            parts.append((f"{f.ref}#{i}", box(bx[0], bx[1], zlo, bx[2], bx[3], zhi)))
    return parts


def fit_report(L: Layout, base: Part, lid: Part, assembly) -> dict:
    report = {"collisions": [], "closest": {}}
    for name, solid in (("base", base), ("lid", lid)):
        best = []
        for ref, part in assembly:
            if ref == "PCB":
                continue
            v = (solid & part).volume
            if v > 1e-4:
                report["collisions"].append(f"{name} x {ref}: {v:.3f} mm3")
            d = solid.distance_to(part)
            best.append((round(d, 2), ref))
        report["closest"][name] = sorted(best)[:5]
    pcb = dict(assembly)["PCB"]
    report["pcb_overlap_mm3"] = {"base": round((base & pcb).volume, 4), "lid": round((lid & pcb).volume, 4)}
    report["base_lid_overlap_mm3"] = round((base & lid).volume, 4)
    return report


# ---------------------------------------------------------------- previews
BASE_COLOR, LID_COLOR = "#e8893a", "#4f86c6"
PART_COLORS = {"PCB": "#1d5b36", "U1": "#b8bcc2", "J": "#efe8d2"}   # board, WROOM shield, JST bodies
OTHER_COLOR = "#3b3f45"
EXPLODE = 22.0   # lift of the lid (and half of it for the board) in the exploded view


def render_gallery(L: Layout, base_stl: Path, lid_asm_stl: Path, lid_print_stl: Path, assembly, out: Path,
                   only: tuple = ()):
    """Shaded views of every part and of the assembly, pyvista (VTK) off screen."""
    import tempfile
    import numpy as np
    import pyvista as pv
    from PIL import Image

    cx, cy = (L.outer[0] + L.outer[2]) / 2, (L.outer[1] + L.outer[3]) / 2
    groups = {}
    for ref, part in assembly:
        key = "PCB" if ref == "PCB" else "U1" if ref.startswith("U1#") else "J" if ref.startswith("J") and "#0" in ref else ""
        groups.setdefault(key, []).append(part)
    with tempfile.TemporaryDirectory() as tmpd:
        board = []
        for key, parts in groups.items():
            path = Path(tmpd) / f"board-{key or 'other'}.stl"
            export_stl(Compound(parts), str(path), tolerance=0.05, angular_tolerance=0.3)
            board.append((pv.read(str(path)), PART_COLORS.get(key, OTHER_COLOR)))
        base, lid, lid_print = pv.read(str(base_stl)), pv.read(str(lid_asm_stl)), pv.read(str(lid_print_stl))

    def lifted(mesh, dz):
        return mesh.translate((0, 0, dz), inplace=False)

    front, back = (1.0, -1.25, 0.95), (-0.75, 1.3, 0.85)      # front: antenna side; back: USB and thermocouple
    below = (0.9, -1.1, -0.9)
    views = {
        "base-front": ([(base, BASE_COLOR)], front, False),
        "base-back": ([(base, BASE_COLOR)], back, False),
        "base-top": ([(base, BASE_COLOR)], (0, 0, 1), True),
        "base-bottom": ([(base, BASE_COLOR)], (0, 0, -1), True),
        "lid-top": ([(lid, LID_COLOR)], (0, 0, 1), True),
        "lid-front": ([(lid, LID_COLOR)], front, False),
        "lid-inside": ([(lid_print, LID_COLOR)], (0.9, -1.2, 1.1), False),   # as printed, inside up
        "assembly-front": ([(base, BASE_COLOR), (lid, LID_COLOR)] + board, front, False),
        "assembly-back": ([(base, BASE_COLOR), (lid, LID_COLOR)] + board, back, False),
        "assembly-bottom": ([(base, BASE_COLOR), (lid, LID_COLOR)] + board, below, False),
        "exploded": ([(base, BASE_COLOR), (lifted(lid, EXPLODE * 2), LID_COLOR)]
                     + [(lifted(m, EXPLODE), c) for m, c in board], (1.0, -1.35, 0.7), False),
    }
    for name, (meshes, direction, ortho) in views.items():
        if only and name not in only:
            continue
        p = pv.Plotter(off_screen=True, window_size=(1400, 1050))
        p.set_background("white")
        for mesh, color in meshes:
            p.add_mesh(mesh, color=color, specular=0.25, specular_power=20)
        p.camera.focal_point = (cx, cy, L.z_top / 2)
        p.camera.position = (cx + 300 * direction[0], cy + 300 * direction[1], L.z_top / 2 + 300 * direction[2])
        p.camera.up = (0, 1, 0) if ortho else (0, 0, 1)
        if ortho:
            p.enable_parallel_projection()
            p.enable_eye_dome_lighting()
        else:
            p.enable_anti_aliasing("ssaa")
        p.reset_camera()
        p.camera.zoom(1.25 if ortho else 1.15)
        img = p.screenshot(None, return_img=True)
        p.close()
        ys, xs = np.nonzero((img < 245).any(axis=2))             # crop the white margins, keep 40 px
        y0, y1, x0, x1 = max(ys.min() - 40, 0), ys.max() + 40, max(xs.min() - 40, 0), xs.max() + 40
        Image.fromarray(img[y0:y1, x0:x1]).save(out / f"{name}.png", optimize=True)


def render_sections(L: Layout, base_stl: Path, lid_stl: Path, assembly, png: Path):
    """Cuts through the closed enclosure with the board envelope: USB/WROOM, button tubes, thermocouple."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    import trimesh

    tx = (L.tc[0] + L.tc[2]) / 2
    cuts = [("X", L.usb[0], "USB-C, WROOM and antenna slot (X = %.1f)" % L.usb[0]),
            ("Y", L.buttons[0][2], "RESET guide (Y = %.1f)" % L.buttons[0][2]),
            ("X", tx, "Thermocouple slot and lid tongue (X = %.1f)" % tx)]
    meshes = [(trimesh.load_mesh(base_stl), "#e8893a", "base"), (trimesh.load_mesh(lid_stl), "#4f86c6", "lid")]
    boxes = [p.bounding_box() for _, p in assembly]
    fig, axes = plt.subplots(len(cuts), 1, figsize=(10, 11), dpi=120)
    for ax, (axis, value, title) in zip(axes, cuts):
        normal = [1, 0, 0] if axis == "X" else [0, 1, 0]
        origin = [value, 0, 0] if axis == "X" else [0, value, 0]
        u = [0, 1, 0] if axis == "X" else [1, 0, 0]
        frame = np.eye(4)
        frame[:3, 0], frame[:3, 1], frame[:3, 2], frame[:3, 3] = u, [0, 0, 1], normal, origin
        for mesh, color, label in meshes:
            sec = mesh.section(plane_origin=origin, plane_normal=normal)
            if sec is None:
                continue
            planar, _ = sec.to_2D(to_2D=np.linalg.inv(frame))
            first = True
            for poly in planar.polygons_full:
                ax.fill(*poly.exterior.xy, color=color, alpha=0.85, lw=0.3, ec="k", label=label if first else None)
                first = False
                for hole in poly.interiors:
                    ax.fill(*hole.xy, color="white", lw=0.3, ec="k")
        first = True
        for bb in boxes:   # board and parts are axis-aligned boxes: draw the cut directly
            lo, hi = (bb.min.X, bb.max.X) if axis == "X" else (bb.min.Y, bb.max.Y)
            if not lo <= value <= hi:
                continue
            u0, u1 = (bb.min.Y, bb.max.Y) if axis == "X" else (bb.min.X, bb.max.X)
            ax.fill([u0, u1, u1, u0], [bb.min.Z, bb.min.Z, bb.max.Z, bb.max.Z], color="#3a9b56", alpha=0.75,
                    lw=0.3, ec="k", label="board and parts, nominal" if first else None)
            first = False
        ax.set_title(title, fontsize=10)
        ax.set_aspect("equal")
        ax.grid(alpha=0.25)
        ax.set_xlabel("Y, mm" if axis == "X" else "X, mm")
        ax.set_ylabel("Z, mm")
    axes[0].legend(loc="upper left", fontsize=8)
    fig.tight_layout()
    fig.savefig(png)
    plt.close(fig)


def export_web(renders: Path, width: int = 1000):
    """Light WebP copies of every render for the site, which embeds its images: renders/web/<folder>-<name>.webp."""
    from PIL import Image
    web = renders / "web"
    web.mkdir(exist_ok=True)
    for png in sorted(renders.rglob("*.png")):
        rel = png.relative_to(renders)
        img = Image.open(png).convert("RGB")
        if img.width > width:
            img = img.resize((width, round(img.height * width / img.width)), Image.LANCZOS)
        img.save(web / ("-".join(rel.with_suffix("").parts) + ".webp"), quality=80, method=6)


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--no-previews", action="store_true")
    ap.add_argument("--no-check", action="store_true")
    ap.add_argument("--antenna", choices=("slot", "inside", "none"), default=ANTENNA,
                    help="WROOM-1 antenna through a wall slot, inside a longer case, or none for WROOM-1U")
    ap.add_argument("--standoff", type=float, default=STANDOFF,
                    help="floor to the module face of the PCB, mm; 15 is the low variant")
    ap.add_argument("--j10", action="store_true",
                    help="lid only, with an opening for J10 (heater control, DNP by default); the base is unchanged")
    args = ap.parse_args()

    thickness, outline, fps = load_board()
    L = Layout(thickness, outline, fps, antenna=args.antenna, standoff=args.standoff,
               populate=("J10",) if args.j10 else ())
    suffix = ("" if args.antenna == "slot" else f"-{args.antenna}") + \
             ("" if args.standoff == STANDOFF else f"-{args.standoff:g}mm") + ("-j10" if args.j10 else "")
    base, lid = build_base(L), build_lid(L)
    for name, part in (("base", base), ("lid", lid)):
        if not part.is_valid:
            raise SystemExit(f"{name}: invalid solid")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp())   # the J10 variant changes only the lid: its base stays out of OUT_DIR
    base_stl = (work if args.j10 else OUT_DIR) / f"compact-enclosure{suffix}-base.stl"
    lid_stl = OUT_DIR / f"compact-enclosure{suffix}-lid.stl"
    export_stl(base, str(base_stl), tolerance=0.02, angular_tolerance=0.15)
    # the lid prints top face down: flip it about X and put it on the bed
    lid_print = Pos(0, 0, L.z_top) * (Rot(180, 0, 0) * lid)
    lid_print = Pos(0, L.outer[1] + L.outer[3], 0) * lid_print
    export_stl(lid_print, str(lid_stl), tolerance=0.02, angular_tolerance=0.15)
    if args.antenna == "slot" and not args.j10:   # about 16 MB because of the text; one per height, the antenna variants differ in one wall
        export_step(Compound([base, lid], label="GemilaiMate Compact enclosure"), str(OUT_DIR / f"compact-enclosure{suffix}.step"))

    summary = {
        "outer_mm": [round(L.outer[2] - L.outer[0], 1), round(L.outer[3] - L.outer[1], 1), round(L.z_top, 1)],
        "with_ears_mm": [round(L.outer[2] - L.outer[0] + 2 * EAR_L, 1), round(L.outer[3] - L.outer[1], 1)],
        "ear_slot_centres": [[round(L.outer[0] - EAR_L / 2 - 0.5, 2), round(L.outer[2] + EAR_L / 2 + 0.5, 2)],
                             [round(L.outer[1] + EAR_FROM_END, 2), round(L.outer[3] - EAR_FROM_END, 2)]],
        "pcb_faces_z": [round(L.z_f, 2), round(L.z_b, 2)],
        "floor_wall_lid": [FLOOR, WALL, LID],
        "base_volume_cm3": round(base.volume / 1000, 1),
        "lid_volume_cm3": round(lid.volume / 1000, 1),
        "connector_openings": [c[0] for c in sorted(L.connectors)],
        "buttons": [b[0] for b in L.buttons],
        "usb_centre_xz": [round(v, 2) for v in L.usb],
        "standoff_mm": L.standoff,
        "thermocouple_terminal": [round(v, 2) for v in L.tc],
        "thermocouple_terminal_mount": TC_TERMINAL,
        "thermocouple_cable_z": round(L.tc_hole_z, 2),
        "modules_lowest_z": round(L.module_bottom, 2),
        "floor_pocket": [round(v, 2) for v in L.pocket] if L.pocket else None,
        "antenna": args.antenna,
        "antenna_slot_x0_x1_zbottom": [round(v, 2) for v in L.antenna_slot] if L.antenna_slot else None,
    }
    if not args.no_check:
        assembly = board_assembly(L)
        summary["fit"] = fit_report(L, base, lid, assembly)
        (OUT_DIR / f"fit-report{suffix}.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps(summary, indent=1, ensure_ascii=False))

    if not args.no_previews:
        shots = OUT_DIR / "renders"
        shots.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory() as tmpd:
            lid_asm = Path(tmpd) / "lid.stl"
            export_stl(lid, str(lid_asm), tolerance=0.05, angular_tolerance=0.3)
            if args.antenna != "slot" or args.j10:   # differs from its height variant in one wall or the lid
                only = ("lid-top", "assembly-front") if args.j10 else ("assembly-front",)
                render_gallery(L, base_stl, lid_asm, lid_stl, board_assembly(L), Path(tmpd), only=only)
                for name in only:
                    (Path(tmpd) / f"{name}.png").replace(shots / f"{name}{suffix}.png")
            else:   # a full set per height, the low variant in its own folder
                if suffix:
                    shots = shots / suffix.lstrip("-")
                    shots.mkdir(exist_ok=True)
                render_gallery(L, base_stl, lid_asm, lid_stl, board_assembly(L), shots)
                render_sections(L, base_stl, lid_asm, board_assembly(L), shots / "sections.png")
        export_web(OUT_DIR / "renders")
    shutil.rmtree(work)


if __name__ == "__main__":
    main()
