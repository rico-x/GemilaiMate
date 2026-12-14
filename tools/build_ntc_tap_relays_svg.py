#!/usr/bin/env python3
"""Wiring diagram of the changeover relays in docs/gemilai-3007-ntc-tap.md.

Coil driver on GPIO5 (Compact J18.3), the mains side of K1 and K2 with the stock outputs, the GemilaiMate outputs and
the loads, relay pinouts and the terminal blocks of the perfboard. Pin and terminal assignments are read from
tools/ntc_tap_perfboard_layout.py, so the diagram and the board cannot drift apart. --check fails when the committed SVG
is stale.
"""
import argparse, sys
from pathlib import Path
from html import escape

import ntc_tap_perfboard_layout as L

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / 'docs/gemilai-3007-ntc-tap-relays.svg'
W, H = 1600, 1216
o = []
add = o.append


def text(x, y, s, cls='s', anchor='start', fill=None):
    f = f' fill="{fill}"' if fill else ''
    add(f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" text-anchor="{anchor}"{f}>{escape(s)}</text>')


def line(pts, cls='w'):
    add(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" class="{cls}"/>')


def dot(x, y, cls='dot'):
    add(f'<circle cx="{x}" cy="{y}" r="3.4" class="{cls}"/>')


def box(x, y, w, h, cls='blk', rx=4):
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" class="{cls}"/>')


def resistor_h(x, y, label, w=44, cls='w'):
    line([(x - 10, y), (x, y)], cls)
    box(x, y - 7, w, 14, 'part', 2)
    line([(x + w, y), (x + w + 10, y)], cls)
    text(x + w / 2, y - 11, label, 'tiny', 'middle')


def resistor_v(x, y, label, h=40, cls='w'):
    box(x - 7, y, 14, h, 'part', 2)
    text(x + 12, y + h / 2 + 4, label, 'tiny')


def terminal_mark(x, y, name):
    add(f'<rect x="{x - 5}" y="{y - 5}" width="10" height="10" class="tmark"/>')
    text(x, y - 9, name, 'pn', 'middle')


def label_of(term, pin):
    return L.terminals[term]['labels'][pin - 1]


def pins_of(relay):
    return {pin: net for pin, _, _, net in L.relay_pins(relay)}


# ---------------------------------------------------------------- coil driver
def coil_driver(x0, y0):
    box(x0 - 14, y0 - 30, 640, 520, 'zone-lv', 6)
    text(x0, y0 - 10, 'COMPACT · 5 В · ДРАЙВЕР КАТУШЕК НА МАКЕТКЕ', 'zl', fill='#2e6b30')
    # Compact
    box(x0, y0 + 20, 120, 330, 'board', 6)
    text(x0 + 60, y0 + 44, 'Compact 0.3.1', 'sw b', 'middle')
    text(x0 + 60, y0 + 58, 'ESP32-S3', 'tw', 'middle')
    yp, yg, yn = y0 + 80, y0 + 250, y0 + 320
    for y, lab in ((yp, 'J10.1 +5V'), (yg, 'J18.3 GPIO5'), (yn, 'J10.2 GND')):
        text(x0 + 114, y + 4, lab, 'tw b', 'end')
        dot(x0 + 120, y, 'pin')
    text(x0 + 60, yp + 18, 'через F2 1206L150,', 'tw', 'middle')
    text(x0 + 60, yp + 30, '1,5 А', 'tw', 'middle')
    text(x0 + 60, yg + 18, 'Hi-Z при сбросе', 'tw', 'middle')
    # +5 V, JP1, PR bus
    xj = x0 + 175
    line([(x0 + 120, yp), (xj - 12, yp)], 'v5')
    add(f'<circle cx="{xj - 8}" cy="{yp}" r="4" class="open"/><circle cx="{xj + 8}" cy="{yp}" r="4" class="open"/>')
    box(xj - 14, yp - 12, 28, 7, 'capbar', 1.5)
    text(xj, yp - 18, 'JP1', 's b', 'middle')
    text(xj, yp + 22, 'снята: реле', 'tiny', 'middle')
    text(xj, yp + 34, 'не включатся', 'tiny', 'middle')
    xk1, xk2, xd = x0 + 285, x0 + 385, x0 + 485
    line([(xj + 12, yp), (xd, yp)], 'v5')
    text(xj + 110, yp - 10, 'PR · +5 В катушек', 'tiny b', 'middle', fill='#c0501a')
    ykd = yp + 120
    for x, name in ((xk1, 'K1'), (xk2, 'K2')):
        p = pins_of(name)
        top = '8' if p['8'] == 'PR' else '1'
        bottom = '1' if top == '8' else '8'
        dot(x, yp)
        line([(x, yp), (x, yp + 28)], 'v5')
        box(x - 13, yp + 28, 26, 64, 'coil', 2)
        for k in range(4):
            add(f'<path d="M{x - 13} {yp + 36 + k * 14} q 13 7 26 0" class="turn"/>')
        line([(x, yp + 92), (x, ykd)], 'kd')
        dot(x, ykd)
        text(x + 6, yp + 24, top, 'pn')
        text(x + 6, yp + 106, bottom, 'pn')
        text(x - 18, yp + 56, name, 's b', 'end')
        text(x - 18, yp + 70, L.relays[name]['model'], 'tiny', 'end')
        text(x - 18, yp + 82, '62,5 Ом', 'tiny', 'end')
    # D1 across the coils, cathode to PR
    dot(xd, yp)
    line([(xd, yp), (xd, yp + 44)], 'v5')
    add(f'<path d="M{xd - 10} {yp + 66} L{xd + 10} {yp + 66} L{xd} {yp + 46} Z" class="diode"/>')
    line([(xd - 11, yp + 45), (xd + 11, yp + 45)], 'bar')
    line([(xd, yp + 66), (xd, ykd)], 'kd')
    text(xd + 16, yp + 54, 'D1 SS14', 's b')
    text(xd + 16, yp + 68, 'гасит выброс', 'tiny')
    text(xd + 16, yp + 80, 'катушек', 'tiny')
    line([(xk1, ykd), (xd, ykd)], 'kd')
    text(xk1 - 20, ykd + 16, 'KD · возврат катушек', 'tiny b')
    # Q2
    xq, yq = xk2, ykd + 70
    dot(xk2, ykd)
    line([(xq, ykd), (xq, yq - 24), (xq + 10, yq - 24)], 'kd')
    add(f'<line x1="{xq + 10}" y1="{yq - 30}" x2="{xq + 10}" y2="{yq + 30}" class="chan"/>')
    add(f'<line x1="{xq + 2}" y1="{yq - 22}" x2="{xq + 2}" y2="{yq + 22}" class="chan"/>')
    line([(xq + 10, yq + 24), (xq, yq + 24), (xq, yn)], 'gnd')
    add(f'<path d="M{xq + 10} {yq} l 10 -5 v 10 z" class="dotf"/>')
    line([(xq + 10, yq), (xq + 24, yq), (xq + 24, yq + 24), (xq + 10, yq + 24)], 'gnd')
    text(xq + 32, yq - 6, 'Q2 AO3400A', 's b')
    text(xq + 32, yq + 8, 'N‑MOSFET, SOT-23', 'tiny')
    text(xq + 32, yq + 20, 'D сверху, S снизу', 'tiny')
    # gate: GPIO5 -> X4 -> R10 -> gate, R11 to GND
    line([(x0 + 120, yg), (x0 + 150, yg)], 'g5')
    terminal_mark(x0 + 158, yg, 'X4')
    line([(x0 + 163, yg), (x0 + 180, yg)], 'g5')
    resistor_h(x0 + 190, yg, 'R10 100 Ом', cls='g5')
    xn = x0 + 300
    line([(x0 + 244, yg), (xq + 2, yg)], 'g5')
    dot(xn, yg)
    line([(xn, yg), (xn, yg + 12)], 'g5')
    resistor_v(xn, yg + 12, 'R11 100 кОм', 40)
    line([(xn, yg + 52), (xn, yn)], 'gnd')
    dot(xn, yn)
    line([(x0 + 120, yn), (xq, yn)], 'gnd')
    dot(xq, yn)
    text(x0 + 230, yn + 20, 'J10.2 GND · KG', 'tiny b', 'middle')
    notes = ['Катушки: 2 × 80 мА = 160 мА от J10.1. Отпускание при 10 % напряжения.',
             'При сбросе и загрузке ESP32 GPIO5 в Hi-Z: R11 держит Q2 закрытым,',
             'реле обесточены, машина работает от штатной платы.',
             'X4 — одиночный штырь, к J18.3 перемычкой Dupont, как X3 к J18.']
    for i, s in enumerate(notes):
        text(x0, yn + 52 + 16 * i, s, 'tiny')


# ---------------------------------------------------------------- mains
def changeover(xc, y, nc_pin, com_pin, no_pin, name):
    """COM on the right at (xc, y); NC above-left, NO below-left; blade resting on NC: coil off."""
    xl = xc - 70
    add(f'<circle cx="{xl}" cy="{y - 22}" r="4" class="open"/><circle cx="{xl}" cy="{y + 22}" r="4" class="open"/>')
    add(f'<circle cx="{xc}" cy="{y}" r="4" class="dotm"/>')
    line([(xc, y), (xl + 4, y - 20)], 'blade')
    text(xl - 8, y - 28, f'{nc_pin} NC', 'pn', 'end')
    text(xl - 8, y + 34, f'{no_pin} NO', 'pn', 'end')
    text(xc + 6, y - 8, f'{com_pin} COM', 'pn')
    text(xc + 6, y + 20, name, 'tiny b')
    return (xl, y - 22), (xl, y + 22), (xc, y)


def mains(x0, y0):
    box(x0 - 14, y0 - 30, W - x0 - 16, 680, 'zone-hot', 6)
    text(x0, y0 - 10, '230 В · СИЛОВАЯ ЧАСТЬ · КОНТАКТЫ ПОКАЗАНЫ ПРИ ОБЕСТОЧЕННЫХ КАТУШКАХ (ШТАТ)', 'zl', fill='#a3281c')
    xs, xr, xk, xld, xn = x0 + 40, x0 + 200, x0 + 470, x0 + 620, W - 70
    # L and N
    line([(x0 + 10, y0 + 20), (x0 + 10, y0 + 600)], 'acl')
    text(x0 + 4, y0 + 16, 'L', 's b', 'middle', fill='#c0392b')
    line([(xn, y0 + 20), (xn, y0 + 600)], 'acn')
    text(xn, y0 + 16, 'N', 's b', 'middle', fill='#1f4fbf')
    text(xn - 10, y0 + 34, 'N штатная, не коммутируется', 'tiny', 'end')
    # stock board
    box(xs, y0 + 30, 120, 520, 'stock', 6)
    text(xs + 60, y0 + 52, 'Штатная плата', 's b', 'middle')
    text(xs + 60, y0 + 66, 'реле выходов', 'tiny', 'middle')
    line([(x0 + 10, y0 + 90), (xs, y0 + 90)], 'acl')
    dot(x0 + 10, y0 + 90, 'dotm')
    channels = [('X5', 'K1', ('2', '3', '4'), y0 + 130, 'Помпа', 'ULKA, через OPV', 'RobotDyn', 'диммер помпы, J8',
                 'LOAD'),
                ('X6', 'K1', ('7', '6', '5'), y0 + 310, 'Клапан пролива', 'Brew 3WV', 'SSR клапана', 'G3MB, J9',
                 'OUT')]
    for term, relay, (nc, com, no), y, load, load_sub, src, src_sub, src_pin in channels:
        (xnc, ync), (xno, yno), (xcom, ycom) = changeover(xk, y, nc, com, no, f'{relay} · полюс {"A" if nc == "2" else "B"}')
        stock_label = label_of(term, 1)
        text(xs + 116, ync + 4, stock_label.replace('штатный ', ''), 'tiny', 'end')
        line([(xs + 120, ync), (xnc - 4, ync)], 'ac')
        terminal_mark(xs + 200, ync, f'{term}.1')
        # GemilaiMate source
        box(xr + 10, yno + 14, 120, 46, 'blk', 4)
        text(xr + 70, yno + 32, src, 's b', 'middle')
        text(xr + 70, yno + 46, src_sub, 'tiny', 'middle')
        line([(x0 + 10, yno + 37), (xr + 10, yno + 37)], 'acl')
        dot(x0 + 10, yno + 37, 'dotm')
        line([(xr + 130, yno + 37), (xr + 150, yno + 37), (xr + 150, yno), (xno - 4, yno)], 'ac')
        text(xr + 136, yno + 33, src_pin, 'pn')
        terminal_mark(xr + 168, yno, f'{term}.3')
        # load
        line([(xcom, ycom), (xld, ycom)], 'ac')
        terminal_mark(xcom + 60, ycom, f'{term}.2')
        box(xld, ycom - 24, 140, 48, 'blk', 4)
        text(xld + 70, ycom - 4, load, 's b', 'middle')
        text(xld + 70, ycom + 10, load_sub, 'tiny', 'middle')
        line([(xld + 140, ycom), (xn, ycom)], 'acn')
        dot(xn, ycom, 'dotm')
    # heater: H2 -> SSR -> heater, K2 across the SSR
    y = y0 + 500
    text(xs + 116, y + 4, 'H2 нагрев бойлера', 'tiny', 'end')
    xa, xb = xr + 120, xk + 40
    line([(xs + 120, y), (xa, y)], 'ac')
    dot(xa, y, 'dotm')
    box(xa + 40, y - 22, 150, 44, 'blk', 4)
    text(xa + 115, y - 4, 'SSR нагрева', 's b', 'middle')
    text(xa + 115, y + 10, 'GEYA GSR2‑1‑25A, J10', 'tiny', 'middle')
    line([(xa, y), (xa + 40, y)], 'ac')
    line([(xa + 190, y), (xb, y)], 'ac')
    text(xa + 44, y - 26, '1/L1', 'pn')
    text(xa + 186, y - 26, '2/T1', 'pn', 'end')
    dot(xb, y, 'dotm')
    # varistor below the SSR
    line([(xa, y), (xa, y + 52), (xa + 90, y + 52)], 'ac')
    box(xa + 90, y + 44, 30, 16, 'part', 2)
    add(f'<line x1="{xa + 86}" y1="{y + 62}" x2="{xa + 124}" y2="{y + 42}" class="w"/>')
    line([(xa + 120, y + 52), (xb, y + 52), (xb, y)], 'ac')
    text(xa + 105, y + 76, 'варистор 10D471K', 'tiny', 'middle')
    # K2 bypass above the SSR: NC to the H2 side, COM to the heater side
    yk = y - 70
    p = pins_of('K2')
    nc = '+'.join(k for k in sorted(p) if p[k] == 'HNC')
    com = '+'.join(k for k in sorted(p) if p[k] == 'HC')
    no = '+'.join(k for k in sorted(p) if p[k] == 'HNO')
    line([(xa, y), (xa, yk)], 'ac')
    terminal_mark(xa, yk + 30, 'X7.1')  # on the wire down to H2
    add(f'<circle cx="{xa + 60}" cy="{yk}" r="4" class="open"/>')
    line([(xa, yk), (xa + 56, yk)], 'ac')
    add(f'<circle cx="{xa + 170}" cy="{yk}" r="4" class="dotm"/>')
    line([(xa + 170, yk), (xa + 64, yk - 2)], 'blade')
    line([(xa + 174, yk), (xb, yk), (xb, y)], 'ac')
    terminal_mark(xb, yk + 30, 'X7.2')  # on the wire down to the heater
    add(f'<circle cx="{xa + 120}" cy="{yk - 36}" r="4" class="open"/>')
    text(xa + 128, yk - 33, f'{no} NO — свободен', 'pn')
    text(xa + 60, yk - 10, f'{nc} NC', 'pn', 'middle')
    text(xa + 170, yk - 10, f'{com} COM', 'pn', 'middle')
    text(xa + 4, yk - 26, f'K2 · {L.relays["K2"]["model"]}', 'tiny b')
    line([(xb, y), (xld, y)], 'ac')
    box(xld, y - 24, 140, 48, 'blk', 4)
    text(xld + 70, y - 4, 'ТЭН бойлера', 's b', 'middle')
    text(xld + 70, y + 10, 'термовыключатель штатный', 'tiny', 'middle')
    line([(xld + 140, y), (xn, y)], 'acn')
    dot(xn, y, 'dotm')
    text(xk + 60, y + 98, 'Катушка выключена: K2 шунтирует SSR, ТЭН ведёт H2 штатной платы.', 'tiny', 'middle')
    text(xk + 60, y + 112, 'Катушка включена: SSR в цепи, H2 остаётся ограничителем по уставке H‑1.', 'tiny', 'middle')


# ---------------------------------------------------------------- pinouts, states, terminals
def pinout(x0, y0, name):
    k = L.relays[name]
    s = 4.2                                   # px per mm, top view as on the board
    box(x0, y0, 12.7 * s, 29 * s, 'relay', 4)
    text(x0 + 6.35 * s, y0 - 10, f'{name} · {k["model"]}', 's b', 'middle')
    nets = {pin: net for pin, _, _, net in L.relay_pins(name)}
    func = {'KD': 'катушка', 'PR': 'катушка', 'PNC': 'NC помпа', 'PC': 'COM помпа', 'PNO': 'NO помпа',
            'VNC': 'NC клапан', 'VC': 'COM клапан', 'VNO': 'NO клапан', 'HNC': 'NC', 'HC': 'COM', 'HNO': 'NO'}
    pos = {'1': (0, 0), '8': (7.5, 0), '2': (0, 15), '3': (0, 20), '4': (0, 25), '7': (7.5, 15), '6': (7.5, 20),
           '5': (7.5, 25)}
    for pin, (dx, dy) in pos.items():
        x, y = x0 + (2.6 + dx) * s, y0 + (2.3 + dy) * s
        add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.2" class="rp"/>')
        text(x + (-8 if dx == 0 else 8), y + 4, f'{pin}', 'pnw', 'end' if dx == 0 else 'start')
        lab = func[nets[pin]]
        if dx == 0:
            text(x0 - 6, y + 4, lab, 'tiny', 'end')
        else:
            text(x0 + 12.7 * s + 6, y + 4, lab, 'tiny')
    text(x0 + 6.35 * s, y0 + 29 * s + 16, '12,7 × 29 × 15,7 мм', 'tiny', 'middle')


def tables(x0, y0):
    text(x0, y0, 'Кто управляет нагрузкой', 'h3')
    rows = [('Нагрузка', 'Катушки выключены: штат', 'Катушки включены: GemilaiMate'),
            ('Помпа', 'штатный выход помпы', 'RobotDyn, J8: давление и профили'),
            ('Клапан пролива', 'штатный выход клапана', 'SSR клапана, J9'),
            ('ТЭН бойлера', 'H2, SSR зашунтирован K2', 'H2 и SSR нагрева последовательно, J10: PID'),
            ('Пар, ТЭН H1', 'штатная плата', 'не бывает: открытая ручка возвращает нагрузки штату')]
    cw = [130, 200, 290]
    for i, row in enumerate(rows):
        x = x0
        for j, cell in enumerate(row):
            text(x, y0 + 24 + i * 18, cell, 's b' if i == 0 or j == 0 else 's')
            x += cw[j]
    y = y0 + 24 + len(rows) * 18 + 22
    text(x0, y, 'Клеммники макетки 5,08 мм, провод 1–1,5 мм² в силиконовой изоляции', 'h3')
    for i, name in enumerate(L.terminals):
        t = L.terminals[name]
        rest = ' · '.join(f'{j + 1} — {lab}' for j, lab in enumerate(t['labels']))
        text(x0, y + 22 + i * 18, f'{name}:', 's b')
        text(x0 + 34, y + 22 + i * 18, rest, 's')
    y += 22 + len(L.terminals) * 18 + 18
    text(x0, y, 'Когда прошивка включает реле (GPIO5 = 1): только вручную', 'h3')
    lines = ['Настройка WebUI «Помпой, клапаном пролива и ТЭНом управляет GemilaiMate», на остановленной машине. Включает,',
             'когда есть связь и нет ошибок, ручка пара закрыта и проверена на обрыв, панель не трогали 60 с, с включения машины',
             'прошло 30 с. После включения машины и после пара настройку выключить и включить снова. Отпускает при выключении',
             'настройки и при открытии ручки пара; потеря связи реле не трогает. Перед переключением помпа, клапан и нагрев',
             'Compact выключаются и блокируются, перед включением ручка проверяется ещё раз. При тепловой ошибке реле стоят.']
    for i, s in enumerate(lines):
        text(x0, y + 20 + i * 16, s, 's')
    y += 20 + len(lines) * 16 + 14
    text(x0, y, 'Изоляция', 'h3')
    lines = ['G2RL: катушка–контакты 5 кВ, путь утечки 8 мм, усиленная изоляция. На макетке сеть отстоит от низковольтной',
             f'меди на {L.MAINS_GAP * L.PITCH - L.PAD:.1f}'.replace('.', ',') + ' мм и больше, сетевые цепи друг от друга — на 3 мм и больше. '
             'K1: 8 А 250 В~ на полюс, K2: 16 А 250 В~.']
    for i, s in enumerate(lines):
        text(x0, y + 20 + i * 16, s, 's')


def render():
    errors, _, _ = L.verify()
    if errors:
        sys.exit('layout check failed:\n  ' + '\n  '.join(errors))
    add(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
        'aria-label="Реле переключения штат и GemilaiMate: GPIO5 Compact через R10 открывает AO3400A, он включает '
        'катушки K1 и K2 от J10.1 через перемычку JP1, D1 на катушках. K1 переключает помпу между штатным выходом и '
        'RobotDyn и клапан пролива между штатным выходом и SSR J9. K2 шунтирует SSR нагрева, пока катушка выключена. '
        'Распиновки реле, таблица режимов и клеммников.">')
    add('''<style>
.s{font:11.5px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.b{font-weight:700}
.tiny{font:10px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#3b4046}
.pn{font:700 9.5px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.pnw{font:700 9px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#fff}
.h1{font:700 21px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.h3{font:700 13px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.t{font:12px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.zl{font:700 11.5px "Helvetica Neue",Helvetica,Arial,sans-serif}
.bg{fill:#fff}
.zone-lv{fill:#eef6ec;stroke:#7aa874;stroke-width:1.2}
.zone-hot{fill:#fbefec;stroke:#d58a7c;stroke-width:1.2}
.board{fill:#1f6b4a;stroke:#0d3d29;stroke-width:1.2}
.sw{font:11.5px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#fff}
.tw{font:10px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#e6f2ec}
.blk{fill:#fff;stroke:#1d2125;stroke-width:1.4}
.stock{fill:#efe8dc;stroke:#6b5a3e;stroke-width:1.4}
.part{fill:#f4f1ea;stroke:#1d2125;stroke-width:1.3}
.coil{fill:#fff;stroke:#1d2125;stroke-width:1.4}
.turn{fill:none;stroke:#1d2125;stroke-width:1.2}
.relay{fill:#2c3034;stroke:#111;stroke-width:1.2}
.rp{fill:#d9dcdf;stroke:#5f6468;stroke-width:1}
.capbar{fill:#1d2125}
.tmark{fill:#4f9e68;stroke:#2c5c3b;stroke-width:1}
.w{fill:none;stroke:#1d2125;stroke-width:1.6;stroke-linejoin:round}
.v5{fill:none;stroke:#e0703a;stroke-width:2.4;stroke-linejoin:round}
.kd{fill:none;stroke:#6b7177;stroke-width:2.4;stroke-linejoin:round}
.g5{fill:none;stroke:#0f7c86;stroke-width:2.2;stroke-linejoin:round}
.gnd{fill:none;stroke:#1d2125;stroke-width:2.2;stroke-linejoin:round}
.ac{fill:none;stroke:#9b2d20;stroke-width:2.6;stroke-linejoin:round}
.acl{fill:none;stroke:#c0392b;stroke-width:2.6}
.acn{fill:none;stroke:#1f4fbf;stroke-width:2.6;stroke-linejoin:round}
.blade{fill:none;stroke:#1d2125;stroke-width:2.8;stroke-linecap:round}
.chan{stroke:#1d2125;stroke-width:2.4}
.bar{fill:none;stroke:#1d2125;stroke-width:2.4}
.diode{fill:#1d2125}
.dot{fill:#1d2125}
.dotm{fill:#9b2d20}
.dotf{fill:#1d2125}
.pin{fill:#c9a227;stroke:#5c4a10}
.open{fill:#fff;stroke:#1d2125;stroke-width:1.6}
</style>''')
    add(f'<rect x="0" y="0" width="{W}" height="{H}" class="bg"/>')
    text(30, 40, 'Реле переключения «штат / GemilaiMate»: подробная схема подключения', 'h1')
    text(30, 64, 'Прототип, не собран. Катушки выключены — помпа, клапан пролива и ТЭН бойлера работают от штатной '
         'платы, как без GemilaiMate. Катушки включены — от выходов Compact. Реле и драйвер стоят на макетке отвода.', 't')
    coil_driver(44, 120)
    mains(700, 120)
    text(44, 700, 'Выводы реле, вид сверху, как на макетке', 'h3')
    pinout(140, 740, 'K1')
    pinout(440, 740, 'K2')
    tables(700, 810)
    add('</svg>')
    return '\n'.join(o) + '\n'


ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('--check', action='store_true', help='fail if the committed SVG is stale')
svg = render()
if ap.parse_args().check:
    if not OUT.exists() or OUT.read_text() != svg:
        sys.exit(f'{OUT.relative_to(REPO)} is stale: run tools/build_ntc_tap_relays_svg.py')
    print(f'PASS {OUT.relative_to(REPO)} matches the perfboard layout')
else:
    OUT.write_text(svg)
    print('written', OUT.relative_to(REPO))
