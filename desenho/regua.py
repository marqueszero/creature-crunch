"""Régua: separa cada ponto do original em tinta preta, cores chapadas e fundo.

O original foi pintado chapado e reduzido com suavização: cada ponto é uma soma
de áreas. Desfazer a soma diz quanta tinta e quanto de cada cor havia nele."""
import numpy as np
from numba import njit
from scipy import ndimage as ndi

def paleta(imagens, minimo=6, junta=8.0):
    """Cores chapadas do conjunto: ponto com vizinhos iguais. (K,4) RGBA de 0 a 255, sem o preto. Vidro e sombra têm a transparência deles."""
    soma = {}
    for im in imagens:
        a = im.astype(np.int16); op = a[..., 3] >= 24; n = np.zeros(op.shape, int)
        for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            q = np.roll(a, (dy, dx), (0, 1)); n += np.abs(q - a).max(-1) <= 3
        # translúcido só conta em miolo cheio: beira de traço também é translúcida
        px = a[op & (n >= np.where(a[..., 3] >= 250, 2, 4))]
        if len(px):
            k = (px[:, 0].astype(np.int64) << 24) | (px[:, 1].astype(np.int64) << 16) | (px[:, 2].astype(np.int64) << 8) | px[:, 3]
            u, c = np.unique(k, return_counts=True)
            for q, v in zip(u.tolist(), c.tolist()): soma[q] = soma.get(q, 0) + v
    grupos = []
    for q, v in sorted(soma.items(), key=lambda t: -t[1]):
        cor = np.array([q >> 24, (q >> 16) & 255, (q >> 8) & 255, q & 255], float)
        if cor[3] >= 250: cor[3] = 255
        for g in grupos:
            if np.abs(g[0] - cor).max() <= junta: g[1] += v; break
        else: grupos.append([cor, v])
    return np.array([g[0] for g in grupos if g[1] >= minimo and (g[0][:3].max() > 34 or g[0][3] < 250)], np.float64).reshape(-1, 4)

def escuras(im, minimo=40):
    """Peça pintada de quase preto (cabo de martelo, fundo de armário): área larga e chapada, mais clara que a tinta que a contorna. Não é tinta."""
    a = im.astype(np.int16); r = a[..., :3]; m = r.max(-1); op = a[..., 3] >= 250; tinta = op & (m <= 14)
    cand = op & (m >= 20) & (m <= 45); saem = []
    if tinta.sum() < 12: return np.zeros((0, 4))
    while cand.sum() >= minimo and len(saem) < 4:
        k = (r[cand] // 4) @ np.array([4096, 64, 1]); u, n = np.unique(k, return_counts=True); v = u[n.argmax()]
        c = np.median(r[cand][k == v], 0); g = cand & (np.abs(r - c).max(-1) <= 6); cand &= ~g
        q = ndi.binary_opening(np.pad(g, 2), np.ones((4, 4)))
        if q.sum() >= minimo: saem.append(np.append(c, 255.))
        elif n.max() < minimo: break
    return np.array(saem).reshape(-1, 4)

def cor_do_traco(im):
    """Preto quase sempre; em alguns desenhos o contorno foi pintado de cinza ou esmaecido."""
    op = im[..., 3] > 240; px = im[op][:, :3].astype(int)
    if len(px) < 30: return np.zeros(3)
    # na silhueta a tinta aparece sozinha contra o vazio: se ali ela é preta, é preta em todo o desenho
    b = im[(im[..., 3] > 40) & (im[..., 3] < 215)][:, :3].astype(int)
    if len(b) >= 8 and (b.max(1) < 25).mean() > .25: return np.zeros(3)
    m = px.max(1); q = np.percentile(m, 3)
    if q < 60: return np.zeros(3)
    d = px[m <= q + 12]
    if q > 150 or (d.max(1) - d.min(1)).mean() > 22 or len(d) < 12: return np.zeros(3)
    return np.median(d, 0).astype(float)

def linhas_de_cor(im):
    """Traço fino pintado com cor em vez de preto, solto no vazio (filamento, fio, faísca): a cor é uma só e a transparência é a largura.
    Devolve [(cor, área h×w)] e a imagem sem eles."""
    a = im[..., 3].astype(float) / 255; rgb = im[..., :3].astype(float)
    escuro = (a > .5) & (rgb.max(-1) < 70); livre = (a > .1) & ~ndi.binary_dilation(escuro, np.ones((5, 5)))
    L, n = ndi.label(livre, np.ones((3, 3))); fora = []; resto = im
    if not n: return fora, resto
    grosso = ndi.binary_opening(a > .5, np.ones((3, 3))) | ndi.binary_opening(np.pad(a > .25, 2), np.ones((5, 5)))[2:-2, 2:-2]      # vidro e sombra são largos e meio transparentes (127)
    cheio = np.bincount(L[grosso], minlength=n + 1); tam = np.bincount(L.ravel(), minlength=n + 1)
    for i, o in enumerate(ndi.find_objects(L), 1):
        if cheio[i] or tam[i] < 8 or max(o[0].stop - o[0].start, o[1].stop - o[1].start) < 8: continue
        m = L == i; q = m & (a > .3); px, pe = rgb[q], a[q]
        if len(px) < 6: continue
        cores = []; falta = np.ones(len(px), bool)
        while len(cores) < 3 and falta.sum() >= 5:           # a cor mais comum, depois a seguinte
            v = px[falta][np.argmax([(pe[falta] * (np.abs(px[falta] - c).max(1) < 24)).sum() for c in px[falta]])]
            g = falta & (np.abs(px - v).max(1) < 24)
            if g.sum() < 5: break
            cores.append(np.average(px[g], axis=0, weights=pe[g])); falta &= ~g
        if not cores or pe[falta].sum() > .2 * pe.sum(): continue
        if any(c.max() < 90 or (c.max() - c.min() < 25 and c.max() < 170) for c in cores): continue
        if resto is im: resto = im.copy()
        k = np.argmin([np.abs(rgb - c).max(-1) for c in cores], 0)
        for j, c in enumerate(cores): fora.append((c, np.where(m & ndi.binary_dilation(m & (k == j), np.ones((3, 3))), a, 0.)))   # um ponto de sobra: as cores se encostam
        resto[m] = 0
    return fora, resto

def junta_paletas(a, b, junta=7.0):
    """A paleta da cena manda; cor chapada que só este desenho tem entra no fim."""
    nov = [c for c in b if not len(a) or np.abs(a - c).max(1).min() > junta]
    return np.vstack([a.reshape(-1, 4)] + nov) if nov else a

@njit(cache=True, fastmath=True)
def _dois(P, i, b, w):
    """Tinta + cor i. Devolve o erro; w = (tinta, i, 0)."""
    n = 0.0; d = 0.0
    for c in range(4):
        q = P[i, c] - P[0, c]; n += q * (b[c] - P[0, c]); d += q * q
    t = min(max(n / d, 0.0), 1.0); e = 0.0
    for c in range(4): v = P[0, c] + t * (P[i, c] - P[0, c]) - b[c]; e += v * v
    w[0] = 1 - t; w[1] = t; w[2] = 0
    return e

@njit(cache=True, fastmath=True)
def _tres(P, i, j, b, w):
    """Tinta + cor i + cor j, todas não negativas e somando 1."""
    a11 = a12 = a22 = y1 = y2 = 0.0
    for c in range(4):
        p = P[i, c] - P[0, c]; q = P[j, c] - P[0, c]; r = b[c] - P[0, c]
        a11 += p * p; a12 += p * q; a22 += q * q; y1 += p * r; y2 += q * r
    D = a11 * a22 - a12 * a12 + 1e-9
    u = (y1 * a22 - y2 * a12) / D; v = (y2 * a11 - y1 * a12) / D
    if u < 0 or v < 0: return 1e9                            # cai no caso de duas
    if u + v > 1:                                            # sem tinta: só as duas cores
        n = 0.0; d = 0.0
        for c in range(4): q = P[i, c] - P[j, c]; n += q * (b[c] - P[j, c]); d += q * q
        u = min(max(n / d, 0.0), 1.0); v = 1 - u
    e = 0.0
    for c in range(4): z = P[0, c] * (1 - u - v) + u * P[i, c] + v * P[j, c] - b[c]; e += z * z
    w[0] = 1 - u - v; w[1] = u; w[2] = v
    return e

@njit(cache=True, fastmath=True)
def _separa(im, P, perto, raio_ok, puro, W, res, so_ruim):
    # im: (h,w,4) premultiplicado 0..1; P: (K,4) com 0 = tinta e 1 = fundo vazio
    h, w_, _ = im.shape; K = P.shape[0]
    ww = np.zeros(3); cand = np.zeros(K, np.int64)
    for y in range(h):
        for x in range(w_):
            b = im[y, x]
            if so_ruim:
                if res[y, x] < 0.0035: continue
                W[y, x] = 0
            if b[3] < 0.012: W[y, x, 1] = 1; continue
            melhor = 1e9; bi = 1; bj = -1; w0 = 0.0; w1 = 0.0; w2 = 0.0; n = 0; certo = -1; vidro = 0.0
            for i in range(2, K):
                if puro[y, x, i]: certo = i; break
                if P[i, 3] < .97 and raio_ok[y, x, i]: vidro = .002      # perto de vidro ou sombra, a tinta fica mais cara
            if certo >= 0: W[y, x, certo] = 1; res[y, x] = 0; continue
            for i in range(1, K):
                if not perto[y, x, i]: continue
                cand[n] = i; n += 1
                e = _dois(P, i, b, ww) + 0.00001 + (vidro if ww[0] > .04 and ww[0] < .96 else 0.0)
                if not raio_ok[y, x, i]: e += 0.0012
                if e < melhor: melhor = e; bi = i; bj = -1; w0 = ww[0]; w1 = ww[1]; w2 = 0.0
            if melhor > 0.0001:
                for p in range(n):
                    i = cand[p]
                    for q in range(p + 1, n):
                        j = cand[q]
                        if so_ruim and not (raio_ok[y, x, i] or raio_ok[y, x, j]): continue
                        c = 0.0006 - .25 * vidro
                        if not raio_ok[y, x, i]: c += 0.0012
                        if not raio_ok[y, x, j]: c += 0.0012
                        if so_ruim and not (raio_ok[y, x, i] and raio_ok[y, x, j]): c += 0.004      # com duas cores quaisquer se explica tudo: só vale se estão ali
                        if c >= melhor: continue
                        e = _tres(P, i, j, b, ww) + c + (vidro if ww[0] > .04 else 0.0)
                        if e < melhor: melhor = e; bi = i; bj = j; w0 = ww[0]; w1 = ww[1]; w2 = ww[2]
            W[y, x, 0] = w0; W[y, x, bi] += w1
            if bj >= 0: W[y, x, bj] += w2
            res[y, x] = melhor

def separa(im, pal):
    """im uint8 RGBA → (W: h×w×(2+K), resíduo, P, pal). W[...,0] tinta, [...,1] vazio, resto as cores de pal, que pode voltar maior."""
    a = im.astype(np.float64) / 255; a[..., :3] *= a[..., 3:]
    tinta = cor_do_traco(im)
    esc = escuras(im) if not tinta.any() else np.zeros((0, 4)); pal = junta_paletas(pal, esc, 5.)
    if not tinta.any():                                     # calça e cabelo pretos foram pintados de quase preto: é tinta
        m = (im[..., 3] > 250) & (im[..., :3].max(-1) <= 34) & (im[..., :3].max(-1).astype(int) - im[..., :3].min(-1) <= 12)
        for c in esc: m &= np.abs(im[..., :3] - c[:3]).max(-1) > 6
        a[m, :3] = 0
    if tinta.any(): pal = pal[np.abs(pal[:, :3] - tinta).max(1) > 14]
    novas = 0; trocas = 0
    while True:
        W, res, P = _separa_com(a, pal, tinta, len(pal) - novas)
        # cor da cena que este desenho nunca mostra inteira, em muitos pontos, é outra: a que se vê ali (cadarço cinza não é branco com preto)
        if trocas < 4:
            trocas += 1; feito = False
            for k in range(2, 2 + len(pal) - novas):
                w = W[..., k]; u = (w > .3) & (a[..., 3] > .95)
                if u.sum() < 12 or w.max() > .93: continue
                v = w[u]
                if np.percentile(v, 90) > .82: continue
                c = np.median(im[..., :3][u & (w >= np.percentile(v, 65))], 0); feito = True
                if c.max() <= 45: pal = np.delete(pal, k - 2, 0)     # quase preto é tinta
                else: pal = pal.copy(); pal[k - 2, :3] = c
                break
            if feito: continue
        # o que nenhuma mistura explica é cor miúda que a paleta não conhece: entra a mais viva delas e refaz
        r = (res > .006) & (a[..., 3] > .9)
        if r.sum() < 3 or novas >= 6: return sem_fantasma(W, a, P), res, P, pal
        px = im[r][:, :3].astype(float); px = px[px.max(1) > 45]
        if len(px) < 3: return sem_fantasma(W, a, P), res, P, pal
        v = px.max(1) + .7 * (px.max(1) - px.min(1)); c = px[v.argmax()]
        g = px[np.abs(px - c).max(1) <= 16]; c = np.median(g, 0)
        if novas and np.abs(pal[-novas:, :3] - c).max(1).min() < 5: return sem_fantasma(W, a, P), res, P, pal
        pal = np.vstack([pal, np.append(c, 255.)]); novas += 1

def _separa_com(a, pal, tinta, firmes):
    """firmes = quantas cores vêm da paleta; as depois dela foram achadas neste desenho e valem sempre."""
    P = np.zeros((2 + len(pal), 4)); P[0, 3] = 1; P[0, :3] = tinta / 255
    P[2:, 3] = pal[:, 3] / 255; P[2:, :3] = pal[:, :3] / 255 * P[2:, 3:]
    h, w = a.shape[:2]
    # miolo certo de cada cor (ponto que é ela sozinha) e onde ela pode chegar
    puro = np.zeros((h, w, len(P)), bool)
    d = np.abs(a[:, :, None, :] - P[None, None]).max(-1)
    k = d.argmin(-1); ok = d.min(-1) < 0.035
    puro[np.nonzero(ok) + (k[ok],)] = True
    puro[..., 0] = False
    for i in range(2, len(P)):                              # translúcida: ponto solto igual é beira de traço, não vidro
        if P[i, 3] < .97: puro[..., i] = ndi.binary_opening(puro[..., i], np.ones((2, 2)))
    # cor que é só outra cor com um pouco de preto (sombra) só vale se este desenho a tem chapada; senão é borda de traço
    bloco = np.array([0, 9] + [int((q[1:, 1:] & q[:-1, 1:] & q[1:, :-1] & q[:-1, :-1]).sum()) for q in (puro[..., i] for i in range(2, len(P)))])
    pode = np.ones(len(P), bool)
    for i in range(2, 2 + firmes):
        if bloco[i] >= 2: continue
        if P[i, 3] < .97: pode[i] = False; continue
        for j in range(2, len(P)):
            if i == j or (bloco[j], -j) < (bloco[i], -i): continue
            # prima de uma cor que o desenho usa mais, ou sombra dela
            if np.abs(P[i] - P[j]).max() < .13: pode[i] = False; break
            t = min(P[i, :3] @ P[j, :3] / max(P[j, :3] @ P[j, :3], 1e-6), 1)
            if (bloco[j] >= 2 or t < .97) and np.abs(P[i, :3] - t * P[j, :3]).max() < .05: pode[i] = False; break
    puro[..., ~pode] = False
    def incha(n): return np.stack([ndi.binary_dilation(puro[..., i], np.ones((n, n))) if puro[..., i].any() else puro[..., i] for i in range(len(P))], -1)
    perto = incha(7); raio = incha(3)
    for i in range(2 + firmes, len(P)):                     # achada aqui: o ponto que a pediu basta
        m = np.abs(a - P[i]).max(-1) < .08; perto[..., i] |= ndi.binary_dilation(m, np.ones((5, 5))); raio[..., i] |= ndi.binary_dilation(m, np.ones((3, 3)))
    # na borda da imagem o vazio continua; sem cor certa por perto, todas concorrem
    perto[[0, -1], :, 1] = True; perto[:, [0, -1], 1] = True
    perto[..., 1] |= a[..., 3] < 0.985; perto[..., 1] &= a[..., 3] < 0.996      # ponto opaco não tem vazio: é daí que saía a fresta
    perto[~perto[..., 1:].any(-1), 2:] = True; perto[..., ~pode] = False
    certo = puro.copy(); certo[..., 1] = False
    W = np.zeros((h, w, len(P))); res = np.zeros((h, w))
    _separa(a, P, perto, raio, certo, W, res, False)
    perto[:] = pode; perto[..., 1] = a[..., 3] < 0.996      # onde a vizinhança não explica o ponto, qualquer cor da paleta concorre
    _separa(a, P, perto, raio, certo, W, res, True)
    return W, res, P

def sem_fantasma(W, a, P, maior=1.6):
    """Ponto miúdo de uma cor que se explica por tinta mais a cor vizinha é borda de traço, não peça: devolve à vizinha."""
    W = W.copy(); K = W.shape[2]; ww = np.zeros(3); N = ndi.uniform_filter(W, (5, 5, 1), mode='constant') * 25
    for k in range(2, K):
        L, n = ndi.label(W[..., k] > .05, np.ones((3, 3)))
        if not n: continue
        s = ndi.sum(W[..., k], L, range(1, n + 1)); y, x = np.nonzero(np.r_[False, s < maior][L])
        for j, i in zip(y, x):
            b = a[j, i]; m = 1e9; q = -1
            for c in range(1, K):
                if c == k or N[j, i, c] < max(1.5, N[j, i, k]) or (c == 1 and b[3] > .995): continue
                v = P[c] - P[0]; t = min(max(float((b - P[0]) @ v) / float(v @ v), 0.), 1.); e = np.abs(P[0] + t * v - b).max()
                if e < m: m = e; q = c; T = t
            if m < .055: W[j, i] = 0; W[j, i, 0] = 1 - T; W[j, i, q] = T; continue
            viz = [c for c in range(1, K) if c != k and N[j, i, c] > 1.5 and not (c == 1 and b[3] > .995)]; m = 1e9
            for u, c in enumerate(viz):
                for z in viz[u + 1:]:
                    e = _tres(P, c, z, b, ww)
                    if e < m: m = e; q = (c, z); T = ww.copy()
            if m < .0025: W[j, i] = 0; W[j, i, 0] = T[0]; W[j, i, q[0]] = T[1]; W[j, i, q[1]] = T[2]
    return W

@njit(cache=True)
def _emenda(I, alvo):
    DY = (0, 1, 1, 1, 0, -1, -1, -1); DX = (1, 1, 0, -1, -1, -1, 0, 1)
    h, w = I.shape; n = 0
    def v(y, x): return I[y, x] if 0 <= y < h and 0 <= x < w else 0.0
    def ponta(y, x, k, dy, dx):
        # (y+dy, x+dx) é a ponta de um traço que chega de k: segue para lá e não corre de lado
        t = I[y, x]
        if t < .3: return False
        seg = max(v(y + DY[k], x + DX[k]), v(y + DY[(k + 1) % 8], x + DX[(k + 1) % 8]), v(y + DY[(k + 7) % 8], x + DX[(k + 7) % 8]))
        lado = max(v(y + DY[(k + 2) % 8], x + DX[(k + 2) % 8]), v(y + DY[(k + 6) % 8], x + DX[(k + 6) % 8]))
        return seg >= .3 and lado < .4 * t
    def ligado(y, x, k, q):
        # as duas pontas já se tocam por fora do ponto?
        visto = 1 << k
        for _ in range(8):
            novo = visto
            for i in range(8):
                if not (visto >> i) & 1: continue
                for j in range(8):
                    if (novo >> j) & 1 or I[y + DY[j], x + DX[j]] < .2: continue
                    if abs(DY[i] - DY[j]) <= 1 and abs(DX[i] - DX[j]) <= 1: novo |= 1 << j
            if novo == visto: break
            visto = novo
        return (visto >> q) & 1 == 1
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if I[y, x] >= .28: continue
            m = 0.0
            for k in range(8):
                a = I[y + DY[k], x + DX[k]]
                if a < .3 or not ponta(y + DY[k], x + DX[k], k, 0, 0): continue
                for o in (4, 3, 5):
                    q = (k + o) % 8; b = I[y + DY[q], x + DX[q]]
                    if b < .3 or not ponta(y + DY[q], x + DX[q], q, 0, 0): continue
                    # de lado, vazio: senão o traço já passa por ali
                    if max(I[y + DY[(k + 2) % 8], x + DX[(k + 2) % 8]], I[y + DY[(k + 6) % 8], x + DX[(k + 6) % 8]]) > .3: continue
                    if ligado(y, x, k, q): continue
                    m = max(m, .85 * min(a, b))
            if m > I[y, x] + .1: alvo[y, x] = m; n += 1
    return n

def emenda(W):
    """A redução de 1996 às vezes pulou um ponto no meio de uma linha fina: devolve a tinta que faltou ali."""
    I = np.clip(W[..., 0], 0, 1); alvo = I.copy()
    L, q = ndi.label(I > .28, np.ones((3, 3)))              # pingo não é linha: só emenda traço de 5 pontos ou mais
    pinta = np.zeros(q + 1, bool)
    for i, o in enumerate(ndi.find_objects(L), 1): pinta[i] = max(o[0].stop - o[0].start, o[1].stop - o[1].start) < 5
    n = _emenda(np.where(pinta[L], 0, I), alvo)
    alvo = np.maximum(alvo, I)
    if n:
        W = W.copy(); g = (1 - alvo) / np.maximum(1 - I, 1e-6)
        W[..., 1:] *= g[..., None]; W[..., 0] = alvo
    return W, n
