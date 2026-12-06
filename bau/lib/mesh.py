import struct, numpy as np
def sections(d):
    tsz, = struct.unpack_from('<I', d, len(d)-4); p = len(d)-4-tsz; off = 4; out = {}
    while p < len(d)-4:
        sz, = struct.unpack_from('<I', d, p); nl, = struct.unpack_from('<I', d, p+20)
        name = d[p+24:p+24+nl].decode(); out[name] = (off, sz)
        off += sz + ((4 - sz % 4) % 4); p += 24 + nl + ((4 - nl % 4) % 4)
    return out
def load(path):
    d = open(path, 'rb').read(); sec = sections(d)
    vo, vs = sec['vertices']
    if d[vo:vo+4] == b'BPVT':
        fmt = d[vo+68:vo+132].split(b'\0')[0].decode(); cnt, = struct.unpack_from('<I', d, vo+132); vstart = vo+136
    else:
        fmt = d[vo:vo+64].split(b'\0')[0].decode(); cnt, = struct.unpack_from('<I', d, vo+64); vstart = vo+68
    stride = (vs - (vstart - vo)) // cnt
    raw = np.frombuffer(d, dtype=np.uint8, count=cnt*stride, offset=vstart).reshape(cnt, stride)
    pos = raw[:, 0:12].copy().view('<f4').reshape(cnt, 3)
    uv = raw[:, 16:24].copy().view('<f4').reshape(cnt, 2)
    io, isz = sec['indices']
    ifmt = d[io:io+64].split(b'\0')[0].decode()
    icnt, ngr = struct.unpack_from('<II', d, io+64)
    dt = '<u4' if ifmt == 'list32' else '<u2'
    idx = np.frombuffer(d, dtype=dt, count=icnt, offset=io+72).astype(np.int64)
    gstart = io + 72 + icnt * (4 if dt == '<u4' else 2)
    groups = [struct.unpack_from('<IIII', d, gstart + 16*i) for i in range(ngr)]
    tris = []
    for si, npr, sv, nv in groups:
        tris.append(idx[si:si+npr*3].reshape(-1, 3))
    return dict(fmt=fmt, pos=pos, uv=uv, tris=np.concatenate(tris), stride=stride)
def havok_aabb(path, ref_min, ref_max, tol=0.6):
    h = open(path, 'rb').read(); best = None
    for i in range(0, len(h)-28, 4):
        a = struct.unpack_from('<3f', h, i); b = struct.unpack_from('<3f', h, i+16)
        if all(x < y for x, y in zip(a, b)) and all(abs(x-r) < tol for x, r in zip(a, ref_min)) and all(abs(x-r) < tol for x, r in zip(b, ref_max)):
            err = sum(abs(x-r) for x, r in zip(a+b, tuple(ref_min)+tuple(ref_max)))
            if best is None or err < best[0]: best = (err, a, b, i)
    return best
def decode_segment(seg, bmin, bmax):
    bmin = np.array(bmin); delta = (np.array(bmax) - bmin) / 255.0
    s = bmin + delta * np.array([(seg >> 16) & 255, (seg >> 24) & 255, (seg >> 32) & 255])
    e = bmin + delta * np.array([(seg >> 40) & 255, (seg >> 48) & 255, (seg >> 56) & 255])
    off = (e - s) * 0.01
    return s - off, e + off
def ray_hits(m, s, e):
    """return (t, triIndex, bary u, v) of first intersection of segment s->e with mesh"""
    P = m['pos']; T = m['tris']
    v0 = P[T[:,0]]; v1 = P[T[:,1]]; v2 = P[T[:,2]]
    d = e - s; e1 = v1 - v0; e2 = v2 - v0
    pv = np.cross(d, e2); det = (e1 * pv).sum(1)
    ok = np.abs(det) > 1e-9; inv = np.where(ok, 1.0/np.where(ok, det, 1), 0)
    tv = s - v0; u = (tv * pv).sum(1) * inv
    qv = np.cross(tv, e1); v = (d * qv).sum(1) * inv; t = (e2 * qv).sum(1) * inv
    hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t >= 0) & (t <= 1)
    if not hit.any(): return None
    i = np.where(hit)[0][np.argmin(t[hit])]
    return t[i], i, u[i], v[i]

def _load_set(d, sec, vname, iname):
    vo, vs = sec[vname]
    if d[vo:vo+4] == b'BPVT':
        cnt, = struct.unpack_from('<I', d, vo+132); vstart = vo+136
    else:
        cnt, = struct.unpack_from('<I', d, vo+64); vstart = vo+68
    stride = (vs - (vstart - vo)) // cnt
    raw = np.frombuffer(d, dtype=np.uint8, count=cnt*stride, offset=vstart).reshape(cnt, stride)
    pos = raw[:, 0:12].copy().view('<f4').reshape(cnt, 3)
    uv = raw[:, 16:24].copy().view('<f4').reshape(cnt, 2)
    io, isz = sec[iname]
    ifmt = d[io:io+64].split(b'\0')[0].decode()
    icnt, ngr = struct.unpack_from('<II', d, io+64)
    dt = '<u4' if ifmt == 'list32' else '<u2'
    idx = np.frombuffer(d, dtype=dt, count=icnt, offset=io+72).astype(np.int64)
    gstart = io + 72 + icnt * (4 if dt == '<u4' else 2)
    tris = []; gids = []
    for g in range(ngr):
        si, npr, sv, nv = struct.unpack_from('<IIII', d, gstart + 16*g)
        tris.append(idx[si:si+npr*3].reshape(-1, 3)); gids += [g] * npr
    return pos, uv, np.concatenate(tris), np.array(gids)

def load_multi(path):
    """all render sets merged; returns mesh dict plus per-triangle (setName, groupIndex)"""
    d = open(path, 'rb').read(); sec = sections(d)
    sets = []
    if 'vertices' in sec: sets.append(('vertices', 'vertices', 'indices'))
    for k in sec:
        if k.endswith('.vertices'): sets.append((k, k, k[:-9] + '.indices'))
    P = []; U = []; T = []; key = []; off = 0
    for name, vn, ixn in sets:
        if ixn not in sec: continue
        pos, uv, tris, gids = _load_set(d, sec, vn, ixn)
        P.append(pos); U.append(uv); T.append(tris + off); key += [(name, int(g)) for g in gids]; off += len(pos)
    return dict(pos=np.concatenate(P), uv=np.concatenate(U), tris=np.concatenate(T), key=key)
