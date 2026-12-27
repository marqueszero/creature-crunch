"""Extend foreground objects clipped by the original lab stage to their natural ends.
Draw each extension at 1× and join it to the disc image. Ink the whole sprite in one
pass to hide the old edge.
estende(index, im, x, y) returns (larger image, x, y) or None. Stage coordinates run from 0 to 640, or −107
to 747 in widescreen."""
import numpy as np
import contorno
from lab_lados import curva
from recorta import acerta
E0, D1 = -107, 747
PRETO = (0, 0, 0, 255); LARANJA = (207, 92, 28, 127); LIMA = (189, 197, 117, 255); LIMAC = (223, 229, 167, 255); MESA = (134, 130, 117, 255); PAPEL = (223, 222, 211, 255)
CREME = (233, 230, 168, 255); PLACA = (138, 134, 118, 255); GRADE = (122, 118, 106, 255); VIDRO = (202, 217, 216, 255); ARO = (134, 141, 146, 255); VERM = (134, 56, 56, 255); HASTE = (135, 125, 134, 255); ROXO = (109, 85, 107, 255)

class Folha:
    """Paint a 1× stage patch using the 1996 area sum at each point."""
    def __init__(s, x0, x1, h): s.x0 = x0; s.a = np.zeros((h, x1 - x0, 4))
    def _poe(s, pols, cor):
        m = contorno.pinta([np.asarray(p, float) - [s.x0, 0] for p in pols], *s.a.shape[:2], 1.)[..., None]; c = np.array(cor, float) / 255; c[:3] *= c[3]
        s.a = s.a * (1 - m) + c * m
    def cor(s, pts, c, reto=False): s._poe([np.asarray(pts, float) if reto else curva(list(pts) + [pts[0]])], c)
    def traco(s, pts, larg=2.2, c=PRETO, reto=False, ponta=1.):
        p = np.asarray(pts, float) if reto else curva(pts); d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; u = np.linspace(0, d[-1], max(int(d[-1] / .4), 3)); p = np.stack([np.interp(u, d, p[:, k]) for k in (0, 1)], 1)
        t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; n = np.column_stack([-t[:, 1], t[:, 0]]); w = larg / 2 * np.minimum(1, ponta + (1 - ponta) * np.minimum(u, u[-1] - u) / 3)[:, None]
        s._poe([np.vstack([p + n * w, (p - n * w)[::-1]])], c)
        for q, r in ((p[0], w[0]), (p[-1], w[-1])): s.bola(q, r[0], c)
    def bola(s, q, r, c, ry=None, giro=0.):
        a = np.linspace(0, 2 * np.pi, 33)[:-1]; z = np.column_stack([r * np.cos(a), (ry or r) * np.sin(a)]); g = np.deg2rad(giro); s._poe([z @ np.array([[np.cos(g), np.sin(g)], [-np.sin(g), np.cos(g)]]) + q], c)
    def final(s):
        o = s.a.copy(); o[..., :3] = np.where(o[..., 3:] > 0, o[..., :3] / np.maximum(o[..., 3:], 1e-6), 0); return (o * 255).round().clip(0, 255).astype(np.uint8)

def cano(f, meio, larg, cor, linha=2.2):
    """Draw a tube with a black outline and colored core along the same axis."""
    p = curva(meio); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); n = np.column_stack([-t[:, 1], t[:, 0]]) * larg / 2
    f._poe([np.vstack([p + n, (p - n)[::-1]])], cor); f.traco(p + n, linha, reto=True); f.traco(p - n, linha, reto=True)

def vidros(h):                                              # 509 on the left
    f = Folha(E0, 0, h)
    # close the wire loop clipped by the edge. Give the other wire one more turn
    # before it reaches the ceiling.
    f.traco([(3, 32.2), (-1, 33.6), (-10, 37), (-16, 43.5), (-12, 50.3), (1, 55.9), (4, 57.2)], 2.3)
    f.traco([(4, 22.4), (0, 22.6), (-13, 23.4), (-29, 30), (-39, 45), (-36, 61), (-25, 66), (-17, 58), (-23, 45), (-40, 33), (-60, 21), (-78, 4), (-86, -8)], 2.3)
    # table and paper
    f.cor([(1, 426.7), (E0 - 3, 395), (E0 - 3, h + 3), (1, h + 3)], MESA, True); f.cor([(1, 445), (E0 - 3, 481), (1, 481)], PAPEL, True)
    f.traco([(3, 445), (-50, 461.8), (E0 - 3, 481)], 2.); f.traco([(4, 428), (0, 426.7), (-50, 412), (E0 - 3, 395)], 2.1)
    # upright bottle on the table at the end of the orange pipe
    corpo = [(-59.5, 300), (-53, 330), (-41, 372), (-34, 404), (-35, 421), (-45, 429), (-66, 431.5), (-87, 429), (-97, 421), (-98, 404), (-91, 372), (-79, 330), (-72.5, 300)]
    f.cor([(-59.5, 262), *corpo, (-72.5, 262)], LARANJA)
    liquido = [(-43.5, 364), (-36, 396), (-34, 410), (-35.5, 421), (-45, 429), (-66, 431.5), (-87, 429), (-96.5, 421), (-98, 410), (-96, 396), (-88.5, 364)]
    f.cor(curva(liquido), LIMA, True); f.bola((-66, 364), 22.6, LIMAC, 5.2); f.traco([(-88.6, 364), (-80, 359.7), (-66, 358.6), (-52, 359.7), (-43.4, 364), (-52, 368.3), (-66, 369.4), (-80, 368.3), (-88.6, 364)], 1.9)
    f.traco([(-59.5, 270), (-59.5, 285), *corpo, (-72.5, 285), (-72.5, 270)], 2.3)
    cano(f, [(5, 165.1), (0, 165.2), (-16, 167.6), (-34, 175), (-50, 189), (-60, 208), (-65, 232), (-66, 258), (-66, 276)], 9.2, LARANJA)
    f.cor([(-75, 257), (-57, 257), (-59.5, 272), (-72.5, 272)], (128, 104, 28, 255), True); f.traco([(-75, 257), (-57, 257), (-59.5, 272), (-72.5, 272), (-75, 257)], 2., reto=True)
    # inner turn of the coil
    f.cor([(1, 193.5), (-2.4, 197.2), (-3.7, 202.5), (-2.5, 207.8), (1, 211.6)], LARANJA); f.traco([(3, 191), (0, 194), (-2.6, 197.6), (-3.7, 202.5), (-2.6, 207.6), (0, 211), (3, 213.8)], 2.4)
    # flask and funnel with the near side mirrored from the far side
    f.cor([(1, 283.6), (-4.5, 290.5), (-8.2, 299), (-9.6, 307), (-8.8, 314.5), (1, 314.5)], LARANJA); f.cor([(1, 310.4), (-5, 311.8), (-8.8, 314.5), (-5, 317.2), (1, 318.6)], LIMAC); f.cor([(1, 318.4), (-8.8, 314.5), (-7.6, 321), (-4, 328.6), (1, 336)], LIMA)
    f.traco([(4, 280.4), (0, 284.6), (-4.8, 291), (-8.3, 299.4), (-9.6, 307), (-8.8, 314.5), (-7.4, 321.4), (-3.8, 329), (0, 334.8), (4, 339)], 2.5)
    f.traco([(4, 309.9), (0, 310.4), (-5, 311.7), (-8.8, 314.5), (-5, 317.1), (0, 318.4), (4, 319)], 1.9)
    cano(f, [(6, 454.6), (0, 454.6), (-15, 455.2), (-27, 460.5), (-33, 471), (-34.5, 490)], 8.7, LIMA)
    return f

def luzes(h):                                               # 487. Continue the string of lights up to the ceiling, matching the other bulbs.
    f = Folha(E0, 0, h); f.traco([(4, 47.2), (0, 47.4), (-22, 47.6), (-46, 41.5), (-68, 28), (-88, 10), (-97, -4)], .95)
    for x, y, c, g in ((-27, 47.4, (93, 92, 184, 255), 72), (-63, 32, (83, 160, 100, 255), 60)):
        u = np.array([np.cos(np.deg2rad(g)), np.sin(np.deg2rad(g))]); v = np.array([-u[1], u[0]]); p = np.array([x, y]); q = lambda a, b: p + u * a + v * b
        corpo = [q(3, -1.2), q(6, -2.7), q(9, -2.2), q(13.5, 1.5), q(9.5, 2.6), q(6, 2.5), q(3, 1.2)]
        f.cor(corpo, c); f.traco(corpo + corpo[:1], .9); f.cor([q(0, -1.7), q(3.2, -1.7), q(3.2, 1.7), q(0, 1.7)], (142, 142, 130, 255), True)
    return f

def painel(h):                                              # 511. End the dial and gray plate here. The background supplies the rest of the front panel.
    f = Folha(640, D1, h)
    arco = [(639, 81.6), (645, 83.2), (652, 87.6), (658, 95), (662.4, 106)]
    f.cor([(638, 120.6), (638, 81.6), *curva(arco), (662.4, 106)], CREME, True); f.traco([(635, 81.4), *arco], 2.); f.traco([(630, 125.7), (639, 120.2), (662.4, 106)], 1.9, reto=True)
    for a, b in (((648.5, 85.4), (646.4, 89.6)), ((656.2, 92.4), (652.6, 95.4)), ((660.4, 101), (656, 102.4))): f.traco([a, b], 1.1, reto=True)
    alto = [(639, 260.9), (646, 256), (653, 250.2), (658, 245.4)]; dir_ = [(658, 245.4), (659.4, 280), (661, 320), (663, 372)]
    f.cor([*curva(alto), *dir_[1:], (638, 372)], PLACA, True); f.cor([(638, 308.4), (660.6, 303.4), *dir_[2:], (638, 372)], GRADE, True)
    for y in (308.6, 314.4, 321.4, 327.6, 334, 341.4, 346.7, 355.4, 362.4): f.traco([(636, y + .7), (639.5, y), (660.4 + (y - 308) * .035, y - 4.7)], 1.25, reto=True)
    f.traco([(635, 263.6), *alto], 2.1); f.traco(dir_, 2.1); return f

def bancada(h, y0):                                         # 510. Slope the worktop upward until it leaves the wide stage.
    f = Folha(640, D1, y0 + h); beira = lambda x: 360.6 - .655 * (x - 639); q = lambda x, d: (x, beira(x) + d)
    f.cor([(638, beira(638)), (D1 + 3, beira(D1 + 3)), (D1 + 3, 490), (638, 490)], MESA, True); f.traco([q(634, 0), q(D1 + 3, 0)], 2.1, reto=True)
    f.bola((639.6, 375.6), 9.6, PRETO, 5.6, -27); f.bola((639.6, 375.6), 7.6, VERM, 3.8, -27)
    # glass dial with a half-moon face, chord on the left and outer rim
    arco = [(616.5, 407), (626, 400.4), (638, 397.2), (650, 398.4), (660.4, 405.4), (667, 419), (666.6, 436), (659, 450.6), (649.5, 461)]
    f.cor([*curva(arco)], VIDRO, True); aro = [(616.5, 407), (649.5, 461), (646.4, 464.6), (613.4, 409.6)]; f.cor(aro, ARO, True)
    f.traco(arco, 2.1); f.traco([aro[0], aro[1]], 1.9, reto=True); f.traco([aro[3], aro[2], aro[1]], 1.9, reto=True)
    # bolted panel joint identifies the bench without suggesting a click target
    j = lambda x: (x, beira(x) + 26 + .1 * (x - 640)); f.traco([j(676), j(D1 + 3)], 1.1, reto=True)
    f.traco([j(676), (690, 420), (716, 490)], 1.1, reto=True)
    for x, y in ((688, beira(688) + 38), (727, beira(727) + 43), (709, 440)): f.bola((x, y), 2.6, PRETO); f.bola((x, y), 1.5, ARO)
    return f

def alavanca(im, x, h, y0):                                 # 439–443. The rod tip turns with the purple hand.
    f = Folha(640, 660, y0 + h); a = im[:, 639 - x]; op = np.nonzero(a[:, 3] > 60)[0]; g = np.split(op, np.nonzero(np.diff(op) > 1)[0] + 1); b = im[:, 636 - x]
    t, z = g[-1][0] + y0 + .9, g[-1][-1] + y0 + .3; alt = z - t
    f.cor([(638, t - 1.5), (640, t + .3), (640 + .42 * alt, t + .62 * alt), (640 + .46 * alt, z - 1.6), (640 + .3 * alt, z - .4), (638, z - .4)], HASTE, True)
    f.traco([(637, t - 3.6), (640, t + .3), (640 + .42 * alt, t + .62 * alt), (640 + .46 * alt, z - 1.8), (640 + .28 * alt, z - .5), (637, z - .6)], 2.)
    if len(g) > 1:                                          # the glove cuff touches the edge in just one frame
        t, z = g[0][0] + y0 + 1., g[0][-1] + y0; f.cor([(638, t - 2), (642, t + 3), (641.4, z - 3), (638, z)], ROXO, True); f.traco([(637, t - 3.2), (640, t + .4), (642, t + 3.6), (641.2, z - 2.4), (637, z + .8)], 2.)
    return f

def estende(i, im, x, y):
    im = acerta(im, x); h, w = im.shape[:2]; dentro = lambda f: f.final()[y:y + h]
    if i in (509, 487): e = dentro((vidros if i == 509 else luzes)(y + h)); return np.hstack([e, im]), E0, y
    if i == 511:                                            # the panel extends beyond the drawing height where the bench covers it
        return np.hstack([im[:, :640 - x], dentro(painel(y + h))]), x, y
    if i == 510:                                            # the bench rises above the old top
        f = bancada(h, y).final(); alto = 285; o = np.zeros((y + h - alto, D1 - x, 4), np.uint8); o[y - alto:, :640 - x] = im[:, :640 - x]; o[:, 640 - x:] = f[alto:y + h]; return o, x, alto
    if 439 <= i <= 443: return np.hstack([im[:, :640 - x], dentro(alavanca(im, x, h, y))]), x, y
    return None

if __name__ == '__main__':                                  # composite a 1× frame with lab_frente.py LATERAL_1X.png OUTPUT.png
    import sys, json, os
    from PIL import Image
    from recorta import desenho
    o = Image.open(sys.argv[1]).convert('RGBA'); q = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lab-quadro.json')))
    for c, i in q['camadas']:
        im, x, y = desenho(c, i); e = estende(i, np.array(im), x, y)
        if e: im, x, y = Image.fromarray(e[0]), *e[1:]
        X = x + 107; o.alpha_composite(im.crop((max(-X, 0), max(-y, 0), im.width, im.height)), (max(X, 0), max(y, 0)))
    o.convert('RGB').save(sys.argv[2])
