"""Colour mounting sheets. Coordinates are physical pad centres in the top view, in mm."""
from html import escape
from pathlib import Path
import re

# Separate colours by family on the overview and by value on the picking sheets.
FAMILIES = {
    'R': ('#69baff', 'Резисторы'), 'C': ('#63dfb2', 'Конденсаторы'),
    'U': ('#b59bfd', 'Микросхемы и ESP32'), 'Q': ('#f592c1', 'Транзисторы'),
    'D': ('#ff977d', 'Диоды и TVS'), 'F': ('#fadc58', 'Предохранители'),
    'SW': ('#a1da60', 'Кнопки'), 'USB': ('#6cdfe8', 'USB-C'),
    'J': ('#ffc071', 'Гнёзда модулей'), 'DNP': ('#ebedf0', 'Оставить пустыми'),
}
VALUES = {
    '0R': ('#9daabd', '0 Ом'), '22R 1%': ('#b09dec', '22 Ом'),
    '100R 1%': ('#6de5db', '100 Ом'), '180R 1%': ('#fac95b', '180 Ом'),
    '330R 1%': ('#ff8b79', '330 Ом'), '470R 1%': ('#bad65b', '470 Ом'),
    '1k 1%': ('#56aaff', '1 кОм'), '2k 1%': ('#f99cce', '2 кОм'),
    '4.7k 1%': ('#eaae73', '4,7 кОм'), '5.1k 1%': ('#c4bfff', '5,1 кОм'),
    '10k 1%': ('#8edba3', '10 кОм'), '47k 1%': ('#ffdeaf', '47 кОм'),
    '100k 1%': ('#75c4d5', '100 кОм'),
    '10nF 50V C0G': ('#b6d95a', '10 нФ · 50 В · C0G'),
    '100nF 50V X7R': ('#66dfb9', '100 нФ · 50 В · X7R'),
    '1uF 16V X7R': ('#89caff', '1 мкФ · 16 В · X7R'),
    '10uF 16V X7R': ('#ffcc66', '10 мкФ · 16 В · X7R'),
}
OTHER = {
    'U1': '#bdaaf8', 'U2': '#dc9ee0', 'U3': '#b392f9', 'U4': '#94dbee',
    'U5': '#fc9c82', 'U6': '#9caafa', 'U7': '#d4afff', 'Q1': '#fa97c4',
    'Q2': '#f4bca3', 'D1': '#ffe19c', 'D3': '#ff9079', 'F1': '#d5da64',
    'F2': '#b0dd99', 'SW1': '#93d353', 'SW2': '#93d2ae', 'J1': '#6de1ec',
    'J2': '#f7b76c', 'J3': '#f59d68', 'J19': '#ebd068',
}
PORTS = {
    'J4': ('#fc997f', 'Питание 5 В · XH'), 'J5': ('#78bdfa', 'Дисплей 5 В'),
    'J6': ('#ac9af9', 'Давление'), 'J7': ('#ffc165', 'Кнопки'),
    'J8': ('#63dec1', 'Помпа · RobotDyn'), 'J9': ('#f595bf', 'Клапан · SSR'),
    'J10': ('#ebedf0', 'Нагрев · не ставить'), 'J11': ('#adde65', 'Помол · ALT SSR'),
    'J12': ('#83d8ed', 'Уровень · VL53L0X'), 'J13': ('#dbaff5', 'Внешняя Alba'),
    'J14': ('#ffe074', 'Индикатор RGBW'), 'J15': ('#eead94', 'Подсветка'),
}
CORRECTIONS = {'R7': '2k 1%', 'R8': '330R 1%', 'R43': '1k 1%'}
OMIT = {'R42', 'J10', 'J16', 'J17', 'J18'}


def family(ref):
    if ref in OMIT:
        return 'DNP'
    return 'USB' if ref == 'J1' else ref.rstrip('0123456789')


def detail(ref, value):
    if ref in PORTS:
        return PORTS[ref]
    if ref in OMIT:
        return FAMILIES['DNP']
    if value in VALUES:
        return VALUES[value]
    return OTHER[{'Q3': 'Q2', 'D2': 'D1'}.get(ref, ref)], {
        'J2': 'ADS1115', 'J3': 'MAX31855', 'J19': 'CJMCU-0102',
        'F1': 'PTC 0,5 А', 'F2': 'PTC 1,5 А',
    }.get(ref, value)


def key(ref):
    return int(re.search(r'\d+', ref)[0])


def label(x, y, txt, size, vertical=False):
    rot = f' transform="rotate(-90 {x} {y})"' if vertical else ''
    return f'<text x="{x}" y="{y}" dy=".35em" font-size="{size}"{rot}>{escape(txt)}</text>'


def rect(x, y, w, h, color, extra=''):
    return (f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" '
            f'rx=".27" fill="{color}" {extra}/>')


def footprint(c, color, back, width, show, title, highlight=False):
    ref = c['designator']
    pads = c['physical_pads'] or c['pins']
    # The level converter straddles U6. Draw two isolated socket rows.
    rows = [pads[:5], pads[5:]] if ref == 'J19' else [pads]
    out = []
    for row in rows:
        pts = [(width - p['x'] if back else p['x'], p['y'], p['number']) for p in row]
        x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
        y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
        x, y = round((x0+x1)/2, 3), round((y0+y1)/2, 3)
        v = (y1-y0) > (x1-x0)
        cat = ref.rstrip('0123456789')
        m = {'J': 1.03, 'D': 1.34, 'F': 1.03, 'SW': .76}.get(cat, .72)
        a,b,w,h = x0-m, y0-m, x1-x0+2*m, y1-y0+2*m
        if cat in ('C','R'):
            length, thick = (4.8, 1.87) if '1206' in c['footprint'] else (3.5, 1.78)
            w,h = (thick,length) if v else (length,thick)
            a,b = x-w/2, y-h/2
        if ref=='U1':
            a,b,w,h = 6.63,.18,18.74,19.37
        if ref=='J1':
            a,b,w,h = 3.65,52.8,9.65,8.7
        if back:
            m = 2 if ref=='J4' else 1.75
            a,b,w,h = x0-m,y0-m,x1-x0+2*m,y1-y0+2*m
        out.append(rect(a,b,w,h,color,'class="omit"' if c['dnp'] else ''))
        if highlight and ref in CORRECTIONS:
            out.append(rect(a-.16,b-.16,w+.32,h+.32,'none','class="revised"'))
        if not show:
            continue
        if cat=='J' and ref!='J1':
            # Leave each header's first pad free for a square pin marker.
            for px,py,num in pts:
                if num=='1':
                    out.append(rect(px-.49,py-.49,.98,.98,'#102939','class="pin"'))
                else:
                    out.append(f'<circle cx="{px}" cy="{py}" r=".24" fill="#ffffff" opacity=".65"/>')
            if back:
                name=ref
                out.append(label(x, y+1.02, name, 1.32, v) if not v else label(x+1.05,y,name,1.32,True))
            else:
                name=ref
                if ref=='J19':
                    name += ' · A' if row[0]['number']=='1' else ' · B'
                out.append(rect(x-(.8 if v else 2.95),y-(2.95 if v else .8),
                                1.6 if v else 5.9,5.9 if v else 1.6,color,'stroke="none"'))
                out.append(label(x,y,name,1.24,v))
        elif cat in ('R','C'):
            out.append(label(x,y,ref,1.37 if len(ref)==3 else 1.48,v))
        elif cat=='D':
            px,py,_=pts[0]
            out.append(rect(px-(1.14 if v else .24),py-(.24 if v else 1.14),
                            2.28 if v else .48,.48 if v else 2.28,'#172939'))
            out.append(label(x,y,ref,1.68,v))
        elif ref in ('U1','U6','U7','J1','SW1','SW2','U3'):
            subtitle={'U1':'ESP32-S3','U6':'AHCT125','U7':'PCA9634D','J1':'USB-C',
                      'SW1':'RST','SW2':'BOOT','U3':'3,3 В'}[ref]
            out.append(label(x,y-1,ref,2.7 if ref=='U1' else 1.7 if cat!='SW' else 1.38))
            out.append(label(x,y+1.03,subtitle,1.62 if ref=='U1' else 1.03))
        else:
            out.append(label(x,y,ref,1.41))
        if cat in ('Q','U'):
            px,py,_=next(p for p in pts if p[2]=='1')
            out.append(f'<circle cx="{px}" cy="{py}" r=".43" class="pin"/>')
    info=escape(f'{ref} · {title}',quote=True)
    return (f'<g data-ref="{ref}" class="part" tabindex="0" role="button" aria-label="{info}"><title>{info}</title>'
            + ''.join(out) + '</g>') if show else '<g class="ghost">'+''.join(out)+'</g>'


def board(D, colors, back=False, highlight=False):
    d=D['d']
    w,h=d['size_mm']
    out=[f'<svg viewBox="-1 -8 {w+2} {h+10}" aria-label="Compact · {"низ" if back else "верх"}">',
         rect(0,0,w,h,'#eef4f7','class="pcb"')]
    a,b,e,_=d['module_body']
    if back:
        a,e=w-e,w-a
    out.extend([rect(a,b,e-a,-b,'#e1ebf2','class="antenna"'),label((a+e)/2,b/2,'АНТЕННА',1.65),
                label(20 if back else 54,-3.3,'НИЗ  ·  ЗЕРКАЛЬНО' if back else 'ВЕРХ  ·  СТОРОНА SMD',1.85)])
    for x,y in d['mounts_mm']:
        out.append(f'<circle cx="{w-x if back else x}" cy="{y}" r="1.55" class="hole"/>')
    for ref,c in D['parts'].items():
        if ref.startswith('TP'):
            continue
        if (c['side']=='back')!=back:
            for p in c['physical_pads']:
                if not p['smd']:
                    px=w-p['x'] if back else p['x']
                    out.append(f'<circle class="via" cx="{px}" cy="{p["y"]}" r=".41"/>')
    for ref,c in sorted(D['parts'].items(),key=lambda item:item[0] in colors):
        if ref.startswith('TP') or (c['side']=='back')!=back:
            continue
        color,title=colors.get(ref,('#d9e3ea',''))
        out.append(footprint(c,color,back,w,ref in colors,title,highlight))
    return ''.join(out)+'</svg>'


def render(D,bom):
    parts = {r:c for r,c in D['parts'].items() if not r.startswith('TP')}
    assert set(parts)==set(bom)
    assert {r for r,c in parts.items() if c['dnp']}==OMIT
    for ref,c in parts.items():
        row=bom[ref]
        assert (c['side'],int(c['dnp']),c['value']) == (row['Side'],int(row['DNP']),row['Description']), ref
    assert all(parts[r]['value']==value for r,value in CORRECTIONS.items())
    sheets=[]
    for page,(anchor,title,caption) in enumerate([
        ('front','Монтаж сверху','Сначала SMD, затем гнёзда. Съёмные модули установите после проверки платы.'),
        ('resistors','Резисторы по номиналам','Все резисторы 0805. Допуск 1% для всех номиналов, кроме перемычек 0 Ом.'),
        ('parts','Конденсаторы и остальные детали','Сверяйте маркировку U4 и U5, Q1 и Q2/Q3. Корпуса в каждой паре одинаковые.'),
        ('bottom','Кабельные разъёмы','Переверните плату слева направо. Вставляйте разъёмы снизу, паяйте сверху.'),
    ]):
        groups,colors={},{}
        for r,c in parts.items():
            fam=family(r)
            if (page==3)!=(c['side']=='back'):
                continue
            if page==1 and not r.startswith('R') or page==2 and (r.startswith('R') or c['dnp']):
                continue
            value=c['value']
            ink,name=detail(r,value)
            if page==0:
                ink,group=FAMILIES[fam]
            else:
                group=name
            colors[r]=ink,name
            groups.setdefault((ink,group),[]).append(r)
        assert len(colors)==[84,43,38,12][page]
        legend=[]
        for (ink,group),refs in groups.items():
            refs.sort(key=key)
            joined=' '.join(refs)
            first=refs[0]
            count=len(refs)
            if page==0:
                order=list(FAMILIES).index(family(first))
                positions=joined if family(first)=='DNP' else ('J1' if first=='J1' else family(first))
            elif page==1:
                order=99 if first=='R42' else list(VALUES).index(parts[first]['value'])
                positions=joined
            elif page==2:
                order=(list(VALUES).index(parts[first]['value']) if first.startswith('C') else
                       20+list(OTHER).index(first))
                positions=joined
            else:
                order=key(first)
                positions=first
            if page and first in OMIT:
                group='Не ставить' if first=='R42' else group
            legend.append((order,f'<button class="row" data-refs="{joined}" style="--ink:{ink}">'
                           f'<span class="dot"></span><b>{escape(group)}</b><span class="refs">{positions}</span>'
                           f'<small>{"×" if first in OMIT else count}</small></button>'))
        notes=[
            """<h3>Красная рамка · исправленные номиналы</h3>
            <div class="fix"><b>R7 · 2 кОм</b><b>R8 · 330 Ом</b><b>R43 · 1 кОм</b></div>
            <p>Подберите пару до пайки. С учётом погрешности оба резистора в пределах 1%, а R7 / R8 ≥ 6,15. Пример расчёта на листе 02.</p>
            <p>R43 подтягивает OE на J19 к 3,3 В. Припаяйте до установки гнёзд.</p>
            <p><b>Гнёзда сверху</b> · J2 — ADS1115, J3 — MAX31855. J19 — два ряда CJMCU-0102. Ряд A с выводом 1 — 3,3 В, ряд B — 5 В.</p>""",
            """<h3>Подбор пары для ID = 4</h3>
            <p>R7 от 1980 до 2020 Ом. R8 от 326,7 до 333,3 Ом. Весь интервал измерения должен попасть в допуск.</p>
            <p class="formula">(R7 − Δ7) / (R8 + Δ8) ≥ 6,15</p>
            <p>Δ7 и Δ8 — погрешности измерения в омах. При 2017 ± 1 Ом и 327,5 ± 0,2 Ом получаем 2016 / 327,7 ≈ 6,152. Пара годится. Ровно 2000 / 330 ≈ 6,061 — ниже порога.</p>
            <p><b>R41 ставить, R42 оставить пустым.</b> R27 и R28 ставить для встроенной U7. Пропустить оба при внешней Alba со своим PCA9634.</p>""",
            """<h3>Перед установкой модулей</h3>
            <p>10 мкФ — корпус 1206, остальные конденсаторы 0805. Полоса на D1–D3 показывает катод. У U3 широкая лапка сверху по карте. Проверьте пайку U6 под J19 и U7 под J2.</p>""",
            """<h3>Ориентация и проверка</h3>
            <p>J4 — JST XH 2,50 мм. Остальные — PH 2,00 мм. Квадрат — вывод 1. Ключ корпуса сверяйте с шелкографией снизу. J4–J9 — базовый комплект, J11–J15 ставьте по комплектации.</p>
            <p><b>J7</b> · 1 BREW, 2 STEAM, 3 и 4 GND. До подачи питания проверьте общую землю на обоих штырях.</p>
            <p><b>J11</b> · 1 +5 В, 2 GND, 3 ALT. Для проверки помола установите J11. AQY212EH и 620 Ом монтируются отдельно.</p>"""
        ][page]
        sheets.append(f'<section id="{anchor}" class="sheet sheet{page}">'
                      f'<header><div><div class="brand">GEMILAIMATE &nbsp; / &nbsp; COMPACT {D["rev"]}</div>'
                      f'<h1>{title}</h1></div><div class="folio">0{page+1} <span>/ 04</span></div></header>'
                      f'<main><div class="map">{board(D,colors,page==3,page<2)}<div class="caption">{caption}</div></div>'
                      f'<aside><div class="head"><span>{"Номинал" if page==1 else "Тип детали"}</span><span>Позиции</span><span>Шт.</span></div>'
                      +''.join(row for _,row in sorted(legend))+f'<div class="notes">{notes}</div></aside></main>'
                      '<footer><span>● Вывод 1 у U и Q &nbsp; / &nbsp; ▪ Контакт 1 у гнёзд &nbsp; / &nbsp; Полоса — катод &nbsp; / &nbsp; Пунктир — не ставить</span>'
                      '<span>76 × 61 мм &nbsp; · &nbsp; Схема увеличена</span></footer></section>')
    return Path(__file__).with_name('compact_mount_template.html').read_text().replace('<!--SHEETS-->',''.join(sheets))
