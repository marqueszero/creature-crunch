"""Eixo: acha o meio de cada linha do original, de ponta a ponta, com a largura dela.

A régua diz quanta tinta há em cada ponto. Linha fraca ou picotada some quando se olha ponto por ponto;
seguida pelo eixo (o alto da crista da tinta), ela é uma linha só. Serve para desenhar e para conferir."""
import numpy as np
from numba import njit
from scipy import ndimage as ndi

S = .62                                                     # largura da lente, em pontos do original

def _unidade(s=S):
    """Curvatura da crista de uma linha reta de 1 ponto de largura, para ler largura direto da curvatura."""
    x = np.arange(-6, 7); z = np.zeros((13, 13)); z[6] = 1.
    return -ndi.gaussian_filter(z, s, order=(2, 0))[6, 6]
U = _unidade()

def crista(I, s=S):
    """Por ponto: força (largura aparente), direção ao longo e deslocamento até o eixo. I entre 0 e 1."""
    g = lambda o: ndi.gaussian_filter(I.astype(np.float64), s, order=o, mode='nearest')
    gy, gx, yy, xx, xy = g((1, 0)), g((0, 1)), g((2, 0)), g((0, 2)), g((1, 1))
    d = np.sqrt((xx - yy) ** 2 + 4 * xy * xy); l1 = .5 * (xx + yy - d); l2 = .5 * (xx + yy + d)   # l1 = a mais negativa
    a = .5 * np.arctan2(2 * xy, xx - yy) + np.pi / 2       # direção da maior; a outra é a de través
    nx, ny = np.cos(a), np.sin(a)
    t = -(gx * nx + gy * ny) / np.where(np.abs(l1) > 1e-6, l1, -1e-6)
    f = np.maximum(-l1, 0) / U
    return f, nx, ny, t, -l2 / np.minimum(l1, -1e-6)        # o último: 0 numa linha reta, perto de -1 num pingo

@njit(cache=True, fastmath=True)
def _liga(f, nx, ny, t, forte, fraco):
    """Pontos de eixo ligados em cadeias, sempre seguindo a direção. Devolve (x, y, largura) e os começos."""
    h, w = f.shape; vale = np.zeros((h, w), np.bool_)
    for y in range(h):
        for x in range(w): vale[y, x] = f[y, x] > fraco and abs(t[y, x] * nx[y, x]) <= .62 and abs(t[y, x] * ny[y, x]) <= .62
    usado = np.zeros((h, w), np.bool_)
    ordem = np.argsort(-f.ravel()); P = np.empty((h * w * 2 + 8, 3)); ini = [0]; q = 0
    A = np.empty((h * w + 4, 2), np.int64)
    for s in ordem:
        y0 = s // w; x0 = s % w
        if f[y0, x0] < forte: break
        if usado[y0, x0] or not vale[y0, x0]: continue
        usado[y0, x0] = True; n0 = 0
        for lado in (0, 1):
            y = y0; x = x0; dx = -ny[y, x]; dy = nx[y, x]
            if lado: dx = -dx; dy = -dy
            if lado:                                       # inverte o que já foi andado e segue do outro lado
                for i in range(n0 // 2):
                    a = A[i, 0]; b = A[i, 1]; A[i] = A[n0 - 1 - i]; A[n0 - 1 - i, 0] = a; A[n0 - 1 - i, 1] = b
                A[n0, 0] = y0; A[n0, 1] = x0; n0 += 1
            while True:
                m = 1e9; by = -1; bx = -1; px = x + t[y, x] * nx[y, x]; py = y + t[y, x] * ny[y, x]; fim = False
                for j in range(-1, 2):
                    for i in range(-1, 2):
                        if i == 0 and j == 0: continue
                        if i * dx + j * dy < .35 * np.hypot(i, j): continue
                        yy = y + j; xx = x + i
                        if yy < 0 or xx < 0 or yy >= h or xx >= w or not vale[yy, xx]: continue
                        ex = -ny[yy, xx]; ey = nx[yy, xx]; c = abs(ex * dx + ey * dy)
                        if c < .45: continue
                        qx = xx + t[yy, xx] * nx[yy, xx] - px; qy = yy + t[yy, xx] * ny[yy, xx] - py
                        e = np.hypot(qx, qy) + 1.2 * np.arccos(min(c, 1.0)) - .3 * min(f[yy, xx], 1.0)
                        if e < m: m = e; by = yy; bx = xx
                if by < 0: break
                fim = usado[by, bx]
                A[n0, 0] = by; A[n0, 1] = bx; n0 += 1
                if fim: break                              # encostou noutra linha: chega até ela e para
                usado[by, bx] = True
                ex = -ny[by, bx]; ey = nx[by, bx]
                if ex * dx + ey * dy < 0: ex = -ex; ey = -ey
                dx = .4 * dx + .6 * ex; dy = .4 * dy + .6 * ey; y = by; x = bx
                if n0 >= h * w: break
        for i in range(n0):
            if q >= len(P): break
            y = A[i, 0]; x = A[i, 1]; P[q, 0] = x + t[y, x] * nx[y, x]; P[q, 1] = y + t[y, x] * ny[y, x]; P[q, 2] = f[y, x]; q += 1
        # quem está colado de lado na linha já foi contado por ela
        for i in range(n0):
            y = A[i, 0]; x = A[i, 1]; k = 1 if abs(nx[y, x]) > .38 else 0; l = 1 if abs(ny[y, x]) > .38 else 0
            sx = (1 if nx[y, x] > 0 else -1) * k; sy = (1 if ny[y, x] > 0 else -1) * l
            for u in (-1, 1):
                yy = y + u * sy; xx = x + u * sx
                if 0 <= yy < h and 0 <= xx < w and abs(nx[yy, xx] * nx[y, x] + ny[yy, xx] * ny[y, x]) > .8: usado[yy, xx] = True
        ini.append(q)
        if q >= len(P): break
    return P[:q], np.array(ini)

def _pintas(c, redondo, alcance=4):
    """Pintas em fila (dado, sarda) não são uma linha: corta onde a tinta some por mais de um ponto entre dois trechos fortes."""
    v = c[:, 2]; n = len(v)
    if n < 5: return [c]
    esq = np.array([v[max(i - alcance, 0):i + 1].max() for i in range(n)]); dir_ = np.array([v[i:i + alcance + 1].max() for i in range(n)])
    vale = np.r_[False, (v < .42 * np.minimum(esq, dir_)) & (np.minimum(esq, dir_) > .55), False]
    # dois topos redondos com um vale raso entre eles também são duas pintas
    R = lambda i, j: (redondo[max(i, 0):j] & (v[max(i, 0):j] > .6)).any()
    if redondo.sum() >= 2: vale[1:-1] |= np.array([v[i] < .72 * min(esq[i], dir_[i]) and R(i - alcance, i) and R(i + 1, i + 1 + alcance) for i in range(n)])
    q = np.diff(vale.astype(int)); o = []; k = 0
    for a, b in zip(np.nonzero(q > 0)[0], np.nonzero(q < 0)[0]):
        if b - a >= 2 or redondo.sum() >= 2: o.append(c[k:a]); k = b
    return [z for z in o + [c[k:]] if len(z)]

def linhas(I, forte=.24, fraco=.11, menor=1.4):
    """Lista de eixos (n×3: x, y, largura) em pontos do original, origem no canto da imagem."""
    f, nx, ny, t, r = crista(I)
    p, ini = _liga(f, nx, ny, t, forte, fraco); o = []
    for a, b in zip(ini[:-1], ini[1:]):
        c = p[a:b].copy(); c[:, :2] += .5
        red = r[np.clip(np.floor(c[:, 1]).astype(int), 0, I.shape[0] - 1), np.clip(np.floor(c[:, 0]).astype(int), 0, I.shape[1] - 1)] < -.55
        for c in _pintas(c, red):
            if len(c) < 2 or np.hypot(*np.diff(c[:, :2], axis=0).T).sum() < menor: continue
            o.append(c)
    return o

def alisa(c, passo=.25, sig=.8):
    """Reamostra a passo igual e alisa posição e largura, com as pontas no lugar."""
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))]
    k = np.r_[True, np.diff(s) > 1e-6]; c = c[k]; s = s[k]
    n = max(int(np.ceil(s[-1] / passo)), 2) + 1; u = np.linspace(0, s[-1], n); q = np.stack([np.interp(u, s, c[:, i]) for i in range(3)], 1)
    m = max(int(3 * sig / passo), 1); m = min(m, n - 1)
    e = np.vstack([2 * q[0] - q[m:0:-1], q, 2 * q[-1] - q[-2:-m - 2:-1]]); e[:, 2] = np.r_[q[m:0:-1, 2], q[:, 2], q[-2:-m - 2:-1, 2]]
    z = ndi.gaussian_filter1d(e, sig / passo, axis=0)[m:m + n]; z[0, :2] = q[0, :2]; z[-1, :2] = q[-1, :2]
    return z

def fita(c, ponta=.45, fino=.16):
    """Eixo com largura → contorno fechado, de ponta redonda e afinada."""
    p = c[:, :2]; w = np.maximum(c[:, 2], fino) / 2
    u = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; d = np.minimum(u, u[-1] - u)
    w = w * (ponta + (1 - ponta) * np.clip(d / .9, 0, 1) ** .7)
    t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; n = np.column_stack([-t[:, 1], t[:, 0]])
    a = np.linspace(-np.pi / 2, np.pi / 2, 7)[1:-1]
    cap = lambda q, t, n, r: q + r * (np.cos(a)[:, None] * t - np.sin(a)[:, None] * n)
    return np.vstack([p + n * w[:, None], cap(p[-1], t[-1], n[-1], w[-1]), (p - n * w[:, None])[::-1], cap(p[0], -t[0], -n[0], w[0])])
