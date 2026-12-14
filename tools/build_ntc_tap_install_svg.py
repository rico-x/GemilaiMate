#!/usr/bin/env python3
"""Installation map for docs/gemilai-3007-ntc-tap.md: what is connected where in the machine, in which stage, and what
is checked at each stage.

Every wire into the machine carries a badge: the letter is the stage (A-H), the number is the row of the intervention
table in the doc. Blocks are placed by hand; pin names follow the connection table of the doc and
tools/ntc_tap_perfboard_layout.py. --check fails when the committed SVG is stale.
"""
import argparse, sys
from pathlib import Path
from html import escape

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / 'docs/gemilai-3007-ntc-tap-install.svg'
W, H = 1850, 1190
o = []
add = o.append

STAGES = {
    'A': '#5f666d', 'B': '#2e8540', 'C': '#1c86a8', 'D': '#d4761f',
    'E': '#c0392b', 'F': '#7d3c98', 'G': '#2f3e4e', 'H': '#8a6a4f',
}


def text(x, y, s, cls='s', anchor='start', fill=None):
    f = f' fill="{fill}"' if fill else ''
    add(f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" text-anchor="{anchor}"{f}>{escape(s)}</text>')


def lines(x, y, rows, cls='s', anchor='start', step=13):
    for i, s in enumerate(rows):
        text(x, y + i * step, s, cls, anchor)


def wire(pts, cls):
    p = ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    add(f'<polyline points="{p}" class="halo"/>')
    add(f'<polyline points="{p}" class="{cls}"/>')


def box(x, y, w, h, cls, rx=5):
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" class="{cls}"/>')


def block(x, y, w, h, title, sub=(), cls='new'):
    box(x, y, w, h, cls)
    dark = cls == 'board'
    text(x + w / 2, y + 18, title, 'sw b' if dark else 's b', 'middle')
    lines(x + w / 2, y + 32, sub, 'tw' if dark else 'tiny', 'middle', 12)


def dot(x, y):
    add(f'<circle cx="{x}" cy="{y}" r="3.2" class="dot"/>')


def pin(x, y):
    add(f'<rect x="{x - 3.5}" y="{y - 3.5}" width="7" height="7" class="pin"/>')


def badge(x, y, label):
    c = STAGES[label[0]]
    r = 11 if len(label) <= 2 else 12.5
    add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" stroke="#fff" stroke-width="1.6"/>')
    text(x, y + 3.6, label, 'bdg', 'middle')


def resistor(x, y, label, w=30):
    box(x, y - 6, w, 12, 'res', 2)
    text(x + w / 2, y - 9, label, 'tiny', 'middle')


def netlabel(x, y, name, cls):
    """Mains net flag pointing right from (x, y)."""
    add(f'<path d="M{x} {y - 7} h18 l7 7 l-7 7 h-18 z" class="{cls}"/>')
    text(x + 10, y + 4, name, 'flag', 'middle')


# ------------------------------------------------------------------ machine side
def machine():
    box(30, 84, 260, 1086, 'zone-stock', 8)
    text(44, 104, 'МАШИНА · ШТАТНОЕ', 'zl', fill='#6b5a3e')

    # mains source and the one tap point
    block(48, 112, 224, 46, 'Сеть 230 В', ('вилка → выключатель → защита машины',), 'stock')
    wire([(160, 158), (160, 172)], 'keep')
    text(166, 168, 'штатно', 'tiny')
    wire([(272, 126), (318, 126)], 'acl')
    wire([(272, 144), (318, 144)], 'acn')
    netlabel(318, 126, 'L', 'fl')
    netlabel(318, 144, 'N', 'fn')
    badge(366, 135, 'D4')
    lines(384, 131, ('точка подключения к сети:', 'L, N после выключателя и защиты'), 'tiny', step=12)

    # stock board
    block(48, 172, 202, 688, 'Штатная плата Gemilai', ('YZ-CRM3007H-P', 'плата и прошивка не меняются'), 'stock')
    badge(232, 190, 'A')
    rows = [(240, 'PCB-D +5V'), (262, 'PCB-D GND'), (310, 'PCB-C.2 кнопки'), (360, 'SW ручка пара'),
            (410, 'NTC1 бойлер'), (460, 'NTC2 термоблок'), (640, 'выход помпы'), (720, 'выход клапана'),
            (780, 'H2 нагрев бойлера')]
    for y, name in rows:
        text(242, y + 4, name, 'tiny b', 'end')
        pin(250, y)
    badge(78, 530, 'F11')
    lines(96, 526, ('уставка H‑1 выше', 'рабочей GemilaiMate'), 'tiny', step=12)
    lines(60, 806, ('H1, пар, термоблок,', 'прочие клапаны, PE,', 'термовыключатели —', 'без изменений'), 'tiny', step=12)
    text(60, 886, 'Y — Y-переходник у разъёма.', 'tiny')
    lines(60, 902, ('PCB-C, SW, PCB-D: как', 'отвести без пайки к плате,', 'не определено.'), 'tiny', step=12)
    text(60, 956, 'Резисторы — у точки отвода.', 'tiny')


def taps():
    """B5-B9: low-voltage taps into the perfboard, resistors at the tap point."""
    spec = [(240, 'L3', '22 Ом', 'B9', False), (262, 'L5', None, None, False), (310, 'P3', '100 кОм', 'B7', False),
            (360, 'Q3', '100 кОм', 'B8', False), (410, 'N3', '10 кОм', 'B5', True), (460, 'O3', '10 кОм', 'B6', True)]
    for y, hole, res, b, y_adapter in spec:
        cls = 'gndw' if res is None else 'lv'
        wire([(250, y), (380, y)], cls)
        if y_adapter:
            text(262, y - 5, 'Y', 'tiny b', 'middle')
        if res:
            resistor(272, y, res)
        if b:
            badge(342, y - (11 if b == 'B9' else 0), b)
        text(386, y + 4, hole, 'pn')
    text(342, 278, 'GND', 'tiny', 'middle')


# ------------------------------------------------------------------ perfboard
def perfboard():
    box(380, 210, 340, 590, 'pb', 6)
    box(380, 210, 340, 300, 'pb-stock', 6)
    text(550, 228, 'Макетка отвода и реле', 's b', 'middle')
    text(550, 242, '5 × 7 см, 18 × 24 · готовится и проверяется до монтажа', 'tiny', 'middle')
    text(712, 500, 'сторона штатной платы: как под сетью', 'tiny', 'end')
    block(430, 280, 110, 52, 'ADS1115', ('0x48, A0–A3',), 'mod')
    block(580, 280, 110, 52, 'ISO1540', ('развязка I²C',), 'mod')
    wire([(540, 306), (580, 306)], 'lvn')
    block(430, 560, 120, 52, 'K1 G2RL-2', ('помпа и клапан',), 'mod')
    block(580, 560, 120, 52, 'K2 G2RL-1-E', ('шунт SSR нагрева',), 'mod')
    lines(550, 640, ('ключ SSR, драйвер катушек, JP1', 'катушки выключены — нагрузки у штатной платы'), 'tiny',
          'middle', 12)
    text(712, 528, 'сеть 230 В', 'tiny', 'end')
    for y, name in ((640, 'X5.1'), (720, 'X6.1')):
        pin(380, y)
        text(386, y - 6, name, 'pn')
    for y, name in ((300, 'X3, X4'), (440, 'J10'), (640, 'X5.3'), (720, 'X6.3')):
        pin(720, y)
        text(714, y - 6, name, 'pn', 'end')
    for x, name in ((420, 'X5.2'), (500, 'X6.2'), (600, 'X7.1'), (650, 'SSR±'), (700, 'X7.2')):
        pin(x, 800)
        text(x, 790, name, 'pn', 'middle')


# ------------------------------------------------------------------ Compact, modules, loads
def compact_side():
    block(790, 210, 170, 310, 'Compact 0.3.1', ('ESP32-S3', 'питание только своё, J4'), 'board')
    for y, name in ((300, 'J18'), (440, 'J10')):
        pin(790, y)
        text(797, y + 4, name, 'pnw')
    for y, name in ((270, 'J6'),):
        pin(960, y)
        text(953, y + 4, name, 'pnw', 'end')
    pin(930, 210)
    text(924, 204, 'J4', 'pn', 'end')
    for x, name in ((830, 'J8'), (935, 'J9')):
        pin(x, 520)
        text(x, 512, name, 'pnw', 'middle')
    # harnesses
    wire([(720, 300), (790, 300)], 'hn')
    badge(755, 300, 'B')
    lines(755, 322, ('I²C,', '3V3, GND,', 'GPIO5'), 'tiny', 'middle', 11)
    wire([(720, 440), (790, 440)], 'hn')
    badge(755, 440, 'D')
    lines(755, 462, ('5 В, GND,', 'нагрев'), 'tiny', 'middle', 11)

    # 5 V supply and pressure sensor
    block(1010, 120, 120, 60, 'Блок 5 В', ('изолированный, 2 А',))
    wire([(1010, 150), (930, 150), (930, 210)], 'hn')
    badge(970, 150, 'D')
    text(900, 180, 'этап B: внешний адаптер', 'tiny', 'end')
    wire([(1130, 140), (1150, 140)], 'acl')
    add('<rect x="1150" y="135" width="16" height="10" rx="2" class="fuse"/>')
    text(1158, 130, 'T2A', 'tiny b', 'middle')
    wire([(1166, 140), (1180, 140)], 'acl')
    netlabel(1180, 140, 'L', 'fl')
    wire([(1130, 162), (1180, 162)], 'acn')
    netlabel(1180, 162, 'N', 'fn')
    badge(1222, 151, 'D4')

    block(1010, 240, 120, 60, 'Датчик давления', ('XDB401, G1/4',))
    wire([(1010, 270), (960, 270)], 'hn')
    badge(985, 270, 'C')

    # RobotDyn and the valve SSR under the Compact
    block(790, 600, 90, 80, 'RobotDyn', ('диммер', 'помпы'))
    block(890, 600, 90, 80, 'SSR клапана', ('G3MB',))
    wire([(830, 520), (830, 600)], 'hn')
    badge(830, 560, 'D')
    wire([(935, 520), (935, 600)], 'hn')
    badge(935, 560, 'D')
    for x, name, cls, fl in ((812, 'L', 'acl', 'fl'), (850, 'N', 'acn', 'fn')):
        wire([(x, 680), (x, 694)], cls)
        add(f'<path d="M{x - 7} 694 h14 v14 l-7 6 l-7 -6 z" class="{fl}"/>')
        text(x, 705, name, 'flag', 'middle')
    badge(870, 724, 'D4')
    wire([(980, 630), (1000, 630)], 'acl')
    netlabel(1000, 630, 'L', 'fl')
    badge(1044, 630, 'D4')

    # loads through K1
    wire([(250, 640), (380, 640)], 'ld')
    badge(318, 640, 'E1')
    wire([(790, 640), (720, 640)], 'ld')
    text(755, 626, 'LOAD', 'tiny', 'middle')
    badge(755, 640, 'E1')
    wire([(250, 720), (380, 720)], 'ld')
    badge(318, 720, 'E2')
    wire([(935, 680), (935, 750), (720, 750), (720, 720)], 'ld')
    text(828, 744, 'OUT', 'tiny', 'middle')
    badge(790, 750, 'E2')

    block(370, 880, 100, 52, 'Помпа', ('N штатный',), 'stock')
    block(475, 880, 95, 52, 'Клапан', ('пролива', 'N штатный'), 'stock')
    wire([(420, 800), (420, 880)], 'ld')
    badge(420, 846, 'E1')
    wire([(500, 800), (500, 880)], 'ld')
    badge(500, 846, 'E2')

    # boiler heater: SSR in series with H2, K2 NC across it
    block(590, 880, 120, 52, 'SSR нагрева', ('GSR2-1-25A',))
    text(592, 946, 'варистор параллельно 1/L1–2/T1', 'tiny')
    wire([(250, 780), (300, 780), (300, 968), (578, 968), (578, 862), (600, 862)], 'ld')
    badge(318, 780, 'E3')
    wire([(600, 800), (600, 880)], 'ld')
    wire([(700, 800), (700, 880)], 'ld')
    dot(600, 862)
    dot(700, 862)
    badge(600, 830, 'E3')
    badge(700, 830, 'E3')
    wire([(650, 800), (650, 880)], 'lvn')
    badge(650, 846, 'D')
    text(604, 876, '1/L1', 'pn')
    text(696, 876, '2/T1', 'pn', 'end')
    block(790, 880, 110, 52, 'ТЭН бойлера', ('N штатный',), 'stock')
    wire([(700, 862), (845, 862), (845, 880)], 'ld')
    badge(770, 862, 'E3')
    text(440, 962, 'H2 → SSR → ТЭН', 'tiny')


def hydraulics():
    y = 1010
    text(380, 1000, 'Гидравлика', 'tiny b')
    for x, w, name in ((380, 70, 'Бак'), (490, 80, 'Помпа'), (700, 60, 'OPV'), (800, 80, 'Бойлер')):
        box(x, y, w, 34, 'stock', 4)
        text(x + w / 2, y + 21, name, 'tiny b', 'middle')
    for x1, x2 in ((450, 490), (570, 650), (650, 700), (760, 800)):
        wire([(x1, y + 17), (x2, y + 17)], 'water')
    text(890, y + 21, '→ группа и пар', 'tiny')
    add(f'<rect x="642" y="{y + 9}" width="16" height="16" class="tee"/>')
    badge(650, y + 50, 'C10')
    text(668, y + 54, 'тройник', 'tiny')
    wire([(1130, 270), (1150, 270), (1150, 985), (650, 985), (650, y + 9)], 'water')
    text(1144, 600, 'трубка к тройнику', 'tiny', 'end')


def legend(x, y):
    text(x, y, 'Обозначения', 'h3')
    items = [('acl', 'сеть L'), ('acn', 'сеть N'), ('ld', 'провод нагрузки 230 В'),
             ('lv', 'отвод логики штатной платы'), ('hn', 'жгут Compact, 5 / 3,3 В'), ('water', 'вода'),
             ('keep', 'штатное, не трогать')]
    for i, (cls, name) in enumerate(items):
        xx, yy = x + (i % 4) * 190, y + 20 + (i // 4) * 20
        wire([(xx, yy - 4), (xx + 34, yy - 4)], cls)
        text(xx + 42, yy, name, 'tiny')
    badge(x + 8, y + 72, 'E1')
    text(x + 26, y + 76, 'этап E, пункт 1 таблицы вмешательств; буква без числа — жгут Compact или макетки', 'tiny')


# ------------------------------------------------------------------ stages panel
PANEL = [
    ('A', 'Замеры, ничего не подключая', 'Между замерами машина из розетки. Сфотографировать и подписать разъёмы.',
     ['Развязка: GND PCB-D ↔ L и N вилки больше 20 МОм. Меньше — стоп,',
      '   ISO1540 не годится',
      'Контакты PCB-D, PCB-C.2, SW, NTC1, NTC2 найдены замером',
      'SW = 5V PCB-D ±0,05 В при закрытой ручке; подтяжка NTC от тех же 5 В',
      'Термовыключатели и предохранители в цепи ТЭНа бойлера на месте']),
    ('B', 'Отвод логики · B5–B9, сеть не трогать',
     'Y-переходники NTC, отводы PCB-C.2, SW, PCB-D, резисторы у точки отвода. Макетка → J18. Compact — '
     'от внешнего адаптера 5 В в J4.',
     ['Прозвонка: сторона штатной платы ↔ GND Compact — обрыв',
      'Лог: 5 В в пределах 4,5–5,5 В, температура кофе и термоблока комнатная',
      'S1, S2, Power распознаются; ручка: открыта 2,5 В, закрыта 5 В',
      'Падение на 22 Ом 0,07–0,11 В',
      'Температура против термометра в 2–3 точках; H‑1 держится, как до отвода']),
    ('C', 'Датчик давления · C10', 'Слить воду. Тройник G1/4 после помпы перед OPV, датчик → J6.',
     ['Нет течи на штатном проливе',
      'В покое около 0 бар, при проливе давление растёт']),
    ('D', 'Питание модулей · D4, нагрузки у штатной платы',
     'Машина из розетки. L, N: через T2A → блок 5 В → J4, → RobotDyn AC-IN, L → SSR клапана. Жгуты J8, J9, '
     'J10, SSR нагрева на лампе. Вилки X5–X7 сняты.',
     ['J10 на лампе: следует PID, гаснет при 0 и через 20 с после потери BLE',
      'Без настройки реле не включаются; с настройкой — через 60 с тишины',
      'X5.2–X5.3, X6.2–X6.3 замкнуты, X7 разомкнут; JP1 снят — реле молчат',
      'Снять провод SW — реле не включаются; открыть ручку — реле отпускают']),
    ('E', 'Нагрузки через реле · E1–E3, машина из розетки',
     'Помпа и клапан через переходники 6,3 мм на X5, X6. SSR нагрева в разрыв H2 → ТЭН, X7 параллельно ему.',
     ['JP1 снят: налив, нагрев, пролив и пар — как у штатной машины',
      'JP1 надет: пролив от GemilaiMate по профилю давления',
      'Ручка пара во время пролива: реле отпускают, пар штатный']),
    ('F', 'Нагрев через SSR · F11', 'Уставку H‑1 поднять на несколько градусов выше рабочей, затем автотюн.',
     ['Заводская прошивка держит долгий нагрев ниже уставки без ошибки',
      'При зависшем включённом SSR бойлер останавливается на H‑1']),
    ('G', 'Отказы контроллера', None,
     ['«W» в USB-консоль: не позже 5 с сброс, выходы выключены',
      'Программный сброс: реле снова включены, выходы выключены, время замерить',
      'Сброс после тепловой ошибки: ТЭН не греет, дисплей показывает ошибку']),
    ('H', 'Закрепление в корпусе', None,
     ['Модули закреплены, провода не натянуты и не касаются горячих узлов',
      'После закрытия корпуса ещё раз налив, пролив и пар']),
]


def wrap(s, limit):
    out, cur = [], ''
    for word in s.split():
        if cur and len(cur) + 1 + len(word) > limit:
            out.append(cur)
            cur = word
        else:
            cur = f'{cur} {word}' if cur else word
    if cur:
        out.append(cur)
    return out


def panel(x0, y0):
    box(x0 - 16, 84, W - x0 - 14, 1086, 'zone-panel', 8)
    text(x0, y0, 'Порядок монтажа и проверки', 'h2')
    text(x0, y0 + 18, 'Следующий этап — только после всех проверок предыдущего.', 'tiny')
    y = y0 + 44
    for letter, title, todo, checks in PANEL:
        badge(x0 + 11, y - 4, letter)
        text(x0 + 30, y, title, 'h3')
        y += 18
        if todo:
            for row in wrap(todo, 84):
                text(x0 + 30, y, row, 'tiny')
                y += 13
        for c in checks:
            if c.startswith('   '):
                text(x0 + 44, y, c.strip(), 'tiny')
            else:
                text(x0 + 32, y, '✓', 'tiny b', fill=STAGES[letter])
                text(x0 + 44, y, c, 'tiny')
            y += 13
        y += 12
    y += 4
    text(x0, y, 'Откат на любом этапе: снять переходники и отводы, вернуть штатные разъёмы.', 'tiny b')
    y += 16
    for row in wrap('Не определено: отвод PCB-C, SW и PCB-D без пайки к плате; точка подключения к сети; клеммы H2 '
                    'и ТЭНа и ток ТЭНа; резьба тройника.', 92):
        text(x0, y, row, 'tiny')
        y += 13
    return y


def render():
    add(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
        'aria-label="Монтаж отвода NTC и реле в Gemilai 3007: что куда подключается, этапы A–H и проверки. '
        'Отводы логики штатной платы через резисторы у точки отвода идут на макетку, макетка — на Compact. '
        'Датчик давления на тройнике после помпы. Сеть после выключателя питает блок 5 В, RobotDyn и SSR клапана. '
        'Помпа и клапан идут через K1 на макетке, SSR нагрева стоит в разрыве H2 → ТЭН, K2 шунтирует его.">')
    add('''<style>
.s{font:11.5px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.b{font-weight:700}
.tiny{font:10.5px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#2f343a}
.pn{font:700 9.5px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.pnw{font:700 9.5px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#fff}
.bdg{font:700 9.5px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#fff}
.flag{font:700 9.5px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#fff}
.h1{font:700 21px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.h2{font:700 16px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.h3{font:700 12.5px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.t{font:12px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#1d2125}
.zl{font:700 11.5px "Helvetica Neue",Helvetica,Arial,sans-serif}
.bg{fill:#fff}
.zone-stock{fill:#f6f1e7;stroke:#c9b48e;stroke-width:1.2}
.zone-panel{fill:#f5f7f9;stroke:#c3cad1;stroke-width:1.2}
.stock{fill:#efe8dc;stroke:#6b5a3e;stroke-width:1.4}
.new{fill:#fff;stroke:#1d2125;stroke-width:1.4}
.mod{fill:#fff;stroke:#5f666d;stroke-width:1.2}
.board{fill:#1f6b4a;stroke:#0d3d29;stroke-width:1.2}
.sw{font:11.5px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#fff}
.tw{font:10.5px "Helvetica Neue",Helvetica,Arial,sans-serif;fill:#e6f2ec}
.pb{fill:#fbeeee;stroke:#a5463a;stroke-width:1.4}
.pb-stock{fill:#f7f3fb;stroke:#a5463a;stroke-width:1.4;stroke-dasharray:5 3}
.res{fill:#f4f1ea;stroke:#1d2125;stroke-width:1.2}
.pin{fill:#c9a227;stroke:#5c4a10}
.dot{fill:#1d2125}
.fuse{fill:#fff;stroke:#9b2d20;stroke-width:1.6}
.tee{fill:#fff;stroke:#1c86a8;stroke-width:2}
.fl{fill:#c0392b}
.fn{fill:#1f4fbf}
.halo{fill:none;stroke:#fff;stroke-width:7;stroke-linejoin:round}
.acl{fill:none;stroke:#c0392b;stroke-width:2.6;stroke-linejoin:round}
.acn{fill:none;stroke:#1f4fbf;stroke-width:2.6;stroke-linejoin:round}
.ld{fill:none;stroke:#8e2a1e;stroke-width:3;stroke-linejoin:round}
.lv{fill:none;stroke:#b0602a;stroke-width:2;stroke-linejoin:round}
.gndw{fill:none;stroke:#1d2125;stroke-width:2;stroke-linejoin:round}
.lvn{fill:none;stroke:#5f666d;stroke-width:2;stroke-linejoin:round}
.hn{fill:none;stroke:#2a6bcf;stroke-width:4;stroke-linejoin:round}
.water{fill:none;stroke:#1c86a8;stroke-width:3;stroke-linejoin:round;stroke-dasharray:7 4}
.keep{fill:none;stroke:#9aa0a6;stroke-width:2.4;stroke-dasharray:4 3}
</style>''')
    add(f'<rect x="0" y="0" width="{W}" height="{H}" class="bg"/>')
    text(30, 40, 'Монтаж отвода NTC и реле в Gemilai 3007: что куда подключается, порядок и проверки', 'h1')
    text(30, 64, 'Прототип, не собран. Буква — этап монтажа, число — пункт таблицы вмешательств в документе. '
         'Блоки расположены условно, контакты — по таблице подключения.', 't')
    machine()
    taps()
    perfboard()
    compact_side()
    hydraulics()
    legend(380, 1086)
    panel(1290, 112)
    add('</svg>')
    return '\n'.join(o) + '\n'


ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('--check', action='store_true', help='fail if the committed SVG is stale')
args = ap.parse_args()
svg = render()
if args.check:
    if not OUT.exists() or OUT.read_text() != svg:
        sys.exit(f'{OUT.relative_to(REPO)} is stale: run tools/build_ntc_tap_install_svg.py')
    print(f'PASS {OUT.relative_to(REPO)} is current')
else:
    OUT.write_text(svg)
    print('written', OUT.relative_to(REPO))
