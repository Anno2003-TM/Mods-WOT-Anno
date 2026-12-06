"""Prueft, wo die Symbole eines gebauten Panzers auf dem 3D-Modell landen (z.B. Crew ueber den Ketten)."""
import sys, os, json, numpy as np
LIB = sys.argv[1]; sys.path.insert(0, LIB)
import hz_core, mesh, hmmod
from PIL import Image
REC = []; CUR = {}
_draw = hz_core.draw; _paste = hz_core.paste; _sg = hz_core.shell_group; _pwh = hz_core.paste_wh
def draw(im, I, **kw):
    CUR['W'], CUR['H'] = im.size; return _draw(im, I, **kw)
def paste(out, n, cx, cy, h, k=0, mir=False):
    REC.append((CUR['tex'], n, cx / CUR['W'], cy / CUR['H'])); return _paste(out, n, cx, cy, h, k, mir)
def shell_group(out, cx, cy, *a, **k):
    REC.append((CUR['tex'], 'ammo', cx / CUR['W'], cy / CUR['H'])); return _sg(out, cx, cy, *a, **k)
hz_core.draw = draw; hz_core.paste = paste; hz_core.shell_group = shell_group
import skinbuild
_bs = skinbuild.build_skin
def build_skin(base, OUT, nat, folder, tfn):
    lod = os.path.join(base, 'normal', 'lod0'); seen = set()
    for f in sorted(os.listdir(lod)):
        if f.endswith('.visual_processed') and f.startswith(('Hull', 'Turret')):
            for t in hz_core.group_textures(os.path.join(lod, f)).values():
                if t in seen or not t.lower().endswith('_am.dds'): continue
                seen.add(t); CUR['tex'] = t.lower(); tfn(t, Image.new('RGB', (1024, 1024)))
skinbuild.build_skin = build_skin; hz_core.skinbuild.build_skin = build_skin

def uv_to_3d(m, keys, tex, u, v):
    tk = [keys.get(k, '').lower() for k in m['key']]
    sel = np.array([t == tex for t in tk])
    if not sel.any(): return []
    T = m['tris'][sel]; U = m['uv'] % 1.0; P = m['pos']
    a, b, c = U[T[:, 0]], U[T[:, 1]], U[T[:, 2]]
    v0 = b - a; v1 = c - a; v2 = np.array([u, v]) - a
    d00 = (v0*v0).sum(1); d01 = (v0*v1).sum(1); d11 = (v1*v1).sum(1); d20 = (v2*v0).sum(1); d21 = (v2*v1).sum(1)
    den = d00*d11 - d01*d01; ok = np.abs(den) > 1e-14
    den = np.where(ok, den, 1)
    bv = (d11*d20 - d01*d21) / den; bw = (d00*d21 - d01*d20) / den; bu = 1 - bv - bw
    inside = ok & (bu >= -1e-4) & (bv >= -1e-4) & (bw >= -1e-4)
    if not inside.any():
        # naechstes Dreieck (Mittelpunkt)
        cen = (a + b + c) / 3; i = np.argmin(((cen - [u, v])**2).sum(1)); bu, bv, bw = 1/3, 1/3, 1/3; idx = [i]
    else: idx = np.where(inside)[0]
    out = []
    for i in idx:
        t = T[i]; p = P[t[0]]*bu[i] + P[t[1]]*bv[i] + P[t[2]]*bw[i] if np.ndim(bu) else (P[t[0]]+P[t[1]]+P[t[2]])/3
        n = np.cross(P[t[1]]-P[t[0]], P[t[2]]-P[t[0]]); n = n / (np.linalg.norm(n) + 1e-12)
        out.append((p, n))
    return out

def run(nat, folder, hf, base, outdir):
    REC.clear()
    r = hz_core.build_tank(nat, folder, hf, base, outdir)
    lod = os.path.join(base, 'normal', 'lod0')
    cy_top = 0
    parts = [f[:-len('.primitives_processed')] for f in sorted(os.listdir(lod)) if f.endswith('.primitives_processed') and f.startswith(('Hull', 'Turret'))]
    PM = {pn: (mesh.load_multi(os.path.join(lod, pn + '.primitives_processed')), hz_core.group_textures(os.path.join(lod, pn + '.visual_processed'))) for pn in parts}
    hz = PM['Hull'][0]['pos'][:, 2]
    hp = PM['Hull'][0]['pos']; y0, y1 = hp[:, 1].min(), hp[:, 1].max(); global BW
    BW = float(np.percentile(np.abs(hp[hp[:, 1] < y0 + 0.15*(y1-y0)][:, 0]), 95)); inner = BW
    res = []
    for tex, n, u, v in REC:
        hits = []
        for pn, (mm, kk) in PM.items():
            for p, nn in uv_to_3d(mm, kk, tex, u, v): hits.append((pn, p, nn))
        if not hits: res.append((tex, n, None, 'kein Treffer')); continue
        pn, p, nn = hits[0]
        flag = 'TURM: ' + n if pn.startswith('Turret') and n in ('driver', 'radio', 'engine') else ''
        if pn == 'Hull' and abs(p[0]) > BW + 0.05 and (nn[1] > 0.6 or abs(nn[2]) > 0.6) and n not in ('ammo', 'fire'):
            flag = 'UEBER KETTE'
        res.append((pn, len(hits), tex, n, [round(float(x), 2) for x in p], flag, [round(float(x), 2) for x in nn]))
    return r, dict(inner=round(inner, 2), track_top=round(cy_top, 2), hull_z=(round(float(hz.min()), 2), round(float(hz.max()), 2))), res

if __name__ == '__main__':
    nat, folder, hf, base, outdir = sys.argv[2:7]
    r, info, res = run(nat, folder, hf, base, outdir)
    print(r, info)
    for x in res: print(x)
