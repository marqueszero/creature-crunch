"""Enlarge painted backgrounds 4.5× with firm brush edges, round spatters and paint grain at the new scale."""
import numpy as np
from numba import njit, prange
from scipy import ndimage as ndi
from PIL import Image
import traco

F = 6

@njit(cache=True, fastmath=True, parallel=True)
def _pincel3(c, ang, coe, f, r, longo, curto, iso, saida):
    H, W = ang.shape; h, w, K = c.shape
    for y in prange(H):
        s = np.zeros(K)
        for x in range(W):
            k = coe[y, x]; k = k * k
            sl = iso + (longo - iso) * k; sc = iso + (curto - iso) * k
            ca = np.cos(ang[y, x]); sa = np.sin(ang[y, x]); il = .5 / (sl * sl); ic = .5 / (sc * sc)
            py = (y + .5) / f - .5; px = (x + .5) / f - .5; iy = int(np.floor(py + .5)); ix = int(np.floor(px + .5))
            s[:] = 0; n = 0.0
            for j in range(iy - r, iy + r + 1):
                dy = j - py; jj = min(max(j, 0), h - 1)
                for i in range(ix - r, ix + r + 1):
                    dx = i - px; l = dx * ca + dy * sa; t = dy * ca - dx * sa; e = l * l * il + t * t * ic
                    if e > 4: continue
                    ii = min(max(i, 0), w - 1); p = np.exp(-e); n += p
                    for q in range(K): s[q] += p * c[jj, ii, q]
            for q in range(K): saida[y, x, q] = s[q] / n

@njit(cache=True, fastmath=True, parallel=True)
def _firma(u, g, passo, voltas):
    """Sharpen edges under guidance from brightness g. Push each pixel toward its own side while staying within
    the local range (shock filter)."""
    H, W, K = u.shape; v = u.copy()
    for _ in range(voltas):
        for y in prange(1, H - 1):
            for x in range(1, W - 1):
                gx = (g[y, x + 1] - g[y, x - 1]) * .5; gy = (g[y + 1, x] - g[y - 1, x]) * .5; n = gx * gx + gy * gy
                if n < 1e-3: continue
                s = (g[y, x + 1] + g[y, x - 1] - 2 * g[y, x]) * gx * gx + (g[y + 1, x] + g[y - 1, x] - 2 * g[y, x]) * gy * gy + \
                    .5 * (g[y + 1, x + 1] + g[y - 1, x - 1] - g[y + 1, x - 1] - g[y - 1, x + 1]) * gx * gy
                s = -s / n                          # positive values brighten the light side, negative values darken the dark side
                s = max(min(s * 1.5, 1.0), -1.0) * min(np.sqrt(n) / 1.2, 1.0)
                r = np.sqrt(n); ux = gx / r; uy = gy / r
                fx = x + ux * np.sign(s); fy = y + uy * np.sign(s)
                x0 = int(fx); y0 = int(fy); tx = fx - x0; ty = fy - y0
                if x0 < 0 or y0 < 0 or x0 >= W - 1 or y0 >= H - 1: continue
                for q in range(K):
                    z = (1 - ty) * ((1 - tx) * u[y0, x0, q] + tx * u[y0, x0 + 1, q]) + ty * ((1 - tx) * u[y0 + 1, x0, q] + tx * u[y0 + 1, x0 + 1, q])
                    v[y, x, q] = u[y, x, q] + passo * abs(s) * (z - u[y, x, q])
        u, v = v, u
        for y in prange(H):
            for x in range(W): g[y, x] = .3 * u[y, x, 0] + .59 * u[y, x, 1] + .11 * u[y, x, 2]
    return u

def caixa3(u, f): return np.stack([traco.caixa(u[..., k], f) for k in range(u.shape[-1])], -1)

def luz(a): return a @ np.array([.3, .59, .11], np.float32)

def sobe(im, semente=7, f=F, voltas=6, grao=1.0):
    a = im.astype(np.float32); h, w = a.shape[:2]
    # separate structure (shapes, edges, spatters) from fine paint grain
    base = np.stack([ndi.median_filter(a[..., k], 3) for k in range(3)], -1)
    dif = a - base; forte = np.clip((np.abs(luz(dif)) - 9) / 14, 0, 1)[..., None]
    est = base + dif * forte; fino = a - est
    # measure direction from brightness and color together
    Y = luz(est) + .5 * (est[..., 0] - est[..., 2]) * .5
    ang, coe = traco.direcao(Y / 255, f, sd=.7, si=1.6)
    # stretch along real edges and keep directionless patches round
    gm = np.hypot(ndi.gaussian_filter(Y, .8, order=(0, 1)), ndi.gaussian_filter(Y, .8, order=(1, 0)))
    coe = coe * np.clip(traco.amplia(ndi.maximum_filter(gm, 3), f) / 14, 0, 1)
    c = est.copy(); u = np.empty((h * f, w * f, 3), np.float32)
    for v in range(voltas):
        _pincel3(c, ang, coe, f, 6, 2.8, .40, .46, u)
        if v < voltas - 1: c += .9 * (est - caixa3(u, f))
    u = _firma(u, luz(u), .45, 10)
    e = est - caixa3(u, f)
    u += np.stack([traco.amplia(e[..., k], f) for k in range(3)], -1) * .45
    # add two finer octaves to the enlarged original grain, matching its local strength
    r = np.random.default_rng(semente)
    G = np.stack([traco.amplia(fino[..., k] * 1.5, f) for k in range(3)], -1)
    forca = np.sqrt(ndi.gaussian_filter(luz(fino) ** 2, 2.5)); forca = traco.amplia(np.minimum(forca, 9), f)
    H, L = h * f, w * f; n = 0
    for s, p in ((f * .28, .6), (f * .13, .7)):
        q = ndi.gaussian_filter(r.standard_normal((H, L)).astype(np.float32), (s * 1.0, s * 1.25)); n = n + p * q / q.std()
    tom = u / np.maximum(luz(u)[..., None], 12)            # grain modulates the brightness of the underlying color
    return np.clip(u + G + grao * (n * forca)[..., None] * np.clip(tom, .3, 2.2), 0, 255)

def final(u, e=4.5, f=F):
    H, W = int(u.shape[0] / f * e), int(u.shape[1] / f * e)
    return np.stack([np.asarray(Image.fromarray(u[..., k]).resize((W, H), Image.BOX if e < f else 3)) for k in range(3)], -1)
