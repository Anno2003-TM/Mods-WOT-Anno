# -*- coding: utf-8 -*-
"""Auf GitHub (Actions): Spieldaten aus dem privaten Lager-Repo holen und einen WoT-Ordner nachbauen.

Tobis PC laedt mit daten_hochladen.py ins Release 'daten' des privaten Repos (DATEN_REPO):
  stand.json          {"wot": "2.4.2.1", "packs": {"<name>.zip": "<pruefsumme>", ...}, "zeit": "..."}
  basis.zip           paths.xml, res/packages/scripts.pkg (nur item_defs), fremde_dateien.txt,
                      hitzone_work/extract/manifest.json + stamp.json
  vehicles_<nation>.zip  Modelldateien und Texturen (wie in hitzone_work/extract/vehicles/<nation>)
  protanki.zip        das ProTanki-Hitzone-Pack (Hit_Zones_By_ProTanki.zip von hjundaj.com)

Aufruf: python daten_holen.py <Zielordner>   (Token in DATEN_TOKEN, Repo in DATEN_REPO)
"""
import os, sys, time, json, shutil, zipfile, urllib.request, urllib.error

API = 'https://api.github.com/repos/'


class OhneAuthBeiUmleitung(urllib.request.HTTPRedirectHandler):
    """Asset-Downloads werden auf einen signierten Link umgeleitet; dorthin darf kein Token mit."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None:
            for k in list(new.headers):
                if k.lower() == 'authorization': del new.headers[k]
            new.unredirected_hdrs.pop('Authorization', None)
        return new


OPENER = urllib.request.build_opener(OhneAuthBeiUmleitung)


def req(url, token, accept='application/vnd.github+json'):
    h = {'Accept': accept, 'User-Agent': 'anno-mods-bau', 'X-GitHub-Api-Version': '2022-11-28'}
    if token: h['Authorization'] = 'Bearer ' + token
    return OPENER.open(urllib.request.Request(url, headers=h), timeout=600)


def holen(asset, token, ziel):
    tmp = ziel + '.part'
    with req(asset['url'], token, 'application/octet-stream') as r, open(tmp, 'wb') as f:
        shutil.copyfileobj(r, f, 1 << 20)
    if os.path.getsize(tmp) != asset['size']:
        raise SystemExit('Download unvollstaendig: %s' % asset['name'])
    os.replace(tmp, ziel)


def main():
    wot = os.path.abspath(sys.argv[1])
    token = os.environ.get('DATEN_TOKEN', '').strip()
    repo = os.environ.get('DATEN_REPO', 'Anno2003-TM/Mods-WOT-Anno-Daten')
    if not token:
        raise SystemExit('Secret DATEN_TOKEN fehlt (Token mit Lesezugriff auf %s).' % repo)
    try:
        rel = json.load(req(API + repo + '/releases/tags/daten', token))
    except urllib.error.HTTPError as e:
        raise SystemExit('Release "daten" in %s nicht lesbar (HTTP %d). Hat der PC schon hochgeladen? Darf der Token lesen?' % (repo, e.code))
    assets = {a['name']: a for a in rel.get('assets', [])}
    if 'stand.json' not in assets:
        raise SystemExit('Im Release "daten" fehlt stand.json - der PC hat noch nicht fertig hochgeladen.')
    dl = os.path.join(wot, '_download'); os.makedirs(dl, exist_ok=True)
    holen(assets['stand.json'], token, os.path.join(dl, 'stand.json'))
    stand = json.load(open(os.path.join(dl, 'stand.json'), encoding='utf-8'))
    print('Spieldaten vom PC: WoT %s, hochgeladen %s, %d Pakete' % (stand.get('wot'), stand.get('zeit'), len(stand.get('packs', {}))), flush=True)
    for name in sorted(stand.get('packs', {})):
        if name not in assets:
            raise SystemExit('Paket %s fehlt im Release (Upload unterbrochen?).' % name)
        p = os.path.join(dl, name)
        holen(assets[name], token, p)
        print('  %s (%.0f MB)' % (name, assets[name]['size'] / 1048576.0), flush=True)
        if name == 'protanki.zip':
            d = os.path.join(wot, 'mod_patch', 'protanki'); os.makedirs(d, exist_ok=True)
            os.replace(p, os.path.join(d, 'Hit_Zones_By_ProTanki.zip'))
            continue
        if name == 'heatmaps.zip':
            # Heatmaps vom PC mit ihrem echten Datum (fuer "abgelaufen"-Pruefung); neuere aus dem Cache gewinnen spaeter
            hd = os.path.join(wot, 'hitzone_work', 'heatmaps'); os.makedirs(hd, exist_ok=True)
            with zipfile.ZipFile(p) as z:
                for i in z.infolist():
                    if '/' in i.filename or '\\' in i.filename or '..' in i.filename: continue
                    q = os.path.join(hd, i.filename)
                    with open(q, 'wb') as f: f.write(z.read(i))
                    t = time.mktime(i.date_time + (0, 0, -1)); os.utime(q, (t, t))
            os.remove(p); continue
        ziel = wot if name == 'basis.zip' else os.path.join(wot, 'hitzone_work', 'extract')
        with zipfile.ZipFile(p) as z:
            for n in z.namelist():
                if n.startswith('/') or '..' in n.split('/'):
                    raise SystemExit('Ungueltiger Pfad in %s: %s' % (name, n))
            z.extractall(ziel)
        os.remove(p)
    os.makedirs(os.path.join(wot, 'mods', stand.get('wot') or 'x'), exist_ok=True)
    if 'GITHUB_OUTPUT' in os.environ:
        with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
            f.write('wot=%s\nstand=%s\n' % (stand.get('wot'), stand.get('zeit')))
            v = stand.get('python') or {}
            # gleiche Versionen wie auf dem PC (sonst evtl. minimal andere Skins)
            f.write('py=%s\n' % ('.'.join((v.get('py') or '3.12').split('.')[:2])))   # z.B. 3.13 (gibt es sicher)
            pk = ['numpy==' + v['numpy'] if v.get('numpy') else 'numpy',
                  'scipy==' + v['scipy'] if v.get('scipy') else 'scipy',
                  'pillow==' + v['pillow'] if v.get('pillow') else 'pillow>=11.2']
            f.write('pip=%s\n' % ' '.join(pk))
    shutil.rmtree(dl, ignore_errors=True)


if __name__ == '__main__':
    main()
