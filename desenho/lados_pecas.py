"""Complete objects clipped by the original stage within the same 1× sprite. estende(scene, drawing) returns
(larger image, x, y) or None.
Each function gets a sprite with its edge column already corrected. Use game coordinates. Skip objects
hidden by painted posts or corners."""
import numpy as np
from scipy import ndimage as ndi
from lab_lados import curva
from recorta import MIDIA, desenho, acerta
import lados_saguao, lados_madeira
from lados_plantas import Folha, casa, feto, topiaria, palmeira, samambaia, gorila, tampa
E0, D1 = -107, 747; PRETO = (0, 0, 0, 255)

def tom(im, x, y, r=1): q = im[max(y - r, 0):y + r + 1, max(x - r, 0):x + r + 1].reshape(-1, 4); q = q[q[:, 3] > 250]; return tuple(int(v) for v in np.median(q, 0))
def junta(im, x, y, f, lado):
    """Join the sheet to the sprite, keeping sprite pixels onstage and sheet pixels outside."""
    n = f.final(); h = n.shape[0]; y0 = min(y, 0) if False else 0; o = np.zeros((max(h, y + im.shape[0]) - y0, (im.shape[1] + x - E0) if lado == 'e' else D1 - x, 4), np.uint8)
    if lado == 'e': o[:h, :-E0] = n[:, :-E0]; o[y:y + im.shape[0], -E0:] = im[:, -x:]; X = E0
    else: o[y:y + im.shape[0], :640 - x] = im[:, :640 - x]; o[:h, 640 - x:] = n[:, -(D1 - 640):]; X = x
    ys, xs = np.nonzero(o[..., 3] > 0); a, b, c, d = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1; return o[a:b, c:d], X + c, int(a)
def espelha(im, x, eixo, lado, y0=None, y1=None, n=107, abre=1.):
    """Mirror the visible half about eixo (axis) onto a separate sheet 107 points wide
    and as tall as the sprite."""
    h = im.shape[0]; o = np.zeros((h, 107, 4), np.uint8)
    for k in range(107):
        if (107 - k if lado == 'e' else k) > n: continue
        X = E0 + k if lado == 'e' else 640 + k; m = int(np.floor(eixo - (X + .5 - eixo) / abre)); m = max(m, 0) if lado == 'e' else min(m, 639); j = m - x
        if 0 <= j < im.shape[1]: o[y0 or 0:y1 or h, k] = im[y0 or 0:y1 or h, j]
    return o
def poe(f, o, x, y):
    """Overlay an image on the sheet."""
    a = o[..., 3:].astype(float) / 255; H = min(o.shape[0], f.a.shape[0] - y); X = x - f.x0; s = f.a[y:y + H, X:X + o.shape[1]]; f.a[y:y + H, X:X + o.shape[1]] = np.concatenate([o[..., :3] / 255. * a, a], -1)[:H] + s * (1 - a[:H])
def cruza(im, x, col):
    """Find centers of black strokes crossing stage column col in sprite y coordinates."""
    c = im[:, col - x].astype(int); m = np.nonzero((c[:, 3] > 120) & (c[:, :3].max(1) < 70))[0]
    return [float(g.mean()) + .5 for g in np.split(m, np.nonzero(np.diff(m) > 1)[0] + 1) if len(g)]

def escada(im, x, y):                                       # Hall 1. Handrail, baluster, step and table.
    t = lambda a, b: tom(im, a, b - y); f = Folha(E0, 2, 480); corr, esc, piso, frente, tampo, testa, gav = t(40, 160), t(82, 240), t(20, 340), t(25, 370), t(45, 412), t(60, 440), t(20, 475)
    f.cor([(2, 340), (2, 480), (E0 - 3, 480), (E0 - 3, 262), (-46, 262), (-46, 340)], frente, True)
    f.cor([(2, 335), (-46, 335.4), (-46, 348), (2, 345)], piso, True); f.traco([(4, 335), (-46, 335.4)], 1.7, reto=True); f.traco([(4, 344.8), (-46, 348)], 1.5, reto=True)
    nariz = [(-60, 262.5), (-46, 263), (-37, 266.5), (-34.5, 270.5), (-39, 275.5), (-46.5, 280)]
    f.cor([(E0 - 3, 262), *curva(nariz)[:-1], (-46, 276), (E0 - 3, 276)], piso, True); f.cor([(-46, 280), (-36, 272), (E0 - 3, 275.5), (E0 - 3, 300), (-46, 300)], frente, True)
    f.traco([(E0 - 3, 262), (-60, 262.5)], 1.8, reto=True); f.traco(nariz, 1.8); f.traco([(-34.5, 270.5), (E0 - 3, 276)], 1.5, reto=True); f.traco([(-46.5, 280), (-46, 348)], 1.8, reto=True)
    alto, baixo = [(3, 106), (0, 102.8), (-14, 87), (-38, 57), (-62, 25), (-84, -8)], [(12, 156), (0, 145), (-24, 119), (-50, 87), (-78, 49), (-104, 9), (-112, -6)]
    f.cor([*curva(alto), *curva(baixo)[::-1]], corr, True); f.traco(alto, 2.2); f.traco(baixo, 1.8)
    # baluster with three twisted sections matching the others
    eixo = lambda v: -62.5 + 7.5 * v
    for a, b, w in ((.09, .385, 7.4), (.385, .68, 6.4), (.68, .955, 6.4)):
        v = np.linspace(0, 1, 9); yy = lambda q: 68 + 203 * (a + (b - a) * q); L = [(eixo(a + (b - a) * q) - w * np.sin(np.pi * q) ** .8 - .8, yy(q)) for q in v]; R = [(eixo(a + (b - a) * q) + w * np.sin(np.pi * q) ** .8 + .8, yy(q)) for q in v]
        f.cor(np.vstack([curva(L), curva(R)[::-1]]), esc, True); f.traco(L, 1.7); f.traco(R, 1.7)
    for (cx, cy), rx, ry, g in (((-62, 84), 8.6, 3.4, 0), ((-62, 73.5), 14.6, 6., -3), ((-54.6, 262), 8.2, 3., 0), ((-54.4, 268), 13., 4., 0)): f.bola((cx, cy), rx + .9, PRETO, ry + .9, g); f.bola((cx, cy), rx - .8, esc, ry - .8, g)
    # extend the tabletop, front and drawer out of frame
    f.cor([(2, 402), (E0 - 3, 418.6), (E0 - 3, 468), (2, 439.6)], tampo, True); f.cor([(2, 439.6), (E0 - 3, 468), (E0 - 3, 500), (2, 465.4)], testa, True); f.cor([(2, 465.4), (E0 - 3, 496), (E0 - 3, 500), (2, 500)], gav, True)
    f.traco([(4, 401.8), (E0 - 3, 418.6)], 1.8, reto=True); f.traco([(4, 439.2), (E0 - 3, 468)], 1.7, reto=True); f.traco([(4, 464.9), (E0 - 3, 496)], 1.8, reto=True)
    for q in ([(3, 414.5), (-8, 419), (-30, 420), (-52, 427), (-80, 428), (-110, 436)], [(3, 428), (-18, 434), (-40, 436), (-66, 444), (-88, 446), (-110, 455)], [(3, 448.6), (-20, 455), (-46, 459), (-70, 468), (-110, 477)], [(3, 455.8), (-26, 463), (-50, 470), (-78, 476)], [(-74, 415), (-60, 418), (-48, 414), (-36, 411)]): f.traco(q, 1.4)
    f.traco([(-56, 433), (-66, 431.5), (-74, 433.5), (-70, 436.6), (-58, 436), (-56, 433)], 1.3)
    return junta(im, x, y, f, 'e')

def lampiao(im, x, y):                                      # Hall 1. Complete the far half of the glass and close the chain loops.
    f = Folha(640, D1, 480); poe(f, espelha(im, x, 641.5, 'd', 0, 97 - y, 35), 640, y); c = [v + y for v in cruza(im, x, 639) if 97 < v + y < 165]
    k = 0
    while k + 1 < len(c):
        a, b = c[k], c[k + 1]; r = min(max((b - a) * .62, 2.), 8.); f.traco([(638.5, a), (640, a), (640 + r * .8, a + (b - a) * .18), (640 + r, (a + b) / 2), (640 + r * .8, b - (b - a) * .18), (640, b), (638.5, b)], 1.5); k += 2
    return junta(im, x, y, f, 'd')

def comoda(im, x, y):                                       # Bathroom. Palm, pot and the other half of the dresser.
    t = lambda a, b: tom(im, a, b - y); f = Folha(E0, 2, 480); verde, vaso, pau, escuro, puxa = t(10, 160), t(2, 250), t(20, 330), t(15, 289), t(3, 323)
    o = espelha(im, x, -6, 'e', 0, 262 - y); f2 = Folha(E0, 0, 480); poe(f2, o, E0, y); f.a[:, :107] = f2.a[:, :107]
    topo = [(2, 107.4), (0, 108.8), (-3, 111.4), (-6, 114), (-9, 111.4), (-12, 108.8), (-14, 107.4)]
    f.a[:112, 95:107] = 0; f.cor([*topo, (-14, 240), (2, 240)], verde, True); f.traco(topo, 1.9, reto=True)
    f.cor([(3, 236.6), (-16.5, 236.6), (-15.4, 262), (3, 262)], vaso, True); f.traco([(4, 236.4), (-16.8, 236.6), (-15.2, 262)], 1.6, reto=True)
    s = lambda px, y0, m: (px, y0 + m * px)
    corpo = [(2, 284), (-48, 262), (-51, 446), (-49, 476), (-41, 478), (-36, 445), (2, 440)]
    f.cor(corpo, pau, True)
    pe = [(-36, 445), (-31, 447.5), (-28, 454), (-35, 460), (-37, 466), (-31, 474), (-41, 478), (-46, 470), (-44, 462), (-46, 452)]; f.cor(pe, escuro); f.traco([*pe, pe[0]], 1.7)
    f.traco([(-48, 262), (-51, 446), (-49, 476), (-41, 478.4)], 1.8, reto=True); f.traco([(3, 440), (-36, 445)], 1.7, reto=True)
    f.cor([s(2, 277.6, .43), s(-54, 277.6, .43), (-49, 266), s(2, 285.6, .43)], escuro, True); f.traco([s(4, 285.6, .43), (-49, 266), (-54, 254.4)], 1.7, reto=True)
    f.cor([s(2, 262.6, .43), s(-54, 262.6, .43), s(-54, 277.6, .43), s(2, 277.6, .43)], pau, True); f.traco([s(4, 262.6, .43), s(-54, 262.6, .43), s(-54, 277.6, .43), s(4, 277.6, .43)], 1.9, reto=True)
    f.traco([s(4, 298, .44), s(-33, 298, .43), (-34, 337), (4, 346.4)], 1.5, reto=True); f.traco([s(4, 357.6, .3), s(-35, 357.6, .3), (-37, 410), (4, 410)], 1.5, reto=True)
    for cy in (323, 385.6): f.bola((-.5, cy), 8.8, PRETO, 6.4); f.bola((-.5, cy), 7.2, puxa, 4.8)
    return junta(im, x, y, f, 'e')

def comum(a): q = a.reshape(-1, 4); q = q[(q[:, 3] > 250) & (q[:, :3].max(1) > 90)]; u, n = np.unique(q, axis=0, return_counts=True); return u[n.argmax()]   # most frequent color
def folhagem(im, x, y):                                     # Bedroom right. Finish the leaf and pot fringe.
    f = Folha(640, D1, 480); v = tom(im, 610 - x, 170 - y); L = [(638, 242.6), (642, 241.8), (650, 240.4), (656.5, 243.6), (653.5, 251), (647.5, 257.6), (642, 260.4), (638, 261.4)]; f.cor(curva(L), v, True); f.traco(L, 1.8)
    for q in ([(638, 369), (643, 368.6), (646, 372), (642, 374.6), (638, 374.4)], [(638, 377), (642.6, 378.6), (643.4, 383), (640, 384.4), (638, 383)]): f.cor(curva(q), (222, 226, 226, 255), True); f.traco(q, 1.4)
    return junta(im, x, y, f, 'd')

def apara(lado):
    """Trim the slight original overhang at the stage edge so the sprite disappears
    behind the painted foreground."""
    def f(im, x, y): return (im[:, max(-x, 0):], max(x, 0), y) if lado == 'e' else (im[:, :640 - x], x, y)
    return f
def calendario(im, x, y):                                   # Hall Closet. Complete the frame and wire up to the nail.
    f = Folha(E0, 2, 480); lar, bra, cel = tom(im, 4, 29), (228, 235, 243, 255), (206, 222, 238, 255); T, T2, B2, B = [(lambda x, a=a, m=m: a + m * x) for a, m in ((21.6, .125), (36, .125), (138.6, .075), (150, .08))]; X = -34
    f.cor([(2, T(2)), (X, T(X)), (X, B(X)), (2, B(2))], lar, True); f.cor([(2, T2(2)), (X + 14, T2(X + 14)), (X + 14, B2(X + 14)), (2, B2(2))], bra, True); f.cor([(2, 63.4), (X + 22, 61.6), (X + 21, 124), (2, 125.4)], cel, True)
    f.traco([(3, T(3)), (X, T(X)), (X, B(X)), (3, B(3))], 1.7, reto=True); f.traco([(3, T2(3)), (X + 14, T2(X + 14)), (X + 14, B2(X + 14)), (3, B2(3))], 1.5, reto=True); f.traco([(X, T(X)), (X + 14, T2(X + 14))], 1.3, reto=True); f.traco([(X, B(X)), (X + 14, B2(X + 14))], 1.3, reto=True)
    f.traco([(3, 63.5), (X + 22, 61.6), (X + 21, 124), (3, 125.5)], 1.3, reto=True)
    f.cor([(2, 41.6), (-2, 41.2), (-2.4, 54.6), (2, 55)], cel, True); f.traco([(3, 41.6), (-2, 41.2), (-2.4, 54.6), (3, 55)], 1.2, reto=True)
    for a in (84, 94.5, 105): f.traco([(3, a), (X + 22, a - .6)], 1.2, reto=True)
    f.traco([(3, 19.6), (-6, 22.4), (X + 26, T(X + 26))], 1.3, reto=True); return junta(im, x, y, f, 'e')
def vidrinho(im, x, y):
    f = Folha(E0, 2, 480); poe(f, espelha(im, x, 14.6, 'e', n=20), E0, y); return junta(im, x, y, f, 'e')
def planta(im, x, y):                                       # Hall Closet. Taper the hanging plant leaves behind the upright.
    return apara('d')(im, x, y)

def abajur(im, x, y):                                      # Bedroom 2. Complete the lampshade and vase. During the whip motion, mirror around the bending axis of the shade and stem row by row.
    f = Folha(E0, 2, 480); o = espelha(im, x, 12.3, 'e', n=60); z, zx, _ = desenho('Bedroom 2', 579); z = np.array(z); creme = lambda a: (a[..., 3] > 60) & (a[..., :3].min(-1) > 140); fim = lambda a, X: np.array([(np.nonzero(l > 60)[0].max() + X + 1) if (l > 60).any() else np.nan for l in a[..., 3]])
    faixa = lambda a: (lambda n: (n.min(), n.max() + 2))(np.nonzero(creme(a).sum(1) > 3)[0]); a0, a1 = faixa(im); b0, b1 = faixa(z); w0 = fim(z, zx) - 12.3; r = fim(im, x); L = np.arange(a0, a1 + 1); w = np.interp((L - a0) / (a1 - a0), np.linspace(0, 1, b1 - b0 + 1), w0[b0:b1 + 1]); c = np.polyval(np.polyfit(L - a0, r[L] - w, 4), L - a0)
    if c[0] < 16:                                          # use a fixed axis when tilted toward us. Remove the duplicate stem.
        v = np.nonzero(im[a1:, -x, 3] < 60)[0]; v = v[v < 80] + a1
        if len(v) > 20:
            m = (o[..., 3] > 60) & (o[..., 0] > 190) & (o[..., 1] > 170) & (o[..., 2] < 90); J = np.nonzero(m.any(0))[0]
            for j in range(max(J.min() - 4, 0), 107) if len(J) else (): k = np.nonzero(creme(o[:, j]))[0]; o[(k[-1] + 3 if len(k) else 0):v[-1], j] = 0
            o[m] = 0
        if im.shape[:2] == (283, 64):                      # at rest the top left edge already shows on stage. Flare it down from there without adding another rim.
            for k in range(0, a0 + 52):
                d = 5.4 * min(1., (a0 + 52 - k) / 40); q = np.arange(107) - d; g = o[k, :107].astype(float); g[:, :3] *= g[:, 3:] / 255; g = np.stack([np.interp(q, np.arange(107), g[:, c]) for c in range(4)], 1); g[:, :3] *= 255 / np.maximum(g[:, 3:], 1); o[k, :107] = np.where(g[:, 3:] > 8, g, 0).clip(0, 255).round()
            o[:a0 + 9] = 0
        for k in range(a0 + (24 if im.shape[:2] == (283, 64) else 0), a1 - 20):
            if im[k, -x, 3] > 200 and o[k, 106, 3] < 60: o[k, 105:107] = (0, 0, 0, 110), (0, 0, 0, 255)      # close the outline at the top of the shade
        poe(f, o, E0, y); return junta(im, x, y, f, 'e')
    ama = (im[..., 3] > 60) & (im[..., 0] > 200) & (im[..., 1] > 180) & (im[..., 2] < 90); H = np.array([k for k in range(a1 + 6, im.shape[0]) if 3 < ama[k].sum() < 14]); base = H.max(); ch = np.array([np.nonzero(ama[k])[0].mean() + x + .5 for k in H]); o[:base + 1] = 0; xs = E0 + np.arange(107) + .5
    for k, e in zip(L, c):
        if im[k, -x, 3] > 60 or 2 * e - r[k] < -1:
            q = np.floor(2 * e - xs).astype(int) - x; m = (q >= 0) & (q < im.shape[1]); o[k, m] = im[k, q[m]]; o[k, (q < 2) & (xs < 0) & (k < a1 - 3)] = (*np.median(im[creme(im)], 0)[:3].astype(int), 255)
    s = (ch > 4); H, ch = H[s], ch[s]; poe(f, o, E0, y)
    if im[(a1 + base) // 2, -x:, 3].max() < 60 or H.min() > a1 + 14:      # curve the protruding stem to the shade center
        P = [(c[-1], a1 + y - 1), (c[-1] - 1.5, a1 + y + (H.min() - a1) * .45), (ch[0], H.min() + y), (ch[min(8, len(ch) - 1)], H[min(8, len(H) - 1)] + y)]; f.traco(P, 7.4); g = curva(P); f.cor(np.vstack([g + [-2.3, 0], (g + [2.3, 0])[::-1]]).tolist(), (240, 226, 48, 255), True)
    return junta(im, x, y, f, 'e')
def penteadeira(im, x, y):                                  # Bedroom 2. Extend the tabletop to the end of the scene.
    f = Folha(E0, 2, 480); t = lambda v: 377.6 + .36 * v; f.cor([(2, t(2)), (E0 - 3, t(E0 - 3)), (E0 - 3, 484), (2, 484)], tom(im, 6, 440 - y, 2), True); f.traco([(4, t(4)), (E0 - 3, t(E0 - 3))], 1.6, reto=True)
    for q in ([(-20, 392), (-42, 398)], [(-60, 380), (-84, 387)], [(-30, 440), (-55, 447)], [(-78, 430), (-98, 436)], [(-52, 470), (-76, 476)]): f.traco(q, 1.5, (150, 96, 30, 255))
    return junta(im, x, y, f, 'e')
def pilar(im, x, y):                                        # Dining Room. Complete the column and end the table behind it.
    o = espelha(im, x, 640, 'd', n=60); o[384:, 45:] = 0; o[66:, 47:] = 0; o[30:, 57:] = 0; k = o[56:, :4]; k[k[..., 3] > 200] = comum(im[100 - y:400 - y]); f = Folha(640, D1, 480); poe(f, o, 640, y); return junta(im, x, y, f, 'd')
def balcao(im, x, y):                                       # Kitchen. Finish the pot and extend the countertop and cabinet side to the scene edge.
    f = Folha(E0, 2, 480); t = lambda a, b: tom(im, a, b - y); X = E0 - 3; panela, tampo, baixo, lado = t(12, 116), t(12, 155), t(6, 168), t(16, 260); A, B, C = (lambda v: 132 + .717 * v), (lambda v: 162.5 + .734 * v), (lambda v: 170.6 + .767 * v)   # original straight lines measured over the 38 points nearest the edge
    boca = [(2, 88.2), (-14, 88), (-34, 89.6), (-52, 95.4)]; f.cor([*curva(boca), (-56, A(-56)), (2, A(2))], panela, True); f.traco([(4, 88.2), *boca[1:]], 3.2); f.cor([(2, C(2)), (X, C(X)), (X, 484), (2, 484)], lado, True); f.cor([(2, B(2)), (X, B(X)), (X, C(X)), (2, C(2))], baixo, True); f.cor([(2, A(2)), (X, A(X)), (X, B(X)), (2, B(2))], tampo, True)
    for g, w in ((A, 2.8), (B, 2.1), (C, 2.1)): f.traco([(4, g(4)), (X, g(X))], w, reto=True)
    for a, b in ((-20, 210), (-48, 190), (-86, 230), (-30, 300), (-66, 330), (-96, 380), (-18, 390), (-52, 430)): f.traco([(a, b), (a - 1.4, b + 15)], 2.4)
    f.traco([(-24, 104), (-22, 109)], 2); return junta(im, x, y, f, 'e')

def ponta(lado, larg=1.4):
    """Taper each clipped wisp of smoke, splash of water or similar shape just beyond the edge
    along its current direction."""
    def g(im, x, y):
        d = 1 if lado == 'e' else -1; fora = -x if d > 0 else x + im.shape[1] - 640; k = [int((im[:, j if d > 0 else im.shape[1] - 1 - j, 3] > 120).sum()) for j in range(min(4, im.shape[1], max(fora, 1) + 1))] if fora >= 0 else [1]
        f = next((j for j in range(1, len(k)) if k[0] < (.5 * max(k) if fora else 1) and k[j] >= .9 * max(k)), 0)
        if f: im = im[:, f:] if d > 0 else im[:, :-f]; x += f if d > 0 else 0      # for Laundry smoke the nearly transparent last column hides a cut one column in. Trim only offstage columns or an empty edge column.
        a = im[..., 3] > 120; h, w = a.shape; c = 0 if lado == 'e' else w - 1; B = 0 if lado == 'e' else 640; f = Folha(E0, 640 - E0 * 0, 480) if lado == 'e' else Folha(0, D1, 480)
        def tiras(k): m = np.nonzero(a[:, k])[0]; return [(int(q[0]), int(q[-1]) + 1) for q in np.split(m, np.nonzero(np.diff(m) > 1)[0] + 1) if len(q) > 1]
        dentro = tiras(min(max(c + 7 * d, 0), w - 1)); X = x if lado == 'e' else x + w
        for p, q in tiras(c):
            m = (p + q) / 2; v = min(dentro, key=lambda r: abs((r[0] + r[1]) / 2 - m), default=(p, q)); k = np.clip((m - (v[0] + v[1]) / 2) / 7, -.9, .9); L = min((q - p) * 1.5 + 5, 46); t = lambda u: X - d * u
            A = [(t(-1.5), p + .8 + y), (t(L * .35), p + (q - p) * .06 + y + k * L * .35), (t(L * .75), p + (q - p) * .3 + y + k * L * .7), (t(L), m + y + k * L * .85 - (q - p) * .12)]; C = [(t(-1.5), q - .8 + y), (t(L * .35), q - (q - p) * .04 + y + k * L * .35), (t(L * .7), q - (q - p) * .22 + y + k * L * .7), A[-1]]
            meio = im[p:q, max(c - 2, 0):c + 3].reshape(-1, 4); meio = meio[meio[:, 3] > 200]; borda = np.median(im[[p, q - 1], c], 0); cor = np.median(meio[np.argsort(meio[:, :3].sum(1))[len(meio) // 3:]], 0) if len(meio) else borda
            f.cor(np.vstack([curva(A), curva(C)[::-1]]), tuple(int(z) for z in cor[:3]) + (255,)); f.traco(A, larg, tuple(int(z) for z in borda[:3]) + (255,)); f.traco(C, larg, tuple(int(z) for z in borda[:3]) + (255,))
        n = f.final(); o = np.zeros((480 + 200, D1 - E0, 4), np.uint8); X0 = f.x0; o[:n.shape[0], X0 - E0:X0 - E0 + n.shape[1]] = n; y0 = max(y, 0); s = o[y0:y0 + h, x - E0:x - E0 + w]; m = im[y0 - y:, :, 3:] / 255.; s[:] = np.where(im[y0 - y:, :, 3:] > 0, im[y0 - y:][:s.shape[0]], s) if s.shape == im.shape else s
        ys, xs = np.nonzero(o[..., 3]); return o[ys.min():ys.max() + 1, xs.min():xs.max() + 1], int(xs.min()) + E0, int(ys.min())
    return g
def mesa_toto(im, x, y):                                    # Game Room. Extend the table to the scene edge.
    f = Folha(E0, 2, 480); X = E0 - 3; t = lambda a, b: tom(im, a, b - y); r, q, g = (lambda v: 398.6 - .20 * v), (lambda v: 404.6 - .20 * v), (lambda v: 440.5 - .17 * v)
    f.cor([(2, g(2)), (X, g(X)), (X, 484), (2, 484)], t(3, 470), True); f.cor([(2, q(2)), (X, q(X)), (X, g(X)), (2, g(2))], t(8, 424), True); f.cor([(2, r(2)), (X, r(X)), (X, q(X)), (2, q(2))], (182, 156, 96, 255), True)
    f.traco([(4, g(4)), (X, g(X))], 1.4, reto=True); f.cor([(2, 433.6), (-52, 414.4), (-52, 417.4), (2, 439.6)], (150, 146, 140, 255), True); f.traco([(4, 433.8), (-51, 414.6)], 1.4, reto=True); f.traco([(4, 440), (-44, 420.2)], 1.4, reto=True)
    for k in (r, q): f.traco([(4, k(4)), (X, k(X))], 1.7, reto=True)
    return junta(im, x, y, f, 'e')
def tabua(im, x, y):                                        # Laundry. Extend the ironing board to the scene edge.
    f = Folha(E0, 2, 480); X = E0 - 3; t = lambda a, b: tom(im, a - x, b - y); K = [(lambda v, a=a, m=m: a + m * v) for a, m in ((239.4, .42), (253, .40), (297.2, .12))]; claro, escuro, pele = t(4, 247), t(4, 259), t(4, 270)
    f.cor([(2, K[0](2)), (X, K[0](X)), (X, K[2](X)), (2, K[2](2))], escuro, True); f.cor([(2, K[0](2)), (X, K[0](X)), (X, K[1](X)), (2, K[1](2))], claro, True); so = [(3, 265.6), (-12, 262), (-22, 256), (-34, 255), (-46, 248), (-60, 247), (-74, 239), (-90, 238), (-112, 226)]; de = [(3, 290.4), (-14, 288), (-26, 289), (-40, 284), (-56, 286), (-72, 281), (-88, 282), (-112, 277)]
    f.cor(np.vstack([curva(so), curva(de)[::-1]]), pele, True); f.traco(so, 1.5); f.traco(de, 1.5); f.traco([(4, K[0](4)), (X, K[0](X))], 2.1, reto=True); f.traco([(4, K[1](4)), (X, K[1](X))], 1.6, reto=True); f.traco([(4, K[2](4)), (X, K[2](X))], 2.1, reto=True)
    return junta(im, x, y, f, 'e')
def tabua_furada(im, x, y):
    o, X, Y = tabua(im, x, y); f = Folha(E0, 2, 480); c = tom(im, 4 - x, 282 - y); p = [(3, 278.6), (-5, 279.6), (-9, 282.4), (-5, 285.6), (3, 286.6)]; f.cor(curva(p), c); f.traco(p, 1.4); n = f.final(); k = n[Y:Y + o.shape[0], X - E0:107]; s = o[:, :k.shape[1]]; m = k[..., 3:] / 255.; s[..., :3] = (s[..., :3] * (1 - m) + k[..., :3] * m).astype(np.uint8); return o, X, Y
def copa(im, x, y):                                         # Green House. Tips of the tree leaves.
    f = Folha(640, D1, 480); e = (29, 77, 43, 255); L = [(638, 37.6), (645, 37), (643.6, 43), (650, 45), (646.4, 50), (651, 55), (645.6, 58), (648, 64.6), (642, 65), (641, 72), (638, 72)]; f.cor(L, e, True); f.traco(L, 2, reto=True); m = (69, 128, 67, 255); L = [(638, 66), (646.5, 74), (650.5, 88), (651.5, 104), (649.4, 118), (644.6, 130), (638, 139)]; D = [(638, 144), (643, 139), (643.4, 145), (648, 133), (650.6, 137), (653, 122), (656, 124), (655, 106), (657.6, 104), (654, 90), (656, 85), (648, 74), (638, 68)]; f.cor(D, e, True); f.traco(D, 2, reto=True); f.cor(curva(L), m, True); [f.traco(q, 1.5, (112, 184, 108, 255)) for q in ([(637, 70), (641, 76), (644.6, 85), (645.6, 97), (643.4, 110)], [(638, 97.4), (641.6, 98.6), (643, 101.6), (641.6, 105), (638, 106.6)])]; return junta(im, x, y, f, 'd')
def saco(im, x, y):                                         # Green House. Far shoulder of the soil bag.
    t = lambda a, b: tom(im, a - x, b - y); f = Folha(638, D1, 480); pano, boca, terra = t(630, 345), t(636, 319), t(625, 290)
    corpo = [(638, 324), (656, 331), (668, 336), (675, 352), (677, 378), (683, 402), (694, 428), (698, 452), (694, 466), (704, 476), (708, 486)]; f.cor([*curva(corpo), (638, 486)], pano, True); f.traco(corpo, 3)
    m = [(638, 282), (644, 279.6), (651, 283), (653, 291), (659, 294), (662, 302), (660, 312), (638, 312)]; m[-2:] = [(661, 321), (638, 321)]; f.cor(curva(m[:-2]).tolist() + m[-2:], terra, True); f.traco(m[:-1], 2)
    b = [(638, 310.4), (656, 317), (674, 322.6), (669, 338), (652, 331.4), (638, 325)]; f.cor(b, boca, True); f.traco(b[:3], 2, reto=True); f.traco(b[2:4], 2.6, reto=True); f.traco([(669, 338), (652, 331.4), (636, 324.6)], 2, reto=True)
    for a in (644, 650, 655, 661, 667): f.traco([(a, 313 + (a - 640) * .36), (a - 1.6, 327 + (a - 640) * .38)], 1.2, reto=True)
    for q in ([(637, 445), (646, 444), (658, 448)], [(637, 458), (650, 456), (664, 459)], [(637, 419), (648, 418)], [(660, 350), (656, 366)], [(667, 346), (666, 364)], [(690, 462), (676, 456), (664, 457)], [(691, 466), (674, 468), (660, 474)]): f.traco(q, 1.5)
    return junta(im, x, y, f, 'd')

def caixote(im, x, y):                                       # Furnace. Finish the near side of the laundry box.
    z = np.roll(im[:, 2:3], -1, 0); z[-1:] = im[-1:, 2:3]; im = np.concatenate([z, z, im[:, 1:]], 1); x = 0; f = Folha(E0, 2, 480); t = lambda a, b: tom(im, a - x, b - y); aba, frente = t(12, 398), t(12, 432); f.cor([(3, 384.6), (-27, 377.3), (-35, 403.3), (3, 417.4)], aba, True); f.traco([(4, 384.8), (-27, 377.3), (-35, 403.3)], 2, reto=True)
    f.cor([(3, 417.4), (-35, 403.3), (-31, 486), (3, 486)], frente, True); f.traco([(4, 417.8), (-35, 403.3), (-31, 486)], 2, reto=True); f.traco([(4, 421.1), (-34.6, 406.8)], 1.4, reto=True); f.traco([(4, 445.6), (-33, 435.3)], 1.5, reto=True); return junta(im, x, y, f, 'e')

def corcunda(im, x, y):                                      # Outro Sc.23. Curve of Drod's back.
    f = Folha(E0, 2, 480); c = tom(im, 60, 250 - y, 2); L = [(3, 152), (0, 157), (-9, 178), (-16, 206), (-19, 240), (-18, 274), (-12, 306), (0, 338), (3, 344)]; f.cor(curva(L), c, True); f.traco(L, 5); f.traco([(4, 215), (-8, 219), (-14, 220)], 2); f.traco([(4, 226), (-7, 230)], 1.8); f.traco([(4, 287), (-4, 280), (-7, 272)], 2); return junta(im, x, y, f, 'e')
def tampo(im, x, y):                                        # Kitchen Closeup. Extend the counter to the scene edge.
    f = Folha(E0, 2, 480); X = E0 - 3; A = [(lambda v, a=a, m=m: a + m * v) for a, m in ((326.8, .19), (354.3, .17), (364.3, .175), (366.3, .175))]
    for k, c in enumerate((PRETO, tom(im, 20, 362 - y), PRETO, tom(im, 60, 440 - y))): b = A[k + 1] if k < 3 else (lambda v: 484); f.cor([(2, A[k](2)), (X, A[k](X)), (X, b(X)), (2, b(2))], c, True)
    return junta(im, x, y, f, 'e')
def vara(im, x, y):                                         # Intro Sc.U. Continue the screwdriver shadow in a straight line.
    n = -E0 + max(x, 0); return np.concatenate([np.repeat(im[:, 1:2], n, 1), im], 1) if x >= 0 else im, E0, y

QUEM = {'Foyer': lados_saguao.PECAS, 'Ante Room': lados_madeira.PECAS, 'Hall 1': {236: escada, 237: lampiao}, 'Bathroom': {610: comoda}, 'Hall 2': {228: escada}, 'Hall 3': {355: topiaria, 397: palmeira}, 'Bedroom': {195: folhagem},
        'Lab Closet': {20: apara('e'), 547: apara('e'), 480: apara('e'), 481: apara('e')}, 'Hall Closet': {661: calendario, 725: vidrinho},
        'Bedroom 2': {**{i: abajur for i in range(579, 584)}, 586: penteadeira}, 'Trophy Room': {224: samambaia, 193: gorila, 190: tampa(0, 5), 191: tampa(0, 0), **{i: ponta('d') for i in range(185, 190)}, 120: ponta('e')}, 'Dining Room': {503: pilar}, 'Kitchen': {376: balcao},
        'Game Room': {668: casa(mesa_toto, 'e', some=40.)}, 'Furnace': {539: caixote}, 'Laundry': {328: tabua, 329: tabua_furada, **{i: ponta('e') for i in range(339, 355)}}, 'Green House': {105: casa(feto, 'e'), 186: copa, 104: saco, **{i: ponta('e') for i in (*range(2, 8), 491, 492, 493, 495, 496)}},
        'Outro Sc.23': {0: corcunda}, 'Kitchen Closeup': {66: tampo}, 'Intro Sc.U': {0: vara, 7: vara, 32: vara, **{i: ponta('d') for i in range(26, 32)}}}
import lados_abertura, lados_mato, lados_estufa, lados_saidas
for k, v in {**lados_abertura.PECAS, **lados_mato.PECAS, **lados_estufa.PECAS}.items(): QUEM[k] = {**QUEM.get(k, {}), **v}
for k, v in lados_saidas.PECAS.items(): QUEM[k] = {**QUEM.get(k, {}), **v}
def limpa_beira(o, X, Y):
    """Some disc drawings have a discolored column 0 or 639 that becomes a vertical stripe in widescreen. Use
    the neighboring colors where they agree."""
    o = o.copy()
    for k in (-X, 639 - X):
        if not 0 < k < o.shape[1] - 1: continue
        a, c, b = (o[:, j].astype(int) for j in (k - 1, k, k + 1)); m = (np.abs(a - b).max(1) < 34) & (np.minimum(np.abs(c - a).max(1), np.abs(c - b).max(1)) > 9) & (a[:, 3] > 60) & (b[:, 3] > 60) & (c[:, :3].mean(1) > (a + b)[:, :3].mean(1) / 2 - 25)
        if m.sum() >= 8: o[m, k] = ((a + b) / 2).round()[m]         # preserve dark vertical strokes belonging to the drawing
    return o, X, Y
def cruzes(o, k):
    """Find fractional y centers of black strokes crossing image column k."""
    c = o[:, k].astype(float); e = np.clip(1 - c[:, :3].max(1) / 90, 0, 1) * (c[:, 3] > 120); m = np.nonzero(e > .25)[0]
    return [float((g * e[g]).sum() / e[g].sum()) for g in np.split(m, np.nonzero(np.diff(m) > 1)[0] + 1) if 0 < len(g) < 6]
def encosta(im, x, y, o, X, Y, some=16., longe=3.2):
    """Align extension strokes crossing within about 3 points of an original stroke. Taper the correction
    outward, leaving the stage untouched."""
    w = o.shape[1]; o = o.copy()
    for lado, d, f, s in (('e', 0 - X, -1 - X, 1), ('d', 639 - X, 640 - X, -1)):
        if not (0 <= f < w and 0 <= d < w and 0 <= d + 2 * s < w and 0 <= f - 2 * s < w): continue
        A, A2, B, B2 = cruzes(o, d), cruzes(o, d + 2 * s), cruzes(o, f), cruzes(o, f - 2 * s); par = []; meio = lambda v, V: v + (lambda z: .25 * (v - z) if abs(z - v) < 2.5 else 0)(min(V, key=lambda z: abs(z - v)) if V else v)   # where a stroke crosses the seam
        lista = lambda V: [g for g in np.split(np.array(V), np.nonzero(np.diff(V) > 4)[0] + 1) if len(g) > 4] if len(V) else []
        for g in lista(B):                                     # match adjacent stripes in order to prevent crossing
            for v in lista(A):
                if abs(g.mean() - v.mean()) < 7: par += list(zip(g.tolist(), v.tolist())) if len(g) == len(v) else [(g[0], v[0]), (g[-1], v[-1])]
        if par: u0, u1 = par[0][0] - 1, par[-1][0] + 1; B = [b for b in B if not u0 < b < u1]; v0, v1 = par[0][1] - 1, par[-1][1] + 1; A = [a for a in A if not v0 < a < v1]
        for b in B:
            if not A: break
            c = min(A, key=lambda v: abs(v - b))
            if abs(c - b) > longe or min(B, key=lambda v: abs(v - c)) != b: continue
            par.append((b, b + meio(c, A2) - meio(b, B2)))
        par.sort()
        if not par or max(abs(c - b) for b, c in par) < .8: continue
        h = o.shape[0]; v = np.array([c for _, c in par]); q = np.array([c - b for b, c in par]); g = np.interp(np.arange(h), np.r_[v[0] - 30, v, v[-1] + 30], np.r_[0, q, 0]); n = min(107, f + 1 if lado == 'e' else w - f); K = [f - s * u for u in range(n)]
        r = o.astype(float); r[..., :3] *= r[..., 3:] / 255
        for u, k in enumerate(K):
            e = np.exp(-(u / some) ** 1.5)
            if e < .02: break
            p = np.clip(np.arange(h) - g * e, 0, h - 1); i, m = np.floor(p).astype(int), np.ceil(p).astype(int); t = np.stack([ndi.map_coordinates(r[:, k, j], [p], order=3, mode='nearest') for j in range(4)], -1).clip(np.minimum(r[i, k], r[m, k]), np.maximum(r[i, k], r[m, k])); t[:, :3] = np.where(t[:, 3:] > 0, t[:, :3] / np.maximum(t[:, 3:], 1) * 255, 0).clip(0, 255); o[:, k] = t.round().astype(np.uint8)
    return o, X, Y
def estende(c, i):
    q = QUEM.get(c, {}).get(i)
    if not q: return None
    im, x, y = desenho(c, i); im = acerta(np.array(im), x); o = q(im, x, y); o = limpa_beira(*o) if c in ('Outro Sc.23', 'Green House', 'Laundry') else o; return o if c in ('Foyer', 'Ante Room') else encosta(im, x, y, *o, longe=5.5 if i in (190, 191) and c == 'Trophy Room' else 3.2)   # the creature moves behind the fabric in these two cases
