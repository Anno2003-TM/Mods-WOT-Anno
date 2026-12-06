# -*- coding: utf-8 -*-
"""Replay-Aufraeumer von Anno.

Sortiert die Replays im WoT-Ordner:
  replays\\Random\\<Panzer>\\...   gute Random-Gefechte
  replays\\Bollwerk\\, Vorstoss\\, Onslaught\\, Event\\ ...   alle anderen Modi (werden immer behalten)
  replays\\nicht_bewertbar\\       Replays ohne Ergebnis (z.B. vor Gefechtsende verlassen)
  replays\\aussortiert\\           schwache Random-Gefechte (NICHTS wird geloescht)

Jedes Replay bekommt einen lesbaren Namen:
  2026-11-30_2215_Random_Leopard 1_Prokhorovka_3120dmg_1800spot_Sieg.wotreplay

Aufruf:
  python replay_aufraeumer.py               Probelauf, danach Frage J/N
  python replay_aufraeumer.py --ja          ohne Frage ausfuehren
  python replay_aufraeumer.py --rueckgaengig   letzten Lauf rueckgaengig machen
Einstellungen: einstellungen.txt neben diesem Skript (wird beim ersten Start angelegt).
Laeuft mit Python 3 (PC) und Python 2.7 (im Spiel, ueber die Mod anno.replays).
"""
from __future__ import print_function
import csv
import datetime
import gettext
import io
import json
import os
import re
import struct
import sys
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
WOT = os.path.dirname(HERE)
REPLAYS = os.path.join(WOT, 'replays')
SETTINGS = os.path.join(HERE, 'einstellungen.txt')
UNDO = os.path.join(HERE, 'letzter_lauf.csv')
PLAN = os.path.join(HERE, 'probelauf.csv')
CACHE = os.path.join(HERE, 'cache.json')

DEFAULTS = [
    ('FAKTOR_SCHADEN', '1.25', 'Random behalten, wenn eigener Schaden >= Faktor x eigene HP'),
    ('FAKTOR_SPOTTING', '1.25', 'Random behalten, wenn Aufklaerungs- + Kettenschaden >= Faktor x eigene HP'),
    ('MIN_STUFE', '5', 'Random unter dieser Stufe wird immer aussortiert (ausser letzte Tage)'),
    ('NUR_AKTUELLE_VERSION', 'ja', 'Replays aelterer Spielversionen (nicht mehr abspielbar, alle Modi) nach replays\\alte_version\\<Modus> verschieben'),
    ('MODI_AUSSORTIEREN', 'Event, Frontlinie', 'Diese Modi immer aussortieren (Komma-Liste). Moeglich: Event, Frontlinie, Training, Generalgefecht, Onslaught, Bollwerk, Vorstoss, Weltkarte, Turnier, Clan, Gewertet'),
    ('TAGE_BEHALTEN', '7', 'Replays der letzten X Tage bleiben immer'),
    ('ACE_BEHALTEN', 'ja', 'Mastery Ace (Klasse M) immer behalten'),
    ('ORDEN_BEHALTEN', 'ja', 'Gefechte mit besonderen Orden (Kolobanov, Radley-Walters, Pool ...) immer behalten'),
    ('ABZEICHEN_BEHALTEN', 'ja', 'Gefechte, in denen eine Erfolgsmarkierung (1., 2. oder 3.) erreicht wurde, immer behalten'),
    ('STUFEN_ORDNER', 'Bollwerk, Vorstoss', 'Diese Modi bekommen Unterordner pro Stufe (Stufe VI, VIII, X ...)'),
    ('PANZER_ORDNER', 'ja', 'Bei Random Unterordner pro Panzer anlegen'),
    ('UMBENENNEN', 'ja', 'Replays lesbar umbenennen'),
]

# constants.ARENA_BONUS_TYPE (Client 2.4.2.0)
MODES = {
    1: 'Random', 46: 'Random', 24: 'Generalgefecht',
    20: 'Bollwerk', 21: 'Vorstoss',
    43: 'Onslaught', 49: 'Onslaught-Light', 47: 'Turnier', 48: 'Training',
    22: 'Gewertet', 27: 'Frontlinie', 28: 'Training',
    2: 'Training', 25: 'Training', 38: 'Training',
    5: 'Clan', 7: 'Clan', 13: 'Weltkarte',
    4: 'Turnier', 14: 'Turnier', 15: 'Turnier', 31: 'Turnier',
    9: 'Event', 26: 'Event', 33: 'Event', 29: 'Event', 30: 'Event', 32: 'Event',
    36: 'Event', 37: 'Event', 44: 'Event', 18: 'Event', 19: 'Event',
    100: 'Event', 104: 'Event',
}
RANDOM_TYPES = (1, 46)

# dossiers2 records: EPIC_MEDAL_SET (besondere Orden) und weitere
EPIC_MEDALS = {49, 73, 74, 110, 54, 75, 76, 53, 77, 78, 51, 106, 107, 50, 52, 55, 56, 145, 298, 148, 146, 300}
REC_MARK_OF_MASTERY = 79
REC_MARKS_ON_GUN = 295

LOG_LINES = []

try:
    _text = unicode  # noqa: F821  (Python 2)
except NameError:
    _text = str


def _u(s):
    if isinstance(s, _text):
        return s
    if isinstance(s, bytes):
        return s.decode('utf-8', 'replace')
    return _text(s)


def _mkdirs(d):
    if not os.path.isdir(d):
        os.makedirs(d)


def log(*a):
    s = u' '.join(_u(x) for x in a)
    LOG_LINES.append(s)
    try:
        print(s)
    except UnicodeEncodeError:
        print(s.encode('ascii', 'replace').decode('ascii'))


# ---------------------------------------------------------------- Einstellungen
def load_settings():
    if not os.path.isfile(SETTINGS):
        _mkdirs(os.path.dirname(SETTINGS))
        with io.open(SETTINGS, 'w', encoding='utf-8') as f:
            f.write(u'# Einstellungen Replay-Aufraeumer. Zahlen mit Punkt oder Komma, ja/nein.\n\n')
            for k, v, help_ in DEFAULTS:
                f.write(u'# %s\n%s = %s\n\n' % (help_, k, v))
    cfg = dict((k, v) for k, v, _ in DEFAULTS)
    with io.open(SETTINGS, encoding='utf-8', errors='replace') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            k, v = line.split('=', 1)
            cfg[k.strip().upper()] = v.strip()
    seen = set()
    with io.open(SETTINGS, encoding='utf-8', errors='replace') as f:
        for line in f:
            if '=' in line and not line.strip().startswith('#'):
                seen.add(line.split('=', 1)[0].strip().upper())
    if cfg.get('MODI_AUSSORTIEREN', '').replace(' ', '').lower() == 'event,frontlinie,training':
        # alter Standard (Training wird inzwischen behalten)
        cfg['MODI_AUSSORTIEREN'] = 'Event, Frontlinie'
        with io.open(SETTINGS, encoding='utf-8', errors='replace') as f:
            txt = f.read()
        txt = re.sub(r'(?im)^(\s*MODI_AUSSORTIEREN\s*=).*$', r'\1 Event, Frontlinie', txt)
        with io.open(SETTINGS, 'w', encoding='utf-8') as f:
            f.write(txt)
    missing = [(k, v, h) for k, v, h in DEFAULTS if k not in seen]
    if missing:
        with io.open(SETTINGS, 'a', encoding='utf-8') as f:
            for k, v, help_ in missing:
                f.write(u'\n# %s\n%s = %s\n' % (help_, k, v))

    def num(k):
        try:
            return float(cfg[k].replace(',', '.'))
        except ValueError:
            return float(dict((a, b) for a, b, _ in DEFAULTS)[k])

    def yes(k):
        return cfg[k].strip().lower() in ('ja', 'j', 'yes', 'y', '1', 'true')
    return {
        'dmg': num('FAKTOR_SCHADEN'), 'spot': num('FAKTOR_SPOTTING'),
        'tier': int(num('MIN_STUFE')), 'days': num('TAGE_BEHALTEN'),
        'ace': yes('ACE_BEHALTEN'), 'medals': yes('ORDEN_BEHALTEN'), 'marks': yes('ABZEICHEN_BEHALTEN'),
        'tankdirs': yes('PANZER_ORDNER'), 'rename': yes('UMBENENNEN'),
        'onlycur': yes('NUR_AKTUELLE_VERSION'), 'curver': game_version(),
        'tiermodes': set(m.strip().lower() for m in cfg['STUFEN_ORDNER'].split(',') if m.strip()),
        'dropmodes': set(m.strip().lower() for m in cfg['MODI_AUSSORTIEREN'].split(',') if m.strip()),
    }


VER_RE = re.compile(r'v\.?\s*(\d+(?:\.\d+)+)')


def parse_ver(s):
    m = VER_RE.search(u'%s' % (s or ''))
    return m.group(1) if m else ''


def game_version():
    try:
        with io.open(os.path.join(WOT, 'version.xml'), encoding='utf-8', errors='replace') as f:
            return parse_ver(f.read())
    except Exception:
        return ''


# ---------------------------------------------------------------- Panzerdaten (Stufe, Name)
NATIONS = ['ussr', 'germany', 'usa', 'china', 'france', 'uk', 'japan', 'czech', 'sweden', 'poland', 'italy']


def load_vehicles():
    """{'germany:G89_Leopard1': (stufe, 'Leopard 1')} aus scripts.pkg + Uebersetzungen."""
    out = {}
    pkg = os.path.join(WOT, 'res', 'packages', 'scripts.pkg')
    lib = os.path.join(WOT, 'hitzone_update', 'lib')
    for d in (HERE, lib):   # packed_xml.py liegt bei Freunden neben diesem Skript
        if d not in sys.path:
            sys.path.append(d)
    try:
        import packed_xml
    except ImportError:
        packed_xml = None
    if not os.path.isfile(pkg) or packed_xml is None:
        log('Hinweis: scripts.pkg oder packed_xml fehlt, Stufen werden aus dem Replay geschaetzt.')
        return out
    z = zipfile.ZipFile(pkg)
    for nat in NATIONS:
        try:
            root = packed_xml.parse(z.read('scripts/item_defs/vehicles/%s/list.xml' % nat))
        except Exception:
            continue
        tr = None
        mo = os.path.join(WOT, 'res', 'text', 'lc_messages', '%s_vehicles.mo' % nat)
        if os.path.isfile(mo):
            try:
                with open(mo, 'rb') as f:
                    tr = gettext.GNUTranslations(f)
            except Exception:
                tr = None
        for v in root.children:
            try:
                lvl = int(str(v.text('level')).strip())
            except Exception:
                continue
            name = v.name
            for key in ('shortUserString', 'userString'):
                s = v.text(key)
                if s and tr is not None:
                    s = str(s).strip()
                    k = s.split(':', 1)[1] if ':' in s else s
                    t = tr.gettext(k)
                    if t and t != k:
                        name = t
                        break
            out['%s:%s' % (nat, v.name)] = (lvl, name)
    log('Panzerdaten geladen:', len(out))
    return out


# ---------------------------------------------------------------- Replay lesen
def read_replay(path):
    with open(path, 'rb') as f:
        head = f.read(8)
        if len(head) < 8:
            return None
        magic, count = struct.unpack('<II', head)
        if magic != 0x11343212 or count < 1 or count > 5:
            return None
        blocks = []
        for _ in range(count):
            n = struct.unpack('<I', f.read(4))[0]
            if n > 50 * 1024 * 1024:
                break
            blocks.append(f.read(n))
    meta = json.loads(blocks[0].decode('utf-8', 'replace'))
    results = None
    if len(blocks) > 1:
        try:
            results = json.loads(blocks[1].decode('utf-8', 'replace'))
        except ValueError:
            results = None
    return meta, results


def _personal(results, meta):
    """Persoenliche Ergebnisse des eigenen Panzers (dict) und common."""
    br = results[0] if isinstance(results, list) and results else results
    if not isinstance(br, dict):
        return None, None, None
    common = br.get('common') or {}
    pers = br.get('personal') or {}
    veh = None
    for k, v in pers.items():
        if k != 'avatar' and isinstance(v, dict) and 'damageDealt' in v:
            veh = v
            break
    return br, common, veh


def _max_health(br, veh, meta):
    for src in (veh,):
        if src and src.get('maxHealth'):
            return int(src['maxHealth'])
    try:
        pid = int(meta.get('playerID', 0))
        for lst in (br.get('vehicles') or {}).values():
            for e in (lst if isinstance(lst, list) else [lst]):
                if isinstance(e, dict) and int(e.get('accountDBID', -1)) == pid and e.get('maxHealth'):
                    return int(e['maxHealth'])
    except Exception:
        pass
    return 0


def analyse(path, vehicles):
    r = read_replay(path)
    if r is None:
        return None
    meta, results = r
    info = {'path': path}
    # Datum
    dt = None
    try:
        dt = datetime.datetime.strptime(meta.get('dateTime', ''), '%d.%m.%Y %H:%M:%S')
    except ValueError:
        pass
    if dt is None:
        dt = datetime.datetime.fromtimestamp(os.path.getmtime(path))
    info['dt'] = dt
    pv = str(meta.get('playerVehicle', ''))
    nat, _, tank = pv.partition('-')
    lvl, tname = vehicles.get('%s:%s' % (nat, tank), (0, tank or 'Unbekannt'))
    info['tier'] = lvl
    info['tank'] = tname
    info['map'] = meta.get('mapDisplayName') or meta.get('mapName') or 'Karte'
    info['ver'] = parse_ver(meta.get('clientVersionFromXml')) or str(meta.get('clientVersionFromExe', '')).replace(', ', '.')
    info['exe'] = str(meta.get('clientVersionFromExe', '')).replace(', ', '.').strip()
    bt = meta.get('battleType')
    br, common, veh = (None, None, None)
    if results is not None:
        br, common, veh = _personal(results, meta)
        if common and common.get('bonusType') is not None:
            bt = common.get('bonusType')
    try:
        bt = int(bt)
    except (TypeError, ValueError):
        bt = 0
    info['bonus'] = bt
    info['mode'] = MODES.get(bt, 'Event')  # unbekannte Typen (z.B. 101-109) sind Event-Modi
    info['rated'] = veh is not None
    if veh is not None:
        info['dmg'] = int(veh.get('damageDealt', 0) or 0)
        info['spot'] = int(veh.get('damageAssistedRadio', 0) or 0) + int(veh.get('damageAssistedTrack', 0) or 0)
        info['hp'] = _max_health(br, veh, meta)
        team = veh.get('team')
        win = common.get('winnerTeam') if common else None
        info['result'] = 'Unentschieden' if win == 0 else ('Sieg' if win is not None and win == team else 'Niederlage')
        achv = set(int(a) for a in (veh.get('achievements') or []) if isinstance(a, (int, float)))
        popups = veh.get('dossierPopUps') or []
        pop_ids = set()
        markval = 0
        for p in popups:
            try:
                pop_ids.add(int(p[0]))
                if int(p[0]) == REC_MARKS_ON_GUN:
                    markval = max(markval, int(p[1]))
            except Exception:
                pass
        info['markval'] = markval
        info['ace'] = int(veh.get('markOfMastery', 0) or 0) == 4
        info['medal'] = bool((achv | pop_ids) & EPIC_MEDALS)
        info['mark'] = REC_MARKS_ON_GUN in pop_ids
    return info


# ---------------------------------------------------------------- Entscheidung + Name
ROMAN = {1: 'I', 2: 'II', 3: 'III', 4: 'IV', 5: 'V', 6: 'VI', 7: 'VII', 8: 'VIII', 9: 'IX', 10: 'X', 11: 'XI'}
BAD = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def clean(s):
    s = BAD.sub(u'', _u(s)).strip().rstrip(u'.')
    return re.sub(u'\\s+', u' ', s) or u'x'


def playable(info, cfg):
    """Abspielbar = gleiche Programmversion (clientVersionFromExe) wie das aktuelle Spiel.
    Hotfixes, die nur Daten aendern (z.B. 2.4.0.2 mit Programm 2.4.0.0), bleiben damit abspielbar."""
    cur_exe = cfg.get('curexe')
    if cur_exe and info.get('exe'):
        return info['exe'] == cur_exe
    if cfg.get('curver'):
        return info.get('ver') == cfg['curver']
    return True


def decide(info, cfg, now):
    """-> (Zielordner relativ zu replays, Grund)"""
    if info is None:
        return 'nicht_bewertbar', 'nicht lesbar'
    if cfg['onlycur'] and not playable(info, cfg):   # gilt fuer alle Modi (alte Replays kann man nicht abspielen)
        sub, why = decide(info, dict(cfg, onlycur=False), now)
        if sub.startswith('alte_version'):
            return sub, why
        return os.path.join('alte_version', sub), 'alte Version %s (Programm %s)' % (info.get('ver') or '?', info.get('exe') or '?')
    recent = (now - info['dt']).total_seconds() < cfg['days'] * 86400
    mode = info['mode']
    if info['bonus'] not in RANDOM_TYPES:
        if mode.lower() in cfg['dropmodes']:
            return 'aussortiert', 'Modus %s wird aussortiert' % mode
        if mode.startswith('Onslaught'):
            return os.path.join('Onslaught', 'Light' if mode.endswith('Light') else 'Normal'), 'Modus %s' % mode
        if mode.lower() in cfg['tiermodes'] and info.get('tier'):
            return os.path.join(mode, 'Stufe %s' % ROMAN.get(info['tier'], info['tier'])), 'Modus %s' % mode
        return mode, 'Modus %s' % mode
    tankdir = os.path.join('Random', clean(info['tank'])) if cfg['tankdirs'] else 'Random'
    if not info['rated']:
        return (tankdir if recent else 'nicht_bewertbar'), 'ohne Ergebnis'
    if info.get('markval') == 3:
        return '3 Erfolgsmarkierungen', '3. Erfolgsmarkierung erreicht'
    if recent:
        return tankdir, 'letzte %g Tage' % cfg['days']
    if cfg['marks'] and info.get('mark'):
        return tankdir, 'Erfolgsmarkierung erreicht'
    if cfg['ace'] and info.get('ace'):
        return tankdir, 'Ace'
    if cfg['medals'] and info.get('medal'):
        return tankdir, 'Orden'
    if info['tier'] and info['tier'] < cfg['tier']:
        return 'aussortiert', 'Stufe %d' % info['tier']
    hp = info.get('hp') or 0
    if hp <= 0:
        return 'nicht_bewertbar', 'HP unbekannt'
    if info['dmg'] >= cfg['dmg'] * hp:
        return tankdir, 'Schaden %d >= %d' % (info['dmg'], cfg['dmg'] * hp)
    if info['spot'] >= cfg['spot'] * hp:
        return tankdir, 'Spotting %d >= %d' % (info['spot'], cfg['spot'] * hp)
    return 'aussortiert', 'schwach (%d dmg, %d spot, %d HP)' % (info['dmg'], info['spot'], hp)


def new_name(info, cfg, old):
    if info is None or not cfg['rename']:
        return os.path.basename(old)
    parts = [info['dt'].strftime('%Y-%m-%d_%H%M'), info['mode'], clean(info['tank']), clean(info['map'])]
    if info['rated']:
        parts += ['%ddmg' % info['dmg'], '%dspot' % info['spot'], info['result']]
        if info.get('ace'):
            parts.append('Ace')
        if info.get('mark'):
            parts.append('%s.Erfolgsmarkierung' % info['markval'] if info.get('markval') else 'Erfolgsmarkierung')
    else:
        parts.append('ohne_Ergebnis')
    return '_'.join(parts) + '.wotreplay'


# ---------------------------------------------------------------- Lauf
def find_replays():
    out = []
    for root, dirs, files in os.walk(REPLAYS):
        for fn in files:
            if fn.lower().endswith('.wotreplay') and not fn.lower().startswith('temp'):
                out.append(os.path.join(root, fn))
    return out


def load_cache():
    try:
        with io.open(CACHE, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


def to_cache(info):
    if info is None:
        return None
    d = dict(info)
    d['dt'] = info['dt'].strftime('%Y-%m-%d %H:%M:%S')
    d.pop('path', None)
    return d


def from_cache(d, path):
    if d is None:
        return None
    d = dict(d)
    d['dt'] = datetime.datetime.strptime(d['dt'], '%Y-%m-%d %H:%M:%S')
    d['path'] = path
    return d


def _same(a, b):
    """Gleicher Pfad? (Gross/klein egal, Umlaute/Akzente in jeder Unicode-Schreibweise)"""
    try:
        import unicodedata
        nf = lambda s: unicodedata.normalize('NFC', s)
    except ImportError:   # WoT-Python hat das Modul evtl. nicht
        nf = lambda s: s
    n = lambda x: nf(_u(os.path.normcase(os.path.abspath(x))))
    return n(a) == n(b)


def plan(cfg, vehicles=None):
    if vehicles is None:
        vehicles = load_vehicles()
    cache = load_cache()
    newcache = {}
    now = datetime.datetime.now()
    files = find_replays()
    log('Replays gefunden:', len(files))
    moves = []
    taken = set(os.path.normcase(p) for p in files)
    stats = {}
    t0 = time.time()
    infos = []
    for i, p in enumerate(files):
        if i and i % 1000 == 0:
            log('  ... %d / %d gelesen (%.0f s)' % (i, len(files), time.time() - t0))
        st = os.stat(p)
        key = '%s|%d|%d' % (os.path.basename(p), st.st_size, int(st.st_mtime))
        if key in cache and (cache[key] is None or 'exe' in cache[key]) and \
                (cache[key] is None or not cache[key].get('rated') or 'markval' in cache[key]):
            info = from_cache(cache[key], p)
        else:
            try:
                info = analyse(p, vehicles)
            except Exception as e:
                log('  nicht lesbar:', os.path.basename(p), '-', e)
                info = None
        infos.append((p, st, info))
    # aktuelle Programmversion = die des neuesten Replays mit der aktuellen Spielversion
    best = None
    for p, st, info in infos:
        if info and info.get('exe') and info.get('ver') == cfg.get('curver'):
            if best is None or info['dt'] > best['dt']:
                best = info
    if not cfg.get('curexe'):
        cfg['curexe'] = read_progver() or (best['exe'] if best else '')
    if cfg['onlycur']:
        log('Programmversion fuer Replays: %s' % (cfg['curexe'] or 'unbekannt (vergleiche Spielversion)'))
    for p, st, info in infos:
        target_dir, why = decide(info, cfg, now)
        name = new_name(info, cfg, p)
        dst = os.path.join(REPLAYS, target_dir, name)
        newkey = '%s|%d|%d' % (name, st.st_size, int(st.st_mtime))
        newcache[newkey] = to_cache(info)
        stats.setdefault(target_dir.split(os.sep)[0], [0, 0])
        stats[target_dir.split(os.sep)[0]][0] += 1
        stats[target_dir.split(os.sep)[0]][1] += st.st_size
        if _same(dst, p):
            continue
        m = re.match(r'(?s)^(.*)_\d+(\.wotreplay)$', p)
        if m and _same(dst, m.group(1) + m.group(2)):
            continue   # hat schon den richtigen Namen mit _2/_3 (gleiche Minute, mehrere Replays)
        base, ext = os.path.splitext(dst)
        n = 2
        while os.path.normcase(dst) in taken:
            dst = '%s_%d%s' % (base, n, ext)
            n += 1
        taken.discard(os.path.normcase(p))
        taken.add(os.path.normcase(dst))
        moves.append((p, dst, why))
    return moves, stats, newcache


PROGVER = os.path.join(HERE, 'programmversion.txt')


def read_progver():
    """Von der Mod geschrieben: '<Spielversion>;<Programmversion>'. Gilt nur, wenn die Spielversion passt."""
    try:
        with io.open(PROGVER, encoding='utf-8') as f:
            ver, exe = f.read().strip().split(';', 1)
        if ver == game_version():
            return exe.strip()
    except Exception:
        pass
    return ''


def write_undo(done):
    if os.path.isfile(UNDO):
        # vorherigen Lauf aufheben, damit auch der noch rueckgaengig gemacht werden kann
        os.rename(UNDO, os.path.join(HERE, 'lauf_%s.csv' % time.strftime('%Y%m%d_%H%M%S',
                                                                          time.localtime(os.path.getmtime(UNDO)))))
    with io.open(UNDO, 'w', encoding='utf-8') as f:
        for a, b in done:
            f.write(u'%s\t%s\n' % (_u(a), _u(b)))


def write_cache(newcache):
    with io.open(CACHE, 'w', encoding='utf-8') as f:
        f.write(_u(json.dumps(newcache)))


def full_sort(vehicles=None, curexe=''):
    """Fuer die Mod beim Spielstart: kompletten replays-Ordner pruefen und einsortieren (ohne Rueckfrage)."""
    if not os.path.isdir(REPLAYS):
        return 0
    cfg = load_settings()
    cfg['curexe'] = curexe
    moves, stats, newcache = plan(cfg, vehicles)
    done = []
    for a, b, why in moves:
        try:
            _mkdirs(os.path.dirname(b))
            os.rename(a, b)
            done.append((a, b))
        except Exception as e:
            log('  FEHLER', os.path.basename(a), '-', e)
    if done:
        write_undo(done)
    write_cache(newcache)
    remove_empty_dirs()
    log('Spielstart-Pruefung: %d Replays einsortiert' % len(done))
    return len(done)


def mb(n):
    return '%.1f GB' % (n / 1024.0 ** 3) if n > 1024 ** 3 else '%.0f MB' % (n / 1024.0 ** 2)


def run(args):
    cfg = load_settings()
    if not os.path.isdir(REPLAYS):
        log('Kein replays-Ordner gefunden:', REPLAYS)
        return 1
    log('Einstellungen: Schaden >= %gx HP oder Spotting >= %gx HP, ab Stufe %d, letzte %g Tage bleiben.'
        % (cfg['dmg'], cfg['spot'], cfg['tier'], cfg['days']))
    if cfg['onlycur']:
        log('Spielversion: %s (aeltere Replays -> alte_version\\)' % (cfg['curver'] or 'unbekannt, Regel aus'))
    moves, stats, newcache = plan(cfg)
    log('')
    log('Ergebnis (Ordner: Anzahl, Groesse):')
    for k in sorted(stats, key=lambda x: (x == 'aussortiert', x)):
        log('  %-16s %6d  %s' % (k, stats[k][0], mb(stats[k][1])))
    with io.open(PLAN, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(['von', 'nach', 'grund'])
        for a, b, why in moves:
            w.writerow([os.path.relpath(a, REPLAYS), os.path.relpath(b, REPLAYS), why])
    log('')
    log('%d Replays wuerden verschoben/umbenannt. Liste: %s' % (len(moves), PLAN))
    if not moves:
        return 0
    if '--ja' not in args:
        try:
            ask = globals().get('raw_input') or input
            ans = ask('Jetzt wirklich verschieben? (J/N): ').strip().lower()
        except EOFError:
            ans = ''
        if ans not in ('j', 'ja', 'y'):
            log('Nichts verschoben.')
            return 0
    done = []
    for a, b, why in moves:
        try:
            _mkdirs(os.path.dirname(b))
            os.rename(a, b)
            done.append((a, b))
        except OSError as e:
            log('  FEHLER', os.path.basename(a), '-', e)
    write_undo(done)
    write_cache(newcache)
    remove_empty_dirs()
    log('%d Replays verschoben. Rueckgaengig: replay_aufraeumer.py --rueckgaengig' % len(done))
    return 0


def remove_empty_dirs():
    for root, dirs, files in os.walk(REPLAYS, topdown=False):
        if root != REPLAYS and not os.listdir(root):
            try:
                os.rmdir(root)
            except OSError:
                pass


def undo():
    if not os.path.isfile(UNDO):
        log('Kein letzter Lauf gespeichert.')
        return 1
    rows = []
    with io.open(UNDO, encoding='utf-8-sig') as f:
        for line in f:
            line = line.rstrip('\r\n')
            if '\t' in line:
                rows.append(line.split('\t', 1))
            elif line:
                rows.extend(csv.reader([line], delimiter=';'))
    n = 0
    for a, b in reversed(rows):
        if os.path.isfile(b) and not os.path.exists(a):
            _mkdirs(os.path.dirname(a))
            os.rename(b, a)
            n += 1
    os.rename(UNDO, UNDO + '.erledigt')
    remove_empty_dirs()
    log('%d Replays zurueck an den alten Platz.' % n)
    return 0


def auto_sort(vehicles=None, max_files=200, wait_no_result=1800):
    """Fuer die Mod im Spiel: neue Replays direkt im replays-Ordner einsortieren.
    Replays ohne Ergebnis werden erst nach wait_no_result Sekunden (30 min) angefasst: Wer frueh
    in die Garage geht, bekommt das Ergebnis erst nach Gefechtsende (bis zu 15 min) nachgetragen.
    Gibt die Anzahl zurueck."""
    if not os.path.isdir(REPLAYS):
        return 0
    cfg = load_settings()
    cfg['onlycur'] = False   # neue Replays sind immer von der aktuellen Version
    if vehicles is None:
        vehicles = {}
    now = datetime.datetime.now()
    names = [n for n in os.listdir(REPLAYS)
             if n.lower().endswith('.wotreplay') and not n.lower().startswith('temp')]
    moved = 0
    for n in sorted(names)[:max_files]:
        p = os.path.join(REPLAYS, n)
        try:
            if not os.path.isfile(p) or time.time() - os.path.getmtime(p) < 20:
                continue
            info = analyse(p, vehicles)
            if info is not None and not info['rated'] and time.time() - os.path.getmtime(p) < wait_no_result:
                continue
            target_dir, why = decide(info, cfg, now)
            dst = os.path.join(REPLAYS, target_dir, new_name(info, cfg, p))
            base, ext = os.path.splitext(dst)
            k = 2
            while os.path.exists(dst):
                dst = u'%s_%d%s' % (base, k, ext)
                k += 1
            _mkdirs(os.path.dirname(dst))
            os.rename(p, dst)
            moved += 1
            try:
                with io.open(os.path.join(HERE, 'automatisch.txt'), 'a', encoding='utf-8') as f:
                    f.write(u'%s;%s;%s;%s\n' % (now.strftime('%Y-%m-%d %H:%M'), _u(p), _u(dst), _u(why)))
            except Exception:
                pass
        except Exception:
            continue   # z.B. Datei noch offen -> naechstes Mal
    return moved


def main():
    args = sys.argv[1:]
    if '--rueckgaengig' in args:
        rc = undo()
    else:
        rc = run(args)
    try:
        with io.open(os.path.join(HERE, 'log.txt'), 'w', encoding='utf-8') as f:
            f.write(u'\n'.join(u'%s' % l for l in LOG_LINES))
    except Exception:
        pass
    return rc


if __name__ == '__main__':
    sys.exit(main())
