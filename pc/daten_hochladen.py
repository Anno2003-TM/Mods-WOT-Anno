# -*- coding: utf-8 -*-
"""Anno Automatik (PC-Teil): laedt nach einem WoT-Patch oder einem neuen ProTanki-Pack die noetigen
Spieldaten ins private GitHub-Lager. Gebaut wird dann auf GitHub (Actions im Repo Mods-WOT-Anno).
Rechnet keine Skins, entpackt nur geaenderte Modelldateien und laedt nur geaenderte Pakete hoch.

Liegt im Ordner hitzone_update neben update.py (braucht dessen Panzerliste und Entpacker).
Aufruf:  pythonw daten_hochladen.py --auto     Windows-Aufgabe (still, Meldung unten rechts nur bei Neuem/Fehler)
         python daten_hochladen.py             von Hand (Ausgabe im Fenster)
         python daten_hochladen.py --immer     alles pruefen und hochladen, auch wenn sich nichts geaendert hat
Token: github_token.txt (Contents: Read and write fuer Mods-WOT-Anno UND Mods-WOT-Anno-Daten).
"""
import os, sys, re, json, time, glob, shutil, zipfile, hashlib, subprocess, traceback
import urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
WOT = os.path.dirname(HERE)
AUTO = '--auto' in sys.argv
IMMER = '--immer' in sys.argv
DATEN_REPO = 'Anno2003-TM/Mods-WOT-Anno-Daten'
BAU_REPO = 'Anno2003-TM/Mods-WOT-Anno'
TOKEN_F = os.path.join(HERE, 'github_token.txt')
STATE_F = os.path.join(HERE, 'daten_stand.json')
LOG_F = os.path.join(HERE, 'automatik_log.txt')
LOCK_F = os.path.join(HERE, 'automatik.lock')
EXTRACT = os.path.join(WOT, 'hitzone_work', 'extract')
UPL = os.path.join(WOT, 'hitzone_work', 'upload')
PT_DIR = os.path.join(WOT, 'mod_patch', 'protanki')
PT_ZIP = os.path.join(PT_DIR, 'Hit_Zones_By_ProTanki.zip')
PT_URL = 'https://hjundaj.com/files/skins/HitZonesByProTanki/Hit_Zones_By_ProTanki.zip'
PT_SEITE = 'https://hjundaj.com/hit-zones-zoom-effect-protanki/'
PT_ALLE_STUNDEN = 20      # so oft (hoechstens) auf hjundaj.com nach einem neuen ProTanki-Pack schauen
RUHE_MIN = 10             # Spielpakete muessen so lange unveraendert sein (sonst laeuft der Patch noch)
NO_WIN = 0x08000000       # CREATE_NO_WINDOW

_log = []
def log(*a):
    s = time.strftime('%d.%m. %H:%M:%S ') + ' '.join(str(x) for x in a)
    _log.append(s)
    if not AUTO:
        print(s, flush=True)
    try:
        with open(LOG_F, 'a', encoding='utf-8') as f: f.write(s + '\n')
    except OSError: pass


def log_kuerzen():
    try:
        z = open(LOG_F, encoding='utf-8').read().splitlines()
        if len(z) > 3000: open(LOG_F, 'w', encoding='utf-8').write('\n'.join(z[-2000:]) + '\n')
    except OSError: pass


def melden(titel, text, fehler=False):
    """Kleine Windows-Meldung unten rechts (Sprechblase), ohne Konsolenfenster."""
    if os.name != 'nt': return
    ps = ("Add-Type -AssemblyName System.Windows.Forms; $n = New-Object System.Windows.Forms.NotifyIcon; "
          "$n.Icon = [System.Drawing.SystemIcons]::%s; $n.Visible = $true; "
          "$n.ShowBalloonTip(10000, '%s', '%s', '%s'); Start-Sleep -Seconds 12; $n.Dispose()"
          % ('Warning' if fehler else 'Information', titel.replace("'", "''"), text.replace("'", "''")[:250],
             'Warning' if fehler else 'Info'))
    try:
        subprocess.Popen(['powershell', '-NoProfile', '-WindowStyle', 'Hidden', '-Command', ps], creationflags=NO_WIN)
    except Exception: pass


def lade_state():
    try: return json.load(open(STATE_F, encoding='utf-8'))
    except Exception: return {}


def speichere_state(st):
    tmp = STATE_F + '.tmp'
    json.dump(st, open(tmp, 'w', encoding='utf-8'), indent=1, sort_keys=True)
    os.replace(tmp, STATE_F)


def wot_version():
    txt = open(os.path.join(WOT, 'paths.xml'), encoding='utf-8', errors='replace').read()
    m = re.search(r'<Path[^>]*\*\.wotmod[^>]*>\s*\./mods/([^<\s]+)\s*</Path>', txt) or re.search(r'>\s*\./mods/([^<\s]+)\s*<', txt)
    if not m: raise SystemExit('Mod-Ordner nicht in paths.xml gefunden.')
    return m.group(1)


def pakete():
    pk = []
    for pat in ('scripts.pkg', 'vehicles_level_*.pkg', 'shared_content-part*.pkg', 'shared_content_sandbox-part*.pkg'):
        pk += sorted(f for f in glob.glob(os.path.join(WOT, 'res', 'packages', pat)) if '_hd' not in os.path.basename(f))
    return {os.path.basename(f): [os.path.getsize(f), int(os.path.getmtime(f))] for f in pk}


# ---------------- GitHub ----------------
def tokens():
    """Alle Tokens aus github_token.txt (eine Zeile je Token; der zuletzt funktionierende zuerst)."""
    if not os.path.exists(TOKEN_F): raise SystemExit('github_token.txt fehlt neben daten_hochladen.py.')
    t = [z.strip() for z in open(TOKEN_F, encoding='utf-8-sig').read().split() if z.strip()]
    if not t: raise SystemExit('github_token.txt ist leer.')
    if _gut[0] in t: t.remove(_gut[0]); t.insert(0, _gut[0])
    return t
_gut = [None]


def gh(method, url, data=None, raw=None, ctype=None, ok404=False):
    liste = tokens()
    for i, tok in enumerate(liste):
        h = {'Authorization': 'Bearer ' + tok, 'Accept': 'application/vnd.github+json',
             'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'anno-automatik'}
        body = None
        if data is not None: body = json.dumps(data).encode(); h['Content-Type'] = 'application/json'
        if raw is not None: body = raw; h['Content-Type'] = ctype or 'application/octet-stream'
        if raw is not None and hasattr(raw, 'read'):
            h['Content-Length'] = str(raw.size); raw.f.seek(0); raw.n = 0
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=h, method=method), timeout=7200) as r:
                t = r.read()
                _gut[0] = tok
                return json.loads(t) if t else None
        except urllib.error.HTTPError as e:
            if ok404 and e.code == 404 and (i == len(liste) - 1 or _gut[0] == tok): return None
            msg = e.read()[:300].decode('utf-8', 'replace')
            if e.code in (401, 403, 404):
                if i < len(liste) - 1: continue        # naechsten Token aus der Datei probieren
                raise SystemExit('GitHub verweigert %s %s (HTTP %d): %s\nDarf der Token in github_token.txt '
                                 '"Contents: Read and write" fuer Mods-WOT-Anno und Mods-WOT-Anno-Daten?' % (method, url.split('?')[0], e.code, msg))
            raise


class Datei:
    """Datei-Upload mit Fortschritt in der Konsole."""
    def __init__(self, p):
        self.f = open(p, 'rb'); self.size = os.path.getsize(p); self.n = 0; self.last = -1
    def read(self, k=-1):
        b = self.f.read(k); self.n += len(b)
        pr = int(20 * self.n / max(1, self.size))
        if pr != self.last and not AUTO:
            self.last = pr; print('    %d/%d MB' % (self.n >> 20, self.size >> 20), flush=True)
        return b
    def close(self): self.f.close()


def release():
    api = 'https://api.github.com/repos/' + DATEN_REPO
    rel = gh('GET', api + '/releases/tags/daten', ok404=True)
    if rel is None:
        # leeres Repo (ohne README) kann keine Releases -> erst eine Datei anlegen
        try: leer = not gh('GET', api + '/commits?per_page=1', ok404=True)
        except urllib.error.HTTPError as e: leer = e.code == 409   # 409 = Repo ist leer
        if leer:
            import base64
            gh('PUT', api + '/contents/README.md', {'message': 'Lager fuer Spieldaten', 'content': base64.b64encode(
                'Privates Lager: Spieldaten fuer den Anno-Mods-Bau (Release "daten"). Wird von daten_hochladen.py gepflegt.\n'.encode()).decode()})
        rel = gh('POST', api + '/releases', {'tag_name': 'daten', 'name': 'Spieldaten fuer den Hitzone-Bau',
                                             'body': 'Wird von daten_hochladen.py auf Tobis PC gepflegt. Nicht von Hand aendern.'})
    return rel


def hochladen(rel, name, pfad):
    api = 'https://api.github.com/repos/' + DATEN_REPO
    for a in gh('GET', api + '/releases/%d/assets?per_page=100' % rel['id']) or []:
        if a['name'] == name: gh('DELETE', api + '/releases/assets/%d' % a['id'])
    up = rel['upload_url'].split('{')[0] + '?name=' + name
    f = Datei(pfad)
    try:
        for versuch in range(3):
            try:
                f.f.seek(0); f.n = 0
                gh('POST', up, raw=f, ctype='application/zip' if name.endswith('.zip') else 'application/json'); return
            except (urllib.error.URLError, OSError) as e:
                if versuch == 2: raise
                log('  Upload-Fehler, neuer Versuch:', repr(e)[:120]); time.sleep(20)
    finally:
        f.close()


# ---------------- ProTanki ----------------
def md5_datei(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def protanki(st):
    """Neueste ProTanki-Zip nach mod_patch\\protanki holen: aus Downloads oder (hoechstens alle 20 h) von hjundaj.com."""
    os.makedirs(PT_DIR, exist_ok=True)
    dl = sorted(glob.glob(os.path.join(os.path.expanduser('~'), 'Downloads', 'Hit_Zones_By_ProTanki*.zip')), key=os.path.getmtime)
    if dl:
        q = dl[-1]
        if not os.path.exists(PT_ZIP) or os.path.getmtime(q) > os.path.getmtime(PT_ZIP) + 1 or os.path.getsize(q) != os.path.getsize(PT_ZIP):
            if not os.path.exists(PT_ZIP) or md5_datei(q) != md5_datei(PT_ZIP):
                shutil.copy2(q, PT_ZIP); log('ProTanki-Pack aus Downloads uebernommen:', os.path.basename(q))
    if time.time() - st.get('pt_geprueft', 0) < PT_ALLE_STUNDEN * 3600: return
    try:
        r = urllib.request.urlopen(urllib.request.Request(PT_URL, method='HEAD', headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}), timeout=30)
        groesse = int(r.headers.get('Content-Length') or 0); datum = r.headers.get('Last-Modified') or ''
        st['pt_geprueft'] = time.time()
        if groesse and os.path.exists(PT_ZIP) and (groesse == os.path.getsize(PT_ZIP) or [groesse, datum] == st.get('pt_online')):
            st['pt_online'] = [groesse, datum]; return
        log('Neues ProTanki-Pack auf hjundaj.com (%d MB, %s), lade es ...' % (groesse >> 20, datum))
        tmp = PT_ZIP + '.part'
        with urllib.request.urlopen(urllib.request.Request(PT_URL, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}), timeout=1800) as r2, open(tmp, 'wb') as f:
            shutil.copyfileobj(r2, f, 1 << 20)
        if groesse and os.path.getsize(tmp) != groesse: raise IOError('Download unvollstaendig')
        with zipfile.ZipFile(tmp) as z:
            if not any('/skins/standard/' in n for n in z.namelist()[:5000]): raise IOError('Zip sieht nicht wie das ProTanki-Pack aus')
        os.replace(tmp, PT_ZIP)
        st['pt_online'] = [groesse, datum]
        log('ProTanki-Pack geladen.')
    except Exception as e:
        log('ProTanki-Pruefung auf hjundaj.com ging nicht (%s). Neue Zip notfalls von %s in Downloads laden.' % (repr(e)[:120], PT_SEITE))


# ---------------- Pakete bauen ----------------
def gruppen(man):
    """manifest {pfad: crc} -> {paketname: [(pfad, crc), ...]} (je Nation ein Paket)."""
    g = {}
    for n, c in man.items():
        p = n.split('/')
        if len(p) < 3 or p[0].lower() != 'vehicles': continue
        g.setdefault('vehicles_%s.zip' % p[1].lower(), []).append((n, c))
    for v in g.values(): v.sort()
    return g


def pack_nation(name, eintraege):
    out = os.path.join(UPL, name); tmp = out + '.neu'
    with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for n, c in eintraege:
            p = os.path.join(EXTRACT, *n.split('/'))
            if not os.path.exists(p): raise SystemExit('Entpackte Datei fehlt: ' + n)
            zi = zipfile.ZipInfo(n, (2026, 1, 1, 0, 0, 0)); zi.compress_type = zipfile.ZIP_DEFLATED
            with open(p, 'rb') as f: z.writestr(zi, f.read())
    os.replace(tmp, out)
    return out


def pack_basis(ver):
    sys.path.insert(0, HERE)
    import update   # gleiche Logik wie beim Bauen (fremde Pakete im Mod-Ordner)
    fremd = sorted(update.foreign_files(os.path.join(WOT, 'mods', ver)))
    out = os.path.join(UPL, 'basis.zip'); tmp = out + '.neu'
    h = hashlib.md5()
    with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as z:
        def put(name, data):
            h.update(name.encode() + b'\0' + data)
            z.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), data, zipfile.ZIP_DEFLATED)
        put('paths.xml', open(os.path.join(WOT, 'paths.xml'), 'rb').read())
        put('fremde_dateien.txt', ('\n'.join(fremd) + '\n').encode())
        for f in ('manifest.json', 'stamp.json'):
            if os.path.exists(os.path.join(EXTRACT, f)):
                put('hitzone_work/extract/' + f, open(os.path.join(EXTRACT, f), 'rb').read())
        # scripts.pkg nur mit den Panzerdaten (item_defs/vehicles), sonst > 100 MB
        import io
        b = io.BytesIO()
        with zipfile.ZipFile(os.path.join(WOT, 'res', 'packages', 'scripts.pkg')) as src, zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as mini:
            for i in sorted(src.infolist(), key=lambda x: x.filename):
                if i.filename.startswith('scripts/item_defs/vehicles/') and not i.filename.endswith('/'):
                    mini.writestr(zipfile.ZipInfo(i.filename, (2026, 1, 1, 0, 0, 0)), src.read(i), zipfile.ZIP_DEFLATED)
        put('res/packages/scripts.pkg', b.getvalue())
    os.replace(tmp, out)
    return out, h.hexdigest()


HEAT = os.path.join(WOT, 'hitzone_work', 'heatmaps')


def heat_sig():
    if not os.path.isdir(HEAT): return ''
    h = hashlib.md5()
    for f in sorted(os.listdir(HEAT)):
        if f.endswith('.heatmap'):
            st = os.stat(os.path.join(HEAT, f)); h.update(('%s %d %d\n' % (f, st.st_size, int(st.st_mtime))).encode())
    return h.hexdigest()


def pack_heatmaps():
    """WOTInspector-Heatmaps vom PC (mit echtem Datum), damit GitHub nicht alle neu laden muss."""
    out = os.path.join(UPL, 'heatmaps.zip'); tmp = out + '.neu'
    with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(HEAT)):
            if not f.endswith('.heatmap'): continue
            p = os.path.join(HEAT, f)
            z.write(p, f)   # ZipInfo nimmt das Aenderungsdatum der Datei mit
    os.replace(tmp, out)
    return out


def python_stand():
    """Python- und Paketversionen dieses PCs: GitHub baut damit, damit die Skins genau gleich werden."""
    py = sys.executable
    if py.lower().endswith('pythonw.exe'): py = py[:-len('pythonw.exe')] + 'python.exe'
    code = ('import sys, json, numpy, scipy, PIL; print(json.dumps({"py": "%d.%d.%d" % sys.version_info[:3], '
            '"numpy": numpy.__version__, "scipy": scipy.__version__, "pillow": PIL.__version__}))')
    try:
        r = subprocess.run([py, '-c', code], capture_output=True, text=True, timeout=120,
                           creationflags=NO_WIN if os.name == 'nt' else 0)
        return json.loads(r.stdout.strip().splitlines()[-1])
    except Exception as e:
        log('  Python-Versionen nicht lesbar:', repr(e)[:120]); return {}


# ---------------- Ablauf ----------------
def wot_laeuft_patch(pk):
    jung = [n for n, (s, m) in pk.items() if time.time() - m < RUHE_MIN * 60]
    return jung


def lauf():
    st = lade_state()
    ver = wot_version()
    pk = pakete()
    if not pk: raise SystemExit('Keine Spielpakete in res\\packages gefunden.')
    jung = wot_laeuft_patch(pk)
    if jung:
        log('Spielpakete werden gerade geaendert (%s ...), probiere es spaeter.' % jung[0]); return 'warten'
    protanki(st); speichere_state(st)
    pt_sig = ''
    if os.path.exists(PT_ZIP):
        s = os.stat(PT_ZIP); pt_sig = '%d %d' % (s.st_size, int(s.st_mtime))
    neu = []
    if st.get('wot') != ver: neu.append('WoT-Version ' + ver)
    if st.get('pakete') != pk: neu.append('Spielpakete geaendert')
    if st.get('pt_sig') != pt_sig: neu.append('ProTanki-Pack')
    pv = python_stand()
    if pv and st.get('python') != pv: neu.append('Python-Versionen')   # GitHub soll mit denselben bauen
    if os.path.isdir(HEAT) and 'heatmaps.zip' not in st.get('packs', {}): neu.append('Heatmaps vom PC')
    if not neu and not IMMER and st.get('fertig'):
        log('Nichts Neues (WoT %s).' % ver); return 'nichts'
    log('Neu:', ', '.join(neu) or 'erster Lauf / --immer')
    # 1) Modelldateien entpacken (nur geaenderte, gleiche Logik wie update.py)
    py = sys.executable
    if py.lower().endswith('pythonw.exe'): py = py[:-len('pythonw.exe')] + 'python.exe'
    log('Entpacke Modelldateien (nur geaenderte) ...')
    r = subprocess.run([py, '-u', os.path.join(HERE, 'update.py'), '--nur-entpacken', '--gui'], cwd=HERE,
                       capture_output=True, text=True, encoding='utf-8', errors='replace', creationflags=NO_WIN if os.name == 'nt' else 0)
    if 'Fertig (nur entpackt)' not in (r.stdout or ''):
        log((r.stdout or '')[-1500:], (r.stderr or '')[-1500:])
        raise SystemExit('Entpacken ging nicht (Ausgabe siehe oben).')
    for z in r.stdout.splitlines():
        if z.startswith(('Ziel-Panzer', 'Neu entpackt', 'Modelldateien aktuell')): log('  ' + z.strip())
    man = json.load(open(os.path.join(EXTRACT, 'manifest.json')))
    # 2) Pakete: nur geaenderte packen und hochladen
    os.makedirs(UPL, exist_ok=True)
    alt = st.get('packs', {}) if not IMMER else {}
    packs = {}
    todo = []
    for name, ein in sorted(gruppen(man).items()):
        packs[name] = hashlib.md5(json.dumps(ein).encode()).hexdigest()
        if alt.get(name) != packs[name]: todo.append((name, ein))
    basis, bsig = pack_basis(ver)
    packs['basis.zip'] = bsig
    if pt_sig: packs['protanki.zip'] = 'pt ' + pt_sig
    hs = heat_sig()
    if hs: packs['heatmaps.zip'] = alt.get('heatmaps.zip') or hs   # nur einmal hochladen (danach laedt GitHub selbst)
    hoch = [n for n, _ in todo] + [n for n in ('basis.zip', 'protanki.zip', 'heatmaps.zip') if n in packs and alt.get(n) != packs[n]]
    if not hoch and not (pv and st.get('python') != pv):
        log('Alle Pakete schon auf GitHub.')
    else:
        log('Lade hoch:', ', '.join(hoch))
        rel = release()
        for name, ein in todo:
            p = pack_nation(name, ein)
            log('  %s (%d MB) ...' % (name, os.path.getsize(p) >> 20))
            hochladen(rel, name, p); os.remove(p)
            st.setdefault('packs', {})[name] = packs[name]; st['fertig'] = False; speichere_state(st)
        if 'basis.zip' in hoch:
            hochladen(rel, 'basis.zip', basis)
        if 'heatmaps.zip' in hoch:
            hp = pack_heatmaps()
            log('  heatmaps.zip (%d MB) ...' % (os.path.getsize(hp) >> 20))
            hochladen(rel, 'heatmaps.zip', hp); os.remove(hp)
        if 'protanki.zip' in hoch:
            log('  protanki.zip (%d MB) ...' % (os.path.getsize(PT_ZIP) >> 20))
            hochladen(rel, 'protanki.zip', PT_ZIP)
        stand = {'wot': ver, 'zeit': time.strftime('%Y-%m-%d %H:%M'), 'packs': packs, 'python': pv}
        sp = os.path.join(UPL, 'stand.json'); json.dump(stand, open(sp, 'w'), indent=1, sort_keys=True)
        hochladen(rel, 'stand.json', sp)
        # 3) Bau auf GitHub anstossen
        gh('POST', 'https://api.github.com/repos/%s/dispatches' % BAU_REPO, {'event_type': 'daten', 'client_payload': {'grund': ', '.join(neu)[:200]}})
        log('Bau auf GitHub angestossen.')
    try: os.remove(basis)
    except OSError: pass
    st.update(wot=ver, pakete=pk, pt_sig=pt_sig, packs=packs, fertig=True, python=pv, zuletzt=time.strftime('%Y-%m-%d %H:%M'))
    speichere_state(st)
    return 'hochgeladen' if hoch else 'aktuell'


def main():
    # nur ein Lauf gleichzeitig
    try:
        if os.path.exists(LOCK_F) and time.time() - os.path.getmtime(LOCK_F) < 6 * 3600:
            log('Laeuft schon im Hintergrund (automatik.lock), Fortschritt steht in automatik_log.txt.')
            if not AUTO: sys.exit(3)
            return
        open(LOCK_F, 'w').write(str(os.getpid()))
    except OSError: pass
    try:
        e = lauf()
        if e == 'hochgeladen':
            melden('Anno Automatik', 'Neue Spieldaten hochgeladen. GitHub baut jetzt die Skins, in ca. 10-60 Min. gibt es ein neues Anno-Mods-Release.')
    except SystemExit as ex:
        log('ABBRUCH:', ex)
        melden('Anno Automatik', 'Problem beim Hochladen: %s (Log: hitzone_update\\automatik_log.txt)' % str(ex)[:150], True)
        if not AUTO: sys.exit(1)
    except Exception:
        log(traceback.format_exc())
        melden('Anno Automatik', 'Fehler beim Hochladen, siehe hitzone_update\\automatik_log.txt', True)
        if not AUTO: sys.exit(1)
    finally:
        try: os.remove(LOCK_F)
        except OSError: pass
        log_kuerzen()


if __name__ == '__main__':
    main()
