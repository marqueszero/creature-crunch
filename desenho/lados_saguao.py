"""O saguão largo (Foyer e Outro Sc.24): a cortina vermelha do alto cai dos dois lados, do teto ao chão, e os objetos que a borda cortava acabam.
À esquerda ninguém entra: rabo do gato, nuvem e espirro passam pela frente do pano. À direita o Wesley entra: ele segue alguns pontos além da borda e some na dobra."""
import numpy as np
from scipy import ndimage as ndi
from PIL import Image
from lados_base import curva, linha, cte, LADO
from lados_plantas import Folha, casa                       # a do casa: entorta na emenda
from recorta import desenho, acerta
E0, D1 = -107, 747
BEIRA = dict(e=[(-8, -60), (50, -57), (105, -49), (160, -39), (215, -43), (262, -36), (318, -42), (372, -34), (430, -40), (490, -35)], d=[(-8, 672), (50, 664), (105, 655), (160, 652), (212, 655), (262, 648), (318, 653), (372, 645), (430, 651), (490, 646)])
def beira(lado, y, passo=0): p = curva([(b, a) for a, b in BEIRA[lado]], 16); return np.interp(y, p[:, 1], p[:, 0]) + passo

# ---------- sala
def borla(s, x, y, c, linha_, k=1.):
    p = lambda L: [(x + a * k, y + b * k) for a, b in L]; s.traco(p([(0, -9), (.4, 0)]), 1.8 * k, c, 1, reto=True); s.pinta([curva(p([(-3.6, 1), (0, -2), (3.6, 1), (3.4, 5), (0, 7), (-3.4, 5), (-3.6, 1)]))], c, .3)
    s.pinta([p([(-1.8, 6), (1.8, 6), (5, 22), (2.4, 21), (.4, 22.6), (-2, 21), (-4.8, 22)])], c, .3)
    for a in (-1.6, 1.2): s.traco(p([(a * .5, 10), (a, 20)]), 1.1 * k, linha_, .6, .3, .9, reto=True)
def pano(s, lado, passo=0, semente=3, fundo=(3, 3, 4)):
    """A cortina: cor chapada e pregas de pincel, como a de dentro; a beira de dentro ondula e a de fora se perde no escuro."""
    r = np.random.default_rng(semente); sg = -1 if lado == 'e' else 1; e = -107 if lado == 'e' else 747; verm, ameixa, sombra = s.PANO; y = np.linspace(-8, 490, 60); b = beira(lado, y, passo); fora = e - sg * (9 + 3 * np.sin(y / 41. + 1) + 2 * np.sin(y / 17.)); X = lambda t: b + (fora - b) * t
    s.pinta([s.ret(-114, -5, 2, 484) if lado == 'e' else s.ret(638, -5, 754, 484)] if False else [np.vstack([np.column_stack([b, y]), [[e + 9 * sg, 490], [e + 9 * sg, -8]]])], s.campo(fundo, .8, .3), .5)
    s.sombra(np.vstack([np.column_stack([b - 5 * sg, y]), np.column_stack([b, y])[::-1]]), .72, 2.2)
    s.pinta([np.vstack([np.column_stack([b, y]), np.column_stack([fora, y])[::-1]])], s.campo(verm, 3, 3.4), .4)
    vale = [(.17, .30, .86), (.44, .60, .74), (.70, 1., .56), (.86, 1., .40)]     # fundos de prega: mais escuros para fora
    for a, c, f in vale: s.pinta([np.vstack([np.column_stack([X(a + .025 * np.sin(y / 63. + 9 * a)), y]), np.column_stack([X(c + .02 * np.sin(y / 48. + 5 * c)), y])[::-1]])], s.campo(np.array(verm) * f + np.array(ameixa) * (1 - f) * .35, 2.6, 2.4), 1.2 if c < 1 else .8, .92)
    for t, y0, y1, w in ((.10, 70, 330, 2.6), (.17, -8, 250, 3.2), (.16, 285, 490, 3.), (.31, 40, 410, 2.8), (.44, -8, 200, 3.), (.42, 235, 490, 3.2), (.60, 60, 470, 2.8), (.70, -8, 300, 3.), (.72, 330, 490, 2.8), (.86, 30, 440, 2.6), (.24, 380, 490, 2.4), (.52, 330, 490, 2.4)):
        q = np.linspace(y0, y1, 9); u = t + .025 * np.sin(q / 63. + 9 * t) + r.normal(0, .004, 9); s.traco([(np.interp(v, y, X(k)), v) for v, k in zip(q, u)], w, s.campo(np.array(ameixa) * (1 if t < .6 else .7), 2, 1), .25, .4, .95)
    s.traco(np.column_stack([b + sg * .9, y])[::4], 2.6, s.campo(ameixa, 2, 1), 1.); s.traco(np.column_stack([fora - sg * .6, y])[::3], 2.2, s.campo(np.array(ameixa) * .55, 2, 1), 1.)
def bando(s, lado, passo=0, y0=0):
    """O pano atravessado no alto, com borlas: o mesmo que pende do teto lá dentro."""
    sg = -1 if lado == 'e' else 1; e = -107 if lado == 'e' else 747; verm, ameixa, sombra = s.PANO; b = float(beira(lado, 0, passo)); q = lambda t, y: (b - 7 * sg * 0 + (e + 6 * sg - b) * t, y + y0)
    L = [q(-.10, -8), q(-.06, 14), q(.08, 34), q(.30, 48), q(.55, 50), q(.80, 40), q(1.02, 20)]; c = curva(L); s.sombra(np.vstack([c + [0, 6], [q(1.02, -8)]]), .66, 3); s.pinta([np.vstack([c, [q(1.02, -8)]])], s.campo(verm, 3, 3), .4)
    for p in ([q(0, -6), q(.12, 14), q(.34, 27), q(.62, 28)], [q(.18, -6), q(.34, 8), q(.60, 13), q(.86, 6)], [q(.05, 12), q(.2, 28), q(.42, 38), q(.7, 38), q(.9, 26)], [q(.62, -6), q(.8, 0), q(1., -5)]): s.traco(p, 2.6, s.campo(ameixa, 2, 1), .3, .4, .95)
    s.traco(L[:], 3.2, s.campo(ameixa, 2, 1), .9); cl = np.array(verm) * [1.42, 1.0, 1.0]
    for t in (.13, .40, .68, .90): p = c[np.abs(c[:, 0] - q(t, 0)[0]).argmin()]; borla(s, p[0], p[1] + 9, s.campo(cl, 2, 2), ameixa)
def cores(s, F): s.PANO = tuple(.9 * np.median(F[y - 2:y + 3, x - 2:x + 3].reshape(-1, 3), 0) for x, y in ((352, 62), (411, 24), (404, 45)))

def foyer(s):
    cores(s, s.F); s.PANO = (s.PANO[0], np.array((72, 38, 46)), s.PANO[2]); preto = s.campo((3, 3, 4), .8, .3); ornato, espelho_, claro, mold = s.cor(12, 170, 1), s.cor(10, 196, 2), s.cor(4, 244, 2), np.array((16, 14, 16)); amar, rod, lam = s.cor(12, 310, 3), s.cor(12, 329, 0), s.cor(12, 350, 4)
    # ---------- esquerda: a parede do saguão segue até o pano, com o arco fechando no alto
    s.pinta([s.ret(-114, -5, 2, 484)], preto, 0); arco = curva([(3, 100), (0, 103), (-11, 117), (-20, 132), (-28, 151), (-34, 176), (-38, 206), (-40, 240), (-41, 300), (-41, 382)])
    s.pinta([np.vstack([arco, [[3, 382]]])], s.campo(amar, 3, 3), .4); s.pinta([np.vstack([arco[arco[:, 1] < 300], [[-41, 300], [-6, 300], [3, 280]]])], s.campo(s.cor(8, 140, 4), 3, 3), .4)
    s.pinta([[(3, 183.4), (-50, 185), (-50, 330), (-22, 330), (3, 262)]], s.campo(claro, 3, 3), .4); s.pinta([[(3, 183.4), (-50, 185), (-50, 247), (-20, 231), (0, 218.8), (3, 216.8)]], s.campo(espelho_, 3, 3), .4)
    s.pinta([np.vstack([curva([(3, 165), (-5, 160), (-12, 167), (-20, 163), (-27, 170), (-36, 166), (-50, 171)]), [[-50, 184.6], [3, 183]]])], s.campo(ornato, 4, 3), .3); s.traco([(3, 169), (-6, 176), (-13, 171), (-19, 177), (-28, 173), (-38, 179)], 2.1, (112, 116, 92), .7, .3, .9)
    s.pinta([[(3, 258), (3, 291), (-3, 300), (-6, 312), (-14, 326), (-24, 324), (-50, 327), (-50, 312), (-20, 310), (-13, 296), (-7, 276)]], s.campo(mold, 1.6, 1), .4); s.traco([(3, 272), (-4, 284), (-3, 294), (-10, 300), (-12, 313), (-24, 317), (-36, 315)], 1.5, (112, 112, 100), .7, .3, .85)
    s.pinta([s.ret(-41, 327, 3, 333)], s.campo(rod, 3, 2), .4); s.pinta([s.ret(-41, 332.6, 3, 382)], s.campo(lam, 3, 2), .4)
    # ---------- direita: o que a borda mostra segue mais alguns pontos e o pano cobre. O chão, dos dois lados, também
    ante = s.a.copy(); fino = hasattr(s, 'g') and s.g.copy(); s.beirada('d', [cte(107), linha((600, 330), (640, 296)), cte(343), cte(387.5)], grao=2.); topo = curva([(636, 108), (652, 101), (663, 112), (690, 128)]); quina = lambda x: 295 - .93 * (np.asarray(x, float) - 640)
    s.pinta([s.faixa('d', lambda x: np.interp(x, topo[:, 0], topo[:, 1]), quina, x1=690)], s.tecido('d', 95, 480, sem=[[(480, 385), (560, 352), (600, 325), (640, 292), (640, 480), (480, 480)]], alcance_y=60, semente=4, tom=False, nitido=True, encosta=False), .5)
    s.pinta([s.ret(-114, 380, 2, 484)], s.fluxo('e', [linha((0, 388), (30, 390)), linha((0, 412), (60, 424)), cte(457), cte(467), cte(480)], alc=50, perto=4, limpa=14), 0); s.a[:380, :LADO] = ante[:380, :LADO]
    if fino is not False: k = len(fino) // 480; s.g[:380 * k, :LADO * k] = fino[:380 * k, :LADO * k]
    for l, k in (('e', 3), ('d', 8)): pano(s, l, 0, k); bando(s, l)

def outro_sc_24(s):
    from lados_base import Sala
    f = Sala('foyer'); cores(s, f.F); s.PANO = (s.PANO[0], np.array((72, 38, 46)), s.PANO[2])
    s.beirada('e', [linha((-20, 36), (0, 33)), linha((0, 78), (20, 60)), linha((-20, 190), (0, 126)), linha((-20, 210), (0, 147)), cte(282), cte(291), linha((0, 342), (20, 341)), linha((0, 386), (20, 384)), linha((0, 398), (30, 402)), linha((0, 430), (60, 442)), cte(480)])
    s.beirada('d', [linha((573, 248), (640, 197)), linha((573, 263), (640, 220)), cte(272), linha((573, 333), (640, 307)), linha((580, 363), (640, 338)), cte(380.5), cte(395), cte(420), cte(480)], grao=1.4, mancha=1.)
    ama = s.cor(22, 200, 4); s.pinta([[(639, 228), (672, 228), (672, 261), (639, 261)]], s.campo(s.cor(634, 60, 3), 1.3, 1), .5); s.pinta([[(3, -5), (-40, -5), (-40, 40), (3, 40)]], s.campo(s.cor(30, 6, 2), 3, 3), .4)
    s.pinta([[(3, 33.4), (-40, 35), (-40, 220), (3, 128)]], s.campo(f.cor(4, 244, 2) * 1.06, 3, 3), .4); s.pinta([[(3, 33.4), (-40, 35), (-40, 108), (3, 76)]], s.campo(s.cor(6, 50, 2), 3, 3), .4)
    s.pinta([np.vstack([curva([(3, -4), (-2.6, -4), (-4, 5), (-9, 11), (-15, 6), (-22, 11), (-29, 5), (-40, 13)]), [[-40, 34.8], [3, 33]]])], s.campo(s.cor(4, 26, 1), 3, 3), .3); s.traco([(3, 18), (-6, 26), (-14, 19), (-24, 27)], 2.2, (112, 116, 92), .7, .3, .9)
    s.pinta([[(3, 100), (3, 146), (-3, 156), (-6, 176), (-16, 196), (-22, 216), (-40, 218), (-40, 190), (-26, 184), (-14, 156), (-6, 132), (-1.4, 114)]], s.campo((16, 14, 16), 1.6, 1), .4); s.traco([(3, 130), (-6, 146), (-5, 158), (-14, 172), (-20, 196)], 2.1, (112, 112, 100), .7, .3, .85)
    for l, k, d in (('e', 3, 22), ('d', 8, 4)): pano(s, l, d, k); bando(s, l, d)

# ---------- objetos
def solta(im, x, y, f, lado, dobra=False):
    """Cola a folha ao lado da peça. dobra = some atrás do pano, na curva da beira dele."""
    n = f.final() if isinstance(f, Folha) else f; h = max(480, y + im.shape[0]); t = np.zeros((h, D1 - E0, 4), np.uint8); t[:n.shape[0]] = n; o = t.copy()
    if lado == 'e' and x <= 0: im = im.copy(); m = (im[:, -x, 3] > 60) & (im[:, 1 - x, 3] > 60); im[m, -x] = im[m, 1 - x]        # a coluna 0 veio do disco com as cores trocadas
    k = 639 - x
    if lado == 'd' and 1 < k < im.shape[1]: im = im.copy(); m = (im[:, k, 3] > 60) & (im[:, k - 1, 3] > 60) & (np.abs(im[:, k, :3].astype(int) - im[:, k - 1, :3]).max(1) > 24) & (np.abs(im[:, k - 1, :3].astype(int) - im[:, k - 2, :3]).max(1) < 12); im[m, k] = im[m, k - 1]
    a, b = max(x, 0), min(x + im.shape[1], 640); c = max(y, 0); o[:, 107:747] = 0; o[c:y + im.shape[0], 107 + a:107 + b] = im[c - y:, a - x:b - x]; n_ = Folha.corta
    if n_: j = slice(107, 107 + n_) if lado == 'e' else slice(747 - n_, 747); o[:, j] = t[:, j]
    if dobra:
        ys = np.arange(h) + .5; B = (dobra if callable(dobra) else lambda v: beira(lado, v))(ys)[:, None]; X = np.arange(E0, D1) + .5; k = np.clip((X - B if lado == 'e' else B - X) + .8, 0, 1); o[..., 3] = (o[..., 3] * k).round().astype(np.uint8)
    o[o[..., 3] == 0] = 0; ys, xs = np.nonzero(o[..., 3]); return o[ys.min():ys.max() + 1, xs.min():xs.max() + 1], int(xs.min()) + E0, int(ys.min())
def folha(): return Folha(E0, D1, 480)
def sobre(f, o, x, y):
    X, Y = x - f.x0, y; h, w = o.shape[:2]; a, b, c, d = max(-Y, 0), min(h, f.a.shape[0] - Y), max(-X, 0), min(w, f.a.shape[1] - X); o = o[a:b, c:d]; k = o[..., 3:] / 255.; s = f.a[Y + a:Y + b, X + c:X + d]; f.a[Y + a:Y + b, X + c:X + d] = np.concatenate([o[..., :3] / 255. * k, k], -1) + s * (1 - k)
LARANJA, CREME, L1 = (255, 149, 0, 255), (243, 220, 178, 255), 2.3
def peca(i): im, x, y = desenho('Foyer', i); return acerta(np.array(im), x), x, y
def tufo(f, base, giro, k=1.):
    """O tufo branco inteiro do desenho 709, girado e posto na ponta do rabo. 0° = para cima, negativo = para a esquerda."""
    im, x, y = peca(709); im = im[:112].astype(float) / 255; h, w = im.shape[:2]; im[96:, :, 3] *= np.clip((108 - np.arange(96, h)) / 6, 0, 1)[:, None]; im[..., :3] *= im[..., 3:]; g = np.deg2rad(giro); X, Y = np.meshgrid(np.arange(f.x0, f.x0 + f.a.shape[1]) + .5 - base[0], np.arange(f.a.shape[0]) + .5 - base[1]); u = (X * np.cos(g) + Y * np.sin(g)) / k + 23.5; v = (-X * np.sin(g) + Y * np.cos(g)) / k + 99
    q = np.stack([ndi.map_coordinates(im[..., c], [v - .5, u - .5], order=1) for c in range(4)], -1); f.a = q + f.a * (1 - q[..., 3:])
def tubo(f, A, B, c=LARANJA): f.cor(np.vstack([curva(A), curva(B)[::-1]]), c, True); f.traco(A, L1); f.traco(B, L1)
def pelo(f, L, c=CREME, l=L1): f.cor(np.vstack([curva(q) if len(q) > 2 else np.array(q, float) for q in L]), c, True); [f.traco(q, l) for q in L]
LACO = {137: ([(5, 301.4), (1.6, 308.4), (-5, 320), (-13, 337), (-18, 358), (-13, 383), (0, 396), (6, 400.4)], [(5.4, 334), (0, 342.6), (-6, 353), (-6, 366), (0, 377.6), (5.4, 385.4)]), 700: ([(-15, 306), (-22, 324), (-25, 346), (-20, 368), (-9, 383), (2, 389.6)], [(2, 326), (-7, 341), (-7, 353), (2, 367)]), 204: ([(2, 293), (-14, 316), (-20, 341), (-14, 367), (2, 381.6)], [(2, 318), (-6, 335), (-6, 352), (2, 367)]),
        205: ([(2, 281), (-18, 304), (-26, 332), (-17, 364), (2, 379.6)], [(2, 297), (-9, 316), (-13, 336), (-8, 357), (2, 369)]), 206: ([(2, 263.6), (-20, 288), (-30, 322), (-20, 360), (2, 376.6)], [(2, 282), (-12, 304), (-17, 326), (-10, 351), (2, 363)]), 738: ([(2, 337), (-16, 341), (-28, 355), (-31, 376), (-22, 400), (2, 418)], [(2, 352), (-8, 354), (-13, 361), (-9, 367), (2, 372)]),
        746: ([(2, 267), (-2.4, 277), (-2.4, 290), (2, 303.6)],) * 2, 747: ([(2, 243.6), (-18, 252), (-30, 269), (-31, 292), (-20, 314), (2, 322.6)], [(2, 262.4), (-10, 268), (-16, 280), (-14, 297), (-6, 308), (2, 312)]), 709: ([(2, 334), (-1.6, 346), (-1.6, 360), (2, 373)],) * 2, 758: ([(2, 329), (-2.6, 339), (-2.6, 351), (2, 361)],) * 2, 411: ([(2, 360), (-2.6, 369), (-2.6, 384), (2, 395)],) * 2,
        701: ([(2, 377), (-10, 364), (-20, 347), (-27, 326)], [(2, 393), (-14, 385), (-28, 369), (-38, 350), (-43, 332)], (-36, 328), -25, 1.), 702: ([(2, 395), (-12, 394), (-24, 387), (-33, 375), (-38, 360)], [(2, 407), (-16, 407.6), (-34, 402), (-47, 388), (-54, 368)], (-47, 363), -40, .85), 703: ([(2, 277), (-4, 262), (-14, 249), (-27, 244)], [(2, 335), (-9, 303), (-15, 283), (-21, 270), (-30, 263)], (-27, 254), -122, .72),
        749: ([(2, 329), (-12, 338), (-28, 341), (-42, 335), (-50, 318), (-50, 300), (-46, 284)], [(2, 342), (-14, 352), (-34, 356), (-55, 348), (-67, 328), (-68, 302), (-61, 280)], (-53, 280), 62, .72), 750: ([(2, 312), (-14, 322), (-30, 327), (-46, 321)], [(2, 326), (-14, 337), (-32, 342), (-52, 337)], (-48, 330), -50, .7),
        751: ([(2, 299), (-12, 310), (-24, 317), (-39, 320)], [(2, 316.6), (-10, 327), (-24, 333.6), (-40, 335)], (-38, 328), -95, .66), 752: ([(2, 284), (-10, 293), (-22, 300), (-35, 305)], [(2, 306.6), (-10, 315), (-22, 319.6), (-34, 321)], (-33, 313), -110, .66), 753: ([(2, 243), (-12, 251), (-25, 263), (-33, 277)], [(2, 265.6), (-8, 272), (-15, 280), (-20, 291)], (-27, 283), -152, .72),
        207: ([(2, 204), (-8, 194), (-20, 190), (-33, 195)], [(2, 218.6), (-9, 208), (-18, 205), (-29, 209)], (-27, 201), -118, .8)}
def rabo(i):
    def g(im, x, y):
        f = folha(); q = LACO[i]
        if len(q) == 5: tufo(f, *q[2:])
        if q[0] is q[1]: f.cor(curva(q[0]), LARANJA, True); f.traco(q[0], L1)
        else: tubo(f, q[0], q[1])
        if i == 700: f.cor([(-16, 306), (2, 306), (2, 326), (-3, 332)], LARANJA, True); f.traco(q[0], L1); tufo(f, (-11, 316), -2, 1.)
        if i == 137: pelo(f, [[(5.6, 258), (2.4, 251.2), (-.6, 246), (-2.4, 243.6), (-3.3, 246.4), (-2.7, 257), (-.6, 269), (2.4, 278), (4.9, 286.5)]])
        if i == 204: f.cor([(2, 235), (-1.4, 239), (2, 249)], PRETO_, True)
        if i == 205: pelo(f, [[(2, 206.6), (-8, 211), (-14, 224), (-5, 222), (2, 224)]]); pelo(f, [[(2, 230), (-6, 239), (2, 237.6)]])
        if i == 206: pelo(f, [[(2, 196.6), (-10, 201), (-20, 213), (-25, 233), (-13, 226), (-12, 241), (2, 232.6)]])
        return solta(im, x, y, f, 'e')
    return g
PRETO_ = (0, 0, 0, 255)
PELO = {698: [[(2, 239.6), (-8, 241), (-20, 249), (-32, 264), (-41, 287)], [(-41, 287), (-28, 279), (-27, 298)], [(-27, 298), (-13, 285), (2, 288)]], 699: [[(2, 242.6), (-8, 249), (-15, 264), (-20, 287), (-21, 312), (-18, 338)], [(-18, 338), (-9, 318), (-6, 332)], [(-6, 332), (2, 318)]],
        776: [[(2, 232.6), (-8, 238), (-16, 252), (-21, 275), (-22, 300), (-18, 324)], [(-18, 324), (-9, 306), (-6, 320)], [(-6, 320), (2, 306)]], 705: [[(2, 240.6), (-8, 244), (-16, 254), (-22, 272), (-23, 296), (-19, 322)], [(-19, 322), (-10, 305), (-7, 322)], [(-7, 322), (2, 307)]],
        704: [[(2, 243), (-10, 248), (-19, 260), (-25, 280), (-27, 304), (-23, 328)], [(-23, 328), (-13, 308), (-10, 322)], [(-10, 322), (-6, 294), (2, 279)]], 754: [[(2, 209.6), (-14, 218), (-28, 234), (-39, 256), (-45, 284)], [(-45, 284), (-30, 268), (-28, 288)], [(-28, 288), (-14, 266), (-10, 277)], [(-10, 277), (2, 261)]], 755: [[(2, 225.6), (-9, 233), (-17, 247)], [(-17, 247), (2, 242.6)]],
        739: [[(2, 219.6), (-14, 233), (-23, 251), (-28, 275)], [(-28, 275), (-13, 265), (-14, 284)], [(-14, 284), (2, 268)]], 706: [], 748: [[(2, 240.6), (-8, 242)], [(-8, 242), (-13, 249), (-6, 253), (-13, 259), (-6, 264), (-10, 270)], [(-10, 270), (2, 270)]]}
def tufo_cortado(i):
    def g(im, x, y):
        f = folha()
        if i == 748: tubo(f, [(-5, 242), (-24, 251), (-37, 270), (-38, 296), (-24, 318), (-10, 327), (2, 329)], [(-5, 269), (-16, 275), (-21, 288), (-17, 305), (-7, 316), (2, 320)])
        if PELO[i]: pelo(f, PELO[i])
        if i in (704, 705): z = [(2, 244), (-7, 248), (-11, 257), (-4, 254), (-3, 262), (2, 258)] if i == 704 else [(2, 241.6), (-5, 243.6), (-9, 250), (2, 245)]; f.cor(z, LARANJA, True); f.traco(z[2:] if i == 704 else z[2:], 1.8); f.traco(PELO[i][0], L1)
        if i == 706: pelo(f, [[(2, 179.6), (-5, 184), (-9, 195)], [(-9, 195), (2, 193.6)]]); pelo(f, [[(2, 207), (-4, 216), (-7, 234)], [(-7, 234), (2, 231)]])
        if i == 755: pelo(f, [[(2, 212), (-4, 214.6), (2, 216)]], l=1.8)
        if i == 739: pelo(f, [[(2, 205.6), (-7, 211), (2, 216)]])
        return solta(im, x, y, f, 'e')
    return g
def tiras(im, x, y, X, n=2):
    c = im[:, X - x, 3] > 120; m = np.nonzero(c)[0]; return [(int(q[0]) + y, int(q[-1]) + 1 + y) for q in np.split(m, np.nonzero(np.diff(m) > 1)[0] + 1) if len(q) >= n]
def apaga(f, q, r): Y, X = np.mgrid[:f.a.shape[0], :f.a.shape[1]] + .5; f.a *= 1 - np.clip(r - np.hypot(X + f.x0 - q[0], Y - q[1]) + .5, 0, 1)[..., None]
def nuvem(i):                                                # poeira: cada nuvem cortada fecha em gomos. 521 a 526 são o contorno de 97 a 102
    def g(im, x, y):
        f = folha(); z, _, w = peca(i - 424 if i > 200 else i); cor = (193, 166, 186, 255) if i < 200 else None
        for p, q in tiras(z, 0, w, 0):
            h = q - p; n = max(round(h / 16), 2); G = [((-.34 * h * np.sin(np.pi * t) ** .7 + h / n * .2, p + h * t), h / n * .62) for t in (np.arange(n) + .5) / n]; miolo = [(2, p + 1.6), (-.2 * h, p + h * .3), (-.2 * h, p + h * .7), (2, q - 1.6)]
            for o, r in G: f.bola(o, r + .9, PRETO_)
            for o, r in G: f.bola(o, r - .9, cor) if cor else apaga(f, o, r - .9)
            if cor: f.cor(miolo, cor, True)
            else:
                for u in np.linspace(p + 4, q - 4, 6): apaga(f, (-.06 * h, u), min(h * .2, u - p, q - u))
        return solta(im, x, y, f, 'e')
    return g
def cubo(im, x, y):                                          # o rabo aos pedaços: acaba num losango claro
    f = folha(); T = tiras(im, x, y, 0); V = tiras(im, x, y, 8); p, q = T[0][0], T[-1][1]; k = np.clip(((V[0][0] + V[-1][1]) - (p + q)) / 16, -1.6, 1.6); a, b = p + 1, q - 1; m = (a + b) / 2; h = min((b - a) / 2, 11)
    pt = lambda u, d: (u, m + k * u * .8 + d); f.cor([(2, a), pt(-20, -h * .8), pt(-20, h), (2, b)], LARANJA, True); f.traco([(2, a), pt(-20, -h * .8), pt(-20, h), (2, b)], 2.2, reto=True); z = [pt(-20, -h * .8), pt(-34, -h * 1.3), pt(-52, 2), pt(-20, h)]; f.cor(z, CREME, True); f.traco(z + z[:1], 2.2, reto=True); return solta(im, x, y, f, 'e')
def gato(i):                                                 # o gatinho foge pela esquerda e some atrás do pano
    def g(im, x, y):
        f = folha(); a, _, ya = peca(820); b, _, yb = peca(822); cab = a[:55].copy()
        if i == 821: sobre(f, cab, -21, ya + 2)
        if i in (822, 823): d, e = (0, 0) if i == 822 else (-21, 23); f.cor([(-30 + d, 368 + e), (1 + d, 366 + e), (-1 + d, 388 + e), (-5 + d, 391 + e)], CREME, True); i == 823 and sobre(f, b[35:], -30, yb + 60); sobre(f, cab, -53 + d, ya + 12 + e)
        if i == 824: tubo(f, [(2, 413), (-12, 410), (-26, 400), (-40, 398)], [(2, 423), (-16, 422), (-32, 414), (-44, 413)])
        return solta(im, x, y, f, 'e', True)
    return g
def gosma(im, x, y):
    f = folha(); T = tiras(im, x, y, 1); p, q = T[0][0], T[-1][1]; c = tuple(int(v) for v in im[(p + q) // 2 + 20 - y, 6]); h = q - p; L = [(2, p + 1), (-16, p - 6), (-36, p + 2), (-45, p + h * .22), (-37, p + h * .42), (-48, p + h * .58), (-58, p + h * .72), (-44, p + h * .84), (-26, p + h * .86), (-18, p + h * .98), (-6, p + h * 1.0), (2, q - 1)]; f.cor(curva(L), c, True); f.traco(L, L1)
    for (_, a), (b, _) in zip(T, T[1:]): m, r = (a + b) / 2, (b - a) / 2 + 1; [f.bola((k, m), r + 1.6, PRETO_) for k in (0, -r * .8)]; [apaga(f, (k, m), r - .6) for k in (2, 0, -r * .8)]
    return solta(im, x, y, f, 'e')
def tocha(im, x, y):                                         # 844: a língua escura e os dois fiapos da chama acabam
    f = folha(); esc, cla = tuple(int(v) for v in im[210 - y, 637 - x]), tuple(int(v) for v in im[175 - y, 637 - x]); L = [(637, 204), (642, 203.4), (648, 199.6), (651, 201), (648.6, 206), (645, 211), (637, 213.6)]; f.cor(curva(L), esc, True); f.traco(L, 1.8)
    L = [(637, 171.6), (640.6, 171), (642.4, 174), (641, 178), (637, 179)]; f.cor(curva(L), cla, True); f.traco(L, 1.5); f.traco([(638, 229), (641, 226.6), (643.6, 227.6), (642, 230)], 1.3); return solta(im, x, y, f, 'd')
def estatua(im, x, y):                                       # 848: a outra beira do laço
    f = folha(); c = tuple(int(v) for v in im[70 - y, 636 - x]); L = [(638, 42.4), (642, 48), (645.4, 57), (646.6, 67), (645.6, 78), (643, 87.4), (638, 95)]; f.cor(curva(L), c, True); f.traco(L, 2.4); return solta(im, x, y, f, 'd')
def segue(lado='d', n=18, dobra=True):
    """Poucos pontos além da borda, só até a dobra do pano: cada altura segue na direção em que o traço ia."""
    def g(im, x, y):
        e = 639 - x if lado == 'd' else -x; s = -1 if lado == 'd' else 1; A, B = im[:, e].astype(float), im[:, e + 5 * s].astype(float); h = len(A); K = 9
        C = np.full((h, 2 * K + 1), 1e4)
        for d in range(-K, K + 1): j = np.arange(h) - d; m = (j >= 0) & (j < h); C[m, d + K] = np.abs(A[m] - B[j[m]]).sum(1) + 3 * abs(d)
        P = C.copy(); V = np.zeros_like(P, int)              # caminho suave: que altura de dentro virou esta da borda
        for t in range(1, h): o = np.stack([np.r_[1e9, P[t - 1, :-1]] + 60, P[t - 1], np.r_[P[t - 1, 1:], 1e9] + 60]); V[t] = o.argmin(0) - 1; P[t] += o.min(0)
        k = int(P[-1].argmin()); D = np.zeros(h)
        for t in range(h - 1, -1, -1): D[t] = k - K; k = int(np.clip(k + V[t, k], 0, 2 * K))
        D = ndi.gaussian_filter1d(D, 3) / 5; t = np.zeros((h + 80, D1 - E0, 4), np.uint8); ys = np.arange(-40, h + 40); m = (A[:, :3].max(1) < 80) & (A[:, 3] > 100); g_ = np.split(np.arange(h), np.nonzero(np.diff(m.astype(int)))[0] + 1); [A.__setitem__((q, 3), 0) for q in g_ if m[q[0]] and len(q) > 8]; A[:, :3] *= A[:, 3:] / 255
        for u in range(1, n + 1):
            pos = np.arange(h) + D * u; o = np.maximum.accumulate(pos + np.arange(h) * 1e-6); v = np.interp(ys, o, np.arange(h), left=-9, right=-9); c = np.stack([np.interp(v, np.arange(h), A[:, q], left=0) for q in range(4)], -1); c[v < 0] = 0; c[:, :3] = np.where(c[:, 3:] > 0, c[:, :3] * 255 / np.maximum(c[:, 3:], 1), 0); t[:, (639 + u if lado == 'd' else -u) - E0] = c.clip(0, 255)
        T = np.zeros((480, D1 - E0, 4), np.uint8); a = max(y - 40, 0); b = min(y + h + 40, 480); T[a:b] = t[a - (y - 40):b - (y - 40)]; return solta(im, x, y, T, lado, dobra)
    return g
def vizinho(outros, n=20):
    """O que falta depois da borda vem do quadro em que a mesma coisa está inteira: posto, e girado se preciso, onde a beira casa melhor."""
    def g(im, x, y):
        t = np.zeros((560, 747, 4)); t[40 + y:40 + y + im.shape[0], x:x + im.shape[1]] = im[:, :747 - x]; faixa = t[y + 20:y + im.shape[0] + 60, 612:640]; faixa = faixa * (faixa[..., 3:] / 255); melhor = (1e18,)
        for j in outros:
            b, _, _ = peca(j); b = b.astype(float); b[..., :3] *= b[..., 3:] / 255; b = np.pad(b, ((50, 50), (50, 50), (0, 0)))
            for a in range(-16, 17, 2):
                z = np.stack([ndi.rotate(b[..., c], a, reshape=False, order=1) for c in range(4)], -1); H, Wd = faixa.shape[:2]
                Z = np.fft.rfft2(z, axes=(0, 1)); K = np.zeros_like(z[:, :, :1].repeat(4, 2)); h = min(H, z.shape[0]); K[:h, :Wd] = faixa[:h]; cc = np.fft.irfft2((Z * np.conj(np.fft.rfft2(K, axes=(0, 1)))).sum(-1), s=z.shape[:2], axes=(0, 1)); I = np.pad(np.cumsum(np.cumsum((z ** 2).sum(-1), 0), 1), ((1, 0), (1, 0))); N = I[h:, Wd:] - I[:-h, Wd:] - I[h:, :-Wd] + I[:-h, :-Wd]
                E = N - 2 * cc[:N.shape[0], :N.shape[1]] + (faixa[:h] ** 2).sum(); E = E[:, :max(E.shape[1] - n, 1)]; v = np.unravel_index(E.argmin(), E.shape)
                if E[v] < melhor[0]: melhor = (E[v], j, a, v, z)
        _, j, a, (v, u), z = melhor; T = np.zeros((560, D1 - E0, 4)); q = z[v:, u + 28:u + 28 + n]; k = min(len(q), 560 - (y + 20)); T[y + 20:y + 20 + k, 640 - E0:640 - E0 + q.shape[1]] = q[:k]; T[..., :3] = np.where(T[..., 3:] > 0, T[..., :3] * 255 / np.maximum(T[..., 3:], 1), 0); return solta(im, x, y, T[40:520].clip(0, 255).round().astype(np.uint8), 'd', True)
    return g
def _ponta(im, x, y): from lados_pecas import ponta; return ponta('e')(im, x, y)
PECAS = {**{i: casa(rabo(i), 'e', **(dict(corta=3) if i == 137 else dict(copia=1))) for i in LACO}, **{i: casa(tufo_cortado(i), 'e', copia=1) for i in PELO}, **{i: nuvem(i) for i in (*range(97, 103), *range(521, 527))}, **{i: cubo for i in range(475, 485)}, 504: _ponta, **{i: gato(i) for i in range(821, 825)}, **{i: gosma for i in (826, 827, 828)},
         844: tocha, 848: estatua, **{i: segue() for i in (*range(877, 885), 662, *range(986, 991), *range(676, 680), 493, 494, 497, 498, 499)}, 920: vizinho([922, 923]), 921: vizinho([922, 923]), 960: vizinho([959, 958]), 961: vizinho([959, 958])}
