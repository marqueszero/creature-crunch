"""Running, flying or falling objects briefly cross the original screen boundary. Widescreen would expose the
cut in the middle of the image.
A nearby frame usually shows the whole object. Match its position and angle to this frame and use it only
beyond the original stage.
Registered in lados_pecas.QUEM. Placements come from fitting translation and rotation to the visible portion
or matching landmarks in both frames."""
import functools
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
import contorno
from lab_lados import curva
from recorta import desenho, acerta

@functools.lru_cache(64)      # each frame recursively needs the next
def inteiro(c, j):
    """Return the neighboring frame, already extended if it too was clipped."""
    from lados_pecas import QUEM
    im, x, y = desenho(c, j); im = acerta(np.array(im), x); q = QUEM.get(c, {}).get(j); return q(im, x, y) if q else (im, x, y)
def leva(c, j, de, pa, sem=None):
    """Map drawing j by control points from de to pa (two for rotation and scale, three or more for a planar
    transform). Use a 480×854 premultiplied sheet with colors in 0–1. sem excludes a
    polygon from the neighbor."""
    im, x, y = inteiro(c, j)
    if sem: im = im.copy(); im[contorno.pinta([np.asarray(sem, float) - [x, y]], *im.shape[:2], 1.) > .5] = 0
    a = im.astype(np.float32) / 255; a[..., :3] *= a[..., 3:]; de, pa = np.asarray(de, float), np.asarray(pa, float)
    if len(de) == 2: z = lambda p: p[..., 0] + 1j * p[..., 1]; k = (z(de)[1] - z(de)[0]) / (z(pa)[1] - z(pa)[0]); M = lambda X, Y: (lambda w: (w.real, w.imag))((X + 1j * Y - z(pa)[0]) * k + z(de)[0])
    else: m = np.linalg.lstsq(np.c_[pa, np.ones(len(pa))], de, rcond=None)[0]; M = lambda X, Y: (X * m[0, 0] + Y * m[1, 0] + m[2, 0], X * m[0, 1] + Y * m[1, 1] + m[2, 1])
    n = 3; o = 0
    for i in range(n):
        for k_ in range(n):
            X, Y = np.meshgrid(np.arange(-107, 747) + (i + .5) / n, np.arange(480) + (k_ + .5) / n); u, v = M(X, Y); o = o + np.stack([ndi.map_coordinates(a[..., q], [v - y - .5, u - x - .5], order=1) for q in range(4)], -1)
    o = o / n ** 2; w = o + .9 * (o - ndi.gaussian_filter(o, (.9, .9, 0))); return np.clip(w, ndi.minimum_filter(o, (3, 3, 1)), ndi.maximum_filter(o, (3, 3, 1)))      # sharpen strokes softened by rotation without adding halos
def passo(c, j, dx, dy, graus=0.):
    """Apply translation and counterclockwise rotation in degrees about the drawing center."""
    d = desenho(c, j); m = np.array([d[1] + d[0].width / 2, d[2] + d[0].height / 2]); r = np.deg2rad(-graus); return leva(c, j, [m, m + [100, 0]], [m + [dx, dy], m + [dx + 100 * np.cos(r), dy + 100 * np.sin(r)]])
def solta(lado, *camadas, limpa=True):
    """Keep the stage unchanged and composite ordered layers outside it. A layer is a finished array or a
    function drawing on Folha (sheet)."""
    def g(im, x, y):
        from lados_pecas import junta, limpa_beira, Folha, E0, D1
        f = Folha(E0, 2, 480) if lado == 'e' else Folha(638, D1, 480)
        for q in camadas:
            if callable(q) and q.__code__.co_argcount == 1: q(f); continue
            o = q()[:, f.x0 + 107:f.x0 + 107 + f.a.shape[1]]; f.a[:480, :o.shape[1]] = o + f.a[:480, :o.shape[1]] * (1 - o[..., 3:])
        if lado == 'd': im = im[:, :640 - x]; im = acerta(im[:, ::-1], 0)[:, ::-1]      # column 639 also has red and blue swapped
        elif x < 0: h = min(im.shape[0], 480 - y); a = im[:h, :-x].astype(float) / 255; a[..., :3] *= a[..., 3:]; k = f.a[y:y + h, 107 + x:107]; f.a[y:y + h, 107 + x:107] = a + k * (1 - a[..., 3:])
        o = junta(im, x, y, f, lado); return limpa_beira(*o) if limpa else o
    return g
PRETO, AMA = (0, 0, 0, 255), (194, 168, 48, 255)

# ---------- Laundry. The striped trousers run off to the right.
def calca(f):
    b = (252, 252, 252, 255); alto = [(636, 350.2), (652, 353.6), (668, 360), (681, 367.4)]; baixo = [(676, 392.4), (661, 385.4), (648, 379.4), (636, 375.8)]; f.cor(np.vstack([curva(alto), [[688, 372], [684, 391]], curva(baixo)]), PRETO, True)
    f.cor([(651, 355), (662.4, 359.4), (657.4, 382), (646.6, 377)], b, True); f.cor([*curva([(674.6, 365.4), (681, 368.8), (687, 373), (683.4, 389.6), (677, 390.8), (670.6, 388)])], b, True); f.traco([(681, 383), (678, 389.4)], 1.4)
    f.traco([(674.6, 364.8), (681, 367.4), (688.4, 372.6), (684.4, 390.6), (677, 392.2), (670, 389.4)], 1.8); f.traco(alto, 1.8); f.traco(baixo, 1.8)
    f.cor([*curva([(636, 313), (641, 315), (645, 319.4), (644, 324), (639, 327.6)]), (636, 328)], PRETO, True)
# ---------- Trophy Room. The stuffed tiger flies out to the right.
def ancas(f):
    e = (92, 78, 30, 255); L = [(636, 344), (643, 352), (648.4, 363), (647, 369), (650, 376), (645.6, 381.4), (647, 388), (638, 394.6)]; f.cor(L, AMA, True); f.cor([(636, 361), (640, 362), (645.4, 377), (641, 379), (636, 374)], e, True); f.cor([(636, 384), (641, 389), (640, 392.4), (636, 394)], e, True); f.traco(L, 1.9, reto=True)
def raiz_rabo(f): L, D = [(636, 298.6), (651, 303), (663, 320), (667.6, 344), (666, 370)], [(650, 368), (650.6, 345), (646, 330), (636, 321)]; f.cor(np.vstack([curva(L), curva(D)]), AMA, True); f.traco(L, 1.9); f.traco(D, 1.9); f.cor([(650, 310), (659, 319), (651, 329), (645.6, 323)], (92, 78, 30, 255), True)
SEM_RABO = [(400, 250), (566, 262), (565, 300), (572, 318), (574.4, 344), (400, 344)]
# ---------- Green House. Rejoin the monkey's tail to its body.
def rabo(f): L = [(637, 268.6), (646, 267), (658, 271), (668, 282), (675, 296), (679, 310)]; f.traco(L, 3.8); f.traco(L, 1.5, (122, 88, 48, 255))
# ---------- short extensions
def quina(f): L = [(2, 342), (-4, 341.8), (2, 350.4)]; f.cor(L, (40, 37, 46, 255), True); f.traco([(4, 342), (-4, 341.8), (2.4, 351)], 1.5, reto=True)
def olho(f): L = [(2, 354.6), (-6, 351.6), (-18, 352.6), (-27, 357.4), (-29, 362), (-23, 367.6), (-11, 369.4), (2, 366.4)]; f.cor(curva(L), (204, 198, 186, 255), True); f.traco(L, 2.)
def pote(f): f.traco([(2, 69.4), (-9, 76), (-17, 86), (-18, 97), (-11, 106), (2, 109.4)], 2.4)
def cabo(f): f.traco([(-6.4, 414.4), (-8, 419), (-6.6, 424)], 1.6)
def faiscas(*L, c):
    def g(f):
        for q in L: f.cor(q, c, True); f.traco(q, 1.1, reto=True)
    return g
def gola(im, x, y):
    """Bedroom 2. Complete the near side of the lamp's yellow opening as the shade whips around."""
    from lados_pecas import abajur, Folha
    o, X, Y = abajur(im, x, y); f = Folha(-107, 0, 480); f.cor(curva([(2, 264.8), (-7.6, 263.4), (-5.4, 267.4), (2, 269.8)]), (221, 208, 34, 255), True); f.traco([(-8, 263.2), (-5.4, 267.4), (2, 269.8)], 1.6)
    n = f.final()[Y:Y + o.shape[0], X + 107:]; k = o[:n.shape[0], :-X]; a = n[..., 3:] / 255.; b = k[..., 3:] / 255. * (1 - a); s = np.maximum(a + b, 1e-6); o = o.copy(); o[:n.shape[0], :-X] = np.concatenate([(n[..., :3] * a + k[..., :3] * b) / s, (a + b) * 255], -1).round(); return o, X, Y
def _ponta(l, larg=1.4):
    def g(im, x, y): from lados_pecas import ponta; return ponta(l, larg)(im, x, y)
    return g
def _fecha(*k):
    def g(im, x, y): from lados_abertura import fecha; return fecha(*k)(im[:, :640 - x], x, y)
    return g

PASSOS = {89: ((-17, 7, -3), (-17, 3)), 90: ((-16, 4), (-18, 5)), 91: ((-17, -4, -3), (-20, -1, 6)), 92: ((-7, -10, 9), (-17, 0, 3)), 93: ((-13, 1), (-12, 0)), 94: ((-12, -1), (-12, -1)), 95: ((-24, 5, -3), (-24, 5, -3))}      # fit the hair (through y = 326) and body separately at the edge
def de_tras(i):
    """Intro Front Door. Wesley emerges behind a foreground post (lados_cenas.POSTE) with a curved outline.
    Borrow up to 9 points from the next frame to fill the gap beyond the stage. Clip what the post hides."""
    def g(im, x, y):
        from lados_cenas import POSTE
        n = 14; f, b = (passo('Intro Front Door', i + 1, *p)[:, 107 - n:107] for p in PASSOS[i]); f[326:] = b[326:]; c = lambda k: list(curva(POSTE[k])) if k == 'pe' else POSTE[k]; m = contorno.pinta([np.array([*c('fuste'), *c('anel'), *c('pe'), (-60, 470), (-60, -6)]) + [n, 0]], 480, n, 1.)[..., None]
        f = f * (1 - m); q = np.concatenate([f[..., :3] / np.maximum(f[..., 3:], 1e-6), f[..., 3:]], -1).clip(0, 1); q = (q * 255 * (q[..., 3:] > .01)).round().astype(np.uint8); o = np.zeros((480, n + im.shape[1] + x, 4), np.uint8); o[:, :n] = q; h = min(im.shape[0], 480 - y); o[y:y + h, n:] = im[:h, -x:]; k = np.nonzero(o[..., 3].any(1))[0]; return o[k[0]:k[-1] + 1], -n, int(k[0])
    return g
MAC = [(543, 224), (543, 124), (588, 223)], [(642, 234), (742, 238), (655, 278)]       # monkey's ear and top of head as it tips to the right
PECAS = {
    'Intro Front Door': {i: de_tras(i) for i in PASSOS},
    'Laundry': {755: solta('d', calca), 756: solta('d', lambda: leva('Laundry', 755, [(542, 352), (514, 386), (556, 362), (553, 385)], [(627, 320), (604, 348), (640, 339), (625, 372)])), 757: solta('d', lambda: passo('Laundry', 756, 36, 28)), 326: solta('e', cabo)},
    'Trophy Room': {489: solta('d', ancas), 490: solta('d', raiz_rabo, lambda: leva('Trophy Room', 489, [(531, 385), (556, 420)], [(622, 395), (640, 428)], SEM_RABO))},
    'Green House': {128: solta('d', lambda: passo('Green House', 127, 51, 17, -12)), 129: solta('d', lambda: passo('Green House', 128, 52, 31, -6)), 160: solta('d', lambda: passo('Green House', 159, 44, 28, -6)),
                    183: solta('d', lambda: leva('Green House', 182, *MAC)), 184: solta('d', rabo, lambda: passo('Green House', 183, 74, 23))},
    'Kitchen': {939: _fecha(1.2, 12)}, 'Library': {428: solta('e', quina)}, 'Ante Room': {413: solta('e', lambda: leva('Ante Room', 412, [(31, 456), (6, 371)], [(-.4, 411), (-9, 323)]))},
    'Game Room': {407: solta('e', olho), 773: solta('e', faiscas([(3, 162.6), (-8, 158.6), (-4.6, 165.4), (-11, 171), (3, 169.8)], c=(247, 220, 50, 255)))}, 'Bedroom 2': {582: gola}, 'Pool': {662: solta('e', faiscas([(-12.6, 93.4), (-21, 85.6), (-12.6, 98)], [(-12.6, 106.8), (-18, 106), (-12.6, 109)], [(-12.6, 142.4), (-19, 139.6), (-17.4, 144.8), (-25, 149.8), (-12.6, 150.2)], c=(126, 226, 96, 255)))}, 'Outro Sc.24': {10: solta('e', pote), 11: _ponta('e')},
}
