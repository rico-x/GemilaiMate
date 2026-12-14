#!/usr/bin/env python3
"""Insulation and wiring checks for the double-sided 18 x 24 NTC tap perfboard, no KiCad needed.

Copper model: every hole not on the removal list keeps both rings joined by the plated wall. Paths run over the
surface from metal edge to metal edge; a step shorter than 1.5 mm between floating rings counts as zero.
Writes hardware/ntc-tap-perfboard/insulation.json. --check fails when it is stale.
"""
import argparse, json, sys
from heapq import heappop, heappush
from itertools import combinations
from math import hypot
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ntc_tap_perfboard_layout as L  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / 'hardware/ntc-tap-perfboard/insulation.json'
TARGET = {'stock_compact': 10.7, 'mains_lv': 10.7, 'mains_mains': 3.08}
SHORT = L.SHORT_ISLAND_GAP_MM


def kind(a, b):
    if a in L.MAINS and b in L.MAINS:
        return 'mains_mains'
    return 'mains_lv' if a in L.MAINS or b in L.MAINS else 'stock_compact'


def group(net):
    return net if net in L.MAINS else 'Stock' if net in L.STOCK else 'Compact'


def surface(owner, groups, case, ring):
    """Shortest path between groups. case: clear (removal list done), barrels (walls left), top_left (top rings left)."""
    strip = L.stripped_pads()
    holes = set(L.HOLES) - (strip if case == 'clear' else set())
    floating = sorted(holes - owner.keys())
    rad = {p: (.5 if case == 'barrels' and p in strip else ring / 2) for p in holes}

    def gap(a, b):
        g = hypot(a[0] - b[0], a[1] - b[1]) * L.PITCH - rad[a] - rad[b]
        return 0 if g < SHORT else g
    adj = {p: [] for p in floating}
    for i, p in enumerate(floating):
        for q in floating[:i]:
            g = gap(p, q)
            if g < 11:
                adj[p].append((q, g))
                adj[q].append((p, g))
    minima = {}
    for s, src in groups.items():
        queue, dist, prev = [], {}, {}
        for p in floating:
            d, u = min((gap(p, u), u) for u in src)
            prev[p], dist[p] = u, d
            if d < 11:
                heappush(queue, (d, p))
        while queue:
            cost, p = heappop(queue)
            if cost > dist[p]:
                continue
            for q, d in adj[p]:
                if cost + d < min(dist[q], 11):
                    dist[q], prev[q] = cost + d, p
                    heappush(queue, (cost + d, q))
        for t, dst in groups.items():
            if s >= t:
                continue
            best, u, v = min((hypot(a[0] - b[0], a[1] - b[1]) * L.PITCH - ring, a, b) for a in src for b in dst)
            for p in floating:
                if dist[p] >= best:
                    continue
                for q in dst:
                    if dist[p] + gap(p, q) < best:
                        best, u, v = dist[p] + gap(p, q), p, q
            path = [v, u]
            while u in prev:
                u = prev[u]
                path.append(u)
            k = kind(s, t)
            if k not in minima or minima[k]['mm'] > round(best, 3):
                minima[k] = {'mm': round(best, 3), 'between': [s, t], 'path': [L.ref(*p) for p in path[::-1]]}
    return dict(sorted(minima.items()))


def distance(u, v):
    a, b = u
    c, d = v
    return hypot(*(max(0, min(i, j) - max(k, l), min(k, l) - max(i, j)) for i, j, k, l in zip(a, b, c, d)))


def wires(owner):
    """Insulated jumpers: jacket to jacket between nets, jacket to copper of another domain."""
    def xyz(a, z):
        return (*[x * L.PITCH for x in a], z)
    lines = {}
    for k, n, a, b in L.jumpers:
        tip = 2 if n in L.MAINS else 0
        path = [xyz(a, tip)] + [xyz(c, L.wire_depth[k]) for c in L.jumper_route(a, b)] + [xyz(b, tip)]
        lines[k] = (n, list(zip(path, path[1:])))
    radius = {k: 1.30 if k in ('W13', 'W14') else .35 for k in lines}
    pairs = sorted((round(min(distance(u, v) for u in lines[i][1] for v in lines[j][1]) - radius[i] - radius[j], 3), i, j)
                   for i, j in combinations(lines, 2) if lines[i][0] != lines[j][0])
    domain = {k: min((round(distance(u, (xyz(p, 0), xyz(p, 0))) - radius[k] - 1, 2), L.ref(*p))
                     for u in lines[k][1] for p, v in owner.items() if L_group(n) != L_group(v))
              for k, (n, _) in lines.items()}
    return pairs, domain


def L_group(net):
    return 'stock' if net in L.STOCK else 'mains' if net in L.MAINS else 'compact'


def build():
    errors, owner, _ = L.verify()
    if errors:
        sys.exit('layout check failed:\n  ' + '\n  '.join(errors))
    strip = L.stripped_pads()
    groups = {}
    for p, n in owner.items():
        groups.setdefault(group(n), []).append(p)
    report = {
        'holes': len(L.HOLES), 'assigned': len(owner), 'strip': len(strip),
        'model': L.insulation_distances(owner, strip),
        'cases_mm': {case: surface(owner, groups, case, L.PAD) for case in ('clear', 'barrels', 'top_left')},
        'pad_diameter_mm': {f'{ring:.1f}': {k: v['mm'] for k, v in surface(owner, groups, 'clear', ring).items()}
                            for ring in (1.8, 1.9, 2.0, 2.1, 2.2, 2.3)},
    }
    pairs, domain = wires(owner)
    report['jumper_jacket_gap_mm'] = [list(p) for p in pairs[:6]]
    report['jumper_to_other_domain_mm'] = {k: list(v) for k, v in domain.items()}
    problems = []
    if {k: v['mm'] for k, v in report['cases_mm']['clear'].items()} != report['model']:
        problems.append('two-face model disagrees with the layout model')
    for ring, got in report['pad_diameter_mm'].items():
        extra = max(0.0, float(ring) - L.PAD)
        problems += [f'pads {ring} mm: {k} {v} mm < {TARGET[k] - extra:.2f}' for k, v in got.items()
                     if v < TARGET[k] - extra - 1e-6]
    problems += [f'{i}/{j}: jackets {d} mm apart' for d, i, j in pairs if d < .1]
    problems += [f'{k}: {d} mm to {at}' for k, (d, at) in domain.items() if d < TARGET['mains_lv']]
    return report, problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='fail when insulation.json is stale')
    args = parser.parse_args()
    report, problems = build()
    if problems:
        sys.exit('perfboard insulation check failed:\n  ' + '\n  '.join(problems))
    text = json.dumps(report, indent=1, ensure_ascii=False) + '\n'
    if args.check:
        if not OUT.exists() or OUT.read_text() != text:
            sys.exit(f'{OUT.relative_to(REPO)} is stale: run tools/check_ntc_tap_perfboard.py')
        return
    OUT.write_text(text)
    print('wrote', OUT.relative_to(REPO), report['model'])


if __name__ == '__main__':
    main()
