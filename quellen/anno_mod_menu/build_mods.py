# -*- coding: utf-8 -*-
"""Packt die Anno-Mods mit dem gemeinsamen Anno-Mod-Menu-Kern neu.

Aufruf: python build_mods.py <quellordner> <ausgabeordner> <alte_wotmods...>
Jede Mod bekommt den Kern unter EIGENEM Namen (anno_menu_<mod>.src) und ein eigenes Symbol,
weil WoT zwei .wotmod mit derselben Datei gar nicht laedt.
"""
import os
import sys
import zipfile

SRC = sys.argv[1]
OUT = sys.argv[2]
OLD = dict((os.path.basename(p).split('_')[0], p) for p in sys.argv[3:])
D = (2026, 12, 12, 12, 0, 0)
GM = 'res/scripts/client/gui/mods/'

MODS = [
    # (Dateiname, alte Datei (Praefix), Kurzname, id, Version, Name, Beschreibung, {Pfad im Paket: Quelle})
    ('anno.c11n_search_1.5.0.wotmod', 'anno.c11n', 'c11n', 'anno.c11n_search', '1.5.0', 'Anpassen-Suche',
     'Suche, Favoriten und Filter im Anpassen-Menue, Teile von anderen Panzern abnehmen. Einstellungen im Anno Mod Menu. Von Anno.',
     {GM + 'c11n_search.src': 'c11n_search.src'}),
    ('anno.replays_1.2.0.wotmod', 'anno.replays', 'replays', 'anno.replays', '1.2.0', 'Replay-Aufraeumer',
     'Prueft beim Spielstart alle Replays und sortiert neue nach dem Gefecht automatisch ein. Einstellungen im Anno Mod Menu. Von Anno.',
     {GM + 'anno_replays.src': 'anno_replays.src', GM + 'anno_replays_core.src': 'replay_aufraeumer.py'}),
    ('anno.minimap_1.9.0.wotmod', 'anno.minimap', 'minimap', 'anno.minimap', '1.9.0', 'Minimap groesser',
     'Minimap im Gefecht groesser als die groesste Spielstufe, mit Strg+Alt ziehbar. Einstellungen im Anno Mod Menu. Von Anno.',
     {GM + 'anno_minimap.src': 'anno_minimap.src'}),
    ('hitzone.nostyle_1.1.0.wotmod', 'hitzone.nostyle', 'hitzone', 'hitzone.nostyle', '1.4.0', 'Hitzone: Tarnung ausblenden',
     'Tarnung des anvisierten Gegners ausblenden, 3D-Stile bei Gegnern entfernen. Reiter Hitzone im Anno Mod Menu (auch Einstellungen des ProTanki-Skinners). Von Anno.',
     {GM + 'hitzone_nostyle.src': 'hitzone_nostyle.src'}),
]


def build(fn, oldkey, short, mid, ver, name, desc, files):
    old = zipfile.ZipFile(OLD[oldkey])
    entries = {}
    for n in old.namelist():
        if n.endswith('/') or n == 'meta.xml':
            continue
        entries[n] = old.read(n)          # Lader-pyc usw. bleiben
    for rel, src in files.items():
        p = os.path.normpath(os.path.join(SRC, src))
        entries[rel] = open(p, 'rb').read()
    entries[GM + 'anno_menu_%s.src' % short] = open(os.path.join(SRC, 'anno_menu_core.src'), 'rb').read()
    entries['res/gui/maps/icons/anno/anno_menu_%s.png' % short] = open(os.path.join(SRC, 'anno_menu_icon.png'), 'rb').read()
    meta = ('<root>\n  <id>%s</id>\n  <version>%s</version>\n  <name>%s</name>\n  <description>%s</description>\n</root>\n'
            % (mid, ver, name, desc)).encode('utf-8')
    dst = os.path.join(OUT, fn)
    with zipfile.ZipFile(dst, 'w', zipfile.ZIP_STORED) as z:
        z.writestr(zipfile.ZipInfo('meta.xml', D), meta)
        dirs = set()
        for rel in sorted(entries):
            parts = rel.split('/')
            for i in range(1, len(parts)):
                d = '/'.join(parts[:i]) + '/'
                if d not in dirs:
                    dirs.add(d)
                    z.writestr(zipfile.ZipInfo(d, D), b'')
            z.writestr(zipfile.ZipInfo(rel, D), entries[rel])
    print(dst, len(entries), 'Dateien')


for m in MODS:
    build(*m)
