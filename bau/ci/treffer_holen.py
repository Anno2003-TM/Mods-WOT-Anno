# -*- coding: utf-8 -*-
"""Geteilte Trefferdaten der Hitzone-Nutzer vom Cloudflare-Server holen und pro Panzer zusammenfassen.

Die Mod (hitzone_nostyle 1.5+) schickt nach jedem Gefecht: Treffer auf den eigenen Panzer (Ort, Flaechen-Normale,
Schussrichtung, Schuetze, Ergebnis) und die dabei beschaedigten Module/Besatzer (Zeit, Schuetze, Name).
Hier wird jedem Modulschaden der passende Treffer zugeordnet (gleicher Schuetze, Treffer hoechstens 1 s vorher)
und pro Panzer gespeichert:  <ausgabe>/panzer/<veh>.json
    {"veh": 59137, "gefechte": 12, "teile": {"hull": {"10": [[x,y,z,nx,ny,nz], ...], ...}, "turret:turret_01": {...}}}
Die Typ-Nummern sind die der WOTInspector-Heatmaps (10 Munition, 11 Motor, 12 Tank, 13 Funkgeraet,
18 Kommandant, 19 Fahrer, 20 Funker, 21 Richtschuetze, 22 Ladeschuetze).

Rohdaten bleiben zwischen den Laeufen in <ausgabe>/roh.jsonl (nur neue Zeilen werden geholt).
Aufruf: python treffer_holen.py <ausgabe>     (TREFFER_SCHLUESSEL und optional TREFFER_URL aus der Umgebung)
Ohne Schluessel: nur auswerten, was schon da ist (oder nichts tun).
"""
import os, sys, json, time, urllib.request, urllib.error
from collections import defaultdict

URL = 'https://anno-hitzone-treffer.tobias-jordans2003.workers.dev'
TYP = {'ammoBay': 10, 'engine': 11, 'fuelTank': 12, 'radio': 13, 'commander': 18, 'driver': 19}
for _n in (1, 2): TYP['radioman%d' % _n] = 20; TYP['gunner%d' % _n] = 21; TYP['loader%d' % _n] = 22
TEIL = {1: 'hull', 2: 'turret'}
MAX_ABW = 0.05            # m: liegen Kollisions- und Sichtmodell weiter auseinander, Gefecht nicht verwenden
MAX_PRO_INSTALLATION = 40  # Gefechte pro Installation und Panzer (eine Person soll die Zonen nicht allein bestimmen)
FENSTER = (-0.3, 1.0)     # s: Modulschaden kommt kurz nach dem Treffer


def holen(basis, schluessel, nach):
    zeilen = []
    while True:
        req = urllib.request.Request('%s/v1/export?nach=%d&anzahl=5000' % (basis, nach),
                                     headers={'Authorization': 'Bearer ' + schluessel, 'User-Agent': 'anno-mods-bau'})
        with urllib.request.urlopen(req, timeout=120) as r:
            text = r.read().decode('utf-8')
        neu = [json.loads(z) for z in text.splitlines() if z.strip()]
        zeilen += neu
        if len(neu) < 5000: return zeilen
        nach = neu[-1]['id']


def zuordnen(d):
    """[(teil, typ, [x,y,z,nx,ny,nz])] fuer jeden Modulschaden mit passendem Treffer."""
    abw = d.get('abw') or {}
    turm = os.path.splitext(os.path.basename(d.get('turm') or ''))[0].lower()
    hits = defaultdict(list)
    for h in d.get('h', []):
        t, wer, teil, x, y, z, nx, ny, nz, rx, ry, rz, code = h
        hits[wer].append(h)
    out = []
    for t, wer, name, code in d.get('k', []):
        typ = TYP.get(name)
        if typ is None: continue
        kand = [h for h in hits.get(wer, []) if FENSTER[0] <= t - h[0] <= FENSTER[1] and h[2] in TEIL]
        if not kand: continue
        # juengster Schuss vor dem Schaden; davon der Punkt mit dem staerksten Ergebnis (Durchschlag > Abpraller)
        t0 = max(h[0] for h in kand)
        h = max((h for h in kand if h[0] == t0), key=lambda h: h[12] if h[12] != 15 else -1)
        teil = TEIL[h[2]]
        if (abw.get(teil) or 0) > MAX_ABW: continue
        key = teil if teil == 'hull' else 'turret:' + turm
        out.append((key, typ, [round(v, 3) for v in h[3:9]]))
    return out


def auswerten(zeilen):
    panzer = {}
    zaehl = defaultdict(int)
    for z in zeilen:
        try:
            veh = int(z['veh']); wer = z.get('wer', '')
            zaehl[(veh, wer)] += 1
            if zaehl[(veh, wer)] > MAX_PRO_INSTALLATION: continue
            treffer = zuordnen(z['d'])
        except Exception:
            continue
        if not treffer: continue
        p = panzer.setdefault(veh, {'veh': veh, 'name': z['d'].get('name'), 'gefechte': 0, 'teile': {}})
        p['gefechte'] += 1
        for key, typ, pkt in treffer:
            p['teile'].setdefault(key, {}).setdefault(str(typ), []).append(pkt)
    return panzer


def main():
    aus = os.path.abspath(sys.argv[1]); os.makedirs(aus, exist_ok=True)
    roh = os.path.join(aus, 'roh.jsonl')
    schluessel = os.environ.get('TREFFER_SCHLUESSEL', '').strip()
    basis = (os.environ.get('TREFFER_URL') or URL).rstrip('/')
    zeilen = []
    if os.path.exists(roh):
        with open(roh, encoding='utf-8') as f:
            zeilen = [json.loads(z) for z in f if z.strip()]
    nach = max([z['id'] for z in zeilen] or [0])
    if schluessel:
        try:
            neu = holen(basis, schluessel, nach)
            with open(roh, 'a', encoding='utf-8') as f:
                for z in neu: f.write(json.dumps(z, separators=(',', ':')) + '\n')
            zeilen += neu
            print('Trefferdaten: %d neue Gefechte geholt, %d insgesamt' % (len(neu), len(zeilen)))
        except Exception as e:
            print('Trefferdaten: Server nicht erreichbar (%s), nehme die vorhandenen %d Gefechte' % (e, len(zeilen)))
    else:
        print('Trefferdaten: kein TREFFER_SCHLUESSEL, nehme die vorhandenen %d Gefechte' % len(zeilen))
    panzer = auswerten(zeilen)
    ziel = os.path.join(aus, 'panzer'); os.makedirs(ziel, exist_ok=True)
    alt = set(os.listdir(ziel))
    for veh, p in panzer.items():
        fn = '%d.json' % veh; alt.discard(fn)
        text = json.dumps(p, sort_keys=True, separators=(',', ':'))
        pf = os.path.join(ziel, fn)
        if not os.path.exists(pf) or open(pf, encoding='utf-8').read() != text:
            with open(pf, 'w', encoding='utf-8') as f: f.write(text)
    for fn in alt: os.remove(os.path.join(ziel, fn))
    n = sum(len(v) for p in panzer.values() for t in p['teile'].values() for v in t.values())
    print('Trefferdaten: %d Panzer, %d zugeordnete Modulschaeden' % (len(panzer), n))


if __name__ == '__main__':
    main()
