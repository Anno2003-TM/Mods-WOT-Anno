import sys, os, json, time, traceback
import numpy as np, scipy.ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import mesh, hmmod, hmproj, skinbuild
from PIL import Image, ImageDraw
import base64, packed_xml
PRIOR = {}
def group_textures(visual_path):
    r = packed_xml.parse(open(visual_path, 'rb').read()); res = {}
    for rs in [c for c in r.children if c.name == 'renderSet']:
        g = rs.find('geometry')
        for pg in [c for c in g.children if c.name == 'primitiveGroup']:
            idx = int(pg.value) if pg.value not in (None, '') else 0
            vv = g.text('vertices') or 'vertices'
            vname = (base64.b64encode(vv).decode().rstrip('=') if isinstance(vv, bytes) else str(vv)).strip()
            mat = pg.find('material')
            for p in mat.children if mat else []:
                if p.name == 'property' and str(p.value).strip() == 'diffuseMap':
                    t = p.find('Texture')
                    if t is not None: res[(vname, idx)] = str(t.value).strip().split('/')[-1]
    return res
ICON = {19: 'driver', 18: 'commander', 21: 'gunner', 22: 'loader', 20: 'radio'}
from scipy.ndimage import zoom
def mirror(v):
    return np.stack([v[1][:, ::-1], v[0][:, ::-1], v[2][:, ::-1], v[3][:, ::-1], v[4][:, ::-1], v[5][:, ::-1]])
SIDES = {}
def combine(S, nat, kind):
    out = {}
    for t, v in S.items():
        if t in (10, 11, 12):
            l, r = float(v[0].sum()), float(v[1].sum())
            two = max(l, r) > 0 and min(l, r) / max(l, r) >= 0.3
            SIDES[(kind, t)] = two
            if two: v = np.maximum(v, mirror(v))
        m = v.max()
        if m <= 0: continue
        own = np.log1p(v) / np.log1p(m); r = v.shape[1]
        pr = PRIOR.get('%s|%s|%d' % (nat, kind, t))
        out[t] = own if pr is None else 0.6 * own + 0.4 * zoom(pr, (1, r / pr.shape[1], r / pr.shape[1]), order=1)
    if 13 in out:
        out[20] = np.maximum(out.get(20, 0), out.pop(13))
    return out
# Stil der Markierungen: 'weiss' = wie das ProTanki-Hitzone-Pack (weisse Symbole, weisser Tank-Kasten mit dunkler Flamme),
# 'bunt' = wie frueher bei Emets (orange Besatzung, rotes Zahnrad, roter Tank-Kasten)
STIL = 'weiss'
WEISS = (238, 238, 238)
DUNKEL = (60, 60, 60)
BOX_RGBA = (238, 238, 238, 255) if STIL == 'weiss' else (247, 8, 8, 255)
def _weiss(im, farbe):
    """Farbige Pixel (Orange/Rot) eines Symbols auf eine Farbe setzen, Weiss und Transparenz bleiben."""
    a = np.asarray(im).copy()
    rgb = a[..., :3].astype(int)
    bunt = (rgb.max(axis=2) - rgb.min(axis=2)) > 25
    if farbe == DUNKEL: bunt = a[..., 3] > 0   # Flamme im Kasten: ganze Form dunkel
    a[bunt, 0], a[bunt, 1], a[bunt, 2] = farbe
    return Image.fromarray(a, 'RGBA')
_S = {}
def spr(n):
    if n not in _S:
        im = Image.open(os.path.join(os.environ.get('HZ_ICONDIR') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'icons'), n + '.png')).convert('RGBA')
        if STIL == 'weiss':
            im = _weiss(im, DUNKEL if n == 'fire_glyph' else WEISS)
        _S[n] = im
    return _S[n]
def spr_w(n):
    """Symbol komplett weiss (z.B. Flamme im dunklen Kreis der Tank-Plakette)."""
    k = n + '#w'
    if k not in _S:
        a = np.asarray(spr(n)).copy(); a[..., 0], a[..., 1], a[..., 2] = WEISS; _S[k] = Image.fromarray(a, 'RGBA')
    return _S[k]
BADGE_M = 0.40   # Hoehe der Tank-Plakette (weisser Stil) in Metern
def badge(w, h):
    """Tank-Plakette wie im ProTanki-Pack: weisses Rechteck, dunkle Striche an den Enden, dunkler Kreis mit weisser Flamme."""
    w, h = max(6, int(w)), max(4, int(h))
    b = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(b)
    d.rectangle([0, 0, w - 1, h - 1], fill=WEISS + (255,))
    lw = max(1, int(round(w * 0.014)))
    for f in (0.05, 0.10, 0.15, 0.85, 0.90, 0.95):   # je drei schmale Striche an den Enden (wie ProTanki)
        x = int(w * f); d.rectangle([x - lw // 2, 0, x - lw // 2 + lw - 1, h - 1], fill=DUNKEL + (255,))
    r = max(2, int(h * 0.42)); cx, cy = w // 2, h // 2
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=DUNKEL + (255,))
    gs = max(2, int(r * 1.3)); g = spr_w('fire_glyph').resize((gs, gs), Image.LANCZOS)
    b.alpha_composite(g, (cx - gs // 2, cy - gs // 2))
    return b
def paste_wh(out, n, cx, cy, w, h):
    r = spr(n).resize((max(4, int(w)), max(2, int(h))), Image.LANCZOS)
    out.paste(r, (int(cx - r.width / 2), int(cy - r.height / 2)), r)
ORI = {}   # Ausrichtung je Textur: Gitter (res,res,3) mit Summe der Textur-Richtung von "oben" und Spiegelung
ISL = {}   # UV-Inseln je Textur: Gitter (res,res) mit Insel-Nummer (-1 = leer)
MPP = {}   # Meter pro Pixel je Textur: Gitter (res,res,2) Summe/Anzahl
ORES = 512
def orient(m, keys, res=ORES):
    """Fuer jede Textur: in welche Richtung zeigt auf dem Panzer 'oben' (Seiten: Welt-Y, Dach: nach vorne)."""
    pos, uv, tris = m['pos'], m['uv'], m['tris']
    p0, p1, p2 = pos[tris[:, 0]], pos[tris[:, 1]], pos[tris[:, 2]]
    u0, u1, u2 = uv[tris[:, 0]], uv[tris[:, 1]], uv[tris[:, 2]]
    e1 = p1 - p0; e2 = p2 - p0; d1 = (u1 - u0) * res; d2 = (u2 - u0) * res
    n = np.cross(e1, e2); nl = np.linalg.norm(n, axis=1); ok = nl > 1e-12
    nn = n / np.maximum(nl, 1e-12)[:, None]
    up = np.where((np.abs(nn[:, 1]) > 0.7)[:, None], np.array([0., 0., 1.]), np.array([0., 1., 0.]))
    def tex_dir(w):
        # w auf die Dreiecksflaeche projizieren und als a*e1+b*e2 schreiben -> a*d1+b*d2
        w = w - (w * nn).sum(1)[:, None] * nn
        g11 = (e1 * e1).sum(1); g12 = (e1 * e2).sum(1); g22 = (e2 * e2).sum(1)
        r1 = (w * e1).sum(1); r2 = (w * e2).sum(1); det = g11 * g22 - g12 * g12
        det = np.where(np.abs(det) > 1e-18, det, 1e-18)
        a = (r1 * g22 - r2 * g12) / det; b = (r2 * g11 - r1 * g12) / det
        return a[:, None] * d1 + b[:, None] * d2
    tu = tex_dir(up); tr = tex_dir(np.cross(up, nn))
    mir = np.sign(tu[:, 0] * tr[:, 1] - tu[:, 1] * tr[:, 0])
    L = np.linalg.norm(tu, axis=1); ok &= L > 1e-9
    tu = tu / np.maximum(L, 1e-9)[:, None]
    A = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / 2
    ns = np.where(ok, np.clip(np.ceil(A * 2), 1, 2000), 0).astype(int)
    ti = np.repeat(np.arange(len(tris)), ns)
    r1 = np.sqrt(np.random.default_rng(2).random(len(ti))); r2 = np.random.default_rng(3).random(len(ti))
    a, b_, c = 1 - r1, r1 * (1 - r2), r1 * r2
    U = u0[ti] * a[:, None] + u1[ti] * b_[:, None] + u2[ti] * c[:, None]
    tx = np.clip((U[:, 0] % 1) * res, 0, res - 1).astype(int); ty = np.clip((U[:, 1] % 1) * res, 0, res - 1).astype(int)
    tk = np.array([keys.get(k) or '' for k in m['key']], dtype=object)[ti]
    # UV-Inseln: Ecken mit gleicher UV-Koordinate gehoeren zusammen
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    q = np.round(uv * 8192).astype(np.int64); _, vid = np.unique(q[:, 0] * 10**7 + q[:, 1], return_inverse=True)
    vt = vid.reshape(-1)[tris]; nv = int(vid.max()) + 1
    e = np.concatenate([vt[:, [0, 1]], vt[:, [1, 2]]])
    _, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(nv, nv)), directed=False)
    tisl = lab[vt[:, 0]] + ISL.get('_off', 0); ISL['_off'] = int(tisl.max()) + 1 if len(tisl) else ISL.get('_off', 0)
    mpp = np.sqrt(nl / 2 / np.maximum(A, 1e-9))   # Meter pro Pixel (bei res)
    for tname in set(tk):
        if not tname: continue
        s = tk == tname; tn = tname.lower()
        g = ORI.setdefault(tn, np.zeros((res, res, 3), np.float32))
        for ch, v in enumerate((tu[ti[s], 0], tu[ti[s], 1], mir[ti[s]])):
            np.add.at(g[:, :, ch], (ty[s], tx[s]), v)
        il = ISL.setdefault(tn, np.full((res, res), -1, np.int64)); il[ty[s], tx[s]] = tisl[ti[s]]
        mp = MPP.setdefault(tn, np.zeros((res, res, 2), np.float32))
        np.add.at(mp[:, :, 0], (ty[s], tx[s]), mpp[ti[s]]); np.add.at(mp[:, :, 1], (ty[s], tx[s]), 1)
def look(o, cx, cy, W, H, rad=0.012):
    """(Vierteldrehungen gegen den Uhrzeigersinn, gespiegelt) an Stelle cx,cy der Textur."""
    if o is None: return 0, False
    res = o.shape[0]; x = int(cx / W * res); y = int(cy / H * res); r = max(1, int(rad * res))
    v = o[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1].reshape(-1, 3).sum(0)
    if abs(v[0]) + abs(v[1]) < 1e-6: return 0, False
    dx, dy = v[0], v[1]   # Bildkoordinaten (y nach unten); 'oben' des Icons = (0,-1)
    if abs(dx) > abs(dy): k = 1 if dx < 0 else 3
    else: k = 0 if dy < 0 else 2
    return k, v[2] > 0
def turn(img, k, mir):
    if mir: img = img.transpose(Image.FLIP_LEFT_RIGHT)
    return img.rotate(90 * k, expand=True) if k else img
def paste(out, n, cx, cy, h, k=0, mir=False):
    s = spr(n); h = max(4, int(h)); w = max(4, int(s.width * h / s.height))
    r = turn(s.resize((w, h), Image.LANCZOS), k, mir); out.paste(r, (int(cx - r.width / 2), int(cy - r.height / 2)), r)
def shells(out, x0, y0, x1, y1, W, k=0, mir=False, size=None):
    if k % 2 or mir:
        # Granaten im Panzer-Blickwinkel zeichnen und dann passend gedreht einsetzen
        w, h = (y1 - y0, x1 - x0) if k % 2 else (x1 - x0, y1 - y0)
        c = Image.new('RGBA', (max(1, w), max(1, h)), (0, 0, 0, 0)); shells(c, 0, 0, w, h, W, size=size)
        c = turn(c, k, mir); out.paste(c, (x0, y0), c); return
    s = spr('shell_hull'); w = x1 - x0; h = y1 - y0
    sh = max(W * 0.016, min(h * 0.35, W * 0.028)) if size is None else max(W * 0.01, min(size, h * 0.45))
    if STIL == 'weiss':
        # wie ProTanki: liegende Granaten, eine oder drei, je nach Platz
        L = sh * 6.0
        if L > w * 0.95: L = w * 0.95; sh = max(W * 0.006, L / 6.0)
        if sh > h * 0.9: sh = max(W * 0.006, h * 0.9); L = sh * 6.0
        # entweder eine Granate oder drei uebereinander, je nach Platz (nie zwei, kein Raster)
        rows = 3 if h >= sh * 3.45 else 1
        for r in range(rows):
            paste_wh(out, 'shell_hull', x0 + w / 2, y0 + h / 2 + (r - (rows - 1) / 2) * sh * 1.15, L, sh)
        return
    L = s.width * sh / s.height
    rows = max(1, min(4, int(h // (sh * 1.2)))); cols = max(1, min(6, int(w // (L * 1.15))))
    oy = y0 + (h - rows * sh * 1.2) / 2 + sh * 0.6; ox = x0 + (w - cols * L * 1.15) / 2 + L * 0.575
    for r in range(rows):
        for k in range(cols): paste(out, 'shell_hull', ox + k * L * 1.15, oy + r * sh * 1.2, sh)
def smooth(g):
    return ndi.gaussian_filter(ndi.grey_dilation(g, size=7), 2.0)
def comps(mask, field, minpix):
    l, n = ndi.label(mask); res = []
    for i, sl in enumerate(ndi.find_objects(l)):
        if sl is None: continue
        m = l[sl] == i + 1; a = int(m.sum())
        if a < minpix: continue
        wgt = field[sl] * m; tot = float(wgt.sum())
        ys, xs = np.mgrid[sl[0], sl[1]]
        res.append(dict(box=(sl[1].start, sl[0].start, sl[1].stop, sl[0].stop), c=((xs * wgt).sum() / tot, (ys * wgt).sum() / tot), w=tot, a=a, cm=m))
    return sorted(res, key=lambda r: -r['w'])
def split(field, thr, R, depth=0):
    out = []
    for r in comps(field > thr, field, 6):
        x0, y0, x1, y1 = r['box']
        if (x1 - x0) * (y1 - y0) > (R * 0.12) ** 2 and depth < 4:
            sub = np.zeros_like(field); sub[y0:y1, x0:x1] = field[y0:y1, x0:x1]
            t2 = thr + (field[y0:y1, x0:x1].max() - thr) * 0.4
            out += split(sub, t2, R, depth + 1)
        else: out.append(r)
    return out
ICON_M = 0.34    # Icon-Hoehe auf dem Panzer in Metern (Besatzung, Motor)
GLYPH_M = 0.32   # Flamme im Tank-Kasten
SHELL_M = 0.24   # Granate (Dicke)
MIN_M = 0.22     # Tank-/Munitions-Flaechen duenner als das (z.B. Kotfluegel-Streifen) werden weggelassen
ISL_SHARE = 0.2   # weitere UV-Inseln mitnehmen, wenn sie mind. so viel Zonen-Gewicht haben wie die staerkste
def regions(isl, r, field, R):
    """Zone nach UV-Inseln aufteilen -> Liste (Maske R x R, bbox), staerkste Insel zuerst.
    Liegt eine Zone ueber einer Textur-Naht, bekommt jedes Stueck seinen eigenen Kasten
    (nur dort, wo die Zone auf dieser Insel wirklich liegt) statt abgeschnittener Ecken."""
    x0, y0, x1, y1 = box = r['box']
    if isl is None: m = np.zeros((R, R), bool); m[y0:y1, x0:x1] = True; return [(m, box)]
    il = isl if isl.shape[0] == R else zoom(isl, R / isl.shape[0], order=0)
    sub = il[y0:y1, x0:x1]; w = field[y0:y1, x0:x1]; cm = r.get('cm')
    if cm is None or cm.shape != sub.shape: cm = np.ones(sub.shape, bool)
    ids = sub[(sub >= 0) & cm]
    if not len(ids): m = np.zeros((R, R), bool); m[y0:y1, x0:x1] = True; return [(m, box)]
    u = np.unique(ids); score = np.array([float(w[(sub == k) & cm].sum()) for k in u])
    out = []
    for i in np.argsort(-score):
        if score[i] <= 0 or score[i] < score.max() * ISL_SHARE: break
        k = u[i]
        ys, xs = np.where((sub == k) & cm)
        if len(ys) < 3: continue
        a0, b0, a1, b1 = x0 + xs.min(), y0 + ys.min(), x0 + xs.max() + 1, y0 + ys.max() + 1
        isk = ndi.binary_closing(il == k, iterations=2) | (il == k)
        m = np.zeros((R, R), bool); m[b0:b1, a0:a1] = isk[b0:b1, a0:a1]
        m = ndi.binary_dilation(m, iterations=1) & ndi.binary_dilation(isk, iterations=1)
        ys, xs = np.where(m)
        if len(ys) < 6: continue
        out.append((m, (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)))
    return out
def mpp_at(mpp, cx, cy, W, H):
    """Meter pro Pixel der Textur (Groesse W) an Stelle cx,cy; None wenn unbekannt."""
    if mpp is None: return None
    r = mpp.shape[0]; x = int(cx / W * r); y = int(cy / H * r); k = max(2, r // 64)
    v = mpp[max(0, y - k):y + k + 1, max(0, x - k):x + k + 1].reshape(-1, 2).sum(0)
    return None if v[1] < 1 else float(v[0] / v[1]) * r / W
def size_px(mp, meters, lo, hi):
    return lo if mp is None or mp <= 0 else max(lo, min(hi, meters / mp))
_FIT = {}
def fit(isl, cx, cy, W, H, hw, hh, shift=None):
    """Symbol (halbe Breite hw, halbe Hoehe hh, Pixel) so verschieben/verkleinern, dass es ganz auf seiner
    UV-Insel und auf der Textur liegt (nicht an Naht oder Rand abgeschnitten).
    -> (cx, cy, faktor) oder None (kein Platz)."""
    need = (hw * hw + hh * hh) ** 0.5 * 0.82
    if shift is None: shift = max(need * 1.6, W * 0.05)
    if isl is None:
        nx = min(max(cx, hw + 2), W - hw - 2); ny = min(max(cy, hh + 2), H - hh - 2); return nx, ny, 1.0
    res = isl.shape[0]; gx, gy = W / res, H / res
    px = min(res - 1, max(0, int(cx / gx))); py = min(res - 1, max(0, int(cy / gy)))
    # benutzte Texturflaeche (gespiegelte Teile teilen sich UVs -> Inseln ueberlappen), in zusammenhaengende Stuecke
    if (id(isl), 'lab') not in _FIT:
        cov = ndi.binary_closing(isl >= 0, iterations=2) | (isl >= 0)
        cov[0, :] = cov[-1, :] = cov[:, 0] = cov[:, -1] = False
        _FIT[(id(isl), 'lab')] = ndi.label(cov)[0]
    lab = _FIT[(id(isl), 'lab')]
    k = lab[py, px]
    if k == 0:
        win = lab[max(0, py - 6):py + 7, max(0, px - 6):px + 7]; v = win[win > 0]
        if not len(v): return None
        k = np.bincount(v).argmax()
    key = (id(isl), int(k), W, H)
    if key not in _FIT:
        _FIT[key] = ndi.distance_transform_edt(lab == k, sampling=(gy, gx))
    dt = _FIT[key]
    yy, xx = np.mgrid[0:res, 0:res]
    dist = np.hypot((xx + 0.5) * gx - cx, (yy + 0.5) * gy - cy)
    near = dist <= shift
    ok = near & (dt >= need)
    if ok.any():
        i = np.argmin(np.where(ok, dist, np.inf)); y, x = np.unravel_index(i, dt.shape)
        if dist[y, x] < gx: return cx, cy, 1.0
        return (x + 0.5) * gx, (y + 0.5) * gy, 1.0
    cand = np.where(near, dt, -1.0); i = np.argmax(cand); y, x = np.unravel_index(i, dt.shape)
    f = cand[y, x] / need
    if f < 0.55: return None
    return (x + 0.5) * gx, (y + 0.5) * gy, f
def shell_group(out, cx, cy, L, sh, rows, k=0, mir=False):
    """eine oder drei liegende Granaten, mittig auf cx,cy, passend gedreht"""
    gh = sh * (1 + 1.15 * (rows - 1))
    c = Image.new('RGBA', (max(2, int(L + 2)), max(2, int(gh + 2))), (0, 0, 0, 0))
    for r in range(rows):
        paste_wh(c, 'shell_hull', c.width / 2, c.height / 2 + (r - (rows - 1) / 2) * sh * 1.15, L, sh)
    c = turn(c, k, mir); out.alpha_composite(c, (int(cx - c.width / 2), int(cy - c.height / 2)))
def draw(im, I, R=512, o=None, isl=None, mpp=None):
    W, H = im.size; sx, sy = W / R, H / R
    _FIT.clear()
    out = im.copy().convert('RGBA') if im.mode != 'RGBA' else im.copy(); boxes = []
    fire = I.get(12, 0)
    ammo = I.get(10)
    if ammo is not None:
        for r in split(ammo, 0.72, R)[:4]:
          for m, (x0, y0, x1, y1) in regions(isl, r, ammo, R):
            bx = (int(x0*sx), int(y0*sy), int(x1*sx), int(y1*sy))
            mp0 = mpp_at(mpp, (bx[0]+bx[2])/2, (bx[1]+bx[3])/2, W, H)
            if mp0 and ndi.distance_transform_edt(m).max() * 2 * sx * mp0 < MIN_M * 0.6: continue
            k, mir = look(o, (bx[0]+bx[2])/2, (bx[1]+bx[3])/2, W, H)
            mp = mpp_at(mpp, (bx[0]+bx[2])/2, (bx[1]+bx[3])/2, W, H)
            sh = size_px(mp, SHELL_M, W * 0.016, W * 0.045)
            dt = ndi.distance_transform_edt(m); iy, ix = np.unravel_index(np.argmax(dt), dt.shape)
            zx, zy = (ix + 0.5) * sx, (iy + 0.5) * sy
            zw, zh = (bx[2] - bx[0], bx[3] - bx[1]) if k % 2 == 0 else (bx[3] - bx[1], bx[2] - bx[0])
            L = min(zw * 0.95, sh * 6.0); sh = min(sh, L / 6.0, zh * 0.9)
            rows = 3 if zh >= sh * 3.45 else 1
            gh = sh * (1 + 1.15 * (rows - 1))
            hw, hh = (L / 2, gh / 2) if k % 2 == 0 else (gh / 2, L / 2)
            if any((zx - (b[0]+b[2])/2)**2 + (zy - (b[1]+b[3])/2)**2 < (max(hw, hh) * 1.2)**2 for b in boxes): continue
            f = fit(isl, zx, zy, W, H, hw, hh)
            if f is None: continue
            zx, zy, sc = f
            if sh * sc < W * 0.007: continue
            shell_group(out, zx, zy, L * sc, sh * sc, rows, k, mir)
            boxes.append((int(zx - hw * sc), int(zy - hh * sc), int(zx + hw * sc), int(zy + hh * sc)))
    badges = []
    if isinstance(fire, np.ndarray):
        for r in split(fire, 0.72, R)[:4]:
          for j, (m, (x0, y0, x1, y1)) in enumerate(regions(isl, r, fire, R)):
            bx = (int(x0*sx), int(y0*sy), int(x1*sx), int(y1*sy))
            ys, xs = np.where(m); cx, cy = (xs.mean() + 0.5) * sx, (ys.mean() + 0.5) * sy
            dt = ndi.distance_transform_edt(m); mp = mpp_at(mpp, cx, cy, W, H)
            if mp and dt.max() * 2 * sx * mp < MIN_M: continue
            if STIL == 'weiss':
                # Plakette an die dickste Stelle des Tanks, nicht die ganze Flaeche einfaerben
                iy, ix = np.unravel_index(np.argmax(dt), dt.shape); bcx, bcy = (ix + 0.5) * sx, (iy + 0.5) * sy
                inner = dt.max() * 2 * sx
                if j and inner < W * 0.02: continue
                bh = max(W * 0.012, min(size_px(mp, BADGE_M, W * 0.024, W * 0.06), inner * 0.9))
                kk, mm = look(o, bcx, bcy, W, H)
                hw, hh = (bh * 1.15, bh / 2) if kk % 2 == 0 else (bh / 2, bh * 1.15)
                if any(abs(bcx - (q[0]+q[2])/2) < hw + (q[2]-q[0])/2 + W*0.01 and abs(bcy - (q[1]+q[3])/2) < hh + (q[3]-q[1])/2 + W*0.01 for q in boxes): continue
                if any((bcx - qx)**2 + (bcy - qy)**2 < (bh * 3.2)**2 for qx, qy in badges): continue
                f = fit(isl, bcx, bcy, W, H, hw, hh)
                if f is None: continue
                bcx, bcy, sc = f; bh *= sc
                if bh < W * 0.012: continue
                b = turn(badge(bh * 2.3, bh), kk, mm)
                badges.append((bcx, bcy))
                out.paste(b, (int(bcx - b.width / 2), int(bcy - b.height / 2)), b)
                boxes.append((int(bcx - b.width / 2), int(bcy - b.height / 2), int(bcx + b.width / 2), int(bcy + b.height / 2)))
                continue
            mk = Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.NEAREST)
            out.paste(BOX_RGBA, (0, 0), mk); boxes.append(bx)
            # Flamme: nach Groesse auf dem Panzer, aber nie groesser als der Kasten
            iy, ix = np.unravel_index(np.argmax(dt), dt.shape)
            if not m[int(ys.mean()), int(xs.mean())]: cx, cy = (ix + 0.5) * sx, (iy + 0.5) * sy
            inner = dt[min(R - 1, int(cy / sy)), min(R - 1, int(cx / sx))] * 2 * sx
            g0 = size_px(mp, GLYPH_M, W * 0.02, W * 0.06)
            if j and inner < g0 * 0.8: continue   # Nebenstueck an der Naht: nur Kasten, Flamme nur wenn Platz
            gs = min(g0, max(W * 0.015, inner * 0.9))
            paste(out, 'fire_glyph', cx, cy, gs, *look(o, cx, cy, W, H))
    placed = []
    for t, n in [(11, 'engine')] * 2 + list(ICON.items()):
        if t not in I: continue
        k = 0
        for r in comps(I[t] > 0.75, I[t], 10):
            cx, cy = r['c'][0]*sx, r['c'][1]*sy
            mp = mpp_at(mpp, cx, cy, W, H)
            h = size_px(mp, ICON_M, W*0.03, W*0.065)
            if any((cx-a)**2 + (cy-b)**2 < max(W*0.07, h*1.2)**2 for a, b in placed): continue
            if any(b[0]-W*0.02 <= cx <= b[2]+W*0.02 and b[1]-W*0.02 <= cy <= b[3]+W*0.02 for b in boxes): continue
            kk, mm = look(o, cx, cy, W, H)
            sp = spr(n); w = sp.width * h / sp.height
            hw, hh = (w / 2, h / 2) if kk % 2 == 0 else (h / 2, w / 2)
            f = fit(isl, cx, cy, W, H, hw, hh)
            if f is None: continue
            cx, cy, sc = f
            if any(b[0] - hw*sc < cx < b[2] + hw*sc and b[1] - hh*sc < cy < b[3] + hh*sc for b in boxes): continue
            paste(out, n, cx, cy, h * sc, kk, mm); placed.append((cx, cy)); k += 1
            boxes.append((int(cx - hw*sc), int(cy - hh*sc), int(cx + hw*sc), int(cy + hh*sc)))
            if k >= 1: break
    return out
def best_turret(m, turrets):
    best = None
    for tc in turrets:
        q = (m['pos'] - tc['c']) * tc['b']; f = np.mean(np.all(np.abs(q) < 0.6, axis=1))
        if best is None or f > best[0]: best = (f, tc)
    return best

def ueber_ketten(m):
    """Wanne: Flaechen ausserhalb der Wannenwanne (Kettenabdeckungen, Schutzbleche, Kettenkaesten).
    Dort sitzt keine Besatzung und kein Motor -> Crew-/Motor-Symbole sind da Unsinn.
    Breite der Wanne = Boden (unterste 15 % der Hoehe). Seitenwaende (Normale zur Seite) bleiben erlaubt."""
    p = m['pos']; y0, y1 = float(p[:, 1].min()), float(p[:, 1].max())
    boden = p[p[:, 1] < y0 + 0.15 * (y1 - y0)]
    if len(boden) < 8: return None
    bw = float(np.percentile(np.abs(boden[:, 0]), 95))
    if bw < 0.3: return None
    def fn(P, N):
        return (np.abs(P[:, 0]) > bw + 0.05) & ((N[:, 1] > 0.6) | (np.abs(N[:, 2]) > 0.6))
    return ((11, 18, 19, 20, 21, 22), fn)

# ---------------------------------------------------------------- geteilte Trefferdaten der Hitzone-Nutzer
# (bau/ci/treffer_holen.py): Punkte auf dem Kollisionsmodell, an denen ein Modul/Besatzer beschaedigt wurde.
TREFFER_MIN = 8       # ohne WOTInspector-Daten: so viele Treffer braucht ein Modul, bevor es eine Zone bekommt
TREFFER_HALB = 150    # mit WOTInspector-Daten: bei so vielen eigenen Treffern zaehlen beide Quellen gleich viel


def treffer_laden(tf):
    if not tf or not os.path.exists(tf): return {}
    d = json.load(open(tf, encoding='utf-8'))
    return {k.lower(): {int(t): np.array(v, np.float64).reshape(-1, 6) for t, v in tt.items()} for k, tt in d.get('teile', {}).items()}


def treffer_teil(eig, kind, part):
    if kind == 'hull': return eig.get('hull', {})
    t = eig.get('turret:' + part.lower())
    if t is None:
        tt = [v for k, v in eig.items() if k.startswith('turret:')]
        t = tt[0] if len(tt) == 1 else {}
    return t


def comp_aus_modell(m):
    lo, hi = m['pos'].min(0), m['pos'].max(0)
    return dict(id=0, c=(lo + hi) / 2, b=1.0 / np.maximum(hi - lo, 1e-3), tex={})


def treffer_grid(pts, comp, R):
    """Treffer -> Wuerfel-Karte (6 x R x R) wie die WOTInspector-Heatmaps."""
    G = np.zeros((6, R, R))
    if not len(pts): return G
    P, N = pts[:, :3], pts[:, 3:6]
    q = (P - comp['c']) * comp['b']
    ok = np.all(np.abs(q) < 0.6, axis=1)
    q, N = np.clip(q[ok], -0.5, 0.5), N[ok]
    if not len(q): return G
    if float(np.mean((q * N).sum(1))) < 0: N = -N        # Normale nach aussen
    F = hmproj.faces_of(N)
    for f in range(6):
        sel = F == f
        if sel.any():
            uu, vv = hmproj.FACE_UV[f](q[sel])
            x = np.clip((uu * R).astype(int), 0, R - 1); y = np.clip((vv * R).astype(int), 0, R - 1)
            np.add.at(G[f], (y, x), 1.0)
    return np.stack([ndi.gaussian_filter(G[f], max(0.6, R / 24.0)) for f in range(6)])


def treffer_mischen(D, eig, comp):
    """Eigene Trefferdaten zu den WOTInspector-Dichten dazu. Gibt (D, Anzahl benutzter Treffer) zurueck."""
    if not eig: return D, 0
    out = dict(D); n_ges = 0
    R0 = max([v.shape[1] for v in D.values()] or [16])
    for t, pts in eig.items():
        n = len(pts)
        R = D[t].shape[1] if t in D else R0
        O = treffer_grid(pts, comp, R)
        if O.sum() <= 0: continue
        if t in D and D[t].sum() > 0:
            w = n / float(n + TREFFER_HALB)
            out[t] = D[t].sum() * ((1 - w) * D[t] / D[t].sum() + w * O / O.sum())
        elif n >= TREFFER_MIN:
            out[t] = O
        else:
            continue
        n_ges += n
    return out, n_ges


def build_tank(nat, folder, hf, base, OUT, tf=None):
    hm = hmmod.load(hf) if hf else {'hull': [], 'turret': [], 'gun': []}
    eig = treffer_laden(tf); n_eig = 0
    lod = os.path.join(base, 'normal', 'lod0')
    grids = {}; info = []; ORI.clear(); ISL.clear(); MPP.clear()
    parts = [('Hull', 'hull')] + [(os.path.splitext(f)[0], 'turret') for f in sorted(os.listdir(lod)) if f.startswith('Turret') and f.endswith('.primitives_processed')]
    for part, kind in parts:
        pp = os.path.join(lod, part + '.primitives_processed'); vp = os.path.join(lod, part + '.visual_processed')
        et = treffer_teil(eig, kind, part)
        if not (os.path.exists(pp) and os.path.exists(vp)) or not (hm[kind] or et): continue
        m = mesh.load_multi(pp); g = group_textures(vp)
        orient(m, g)
        if not hm[kind]: comp = comp_aus_modell(m)
        elif kind == 'hull': comp = hm['hull'][0]
        else:
            fit, comp = best_turret(m, hm['turret'])
            if fit < 0.6:
                if not et: info.append('%s:fit%.2f' % (part, fit)); continue
                comp = comp_aus_modell(m)
        D = hmproj.density(comp['tex'], comp['b'])
        D, n = treffer_mischen(D, et, comp); n_eig += n
        # Fahrer und Funker sitzen immer in der Wanne, nie im Turm (Treffer am Turm, die sie erwischen, sind Durchschuesse)
        if kind == 'turret': D = {t: v for t, v in D.items() if t not in (11, 12, 19, 20)}
        S = combine(D, nat, kind)
        sperre = ueber_ketten(m) if kind == 'hull' else None
        for tn, gg in hmproj.project(m, g, comp, S, sperre=sperre).items():
            for t, v in gg.items():
                cur = grids.setdefault(tn, {}).get(t)
                grids[tn][t] = v if cur is None else np.maximum(cur, v)
    SIDES.clear()
    if not grids: return 'keine Zonen ' + ' '.join(info)
    # gesperrte Flaechen (ueber den Ketten) nach dem Glaetten nochmal leeren, sonst laeuft der Wert hinein
    sp = {tn: ndi.binary_dilation(gg.pop('sperre') > 0, iterations=3) for tn, gg in grids.items() if 'sperre' in gg}
    sm = {tn: {t: smooth(v) for t, v in gg.items()} for tn, gg in grids.items()}
    for tn, msk in sp.items():
        for t in (11, 18, 19, 20, 21, 22):
            if t in sm[tn]: sm[tn][t] = np.where(msk, 0, sm[tn][t])
    M = {}
    for gg in sm.values():
        for t, v in gg.items(): M[t] = max(M.get(t, 0), float(v.max()))
    I = {tn: {t: v / M[t] for t, v in gg.items() if M[t] > 0} for tn, gg in sm.items()}
    def tfn(fn, im, I=I):
        ii = I.get(fn.lower())
        k = fn.lower()
        return draw(im, ii, o=ORI.get(k), isl=ISL.get(k), mpp=MPP.get(k)) if ii else im
    skinbuild.build_skin(base, OUT, nat, folder, tfn)
    if n_eig: info.append('+%d geteilte Treffer' % n_eig)
    return 'ok ' + ' '.join(info)
