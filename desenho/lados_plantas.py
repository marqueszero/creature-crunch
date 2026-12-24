"""As plantas e bichos que a borda partia ao meio, com a outra metade desenhada à mão: nenhuma é o espelho da de 1996. Entram por lados_pecas.QUEM.
arcos = contorno recortado (bico, curva, bico); cipo = braço de espinhos; limbo = folha com nervuras."""
import numpy as np
import contorno
from lab_frente import Folha as _Folha
from lab_lados import curva
E0, D1 = -107, 747; PRETO = (0, 0, 0, 255)
def tom(im, x, y, r=1): q = im[max(y - r, 0):y + r + 1, max(x - r, 0):x + r + 1].reshape(-1, 4); q = q[(q[:, 3] > 250) & (q[:, :3].max(1) > 60)]; return tuple(int(v) for v in np.median(q, 0))
def cola(im, x, y, f, lado): from lados_saguao import solta; return solta(im, x, y, f, lado)
class Folha(_Folha):
    """A folha que sabe o quanto cada altura tem de subir ou descer na emenda (posta pelo casa): o traço entorta antes de virar ponto, e continua seco."""
    desvio, corta = None, 0
    def _poe(s, pols, cor):
        if s.desvio:
            ys, dy, e, some = s.desvio; P = []
            for p in pols: p = np.array(p, float); p[:, 1] += np.interp(p[:, 1], ys, dy) * np.exp(-(np.maximum((p[:, 0] - e) * (1 if e > 300 else -1), 0) / some) ** 2); P.append(p)
            pols = P
        super()._poe(pols, cor)
def desvios(r, lado, alc=4.6, so=None, corta=0):
    """Na peça colada (imagem, x, y), cada traço de 1996 que chega à borda acha o seu do lado de fora: [(altura do de fora, quanto falta)]. so = [(y0, y1)] limita a altura."""
    o, X, Y = r; w = o.shape[1]; a = o.astype(float); esc = a[..., 3] / 255 * np.clip((110 - a[..., :3].max(-1)) / 80, 0, 1); d = 1 if lado == 'd' else -1; c = (640 - X) if lado == 'd' else (-1 - X); c -= d * corta
    def tracos(j):
        k = np.nonzero(esc[:, j] > .3)[0] if 0 <= j < w else []; return [(float((esc[g, j] * g).sum() / esc[g, j].sum()), len(g)) for g in np.split(k, np.nonzero(np.diff(k) > 1)[0] + 1) if len(g) and len(g) < 9]
    fora, perto, longe = tracos(c), tracos(c - 2 * d), tracos(c - 5 * d); P = []
    for m, _ in perto:
        q = min(longe, key=lambda z: abs(z[0] - m), default=(m, 0)); inc = (m - q[0]) / 3 if abs(m - q[0]) < 5 else 0; alvo = m + 2 * inc; z = min(fora, key=lambda z: abs(z[0] - alvo), default=(1e9, 0))
        if abs(z[0] - alvo) < alc and (so is None or any(u <= m + Y <= v for u, v in so)): P.append((z[0] + Y + .5, alvo - z[0]))
    L = []
    for v in sorted(P):
        if not L or (v[0] - L[-1][0] > .5 and v[0] + v[1] > L[-1][0] + L[-1][1] + .5): L.append(v)
    return L
def refaz(im, c, d, n):
    """As n colunas da borda (c, para dentro no sentido d) saem da vizinha boa, com cada traço seguindo na inclinação em que vinha."""
    im = im.copy(); a = im.astype(float); esc = a[..., 3] / 255 * np.clip((110 - a[..., :3].max(-1)) / 80, 0, 1); h = len(im)
    def tracos(j): k = np.nonzero(esc[:, j] > .3)[0]; return [float((esc[g, j] * g).sum() / esc[g, j].sum()) for g in np.split(k, np.nonzero(np.diff(k) > 1)[0] + 1) if 0 < len(g) < 9]
    b = c + d * n; perto, longe = tracos(b), tracos(b + 3 * d); L = []
    for m in perto:
        q = min(longe, key=lambda z: abs(z - m), default=1e9); L.append((m, (m - q) / 3 if abs(m - q) < 7 else 0.))
    if not L: ys, v = [0], [0]
    else: ys, v = zip(*L)
    for q in range(n):
        u = n - q; novo = np.maximum.accumulate(np.arange(h) + np.interp(np.arange(h), ys, v) * u); y = np.interp(np.arange(h), novo + np.arange(h) * 1e-6, np.arange(h)); p = a[:, b].copy(); p[:, :3] *= p[:, 3:] / 255; z = np.stack([np.interp(y, np.arange(h), p[:, k]) for k in range(4)], 1); z[:, :3] = np.where(z[:, 3:] > 0, z[:, :3] * 255 / np.maximum(z[:, 3:], 1), 0); im[:, c + d * q] = z.clip(0, 255).round()
    return im
def casa(g, lado, some=13., copia=0, corta=0, **k):
    """Desenha a peça, mede a emenda e desenha de novo com ela acertada. copia = quantas colunas da borda vieram do disco com o contorno fechado em pé: vale a vizinha de dentro."""
    def f(im, x, y):
        if copia: im = refaz(im, -x if lado == 'e' else 639 - x, 1 if lado == 'e' else -1, copia)
        Folha.corta = corta                                 # essas colunas do palco passam a ser nossas: o solta deixa o desenho de fora entrar até lá
        try: r = g(im, x, y)
        finally: Folha.corta = 0
        L = desvios(r, lado, corta=corta, **k)
        if not L: return r
        ys, dy = map(np.array, zip(*L)); Folha.desvio = (np.r_[ys[0] - 14, ys, ys[-1] + 14], np.r_[0, dy, 0], 640 - corta if lado == 'd' else corta, some); Folha.corta = corta
        try: return g(im, x, y)
        finally: Folha.desvio, Folha.corta = None, 0
    return f
def arcos(L):
    """[(x, y, barriga)]: de cada ponto ao seguinte vai um arco; barriga positiva pende para a direita de quem anda."""
    o = []
    for (a, b, k), (c, d, _) in zip(L, L[1:]):
        t = np.linspace(0, 1, 14)[:-1, None]; p, q = np.array([a, b], float), np.array([c, d], float); m = (p + q) / 2 + np.array([-(q - p)[1], (q - p)[0]]) * k; o.append((1 - t) ** 2 * p + 2 * t * (1 - t) * m + t * t * q)
    return np.vstack([*o, [L[-1][:2]]])
def fura(f, L, larg=1.8):
    m = contorno.pinta([np.asarray(L, float) - [f.x0, 0]], *f.a.shape[:2], 1.)[..., None]; f.a *= 1 - m; f.traco(L, larg, reto=True)
def cipo(f, eixo, larg, cor, fora, dentro, L=2.4, veio=True, semente=1, ini=0):
    """Braço que segue `eixo`; larg = [(0..1, largura)]; fora/dentro = espinhos de cada lado, em 0..1 do comprimento. O espinho aponta para a ponta do braço."""
    p = curva(eixo); d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; n = int(d[-1] / .6); u = np.linspace(0, d[-1], n); p = np.stack([np.interp(u, d, p[:, k]) for k in (0, 1)], 1); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); N = np.column_stack([-t[:, 1], t[:, 0]]); w = np.interp(u / d[-1], *zip(*larg)) / 2; g = np.random.default_rng(semente); B = []
    for s, E in ((-1, fora), (1, dentro)):
        b = p + N * (w * s)[:, None]; o = []; k = 0
        for e in sorted(E):
            i = int(e * n); q = g.uniform(5.5, 10.5) * min(1, w[i] / 12 + .35); a, z = max(i - int(4.5 / .6), k), min(i + int(3.6 / .6), n - 1); o += list(b[k:a]); base, fim = b[a], b[z]; bico = b[min(i + int(.62 * q / .6), n - 1)] + N[i] * s * q; h = np.linspace(0, 1, 9)[:, None]
            o += list((1 - h) ** 2 * base + 2 * h * (1 - h) * (b[i] + N[i] * s * q * .12) + h * h * bico); c = b[z] + N[z] * s * q * .1; o += list((1 - h[1:]) ** 2 * bico + 2 * h[1:] * (1 - h[1:]) * c + h[1:] ** 2 * fim); k = z
        B.append(np.array(o + list(b[k:])))
    f.cor(np.vstack([B[0], B[1][::-1]]), cor, True); [f.traco(q[ini:], L, reto=True) for q in B]; f.traco([B[0][-1], B[1][-1]], L, reto=True)
    if veio: f.traco(p[:int(n * .96)], 1.35, reto=True)
def limbo(f, cima, baixo, cor, larg=2.4, veios=(), fino=1.25):
    """Folha: cima e baixo vão da base à ponta."""
    a, b = curva(cima), curva(baixo); f.cor(np.vstack([a, b[::-1]]), cor, True); [f.traco(q, fino) for q in veios]; f.traco(a, larg, reto=True); f.traco(b, larg, reto=True)

def feto(im, x, y):                                         # Green House: o outro lado da planta de espinhos
    f = Folha(E0, D1, 480); cinza, oliva = tom(im, 6, 250 - y, 2), tom(im, 6, 290 - y, 2)
    # anel: mais estreito e mais caído que o da direita, some atrás do braço
    fora = [(3, 93.4), (-6, 93), (-15, 96), (-13, 86), (-20, 98), (-28, 104), (-37, 98), (-34, 110), (-39, 121), (-50, 119), (-42, 130), (-44, 143), (-55, 146), (-45, 153), (-45, 166), (-54, 174), (-43, 177), (-40, 190), (-45, 202), (-36, 202), (-33, 228)]; dentro = [(3, 113), (-6, 113), (-12, 120), (-6, 126), (-9, 131), (-13, 143), (-7, 148), (-15, 150), (-17, 163), (-10, 166), (-17, 171), (-16, 184), (-9, 189), (-15, 192), (-13, 204), (-9, 228)]
    F = arcos([(a, b, k) for (a, b), k in zip(fora, (0, 0, -.12, .12, .1, -.12, .14, .1, -.12, .14, .1, -.12, .14, .1, -.12, .14, .1, -.12, .14, .1, 0))]); D = arcos([(a, b, k) for (a, b), k in zip(dentro, (0, -.1, -.1, .12, .1, -.12, .12, .1, -.12, .12, .1, -.12, .12, .1, 0, 0))])
    f.cor(np.vstack([F, D[::-1]]), cinza, True); f.traco(F, 1.8, reto=True); f.traco(D, 1.8, reto=True); q = arcos([(4, 118, .1), (-6, 121.6, .1), (4, 126, 0)]); f.cor(q, cinza, True); f.traco(q, 1.7, reto=True); f.traco([(4, 101.4), (-8, 102.4), (-20, 110), (-28, 128), (-31, 152), (-29, 178), (-24, 200), (-20, 226)], 1.05)
    f.cor([(3, 204), (-5, 208), (-11, 214), (-12, 226), (3, 226)], cinza, True); f.traco([(4, 203.4), (-2, 206), (-8, 210.6), (-13, 217)], 1.8); f.cor([(3, 211), (-5, 213), (-16, 219), (-16, 228), (3, 228)], oliva, True); f.traco([(4, 210.6), (-4, 212.6), (-17, 219)], 1.8)
    # rebento oliva que sai detrás do braço e sobe para fora
    cipo(f, [(-34, 238), (-52, 224), (-70, 204), (-79, 180), (-92, 163)], [(0, 17), (.5, 13), (.85, 6), (1, .6)], oliva, (.34, .52, .7, .86), (.3, .45, .6, .75, .9), 1.8, False, 7)
    # braço cinza: sai do quadro descendo; braço oliva: chega ao chão mais adiante
    cipo(f, [(6, 241), (-14, 241), (-40, 247), (-66, 262), (-88, 286), (-104, 318), (-116, 356)], [(0, 43), (.5, 40), (1, 33)], cinza, (.62, .75, .9), (.2, .33, .47, .6, .74, .88), 1.9, False, 3); f.traco([(4, 234.6), (-14, 234.8), (-40, 241), (-64, 256), (-84, 280), (-99, 312), (-112, 352)], 1.05)
    cipo(f, [(6, 282), (-10, 283.4), (-30, 291), (-48, 307), (-60, 332), (-65, 366), (-68, 404), (-80, 440), (-103, 466), (-124, 478)], [(0, 39), (.3, 37), (.6, 32), (.85, 23), (1, 14)], oliva, (.17, .27, .38, .5, .6, .7, .8, .9), (.2, .3, .42, .53, .63, .74, .85), 1.9, False, 5); f.traco([(4, 278.6), (-12, 280), (-30, 287), (-47, 304), (-58, 332), (-63, 366), (-66, 404), (-78, 440), (-102, 466)], 1.05)
    # tronco: o pé de cá é mais curto e mais aberto
    B = arcos([(3, 302.6, 0), (-2, 299, .06), (-9, 303, -.1), (-14, 314, .3), (-18, 307, -.1), (-23, 326, .3), (-29, 321, -.1), (-29, 343, .25), (-37, 344, -.1), (-32, 361, .1), (-34, 378, .3), (-42, 381, -.12), (-34, 394, .1), (-36, 409, .3), (-45, 413, -.12), (-37, 425, .1), (-41, 440, .3), (-51, 442, -.12), (-45, 454, .1), (-53, 466, .3), (-63, 466, -.1), (-60, 486, 0)]); P = arcos([(3, 443, -.1), (-4, 441, -.1), (-9, 447, .3), (-7, 455, -.15), (-14, 454, .3), (-15, 464, -.15), (-22, 461, .2), (-26, 474, .2), (-34, 472, .1), (-38, 486, 0)])
    f.cor(np.vstack([B, P[::-1]]), cinza, True); f.traco(B, 1.9, reto=True); f.traco(P, 1.9, reto=True); f.traco([(4, 315.6), (-5, 309), (-14, 324), (-20, 350), (-22, 384), (-24, 420), (-34, 452), (-48, 484)], 1.05)
    return cola(im, x, y, f, 'e')

def topiaria(im, x, y):                                     # Hall 3, esquerda: a planta rendada; o galho de cá é mais baixo e as voltas são outras
    f = Folha(E0, D1, 480); c, v = tom(im, 12, 26), tom(im, 6, 342, 2)
    C = arcos([(-58, -6, .0), (-66, 9, -.25), (-49, 8, -.45), (-41, 17, .35), (-27, 15, .3), (-33, 31, .3), (-20, 47, .3), (-31, 61, .2), (-54, 44, -.16), (-88, 52, .1), (-70, 63, .3), (-73, 78, -.2), (-93, 84, .25), (-73, 96, .3), (-79, 112, -.2), (-91, 131, .12), (-72, 126, .3), (-60, 111, .28), (-34, 116, .24), (-25, 146, .22), (-28, 171, .25), (-15, 199, .3), (-23, 213, .2), (-27, 232, .26), (-8, 268, .3), (-17, 283, -.3), (-11, 311, 0)])
    f.cor(np.vstack([[[3, -6]], C, [[3, 311]]]), c, True); f.traco(C, 1.8, reto=True); fino = 1.1
    fura(f, curva([(3, -4), (-5, -4), (-6, 3), (-1, 7), (3, 5)]), 1.6); fura(f, curva([(-14, 21), (-20, 23), (-19, 30), (-12, 30), (-14, 21)])); fura(f, curva([(-46, 69), (-53, 73), (-54, 82), (-47, 88), (-39, 84), (-38, 75), (-46, 69)])); fura(f, curva([(-17, 98), (-22, 101), (-20, 108), (-14, 106), (-17, 98)]))
    f.traco([(-52, 78), (-47, 80), (-46, 76)], fino); f.bola((-52, 107), 4.6, PRETO); f.bola((-52, 107), 3.4, c)
    for q in ([(4, 33), (-5, 33.6), (-9, 40), (-4, 45.6), (-1, 41), (-6, 38)], [(4, 76), (-5, 77), (-15, 72), (-26, 74), (-31, 82), (-26, 90), (-18, 87), (-20, 80)], [(4, 85.6), (-4, 91), (-7, 100), (-17, 106)], [(4, 126.2), (-6, 127), (-16, 122), (-19, 113), (-14, 107)], [(4, 142), (-3, 143), (-6, 147), (-2, 150.6), (-8, 155), (-3, 159.4), (4, 159)], [(4, 182), (-6, 183), (-12, 177), (-9, 169), (-2, 170), (-3, 176)], [(4, 189), (-3, 190), (-4, 194.6), (4, 196)], [(9, 200), (-3, 201), (-12, 200)], [(5, 215.4), (-4, 216), (-15, 214)], [(4, 214), (-5, 222), (-6, 231), (-1, 236), (3, 232)]): f.traco(q, fino)
    for q in ((-6, 209), (-12.4, 208)): f.bola(q, 2.4, PRETO); fura(f, curva([(q[0] - 1.6, q[1]), (q[0], q[1] - 2), (q[0] + 1.6, q[1]), (q[0], q[1] + 2), (q[0] - 1.6, q[1])]), .9)
    fura(f, curva([(2, 285), (-3, 288), (-5, 296), (-3, 303), (2, 304), (3, 294), (2, 285)]), 1.6)
    # vaso
    corpo = [(3, 313), (-19, 318), (-14, 367), (3, 368)]; f.cor(corpo, v, True); f.traco([(-18, 322), (-13.6, 367.6), (4, 368)], 2, reto=True); f.traco([(4, 362.6), (-14, 362)], 1.5); f.traco([(4, 348.6), (-15.6, 347)], 1.1)
    aba = arcos([(3, 312.4, 0), (-21, 310.6, .0), (-25, 317, -.3), (-19, 324, -.2), (-16, 319, -.45), (-11, 319.6, -.5), (-5, 319, -.5), (3, 319.6, 0)]); f.cor(aba, v, True); f.traco(aba, 1.9, reto=True)
    for a, b in ((-14, -10.6), (-9.6, -7.4), (-3.4, -2.6)): f.traco([(a, 326), (b, 361)], 1.1)
    f.traco([(-5, 368), (-4, 379), (-9, 389), (-18, 388), (-20, 379), (-14, 375), (-11, 381)], 1.8); f.traco([(4, 378), (-1, 384), (-1, 392)], 1.7)
    return cola(im, x, y, f, 'e')

def palmeira(im, x, y):                                     # Hall 3, direita: as folhas de lá têm outro tamanho e outra queda
    f = Folha(E0, D1, 480); c, v, tr = tom(im, 625 - x, 60), tom(im, 634 - x, 360), (150, 142, 66, 255)
    f.cor([(642, 70), (655, 70), (654, 324), (642, 324)], tr, True); f.traco([(642.4, 70), (641.6, 200), (642.6, 324)], 1.8); f.traco([(655, 70), (653.6, 200), (654.6, 324)], 1.8)
    for q in (176, 262, 312, 318): f.traco([(642.6, q + 1), (648, q + 3.6), (654, q)], 1.3)
    # vaso
    f.cor([(636, 330), (671, 332), (661, 390), (636, 390)], v, True); f.traco([(670.6, 334), (666, 362), (660.4, 390.4), (636, 390.6)], 2.2, reto=True); f.traco([(635, 370.6), (648, 373), (664.4, 370)], 1.4)
    for q in ([(637, 341), (638, 366), (638.4, 389)], [(647, 341), (647.6, 389)], [(657, 341), (653.6, 389)], [(664.6, 341), (658, 384)]): f.traco(q, 1.4)
    aba = arcos([(636, 322.4, 0), (678, 324, -.0), (680.5, 335, -.3), (670, 340, -.4), (667, 331, -.55), (658, 332, -.7), (649, 331, -.6), (642.6, 332, -.4), (636, 340, 0)]); f.cor(aba, v, True); f.traco(aba, 2.2, reto=True)
    k = [(636, 390.4), (660, 390.4), (664, 396), (660, 403.6), (648, 404.6), (636, 402.6)]; f.cor(k, v, True); f.traco([(660, 390.4), (664, 396), (660, 403.4), (648, 404.8), (636, 402.4)], 2.1); f.traco([(635, 418.2), (640, 413), (642, 404.6)], 2.1); f.traco([(656, 404.4), (657, 413), (664, 420), (675, 419), (680, 411), (676, 403.6), (668, 404.6), (666.6, 410), (671, 412)], 2.1)
    # nó, folhas de baixo para cima
    no = [(636, 280.4), (642, 275), (653, 274.6), (661, 282), (663, 292), (657, 302), (648, 305.4), (640, 304), (636, 301.4)]; f.cor(curva(no), c, True); f.traco(no, 2.2)
    m = [(636, 247.6), (640, 254), (647, 262), (653, 252), (656, 238), (655, 222)]; f.cor(np.vstack([curva(m), [[636, 222]]]), c, True); f.traco(m, 2.1); f.traco([(646, 232), (648, 244), (647, 256)], 1.2)
    limbo(f, [(636, 197), (641, 194.4), (652, 194), (665, 199), (675, 211), (680, 228), (690, 240), (701, 243)], [(636, 226.6), (643, 224.4), (651, 227), (660, 235), (672, 245), (687, 248.6), (701, 243)], c, 2.2, ([(648, 200), (660, 212), (668, 228), (684, 242)], [(656, 207), (667, 206)], [(663, 219), (676, 221)], [(666, 226), (660, 233)]))
    f.traco([(635, 201.8), (642, 200.6), (648, 200)], 1.3); limbo(f, [(636, 180.4), (642, 177.4), (652, 177), (666, 173), (680, 175)], [(636, 192), (646, 192.6), (659, 189), (671, 181), (680, 175)], c, 2, ([(635, 187.2), (650, 185), (668, 179)],))
    b = [(636, 169), (641, 173), (650, 173), (656, 168), (657, 161)]; f.cor([*curva(b), (636, 160)], c, True); f.traco(b, 2)
    f.cor([(636, 84), (645, 84), (645, 106), (636, 106)], c, True); limbo(f, [(642, 86), (656, 87), (668, 96), (677, 111), (678, 126)], [(642, 108), (654, 112), (666, 119), (678, 126)], c, 2.2, ([(646, 97), (660, 102), (672, 117)], [(657, 88), (657, 101)])); f.traco([(635, 92.4), (643, 92)], 1.3)
    limbo(f, [(636, 103), (640, 100), (649, 98.6), (662, 104), (676, 118), (685, 138), (692, 160), (704, 177)], [(636, 162.2), (650, 160.6), (664, 160), (678, 164), (691, 172), (704, 177)], c, 2.6, ([(648, 112), (662, 126), (676, 146), (697, 173)], [(661, 125), (674, 119)], [(670, 137), (684, 138)], [(662, 126), (659, 143), (661, 159)], [(676, 146), (674, 162)])); f.traco([(635, 126), (640, 122), (644, 117)], 1.3); f.traco([(635.4, 134), (638, 143), (643, 152)], 1.3)
    limbo(f, [(636, 34.4), (641, 39), (645, 45), (650, 35), (664, 30), (682, 36), (694, 52), (698, 74), (708, 92), (724, 101)], [(636, 82), (650, 81), (664, 80), (678, 86), (694, 98), (709, 103), (724, 101)], c, 2.7, ([(646, 58), (662, 50), (677, 56), (687, 76), (711, 98)], [(662, 50), (664, 31)], [(677, 57), (692, 51)], [(668, 52), (667, 66), (670, 81)], [(686, 74), (680, 86)]))
    f.traco([(635, 48), (640, 61), (643, 73)], 1.4); limbo(f, [(636, 4.8), (642, 10), (646, 15), (651, 6), (660, -5), (700, -8), (727, 6), (739, 30), (738, 54), (731, 76)], [(636, 33.6), (641, 37), (645, 42), (655, 32), (672, 27), (691, 30), (709, 41), (722, 57), (731, 76)], c, 2.8, ([(652, 24), (668, 12), (692, 8), (712, 18), (726, 42), (731, 70)], [(686, 9), (680, -3)], [(708, 15), (720, 3)], [(722, 34), (738, 32)], [(690, 9), (694, 20), (692, 30)], [(711, 17), (709, 40)]))
    return cola(im, x, y, f, 'd')
topiaria, palmeira = casa(topiaria, 'e'), casa(palmeira, 'd')

def samambaia(im, x, y):                                    # Trophy Room: uma folha em pé, uma deitada e uma caída, nenhuma igual às de lá
    im = im.copy(); f = Folha(E0, D1, 480); c = tom(im, 12, 410 - y, 2); f.cor([(3, 361), (-2, 367), (-10, 372), (-24, 390), (-30, 396), (-30, 424), (-14, 440), (-22, 486), (3, 486)], c, True)
    limbo(f, [(-34, 420), (-52, 400), (-74, 390), (-93, 391), (-116, 402)], [(-30, 446), (-52, 430), (-74, 421), (-94, 414), (-116, 402)], c, 3, ([(-34, 432), (-56, 414), (-78, 405), (-106, 401)], [(-58, 414), (-60, 396)], [(-74, 406), (-80, 391)], [(-70, 407), (-73, 420)], [(-52, 417), (-50, 429)]))
    limbo(f, [(3, 356), (-3, 367), (-8, 349), (-17, 331), (-31, 312)], [(-24, 412), (-33, 388), (-37, 362), (-36, 336), (-31, 312)], c, 3.6, ([(-8, 400), (-19, 372), (-26, 344), (-30, 320)], [(-11, 382), (-3, 374)], [(-19, 371), (-9, 358)], [(-21, 366), (-36, 366)], [(-26, 346), (-17, 335)], [(-27, 341), (-36, 342)]))
    f.traco([(4, 363), (0, 370), (-2, 380)], 1.3); f.traco([(4, 371), (1, 378), (0, 388)], 1.5); f.traco([(4, 394.8), (-3, 388)], 1.3)
    limbo(f, [(3, 420), (-8, 405), (-26, 397), (-48, 402), (-66, 420), (-76, 446), (-79, 472), (-90, 490)], [(-8, 440), (-26, 440), (-44, 450), (-60, 468), (-72, 490), (-90, 490)], c, 3.6, ([(0, 424), (-24, 415), (-46, 422), (-62, 444), (-74, 484)], [(-22, 415), (-28, 398)], [(-34, 416), (-45, 402)], [(-50, 427), (-67, 421)], [(-59, 441), (-76, 447)], [(-28, 416), (-28, 439)], [(-45, 422), (-42, 448)], [(-58, 440), (-55, 460)]))
    f.cor([*curva([(3, 433), (-1, 429.6), (-12, 440), (-24, 456), (-31, 486)]), (3, 486)], c, True); f.traco([(4, 419), (1, 424), (-1, 430)], 3); f.traco([(4, 433.6), (-1, 429.6), (-12, 439), (-24, 456), (-31, 486)], 3.8)
    for q in ([(-2, 446), (-9, 462), (-12, 484)], [(-7, 456), (-21, 458)], [(-10, 468), (-27, 472)], [(-6, 453), (3, 463)]): f.traco(q, 1.3)
    return cola(im, x, y, f, 'e')

COSTURA = (178, 66, 66, 255)
def ponto(f, L, n, c=COSTURA):
    p = curva(L); f.traco(p, 1.2, c, reto=True)
    for k in np.linspace(.12, .9, n): i = int(k * (len(p) - 1)); t = p[min(i + 1, len(p) - 1)] - p[i - 1]; t = t / np.linalg.norm(t); m = np.array([-t[1], t[0]]); f.traco([p[i] - m * 4 + t * .8, p[i] + m * 4 - t * .8], 1.1, c, reto=True)
def gorila(im, x, y):                                       # Trophy Room: costas, braço e pé do gorila de pelúcia
    im = im.copy(); im[:, 639 - x] = im[:, 638 - x]; f = Folha(E0, D1, 480); c = tom(im, 600 - x, 330 - y, 2)
    costas = [(634, 143.5), (641, 143.4), (650, 144.4), (667, 151), (682, 165), (692, 183), (698, 203)]; braco = [(698, 203), (706, 224), (708, 244)]; tuf = [(708, 244), (713, 240), (711, 254)]; baixo = [(711, 254), (717, 282), (716, 312), (708, 342), (704, 362), (706, 380), (700, 394), (688, 402), (677, 399), (674, 388)]
    perna = arcos([(680, 380, 0), (676, 408, .1), (671, 404, .1), (668, 424, .15), (661, 414, .1), (656, 432, .15), (650, 419, .1), (645, 432, .1), (638, 417, 0)])
    pe = [(638, 442.4), (652, 443), (668, 440), (676, 432), (674, 421), (664, 414), (638, 414)]; f.cor(curva(pe[:-1]).tolist() + [pe[-1]], c, True); f.traco(pe[:-1], 2.3); f.traco([(641, 434), (652, 435)], 1.6)
    f.cor(np.vstack([[[636, 300], [690, 300]], perna]), c, True); f.traco(perna, 1.8, reto=True)
    f.cor(np.vstack([curva(costas), curva(braco), np.array(tuf), curva(baixo), [[660, 372], [636, 372]]]), c, True); f.traco(costas, 3); f.traco(braco, 2.6); f.traco(tuf, 2.2, reto=True); f.traco(baixo, 2.6)
    f.traco([(636, 354.9), (641, 352.4), (649, 350.2), (661, 352), (671, 360)], 1.4)                                 # coxa
    f.traco([(636, 251.4), (644, 260), (654, 279), (661, 306), (664, 334), (668, 352), (674, 372), (674, 388)], 2.3)   # braço por dentro
    f.traco([(637, 217), (640.6, 225), (638, 236)], 2.6)
    for q in ([(683, 372), (684, 386), (680, 396)], [(692, 370), (694, 383), (690, 397)]): f.traco(q, 1.8)
    ponto(f, [(636, 169), (652, 169), (668, 176), (680, 188)], 4); ponto(f, [(668, 352), (684, 349), (704, 354)], 4); ponto(f, [(638.5, 390), (650, 398), (664, 402)], 3)
    return cola(im, x, y, f, 'd')
def tampa(dx, dy, giro=0.):
    """A tampa da cabeça aberta (quadros 190 e 191): aro, forro escuro e a calota com o tufo, como no 189, tombada para trás."""
    def g(im, x, y):
        im = im.copy(); im[:, 639 - x] = im[:, 638 - x]; f = Folha(E0, D1, 480); c = tom(im, 600 - x, 150 - y, 2); r, e = tom(im, 632 - x, 134 + dy - y, 1), tom(im, 636 - x, 121 + dy - y, 1); r = (118, 112, 104, 255); P = lambda L: [(a + dx, b + dy) for a, b in L]
        cal = P([(634, 144.4), (648, 143.6), (664, 136), (676, 124), (685, 121), (691, 114), (689, 106), (681, 102), (676, 94), (668, 90)]); f.cor([*curva(cal), *P([(652, 112)])], c, True); f.traco(cal, 2.3)
        for q in ([(689, 107), (697, 104), (703, 106)], [(690, 112), (699, 112), (704, 116)], [(686, 103), (692, 97)]): f.traco(P(q), 1.2)
        aro = P([(636, 112.2), (641, 108.8), (648, 102.2), (657, 94), (666, 89), (670, 92.4), (668, 101), (660, 113), (649, 125), (636, 135.4)]); dentro = P([(636, 115.8), (641, 112.4), (648, 105.8), (656.6, 98), (663.6, 94), (665, 97), (662, 104), (654, 114.6), (645, 123.4), (636, 129.4)])
        f.cor(curva(aro), r, True); f.traco(aro, 2.2); f.cor(curva(dentro), e, True); f.traco(dentro, 1.7); return cola(im, x, y, f, 'd')
    return g
