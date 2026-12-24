"""Pena: a tinta do original refeita em traços que seguem o eixo de cada linha, mais o preto cheio onde não é linha.

Linha tem largura que muda devagar e vai de ponta a ponta; onde duas se cruzam, o canto fica limpo.
O que os traços não explicam (mancha, sola, pupila) vem do campo de `traco`."""
import numpy as np
from numba import njit
from scipy import ndimage as ndi
import eixo, traco

MIN = .30                                                   # traço mais fino que se desenha, em pontos do original
P = .25                                                     # passo das amostras

def _le(I, x, y): return ndi.map_coordinates(I, [np.asarray(y) - .5, np.asarray(x) - .5], order=1, mode='constant')

def prende(cs, I):
    """Leva cada ponta até onde a tinta acaba, ou até a linha vizinha quando há tinta no caminho."""
    tudo = np.vstack([np.column_stack([c, np.full(len(c), k), np.arange(len(c))]) for k, c in enumerate(cs)]) if cs else np.zeros((0, 5))
    o = []
    for k, c in enumerate(cs):
        for lado in (0, 1):
            c = c[::-1]                                     # a ponta tratada é sempre a última; duas inversões devolvem a ordem
            e = c[-1]; d = e[:2] - c[max(len(c) - 1 - int(1.6 / P), 0), :2]; d = d / (np.hypot(*d) + 1e-9)
            v = tudo[:, :2] - e[:2]; r = np.hypot(v[:, 0], v[:, 1]); cosd = (v @ d) / (r + 1e-9)
            m = r < 3.2
            pos = np.arange(len(c))[::-1] if lado == 0 else np.arange(len(c))
            eu = tudo[:, 3] == k; fim_i = 0 if lado == 0 else len(c) - 1
            m &= ~eu | (np.abs(tudo[:, 4] - fim_i) * P > 3.5)
            m &= (cosd > .25) | (r < .5)
            preso = False
            if m.any():
                q = np.nonzero(m)[0]; q = q[np.argsort(r[q] * (1.6 - .6 * cosd[q]))]
                def liga(j, corte):
                    u = np.linspace(0, 1, max(int(r[j] / .2), 2) + 1)
                    if _le(I, e[0] + u * v[j, 0], e[1] + u * v[j, 1]).min() < corte: return None
                    n = max(int(np.ceil(r[j] / P)), 1); t = np.arange(1, n + 1)[:, None] / n
                    return np.vstack([c, np.column_stack([e[:2] + t * v[j], np.full(n, min(e[2], max(tudo[j, 2], .4)))])])
                for j in q[:6]:
                    if r[j] < .2: preso = True; break
                    z = liga(j, max(.13, .3 * min(e[2], 1.)))
                    if z is not None: c = z; preso = True; break
                # nada serviu: duas pontas soltas que se encaram são a mesma linha, mesmo com a tinta quase sumida entre elas
                for j in q if not preso else ():
                    o2 = cs[int(tudo[j, 3])]; i2 = int(tudo[j, 4])
                    if r[j] > 2.4 or 0 < i2 < len(o2) - 1: continue
                    g = o2[0, :2] - o2[min(6, len(o2) - 1), :2] if i2 == 0 else o2[-1, :2] - o2[max(len(o2) - 7, 0), :2]
                    if -(g @ v[j]) < .25 * r[j] * np.hypot(*g): continue
                    z = liga(j, .06)
                    if z is not None: c = z; preso = True; break
            if not preso:                                   # ponta solta: segue enquanto houver tinta à frente
                t = np.arange(P, 1.05, P); T = _le(I, e[0] + t * d[0], e[1] + t * d[1]); n = 0
                while n < len(t) and T[n] > max(.6 * min(e[2], 1.), .15): n += 1
                if n: c = np.vstack([c, np.column_stack([e[:2] + t[:n, None] * d, np.full(n, e[2] * .8)])])
        o.append(c)
    return o

def junta_pingos(cs, I):
    """Pingo logo à frente de uma ponta é o resto da mesma linha, que a redução picou: a linha vai até ele."""
    if not cs: return cs
    curto = [(len(c) - 1) * P < 4 for c in cs]              # risco curto não puxa pingo: gota e bolha ficam soltas
    h, w = I.shape; E = I - traco.caixa(np.clip(.5 + campo([np.column_stack([c[:, :2], np.clip(c[:, 2], .8, 2)]) for c in cs], h, w, traco.F), 0, 1), traco.F)
    L, n = ndi.label(E > .25, np.ones((3, 3)))
    if not n: return cs
    q = range(1, n + 1); area = ndi.sum(E, L, q); C = np.array(ndi.center_of_mass(np.maximum(E, 0), L, q)).reshape(-1, 2)[:, ::-1] + .5; gasto = np.zeros(n, bool); o = []
    for c, cu in zip(cs, curto):
        for lado in () if cu else (0, 1):
            c = c[::-1]
            for _ in range(3):
                e = c[-1]; d = e[:2] - c[max(len(c) - 1 - int(1.6 / P), 0), :2]; d = d / (np.hypot(*d) + 1e-9)
                v = C - e[:2]; r = np.hypot(v[:, 0], v[:, 1]); m = (~gasto) & (area < 2.2) & (r < 2.2) & ((v @ d) > .6 * r)
                if not m.any(): break
                j = np.where(m, r, 9e9).argmin(); gasto[j] = True; k = max(int(np.ceil(r[j] / P)), 1); t = np.arange(1, k + 1)[:, None] / k
                c = np.vstack([c, np.column_stack([e[:2] + t * v[j], np.full(k, min(e[2], max(area[j], .4)))])])
        o.append(c)
    return o

@njit(cache=True, fastmath=True)
def _fita(phi, c, f):
    """Distância com sinal (em casas da malha) à fita de raio variável; guarda o máximo."""
    H, W = phi.shape
    for i in range(len(c) - 1):
        x0 = c[i, 0] * f - .5; y0 = c[i, 1] * f - .5; x1 = c[i + 1, 0] * f - .5; y1 = c[i + 1, 1] * f - .5
        r0 = c[i, 2] * .5 * f; r1 = c[i + 1, 2] * .5 * f; R = max(r0, r1) + 3.0
        dx = x1 - x0; dy = y1 - y0; n = dx * dx + dy * dy + 1e-9
        for y in range(max(int(min(y0, y1) - R), 0), min(int(max(y0, y1) + R) + 2, H)):
            for x in range(max(int(min(x0, x1) - R), 0), min(int(max(x0, x1) + R) + 2, W)):
                t = ((x - x0) * dx + (y - y0) * dy) / n; t = min(max(t, 0.0), 1.0)
                ex = x - x0 - t * dx; ey = y - y0 - t * dy
                v = r0 + t * (r1 - r0) - np.sqrt(ex * ex + ey * ey)
                if v > phi[y, x]: phi[y, x] = v

def campo(cs, h, w, f):
    phi = np.full((h * f, w * f), -9., np.float32)
    for c in cs: _fita(phi, c, f)
    return phi

@njit(cache=True, fastmath=True)
def _sobra(E, c, larg, longo, s, m):
    """Por amostra: tinta que falta (ou sobra) de través, em pontos de largura, e para que lado ela falta."""
    h, w = E.shape
    for i in range(len(c)):
        a = max(i - 2, 0); b = min(i + 2, len(c) - 1); tx = c[b, 0] - c[a, 0]; ty = c[b, 1] - c[a, 1]; n = np.hypot(tx, ty) + 1e-9; tx /= n; ty /= n
        x = c[i, 0] - .5; y = c[i, 1] - .5; v = 0.0; p = 0.0; u = 0.0
        for j in range(int(y) - 3, int(y) + 5):
            for k in range(int(x) - 3, int(x) + 5):
                if j < 0 or k < 0 or j >= h or k >= w: continue
                dx = k - x; dy = j - y; l = dx * tx + dy * ty; t = dy * tx - dx * ty
                g = np.exp(-.5 * (l / longo) ** 2); q = min(max(larg + .5 - abs(t), 0.0), 1.0)
                v += g * q * E[j, k]; u += g * q * t * E[j, k]; p += g * q
        s[i] = v / p * 2 * larg if p > 0 else 0.0; m[i] = u / p * 2 * larg if p > 0 else 0.0

def ajusta(cs, I, voltas, f=traco.F):
    """Largura e lugar de cada traço, até a tinta reduzida bater com a do original."""
    h, w = I.shape
    for v in range(voltas):
        phi = campo(cs, h, w, f); E = I - traco.caixa(np.clip(.5 + phi, 0, 1), f)
        for c in cs:
            s = np.empty(len(c)); m = np.empty(len(c)); _sobra(E, c, 1.0, .7, s, m)
            c[:, 2] = np.clip(ndi.gaussian_filter1d(c[:, 2] + .7 * s, .7 / P, mode='nearest'), MIN, 2.6)
            # o eixo anda para o lado em que falta tinta: canto que o alisamento arredondou volta para o lugar
            m = ndi.gaussian_filter1d(np.clip(.8 * m / np.maximum(c[:, 2], .5), -.25, .25), .5 / P, mode='nearest')
            t = np.gradient(c[:, :2], axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
            c[:, 0] -= m * t[:, 1]; c[:, 1] += m * t[:, 0]
        if v in (3, 6, 9):                                  # ponta que passou de onde a tinta acaba volta
            for i, c in enumerate(cs):
                T = _le(E, c[:, 0], c[:, 1]); a, b = 0, len(c)
                while a < 5 and b - a > 6 and T[a] < -.2: a += 1
                while len(c) - b < 5 and b - a > 6 and T[b - 1] < -.2: b -= 1
                cs[i] = c[a:b]
        if v % 3 == 2: cs = [eixo.alisa(c, P, .3) for c in cs]
    return cs

def apara(cs, I):
    """Ponta que cruza a linha vizinha e sobra um fiapo do outro lado, sem tinta que o peça, para no cruzamento."""
    if len(cs) < 2: return cs
    X = np.vstack([c[:, :2] for c in cs]); dono = np.concatenate([np.full(len(c), k) for k, c in enumerate(cs)]); o = []; n = int(1.5 / P)
    for k, c in enumerate(cs):
        for lado in (0, 1):
            c = c[::-1]
            if len(c) < n + 6: continue
            t = c[-n:, :2]; perto = X[(dono != k) & (np.abs(X - c[-1, :2]).max(1) < 3)]
            if not len(perto): continue
            d = np.sqrt(((t[:, None] - perto[None]) ** 2).sum(-1)).min(1); j = int(d.argmin())
            if d[j] < .2 and j < n - 1 and _le(I, c[-n + j + 1:, 0], c[-n + j + 1:, 1])[-1] < .6: c = c[:len(c) - n + j + 1]
        o.append(c)
    return o

def gotas(I):
    """Pedaço de tinta solto e miúdo (gota, bolha, faísca): não tem eixo que preste, fica com o campo."""
    L, n = ndi.label(I > .1, np.ones((3, 3))); g = np.zeros(n + 1, bool); solto = I > .3
    for i, o in enumerate(ndi.find_objects(L), 1):
        a, b = sorted((o[0].stop - o[0].start, o[1].stop - o[1].start)); m = L[o] == i
        if b > 9: continue
        y, x = np.nonzero(m); p = I[o][m]; C = np.cov(np.stack([x, y]).astype(float), aweights=p) if len(p) > 2 else np.eye(2); e = np.linalg.eigvalsh(np.atleast_2d(C))
        g[i] = b <= 3 or e[0] > .16 * e[1]                   # comprido e fino é risco; o resto é gota
    return g[L]

def pintas(I, fora=None):
    """Pinta redonda (dado, sarda, furo): cercada de papel por todos os lados. Sai como traço curtíssimo, e a linha não passa por ela."""
    h, w = I.shape; M = np.zeros(I.shape, bool); o = []
    S = ndi.gaussian_filter(I, .5, mode='constant'); y, x = np.nonzero((S == ndi.maximum_filter(S, 3)) & (I > .5))
    if fora is not None: m = ~ndi.binary_dilation(fora, np.ones((3, 3)), iterations=2)[y, x]; y, x = y[m], x[m]     # na beira da figura, pingo é pedaço do contorno
    if not len(y): return o, M
    a = np.arange(16) * np.pi / 8; t = np.arange(0, 4.6, .25); X = x[:, None, None] + .5 + np.cos(a)[None, :, None] * t; Y = y[:, None, None] + .5 + np.sin(a)[None, :, None] * t
    V = _le(I, X.ravel(), Y.ravel()).reshape(X.shape); teto = V[:, 0, 0][:, None, None]; baixo = V < .45 * teto; baixo[..., t > 3.5] = False
    r = np.where(baixo.any(2), t[baixo.argmax(2)], 9.); diam = r[:, :8] + r[:, 8:]; alto = diam.max(1); fino = diam.min(1)
    # miúda (menos de dois pontos): com tinta dos dois lados na mesma direção é linha picada, não pinta
    depois = np.where(np.arange(len(t))[None, None] > (r / .25)[..., None], V, 0).max(2) > .35 * teto[:, :, 0]
    fila = (depois[:, :8] & (depois[:, 8:] | np.roll(depois[:, 8:], 1, 1) | np.roll(depois[:, 8:], -1, 1))).any(1)
    gorda = ndi.uniform_filter(I, 3)[y, x] * 9 > 3.2
    for k in np.nonzero((alto < 5.2) & (alto < 2.3 * fino) & (((fino > 1.9) & gorda) | ~fila))[0]:
        yy, xx = np.mgrid[max(y[k] - 3, 0):min(y[k] + 4, h), max(x[k] - 3, 0):min(x[k] + 4, w)]
        dx = xx - x[k]; dy = yy - y[k]; q = np.round(np.arctan2(dy, dx) / (np.pi / 8)).astype(int) % 16; m = np.hypot(dx, dy) <= r[k][q] + .1
        if M[yy[m], xx[m]].any(): continue
        p = I[yy[m], xx[m]]; A = p.sum()
        if A < .8: continue
        M[yy[m], xx[m]] = True; c = np.array([(p * xx[m]).sum(), (p * yy[m]).sum()]) / A; z = np.stack([xx[m], yy[m]], 1) - c; e, u = np.linalg.eigh((z * p[:, None]).T @ z / A + np.eye(2) * 1e-6)
        razao = np.clip(np.sqrt(e[1] / max(e[0], 1e-6)), 1, 2.2); larg = np.sqrt(A / (np.pi / 4 + razao - 1)); L = max(larg * (razao - 1), .3) / 2; d = u[:, 1] * L
        o.append(eixo.alisa(np.array([[*(c + .5 - d), larg], [*(c + .5), larg], [*(c + .5 + d), larg]]), P, .1))
    return o, M

def travessas(cs, I, E):
    """Risco de um ou dois pontos entre duas linhas grossas (divisão de dentes, degrau): curto demais para ter crista, mas mais escuro que os dois lados."""
    y, x = np.nonzero((E > .15) & (E == ndi.maximum_filter(E, 3)) & (I > .4)); o = []
    if not len(y) or not cs: return o
    X = np.vstack([c[:, :2] for c in cs]); t = np.arange(-3, 3.01, P); z = len(t) // 2
    for j, i in zip(y, x):
        melhor = None; perto = X[np.abs(X - (i + .5, j + .5)).max(1) < 4.5]
        for a in np.arange(12) * np.pi / 12:
            u = np.array([np.cos(a), np.sin(a)]); n = np.array([-u[1], u[0]]); p = np.array([i + .5, j + .5]) + t[:, None] * u
            V = _le(I, p[:, 0], p[:, 1]); ld = [_le(I, p[:, 0] + s * n[0], p[:, 1] + s * n[1]) for s in (-1.5, 1.5)]
            c = V - np.maximum(*ld); bom = (V > .55 * V[z]) & (V > .3); k0 = k1 = z
            while k0 > 0 and bom[k0 - 1]: k0 -= 1
            while k1 < len(t) - 1 and bom[k1 + 1]: k1 += 1
            claro = c[k0:k1 + 1] > .22; L = claro.sum() * P
            if c[z] < .22 or L < 1.2: continue
            nota = c[max(z - 3, k0):min(z + 4, k1 + 1)].mean() * min(L, 2.5)
            if melhor is None or nota > melhor[0]: melhor = nota, p[k0:k1 + 1], z - k0
        if melhor is None or melhor[0] < .5: continue
        _, p, m = melhor
        d = np.sqrt(((p[:, None] - perto[None]) ** 2).sum(-1)).min(1) if len(perto) else np.full(len(p), 9.)
        if d[m] < .35: continue                             # já há traço ali
        a = m; b = m
        while a > 0 and d[a] > .3: a -= 1
        while b < len(p) - 1 and d[b] > .3: b += 1
        if (b - a) * P < 1: continue
        o.append(np.column_stack([p[a:b + 1], np.full(b - a + 1, .7)])); X = np.vstack([X, p[a:b + 1]])
    return o

def firmes(cs, I, vazio=None, longo=6.):
    """Risco curto que quase não é mais escuro que os seus dois lados é borrão da redução, não linha: sai (ruga na gola, laço na boca).
    Contorno (vazio de um lado) só sai com o dobro de certeza, porque contorno aberto é pior que ruga a mais.
    E trecho que atravessa o vazio quase sem tinta é sobra de suavização entre duas pontas (os dois pés): corta ali.
    Bigode e risco de movimento também são fracos, mas têm vazio dos dois lados de ponta a ponta: ficam."""
    o = []; certas = eixo.linhas(I, forte=.4, fraco=.2, menor=3); certas = np.vstack([eixo.alisa(c, P, .4)[2:-2, :2] for c in certas]) if certas else np.zeros((0, 2))
    cor = ndi.maximum_filter(np.pad(1 - vazio - I, ((0, 1), (0, 1))), 5) if vazio is not None else np.zeros((I.shape[0] + 1, I.shape[1] + 1))
    for c in cs:
        if len(c) < 3: o.append(c); continue
        t = np.gradient(c[:, :2], axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; n = 1.3 * np.column_stack([-t[:, 1], t[:, 0]])
        V = _le(I, c[:, 0], c[:, 1]); a = _le(I, *(c[:, :2] + n).T); b = _le(I, *(c[:, :2] - n).T); L = (len(c) - 1) * P
        va = vb = np.zeros(len(c))
        if vazio is not None: va = _le(vazio, *(c[:, :2] + n).T); vb = _le(vazio, *(c[:, :2] - n).T)
        beira = L >= 3 and (np.maximum(va, vb) > .5).mean() > .4
        if L < longo and (V - np.maximum(a, b)).mean() < .11 and (V - .5 * (a + b)).mean() < (.2 if beira else .26):
            # o que o verificador segue como linha (a mesma medida de mede.interrompidas) não sai
            p = certas[(certas > c[:, :2].min(0) - 1).all(1) & (certas < c[:, :2].max(0) + 1).all(1)] if len(certas) else certas
            d = np.sqrt(((p[:, None] - c[None, :, :2]) ** 2).sum(-1)) if len(p) else np.full((1, len(c)), 9.)
            if (d.min(0) < .5).mean() < .5: continue
        solto = np.r_[False, (V < .3) & (va > .6) & (vb > .6), False].astype(int); q = np.diff(solto); k = 0
        for i, j in zip(np.nonzero(q > 0)[0], np.nonzero(q < 0)[0]):
            if (j - i) * P < .75: continue
            if min(cor[int(c[k, 1]), int(c[k, 0])] for k in (max(i - 1, 0), min(j, len(c) - 1))) < .4: continue    # ponte: há figura (cor) nas duas pontas
            if (i - k) * P >= 1: o.append(c[k:i])
            k = j
        if k == 0 or (len(c) - k) * P >= 1: o.append(c[k:])
    return o

def _falta(cs, I, f): return I - traco.caixa(np.clip(.5 + campo(cs, *I.shape, f), 0, 1), f)

def desenha(I, phi_cheio, f=traco.F, voltas=12, fora=None, vazio=None):
    """I: tinta por ponto (já emendada). phi_cheio: campo do preto feito por traco (positivo dentro). Devolve o campo novo e os eixos."""
    h, w = I.shape; g = gotas(I); I0 = I; I = np.where(g, 0, I); pt, M = pintas(I, fora); J = np.where(M, 0, I); cs = [eixo.alisa(c, P) for c in eixo.linhas(J)]
    cs = [eixo.alisa(c, P, .6) for c in junta_pingos(prende(cs, J), J)]
    for c in cs: c[:, 2] = np.clip(c[:, 2], MIN, 2.2)
    cs = ajusta(cs + pt, I, voltas)
    # o que faltou e ainda tem jeito de linha entra como linha curta: primeiro o risco entre duas linhas, depois a ruga colada noutra
    t = travessas(cs, I, _falta(cs, I, f))
    if t: cs = ajusta(cs + t, I, 4)
    E = _falta(cs, I, f); mais = [eixo.alisa(c, P) for c in eixo.linhas(np.where(E > .12, E, 0), forte=.38, fraco=.2, menor=.9)]
    if mais:
        n = len(cs); mais = prende(cs + mais, I)[n:]
        for c in mais: c[:, 2] = np.clip(c[:, 2], .5, 1.4)
        cs = ajusta(cs + mais, I, 4)
    n = sum(map(len, cs)); cs = firmes(cs, I, vazio)
    if sum(map(len, cs)) < n: cs = ajusta(cs, I, 3)
    cs = apara(cs, I)
    phi = campo(cs, h, w, f); E = I - traco.caixa(np.clip(.5 + phi, 0, 1), f)
    # o que os traços não explicam: preto cheio
    m = E > .22; L, n = ndi.label(m, np.ones((3, 3)))
    if n:
        q = range(1, n + 1); area = ndi.sum(E, L, q); topo = ndi.maximum(E, L, q); bom = np.zeros(n + 1, bool); perto = ndi.maximum(traco.caixa(phi, f), L, q) > -.9 * f
        bom[1:] = np.where(perto, (area > .6) & (topo > .42), (area > .5) & (topo > .34))        # pingo colado na linha é resto dela
        if bom.any():
            d = ndi.distance_transform_edt(~np.repeat(np.repeat(bom[L], f, 0), f, 1)); corte = 1.1 * f - d
            phi = np.maximum(phi, np.minimum(phi_cheio, corte)).astype(np.float32)
    cheio = ndi.binary_opening(np.pad(I0 > .8, 1, mode='edge'), np.ones((3, 3)))[1:-1, 1:-1]
    if cheio.any():                                         # preto de verdade (calça, bota, cabelo) é pintado inteiro; risco em cima dele não abre fenda
        d = ndi.distance_transform_edt(~np.repeat(np.repeat(cheio, f, 0), f, 1)); phi = np.maximum(phi, np.minimum(np.where(d == 0, np.maximum(phi_cheio, 1), phi_cheio), 1.1 * f - d)).astype(np.float32)
    if g.any():
        G = np.repeat(np.repeat(ndi.binary_dilation(g, np.ones((3, 3))) & ~(I > .1), f, 0), f, 1); phi = np.where(G, np.maximum(phi, phi_cheio), phi).astype(np.float32)
    return phi, cs

def _emenda(cs, A, vao=4.):
    """Pedaços do mesmo fio, ponta com ponta e na mesma direção, viram um só. O menor vão primeiro; cada ponta se liga uma vez."""
    cs = list(cs)
    if len(cs) < 2: return cs
    E = np.empty((len(cs), 2, 2)); U = np.empty((len(cs), 2, 2))
    for i, c in enumerate(cs):
        for l in (0, 1):
            q = c if l else c[::-1]; e = q[-1, :2]; d = e - q[max(len(q) - 4, 0), :2]; E[i, l] = e; U[i, l] = d / (np.hypot(*d) + 1e-9)
    e = E.reshape(-1, 2); u = U.reshape(-1, 2); pares = []
    for i in range(len(e)):
        q = e - e[i]; r = np.hypot(q[:, 0], q[:, 1]); m = (r <= vao) & (np.arange(len(e)) // 2 > i // 2) & (u @ u[i] <= -.6)
        for j in np.nonzero(m)[0]:
            if r[j] > 1 and (u[i] @ q[j] < .6 * r[j] or u[j] @ q[j] > -.6 * r[j]): continue
            t = np.linspace(0, 1, 9)
            if _le(A, e[i, 0] + t * q[j, 0], e[i, 1] + t * q[j, 1]).min() >= .45: pares.append((r[j], i, int(j)))
    cadeia = {i: [(i, 1)] for i in range(len(cs))}; dono = {i: i for i in range(len(cs))}; livre = [True] * len(e)
    for _, i, j in sorted(pares):
        a, b = dono[i // 2], dono[j // 2]
        if not (livre[i] and livre[j]) or a == b: continue
        x, y = cadeia[a], cadeia[b]; vira = lambda z: [(k, 1 - s) for k, s in z[::-1]]
        if x[-1] != (i // 2, i % 2): x = vira(x)              # a ponta i tem de ser o fim de x, e a j o começo de y
        if y[0] != (j // 2, 1 - j % 2): y = vira(y)
        cadeia[a] = x + y; del cadeia[b]; livre[i] = livre[j] = False
        for k, _ in y: dono[k] = a
    return [np.vstack([cs[k] if s else cs[k][::-1] for k, s in z]) for z in cadeia.values()]

def tubos(W, im, f=traco.F):
    """Fio fino e comprido com miolo de cor e beira preta (cordão de telefone, corda): em 1996 as duas beiras não cabiam, e ponto a ponto ele sai picado.
    Aqui vira uma fita preta com outra, da cor do miolo, por cima. Rabo e haste, que acabam em ponta preta ou engrossam até virar corpo, ficam com a pena.
    Devolve [(cor, eixo preto, eixo do miolo)] e W sem eles."""
    a = im[..., 3] / 255.; rgb = im[..., :3].astype(float); h, w = a.shape; grosso = ndi.binary_opening(np.pad(a > .85, 3), np.ones((4, 4)))[3:-3, 3:-3]
    corpo = ndi.binary_opening(np.pad(a > .85, 2), np.ones((3, 3)))[2:-2, 2:-2].astype(float)
    livre = (a > .08) & ~ndi.binary_dilation(grosso, np.ones((3, 3)))
    if livre.sum() < 24: return [], W
    A = np.where(livre, a, 0.); o = []; cs = [eixo.alisa(c, P) for c in _emenda(eixo.linhas(ndi.gaussian_filter(A, .7) * 1.4, forte=.24, fraco=.08, menor=1.5), A) if np.hypot(*np.diff(c[:, :2], axis=0).T).sum() > 8]
    if not any(len(c) * P > 14 for c in cs): return [], W
    yy, xx = np.mgrid[:h, :w] + .5; W = W.copy(); g = lambda i, v, n: ndi.gaussian_filter1d(np.bincount(i, v, n), 1.4 / P, mode='nearest')
    for c in cs:
        L = (len(c) - 1) * P; ok = livre & (xx > c[:, 0].min() - 2) & (xx < c[:, 0].max() + 2) & (yy > c[:, 1].min() - 2) & (yy < c[:, 1].max() + 2)
        y, x = np.nonzero(ok); d = np.sqrt(((np.column_stack([x, y])[:, None] + .5 - c[None, :, :2]) ** 2).sum(-1)); i = d.argmin(1); d = d.min(1); m = d < 1.9; y, x, i, d = y[m], x[m], i[m], d[m]
        t = g(i, a[y, x], len(c)) / P
        tm = np.median(t)                                    # as pontas juntam os pontos de fora: vale o meio
        if not 1.75 < tm < 2.9 or (t[int(2 / P):-int(2 / P)] > 1.7 * tm).mean() > .1: continue
        if (_le(corpo, c[:, 0], c[:, 1]) > .5).mean() > .25: continue   # braço e perna finos têm três pontos cheios de largura quase o tempo todo
        t = np.clip(t, .8 * tm, 1.2 * tm)
        q = rgb[y, x]; n = (d < .75) & (a[y, x] > .9)
        if n.sum() < .5 * L: continue
        v = q[n]; l = v.sum(1); cor = np.median(v[l >= np.percentile(l, 67)], 0)
        if cor.max() < 75: continue                          # é só linha preta
        k = np.clip(q @ cor / (cor @ cor), 0, 1)
        if (np.abs(q - k[:, None] * cor).max(1) < 26).mean() < .85: continue
        r = g(i, a[y, x] * k, len(c)) / np.maximum(g(i, a[y, x], len(c)), 1e-6)
        if np.percentile(r, 3) < .2 or r.mean() > .88: continue
        r = np.clip(r, .35, .75); b = c.copy(); b[:, 2] = np.clip(t, 1.4, 3.); z = c.copy(); z[:, 2] = np.maximum(b[:, 2] * r, .5)
        for lado in (0, 1):                                 # ponta solta afina; ponta que segue noutra peça não fecha com tampa preta
            b, z = b[::-1], z[::-1]; e = c[0 if lado == 0 else -1, :2]; u = e - c[int(1.5 / P) if lado == 0 else -1 - int(1.5 / P), :2]; u = u / (np.hypot(*u) + 1e-9)
            if _le(a, *np.atleast_2d(e + 1.3 * u).T)[0] > .4:
                n = np.arange(1, int(1.6 / P) + 1)[:, None] * P; z = np.vstack([z, np.column_stack([e + n * u, np.full(len(n), z[-1, 2])])])
        for j, (outra, _, _) in enumerate(o):              # pedaços do mesmo fio têm a mesma cor: a mais clara
            if np.abs(cor / cor.max() - np.array(outra) / max(outra)).max() < .12: cor = max(cor, np.array(outra), key=np.sum); o[j] = (tuple(cor), *o[j][1:])
        o.append((tuple(cor), b, z)); W[y, x] = 0; W[y, x, 1] = 1
    return o, W
