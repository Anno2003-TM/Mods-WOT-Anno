# -*- coding: utf-8 -*-
"""Prueft geteilte Trefferdaten: malt die Treffer (mit beschaedigtem Modul) auf das Panzermodell.

Aufruf:
  python treffer_zeigen.py <modell-lod0-ordner> <bild.png> <datei.json> [weitere .json]
Die .json sind Dateien der Mod (mods/configs/anno_hitzone/treffer[/test]/*.json) oder
panzer/<veh>.json von bau/ci/treffer_holen.py. Pro Bauteil (Wanne, Turm) drei Ansichten:
von der Seite, von oben, von vorne. Grau = Modell, Punkte = Treffer, Farbe = beschaedigtes Modul.
Liegt der Munitions-Punkt dort, wo die Munition ist, stimmen Koordinaten und Zuordnung.
"""
import os, sys, json
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ci'))
import mesh

FARBE = {10: ((230, 40, 40), 'Munition'), 11: ((255, 140, 0), 'Motor'), 12: ((240, 220, 0), 'Tank'),
         13: ((0, 200, 255), 'Funkgeraet'), 18: ((170, 80, 255), 'Kommandant'), 19: ((60, 200, 60), 'Fahrer'),
         20: ((0, 120, 255), 'Funker'), 21: ((255, 80, 200), 'Richtschuetze'), 22: ((140, 255, 160), 'Ladeschuetze'),
         0: ((255, 255, 255), 'Treffer ohne Modul')}
ANS = [('Seite', 2, 1, -1), ('Oben', 2, 0, 1), ('Vorne', 0, 1, -1)]


def punkte(dateien):
    """{'hull'|'turret': [(typ, xyz)]}"""
    import treffer_holen
    out = {'hull': [], 'turret': []}
    for f in dateien:
        d = json.load(open(f, encoding='utf-8'))
        if 'teile' in d:
            for k, tt in d['teile'].items():
                for t, pts in tt.items():
                    out['hull' if k == 'hull' else 'turret'] += [(int(t), p[:3]) for p in pts]
            continue
        gef = d
        for key, typ, p in treffer_holen.zuordnen(gef):
            out['hull' if key == 'hull' else 'turret'].append((typ, p[:3]))
        for h in gef.get('h', []):
            if h[2] in (1, 2):
                out['hull' if h[2] == 1 else 'turret'].append((0, h[3:6]))
    return out


def ansicht(m, pts, a, b, vz, W=360):
    P = m['pos']; lo = P.min(0); hi = P.max(0); s = (W - 20) / max(hi[a] - lo[a], hi[b] - lo[b], 1e-3)
    def xy(p): return 10 + (p[a] - lo[a]) * s, 10 + ((hi[b] - p[b]) if vz < 0 else (p[b] - lo[b])) * s
    im = Image.new('RGB', (W, W), (25, 25, 30)); dr = ImageDraw.Draw(im)
    T = m['tris'][::max(1, len(m['tris']) // 20000)]
    for tri in T:
        dr.polygon([xy(P[i]) for i in tri], fill=(85, 85, 90))
    for typ, p in sorted(pts, key=lambda x: x[0] != 0):
        x, y = xy(np.array(p)); r = 2 if typ == 0 else 4
        dr.ellipse([x - r, y - r, x + r, y + r], fill=FARBE.get(typ, FARBE[0])[0], outline=(0, 0, 0))
    return im


def main():
    lod, out, dateien = sys.argv[1], sys.argv[2], sys.argv[3:]
    pk = punkte(dateien)
    reihen = []
    for kind, part in (('hull', 'Hull'), ('turret', 'Turret_01')):
        pp = os.path.join(lod, part + '.primitives_processed')
        if not os.path.exists(pp):
            c = sorted(f for f in os.listdir(lod) if f.startswith('Turret') and f.endswith('.primitives_processed'))
            if kind == 'turret' and c: pp = os.path.join(lod, c[0])
            else: continue
        m = mesh.load_multi(pp)
        reihen.append((kind, [ansicht(m, pk[kind], a, b, vz) for _, a, b, vz in ANS]))
    W = 360; H = len(reihen) * (W + 24) + 30 + 18 * ((len(FARBE) + 4) // 5)
    img = Image.new('RGB', (W * 3, H), (15, 15, 18)); dr = ImageDraw.Draw(img); y = 4
    for kind, ims in reihen:
        dr.text((6, y), '%s: %d Punkte (%s)' % ('Wanne' if kind == 'hull' else 'Turm', len(pk[kind]), ' / '.join(n for n, _, _, _ in ANS)), fill=(230, 230, 230))
        y += 20
        for i, im in enumerate(ims): img.paste(im, (i * W, y))
        y += W + 4
    x = 6
    for i, (t, (c, n)) in enumerate(FARBE.items()):
        xx = 6 + (i % 5) * 210; yy = y + 6 + (i // 5) * 18
        dr.ellipse([xx, yy + 2, xx + 10, yy + 12], fill=c); dr.text((xx + 16, yy), n, fill=(220, 220, 220))
    img.save(out); print(out)


if __name__ == '__main__':
    main()
