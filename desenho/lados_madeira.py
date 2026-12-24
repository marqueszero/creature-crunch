"""Ante Room: o arco e a mísula que a borda partia, a coluna da mesma madeira por trás de que o Wesley entra e sai à direita, e o carro do guarda inteiro à esquerda."""
import numpy as np
from lab_frente import Folha
from lab_lados import curva
from recorta import desenho, acerta
E0, D1 = -107, 747; ROXO, FUNDO, CLARO, VEIO = (92, 62, 112), (156, 110, 190), (204, 158, 240), (150, 92, 156)
def linha_(s, p, w=2., c=ROXO, f=.95): s.traco(p, w, s.campo(c, 5, 4), .9, .45, f)

def alto(s):
    """Direita, acima de onde a cópia do arco vizinho começa: o arco claro segue até sumir atrás da viga escura, que sobe até o teto."""
    q = lambda x, y, r=3: np.median(s.a[y - r:y + r + 1, x - r + 107:x + r + 108].reshape(-1, 3), 0); par, claro, fundo = (q(655, 62) + q(632, 48)) / 2, q(632, 18), q(716, 58)
    s.pinta([[(639.6, 51), (639.6, -6), (752, -6), (752, 51)]], s.campo(par, 4, 1.5), .4)
    sob = [(639, 28.6), (654, 23.4), (672, 16), (690, 6), (704, -6)]; s.pinta([[*curva(sob), (639.6, -6)]], s.campo(claro, 3.4, 2), .4); linha_(s, [(638, 29.6), *sob[1:]], 3, (132, 88, 122)); linha_(s, [(638, 13.4), (654, 10), (672, 2), (680, -6)], 1.4, VEIO)
    viga = [(677.6, 51), (690, 34), (704, 16), (720, -6)]; s.pinta([[*curva(viga), (752, -6), (752, 52), (677, 52)]], s.campo(fundo, 4, 2), .4); linha_(s, [(675, 54), *viga], 3)
    for p in ([(709, 53), (722, 42), (734, 22), (752, 4)], [(727, 53), (738, 46), (752, 34)], [(700, 32), (712, 18), (728, -6)]): linha_(s, p, 1.7)
def voluta(s):
    """Esquerda: o caracol da mísula, que no disco só mostra a volta de fora."""
    # a frente clara da mísula passa um pouco da borda e acaba no contorno grosso, como nas outras quatro
    s.pinta([[(3, 1), (0, 4), (-4.8, 14), (-6.4, 38), (-6.4, 72), (3, 72)]], s.campo(s.cor(6, 46, 3), 3, 2), .4); linha_(s, [(3, -3), (0, 4), (-4.8, 14), (-6.3, 36), (-6.4, 54), (-6.2, 68)], 2.6)
    s.pinta([[(-5.2, 122.8), (3, 121.8), (3, 134), (-5.2, 133.2)]], s.campo(s.cor(4, 128, 2), 3, 2), .8)
    s.pinta([curva([(3, 66), (-6, 66), (-14, 72), (-17, 82), (-13, 92), (-5, 97), (3, 97), (3, 66)])], s.campo((176, 124, 206), 4, 2), .5)
    linha_(s, [(4, 70.5), (-3, 66.4), (-10, 68.4), (-15.6, 76), (-15.6, 86), (-10, 93.6), (-2, 95.4), (4, 90)], 2.4); linha_(s, [(-3, 89), (-8.6, 86), (-9.6, 79), (-5, 74.6), (.4, 77.4), (.6, 83), (-3.4, 83.6)], 2.)
PX = lambda y: np.interp(y, [0, 214, 214.5, 230, 230.5, 300, 380, 446, 446.5, 459, 459.5, 473, 473.5, 480], [640, 640, 641.4, 641.4, 646, 644.6, 646.4, 644.6, 642.4, 642.4, 640.6, 640.6, 640, 640])
def coluna(s):
    s.sombra([(660, 474), (704, 474), (740, 484), (668, 484)], .76, 2.5); s.sombra([(684, 232), (693, 238), (693, 450), (684, 456)], .84, 3)
    q = np.linspace(230, 447, 40); esq = np.column_stack([PX(q + .6), q]); meio = np.column_stack([PX(q + .6) + 9.5 + 1.2 * np.sin(q / 21), q]); dir_ = np.column_stack([685 + 1.5 * np.sin(q / 27 + 1), q])
    s.pinta([np.vstack([esq, dir_[::-1]])], s.campo(CLARO, 4, 4), .4); s.pinta([np.vstack([esq, meio[::-1]])], s.campo(FUNDO, 4, 6), .4)
    linha_(s, esq, 3); linha_(s, meio, 2); linha_(s, dir_, 2.8, (124, 82, 126))
    for p in ([(661, 232), (663, 262), (659, 292), (664, 330), (662, 372), (666, 410), (664, 446)], [(672, 232), (670, 254), (674, 280), (672, 300)], [(674, 330), (671, 352), (676, 384), (673, 420), (676, 446)], [(666, 306), (670, 318), (669, 336), (665, 344), (664, 326), (667, 314)], [(680, 240), (679, 276), (681, 306)], [(680, 400), (679, 424), (681, 446)]): linha_(s, p, 1.5, VEIO, .85)
    for p in ([(650, 246), (652, 280), (649, 320)], [(651, 350), (650, 392), (652, 430)]): linha_(s, p, 1.5, ROXO, .8)
    for p in ([(671, 262), (672, 269)], [(675, 366), (675.6, 371)], [(658, 400), (659, 408)]): s.traco(p, 2.6, (108, 70, 150), .6, .5, .9)
    for x0, x1, y0, y1, d in ((641.4, 693, 214, 230.4, 1.4), (642.4, 691, 446.4, 459.6, 1.2), (640.6, 699, 459.6, 473.4, 1.6)):
        c = [(x0, y0), (x1, y0 + d), (x1 - 1.4, y1 + d), (x0, y1)]; s.pinta([c], s.campo(CLARO, 4, 6), .4); s.pinta([[(x0, y0), (x0 + 11, y0 + .3), (x0 + 11, y1 + .3), (x0, y1)]], s.campo(FUNDO, 4, 5), .4)
        linha_(s, [*c, c[0]], 2.5) if False else [linha_(s, [a, b], 2.5) for a, b in zip(c, c[1:] + c[:1])]; linha_(s, [(x0 + 11, y0 + .6), (x0 + 11, y1)], 1.8); linha_(s, [(x0 + 20, (y0 + y1) / 2 - 1), (x0 + 32, (y0 + y1) / 2 + 1.4), (x1 - 4, (y0 + y1) / 2)], 1.4, VEIO, .85)

# ---------- objetos
def atras(n=8):                                             # some atrás da coluna: segue uns pontos e acaba na beira dela
    import lados_saguao as g; return g.segue('d', n, PX)
def corta(im, x, y): from lados_saguao import solta; f = im[max(-y, 0):480 - y]; t = np.zeros((480, D1 - E0, 4), np.uint8); t[max(y, 0):max(y, 0) + len(f), x - E0:x - E0 + f.shape[1]] = f[:, :D1 - x]; return solta(im, x, y, t, 'd', PX)
def carro(c, sx=1.):
    """A frente do carro vem do quadro 164, em que ele aparece inteiro: as `c` primeiras colunas, com a altura ajustada à da borda."""
    def g(im, x, y):
        from lados_saguao import solta
        b, _, _ = desenho('Ante Room', 164); b = np.array(b).astype(float); im = im.copy(); im[:, -x] = im[:, 1 - x]
        def alt(a, k): m = np.nonzero(a[:, k, 3] > 120)[0]; return float(m[0]), float(m[-1] + 1)
        t, z = alt(im, 2 - x); t0, z0 = alt(b, min(c + 2, b.shape[1] - 1)); k = (z - t) / (z0 - t0); o = np.zeros((480, D1 - E0, 4)); b[..., :3] *= b[..., 3:] / 255
        ys = (np.arange(480) + .5 - (y + t)) / k + t0 - .5; xs = np.arange(E0, 0) + .5; u = xs / sx + c - .5
        from scipy import ndimage as ndi; Y, X = np.meshgrid(ys, u, indexing='ij'); o[:, :107] = np.stack([ndi.map_coordinates(b[..., q], [Y, X], order=1, cval=0) for q in range(4)], -1); o[..., :3] = np.where(o[..., 3:] > 0, o[..., :3] * 255 / np.maximum(o[..., 3:], 1), 0)
        return solta(im, x, y, o.clip(0, 255).round().astype(np.uint8), 'e')
    return g
C = {135: 5, 136: 24, 137: 40, 138: 62, 139: 62, 140: 66, 151: 58, 152: 56, 153: 58, 159: 64, 160: 62}
def _ponta(l):
    def g(im, x, y): from lados_pecas import ponta; return ponta(l)(im, x, y)
    return g
PECAS = {**{i: carro(c) for i, c in C.items()}, **{i: _ponta('d') for i in (279, 280, 281)}, **{i: corta for i in range(164, 169)}, **{i: atras() for i in (*range(602, 608), *range(612, 620), 698, 699, *range(702, 711), 362, 363, 386, 387)}}
