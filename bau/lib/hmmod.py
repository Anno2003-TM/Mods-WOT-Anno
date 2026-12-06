import zlib, struct, numpy as np, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import pb
ALLOWED = set(range(10, 24))
def _vec(b):
    v = [0.0]*3
    for f, w, x in pb.fields(b):
        if f in (1, 2, 3): v[f-1] = struct.unpack('<f', x)[0]
    return np.array(v)
def _packed_u32(chunks):
    out = []
    for c in chunks:
        if isinstance(c, int): out.append(c); continue
        i = 0
        while i < len(c):
            r = 0; s = 0
            while True:
                b = c[i]; i += 1; r |= (b & 127) << s; s += 7
                if b < 128: break
            out.append(r)
    return np.array(out, np.float64)
def _packed_f32(chunks):
    a = []
    for c in chunks:
        if isinstance(c, (bytes, bytearray)): a.append(np.frombuffer(c, '<f4'))
    return np.concatenate(a).astype(np.float64)
def load(path):
    d = zlib.decompress(open(path, 'rb').read())
    comps = {'hull': [], 'turret': [], 'gun': []}
    for fn, wt, v in pb.fields(d):
        kind = {2: 'hull', 3: 'turret', 4: 'gun'}.get(fn)
        if not kind: continue
        mid = 0; c = None; b = None; tex = {}
        for f, w, x in pb.fields(v):
            if f == 1: mid = x
            elif f == 2: c = _vec(x)
            elif f == 3: b = _vec(x)
            elif f == 4:
                t = 0; r = 0; cnt = []; wps = []
                for ff, ww, xx in pb.fields(x):
                    if ff == 1: t = xx
                    elif ff == 2: r = xx
                    elif ff == 30: cnt.append(xx)
                    elif ff == 34: wps.append(xx)
                if t not in ALLOWED or not r: continue
                C = _packed_f32(cnt); WP = _packed_u32(wps)
                if len(C) != 6*r*r or len(WP) != 6*r*r: continue
                tex[t] = (C * WP / 10).reshape(6, r, r)
        comps[kind].append(dict(id=mid, c=c, b=b, tex=tex))
    return comps
