#!/usr/bin/env python3
"""Wiring picture for docs/gemilai-3007-ntc-tap.md.

Compact outline, mounts, module bodies and connector pins come from hardware/shield-compact/design.json;
the stock board, modules and machine parts are placed by hand. --check fails when the committed SVG is stale.
"""
import argparse, json, sys
from pathlib import Path
from html import escape

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / 'docs/gemilai-3007-ntc-tap.svg'
design = json.loads((REPO / 'hardware/shield-compact/design.json').read_text())
parts = {p['designator']: p for p in design['parts']}
BW, BH = design['size_mm']
S, X0, Y0 = 5, 780, 170          # Compact: 5 px per mm, top view

W, H = 1600, 1100
o = []
add = o.append


def P(mm_x, mm_y):
    return X0 + mm_x * S, Y0 + mm_y * S


def pins(ref):
    return [(P(p['x'], p['y']), p['number'], p['name']) for p in parts[ref]['pins']]


def text(x, y, s, cls='t', anchor='start', rot=None, fill=None):
    t = f' transform="rotate({rot} {x} {y})"' if rot else ''
    f = f' fill="{fill}"' if fill else ''
    add(f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" text-anchor="{anchor}"{t}{f}>{escape(s)}</text>')


def rect(x, y, w, h, cls, rx=4):
    add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" class="{cls}"/>')


def line(pts, cls):
    add(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" class="{cls}"/>')


def cable(pts, cls):
    line(pts, 'halo')
    line(pts, cls)


def dot(x, y, r=3.2, cls='dot'):
    add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" class="{cls}"/>')


def resistor(x, y, label, w=34):
    rect(x, y - 5, w, 10, 'res', 1)
    text(x + w / 2, y - 9, label, 'tiny', 'middle')


# ---------------------------------------------------------------- frame and zones
add(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
    'aria-label="Подключение Compact к штатной плате Gemilai 3007 для PID кофе по штатному NTC: отводы NTC кофе и '
    'термоблока через ADS1115 и изолятор I2C на J18, кнопки панели на A2, 5 В и ручка пара вместе на A3, SSR нагрева '
    'на J10 через NPN-ключ последовательно '
    'со штатным выходом H2; реле K1 и K2 на GPIO5 отдают помпу, клапан пролива и SSR нагрева штатной плате, пока '
    'контроллер не готов.">')
add('''<style>
.t{font:12px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.s{font:10.5px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.tiny{font:9.5px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#3b4046}
.b{font-weight:700}
.h1{font:700 21px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.zl{font:700 13px "Helvetica Neue",Helvetica,Arial,sans-serif}
.mut{fill:#8a9096}
.red{fill:#a3281c}
.grn{fill:#2e6b30}
.zone-hot{fill:#fbe9e5}
.zone-lv{fill:#ecf4ec}
.barrier{fill:none;stroke:#1d2125;stroke-width:3;stroke-dasharray:12 7}
.blk{fill:#fff;stroke:#1d2125;stroke-width:1.4}
.stock{fill:#efe8dc;stroke:#6b5a3e;stroke-width:1.6}
.plate{fill:#fff8f3;stroke:#a3281c;stroke-width:1.3;stroke-dasharray:6 4}
.board{fill:#d9e7d6;stroke:#2e6b30;stroke-width:2}
.mod{fill:#3d5a80;stroke:#22344d;stroke-width:1;opacity:.88}
.esp{fill:#5b6168;stroke:#2c3034;stroke-width:1}
.ghost{fill:none;stroke:#7b8288;stroke-width:1.2;stroke-dasharray:5 3}
.conn{fill:#f7f7f7;stroke:#1d2125;stroke-width:1.3}
.back{stroke-dasharray:3 2}
.conn-off{fill:#eef0ee;stroke:#a2a8ad;stroke-width:1}
.pin{fill:#c9a227;stroke:#5c4a10;stroke-width:.6}
.pin-off{fill:#c6cbcf}
.hole{fill:#fff;stroke:#2e6b30;stroke-width:1.2}
.res{fill:#fff;stroke:#1d2125;stroke-width:1.3}
.halo{fill:none;stroke:#fff;stroke-width:12;stroke-linecap:round;stroke-linejoin:round}
.lv{fill:none;stroke:#2f62b0;stroke-width:6;stroke-linecap:round;stroke-linejoin:round}
.w{fill:none;stroke:#2f62b0;stroke-width:1.8}
.wst{fill:none;stroke:#b0570e;stroke-width:2;stroke-linejoin:round}
.v5{fill:none;stroke:#d23a2e;stroke-width:2}
.gnd{fill:none;stroke:#1d2125;stroke-width:2}
.ntc{fill:none;stroke:#7a3fa6;stroke-width:2.2;stroke-linejoin:round}
.ac{fill:none;stroke:#a3281c;stroke-width:3;stroke-linejoin:round}
.ac-n{fill:none;stroke:#1f4fbf;stroke-width:3}
.dot{fill:#1d2125}
.cap{stroke:#1d2125;stroke-width:2.2}
</style>''')
rect(0, 0, W, H, 'blk', 0)
add(f'<path class="zone-hot" d="M16 84 H560 V652 H1584 V1084 H16 Z"/>')
add(f'<rect class="zone-lv" x="560" y="84" width="1024" height="568"/>')
add('<path class="barrier" d="M560 84 V652 H1584"/>')
text(28, 40, 'Compact 0.3.1 и штатная плата Gemilai 3007: PID кофе по штатному NTC', 'h1')
text(28, 64, 'Прототип, не собран. Compact в масштабе 5 px/мм, вид сверху, позиции разъёмов из design.json: JST J4–J15 стоят '
     'снизу платы, показано их положение в плане. Модули и узлы машины расположены условно.', 't')
text(28, 106, 'СТОРОНА ШТАТНОЙ ПЛАТЫ — СЧИТАТЬ ПОД СЕТЬЮ', 'zl red')
text(576, 106, 'COMPACT · ИЗОЛИРОВАННЫЕ 5 В / 3,3 В', 'zl grn')
text(28, 1074, '230 В · СИЛОВАЯ ЧАСТЬ · МОНТАЖ ТОЛЬКО НА ОБЕСТОЧЕННОЙ МАШИНЕ', 'zl red')
text(553, 250, 'граница развязки', 's b', 'middle', rot=-90)
text(870, 646, 'граница развязки', 's b', 'middle')

# ---------------------------------------------------------------- stock board
rect(40, 128, 190, 924, 'stock', 6)
text(52, 150, 'Штатная плата', 't b')
text(52, 166, 'YZ-CRM3007H-P', 's')
text(52, 181, 'заводская прошивка', 's')
text(52, 196, 'H‑1 выше рабочей t', 's red')
SP = {}


def spin(y, label, key, muted=False, stub=True):
    text(224, y + 4, label, 's mut' if muted else 's', 'end')
    if stub:
        line([(230, y), (236, y)], 'gnd')
    SP[key] = (236, y)


spin(215, 'PCB-D +5V', '5v')
spin(235, 'PCB-D GND', 'gnd')
spin(255, 'PCB-D RX/TX — не трогать', 'rx', muted=True, stub=False)
spin(296, 'PCB-C.2 кнопки', 'btn')
spin(366, 'SW ручка пара', 'sw')
spin(446, 'NTC1 сигнал', 'ntc1')
spin(466, 'NTC1 общий', 'ntc1g')
spin(530, 'NTC2 термоблок', 'ntc2')
spin(790, 'H1 нагрев термоблока', 'h1')
spin(850, 'H2 нагрев бойлера', 'h2')
spin(960, 'PUMP помпа', 'pump')
spin(1000, 'клапан пролива', 'valve')
text(52, 1024, 'сеть L/N/PE, паровой', 's mut')
text(52, 1038, 'клапан — штатно', 's mut')

# ---------------------------------------------------------------- tap plate on the stock side
rect(272, 196, 270, 396, 'plate', 6)
text(282, 584, 'плата отвода: всё на 5 В и GND PCB-D', 'tiny red')
line([SP['5v'], (300, 215)], 'v5')
resistor(300, 215, '22 Ом')  # at the tap point: limits a short in the harness or on the perfboard
line([(334, 215), (346, 215)], 'v5')
line([SP['gnd'], (346, 235)], 'gnd')
text(350, 219, '+5V', 's b')
text(350, 239, 'GND', 's b')
text(378, 219, '— питание платы отвода', 'tiny')
text(378, 239, '(на схеме — метки +5V, GND)', 'tiny')

# panel taps: 100 kOhm at the branch point, 10 nF at the ADC input
def cap_to_gnd(x, y, label, left=False):
    dot(x, y)
    add(f'<line x1="{x}" y1="{y}" x2="{x}" y2="{y + 10}" class="gnd"/>')
    add(f'<line x1="{x - 9}" y1="{y + 10}" x2="{x + 9}" y2="{y + 10}" class="cap"/>'
        f'<line x1="{x - 9}" y1="{y + 16}" x2="{x + 9}" y2="{y + 16}" class="cap"/>')
    add(f'<line x1="{x}" y1="{y + 16}" x2="{x}" y2="{y + 24}" class="gnd"/>')
    text(x, y + 34, 'GND', 'tiny b', 'middle')
    if left:
        text(x - 13, y + 18, label, 'tiny', 'end')
    else:
        text(x + 13, y + 18, label, 'tiny')


for key, y in (('btn', 296), ('sw', 366)):
    line([SP[key], (300, y)], 'wst')
    resistor(300, y, '100 кОм')
    line([(334, y), (398, y)], 'wst')
cap_to_gnd(350, 296, '10 нФ')
cap_to_gnd(350, 366, '10 нФ', left=True)
# the 5 V joins the knob line on A3
text(296, 416, '+5V', 'tiny b red', 'end')
resistor(300, 412, '100 кОм')
line([(334, 412), (366, 412), (366, 366)], 'v5')
dot(366, 366)
# R12: test current from ALERT/RDY tells a closed knob from a cut SW tap
dot(386, 366)
line([(386, 366), (386, 378)], 'wst')
add('<rect x="381" y="378" width="10" height="26" rx="1" class="res"/>')
text(377, 391, '1 МОм', 'tiny', 'middle', rot=-90)
line([(386, 404), (386, 428), (398, 428)], 'wst')
text(282, 256, 'A2: Power 4,55 · S1 2,5 · S2 1,25 В', 'tiny')
text(282, 268, 'A3: ручка закрыта 5 В, открыта 2,5 В; R12 — обрыв SW', 'tiny')

# NTC tap: Y-branch, RC, ADS1115
jx = 266
line([SP['ntc1'], (jx, 446), (300, 446)], 'ntc')
dot(jx, 446)
text(277, 500, 'Y-отводы', 'tiny b')
text(277, 511, 'у разъёмов', 'tiny')
resistor(300, 446, '10 кОм')
line([(334, 446), (398, 446)], 'ntc')
dot(347, 446)
add('<line x1="347" y1="446" x2="347" y2="458" class="gnd"/>')
add('<line x1="338" y1="458" x2="356" y2="458" class="cap"/><line x1="338" y1="464" x2="356" y2="464" class="cap"/>')
add('<line x1="347" y1="464" x2="347" y2="474" class="gnd"/>')
text(347, 485, 'GND', 'tiny b', 'middle')
text(360, 465, '100 нФ', 'tiny')
# steam block NTC: display only
line([(244, 530), (300, 530)], 'ntc')
dot(244, 530)
resistor(300, 530, '10 кОм')
line([(334, 530), (398, 530)], 'ntc')
cap_to_gnd(350, 530, '100 нФ')
rect(398, 280, 84, 262, 'blk', 3)
text(446, 400, 'ADS1115', 's b', 'middle')
text(446, 414, '0x48', 'tiny', 'middle')
for y, n in ((296, 'A2'), (366, 'A3'), (428, 'ALRT'), (446, 'A0'), (486, 'VDD'), (500, 'GND'), (514, 'ADDR'), (530, 'A1')):
    text(402, y + 3.5, n, 'tiny')
for y, n in ((496, 'SDA'), (512, 'SCL')):
    text(478, y + 3.5, n, 'tiny', 'end')
for y, n, c in ((486, '+5V', 'red'), (500, 'GND', ''), (514, 'GND', '')):
    line([(384, y), (398, y)], 'v5' if n == '+5V' else 'gnd')
    text(381, y + 3.5, n, f'tiny b {c}', 'end')
# ISO1540 across the barrier
rect(528, 456, 64, 70, 'blk', 3)
rect(532, 439, 56, 15, 'zone-lv', 2)
text(560, 450, 'ISO1540', 's b', 'middle')
for y, a, b in ((466, 'VDD1', 'VDD2'), (481, 'GND1', 'GND2'), (496, 'SDA1', 'SDA2'), (512, 'SCL1', 'SCL2')):
    text(531, y + 3, a, 'tiny')
    text(589, y + 3, b, 'tiny', 'end')
line([(482, 496), (528, 496)], 'wst')
line([(482, 512), (528, 512)], 'wst')
line([(515, 466), (528, 466)], 'v5')
line([(515, 481), (528, 481)], 'gnd')
text(513, 469, '+5V', 'tiny b red', 'end')
text(513, 484, 'GND', 'tiny b', 'end')

# NTC cables to the boiler and steam block
line([(jx, 446), (jx, 680), (510, 680), (510, 750)], 'ntc')
line([SP['ntc1g'], (254, 466), (254, 690), (480, 690), (480, 750)], 'ntc')
line([SP['ntc2'], (244, 530), (244, 700), (330, 700), (330, 750)], 'ntc')
text(276, 676, 'NTC1, 2 провода', 'tiny')

# ---------------------------------------------------------------- Compact
add(f'<rect x="{X0}" y="{Y0}" width="{BW * S}" height="{BH * S}" rx="8" class="board"/>')
for mx, my in design['mounts_mm']:
    x, y = P(mx, my)
    add(f'<circle cx="{x}" cy="{y}" r="8" class="hole"/>')
mb = design['module_body']
x1, y1 = P(mb[0], mb[1]); x2, y2 = P(mb[2], mb[3])
rect(x1, y1, x2 - x1, y2 - y1, 'esp', 3)
text((x1 + x2) / 2, (y1 + y2) / 2, 'ESP32-S3', 't b', 'middle', fill='#fff')
text((x1 + x2) / 2, (y1 + y2) / 2 + 15, 'WROOM-1', 's', 'middle', fill='#fff')
socks = design['module_sockets']
x1, y1 = P(*socks['J_ADS']['body_rect_mm'][:2]); x2, y2 = P(*socks['J_ADS']['body_rect_mm'][2:])
rect(x1, y1, x2 - x1, y2 - y1, 'mod', 3)
text((x1 + x2) / 2, y1 + 22, 'ADS1115', 's b', 'middle', fill='#fff')
text((x1 + x2) / 2, y1 + 36, 'давление', 'tiny', 'middle', fill='#fff')
x1, y1 = P(*socks['J_LEVEL']['body_rect_mm'][:2]); x2, y2 = P(*socks['J_LEVEL']['body_rect_mm'][2:])
rect(x1, y1, x2 - x1, y2 - y1, 'mod', 3)
text((x1 + x2) / 2, (y1 + y2) / 2 + 4, 'TXS0102', 'tiny', 'middle', fill='#fff')
tc = socks['J_TC']['body_rect_mm']
x1, y1 = P(tc[0], tc[1]); x2, y2 = P(tc[2], tc[3])
rect(x1, y1, x2 - x1, y2 - y1, 'ghost', 3)
text(x1 + 4, y1 + 14, 'J3: MAX31855', 'tiny b')
text(x1 + 4, y1 + 26, 'не нужен', 'tiny')

USED = {'J4': '+5V', 'J5': 'дисплей', 'J6': 'давление', 'J8': 'RobotDyn',
        'J9': 'SSR клапана', 'J10': 'SSR нагрева', 'J18': 'I²C, реле'}
OFF = ['J7', 'J11', 'J12', 'J13', 'J14', 'J15', 'J16', 'J17']
LABEL = {'J4': 'left', 'J5': 'left', 'J6': 'top', 'J8': 'top', 'J9': 'left', 'J10': 'top', 'J18': 'left'}


def connector(ref, used):
    ps = pins(ref)
    xs = [p[0][0] for p in ps]; ys = [p[0][1] for p in ps]
    pad = 5
    x1, x2, y1, y2 = min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad
    back = ' back' if parts[ref]['side'] == 'back' else ''
    rect(x1, y1, x2 - x1, y2 - y1, ('conn' if used else 'conn-off') + back, 1.5)
    for (x, y), num, _ in ps:
        if num == '1':
            add(f'<rect x="{x - 2.4:.1f}" y="{y - 2.4:.1f}" width="4.8" height="4.8" class="{"pin" if used else "pin-off"}"/>')
        else:
            dot(x, y, 2.3, 'pin' if used else 'pin-off')
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    if used and LABEL[ref] == 'left':
        text(x1 - 4, cy + 4, ref, 's b', 'end')
    elif used:
        text(cx, y1 - 5, ref, 's b', 'middle')
    return (x1, y1, x2, y2)


box = {r: connector(r, False) for r in OFF}
box.update({r: connector(r, True) for r in USED})
x1, y1 = P(min(p['x'] for p in parts['J1']['pins']), BH)
text(786, 428, 'USB-C: прошивка', 'tiny')
text(912, 164, 'Compact 0.3.1', 's b grn')


def c(ref):
    x1, y1, x2, y2 = box[ref]
    return (x1 + x2) / 2, (y1 + y2) / 2


# ---------------------------------------------------------------- low-voltage cables and modules
# J4 -> power supply
x, y = c('J4')
cable([(x, y), (x, 128), (1290, 128)], 'lv')
rect(1290, 100, 160, 56, 'blk', 4)
text(1370, 120, 'Изолированный БП 5 В', 's b', 'middle')
text(1370, 134, 'адаптер или DC/DC', 'tiny', 'middle')
text(1370, 146, 'от проверенных 12 В', 'tiny', 'middle')
text(1100, 122, 'J4 питание: 1 +5V · 2 GND', 'tiny')
# J5 -> display
x, y = c('J5')
cable([(x, y), (1434, y)], 'lv')
add('<circle cx="1494" cy="252" r="58" fill="#1d1f22" stroke="#000"/>')
text(1494, 246, 'LilyGo', 's b', 'middle', fill='#fff')
text(1494, 260, 'T-RGB 2.1', 's', 'middle', fill='#fff')
text(1494, 324, 'связь с Compact по BLE', 'tiny', 'middle')
text(1172, y - 7, 'J5 дисплей → USB-C: VBUS, GND', 'tiny')
# J9 -> valve SSR
x, y = c('J9')
cable([(x, y), (1262, y), (1262, 594)], 'lv')
text(1254, 540, 'J9 SSR клапана:', 'tiny b', 'end')
text(1254, 552, '1 5V → DC+ · 2 GND → DC−', 'tiny', 'end')
text(1254, 564, '3 IN → CH1', 'tiny', 'end')
# J8 -> RobotDyn (passes right of J18)
x, y = c('J8')
x8 = box['J18'][2] + 6
cable([(x, y), (x8, y), (x8, 594)], 'lv')
# J10 -> heater SSR (crosses over the J8 cable)
x, y = c('J10')
cable([(x, y), (x, 566), (680, 566), (680, 594)], 'lv')
text(694, 582, 'J10 нагрев: 1 5V → SSR +, SSR − → ключ NPN, 3 IN → ключ, 2 GND', 'tiny')
# J18 -> isolator side 2
x, y = c('J18')
cable([(x, y), (x, 522), (626, 522), (626, 466)], 'lv')
for yy in (466, 481, 496, 512):
    line([(626, yy), (592, yy)], 'w')
text(640, 538, 'J18 отвод: 1 3V3 → VDD2 · 2 GND → GND2 · 4 GPIO15 → SDA2 · 5 GPIO16 → SCL2', 'tiny')
text(640, 550, 'подтяжки 4,7 кОм к 3V3 · J18.3 GPIO5 → X4, реле · J18.6 свободен', 'tiny')
# J6 -> pressure sensor
x, y = c('J6')
cable([(x, y), (740, y), (740, 276)], 'lv')
rect(676, 212, 92, 64, 'blk', 4)
text(722, 230, 'Датчик', 's b', 'middle')
text(722, 243, 'давления', 's b', 'middle')
text(722, 256, 'на тройнике', 'tiny', 'middle')
text(722, 267, 'помпа → OPV', 'tiny', 'middle')
text(748, 407, 'J6 давление: 5V · GND · OUT', 'tiny')

# ---------------------------------------------------------------- modules across the mains barrier


def straddler(x, w, title, sub, top_pins, bottom_pins):
    rect(x, 594, w, 116, 'blk', 4)
    text(x + w / 2, 628, title, 's b', 'middle')
    text(x + w / 2, 641, sub, 'tiny', 'middle')
    for px, lab in top_pins:
        text(px, 606, lab, 'tiny', 'middle')
    for px, lab in bottom_pins:
        text(px, 704, lab, 'tiny', 'middle')


straddler(620, 120, 'SSR нагрева', 'GEYA GSR2-1-25A', [(660, '+'), (700, '−')],
          [(645, 'ТЭН'), (715, 'H2')])
text(680, 654, 'DIN, радиатор встроен', 'tiny', 'middle')
text(680, 667, 'ключ: MMBT3904,', 'tiny', 'middle')
text(680, 678, 'база 1 кОм от J10.3', 'tiny', 'middle')
text(680, 691, 'варистор 10D471K', 'tiny', 'middle')
straddler(980, 140, 'RobotDyn', 'диммер помпы', [(1005, 'VCC'), (1030, 'GND'), (1055, 'Z-C'), (1082, 'PSM')],
          [(1000, 'LOAD'), (1064, 'L'), (1094, 'N')])
straddler(1200, 124, 'SSR клапана', 'G3MB · High 5V', [(1226, 'DC+'), (1262, 'DC−'), (1298, 'CH1')],
          [(1220, 'OUT'), (1298, 'L')])
text(750, 690, 'в разрыв H2 → ТЭН,', 'tiny')
text(750, 702, 'последовательно со штатным', 'tiny')
text(750, 714, 'выходом нагрева', 'tiny')
# K2 shunts the SSR output while its coil is off
rect(655, 730, 50, 30, 'blk', 3)
text(680, 744, 'K2', 's b', 'middle')
text(680, 755, 'NC', 'tiny', 'middle')
line([(645, 745), (655, 745)], 'ac')
line([(705, 745), (715, 745)], 'ac')
text(750, 744, 'K2 G2RL-1-E: NC шунтирует SSR,', 'tiny')
text(750, 756, 'пока реле выключено (штат)', 'tiny')

# ---------------------------------------------------------------- mains side
rect(290, 750, 120, 80, 'blk', 4)
text(350, 772, 'Термоблок пара', 's b', 'middle')
text(350, 788, 'ТЭН H1 · NTC2', 'tiny', 'middle')
text(350, 802, 'штатно', 'tiny', 'middle')
rect(440, 750, 130, 80, 'blk', 4)
text(505, 772, 'Бойлер кофе', 's b', 'middle')
text(505, 788, 'ТЭН · NTC1', 'tiny', 'middle')
text(505, 802, 'термовыключатель', 'tiny', 'middle')
text(505, 814, 'штатный, не трогать', 'tiny', 'middle')
line([SP['h1'], (290, 790)], 'ac')
line([(645, 710), (645, 790), (570, 790)], 'ac')
line([SP['h2'], (715, 850), (715, 710)], 'ac')
text(300, 844, 'H2 → SSR нагрева', 'tiny')
# mains feed labels
for x in (1064, 1298):
    line([(x, 710), (x, 732)], 'ac')
    text(x, 745, 'L', 's b red', 'middle')
line([(1094, 710), (1094, 732)], 'ac-n')
text(1094, 745, 'N', 's b', 'middle', fill='#1f4fbf')
text(1312, 728, 'L, N — от сетевой колодки машины', 'tiny')
text(1312, 740, 'после штатного выключателя', 'tiny')
text(1312, 752, 'и предохранителя', 'tiny')
# switch and loads
rect(1400, 840, 70, 180, 'blk', 4)
text(1435, 818, 'K1 G2RL-2', 's b', 'middle')
text(1435, 832, 'на макетке', 'tiny', 'middle')
for y, lab in ((860, 'NO клапан'), (900, 'NO помпа'), (960, 'NC помпа'), (1000, 'NC клапан')):
    text(1404, y + 3.5, lab, 'tiny')
text(1435, 1034, 'катушка: GPIO5', 'tiny', 'middle')
text(1435, 1046, 'выкл. = штат', 'tiny', 'middle')
line([(1220, 710), (1220, 860), (1400, 860)], 'ac')
line([(1000, 710), (1000, 900), (1400, 900)], 'ac')
line([SP['pump'], (1400, 960)], 'ac')
line([SP['valve'], (1400, 1000)], 'ac')
text(760, 954, 'штатный выход помпы → K1 NC, X5.1', 'tiny')
text(760, 994, 'штатный выход клапана пролива → K1 NC, X6.1', 'tiny')
text(1010, 894, 'LOAD → K1 NO, X5.3', 'tiny')
text(1230, 854, 'OUT → K1 NO, X6.3', 'tiny')
rect(1500, 900, 80, 44, 'blk', 4)
text(1540, 920, 'Помпа', 's b', 'middle')
text(1540, 934, 'N штатная', 'tiny', 'middle')
rect(1500, 960, 80, 44, 'blk', 4)
text(1540, 980, 'Brew 3WV', 's b', 'middle')
text(1540, 994, 'N штатная', 'tiny', 'middle')
line([(1470, 922), (1500, 922)], 'ac')
line([(1470, 982), (1500, 982)], 'ac')

# ---------------------------------------------------------------- legend
lx, ly = 1310, 372
rect(lx - 12, ly - 22, 282, 236, 'blk', 6)
text(lx, ly - 4, 'Обозначения', 's b')
items = [('lv', 'жгут Compact JST PH'), ('wst', 'провод стороны штатной платы'), ('ntc', 'NTC, штатный жгут'),
         ('v5', '+5V PCB-D'), ('gnd', 'GND PCB-D'), ('ac', 'сеть 230 В: фаза и нагрузка')]
for i, (cls, lab) in enumerate(items):
    y = ly + 16 + i * 20
    if cls == 'lv':
        line([(lx, y), (lx + 40, y)], 'halo')
    line([(lx, y), (lx + 40, y)], cls)
    text(lx + 52, y + 4, lab, 's')
y = ly + 16 + len(items) * 20
add(f'<line x1="{lx}" y1="{y}" x2="{lx + 40}" y2="{y}" class="barrier"/>')
text(lx + 52, y + 4, 'граница развязки', 's')
y += 20
add(f'<rect x="{lx + 4}" y="{y - 7}" width="32" height="14" class="ghost"/>')
text(lx + 52, y + 4, 'место модуля, не устанавливать', 's')
y += 20
add(f'<rect x="{lx + 8}" y="{y - 5}" width="24" height="10" class="conn back"/>')
text(lx + 52, y + 4, 'разъём снизу платы, вид в плане', 's')
y += 20
add(f'<rect x="{lx + 8}" y="{y - 5}" width="24" height="10" class="conn-off"/>')
text(lx + 52, y + 4, 'разъём не используется', 's')

add('</svg>')
svg = '\n'.join(o) + '\n'
ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('--check', action='store_true', help='fail if the committed SVG is stale')
if ap.parse_args().check:
    if not OUT.exists() or OUT.read_text() != svg:
        sys.exit(f'{OUT.relative_to(REPO)} is stale: run tools/build_ntc_tap_svg.py')
    print(f'PASS {OUT.relative_to(REPO)} matches design.json')
else:
    OUT.write_text(svg)
    print('written', OUT.relative_to(REPO))
