"""Laboratório largo em 1× (854×480, como se fosse de 1996): o miolo é o do disco e as laterais são desenhadas aqui, com o grão tecido dele.
A sala inteira passa depois pelo ampliador, e a emenda some porque tudo tem o mesmo grão. Coordenadas do jogo; o palco vai de 0 a 640.
Uso: lab_lados.py SAIDA.png"""
import sys, os
import numpy as np
from scipy import ndimage as ndi
from PIL import Image
import contorno
from retalho import tece
LADO = 107; X0 = -107.; ALT = 480
RAIZ = os.environ.get('CC_PACOTE') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dados', 'pacote')
R = np.random.default_rng(1996)

def curva(pts, n=14):
    """Catmull-Rom pelos pontos dados."""
    p = np.array(pts, float); q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); o = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]; t = np.linspace(0, 1, n, endpoint=False)[:, None]
        o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(o + [p[-1:]])

def treme(p, amp=.22, passo=1.0, onda=5):
    """Contorno de pincel sobre papel: a mão boa tem um tremido pequeno e comprido."""
    p = np.array(p, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(np.vstack([p, p[:1]]), axis=0).T))]
    s = np.arange(0, d[-1], passo); q = np.vstack([p, p[:1]]); x = np.interp(s, d, q[:, 0]); y = np.interp(s, d, q[:, 1])
    n = ndi.gaussian_filter1d(R.standard_normal((2, len(s))), onda, axis=1, mode='wrap'); n /= n.std() + 1e-9
    return np.column_stack([x, y]) + amp * n.T

class Tela:
    """Uma lateral de 107 pontos, começando no ponto x0 do jogo."""
    def __init__(s, x0): s.x0 = x0; s.a = np.zeros((ALT, LADO, 3), np.float32)
    def mascara(s, pols, macio=.35):
        m = contorno.pinta([np.asarray(p) - [s.x0, 0] for p in pols], ALT, LADO, 1.)
        return ndi.gaussian_filter(m, macio, mode='nearest') if macio else m
    def pinta(s, pols, tinta, macio=.35, forca=1.0):
        m = (s.mascara(pols, macio) * forca)[..., None]; s.a = s.a * (1 - m) + np.asarray(tinta, np.float32) * m
    def traco(s, pts, larg, tinta, ponta=.35, **k):
        p = curva(pts, 20); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); n = np.column_stack([-t[:, 1], t[:, 0]])
        u = np.linspace(0, 1, len(p)); w = larg / 2 * (ponta + (1 - ponta) * np.sin(np.pi * u) ** .6)
        s.pinta([np.vstack([p + n * w[:, None], (p - n * w[:, None])[::-1]])], tinta, **k)

def ruido(sig):
    z = R.standard_normal((ALT, LADO)); z = ndi.gaussian_filter(z, sig) if sig else z
    return (z / z.std()).astype(np.float32)

def campo(cor, grao=3., mancha=3.):
    """Tinta lisa com o grão miúdo do disco (um ponto) e mancha larga."""
    c = np.array(cor, np.float32); l = 1 + (grao * (.7 * ruido(0) + .6 * ruido(.6)) + mancha * ruido(6)) / max(c.mean(), 20)
    return c * l[..., None]

def tubo(im, topo, fundo, xs, semente):
    """Cano continuado com a tinta dele mesmo: a faixa é endireitada (altura no cano × distância), tecida e entortada de volta. Os anéis vermelhos não são copiados."""
    H = 84; xx = np.arange(0, 96); v = (np.arange(H) + .5) / H; Y = topo(xx + .5) + v[:, None] * (fundo(xx + .5) - topo(xx + .5))
    q = lambda a, y, x, m: np.stack([ndi.map_coordinates(a[..., k], [y - .5, x - .5], order=1, mode=m) for k in range(a.shape[-1])], -1)
    f = q(im.astype(np.float32), Y, np.broadcast_to(xx + .5, Y.shape), 'nearest'); verm = f[..., 0] - f[..., 2] > 34
    ok = ~ndi.binary_dilation(verm, np.ones((3, 3))); ok[:, 62:] = False                  # dali para a direita o cano faz a curva
    r = tece(f[:, ::-1], ok[:, ::-1], LADO + 4, P=14, O=5, alcance_y=5, semente=semente, borda=True, tenta=300)[:, ::-1]
    X, YY = np.meshgrid(xs, np.arange(ALT) + .5); V = (YY - topo(X)) / (fundo(X) - topo(X)) * H
    return q(r, np.clip(V, .5, H - .5), X + LADO + 4, 'nearest')

def plaina(z, F, m, sig=7, resto=.2):
    """Tira a diferença de tom entre retalhos e repõe o tom da parede do miolo, altura por altura."""
    med = np.stack([ndi.median_filter(z[..., k], 9) for k in range(3)], -1); baixo = np.stack([ndi.gaussian_filter(med[..., k], sig, mode='nearest') for k in range(3)], -1)
    m = m & (np.arange(m.shape[1]) < 110); y = np.nonzero(m.sum(1) > 13)[0]; t = np.array([np.median(F[j][m[j]], 0) for j in y])
    t = np.stack([ndi.gaussian_filter1d(np.interp(np.arange(ALT), y, t[:, k]), 13) for k in range(3)], -1)[:, None]
    return np.clip(z - baixo + resto * (baixo - baixo.mean(1, keepdims=True)) + t, 0, 255)

def lados(im):
    """im: original 640×480 → (esquerda, direita), 480×107 cada."""
    a = im.astype(int); r, g, b = a[..., 0], a[..., 1], a[..., 2]; F = im.astype(np.float32); yy, xx = np.mgrid[:480, :640]
    fecha = lambda m: ndi.binary_erosion(ndi.binary_closing(np.pad(m, 8), np.ones((5, 5)))[8:-8, 8:-8], np.ones((3, 3)), border_value=1)
    parede = fecha((r > 140) & (g < 85) & (b < 45)) & (yy < 398) & (xx < 240)              # antes do canto da sala, para não copiar a quina
    poca = fecha((r > 95) & (g < 50) & (b < 45)) & (yy > 392); movel = np.zeros((480, 640), bool); movel[343:399, 0:66] = True
    maquina = np.zeros((480, 640), bool); maquina[150:386, 545:] = True; maquina[0:386, 575:] = True
    esq = lambda m, **k: tece(F[:, ::-1], m[:, ::-1], LADO, P=20, O=7, **k)[:, ::-1]; dir_ = lambda m, P=20, O=7, **k: tece(F, m, LADO, P=P, O=O, **k)
    ret = lambda x0, y0, x1, y1: np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], float); fora = X0 - 6
    # ---------- esquerda
    t = Tela(X0); t.pinta([ret(fora, -5, 0, 402)], plaina(esq(parede, alcance_y=40, semente=3), F, parede), 0)
    verde = campo((97, 92, 36), 5, 5)
    for x, y, c in ((-34, 214, 1.), (-78, 236, .9), (-52, 262, 1.05), (-92, 300, .95), (-22, 292, .85), (-66, 18, .8)):
        t.pinta([treme(np.array([[0, 0], [21 * c, 9.5 * c], [18 * c, 19 * c], [-3 * c, 8.5 * c]]) * [1, .82] + [x, y], .3, onda=3)], verde, .4)
    viga = campo((45, 40, 32), 2.4, 1.6)
    t.pinta([treme([[1, 175.3], [-50, 159.5], [fora, 141], [fora, 160], [-50, 176.5], [1, 191.3]], .15)], viga); t.pinta([treme([[1, 7.6], [-16, -4], [1, -4]], .1)], viga)
    topo = lambda x: 53.2 + .52 * x + .0004 * x * x; fundo = lambda x: 135 + .365 * x - .0007 * x * x
    xs = np.linspace(2, fora, 60); cano = tubo(im, topo, fundo, np.arange(LADO) + .5 + X0, 21)
    t.pinta([treme(np.vstack([np.column_stack([xs, topo(xs)]), np.column_stack([xs, fundo(xs)])[::-1]]), .15)], cano)
    anel = campo((150, 48, 26), 5, 6)
    for x in (-13, -52, -93):
        h = fundo(x) - topo(x)
        t.traco([(x + 1, topo(x + 1) + .5), (x + 6.5, topo(x) + h * .22), (x + 5.5, topo(x) + h * .45), (x - 5, topo(x) + h * .74), (x - 24, fundo(x - 24) - .6)], 2.3, anel)
    for x, q in ((-23, .5), (-63, .52), (-104, .5)):
        y = topo(x) + (fundo(x) - topo(x)) * q; u = np.linspace(0, 2 * np.pi, 24)[:-1]; c = np.column_stack([np.cos(u), np.sin(u)])
        t.pinta([c * 2.5 + [x, y]], anel); t.pinta([c * 1.35 + [x, y]], cano); t.pinta([c * .55 + [x, y]], anel, forca=.7)
    preto = campo((25, 25, 25), 1.4, .4); t.pinta([ret(fora, 396, 0, 484)], preto)
    t.pinta([treme([[.5, 336], [fora, 326.5], [fora, 408.5], [.5, 404.6]], .1)], esq(movel, alcance_y=30, semente=5))
    t.pinta([treme([[.5, 331.8], [fora, 322.2], [fora, 328.2], [.5, 337.6]], .12)], campo((29, 28, 27), 1.5, .8))
    pe = esq(poca, alcance_y=90, semente=6, borda=False); mancha = lambda p, z, w=.25: t.pinta([treme(curva(p), w)], z, .4)
    mancha([(1, 406.3), (-24, 408.6), (-55, 411), (-68, 413.6), (-52, 416.2), (-24, 416.6), (1, 414.6)], pe)
    mancha([(1, 418), (-14, 419.2), (-34, 423.5), (-47, 430), (-41, 436.5), (-22, 437), (1, 432.3)], pe)
    mancha([(-60, 441), (-74, 436), (-92, 435), (-112, 438), (-125, 450), (-112, 462), (-88, 464), (-68, 458), (-57, 449), (-60, 441)], pe)
    mancha([(-8, 474), (-26, 470.5), (-48, 473), (-62, 484), (0, 486), (-8, 474)], pe)
    oliva = campo((50, 43, 22), 4, 2); folha = lambda x, y, c: mancha([(x - 6 * c, y), (x, y - 1.8 * c), (x + 7 * c, y - .6), (x + 4 * c, y + 1.9 * c), (x - 3 * c, y + 1.7 * c), (x - 6 * c, y)], oliva, .15)
    for q in ((-30, 456, 1.2), (-72, 474, .9), (-98, 424, .8)): folha(*q)
    E = t.a
    # ---------- direita: a frente da máquina acaba numa quina rebitada, e dali em diante é o costado dela, na sombra
    t = Tela(640.); chapa = dir_(maquina, P=26, O=9, alcance_y=9, semente=11, tenta=500); t.pinta([ret(634, -5, 760, 392)], chapa, 0)
    quina = lambda y: 688 + .018 * y; ys = np.linspace(-6, 394, 30)
    lado = lambda d: np.column_stack([quina(ys) + d, ys])
    t.pinta([np.vstack([lado(0), [[760, 394], [760, -6]]])], chapa * .5 + np.array([3, 3, 4]))
    t.pinta([np.vstack([lado(-3.4), lado(-.8)[::-1]])], chapa * 1.1 + np.array([30, 21, 7]), .5, .75)           # o fio de luz da quina
    # respiro no costado e a mangueira que sai dele
    for k in range(8):
        y = 58 + 9 * k; t.pinta([treme([[700, y], [737, y - 5.5], [737, y - 1.3], [700, y + 4.4]], .1)], campo((14, 13, 12), 1, .4)); t.pinta([treme([[700, y + 4.6], [737, y - 1.1], [737, y + .2], [700, y + 6]], .08)], campo((74, 58, 28), 3, 2), forca=.8)
    pd = dir_(poca, alcance_y=70, semente=7); preto = campo((25, 25, 25), 1.4, .4); oliva = campo((50, 43, 22), 4, 2)
    t.pinta([ret(634, 388.6, 760, 484)], preto)
    mancha([(638, 388.8), (690, 388.4), (729, 390.5), (738, 395), (722, 404), (694, 411.5), (664, 415.4), (638, 416.2)], pd)
    mancha([(638, 425.2), (664, 430.6), (690, 439), (709, 452), (712, 467), (700, 486), (638, 490)], pd)
    mancha([(733, 421), (752, 414), (770, 416), (770, 446), (748, 447), (732, 438), (727, 428), (733, 421)], pd, .3)
    for q in ((724, 470, 1.1), (738, 459, .7)): folha(*q)
    return casa(E[:, ::-1], F)[:, ::-1], casa(t.a, F[:, ::-1])

def casa(lado, miolo, alcance=22):
    """Acerta o tom da lateral ao do miolo na emenda e vai soltando para fora. As duas começam na emenda."""
    dif = np.median(miolo[:, :4], 1) - np.median(lado[:, :4], 1); dif = np.clip(ndi.gaussian_filter1d(ndi.median_filter(dif, (7, 1)), 2, axis=0), -26, 26)
    return np.clip(lado + dif[:, None] * np.exp(-(np.arange(lado.shape[1]) / alcance) ** 1.5)[None, :, None], 0, 255)

if __name__ == '__main__':
    im = np.array(Image.open(RAIZ + '/cenas/lab/fundo.webp').convert('RGB')); e, d = lados(im)
    Image.fromarray(np.hstack([e, im, d]).round().clip(0, 255).astype(np.uint8)).save(sys.argv[1])
