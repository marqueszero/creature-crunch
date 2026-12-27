"""Measure lost and added detail, differences at 1× and jitter between frames."""
import numpy as np
from scipy import ndimage as ndi

def reduz(out, h, w, e=4.5):
    """Area-average the new RGBA image down to original size in premultiplied 0–1 values."""
    a = out.astype(np.float64) / 255; a[..., :3] *= a[..., 3:]
    def M(n, N):
        m = np.zeros((n, N))
        for i in range(n):
            x0, x1 = i * e, min((i + 1) * e, N)
            for k in range(int(x0), min(int(np.ceil(x1)), N)): m[i, k] = min(k + 1, x1) - max(k, x0)
        return m / np.maximum(m.sum(1, keepdims=True), 1e-9)
    return np.einsum('ij,jkc,lk->ilc', M(h, a.shape[0]), a, M(w, a.shape[1]), optimize=True)

def premul(im):
    a = im.astype(np.float64) / 255; a[..., :3] *= a[..., 3:]; return a

def fidelidade(im, out):
    a = premul(im); b = reduz(out, *im.shape[:2]); d = np.abs(a - b).max(-1); v = a[..., 3] > .02
    return dict(media=float(d[v].mean()) if v.any() else 0., muito=float((d[v] > .3).mean()) if v.any() else 0., d=d)

def fraco(im, out):
    """Return an h×w mask of missing low-contrast strokes or texture (6–45 out of 255) away from ink."""
    v = premul(im) * 255; d = np.abs(reduz(out, *im.shape[:2]) * 255 - v).max(-1); f = (ndi.maximum_filter(v, (5, 5, 1)) - ndi.minimum_filter(v, (5, 5, 1))).max(-1)
    return (v[..., 3] > 250) & (f >= 6) & (f <= 45) & (d > 8), f

def errados(im, out, limite=.2, minimo=5):
    """Connected regions with different colors at 1× as (points, x, y), largest first."""
    d = np.abs(premul(im) - reduz(out, *im.shape[:2])).max(-1); L, n = ndi.label(d > limite, np.ones((3, 3)))
    if not n: return []
    q = np.bincount(L.ravel())[1:]; C = ndi.center_of_mass(d > limite, L, range(1, n + 1))
    return sorted([(int(q[i]), int(C[i][1]), int(C[i][0])) for i in range(n) if q[i] >= minimo], reverse=True)

def _conta(a, tem, outro, minimo):
    """Find connected components of a and those unmatched in outro (other image) with less than
    half their area overlapping."""
    L, n = ndi.label(tem, np.ones((3, 3)))
    if not n: return 0, []
    q = range(1, n + 1); area = ndi.sum(a, L, q); par = ndi.sum(np.minimum(a, outro), L, q); C = ndi.center_of_mass(tem, L, q)
    v = [i for i in range(n) if area[i] >= minimo]
    return len(v), [(round(float(area[i]), 1), int(C[i][1]), int(C[i][0])) for i in v if par[i] < .5 * area[i]]

def interrompidas(im, out, d, e=4.5, folga=.5, buraco=.5):
    """Follow each original stroke's centerline end to end. Report missing ink in the
    new art as (gap size, x, y)."""
    import eixo
    W = d['W']; h, w = W.shape[:2]; I = np.clip(W[..., 0], 0, 1); o = out.astype(int); tin = np.asarray(d['tinta'])
    perto = np.abs(d['pal'][:, :3] - tin).max(1).min() if len(d['pal']) else 255      # ignore nearly black boots when tracing lines
    T = (o[..., 3] > 110) & (np.abs(o[..., :3] - tin).max(-1) < min(90, .55 * perto))
    L = ndi.distance_transform_edt(~T) / e; r = []
    for c in eixo.linhas(I, forte=.4, fraco=.2, menor=3):
        z = eixo.alisa(c, .25, .4); v = ndi.map_coordinates(L, [z[:, 1] * e - .5, z[:, 0] * e - .5], order=1, mode='nearest') > folga
        v[:2] = v[-2:] = False                              # tips taper but the middle must stay intact
        q = np.diff(np.r_[0, v.astype(int), 0]); 
        for a, b in zip(np.nonzero(q > 0)[0], np.nonzero(q < 0)[0]):
            if (b - a) * .25 >= buraco: m = (a + b) // 2; r.append((round((b - a) * .25, 2), round(float(z[m, 0]), 1), round(float(z[m, 1]), 1)))
    return sorted(r, reverse=True)

def pecas(im, out, d):
    """Match every original stroke and color patch to the same color and position in the new
    art, then check the reverse.
    Allow half a point of displacement because smooth curves cut across pixel steps."""
    import contorno
    h, w = im.shape[:2]; W = np.clip(d['W'], 0, 1)
    b = reduz(out, h, w); a = premul(im)
    t0 = W[..., 0]; t1 = contorno.pinta(d['curvas'], h, w, 1.0)
    folga = lambda z: np.maximum(z, .7 * ndi.maximum_filter(z, footprint=[[0, 1, 0], [1, 1, 1], [0, 1, 0]]))
    n, sumiu = _conta(t0, t0 > .3, folga(t1), .5); m, nasceu = _conta(t1, t1 > .3, folga(t0), .5)
    r = dict(tracos=n, tracos_novo=m, sumiu=[('traço', *x) for x in sumiu], nasceu=[('traço', *x) for x in nasceu], regioes=0)
    igual = (np.abs(a - b).max(-1) < .16).astype(float)
    for k in range(2, W.shape[2]):
        c = W[..., k]
        if c.sum() < .5: continue
        n, s = _conta(c, c > .5, folga(np.where(igual > 0, 1., 0.)), 1.0)
        r['regioes'] += n; cor = '#%02x%02x%02x' % tuple(int(v) for v in d['cheia'][k - 2][:3]); r['sumiu'] += [(cor, *x) for x in s]
    return r
