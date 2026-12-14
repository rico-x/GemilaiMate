#!/usr/bin/env python3
"""Drawings and coordinate lists for the double-sided 18 x 24 NTC tap perfboard in docs/gemilai-3007-ntc-tap.md.

Writes the assembly drawing, the copper map of both faces, the interactive map, the copper removal list,
the per-hole list and the connection table. --check fails when any of them is stale.
"""
import argparse, csv, io, sys
from pathlib import Path
from html import escape

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ntc_tap_perfboard_layout as L  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
FILES = {
    'remove-copper.csv': 'hardware/ntc-tap-perfboard/remove-copper.csv',
    'layout.csv': 'hardware/ntc-tap-perfboard/layout.csv',
    'holes.csv': 'hardware/ntc-tap-perfboard/holes.csv',
    'map.html': 'hardware/ntc-tap-perfboard/map.html',
    'overview.svg': 'docs/gemilai-3007-ntc-tap-perfboard.svg',
    'copper.svg': 'docs/gemilai-3007-ntc-tap-perfboard-copper.svg',
}
generated = {}


class _Csv(io.StringIO):
    def __init__(self, name):
        super().__init__(newline='')
        self.name = name

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        generated[FILES[self.name]] = '\ufeff' + self.getvalue()


def out(name):
    return _Csv(name)


def put(name, text):
    generated[FILES[name]] = text


err,owner,_=L.verify()
assert not err,err
with out('remove-copper.csv') as f:
    w=csv.writer(f)
    w.writerow(['Координата от A1 сверху','Столбец','Ряд','Верх','Низ','Стенка отверстия'])
    for c,r in sorted(L.stripped_pads(),key=lambda p:(p[1],p[0])):
        w.writerow([L.ref(c,r),L.col_name(c),r+1,'без меди','без меди','без металлизации'])
with out('layout.csv') as f:
    w=csv.writer(f)
    w.writerow(['Монтаж','Позиция','Вывод или номинал','Координаты с лицевой стороны','Цепи по порядку'])
    for k,i,c,r,n in L.pins: w.writerow(['снизу' if k=='U1' else 'сверху',k,i,L.ref(c,r),n])
    for k,_,fn in [('реле',L.relays,L.relay_pins),('клеммник',L.terminals,L.terminal_pins)]:
        for j in _:
            for i,c,r,n in fn(j):w.writerow([k,j,i,L.ref(c,r),n])
    for l,c,r,n,d in L.wires:w.writerow(['жгут',l,'',L.ref(c,r),n])
    for k,v,(a,n),(b,m),opt,t in L.smd:w.writerow(['снизу', k,v+(' опция' if opt else ''),L.ref(*a)+' '+L.ref(*b),n+' '+m])
    for k,v,(a,n),(b,m) in L.diodes:w.writerow(['снизу',k,v+' K A',L.ref(*a)+' '+L.ref(*b),n+' '+m])
    for k,q in L.sots.items():
        for i,(a,n) in zip(q['names'],q['pads']):w.writerow(['снизу',k,q['part']+' '+i,L.ref(*a),n])
    for k,n,a,b in L.jumpers:w.writerow(['изолированная перемычка',k,'пайка только на концах',' → '.join(L.ref(*a) for a in [a,b]),n])
    for n,pts in L.runs:w.writerow(['соединение по пятакам','', '', ' → '.join(L.ref(*a) for a in pts),n])
def holes_ru(n):
    tail='отверстие' if n%10==1 and n%100!=11 else 'отверстия' if n%10 in (2,3,4) and n%100 not in (12,13,14) else 'отверстий'
    return f'{n} {tail}'
o=[]
add=o.append
add('<svg xmlns="http://www.w3.org/2000/svg" width="1460" height="1160" viewBox="0 0 1460 1160" font-family="DejaVu Sans,Arial,sans-serif"><rect width="1460" height="1160" fill="#f3f6f9"/>')
def txt(x,y,s,size=16,color='#13283d',weight=400,anchor='middle'):
    add(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{color}" font-weight="{weight}">{escape(s)}</text>')
def rect(x,y,w,h,fill,stroke='#cbd6dc',alpha=1,dash='none'):
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="{fill}" fill-opacity="{alpha}" stroke="{stroke}" stroke-width="1.7" stroke-dasharray="{dash}"/>')
txt(44,55,'GemilaiMate   /   Двусторонняя макетка 18 × 24',36,weight=700,anchor='start')
txt(44,93,'Шаг 2,54 мм   ·   Вид со стороны реле и зеркальный вид со стороны пайки   ·   Все координаты от A1 сверху',20,anchor='start')
def color(n):
    if n in L.MAINS:return '#af431a'
    if n in ('V5','P5','V3','PR'):return '#be253d'
    if n in ('GND','GND2','KG'):return '#253440'
    return '#126e92'
for side in range(2):
    cx=122+side*704
    pitch=31
    X=lambda c:cx+(17-c if side else c)*pitch
    Y=lambda r:238+r*pitch
    def box(a,b,c,d,fill,stroke,alpha=1,dash='none'):
        rect(min(X(a),X(c)),Y(b),(c-a)*pitch,(d-b)*pitch,fill,stroke,alpha,dash)
    def dot(c,r,rad,fill,edge,title=''):
        add(f'<circle cx="{X(c)}" cy="{Y(r)}" r="{rad}" fill="{fill}" stroke="{edge}" stroke-width="1.7"><title>{escape(title)}</title></circle>')
    def path(seq,col,width,dash='none'):
        pts=" ".join(f'{X(c)},{Y(r)}' for c,r in seq)
        add(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="{width}" stroke-dasharray="{dash}" stroke-linejoin="round" stroke-linecap="round"/>')
    center=X(8.5)
    rect(cx-78,128,666,893,'#ffffff')
    txt(center,170,['Сверху   /   ISO1540 и реле','Снизу   /   ADS1115 снят'][side],23,weight=700)
    box(-.5,-.5,17.5,23.5,'#eef4f3','#a9bcb9')
    for c in range(18):
        for y in [Y(-.92),Y(24.34)]:txt(X(c),y,chr(c+65),15,weight=700)
    for r in range(24):
        for c in (-1.35,18.35):txt(X(c),Y(r)+5,str(r+1),14,weight=600)
    for c,r in L.HOLES:
        if side and (c,r) in L.stripped_pads():
            add('<g class="strip">')
            dot(c,r,8.5,'#ffded9','#d68676')
            for i in [-1,1]: path([(c-.11,r-.11*i),(c+.11,r+.11*i)],'#ae4a3e',1.5)
            add('</g>')
        else:
            dot(c,r,8 if side else 3.2,'#d7c593' if side else '#bdcece','none',L.ref(c,r))
    if not side:
        _,a,b,c,d=L.bodies[0]
        box(a,b,c,d,'#c7e4f6','#1672a5',.7,'6 4')
        txt(X(13.5),Y(5.1),'ADS1115',19,'#105689',700)
        txt(X(13.5),Y(5.92),'снизу',15,'#105689')
        for name,a,b,c,d in L.all_bodies():
            col='#5c4795' if name=='ISO1540' else '#344961' if name.startswith('K') else '#236950'
            box(a,b,c,d,col,col,.97)
            mid=(a+c)/2
            txt(X(mid),Y((b+d)/2)- (24 if name in ('X5','X6') else 10 if name=='X7' else -6),name,21,'white',700)
            if name=='ISO1540':
                txt(X(mid),Y(2.33),'1  ·  ADS1115',14,'#efeaff')
                txt(X(mid),Y(4.94),'2  ·  Compact',14,'#efeaff')
            if name.startswith('K'):
                txt(X(mid),Y((b+d)/2)+31,'G2RL-2' if name=='K1' else 'G2RL-1-E',14,'#dfe9fd')
        for k,fn in [(L.terminals,L.terminal_pins),(L.relays,L.relay_pins)]:
            for ref in k:
                for i,c,r,n in fn(ref):
                    dot(c,r,6,'#efca91','#433323',ref+'.'+i+' '+n)
        for k,i,c,r,n in L.pins:
            dot(c,r,8,'#fbd575','#513c28',k+'.'+i+' '+n)
        for k,c,r,n,d in L.wires:dot(c,r,7,color(n),'#f8f6f6',k)
        for s,c,r in [('X3',4.4,8.8),('JP1',6.9,9.78),('X4',9.8,11.15)]:
            txt(X(c),Y(r),s,14,weight=700)
    else:
        add('<g class="tracks">')
        for n,pts in L.runs:path(pts,color(n),8 if n in L.MAINS else 5)
        for c,r in L.HOLES:
            if (c,r) not in L.stripped_pads():
                dot(c,r,3.8,'#fff',color(owner[c,r]) if (c,r) in owner else '#b3a477',L.ref(c,r)+' '+owner.get((c,r),''))
        add('</g><g class="parts">')
        for k,v,(a,n),(b,m),opt,t in L.smd:
            c,r=[(i+j)/2 for i,j in zip(a,b)]
            rect(X(c)-14,Y(r)-8,28,16,'#edfaff' if opt else '#fff','#426574')
            txt(X(c),Y(r)+4,k,11,weight=700)
        for k,q in L.sots.items():
            a,b,d=[s[0] for s in q['pads']]
            c=(a[0]+b[0])/2;r=(a[1]+d[1])/2
            rect(X(c)-14,Y(r)-10,28,20,'#203748','#142b41')
            txt(X(c),Y(r)+4,k,12,'white',700)
        rect(X(14)-23,Y(10)-12,46,24,'#24313c','#233342')
        txt(X(14),Y(10)+4,'D1',12,'white',700)
        path([(13.5,9.7),(13.5,10.3)],'white',3)
        add('</g>')
        pos=len(o)
        for k,n,a,b in L.jumpers:
            add(f'<g class="jump {k}"><title>{k} · {L.ref(*a)} — {L.ref(*b)} · {n}</title>')
            col='#7940a4' if n not in L.MAINS else '#c86116'
            path(L.jumper_route(a,b),col,4,'6 5')
            for c,r in (a,b):dot(c,r,6,'#fff',col)
            add('</g>')
        o[pos:]=['<g opacity=".8">']+o[pos:]+['</g>']
        add('<g class="parts">')
        for k,c,r in [('D1',14,10),('R7',2.5,10),('R10',9.5,10)]:
            rect(X(c)-14,Y(r)-8,28,16,'#edfaff','#426574')
            txt(X(c),Y(r)+4,k,11,weight=700)
        add('</g><g class="u1">')
        _,a,b,c,d=L.bodies[0]
        box(a,b,c,d,'#1672a5','#1672a5',.04,'6 4')
        add('</g>')
txt(46,1067,'X5   B18–B22       X6   K18–K22       X7   O23 и Q23',20,weight=700,anchor='start')
txt(750,1067,holes_ru(len(L.stripped_pads()))+' без меди с обеих сторон',20,'#a34438',700,'start')
txt(46,1106,'U1   H2–Q2       U2   D2–G2 и D7–G7',19,anchor='start')
txt(750,1106,'Пунктир   ·   изолированные перемычки W2–W14',18,anchor='start')
txt(46,1141,'Очистку колец и стенок сверять по карте меди обеих сторон.',16,'#605339',anchor='start')
add('</svg>')
svg='\n'.join(o)
put('overview.svg',svg)
buttons=''.join(f'<option value="{k}">{k} · {n} · {L.ref(*a)} — {L.ref(*b)}</option>' for k,n,a,b in L.jumpers)
html='''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>GemilaiMate · 18 × 24</title>
<style>body{background:#f3f6f9;margin:0;font:16px system-ui;color:#162d45} main{max-width:1550px;margin:auto}nav{display:flex;gap:14px;align-items:center;justify-content:center;flex-wrap:wrap;background:white;position:sticky;top:0;padding:14px;box-shadow:0 1px 5px #0001}select,button{padding:7px;border-radius:6px;border:1px solid #9aafbd;font:inherit;background:white}svg{width:100%;height:auto;min-width:880px;display:block}section{overflow:auto}input{accent-color:#60449a}svg.large{min-width:1980px}</style>
<main><nav><a href="../../docs/gemilai-3007-ntc-tap-perfboard-copper.svg">Обе стороны до монтажа</a><b>Пайка</b><label><input type="checkbox" checked value="strip"> Метки снизу</label><label><input type="checkbox" checked value="parts"> Детали</label><label><input type="checkbox" checked value="tracks"> Соединения</label><select aria-label="Перемычка"><option value="all">Все перемычки</option><option value="none">Скрыть перемычки</option>'''+buttons+'''</select><button>Увеличить</button></nav><section>'''+svg+'''</section></main>
<script>
document.querySelectorAll('input').forEach(el=>el.onchange=()=>document.querySelectorAll('.'+el.value).forEach(item=>item.style.display=el.checked?'':'none'))
const sel=document.querySelector('select')
sel.onchange=()=>document.querySelectorAll('.jump').forEach(el=>el.style.display=sel.value==='all'||el.classList.contains(sel.value)?'':'none')
document.querySelector('button').onclick=e=>e.target.textContent=document.querySelector('svg').classList.toggle('large')?'Уменьшить':'Увеличить'
</script></html>'''
put('map.html',html)
# Bare carrier inspection sheet: two views of the same holes.
large={(x,y):k for dic,fn in [(L.terminals,L.terminal_pins),(L.relays,L.relay_pins)] for k in dic for _,x,y,n in fn(k)}
strip=L.stripped_pads()
assert not set(large)&strip and not set(owner)&strip
assert len(large)==24 and len(strip)+len(large)+len(set(L.HOLES)-strip-set(large))==len(L.HOLES)
with out('holes.csv') as f:
    w=csv.writer(f)
    w.writerow(['Координата от A1 сверху','Ряд','Столбец','Статус','Верх','Низ','Стенка','Компонент','Цепь снизу'])
    for c,r in sorted(L.HOLES,key=lambda a:(a[1],a[0])):
        p=c,r
        status='без меди' if p in strip else 'вывод Ø1,5 мм' if p in large else 'сохранить'
        face='без меди' if p in strip else 'кольцо'
        inner='без меди' if p in strip else 'переход не требуется' if p in large else 'металлизация'
        w.writerow([L.ref(*p),r+1,L.col_name(c),status,face,face,inner,large.get(p,''),owner.get(p,'')])
o.clear()
add('<svg xmlns="http://www.w3.org/2000/svg" width="1460" height="1200" viewBox="0 0 1460 1200" font-family="DejaVu Sans,Arial,sans-serif"><rect width="1460" height="1200" fill="#f3f6f9"/>')
txt(44,55,'GemilaiMate    /    Двусторонняя макетка 18 × 24',34,weight=700,anchor='start')
txt(44,95,'Одна плата с двух сторон. При перевороте вокруг длинной оси ряд 1 остаётся сверху, A1 переходит вправо.',20,anchor='start')
for side in range(2):
    cx=122+side*704
    pitch=31
    X=lambda c:cx+(17-c if side else c)*pitch
    Y=lambda r:238+r*pitch
    rect(cx-78,128,666,893,'#ffffff')
    txt(X(8.5),170,['Сверху   /   сторона реле','Снизу   /   сторона ADS1115'][side],23,weight=700)
    box(-.5,-.5,17.5,23.5,'#fafbfa','#a9bcb9')
    for c in range(18):
        for y in [Y(-.92),Y(24.34)]:txt(X(c),y,chr(c+65),15,weight=700)
    for r in range(24):
        for c in (-1.35,18.35):txt(X(c),Y(r)+5,str(r+1),14,weight=600)
        if r%5==4: path([(-.48,r+.5),(17.48,r+.5)],'#bacbd2',1.25)
    for c in [4.5,9.5,14.5]:path([(c,-.48),(c,23.48)],'#bacbd2',1.25)
    for c,r in L.HOLES:
        p=c,r
        kind='clear' if p in strip else 'big' if p in large else 'keep'
        add(f'<g class="{kind}" data-pad="{L.ref(c,r)}">')
        comment=L.ref(c,r)+' · '+{'clear':'без меди с обеих сторон и внутри','big':'вывод '+large.get(p,'')+' · сохранить кольца','keep':'сохранить оба кольца и металлизацию'}[kind]
        if kind=='clear':
            dot(c,r,11,'#fce5de','#cf6b56',comment)
            for i in [-1,1]: path([(c-.15,r-.15*i),(c+.15,r+.15*i)],'#a4351d',2.4)
        elif kind=='big':
            rect(X(c)-11,Y(r)-11,22,22,'#1c6898','#134566')
            dot(c,r,6,'#fff','#134566',comment)
        else:
            dot(c,r,8.6,'#ecd29b','#a17c43',comment)
            dot(c,r,3.8,'#fff','#a17c43',comment)
        add('</g>')
txt(46,1063,'×   '+holes_ru(len(strip)),23,'#a4351d',700,'start')
txt(534,1063,'▣   24 вывода K1, K2, X5–X7',22,'#134566',700,'start')
txt(1027,1063,'○   '+holes_ru(len(L.HOLES)-len(strip)-len(large)),23,'#805d23',700,'start')
for x,a,b in [(46,'Без колец с обеих сторон','и без меди в стенке отверстия.'),(534,'Сохранить пятаки. В модели Ø1,5 мм.','Переход между сторонами не нужен.'),(1027,'Сохранить оба кольца','и металлизацию отверстия.')]:
    txt(x,1100,a,18,anchor='start')
    txt(x,1129,b,18,anchor='start')
txt(46,1173,'Шаг 2,54 мм. Расчёт для отдельных круглых пятаков Ø2,00 мм. Схема для проверки без сети, масштаб на экране произвольный.',17,'#485d70',anchor='start')
add('</svg>')
put('copper.svg','\n'.join(o))


def _read(path):
    with path.open(encoding='utf-8', newline='') as f:
        return f.read()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='fail on stale drawings or lists')
    args = parser.parse_args()
    stale = []
    for rel, text in generated.items():
        path = REPO / rel
        if args.check:
            if not path.exists() or _read(path) != text:
                stale.append(rel)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding='utf-8', newline='')
            print('wrote', rel)
    if stale:
        sys.exit('stale, run tools/build_ntc_tap_perfboard_svg.py: ' + ', '.join(stale))


if __name__ == '__main__':
    main()
