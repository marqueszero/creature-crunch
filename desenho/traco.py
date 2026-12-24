"""Traço: acha as curvas em alta que, reduzidas, devolvem a régua.

Um campo liso em malha de F por ponto. Onde o original tem linha, o campo é
esticado ao longo dela (pincel comprido na direção do traço, estreito de través),
e as voltas acertam a largura até a tinta reduzida bater com a do original."""
import numpy as np
from numba import njit, prange
from scipy import ndimage as ndi

F = 6
R = 3                       # alcance do pincel, em pontos do original

def caixa(u, f=F):
    h, w = u.shape
    return u.reshape(h // f, f, w // f, f).mean((1, 3))

def _base(n, f):
    x = (np.arange(n * f) + .5) / f - .5; i = np.floor(x).astype(int); t = x - i
    B = np.stack([(1 - t) ** 3, 3 * t ** 3 - 6 * t ** 2 + 4, -3 * t ** 3 + 3 * t ** 2 + 3 * t + 1, t ** 3], 0) / 6
    M = np.zeros((n * f, n), np.float32)
    for k in range(4): np.add.at(M, (np.arange(n * f), np.clip(i - 1 + k, 0, n - 1)), B[k])
    return M

def amplia(c, f=F):
    """B-spline: suave por construção."""
    return _base(c.shape[0], f) @ c.astype(np.float32) @ _base(c.shape[1], f).T

def direcao(I, f=F, sd=.55, si=1.0):
    """Direção do traço em cada ponto da malha e o quanto ela é certa (0 a 1)."""
    g = ndi.gaussian_filter(np.pad(I, 2, mode='edge').astype(np.float32), .35)[2:-2, 2:-2]
    a = amplia(g, f)
    gx = ndi.gaussian_filter(a, sd * f, order=(0, 1)); gy = ndi.gaussian_filter(a, sd * f, order=(1, 0))
    s = lambda z: ndi.gaussian_filter(z, si * f)
    xx, yy, xy = s(gx * gx), s(gy * gy), s(gx * gy)
    d = np.sqrt((xx - yy) ** 2 + 4 * xy * xy); t = xx + yy
    ang = .5 * np.arctan2(2 * xy, xx - yy) + np.pi / 2          # ao longo do traço
    coe = np.where(t > 1e-7, d / (t + 1e-7), 0)
    return ang.astype(np.float32), coe.astype(np.float32)

@njit(cache=True, fastmath=True)
def _pincel(c, ang, coe, ativo, f, r, longo, curto, iso, fora, phi):
    H, W = ang.shape; h, w = c.shape
    for y in range(H):
        for x in range(W):
            if not ativo[y // f, x // f]: phi[y, x] = fora; continue
            k = coe[y, x]; k = k * k
            sl = iso + (longo - iso) * k; sc = iso + (curto - iso) * k
            ca = np.cos(ang[y, x]); sa = np.sin(ang[y, x])
            il = .5 / (sl * sl); ic = .5 / (sc * sc)
            py = (y + .5) / f - .5; px = (x + .5) / f - .5
            iy = int(np.floor(py + .5)); ix = int(np.floor(px + .5))
            s = 0.0; n = 0.0
            for j in range(iy - r, iy + r + 1):
                dy = j - py; jj = min(max(j, 0), h - 1)
                for i in range(ix - r, ix + r + 1):
                    dx = i - px; ii = min(max(i, 0), w - 1)
                    l = dx * ca + dy * sa; t = dy * ca - dx * sa
                    e = l * l * il + t * t * ic
                    if e > 5: continue
                    p = np.exp(-e); s += p * c[jj, ii]; n += p
            phi[y, x] = s / n if n > 0 else fora

def cobre(phi, larg=1.0):
    """Quanto cada ponto da malha está dentro da curva (borda com largura de um ponto da malha)."""
    gy, gx = np.gradient(phi)
    g = np.sqrt(gx * gx + gy * gy)
    g = np.maximum(ndi.uniform_filter(g, 3), .02)
    return np.clip(.5 + phi / (g * larg), 0, 1)

def realca(I, piso=.28):
    """Linha fraca de um ponto de largura é linha inteira, só que fina: normaliza pelo mais escuro ao lado."""
    m = ndi.maximum_filter(I, footprint=np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], bool))
    m = np.maximum(m, ndi.gaussian_filter(m, .8))
    return np.where(m < 1, I / np.clip(m, piso, 1), I)

@njit(cache=True, fastmath=True)
def _fio(I, ang, coe, longo, curto, S):
    h, w = I.shape
    for y in range(h):
        for x in range(w):
            ca = np.cos(ang[y, x]); sa = np.sin(ang[y, x]); s = 0.0; n = 0.0
            for j in range(max(y - 3, 0), min(y + 4, h)):
                for i in range(max(x - 3, 0), min(x + 4, w)):
                    dy = j - y; dx = i - x; l = dx * ca + dy * sa; t = dy * ca - dx * sa
                    p = np.exp(-.5 * (l * l / (longo * longo) + t * t / (curto * curto))); s += p * I[j, i]; n += p
            S[y, x] = s / n

def fio(I, f=F, longo=1.5, curto=.38):
    """Linha fraca (pena leve) chega picotada da redução: a tinta dela é redistribuída ao longo do traço."""
    ang, coe = direcao(I, f, si=1.25); m = f // 2
    ang, coe = ang[m::f, m::f], coe[m::f, m::f]
    S = np.empty(I.shape); _fio(I.astype(np.float64), ang, coe, longo, curto, S)
    forca = ndi.gaussian_filter(ndi.maximum_filter(I, 3), .8)
    k = np.clip((.85 - forca) / .3, 0, 1) * np.clip(coe * 1.6 - .5, 0, 1)
    return (I + k * (S - I)).astype(np.float32)

def curva(I, voltas=40, passo=1.0, longo=1.5, curto=.42, iso=.5, dirs=None, f=F):
    I = realca(np.clip(I, 0, 1)).astype(np.float32)
    ang, coe = dirs if dirs is not None else direcao(I, f)
    ativo = ndi.binary_dilation((I > .02), np.ones((3, 3))) & ~ndi.binary_erosion(I > .98, np.ones((5, 5)))
    dentro = ndi.binary_erosion(I > .98, np.ones((5, 5)))
    c = I - .5
    phi = np.empty(ang.shape, np.float32)
    for v in range(voltas):
        _pincel(c, ang, coe, ativo, f, R, longo, curto, iso, -.5, phi)
        phi[np.repeat(np.repeat(dentro, f, 0), f, 1)] = .5
        if v == voltas - 1: break
        e = I - caixa(cobre(phi), f)
        c = np.clip(c + passo * e, -3, 3)
    return phi

def direcao_alta(u, f=F, sd=.4, si=.7):
    gx = ndi.gaussian_filter(u, sd * f, order=(0, 1)); gy = ndi.gaussian_filter(u, sd * f, order=(1, 0))
    s = lambda z: ndi.gaussian_filter(z, si * f)
    xx, yy, xy = s(gx * gx), s(gy * gy), s(gx * gy)
    d = np.sqrt((xx - yy) ** 2 + 4 * xy * xy); t = xx + yy
    return (.5 * np.arctan2(2 * xy, xx - yy) + np.pi / 2).astype(np.float32), np.where(t > 1e-7, d / (t + 1e-7), 0).astype(np.float32)

@njit(cache=True, fastmath=True)
def _espalha(W, V, f, r, sig, saida):
    """Média ponderada por área das cores vizinhas: leva cada cor até o meio da linha que a separa da outra."""
    h, w, K = W.shape; H, L = h * f, w * f
    ker = np.empty((f, 2 * r + 1))
    for a in range(f):
        o = (a + .5) / f - .5
        for j in range(-r, r + 1): ker[a, j + r] = np.exp(-.5 * ((j - o) / sig) ** 2)
    tmp = np.zeros((H, w, K), np.float32)
    for y in range(H):
        for j in range(-r, r + 1):
            jj = min(max(y // f + j, 0), h - 1); p = ker[y % f, j + r]
            for x in range(w):
                for k in range(K): tmp[y, x, k] += p * W[jj, x, k]
    for y in range(H):
        for x in range(L):
            for k in range(K): saida[y, x, k] = 0
            for i in range(-r, r + 1):
                ii = min(max(x // f + i, 0), w - 1); p = ker[x % f, i + r]
                for k in range(K): saida[y, x, k] += p * tmp[y, ii, k]

def cores(W, f=9, sig=.5, voltas=6):
    """Rótulo de cor em alta (0 = vazio, 1.. = paleta), ignorando a tinta."""
    w = W[..., 1:].astype(np.float32).copy()
    alvo = w.copy(); livre = w.sum(-1)
    saida = np.empty((w.shape[0] * f, w.shape[1] * f, w.shape[2]), np.float32)
    # onde só há tinta, a cor vem de quem está mais perto
    lar = np.stack([ndi.gaussian_filter(w[..., k], 1.6) for k in range(w.shape[2])], -1)
    w += .02 * lar + 1e-6 * np.stack([ndi.gaussian_filter(w[..., k], 6) for k in range(w.shape[2])], -1)
    c = w.copy()
    _espalha(c, c, f, 3, sig, saida)
    return saida.argmax(-1).astype(np.uint8)

@njit(cache=True, fastmath=True)
def _pule(phi, I, peso, ativo, ang, coe, f, voltas, mu, lam, teto, junto, folga):
    """Alisa a curva encurtando-a (curvatura) enquanto a área de cada ponto puxa de volta para a do original.
    phi em casas da malha, positivo dentro. É o que o pulso firme faz: mesma linha, sem caroço."""
    H, W = phi.shape; h, w = I.shape
    r = np.zeros((h, w), np.float32); r0 = np.zeros((h, w), np.float32); q = phi.copy()
    cj, ci = np.nonzero(ativo)
    for v in range(voltas):
        for z in range(len(cj)):
                j = cj[z]; i = ci[z]
                s = 0.0
                for y in range(j * f, j * f + f):
                    for x in range(i * f, i * f + f):
                        s += min(max(.5 + phi[y, x], 0.0), 1.0)
                r0[j, i] = (I[j, i] - s / (f * f)) * peso[j, i]
        # o erro de um ponto só é soluço da redução de 1996; o erro que se repete ao longo do traço é forma
        for z in range(len(cj)):
                j = cj[z]; i = ci[z]
                k = coe[j, i] ** 2; ca = np.cos(ang[j, i]); sa = np.sin(ang[j, i]); s = 0.0; n = 0.0
                for b in range(max(j - 3, 0), min(j + 4, h)):
                    for a in range(max(i - 3, 0), min(i + 4, w)):
                        dy = b - j; dx = a - i
                        l = dx * ca + dy * sa; t = dy * ca - dx * sa
                        p = np.exp(-.5 * (l * l / (junto * junto) + t * t / .12))
                        s += p * r0[b, a]; n += p
                m = s / n * k + r0[j, i] * (1 - k)
                fora = r0[j, i] - m
                fora = fora - folga if fora > folga else (fora + folga if fora < -folga else 0.0)
                r[j, i] = m + .5 * fora
        for z in range(len(cj)):
          j = cj[z]; i = ci[z]
          for y in range(j * f, j * f + f):
            ym = max(y - 1, 0); yp = min(y + 1, H - 1)
            gy_ = (y + .5) / f - .5; j0 = int(np.floor(gy_)); ty = gy_ - j0
            ja = max(j0, 0); jb = min(j0 + 1, h - 1)
            for x in range(i * f, i * f + f):
                c = phi[y, x]
                if c > 3 * f or c < -3 * f: q[y, x] = c; continue
                xm = max(x - 1, 0); xp = min(x + 1, W - 1)
                a, b, d, e = phi[y, xm], phi[y, xp], phi[ym, x], phi[yp, x]
                px = (b - a) * .5; py = (e - d) * .5
                pxx = a + b - 2 * c; pyy = d + e - 2 * c
                pxy = (phi[yp, xp] - phi[yp, xm] - phi[ym, xp] + phi[ym, xm]) * .25
                g2 = px * px + py * py + 1e-3
                k = (pxx * py * py - 2 * px * py * pxy + pyy * px * px) / g2
                g = np.sqrt(g2)
                k = min(max(k, -teto * g), teto * g)
                gx_ = (x + .5) / f - .5; i0 = int(np.floor(gx_)); tx = gx_ - i0
                ia = max(i0, 0); ib = min(i0 + 1, w - 1)
                rr = (1 - ty) * ((1 - tx) * r[ja, ia] + tx * r[ja, ib]) + ty * ((1 - tx) * r[jb, ia] + tx * r[jb, ib])
                rr = .5 * rr + .5 * r[j, i]
                # volta a ser distância: inclinação 1
                sg = c / np.sqrt(c * c + 1.0)
                gm = 0.0
                if sg > 0:
                    gm = np.sqrt(max(max(c - a, 0.0) ** 2, min(b - c, 0.0) ** 2) + max(max(c - d, 0.0) ** 2, min(e - c, 0.0) ** 2))
                else:
                    gm = np.sqrt(max(min(c - a, 0.0) ** 2, max(b - c, 0.0) ** 2) + max(min(c - d, 0.0) ** 2, max(e - c, 0.0) ** 2))
                q[y, x] = c + mu * k + lam * f * rr * max(g, .4) - .3 * sg * (gm - 1)
        for z in range(len(cj)):
            j = cj[z]; i = ci[z]
            for y in range(j * f, j * f + f):
                for x in range(i * f, i * f + f): phi[y, x] = q[y, x]
    return phi

def distancia(phi):
    """Campo → distância com sinal, em casas da malha, guardando a posição fina da borda."""
    d = phi / np.maximum(ndi.uniform_filter(np.hypot(*np.gradient(phi)), 3), .02)
    m = phi > 0
    fora = ndi.distance_transform_edt(~m) - .5; den = ndi.distance_transform_edt(m) - .5
    g = np.where(m, den, -fora)
    return np.where(np.abs(g) < 1.6, np.clip(d, -2, 2), g).astype(np.float32)

def pule(phi, I, peso=None, voltas=70, mu=.3, lam=.4, teto=.22, junto=2.0, folga=.15, emenda=0, corte=.10, f=F):
    I = np.clip(I, 0, 1).astype(np.float32)
    peso = np.ones_like(I) if peso is None else peso.astype(np.float32)
    perto = ndi.binary_dilation(caixa((np.abs(phi) < f).astype(np.float32), f) > 0, np.ones((3, 3)))
    ang, coe = direcao_alta(np.clip(.5 + distancia(phi) / f, 0, 1), f)
    m = f // 2
    a, c = ang[m::f, m::f], coe[m::f, m::f]
    phi = _pule(distancia(phi), I, peso, perto, a, c, f, voltas // 2, mu, lam, teto, junto, folga)
    # linha interrompida ou vão fechado não se resolve empurrando a borda: onde a conta não fecha, abre ou emenda
    r = (I - caixa(np.clip(.5 + phi, 0, 1), f)) * peso
    if emenda and np.abs(r).max() > .15:
        al, cl = direcao(I, f)
        b = np.empty_like(phi); _pincel(r.astype(np.float32), al, cl, perto, f, R, 1.6, .42, .5, 0., b)
        b = np.sign(b) * np.maximum(np.abs(b) - corte, 0)
        phi = distancia(phi + emenda * f * b)
    return _pule(phi, I, peso, perto, a, c, f, voltas - voltas // 2, mu, lam, teto, junto, folga)

def cores2(W, f=F, sig=.45, **kw):
    """Campos das cores: onde duas cores se tocam sem linha (sarda, brilho, dente), a curva é polida como a da tinta."""
    w = W[..., 1:].astype(np.float32); I = W[..., 0]
    K = w.shape[2]
    lar = np.stack([ndi.gaussian_filter(w[..., k], 1.6) for k in range(K)], -1)
    lon = np.stack([ndi.gaussian_filter(w[..., k], 6) for k in range(K)], -1)
    c = w + .02 * lar + 1e-6 * lon
    s = np.empty((w.shape[0] * f, w.shape[1] * f, K), np.float32)
    _espalha(c, c, f, 3, sig, s)
    s /= s.sum(-1, keepdims=True) + 1e-12
    # parte de cada cor entre as cores: a tinta por cima não encolhe a mancha (é daí que saía a fresta ao lado da linha)
    cs_ = w.sum(-1, keepdims=True); parte = np.where(cs_ > .05, w / np.maximum(cs_, .05), np.stack([caixa(s[..., k], f) for k in range(K)], -1))
    livre = np.clip(1.15 - 1.2 * I, 0, 1); tam = w.sum((0, 1)); soltas = []
    # maior e segunda maior por casa: diferença de cada cor contra a melhor das outras
    q1 = s.argmax(-1); v1 = s.max(-1); s2 = s.copy(); np.put_along_axis(s2, q1[..., None], -1, -1); v2 = s2.max(-1)
    for k in range(1, K):
        toca = (w[..., k] > .08) & (w[..., k] < .92 * (1 - I)) & (I < .3)
        if toca.sum() < 2: continue
        com = np.where(toca[..., None], w, 0).sum((0, 1)); com[k] = 0
        if not (com[0] > 1 or tam[com.argmax()] > tam[k]): continue
        d = s[..., k] - np.where(q1 == k, v2, v1)
        y, x = np.nonzero(w[..., k] > .02)
        y0, y1, x0, x1 = max(y.min() - 4, 0), y.max() + 5, max(x.min() - 4, 0), x.max() + 5
        z = np.full(d.shape, -9., np.float32); g = np.s_[y0 * f:y1 * f, x0 * f:x1 * f]
        z[g] = pule(d[g], parte[y0:y1, x0:x1, k], peso=livre[y0:y1, x0:x1], **kw)
        soltas.append((k, z))
    return s, sorted(soltas, key=lambda t: -tam[t[0]])
