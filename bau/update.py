# -*- coding: utf-8 -*-
"""Hitzone-Update (schnelle Version 3): baut die Hitzone-Skins (Erweiterung der PRO-Tanki-Skinner-Skins)
mit aktuellen WOTInspector-Heatmaps und installiert sie.
Liest nur Spieldateien, aendert nichts am Spiel ausser der eigenen Mod-Datei.

Schneller als vorher, weil
  - nur Panzer neu gebaut werden, bei denen sich Heatmap, Modell oder Bau-Code geaendert hat,
  - alle CPU-Kerne gleichzeitig bauen,
  - nach einem Patch nur geaenderte Modelldateien neu entpackt werden,
  - die Anno-Mods-Zip einfach aus deinem fertigen Paket gemacht wird (kein zweiter Bau),
  - pro Lauf nur ein Teil der alten Heatmaps nachgeladen wird (die aeltesten zuerst).

Aufruf:  python update.py              normal
         python update.py --nodl       ohne Download
         python update.py --alles      alle Panzer neu bauen (Cache ignorieren)
         python update.py --alle-heatmaps   alle Heatmaps aelter als 25 Tage laden, nicht nur einen Teil
         python update.py --check      nur doppelte Hitzone-Pakete suchen und nach alte_kopien\\ verschieben
         python update.py --freunde    NUR die Anno-Mods-Zip aus deinem fertigen Paket machen
         python update.py --ohne-freunde   Anno-Mods-Zip diesmal nicht machen
         python update.py --hochladen      fertige Anno-Mods-Zip jetzt auf GitHub hochladen (ohne Neubau)
         python update.py --nicht-hochladen   neue Anno-Mods-Zip diesmal NICHT auf GitHub hochladen
         python update.py --ci             auf GitHub (Actions): Spieldaten kommen vom PC-Upload (HZ_WOT),
                                           neues Release nur, wenn sich der Inhalt geaendert hat
         python update.py --nur-entpacken  PC: nur Modelldateien entpacken (fuer daten_hochladen.py)
       Automatischer Upload: liegt github_token.txt neben update.py, wird jede neue Anno-Mods-Zip
       als Release auf GitHub veroeffentlicht. Die Freunde holen sie mit Menuepunkt 4 im Installer.
"""
import os, sys, re, json, time, glob, shutil, zipfile, subprocess, traceback, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
# Auf GitHub (--ci) gibt es keinen WoT-Ordner: HZ_WOT zeigt dann auf einen nachgebauten Ordner mit den
# hochgeladenen Spieldaten (paths.xml, res/packages/scripts.pkg nur mit item_defs, hitzone_work/extract, ProTanki-Zip).
WOT = os.environ.get('HZ_WOT') or os.path.dirname(HERE)
CI = '--ci' in sys.argv
LIB = os.path.join(HERE, 'lib')
EXTRACT = os.path.join(WOT, 'hitzone_work', 'extract')
HEAT = os.path.join(WOT, 'hitzone_work', 'heatmaps')
FRIENDS = '--freunde' in sys.argv            # nur Anno-Mods-Zip
NO_FRIENDS = '--ohne-freunde' in sys.argv
BUILD = os.path.join(HERE, 'build')
TREFFER = os.environ.get('HZ_TREFFER') or os.path.join(BUILD, 'treffer', 'panzer')   # geteilte Trefferdaten pro Panzer
CACHE_F = os.path.join(BUILD, 'cache.json')
PRIOR_F = os.path.join(BUILD, 'nation_prior.npz')
MASTER = os.path.join(HERE, 'zz_hitzone_test.wotmod')
TPL = os.environ.get('HZ_VORLAGE') or os.path.join(HERE, 'freunde_installer')
LOG = os.path.join(HERE, 'update_log_freunde.txt' if FRIENDS else 'update_log.txt')
EXTRACT_VER = 2   # 2 = mit Detailstufen lod1-lod4 (.model/.visual_processed)
CACHE_VER = 1
MAXAGE_DAYS = 25
EMPTY_DAYS = 3     # leere Heatmaps / Heatmaps ohne Moduldaten so oft neu laden
MIN_TIER = 4      # ab dieser Stufe Skins bauen (vorher 8)
HIGH_TIER = 8     # Stufe IV-VII und VIII-XI bekommen je einen eigenen Nations-Durchschnitt
DL_PER_RUN = 40   # so viele abgelaufene Heatmaps pro Lauf (fehlende immer alle)
DELAY = 1.5
GH_REPO = 'Anno2003-TM/Mods-WOT-Anno'
GH_TOKEN_F = os.path.join(HERE, 'github_token.txt')
GH_SIG = 'Anno_Mods_WoT.sig'      # Inhalts-Pruefsumme im Release: gleicher Inhalt -> kein neues Release
GH_ASSET = 'Anno_Mods_WoT.zip'   # Hitzone-Skins + Anpassen-Suche in einem Installer
ANNO_DIR = os.environ.get('HZ_MODS_DIR') or os.path.join(WOT, 'mod_patch')   # neueste anno.c11n_search_*.wotmod kommt mit in die Zip
REPL_DIR = os.path.join(ANNO_DIR, 'eigene')
ZUSATZ_DIR = os.environ.get('HZ_ZUSATZ_DIR') or os.path.join(ANNO_DIR, 'fuer_freunde')   # Minimap, ELO-Zusatz   # anno.replays_*.wotmod (Replay-Aufraeumer) kommt auch mit
RA_DIR = os.environ.get('HZ_RA_DIR') or os.path.join(WOT, 'replay_aufraeumer')   # dazu das PC-Programm (nur .py + .bat, nicht deine Einstellungen)
RA_FILES = ('replay_aufraeumer.py', 'Replays_aufraeumen.bat')
GH_KEEP = 1       # so viele Releases bleiben auf GitHub, aeltere werden geloescht
URL = 'https://static.wotinspector.com/ai/heatmaps/pc/%d.heatmap'
NATIONS = ['ussr', 'germany', 'usa', 'china', 'france', 'uk', 'japan', 'czech', 'sweden', 'poland', 'italy']
EXCL_TAGS = {'testTank', 'maps_training', 'fallout', 'event_battles', 'bob', 'epic_battles', 'battle_royale', 'clanWarsBattles'}
SK = 'res/vehicles/tv.protanki.skinner/'
# Seit Aslain fuer 2.4.2.1 keine Emets-Skins mehr hat: ProTanki-Hitzone-Pack (hjundaj) mit eigenem Lader
# mods\<ver>\skinner.wotmod + res_mods\<ver>\skins\standard\<nation>\<panzer>\...  -> MODE 'protanki'
STD_PREFIX = b'skins/standard/'
PT_ZIP = os.path.join(WOT, 'mod_patch', 'protanki', 'Hit_Zones_By_ProTanki.zip')   # vom Patcher gemerkt
PT_BASIS = os.path.join(HERE, 'protanki_basis')   # daraus entpackte ProTanki-Skins: nur Grundlage zum Bauen (seit 06.12. nicht mehr aus dem Spiel)
MARK = 'anno_hitzone.txt'      # liegt in jedem unserer Panzer-Ordner unter skins\standard (damit wir sie erkennen)
MODE = None                    # nur noch 'protanki' (Emets ist raus), wird in main() gesetzt
NOSTYLE = 'res/scripts/client/gui/mods/mod_hitzone_nostyle.pyc'
NOSTYLE_SRC = 'res/scripts/client/gui/mods/hitzone_nostyle.src'   # ab 1.2: Lader-pyc + Quelltext (mit Log)
# Reskins, die das Original-Skin von ProTanki uebernehmen (gleiche Textur-Aufteilung)
RESKIN = {'A158_T832': ('A12_T32', {'T832_hull_01_AM.dds': 'T32_hull_01_AM.dds', 'T832_turret_01_AM.dds': 'T32_turret_02_AM.dds'})}

T0 = time.time()
_logf = None
def log(*a):
    global _logf
    s = ' '.join(str(x) for x in a)
    print(s, flush=True)
    if _logf is None: _logf = open(LOG, 'w', encoding='utf-8')
    _logf.write(s + '\n'); _logf.flush()

def step(name):
    log('[%3.0f s] %s' % (time.time() - T0, name))

def ensure_deps():
    need = []
    try: import numpy
    except ImportError: need.append('numpy')
    try: import scipy
    except ImportError: need.append('scipy')
    try:
        import PIL
        if tuple(int(x) for x in PIL.__version__.split('.')[:2]) < (11, 2): need.append('pillow>=11.2')
    except ImportError: need.append('pillow>=11.2')
    if need:
        log('Installiere Python-Pakete:', ' '.join(need))
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', '--user', '--upgrade'] + need)

def mods_dir():
    # Den Mod-Ordner nehmen, den das Spiel wirklich laedt (paths.xml), nicht einfach die hoechste Versionsnummer.
    try:
        txt = open(os.path.join(WOT, 'paths.xml'), encoding='utf-8', errors='replace').read()
        m = re.search(r'<Path[^>]*\*\.wotmod[^>]*>\s*\./mods/([^<\s]+)\s*</Path>', txt)
        if m and os.path.isdir(os.path.join(WOT, 'mods', m.group(1))):
            return os.path.join(WOT, 'mods', m.group(1))
    except OSError:
        pass
    best = None
    for d in os.listdir(os.path.join(WOT, 'mods')):
        if re.match(r'^\d+(\.\d+)+$', d) and os.path.isdir(os.path.join(WOT, 'mods', d)):
            v = tuple(int(x) for x in d.split('.'))
            if best is None or v > best[0]: best = (v, d)
    return os.path.join(WOT, 'mods', best[1])

def find_duplicates(dst):
    """Alle anderen Kopien der Hitzone-Mod im mods-Ordner: jede zz_hitzone*.wotmod und jedes Paket,
    das mod_hitzone_nostyle.pyc enthaelt, ausser dst selbst."""
    out = []
    for root, ds, fs in os.walk(os.path.join(WOT, 'mods')):
        for f in fs:
            if not f.lower().endswith('.wotmod'): continue
            p = os.path.join(root, f)
            if os.path.normcase(os.path.abspath(p)) == os.path.normcase(os.path.abspath(dst)): continue
            hit = f.lower().startswith('zz_hitzone')
            if not hit:
                try: hit = NOSTYLE in zipfile.ZipFile(p).namelist()
                except Exception: hit = False
            if hit: out.append(p)
    return out

def move_duplicates(dst):
    dup = find_duplicates(dst)
    if dup and not os.path.exists(dst):
        log('WARNUNG: %s fehlt. Gefundene Hitzone-Pakete (nicht verschoben):' % os.path.relpath(dst, WOT))
        for p in dup: log('   ', os.path.relpath(p, WOT))
        return False
    if not dup:
        log('Keine doppelten Hitzone-Pakete gefunden.'); return True
    bak = os.path.join(HERE, 'alte_kopien', time.strftime('%Y-%m-%d_%H%M%S'))
    ok = True
    for p in dup:
        rel = os.path.relpath(p, WOT)
        tgt = os.path.join(bak, rel)
        try:
            os.makedirs(os.path.dirname(tgt), exist_ok=True)
            shutil.move(p, tgt)
            log('Doppeltes Hitzone-Paket verschoben:', rel, '->', os.path.relpath(tgt, WOT))
        except OSError as e:
            ok = False
            log('WARNUNG: doppeltes Hitzone-Paket konnte nicht verschoben werden (WoT offen?):', rel, '-', e)
    return ok

def std_dir(MODS):
    if os.path.isdir(PT_BASIS): return PT_BASIS
    return os.path.join(WOT, 'res_mods', os.path.basename(MODS), 'skins', 'standard')

def pt_basis():
    """ProTanki-Zip (mod_patch\\protanki) nach hitzone_update\\protanki_basis entpacken (nur wenn sie sich geaendert hat).
    Der Updater baut damit, ohne dass das ProTanki-Pack im Spiel installiert sein muss."""
    if not os.path.exists(PT_ZIP):
        if os.path.isdir(PT_BASIS): log('ProTanki-Zip fehlt in mod_patch\\protanki, nehme die schon entpackte Grundlage.')
        return os.path.isdir(PT_BASIS)
    st = os.stat(PT_ZIP)
    sig = '%d %d' % (st.st_size, int(st.st_mtime))
    stamp = os.path.join(PT_BASIS, 'protanki_zip.txt')
    if os.path.exists(stamp) and open(stamp).read().strip() == sig: return True
    step('ProTanki-Grundlage entpacken')
    tmp = PT_BASIS + '.neu'
    shutil.rmtree(tmp, ignore_errors=True)
    n = 0
    with zipfile.ZipFile(PT_ZIP) as z:
        infos = z.infolist()
        for i, e in enumerate(infos):
            m = re.match(r'^res_mods/[^/]+/skins/standard/(.+)$', e.filename)
            if not m or e.filename.endswith('/'): continue
            dst = os.path.join(tmp, *m.group(1).split('/'))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with z.open(e) as src, open(dst, 'wb') as out: shutil.copyfileobj(src, out)
            n += 1
            if n % 2000 == 0: log('  entpackt %d/%d' % (i + 1, len(infos)))
    if n == 0:
        shutil.rmtree(tmp, ignore_errors=True)
        log('WARNUNG: in', PT_ZIP, 'keine Skins gefunden (res_mods/.../skins/standard).')
        return os.path.isdir(PT_BASIS)
    open(os.path.join(tmp, 'protanki_zip.txt'), 'w').write(sig + '\n')
    shutil.rmtree(PT_BASIS, ignore_errors=True)
    os.replace(tmp, PT_BASIS)
    log('ProTanki-Grundlage entpackt: %d Dateien -> %s' % (n, PT_BASIS))
    return True

def skin_mode(MODS):
    if os.path.isdir(PT_BASIS): return 'protanki'
    if os.path.exists(os.path.join(MODS, 'skinner.wotmod')) and os.path.isdir(std_dir(MODS)): return 'protanki'
    return None

def std_skins(MODS):
    """{(nation, ordner)} der ProTanki-Skins (ohne unsere eigenen, die haben MARK)."""
    out = set(); sd = std_dir(MODS)
    for nat in os.listdir(sd):
        nd = os.path.join(sd, nat)
        if not os.path.isdir(nd): continue
        for fo in os.listdir(nd):
            if os.path.isdir(os.path.join(nd, fo)) and not os.path.exists(os.path.join(nd, fo, MARK)): out.add((nat, fo))
    return out

def base_tex(MODS, src, fn):
    """Original-Hitzone-Textur (ProTanki) eines Panzer-Ordners, fuer die Reskins."""
    if MODE == 'protanki':
        for p in glob.glob(os.path.join(std_dir(MODS), '*', src, fn)): return open(p, 'rb').read()
        return None
    return None

def reskin_sig(MODS):
    fs = sorted(p for src, _ in RESKIN.values() for p in glob.glob(os.path.join(std_dir(MODS), '*', src, '*_AM.dds')))
    return ';'.join('%s:%d' % (os.path.basename(f), os.path.getsize(f)) for f in fs)

MODEL_REFS = {}   # (nation, ordner) klein -> {'normal/lod0/Hull.model', ...} aus den Fahrzeug-Definitionen

def targets(MODS):
    if MODE is None:
        raise SystemExit('ProTanki-Hitzone-Pack nicht gefunden (mod_patch\\protanki\\Hit_Zones_By_ProTanki.zip). '
                         'Die Zip von hjundaj.com in Downloads laden und den Anno Updater nochmal starten, sonst wuerden Skins fuer alle Panzer gebaut.')
    import packed_xml
    z = zipfile.ZipFile(os.path.join(WOT, 'res', 'packages', 'scripts.pkg'))
    names = set(z.namelist())
    skins = set()
    if MODE == 'protanki':
        skins = {fo for _, fo in std_skins(MODS)}
    def walk(n):
        yield n
        for c in n.children: yield from walk(c)
    out = []
    MODEL_REFS.clear()
    for ni, nat in enumerate(NATIONS):
        r = packed_xml.parse(z.read('scripts/item_defs/vehicles/%s/list.xml' % nat))
        for v in r.children:
            try: lvl = int(str(v.text('level')).strip())
            except Exception: continue
            tags = set(str(v.text('tags') or '').split())
            if lvl < MIN_TIER or tags & EXCL_TAGS: continue
            p = 'scripts/item_defs/vehicles/%s/%s.xml' % (nat, v.name)
            if p not in names: continue
            folders = set()
            try:
                for n in walk(packed_xml.parse(z.read(p))):
                    if isinstance(n.value, str):
                        m = re.match(r'vehicles/([^/]+)/([^/]+)/(.*)', n.value.strip())
                        if m:
                            folders.add((m.group(1), m.group(2)))
                            # Modellteile (Wanne, Turm, ...), die das Spiel fuer diesen Ordner laden will -
                            # auch von Panzern, die wir selbst nicht bauen (geteilte Modellordner)
                            # (nur normal/: crash-, collision- und _skins-Modelle leitet der Skinner nicht um)
                            if m.group(3).lower().startswith('normal/') and m.group(3).lower().endswith('.model'):
                                MODEL_REFS.setdefault((m.group(1).lower(), m.group(2).lower()), set()).add(m.group(3))
            except Exception:
                continue
            # Platzhalter = Panzer, die es im Spiel nicht mehr gibt (z.B. alter KV-1, T23)
            folders = {f for f in folders if 'placeholder' not in f[1].lower()}
            if not folders or any(f in skins for _, f in folders): continue
            vid = int(str(v.text('id')).strip())
            hid = (vid << 8) | (ni << 4) | 1
            cand = sorted(folders, key=lambda x: (x[1] != v.name, x[1]))
            nd, fo = cand[0]
            out.append(dict(name=v.name, nat=nd, folder=fo, hid=hid, lvl=lvl, folders=cand))
    return out

def wanted(name, prefixes):
    n = name.lower()
    if not n.startswith('vehicles/'): return False
    p = n.split('/')
    if len(p) < 4 or '/'.join(p[:3]) + '/' not in prefixes: return False
    if any(s in n for s in ('/_skins/', '/_skin/', '/crash/', '/collision', '/track')): return False
    if n.endswith('.vt'): return False
    if n.endswith('.dds'): return n.endswith('_am.dds') and not re.search(r'/lod[1-9]/', n)
    m = re.search(r'/normal/lod(\d+)/', n)
    if not m: return False
    # lod0 komplett (Geometrie fuer die Zonen-Projektion), lod1+ nur Modell/Visual (fuer die Skin-Detailstufen)
    return m.group(1) == '0' or n.endswith('.model') or n.endswith('.visual_processed')

def model_pakete():
    """Spielpakete, in denen Panzermodelle liegen koennen. Meist vehicles_level_*, manche (Hummel, FV304, Gonsalo)
    in shared_content*, seit 2.4.2.1 sogar Wanne/Fahrwerk in particles-part* (FV230 Canopener, Tiger P CFE A).
    Deshalb alle Pakete ausser HD, Ton, Oberflaeche und Shadern; die ueblichen zuerst (erstes Paket gewinnt).
    Gelesen wird nur das Inhaltsverzeichnis, das geht auch bei grossen Paketen schnell."""
    alle = sorted(glob.glob(os.path.join(WOT, 'res', 'packages', '*.pkg')))
    raus = re.compile(r'(_hd[-.]|^audioww|^gui-|^shaders|^scripts)', re.I)
    alle = [f for f in alle if not raus.search(os.path.basename(f))]
    def rang(f):
        b = os.path.basename(f).lower()
        return (0 if b.startswith('vehicles_level_') else 1 if b.startswith('shared_content') else 2, b)
    return sorted(alle, key=rang)

def extract(tanks):
    """Entpackt die noetigen Modelldateien. Nach einem Patch werden nur Dateien neu geschrieben,
    deren Pruefsumme (CRC) sich geaendert hat. Gibt das Verzeichnis {Datei: CRC} zurueck."""
    stamp_f = os.path.join(EXTRACT, 'stamp.json')
    man_f = os.path.join(EXTRACT, 'manifest.json')
    if CI:
        # Auf GitHub: die Modelldateien hat der PC schon entpackt und hochgeladen (daten_hochladen.py)
        try: man = json.load(open(man_f))
        except Exception: raise SystemExit('Keine hochgeladenen Modelldateien (hitzone_work/extract/manifest.json) gefunden.')
        log('Modelldateien vom PC-Upload:', len(man), 'Dateien'); return man
    pk = model_pakete()
    stamp = {os.path.basename(f): [os.path.getsize(f), int(os.path.getmtime(f))] for f in pk}
    try: old = json.load(open(stamp_f))
    except Exception: old = {}
    try: man = json.load(open(man_f))
    except Exception: man = {}
    have = old.get('folders', [])
    want = sorted({'vehicles/%s/%s/' % (n.lower(), f.lower()) for t in tanks for n, f in t.get('folders', [(t['nat'], t['folder'])])})
    if man and old.get('pkgs') == stamp and set(want) <= set(have) and old.get('v') == EXTRACT_VER:
        log('Modelldateien aktuell, kein Entpacken noetig.'); return man
    log('Pruefe Modelldateien in den Spielpaketen ...')
    prefixes = set(want); n = 0; new = {}
    for i, f in enumerate(pk):
        try: zf = zipfile.ZipFile(f)
        except Exception: continue
        for e in zf.infolist():
            if e.filename.endswith('/') or not wanted(e.filename, prefixes): continue
            if e.filename in new: continue   # gleiche Datei in mehreren Paketen: das erste (vehicles_level) gilt
            dst = os.path.join(EXTRACT, *e.filename.split('/'))
            prev = man.get(e.filename)
            try: size = os.path.getsize(dst)
            except OSError: size = -1
            # unveraendert: gleiche CRC wie letztes Mal (oder beim ersten Lauf ohne Verzeichnis: gleiche Groesse)
            same = size == e.file_size and (prev == e.CRC if prev is not None else not man)
            if not same:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                with zf.open(e) as s, open(dst, 'wb') as d: shutil.copyfileobj(s, d)
                n += 1
            new[e.filename] = e.CRC
        print('  %d/%d %s' % (i + 1, len(pk), os.path.basename(f)), flush=True)
    os.makedirs(EXTRACT, exist_ok=True)
    json.dump(new, open(man_f, 'w'))
    json.dump(dict(pkgs=stamp, folders=want, v=EXTRACT_VER), open(stamp_f, 'w'))
    log('Neu entpackt:', n, 'von', len(new), 'Dateien')
    return new

def pick_folders(tanks):
    """Pro Panzer den Modellordner nehmen, in dem die Wanne wirklich liegt
    (manche Panzer verweisen auf mehrere Ordner, z.B. M-VI-Y CFE, Gonsalo -> Caliban)."""
    for t in tanks:
        for nat, fo in t.get('folders', []):
            if os.path.exists(os.path.join(EXTRACT, 'vehicles', nat, fo, 'normal', 'lod0', 'Hull.primitives_processed')):
                t['nat'], t['folder'] = nat, fo; break

def has_modules(f):
    """True, wenn die Heatmap mindestens eine Modul-/Besatzungs-Textur (Typ 10-23) enthaelt.
    Manche Panzer (z.B. T40, T82, FV304, LTS-85) haben bei WOTInspector nur Panzerungsdaten."""
    try:
        import zlib, pb
        d = zlib.decompress(open(f, 'rb').read())
        for fn, wt, v in pb.fields(d):
            if fn not in (2, 3, 4): continue
            for ff, ww, x in pb.fields(v):
                if ff != 4: continue
                for f3, w3, t in pb.fields(x):
                    if f3 == 1:
                        if 10 <= t <= 23: return True
                        break
        return False
    except Exception:
        return True

def download(tanks):
    import urllib.request, urllib.error
    os.makedirs(HEAT, exist_ok=True)
    missing, old = [], []
    for t in tanks:
        f = os.path.join(HEAT, '%d.heatmap' % t['hid'])
        if not os.path.exists(f): missing.append(t)
        # leere Heatmaps (WOTInspector hat noch keine Trefferdaten) schon nach EMPTY_DAYS neu versuchen
        elif (lambda age: age > MAXAGE_DAYS * 86400 or (age > EMPTY_DAYS * 86400 and
                (os.path.getsize(f) < 20000 or not has_modules(f))))(time.time() - os.path.getmtime(f)):
            old.append((os.path.getmtime(f), t))
    old.sort(key=lambda x: x[0])
    nold = len(old) if '--alle-heatmaps' in sys.argv else DL_PER_RUN
    todo = missing + [t for _, t in old[:nold]]
    log('Heatmaps zu laden:', len(todo), '(fehlend:', len(missing), ', abgelaufen:', len(old),
        ', bereits aktuell:', len(tanks) - len(missing) - len(old), ')')
    miss = 0
    for i, t in enumerate(todo):
        f = os.path.join(HEAT, '%d.heatmap' % t['hid'])
        try:
            req = urllib.request.Request(URL % t['hid'], headers={'User-Agent': 'hitzone-update (private use)'})
            data = urllib.request.urlopen(req, timeout=30).read()
            if os.path.exists(f) and open(f, 'rb').read() == data:
                os.utime(f, None)   # gleicher Inhalt: nur als aktuell markieren
            else:
                open(f + '.tmp', 'wb').write(data); os.replace(f + '.tmp', f)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                miss += 1
                if os.path.exists(f): os.utime(f, None)
            else: log('  Fehler', t['name'], e)
        except Exception as e:
            log('  Fehler', t['name'], e)
        if (i + 1) % 20 == 0: print('  %d/%d' % (i + 1, len(todo)), flush=True)
        if i + 1 < len(todo): time.sleep(DELAY)
    if len(old) > nold: log('  Rest der abgelaufenen Heatmaps (%d) kommt bei den naechsten Laeufen dran.' % (len(old) - nold))
    log('Download fertig, ohne Heatmap:', miss)

def md5_file(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def heat_hashes(tanks):
    out = {}
    for t in tanks:
        f = os.path.join(HEAT, '%d.heatmap' % t['hid'])
        if os.path.exists(f): out[t['hid']] = md5_file(f)
    return out

def nation_prior(tanks, hh, prior_f=PRIOR_F):
    """Durchschnitts-Heatmap pro Nation. Zwischengespeichert, solange sich keine Heatmap aendert."""
    import numpy as np, hmmod, hmproj
    from scipy.ndimage import zoom
    sig = hashlib.md5(json.dumps(sorted(hh[t['hid']] for t in tanks if t['hid'] in hh)).encode()).hexdigest()
    try:
        z = np.load(prior_f)
        if str(z['__sig__']) == sig: return {k: z[k] for k in z.files if k != '__sig__'}
    except Exception: pass
    R = 32; acc = {}; cnt = {}
    for t in tanks:
        f = os.path.join(HEAT, '%d.heatmap' % t['hid'])
        if not os.path.exists(f): continue
        try: hm = hmmod.load(f)
        except Exception: continue
        for kind in ('hull', 'turret'):
            if not hm[kind]: continue
            comp = max(hm[kind], key=lambda c: sum(float(v.sum()) for v in c['tex'].values()))
            for ty, S in hmproj.density(comp['tex'], comp['b']).items():
                m = S.max()
                if m <= 0: continue
                s = zoom(np.log1p(S) / np.log1p(m), (1, R / S.shape[1], R / S.shape[1]), order=1)
                k = '%s|%s|%d' % (t['nat'], kind, ty)
                acc[k] = acc.get(k, 0) + s; cnt[k] = cnt.get(k, 0) + 1
    pr = {k: acc[k] / cnt[k] for k in acc}
    try:
        os.makedirs(BUILD, exist_ok=True)
        np.savez(prior_f, __sig__=np.array(sig), **pr)
    except Exception: pass
    return pr

def twins(tanks, man, hh, cache):
    """Panzer ohne eigene Heatmap -> Heatmap eines baugleichen Panzers (gleiche Wanne).
    Die Wannen-Kennung wird pro Modelldatei zwischengespeichert."""
    import numpy as np, mesh
    sc = cache.setdefault('sig', {}); sig = {}
    for t in tanks:
        rel = 'vehicles/%s/%s/normal/lod0/Hull.primitives_processed' % (t['nat'], t['folder'])
        p = os.path.join(EXTRACT, *rel.split('/'))
        if not os.path.exists(p): continue
        crc = man.get(rel); c = sc.get(t['name'])
        if c and crc is not None and c[0] == crc: s = c[1]
        else:
            try: m = mesh.load_multi(p)
            except Exception: continue
            s = json.dumps([len(m['pos']), [float(x) for x in np.round(m['pos'].min(0), 1)], [float(x) for x in np.round(m['pos'].max(0), 1)]])
            sc[t['name']] = [crc, s]
        sig[t['name']] = (s, t['hid'] in hh, t['hid'])
    out = {}
    for n, (s, h, _) in sig.items():
        if h: continue
        c = [v[2] for k, v in sig.items() if v[1] and v[0] == s]
        if c: out[n] = c[0]
    return out

def code_hash():
    h = hashlib.md5(str(CACHE_VER).encode())
    for f in sorted(glob.glob(os.path.join(LIB, '*.py'))) + sorted(glob.glob(os.path.join(HERE, 'icons', '*.png'))):
        h.update(os.path.basename(f).encode()); h.update(open(f, 'rb').read())
    return h.hexdigest()

def tank_key(t, hf, man_by_tank, hh_file, code, extra=''):
    h = hashlib.md5((code + extra).encode())
    h.update(hh_file.encode())
    for n, c in man_by_tank.get(('vehicles/%s/%s/' % (t['nat'], t['folder'])).lower(), []):
        h.update(('%s:%d;' % (n, c)).encode())
    return h.hexdigest()

def out_dir(t):
    return os.path.join(BUILD, *(SK + '%s/%s' % (t['nat'], t['folder'])).split('/'))

def build_all(hz_core, tanks, man, MODS):
    import skinbuild
    rebuild_all = '--alles' in sys.argv
    try: cache = json.load(open(CACHE_F))
    except Exception: cache = {}
    if cache.get('v') != CACHE_VER or not os.path.isdir(os.path.join(BUILD, 'res')): cache = {'v': CACHE_VER}
    tc = cache.setdefault('tanks', {})
    hh = heat_hashes(tanks)
    step('Baugleiche Panzer suchen')
    tw = twins(tanks, man, hh, cache)
    code = code_hash()
    by_tank = {}
    for n, c in man.items():
        p = n.lower().split('/')
        if len(p) > 3: by_tank.setdefault('/'.join(p[:3]) + '/', []).append((n.lower(), c))
    for v in by_tank.values(): v.sort()
    dds_sig = reskin_sig(MODS)

    jobs = []; rep = []; keep = set(); seen = set(); keys = {}; cached = 0
    # Erster Lauf mit Version 3: vorhandene Bau-Ergebnisse (mit Detailstufen) uebernehmen statt alles neu zu bauen
    seed = not tc and not rebuild_all
    for t in tanks:
        key = (t['nat'], t['folder'])
        if key in seen: continue
        base = os.path.join(EXTRACT, 'vehicles', t['nat'], t['folder'])
        if not os.path.isdir(os.path.join(base, 'normal', 'lod0')): rep.append((t['name'], 'kein Modell')); continue
        hid = t['hid'] if t['hid'] in hh else tw.get(t['name'])
        hf = os.path.join(HEAT, '%d.heatmap' % hid) if hid is not None else None
        extra = dds_sig if t['name'] in RESKIN else ''
        # geteilte Trefferdaten der Hitzone-Nutzer (bau/ci/treffer_holen.py), immer vom Panzer selbst
        tf = os.path.join(TREFFER, '%d.json' % t['hid'])
        tf = tf if os.path.exists(tf) else None
        if tf: extra += md5_file(tf)
        k = tank_key(t, hf, by_tank, hh.get(hid, '-') if hid is not None else '-', code, extra)
        c = tc.get(t['name'])
        if seed and t['name'] not in RESKIN and hf and os.path.isdir(os.path.join(out_dir(t), 'normal', 'lod1')):
            c = tc[t['name']] = {'k': k, 'r': 'ok'}
        if not rebuild_all and c and c.get('k') == k and (not c['r'].startswith('ok') or os.path.isdir(out_dir(t))):
            rep.append((t['name'], c['r'])); cached += 1
            if c['r'].startswith('ok'): seen.add(key); keep.add(key)
            continue
        if os.path.isdir(out_dir(t)): shutil.rmtree(out_dir(t))
        keys[t['name']] = k
        if t['name'] in RESKIN:
            src, mp = RESKIN[t['name']]
            try:
                skinbuild.build_skin(base, BUILD, t['nat'], t['folder'], lambda fn, im: im)
                for dstn, srcn in mp.items():
                    data = base_tex(MODS, src, srcn)
                    if data: open(os.path.join(out_dir(t), dstn), 'wb').write(data)
                r = 'ok (Skin von %s)' % src
            except Exception as e:
                r = 'FEHLER ' + repr(e)[:150]; traceback.print_exc()
            rep.append((t['name'], r)); tc[t['name']] = {'k': k, 'r': r}
            if r.startswith('ok'): seen.add(key); keep.add(key)
        elif hf is None and tf is None:
            r = 'keine Heatmap'; rep.append((t['name'], r)); tc[t['name']] = {'k': k, 'r': r}
        else:
            seen.add(key)
            jobs.append((t['name'], t['nat'], t['folder'], hf, base, BUILD, tf))
    log('Unveraendert (aus dem Cache):', cached, '| neu zu bauen:', len(jobs))
    byname = {t['name']: t for t in tanks}
    # Stufe IV-VII und VIII-XI getrennt bauen, jeweils mit dem Nations-Durchschnitt ihrer Stufen
    groups = [('Stufe VIII-XI', PRIOR_F, lambda t: t.get('lvl', HIGH_TIER) >= HIGH_TIER),
              ('Stufe IV-VII', os.path.join(BUILD, 'nation_prior_low.npz'), lambda t: t.get('lvl', HIGH_TIER) < HIGH_TIER)]
    all_jobs = jobs
    for gname, prior_f, inband in groups:
        jobs = [j for j in all_jobs if inband(byname[j[0]])]
        if not jobs: continue
        step('Nations-Durchschnitt %s (Heatmaps)' % gname)
        prior = nation_prior([t for t in tanks if inband(t)], hh, prior_f)
        n = max(1, min(len(jobs), 8, (os.cpu_count() or 2) - 1))
        step('Baue %d Panzer (%s) mit %d Prozessen' % (len(jobs), gname, n))
        t1 = time.time()
        if n == 1:
            import hz_worker
            hz_worker.init(prior, None)
            results = map(hz_worker.work, jobs)
            pool = None
        else:
            import multiprocessing as mp
            import hz_worker
            pool = mp.get_context('spawn').Pool(n, initializer=hz_worker.init, initargs=(prior, None))
            results = pool.imap_unordered(hz_worker.work, jobs)
        try:
            for i, (name, r) in enumerate(results):
                t = byname[name]
                rep.append((name, r)); tc[name] = {'k': keys[name], 'r': r}
                if r.startswith('ok'): keep.add((t['nat'], t['folder']))
                if (i + 1) % 10 == 0 or i + 1 == len(jobs):
                    print('  gebaut %d/%d (%.0f s)' % (i + 1, len(jobs), time.time() - t1), flush=True)
        finally:
            if pool: pool.close(); pool.join()
    # Sicherheitsnetz: Gibt es unseren Skin-Ordner, laedt das Spiel ALLE Teile aus diesem Ordner von dort.
    # Fehlt dann ein Teil (z.B. Hull.model, weil die Wanne in einem nicht entpackten Spielpaket lag), stuerzt
    # WoT beim Laden der Karte ab ("Failed to load model ... Compound building failed", 08.12.2026 mit dem
    # FV230 Canopener). Solche Panzer bekommen lieber keinen Skin. Prueft auch die Skins aus dem Cache.
    for t in tanks:
        key = (t['nat'], t['folder'])
        if key not in keep: continue
        miss = unvollstaendig(t['nat'], t['folder'])
        if not miss: continue
        keep.discard(key)
        r = 'Modell unvollstaendig (%s fehlt)' % miss
        rep[:] = [(n, x) for n, x in rep if n != t['name']] + [(t['name'], r)]
        if t['name'] in tc: tc[t['name']]['r'] = r
    # Ordner von Panzern entfernen, die nicht mehr gebaut werden (z.B. weil ProTanki jetzt einen Skin hat)
    root = os.path.join(BUILD, *SK.split('/'))
    if os.path.isdir(root):
        for nat in os.listdir(root):
            for fo in os.listdir(os.path.join(root, nat)):
                if (nat, fo) not in keep: shutil.rmtree(os.path.join(root, nat, fo), ignore_errors=True)
    names = {t['name'] for t in tanks}
    for n in list(tc):
        if n not in names: del tc[n]
    os.makedirs(BUILD, exist_ok=True)
    json.dump(cache, open(CACHE_F + '.tmp', 'w')); os.replace(CACHE_F + '.tmp', CACHE_F)
    for n, r in rep:
        if not r.startswith('ok'): log('  ohne Skin:', n, '-', r)
    log('Skins im Paket:', len(keep))
    build_all.skins = len(keep)
    build_all.fehlt = sum(1 for n, r in rep if r.strip() in ('keine Heatmap', 'kein Modell') or r.startswith('Modell unvollstaendig'))

def unvollstaendig(nat, folder):
    """Leerer Text, wenn der Skin-Ordner alles hat, was das Spiel daraus laden wird, sonst die fehlende Datei:
    jedes Modell aus den Fahrzeug-Definitionen, und fuer jede .model-Datei ihr Visual und ihre naechste
    Detailstufe (parent), soweit die in unserem Skin-Ordner liegen sollen. Gross/klein egal (wie unter Windows)."""
    d = os.path.join(BUILD, *(SK + '%s/%s' % (nat, folder)).split('/'))
    files = {}
    for root, ds, fs in os.walk(d):
        for f in fs:
            files[os.path.relpath(os.path.join(root, f), d).replace('\\', '/').lower()] = os.path.join(root, f)
    for r in sorted(MODEL_REFS.get((nat.lower(), folder.lower()), ())):
        if r.lower() not in files: return r
    if not any(k.startswith('normal/') and k.endswith('.model') for k in files): return 'normal/lod0/*.model'
    own = ('vehicles/tv.protanki.skinner/%s/%s/' % (nat, folder)).lower()
    for k, f in sorted(files.items()):
        if not k.endswith('.model'): continue
        try: txt = open(f, encoding='utf-8', errors='replace').read()
        except OSError: return k
        for tag, ext in (('nodefullVisual', '.visual_processed'), ('parent', '.model')):
            for m in re.finditer(r'<%s>\s*(\S+)\s*</%s>' % (tag, tag), txt):
                ref = m.group(1).lower()
                if ref.startswith(own) and ref[len(own):] + ext not in files: return ref[len(own):] + ext
    return ''

def fernsicht():
    """Hitzone auch auf grosse Entfernung: Neuere Panzer nutzen ab ca. 190 m (lod4) eine kleine
    Sammeltextur (*_proxy_AM.dds) und zeigen dort den Original-Skin. Fuer Wanne/Turm wird lod4 deshalb
    auf das Modell von lod3 (mit Hitzone-Textur) umgestellt. Laeuft ueber alle gebauten Skins, auch die
    aus dem Cache, und schreibt nur, wenn sich etwas aendert."""
    root = os.path.join(BUILD, *SK.split('/'))
    n = 0
    if not os.path.isdir(root): return
    for nat in sorted(os.listdir(root)):
        for fo in sorted(os.listdir(os.path.join(root, nat))):
            nd = os.path.join(root, nat, fo, 'normal')
            if not os.path.isdir(nd): continue
            lods = sorted((int(d[3:]), d) for d in os.listdir(nd) if re.match(r'^lod\d+$', d))
            have = {}   # Teil -> Text der naechsten Detailstufe mit Hitzone-Textur
            for _, lod in lods:
                for f in sorted(os.listdir(os.path.join(nd, lod))):
                    if not f.endswith('.visual_processed'): continue
                    p = os.path.join(nd, lod, f)
                    with open(p, 'rb') as fh: txt = fh.read()
                    if b'tv.protanki.skinner' in txt:
                        have[f] = txt
                    elif f in have and b'proxy_' in txt.lower():
                        with open(p, 'wb') as fh: fh.write(have[f])
                        n += 1
    log('Fernsicht (lod4 mit Hitzone):', n, 'Modellteile umgestellt' if n else 'nichts zu tun')

def foreign_files(MODS):
    """Alle Dateipfade, die schon in einem ANDEREN .wotmod im Mod-Ordner stecken. WoT laedt ein Paket gar nicht,
    wenn es auch nur eine Datei mit einem anderen Paket teilt ("ignored due to conflict") - die lassen wir weg."""
    out = set()
    lf = os.path.join(WOT, 'fremde_dateien.txt')   # auf GitHub: Liste vom PC (daten_hochladen.py)
    if CI or not os.path.isdir(MODS):
        if os.path.exists(lf): out.update(l.strip() for l in open(lf, encoding='utf-8') if l.strip())
        return out
    own = {os.path.basename(MASTER).lower(), 'zz_hitzone_friends.wotmod', 'zz_hitzone_t832.wotmod'}
    for root, ds, fs in os.walk(MODS):
        for f in fs:
            if not f.lower().endswith('.wotmod') or f.lower() in own: continue
            try:
                with zipfile.ZipFile(os.path.join(root, f)) as z:
                    out.update(n for n in z.namelist() if not n.endswith('/'))
            except Exception: pass
    return out

def pkg_files(skip=frozenset()):
    """Alle Dateien fuers Paket: (Pfad auf Platte, Pfad im Paket), ohne Dateien, die ein anderes Paket schon hat.
"""
    out = {}
    for base in (BUILD,):
        for root, ds, fs in os.walk(os.path.join(base, 'res')):
            for f in fs:
                p = os.path.join(root, f); rel = os.path.relpath(p, base).replace('\\', '/')
                if rel not in skip: out[rel] = p
    return sorted((p, rel) for rel, p in out.items())

def files_sig(skip=frozenset()):
    h = hashlib.md5()
    for p, rel in sorted(pkg_files(skip), key=lambda x: x[1]):
        st = os.stat(p)
        h.update(('%s|%d|%d;' % (rel, st.st_size, int(st.st_mtime))).encode())
    h.update(open(os.path.join(LIB, 'mod_hitzone_nostyle.pyc'), 'rb').read())
    if os.path.exists(os.path.join(LIB, 'hitzone_nostyle.src')):
        h.update(open(os.path.join(LIB, 'hitzone_nostyle.src'), 'rb').read())
    return h.hexdigest()

def package(MODS):
    """Paket nur neu schreiben, wenn sich etwas geaendert hat; dann in den Mod-Ordner kopieren.
    Gibt True zurueck, wenn das Paket neu ist."""
    foreign = foreign_files(MODS)
    mine = [rel for p, rel in pkg_files()]
    skip = frozenset(r for r in mine if r in foreign)
    if skip:
        log('ACHTUNG: %d Dateien gibt es schon in einem anderen Paket, die bleiben draussen (sonst laedt WoT unser Paket nicht):' % len(skip),
            ', '.join(sorted({'/'.join(r.split('/')[3:5]) for r in skip})[:20]))
    sig = files_sig(skip)
    sig_f = MASTER + '.sig'
    old = open(sig_f).read().strip() if os.path.exists(sig_f) else ''
    changed = old != sig or not os.path.exists(MASTER)
    if changed:
        step('Paket schreiben')
        tmp = MASTER + '.neu'
        z = zipfile.ZipFile(tmp, 'w', zipfile.ZIP_STORED)
        dirs = set()
        for p, rel in sorted(pkg_files(skip), key=lambda x: x[1]):
            parts = rel.split('/')
            for i in range(1, len(parts)):
                d = '/'.join(parts[:i]) + '/'
                if d not in dirs: dirs.add(d); z.writestr(zipfile.ZipInfo(d), b'')
            z.write(p, rel)
        for d in ('res/scripts/', 'res/scripts/client/', 'res/scripts/client/gui/', 'res/scripts/client/gui/mods/'):
            z.writestr(zipfile.ZipInfo(d), b'')
        z.write(os.path.join(LIB, 'mod_hitzone_nostyle.pyc'), NOSTYLE)
        if os.path.exists(os.path.join(LIB, 'hitzone_nostyle.src')):
            z.write(os.path.join(LIB, 'hitzone_nostyle.src'), NOSTYLE_SRC)
        z.close()
        os.replace(tmp, MASTER)
        open(sig_f, 'w').write(sig)
    else:
        log('Paket unveraendert.')
    # Seit 06.12.: der Updater installiert nichts mehr ins Spiel. Installiert wird mit dem Programm
    # "Anno Mods (Tobi)" bzw. bei Freunden mit "Anno Mods" aus der Anno-Mods-Zip.
    log('Paket fertig (wird nicht mehr direkt ins Spiel installiert):', MASTER)
    return changed

def nostyle_only_bytes():
    """Kleines Paket nur mit dem Tarnungs-Skript (im ProTanki-Modus liegen die Skins in res_mods)."""
    import io
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w', zipfile.ZIP_STORED) as z:
        for d in ('res/', 'res/scripts/', 'res/scripts/client/', 'res/scripts/client/gui/', 'res/scripts/client/gui/mods/'):
            z.writestr(zipfile.ZipInfo(d, (2026, 1, 1, 0, 0, 0)), b'')
        zi = zipfile.ZipInfo(NOSTYLE, (2026, 1, 1, 0, 0, 0))
        z.writestr(zi, open(os.path.join(LIB, 'mod_hitzone_nostyle.pyc'), 'rb').read())
        if os.path.exists(os.path.join(LIB, 'hitzone_nostyle.src')):
            z.writestr(zipfile.ZipInfo(NOSTYLE_SRC, (2026, 1, 1, 0, 0, 0)), open(os.path.join(LIB, 'hitzone_nostyle.src'), 'rb').read())
    return b.getvalue()

def install_std(MODS):
    """ProTanki-Modus: unsere Skins nach res_mods\\<ver>\\skins\\standard schreiben (Pfade in den Modellen umgeschrieben).
    Nur geaenderte Dateien. Unsere alten Ordner (mit MARK), die nicht mehr gebaut werden, kommen weg.
    ProTanki-Ordner (ohne MARK) werden nie angefasst."""
    sd = std_dir(MODS); root = os.path.join(BUILD, *SK.split('/'))
    built = set(); n_new = 0; skipped = []
    if os.path.isdir(root):
        for nat in sorted(os.listdir(root)):
            for fo in sorted(os.listdir(os.path.join(root, nat))):
                src = os.path.join(root, nat, fo); dstf = os.path.join(sd, nat, fo)
                if os.path.isdir(dstf) and not os.path.exists(os.path.join(dstf, MARK)):
                    skipped.append(fo); continue
                built.add((nat, fo))
                for r, ds, fs in os.walk(src):
                    for f in fs:
                        sp = os.path.join(r, f); dp = os.path.join(dstf, os.path.relpath(sp, src))
                        os.makedirs(os.path.dirname(dp), exist_ok=True)
                        if f.endswith(('.model', '.visual_processed')):
                            data = open(sp, 'rb').read().replace(b'vehicles/tv.protanki.skinner/', STD_PREFIX)
                            if os.path.exists(dp) and open(dp, 'rb').read() == data: continue
                            open(dp, 'wb').write(data)
                        else:
                            if os.path.exists(dp) and os.path.getsize(dp) == os.path.getsize(sp) and os.path.getmtime(dp) >= os.path.getmtime(sp): continue
                            shutil.copy2(sp, dp)
                        n_new += 1
                mk = os.path.join(dstf, MARK)
                if not os.path.exists(mk):
                    open(mk, 'w').write('Hitzone-Erweiterung (Anno) - wird von hitzone_update\\update.py verwaltet\n')
    n_del = 0
    for nat in os.listdir(sd):
        nd = os.path.join(sd, nat)
        if not os.path.isdir(nd): continue
        for fo in os.listdir(nd):
            if os.path.exists(os.path.join(nd, fo, MARK)) and (nat, fo) not in built:
                shutil.rmtree(os.path.join(nd, fo), ignore_errors=True); n_del += 1
    if skipped: log('Schon im ProTanki-Pack, nicht ueberschrieben:', ', '.join(skipped[:20]))
    log('Installiert nach %s: %d Panzer (%d Dateien neu/geaendert, %d alte Ordner entfernt)' % (sd, len(built), n_new, n_del))

SKCFG_PACK = {'name': 'Hitzone (ProTanki + Anno)', 'path': 'skins/standard'}
def ensure_skinner_cfg():
    """Der ProTanki-Lader zeigt nur Skins aus Paketen, die in mods\\configs\\skinner\\skinner.json eingetragen sind
    (frisch angelegt ist die Liste leer -> keine Hitzones). Eintrag skins/standard setzen und auswaehlen."""
    f = os.path.join(WOT, 'mods', 'configs', 'skinner', 'skinner.json')
    try: c = json.load(open(f, encoding='utf-8-sig'))
    except Exception: c = {'actionKeySet': [-1], 'disableEnhancedContour': True, 'disableOnArty': False, 'displayMethod': 0, 'displayTarget': 1}
    packs = [p for p in c.get('installedTexturePacks') or [] if isinstance(p, dict)]
    idx = next((i for i, p in enumerate(packs) if str(p.get('path', '')).strip('/').lower() == 'skins/standard'), None)
    if idx is None: packs.append(dict(SKCFG_PACK)); idx = len(packs) - 1
    new = dict(c, installedTexturePacks=packs, currentTexturePack=idx, enabled=True)
    if new != c:
        try:
            os.makedirs(os.path.dirname(f), exist_ok=True)
            open(f, 'w', encoding='utf-8', newline='\r\n').write(json.dumps(new, indent=4, sort_keys=True))
            log('Skinner-Einstellung gesetzt (Skin-Paket skins/standard):', f)
        except OSError as e:
            log('WARNUNG: skinner.json nicht schreibbar (WoT offen?):', e)
    else:
        log('Skinner-Einstellung passt.')

def anno_mod():
    f = sorted(glob.glob(os.path.join(ANNO_DIR, 'anno.c11n_search_*.wotmod')))
    return f[-1] if f else None

def repl_mod():
    f = sorted(glob.glob(os.path.join(REPL_DIR, 'anno.replays_*.wotmod')))
    return f[-1] if f else None

def mm_mod():
    # Minimap groesser: nur fuer die Anno-Mods-Zip (liegt in mod_patch\fuer_freunde, damit der Patcher es nicht bei Tobi installiert);
    # liegt es in eigene\, wird es auch bei Tobi installiert
    f = sorted(glob.glob(os.path.join(ZUSATZ_DIR, 'anno.minimap_*.wotmod')) + glob.glob(os.path.join(REPL_DIR, 'anno.minimap_*.wotmod')), key=os.path.basename)
    return f[-1] if f else None

def zip_path():
    """Anno-Mods-Zip (= GitHub-Asset) liegt seit 06.12. im Ordner hitzone_update, nicht mehr auf dem Desktop.
    Eine alte Desktop-Zip wird einmal hierher verschoben (spart den Neubau)."""
    zp = os.path.join(HERE, GH_ASSET)
    desk = os.path.join(os.environ.get('USERPROFILE', os.path.expanduser('~')), 'Desktop')
    alt = os.path.join(desk, GH_ASSET)
    if os.path.isdir(desk) and os.path.abspath(alt) != os.path.abspath(zp) and os.path.exists(alt):
        try:
            if not os.path.exists(zp): shutil.move(alt, zp)
            else: os.remove(alt)
            log('Anno-Mods-Zip vom Desktop nach', HERE, 'verschoben.')
        except Exception as e:
            log('Desktop-Zip konnte nicht verschoben werden:', e)
    return zp

def elo_mod():
    # Zusatz zu CalculationElo (nur unser Code; das Original laedt der Installer beim Freund von wgmods 7415)
    f = sorted(glob.glob(os.path.join(ZUSATZ_DIR, 'anno.elo_zusatz_*.wotmod')), key=os.path.basename)
    return f[-1] if f else None

def extra_files():
    """Zusatzdateien fuer die Anno-Mods-Zip: {Pfad in der Zip: Datei auf dem PC}."""
    out = {}
    for m in (anno_mod(), repl_mod(), mm_mod(), elo_mod()):
        if m: out['dateien/' + os.path.basename(m)] = m
    if repl_mod():
        for f in RA_FILES:
            p = os.path.join(RA_DIR, f)
            if os.path.exists(p): out['dateien/replay_aufraeumer/' + f] = p
        p = os.path.join(LIB, 'packed_xml.py')   # fuer Panzerstufen ohne hitzone_update
        if os.path.exists(p): out['dateien/replay_aufraeumer/packed_xml.py'] = p
    return out

def zip_current(zp):
    """True, wenn die Anno-Mods-Zip schon die aktuelle Anpassen-Suche / Replay-Mod enthaelt."""
    try:
        z = zipfile.ZipFile(zp)
        names = z.namelist()
        # Mods (gleicher Name, aber neuer Inhalt zaehlt auch) und Replay-Programm
        for rel, p in extra_files().items():
            if rel not in names or z.read(rel) != open(p, 'rb').read(): return False
        # Installer-Dateien (installer.ps1, Bat, LIESMICH) geaendert? Dann Zip neu bauen und hochladen.
        for rel in ('dateien/installer.ps1', 'dateien/gui.ps1', 'Anno Mods.exe', 'Anno_Mods_installieren.bat', 'LIESMICH.txt'):
            p = os.path.join(TPL, *rel.split('/'))
            if os.path.exists(p) and (rel not in z.namelist() or z.read(rel) != open(p, 'rb').read()): return False
        return True
    except Exception: return False

def package_friends():
    """Anno-Mods-Zip aus deinem fertigen Paket: ohne Skript (nostyle liegt extra bei) und ohne T-832-Texturen
    (die baut der Installer beim Freund aus dessen ProTanki-Paket)."""
    if not os.path.exists(MASTER):
        log('Kein fertiges Paket da - erst normal updaten.'); return
    if not os.path.isdir(TPL):
        log('Vorlage freunde_installer fehlt - Installer-Zip nicht gebaut.'); return
    step('Anno-Mods-Zip schreiben')
    T832 = SK + 'american/A158_T832/'
    fw = os.path.join(HERE, 'zz_hitzone_friends.wotmod')
    src = zipfile.ZipFile(MASTER)
    t832 = []
    with zipfile.ZipFile(fw + '.neu', 'w', zipfile.ZIP_STORED) as z:
        for i in src.infolist():
            n = i.filename
            if n.startswith('res/scripts'): continue
            if n.startswith(T832):
                if not n.endswith('/') and not n.lower().endswith('.dds'): t832.append(n)
                continue
            zi2 = zipfile.ZipInfo(n, i.date_time); zi2.external_attr = i.external_attr
            z.writestr(zi2, b'' if n.endswith('/') else src.read(i))
    os.replace(fw + '.neu', fw)
    zout = zip_path()
    tmp = zout + '.neu'
    ver = time.strftime('%Y.%m.%d-%H%M')
    nskins = len({'/'.join(n.split('/')[3:5]) for n in src.namelist() if n.startswith(SK) and n.lower().endswith('_am.dds')})
    with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zi:
        zi.writestr('dateien/version.txt', '%s\r\n%d Skins\r\n' % (ver, nskins))
        for root, ds, fs in sorted(os.walk(TPL)):
            ds.sort()
            for f in sorted(fs):
                p = os.path.join(root, f); rel = os.path.relpath(p, TPL).replace('\\', '/')
                if rel.startswith('dateien/t832/') and t832: continue
                if rel.startswith('dateien/hitzone.nostyle_1.0.0') or rel == 'dateien/version.txt': continue
                if rel == 'Hitzone_installieren.bat' or re.match(r'dateien/((anno|tobi)\.c11n_search_|anno\.replays_|anno\.minimap_|anno\.elo_zusatz_|replay_aufraeumer/)', rel): continue
                zi.write(p, rel)
        for n in t832:
            zi.writestr('dateien/t832/' + n, src.read(n))
        zi.write(fw, 'dateien/zz_hitzone_friends.wotmod', compress_type=zipfile.ZIP_STORED)
        for rel, p in sorted(extra_files().items()):
            zi.write(p, rel)
        if not anno_mod(): log('WARNUNG: keine anno.c11n_search_*.wotmod in', ANNO_DIR, '- Anpassen-Suche fehlt in der Zip')
        if not repl_mod(): log('WARNUNG: keine anno.replays_*.wotmod in', REPL_DIR, '- Replay-Aufraeumer fehlt in der Zip')
        if not mm_mod(): log('WARNUNG: keine anno.minimap_*.wotmod in', ZUSATZ_DIR, '- Minimap groesser fehlt in der Zip')
    os.replace(tmp, zout)
    log('Anno-Mods-Zip:', zout, '- Version', ver, '-', nskins, 'Skins')
    if '--nicht-hochladen' not in sys.argv: github_upload(zout)

def gh_api(method, url, token, data=None, headers=None, raw=None):
    import urllib.request
    h = {'Accept': 'application/vnd.github+json',
         'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'hitzone-update'}
    if token: h['Authorization'] = 'Bearer ' + token
    if headers: h.update(headers)
    body = raw if raw is not None else (json.dumps(data).encode() if data is not None else None)
    if data is not None: h['Content-Type'] = 'application/json'
    req = urllib.request.Request(url, data=body, headers=h, method=method)
    with urllib.request.urlopen(req, timeout=3600) as r:
        t = r.read()
        return json.loads(t) if t else None

def gh_token():
    t = os.environ.get('HZ_GH_TOKEN')
    if t: return t.strip()
    if not os.path.exists(GH_TOKEN_F): return None
    z = open(GH_TOKEN_F, encoding='utf-8-sig').read().split()
    return z[0].strip() if z else ''   # bei mehreren Zeilen der erste Token

def content_sig():
    """Pruefsumme ueber den INHALT der Zip (Skins, Mods, Installer), ohne Datum/Version.
    Gleich wie im letzten Release -> nichts Neues, kein Release (sonst laedt jeder Freund jede Nacht 700 MB)."""
    h = hashlib.md5(b'anno-mods-1')
    def add(name, p):
        h.update(name.encode() + b'\0')
        with open(p, 'rb') as f:
            for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    foreign = foreign_files(mods_dir_safe())
    mine = [rel for p, rel in pkg_files()]
    skip = frozenset(r for r in mine if r in foreign)
    for p, rel in sorted(pkg_files(skip), key=lambda x: x[1]): add(rel, p)
    for f in ('mod_hitzone_nostyle.pyc', 'hitzone_nostyle.src'):
        if os.path.exists(os.path.join(LIB, f)): add('lib/' + f, os.path.join(LIB, f))
    for rel, p in sorted(extra_files().items()): add(rel, p)
    for root, ds, fs in sorted(os.walk(TPL)):
        ds.sort()
        for f in sorted(fs):
            p = os.path.join(root, f); rel = os.path.relpath(p, TPL).replace('\\', '/')
            if rel.startswith('dateien/t832/') or rel == 'dateien/version.txt': continue
            add('tpl/' + rel, p)
    return h.hexdigest()

def mods_dir_safe():
    try: return mods_dir()
    except Exception: return os.path.join(WOT, 'mods', 'x')

def release_sig():
    """Inhalts-Pruefsumme des neuesten Releases (Asset Anno_Mods_WoT.sig), None wenn keins/unbekannt."""
    import urllib.request
    try:
        rel = gh_api('GET', 'https://api.github.com/repos/' + GH_REPO + '/releases/latest', gh_token() or '')
        release_sig.zeit = rel.get('published_at') or rel.get('created_at')
        m = re.search(r'\((\d+) Skins\)', rel.get('body') or '')
        release_sig.skins = int(m.group(1)) if m else None
        a = [x for x in rel.get('assets', []) if x['name'] == GH_SIG]
        if not a or not any(x['name'] == GH_ASSET for x in rel.get('assets', [])): return None
        req = urllib.request.Request(a[0]['browser_download_url'], headers={'User-Agent': 'hitzone-update'})
        return urllib.request.urlopen(req, timeout=60).read().decode().strip()
    except Exception as e:
        log('Neuestes Release nicht lesbar:', repr(e)[:200]); return None

def release_text(zout, nskins):
    """Text fuers GitHub-Release: was drin ist (mit Versionen), wie man installiert, Credits."""
    v = {}
    try:
        for n in zipfile.ZipFile(zout).namelist():
            m = re.match(r'dateien/anno\.(c11n_search|replays|minimap|elo_zusatz)_([\d.]+)\.wotmod$', n)
            if m: v[m.group(1)] = m.group(2)
    except Exception: pass
    def ver(k): return (' ' + v[k]) if k in v else ''
    z = ['Automatisch gebaut am %s%s.' % (time.strftime('%d.%m.%Y %H:%M'), ' auf GitHub' if CI else ''), '',
         '### Enthalten', '',
         '| Mod | Version | Standard |', '|---|---|---|',
         '| Hitzone-Skins Erweiterung (%s Skins, Stufe IV-XI) + Tarnungs-Entferner | %s | an |' % (nskins, time.strftime('%Y.%m.%d')),
         '| Anpassen-Suche |%s | an |' % ver('c11n_search')]
    if 'replays' in v: z.append('| Replay-Aufraeumer |%s | aus |' % ver('replays'))
    if 'minimap' in v: z.append('| Minimap groesser |%s | aus |' % ver('minimap'))
    if 'elo_zusatz' in v: z.append('| ELO-Rechner (CalculationElo von wgmods + Zusatz) |%s | aus |' % ver('elo_zusatz'))
    z += ['', 'Beschreibung aller Mods: https://github.com/%s#readme' % GH_REPO, '',
          '### Installieren', '',
          '1. `%s` laden, komplett entpacken und den Ordner behalten.' % GH_ASSET,
          '2. WoT schliessen, `Anno Mods.exe` starten (Windows-Warnung: "Weitere Informationen" > "Trotzdem ausfuehren").',
          '3. Mods anhaken, "Installieren / Aktualisieren" klicken.', '',
          'Das Programm holt sich neue Versionen beim Start selbst. Nach einem Aslain-Update oder WoT-Patch einfach nochmal installieren.',
          'Voraussetzung fuer die Hitzones: das ProTanki-Hitzone-Pack (laedt das Programm selbst von hjundaj.com, nicht in dieser Zip).', '',
          '### Credits', '',
          '- Moduldaten: WOTInspector / Armor Inspector (https://wotinspector.com), mit Erlaubnis von reven86.',
          '- Zusaetzlich geteilte Trefferdaten der Hitzone-Nutzer (anonym, im Mod Menu abschaltbar, siehe README "Trefferdaten teilen").',
          '- Hitzone-Pack: ProTanki (https://hjundaj.com/hit-zones-zoom-effect-protanki/), nicht enthalten.',
          '- CalculationElo: _Under_Pressure_ (https://wgmods.net/7415), nicht enthalten, kommt von wgmods.',
          '', 'Rein optische bzw. Komfort-Mods, nach der aktuellen Wargaming-Liste nicht verboten. Nutzung auf eigene Verantwortung.']
    return '\n'.join(z)

def github_upload(zout):
    """Neue Anno-Mods-Zip als GitHub-Release veroeffentlichen (nur wenn github_token.txt da ist)."""
    token = gh_token()
    if token is None:
        log('GitHub-Upload uebersprungen (keine github_token.txt neben update.py).'); return
    if not token or not os.path.exists(zout):
        log('GitHub-Upload uebersprungen (Token leer oder keine Zip).'); return
    import urllib.error
    try:
        info = zipfile.ZipFile(zout).read('dateien/version.txt').decode('utf-8', 'replace').split()
        ver, nskins = info[0], (info[1] if len(info) > 1 else '?')
    except Exception:
        log('GitHub-Upload uebersprungen: Zip hat keine Versionsnummer (mit --freunde neu bauen).'); return
    api = 'https://api.github.com/repos/' + GH_REPO
    step('GitHub-Release %s hochladen' % ver)
    try:
        try:
            rel = gh_api('GET', api + '/releases/tags/v' + ver, token)
            log('Release v%s gibt es schon.' % ver)
        except urllib.error.HTTPError as e:
            if e.code != 404: raise
            rel = gh_api('POST', api + '/releases', token, {
                'tag_name': 'v' + ver, 'name': 'Anno Mods ' + ver,
                'body': release_text(zout, nskins),
                'make_latest': 'true'})
        if any(a['name'] == GH_ASSET for a in rel.get('assets', [])):
            log('Zip ist schon im Release.')
        else:
            size = os.path.getsize(zout)
            up = rel['upload_url'].split('{')[0] + '?name=' + GH_ASSET
            log('Lade %.0f MB hoch ...' % (size / 1048576.0))
            class Fortschritt:   # meldet alle ~2 % den Stand (fuer das Updater-Fenster)
                def __init__(self, f): self.f, self.n, self.last = f, 0, -1
                def read(self, k=-1):
                    b = self.f.read(k); self.n += len(b)
                    p = int(50 * self.n / max(1, size))
                    if p != self.last:
                        self.last = p; print('  hochgeladen %d/%d MB' % (self.n // 1048576, size // 1048576), flush=True)
                    return b
            with open(zout, 'rb') as f:
                gh_api('POST', up, token, raw=Fortschritt(f), headers={'Content-Type': 'application/zip', 'Content-Length': str(size)})
            log('Hochgeladen:', rel.get('html_url', ''))
        sig = getattr(github_upload, 'sig', None)
        if sig and not any(a['name'] == GH_SIG for a in rel.get('assets', [])):
            up = rel['upload_url'].split('{')[0] + '?name=' + GH_SIG
            gh_api('POST', up, token, raw=sig.encode(), headers={'Content-Type': 'text/plain', 'Content-Length': str(len(sig))})
        # alte Releases (und ihre Tags) aufraeumen
        rels = sorted(gh_api('GET', api + '/releases?per_page=100', token), key=lambda r: r['created_at'], reverse=True)
        for r in rels[GH_KEEP:]:
            if not r['tag_name'].startswith('v20'): continue
            gh_api('DELETE', api + '/releases/%d' % r['id'], token)
            try: gh_api('DELETE', api + '/git/refs/tags/' + r['tag_name'], token)
            except urllib.error.HTTPError: pass
            log('Altes Release geloescht:', r['tag_name'])
    except urllib.error.HTTPError as e:
        msg = e.read()[:300].decode('utf-8', 'replace')
        log('WARNUNG: GitHub-Upload fehlgeschlagen (HTTP %d): %s' % (e.code, msg))
        if e.code in (401, 403): log('  Token abgelaufen oder ohne Schreibrecht (Contents: Read and write) fuer', GH_REPO)
    except Exception as e:
        log('WARNUNG: GitHub-Upload fehlgeschlagen:', repr(e)[:300])

def main():
    nodl = '--nodl' in sys.argv
    log('Hitzone-Update 3 - bitte Fenster offen lassen, bis unten "Fertig" steht.')
    sys.path.insert(0, LIB)
    if FRIENDS:
        package_friends(); return
    if '--hochladen' in sys.argv:
        github_upload(zip_path()); return
    ensure_deps()
    import hz_core
    global MODE
    MODS = mods_dir(); log('Mod-Ordner:', MODS)
    pt_basis()
    MODE = skin_mode(MODS)
    if '--nur-entpacken' in sys.argv:
        # PC (daten_hochladen.py): nur Panzerliste + Modelldateien entpacken, nichts bauen
        tanks = targets(MODS)
        log('Ziel-Panzer:', len(tanks))
        extract(tanks)
        step('Fertig (nur entpackt).'); return
    log('Grund-Skins:', ('ProTanki-Hitzone-Pack (' + std_dir(MODS) + ')') if MODE else 'keine gefunden (ProTanki-Pack fehlt)')
    if '--check' in sys.argv:
        move_duplicates(os.path.join(MODS, 'skinner', 'zz_hitzone_test.wotmod')); return
    step('Panzerliste lesen')
    tanks = targets(MODS)
    log('Ziel-Panzer (Stufe %d-XI ohne Grund-Skin):' % MIN_TIER, len(tanks),
        '(davon unter Stufe VIII: %d)' % sum(1 for t in tanks if t['lvl'] < HIGH_TIER))
    step('Modelldateien')
    man = extract(tanks)
    pick_folders(tanks)
    if not nodl:
        step('Heatmaps')
        download(tanks)
    step('Skins bauen')
    build_all(hz_core, tanks, man, MODS)
    fernsicht()
    changed = package(MODS)
    if not NO_FRIENDS and os.path.isdir(TPL):
        zp = zip_path()
        if CI or '--release-pruefen' in sys.argv:
            # Auf GitHub gibt es keine alte Zip: Inhalt mit dem neuesten Release vergleichen
            sig = content_sig(); old = release_sig()
            log('Inhalt:', sig[:12], '| neuestes Release:', (old or '-')[:12])
            pause = float(os.environ.get('HZ_RELEASE_PAUSE_TAGE') or 0)   # nur beim naechtlichen Lauf gesetzt
            alter = None
            try:
                import calendar
                alter = (time.time() - calendar.timegm(time.strptime(release_sig.zeit, '%Y-%m-%dT%H:%M:%SZ'))) / 86400.0
            except Exception: pass
            fehlt = getattr(build_all, 'fehlt', 0)
            if sig == old: log('Anno-Mods-Zip ist schon aktuell (gleicher Inhalt wie das neueste Release).')
            elif fehlt > 60:
                # Schutz: normal fehlen ~10-30 (keine WOTInspector-Daten). Viel mehr = Heatmaps/Spieldaten kamen
                # nicht an -> lieber KEIN Release als eins mit fehlenden Skins.
                log('ABBRUCH: %d Panzer ohne Heatmap/Modell - kein neues Release (Heatmaps oder Spieldaten unvollstaendig?).' % fehlt)
            elif old and pause and alter is not None and alter < pause:
                # nachts aendern sich meist nur ein paar Heatmaps: nicht jede Nacht 700 MB fuer alle, hoechstens alle paar Tage
                log('Nur aufgefrischte Heatmaps, neues Release fruehestens in %.1f Tagen (letztes ist %.1f Tage alt).' % (pause - alter, alter))
            else:
                github_upload.sig = sig
                package_friends()
                open(os.path.join(HERE, 'neues_release.txt'), 'w').write(sig + '\n')
        elif changed or not os.path.exists(zp) or os.path.getmtime(zp) < os.path.getmtime(MASTER) or not zip_current(zp):
            github_upload.sig = content_sig()   # damit der Bau auf GitHub denselben Inhalt nicht nochmal veroeffentlicht
            package_friends()
        else:
            log('Anno-Mods-Zip ist schon aktuell.')
    step('Fertig. Bericht in ' + LOG)

if __name__ == '__main__':
    try: main()
    except SystemExit as e:
        if e.code not in (None, 0): log('ABBRUCH:', e.code)
    except Exception:
        log(traceback.format_exc())
    if '--gui' not in sys.argv: input('\nFertig - Enter zum Schliessen')
