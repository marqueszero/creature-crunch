"""Trace a field as smooth closed vector curves and rasterize them at any size with exact coverage."""
import numpy as np
from numba import njit

@njit(cache=True)
def _segue(phi):
    """Trace the zero level with marching squares, always keeping the interior (phi>0) on the left. Return
    points and start indices."""
    H, W = phi.shape
    # horizontal edge h(y,x) joins (y,x) to (y,x+1). Vertical v(y,x) joins (y,x) to (y+1,x).
    N = H * W
    prox = np.full(2 * N, -1, np.int64)
    def eh(y, x): return y * W + x
    def ev(y, x): return N + y * W + x
    for y in range(H - 1):
        for x in range(W - 1):
            a = phi[y, x] > 0; b = phi[y, x + 1] > 0; c = phi[y + 1, x + 1] > 0; d = phi[y + 1, x] > 0
            k = a * 1 + b * 2 + c * 4 + d * 8
            if k == 0 or k == 15: continue
            T, R, B, L = eh(y, x), ev(y, x + 1), eh(y + 1, x), ev(y, x)
            if k == 1: prox[T] = L
            elif k == 2: prox[R] = T
            elif k == 3: prox[R] = L
            elif k == 4: prox[B] = R
            elif k == 6: prox[B] = T
            elif k == 7: prox[B] = L
            elif k == 8: prox[L] = B
            elif k == 9: prox[T] = B
            elif k == 11: prox[R] = B
            elif k == 12: prox[L] = R
            elif k == 13: prox[T] = R
            elif k == 14: prox[L] = T
            else:
                m = phi[y, x] + phi[y, x + 1] + phi[y + 1, x + 1] + phi[y + 1, x] > 0
                if k == 5:
                    if m: prox[T] = R; prox[B] = L
                    else: prox[T] = L; prox[B] = R
                else:
                    if m: prox[R] = B; prox[L] = T
                    else: prox[R] = T; prox[L] = B
    n = (prox >= 0).sum()
    pts = np.empty((n, 2), np.float64); ini = [0]; q = 0
    for s in range(2 * N):
        if prox[s] < 0: continue
        e = s
        while prox[e] >= 0:
            if e < N:
                y = e // W; x = e % W; a = phi[y, x]; b = phi[y, x + 1]
                pts[q, 0] = x + a / (a - b); pts[q, 1] = y
            else:
                y = (e - N) // W; x = (e - N) % W; a = phi[y, x]; b = phi[y + 1, x]
                pts[q, 0] = x; pts[q, 1] = y + a / (a - b)
            q += 1; f = prox[e]; prox[e] = -1; e = f
        ini.append(q)
    return pts[:q], np.array(ini)

@njit(cache=True, fastmath=True)
def _firma(p, passo, sig, tol, solta):
    """Resample a closed curve evenly and smooth jitter below tol. Preserve deviations above
    solta as part of the shape."""
    n = len(p); s = np.zeros(n + 1)
    for i in range(n):
        j = (i + 1) % n
        s[i + 1] = s[i] + np.hypot(p[j, 0] - p[i, 0], p[j, 1] - p[i, 1])
    L = s[n]; m = max(int(L / passo), 8); q = np.empty((m, 2)); k = 0
    for i in range(m):
        t = L * i / m
        while s[k + 1] < t: k += 1
        u = (t - s[k]) / max(s[k + 1] - s[k], 1e-9); j = (k + 1) % n
        q[i, 0] = p[k, 0] + u * (p[j, 0] - p[k, 0]); q[i, 1] = p[k, 1] + u * (p[j, 1] - p[k, 1])
    if L < 4 * sig: return q
    h = L / m; r = int(3 * sig / h); 
    if 2 * r + 1 > m: r = (m - 1) // 2
    ker = np.exp(-.5 * ((np.arange(2 * r + 1) - r) * h / sig) ** 2); ker /= ker.sum()
    def media(z):
        o = np.zeros_like(z)
        for i in range(m):
            for a in range(2 * r + 1):
                j = (i + a - r) % m; o[i, 0] += ker[a] * z[j, 0]; o[i, 1] += ker[a] * z[j, 1]
        return o
    g = media(q); g2 = media(g)
    lis = 2 * g - g2                        # smooth without shrinking
    d = np.sqrt((lis[:, 0] - q[:, 0]) ** 2 + (lis[:, 1] - q[:, 1]) ** 2)
    w = np.zeros((m, 2)); 
    for i in range(m):
        w[i, 0] = min(max((solta - d[i]) / (solta - tol), 0.0), 1.0)
    # avoid partial smoothing next to corners
    rr = max(int(.6 * sig / h), 1); w2 = np.zeros((m, 2))
    for i in range(m):
        v = 1.0
        for a in range(-rr, rr + 1): v = min(v, w[(i + a) % m, 0])
        w2[i, 0] = v
    w = media(w2)
    for i in range(m):
        q[i, 0] += w[i, 0] * (lis[i, 0] - q[i, 0]); q[i, 1] += w[i, 0] * (lis[i, 1] - q[i, 1])
    return q

def curvas(phi, f, passo=.25, sig=1.25, tol=.10, solta=.30, menor=0.22, firme=True):
    """List closed curves in original points from the image corner. menor sets the minimum area."""
    z = np.pad(phi.astype(np.float64), 1, constant_values=-9.); z[z == 0] = 1e-6
    p, ini = _segue(z)
    p = (p - 1 + .5) / f
    out = []
    for a, b in zip(ini[:-1], ini[1:]):
        c = p[a:b]
        if len(c) < 4: continue
        if menor and abs(area(c)) < menor: continue
        out.append(_firma(c, passo, sig, tol, solta) if firme else c)
    return out

def area(c):
    x, y = c[:, 0], c[:, 1]
    return .5 * float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))

@njit(cache=True, fastmath=True)
def _linha(A, x0, y0, x1, y1):
    H, W = A.shape; W -= 1
    if y0 == y1: return
    d = 1.0
    if y0 > y1: x0, y0, x1, y1 = x1, y1, x0, y0; d = -1.0
    dxdy = (x1 - x0) / (y1 - y0)
    if y0 < 0: x0 -= y0 * dxdy; y0 = 0.0
    x = x0
    for y in range(int(y0), min(H, int(np.ceil(y1)))):
        dy = min(y + 1.0, y1) - max(float(y), y0)
        if dy <= 0: continue
        xn = x + dxdy * dy; D = d * dy
        a, b = (x, xn) if x < xn else (xn, x)
        a = min(max(a, 0.0), float(W)); b = min(max(b, 0.0), float(W))
        af = np.floor(a); ai = int(af); bc = np.ceil(b); bi = int(bc)
        if bi <= ai + 1:
            m = .5 * (a + b) - af
            A[y, ai] += D - D * m
            if ai + 1 <= W: A[y, ai + 1] += D * m
        else:
            s = 1.0 / (b - a); f0 = a - af; a0 = .5 * s * (1 - f0) ** 2; f1 = b - bc + 1; am = .5 * s * f1 * f1
            A[y, ai] += D * a0
            if bi == ai + 2: A[y, ai + 1] += D * (1 - a0 - am)
            else:
                a1 = s * (1.5 - f0); A[y, ai + 1] += D * (a1 - a0)
                for i in range(ai + 2, bi - 1): A[y, i] += D * s
                a2 = a1 + (bi - ai - 3) * s; A[y, bi - 1] += D * (1 - a2 - am)
            A[y, bi] += D * am
        x = xn

@njit(cache=True, fastmath=True)
def _pinta(A, p, e):
    n = len(p)
    for i in range(n):
        j = (i + 1) % n; _linha(A, p[i, 0] * e, p[i, 1] * e, p[j, 0] * e, p[j, 1] * e)

def pinta(cs, h, w, escala=4.5):
    """Exact coverage from 0 to 1 for an h×w pixel grid."""
    A = np.zeros((h, w + 1), np.float64)
    for c in cs: _pinta(A, c, escala)
    return np.clip(np.abs(np.cumsum(A, 1)[:, :w]), 0, 1).astype(np.float32)

def svg_d(cs, casas=2):
    """Convert Catmull-Rom to a Bézier SVG path using every third point (0.75 original points)."""
    o = []
    for c in cs:
        q = c[::3] if len(c) > 24 else c
        a, b, d = np.roll(q, 1, 0), np.roll(q, -1, 0), np.roll(q, -2, 0)
        c1 = q + (b - a) / 6; c2 = b - (d - q) / 6
        s = f'M{q[0,0]:.{casas}f} {q[0,1]:.{casas}f}'
        for u, v, z in zip(c1, c2, b): s += 'C' + ' '.join(f'{t:.{casas}f}' for t in (*u, *v, *z))
        o.append(s + 'Z')
    return ''.join(o)
