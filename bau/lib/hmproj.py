import numpy as np
FACE_UV = {
    0: lambda q: (0.5 - q[:, 2], 0.5 - q[:, 1]),
    1: lambda q: (0.5 + q[:, 2], 0.5 - q[:, 1]),
    2: lambda q: (0.5 + q[:, 0], 0.5 + q[:, 2]),
    3: lambda q: (0.5 + q[:, 0], 0.5 - q[:, 2]),
    4: lambda q: (0.5 + q[:, 0], 0.5 - q[:, 1]),
    5: lambda q: (0.5 - q[:, 0], 0.5 - q[:, 1]),
}
def faces_of(n):
    a = np.abs(n)
    fx = (a[:, 0] > a[:, 1]) & (a[:, 0] > a[:, 2])
    fy = ~fx & (a[:, 1] > a[:, 2])
    f = np.where(fx, np.where(n[:, 0] >= 0, 0, 1), np.where(fy, np.where(n[:, 1] >= 0, 2, 3), np.where(n[:, 2] >= 0, 4, 5)))
    return f
def density(tex, b):
    # D/(64*64) gemaess Doku
    out = {}
    for t, W in tex.items():
        R = W.shape[1]; D = W.copy() * R * R
        D[0:2] *= b[1] * b[2]; D[2:4] *= b[0] * b[2]; D[4:6] *= b[0] * b[1]
        out[t] = D / (64 * 64)
    return out
def project(m, keys, comp, S, res=512, rng=None, sperre=None):
    """liefert {texname: {type: grid(res,res) max S}}
    sperre: (typen, fn(P, N) -> bool-Maske) - dort bekommen diese Typen nichts (z.B. Crew ueber den Ketten)"""
    rng = rng or np.random.default_rng(1)
    pos, uv, tris = m['pos'], m['uv'], m['tris']
    p0, p1, p2 = pos[tris[:, 0]], pos[tris[:, 1]], pos[tris[:, 2]]
    u0, u1, u2 = uv[tris[:, 0]], uv[tris[:, 1]], uv[tris[:, 2]]
    n = np.cross(p1 - p0, p2 - p0); ok = np.linalg.norm(n, axis=1) > 1e-12
    d1 = u1 - u0; d2 = u2 - u0
    A = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / 2 * res * res
    ns = np.clip(np.ceil(A * 3), 1, 3000).astype(int); ns[~ok] = 0
    ti = np.repeat(np.arange(len(tris)), ns)
    r1 = np.sqrt(rng.random(len(ti))); r2 = rng.random(len(ti))
    a, b_, c = 1 - r1, r1 * (1 - r2), r1 * r2
    P = p0[ti] * a[:, None] + p1[ti] * b_[:, None] + p2[ti] * c[:, None]
    U = u0[ti] * a[:, None] + u1[ti] * b_[:, None] + u2[ti] * c[:, None]
    F = faces_of(n[ti])
    q = (P - comp['c']) * comp['b']
    inside = np.all(np.abs(q) < 0.56, axis=1)
    q = np.clip(q, -0.5, 0.5)
    fu = np.zeros(len(ti)); fv = np.zeros(len(ti))
    for f in range(6):
        s = F == f
        if s.any():
            uu, vv = FACE_UV[f](q[s]); fu[s] = uu; fv[s] = vv
    tx = np.clip((U[:, 0] % 1) * res, 0, res - 1).astype(int); ty = np.clip((U[:, 1] % 1) * res, 0, res - 1).astype(int)
    gesperrt = None
    if sperre:
        N = n[ti] / (np.linalg.norm(n[ti], axis=1, keepdims=True) + 1e-12)
        gesperrt = sperre[1](P, N)
    out = {}
    tk = np.array([keys.get(k) or '' for k in m['key']], dtype=object)[ti]
    for tname in set(tk):
        if not tname: continue
        sel = (tk == tname) & inside
        if not sel.any(): continue
        g = {}
        for t, D in S.items():
            R = D.shape[1]
            x = np.minimum(R - 1, (fu[sel] * R).astype(int)); y = np.minimum(R - 1, (fv[sel] * R).astype(int))
            val = D[F[sel], y, x]
            if gesperrt is not None and t in sperre[0]: val = np.where(gesperrt[sel], 0, val)
            grid = np.zeros((res, res), np.float32)
            np.maximum.at(grid, (ty[sel], tx[sel]), val)
            g[t] = grid
        if gesperrt is not None:
            sg = np.zeros((res, res), np.float32)
            np.maximum.at(sg, (ty[sel], tx[sel]), gesperrt[sel].astype(np.float32))
            g['sperre'] = sg
        out[tname.lower()] = g
    return out
