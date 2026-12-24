"""Abertura: o que a borda cortava e existe inteiro em outra cena, ou se deduz do que aparece. Entra em lados_cenas."""
import os
import numpy as np
from PIL import Image
from lados_base import *
CARTAZ = os.environ.get('CC_CARTAZ', '../dados/ampliado/fundos-4x/intro-lab-wide--fundo.k4b-c0-x4.png')   # o laboratório largo ampliado, com o cartaz inteiro
# projeção do cartaz do laboratório para o plano da máquina (mínimos quadrados sobre 8 pontos do desenho e a linha do chão), e o que ela ainda erra perto da borda: (onde caiu, onde está em 1996)
H = np.array([[2.58716985e-01, 1.16491727e-01, 1.76162062e+02], [-5.77926546e-01, 9.07863082e-01, 6.40619413e+00], [-1.33879122e-03, -4.79147544e-04, 1]])
ERRO = [((620.3, 113), (620, 113.3)), ((630, 126.7), (629, 126.7)), ((628.3, 161.3), (629, 159)), ((612.7, 171), (614.7, 170.3)), ((636.7, 172.7), (635, 175)), ((631.7, 195), (635.3, 195)), ((610.7, 216.7), (615.7, 213)), ((617.3, 231.7), (624.3, 235.7)), ((602.7, 233), (601.7, 241.7)), ((628, 233), (635, 231.7)), ((640, 118.5), (640, 116)), ((640, 94), (640, 92.4)), ((655, 100), (655, 98))]
CANTOS = [(274, 261.6), (333.6, 235.4), (350.6, 391.4), (285.6, 391.6)]
def leva(H, p): q = np.c_[np.asarray(p, float), np.ones(len(p))] @ H.T; return q[:, :2] / q[:, 2:]
def cartaz(s):
    im = np.asarray(Image.open(CARTAZ).convert('RGB'), np.float32); k = im.shape[1] / 640; G = np.linalg.inv(H); n = 3; o = 0; f = s.fora; xs = (np.arange(W) - LADO)[f]
    for i in range(n):
        for j in range(n):
            X, Y = np.meshgrid(xs + (i + .5) / n, np.arange(ALT) + (j + .5) / n); w = [np.exp(-((X - q[0]) ** 2 + (Y - q[1]) ** 2) / (2 * 16 ** 2)) for _, q in ERRO]; t = sum(w) + .15
            x, y = X - sum(v * (q[0] - p[0]) for v, (p, q) in zip(w, ERRO)) / t, Y - sum(v * (q[1] - p[1]) for v, (p, q) in zip(w, ERRO)) / t
            q = np.stack([x, y, np.ones_like(x)], -1) @ G.T; x, y = q[..., 0] / q[..., 2] * k - .5, q[..., 1] / q[..., 2] * k - .5; o = o + np.stack([ndi.map_coordinates(im[..., c], [y, x], order=1, mode='nearest') for c in range(3)], -1)
    z = s.a.copy(); z[:, f] = o / n ** 2; return z
def poster(s):
    """Intro I e W: o cartaz do monstro, inteiro no laboratório largo, na perspectiva deste plano. A moldura verde-escura segue nos dois lados que já a tinham."""
    c = leva(H, CANTOS); c[0], c[1] = (545, 169), (658.4, 68.4); tl, tr, br, bl = c; u = (tr - tl) / np.linalg.norm(tr - tl); v = (bl - tl) / np.linalg.norm(bl - tl); n1, n2 = np.array([u[1], -u[0]]), np.array([-v[1], v[0]])
    oliva = s.campo((66, 60, 34), 3, 3); s.pinta([[tl + n1 * 5.4, tr + n1 * 5.4, tr, tl]], oliva, .4); s.pinta([[tl + n2 * 5.4, bl + n2 * 5.4 - v * 1, bl, tl]], oliva, .4)
    s.pinta([c], cartaz(s), .35); s.traco([tl, tr], 1.8, (12, 12, 10), 1, reto=True); s.traco([tr, br], 1.8, (12, 12, 10), 1, reto=True); s.traco([tl, bl], 1.8, (12, 12, 10), 1, reto=True); s.traco([bl, br], 1.8, (12, 12, 10), 1, reto=True)
def painel_k(s):
    """Intro K, direita: a chapa preta com a trama fina, e a parede vermelha só na nesga que ainda aparece no alto."""
    s.pinta([s.ret(638, -5, 754, 484)], s.tecido('d', 0, 480, alc=62, P=26, O=9, alcance_y=26, tom=False, semente=3, sem=[[(478, 60), (642, 60), (642, 290), (478, 290)], [(478, -5), (642, -5), (642, 14), (478, 40)]]), 0)
    z = s.tecido('d', 8, 150, alc=60, liso=9, grao=2.2, perto=16, sem=[[(478, 66), (642, 66), (642, 150), (478, 150)], [(478, -5), (642, -5), (642, 10), (478, 34)]]); s.pinta([s.ret(638, -5, 754, 158)], z, 14); s.pinta([s.ret(638, -5, 754, 140)], z, 4)
    s.iguala('d', n=8, some=70, alto=15); s.pinta([[(638, -5), (638, 4), (662, -1), (680, -5)]], s.campo(s.cor(634, 2, 1), 5, 3), .8)
def dedos(n):
    """Intro K: a mão do Drod passa da borda por um instante; cada dedo acaba na ponta redonda."""
    def g(im, x, y):
        from lados_pecas import junta, tom, Folha, E0, D1
        f = Folha(640, D1, 480); c = tom(im, 636 - x, {64: 140, 65: 86}[n] - y, 1)
        for L in {64: ([(638, 3.4), (645, 5), (648.6, 12), (646, 21), (638, 29.6)], [(638, 84.4), (652, 81), (664, 82), (669, 89), (665, 97.6), (653, 102), (638, 105.6)], [(638, 133.2), (654, 132.6), (664, 135.6), (666.4, 142), (661, 148), (638, 149.4)]), 65: ([(638, 75.6), (647, 76), (652.6, 81), (649.6, 88.4), (638, 96.2)],)}[n]: f.cor([*curva(L)], c, True); f.traco(L, 1.7)
        return junta(im, x, y, f, 'd')
    return g
def maos(im, x, y):
    """Intro I: Wesley voa de costas; os braços e a franja acabam."""
    from lados_pecas import junta, tom, Folha, E0, D1
    f = Folha(640, D1, 480); c, r = tom(im, 636 - x, 67, 0), tom(im, 630 - x, 4, 1); k = (0, 0, 0, 255)
    h = [(638, -2), (654, -2), (650, 5), (644, 9), (638, 8.6)]; f.cor(h, r, True); f.traco(h[1:], 1.8)
    for y0, y1, m in ((38.6, 51.4, [(638, 38.8), (650, 37), (658, 33), (662, 26), (667, 26.6), (666, 34), (674, 31), (678, 35), (670, 39.6), (679, 41), (679, 46), (669, 46.4), (674, 52), (670, 55), (661, 50.6), (650, 50.6), (638, 52)]), (64.6, 69.6, [(638, 64.8), (658, 63.4), (664, 59), (667, 52), (672, 53), (671, 60), (680, 57), (684, 61), (676, 65), (685, 66), (685, 71), (675, 71.4), (680, 77), (676, 80), (667, 74.4), (658, 69), (638, 69.8)])): f.cor([*curva(m)], c, True); f.traco(m, 1.7)
    return junta(im, x, y, f, 'd')
def laboratorio(s):
    """Intro Lab Wide: a mesma sala do laboratório. As laterais são as aprovadas de lá, feitas com a tinta deste fundo; o fio de luzes e o painel, que aqui já vêm pintados na parede, também."""
    import lab_lados, lab_frente
    lab_lados.R = np.random.default_rng(1996); e, _ = lab_lados.lados(s.F.round().clip(0, 255).astype(np.uint8)); lab_lados.R = np.random.default_rng(1996); _, d = lab_lados.lados(np.asarray(Image.open(lab_lados.RAIZ + '/cenas/lab/fundo.webp').convert('RGB'))); s.a[:, :LADO], s.a[:, LADO + 640:] = e, d
    for f in (lab_frente.luzes(ALT), lab_frente.painel(ALT)):
        o = np.zeros((ALT, W, 4)); a = max(f.x0, -LADO) + LADO; n = min(f.a.shape[1], W - a); o[:, a:a + n] = f.a[:ALT, :n]; o[:, LADO:LADO + 640] = 0; s.a = s.a * (1 - o[..., 3:]) + o[..., :3] * 255
def do_lab(j, dx=0, dy=0):
    """A mesma peça do laboratório, com o quadro deste plano deslocado (dx, dy)."""
    def g(im, x, y):
        import lab_frente; o, X, Y = lab_frente.estende(j, im, x - dx, y - dy); X += dx; Y += dy; c = max(-LADO - X, 0); return o[:, c:], X + c, Y
    return g
def fecha(fundo=.3, teto=16):
    """Nuvem e bolha que a borda corta: cada pedaço fecha em arco."""
    def g(im, x, y):
        from lados_pecas import junta, Folha, D1
        a = im[:, 639 - x]; m = np.nonzero(a[:, 3] > 120)[0]; f = Folha(640, D1, 480)
        for q in np.split(m, np.nonzero(np.diff(m) > 1)[0] + 1):
            if len(q) < 3: continue
            u, v = q[0] + y, q[-1] + 1 + y; d = min((v - u) * fundo, teto); z = im[q, max(630 - x, 0):640 - x].reshape(-1, 4); z = z[z[:, 3] > 200]; c = np.median(z[z[:, :3].sum(1) >= np.median(z[:, :3].sum(1))], 0); L = [(638, u + .8), (640 + d * .75, u + (v - u) * .2), (640 + d, (u + v) / 2), (640 + d * .75, v - (v - u) * .2), (638, v - .8)]; f.cor(curva(L), tuple(int(k) for k in c[:3]) + (255,), True); f.traco(L, 1.8)
        return junta(im, x, y, f, 'd')
    return g
def _ponta(l):
    def g(im, x, y): from lados_pecas import ponta; return ponta(l)(im[:, :640 - x] if l == 'd' else im, x, y)
    return g
def banco(im, x, y):
    """O banco voa para a direita: neste quadro (270) aparecem o resto das pernas e o assento, tirados do quadro anterior, inteiro."""
    from lados_pecas import junta, Folha, D1; from recorta import desenho
    a, u, v = desenho('Intro Lab Wide', 269); a = np.asarray(a.convert('RGBA'), np.float32); de = np.array([(474, 347), (516, 385), (537, 422), (525, 331), (567, 366), (585, 330), (560, 295)], float); pa = np.array([(533, 320), (563, 351), (569, 394), (592, 305), (617, 356), (640, 341), (640, 286)], float)
    M = np.linalg.lstsq(np.c_[pa, np.ones(len(pa))], de, rcond=None)[0]; f = Folha(640, D1, 480); n = 3; o = 0; a[..., :3] *= a[..., 3:] / 255
    for i in range(n):
        for j in range(n):
            X, Y = np.meshgrid(np.arange(640, D1) + (i + .5) / n, np.arange(480) + (j + .5) / n); q = np.stack([X, Y, np.ones_like(X)], -1) @ M; o = o + np.stack([ndi.map_coordinates(a[..., c], [q[..., 1] - v - .5, q[..., 0] - u - .5], order=1) for c in range(4)], -1)
    f.a[:480, 640 - f.x0:640 - f.x0 + D1 - 640] = o / n ** 2 / 255; return junta(im[:, :640 - x], x, y, f, 'd')
def pernas(im, x, y):
    """Os outros quadros do banco: as pernas seguem retas até sumir atrás da bancada."""
    from lados_pecas import junta, Folha, D1
    f = Folha(640, D1, 480); a = im[..., 3] > 120; sep = lambda m: np.split(m, np.nonzero(np.diff(m) > 1)[0] + 1); t = lambda k: [(q[0] + y, q[-1] + 1 + y) for q in sep(np.nonzero(a[:, k - x])[0]) if len(q) > 2]; k0 = max(x + 4, 630); d, e = t(639), t(k0)
    for p, q in d:
        r = min(e, key=lambda r: abs(r[0] - p), default=(p, q)); m = np.clip((p + q - r[0] - r[1]) / 2 / (639 - k0), -.3, .3) if 639 - k0 > 6 else .24; X = 700; f.cor([(638, p + .7), (X, p + .7 + m * 62), (X, q - .7 + m * 62), (638, q - .7)], (184, 159, 110, 255), True)
        for h in (p + .7, q - .7): f.traco([(638, h), (X, h + m * 62)], 1.5, reto=True)
    return junta(im[:, :640 - x], x, y, f, 'd')
PECAS = {'Intro Lab Wide': {219: _ponta('d'), 270: banco, **{i: pernas for i in range(271, 275)}, 276: _ponta('e'), **{i: _ponta('d') for i in range(342, 347)}, 347: fecha(), 14: do_lab(509, -4), 15: do_lab(510, 0, 1), **{i: do_lab(439) for i in range(9)}}, 'Intro Sc.K': {64: dedos(64), 65: dedos(65)}, 'Intro Sc.I': {15: maos}}
def mostradores(s):
    """Intro K: os dois mostradores que a borda partia acabam no painel."""
    p = s.cor(620, 110, 3); k = (16, 16, 14); a = [(638, 98.4), (643, 102.6), (649, 107.6), (655, 113.4), (660.6, 120)]; b = [(638, 244.6), (644, 252), (650, 260.4), (655.6, 270), (659.4, 279.4)]
    s.pinta([[*curva(a), (638, 122.8)]], s.campo(p, .8, .5), .35); s.pinta([[*curva(b), (638, 280.3)]], s.campo(s.cor(620, 265, 3), .8, .5), .35)
    for q in (a, [(638, 122.8), (661, 119.8)], b, [(638, 280.4), (660, 279.4)]): s.traco(q, 1.7, k, 1)
    for q in ([(647, 106), (640, 108.4)], [(654.6, 113), (647, 114.4)], [(644, 252), (638, 256)], [(651.4, 262.4), (644.6, 265)], [(656.8, 273.4), (650, 274.4)]): s.traco(q, 1.2, k, .8, reto=True)
