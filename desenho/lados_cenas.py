"""Laterais da abertura, dos closes e do final. O lados_salas importa CENAS daqui. As que ficam sem lateral estão em SEM, com o porquê."""
import numpy as np
from lados_base import *
from lados_saguao import outro_sc_24
import lados_abertura
from lados_estufa import greenhouse_closeup
from lados_mato import intro_sc_c, intro_sc_d, intro_sc_f, intro_sc_h, intro_sc_s, intro_sc_u, intro_drod_closeup, trophy_room_closeup, dining_room_closeup, outro_sc_23, outro_sc_25, credits
SEM = {'intro-sc-p': 'o rosto enche a tela', 'titles': 'fundo preto: a página já é preta'}

def espelho(s, lado, eixo=None, m=None):
    """A lateral é o miolo refletido na borda: para céu, nuvem e fundo fora de foco, em que ninguém vê a dobra."""
    e = 0 if lado == 'e' else 640; x = np.arange(W) + .5 - LADO; o = s.a.copy(); eixo = e if eixo is None else eixo
    for c in np.nonzero(s.fora)[0]:
        if (x[c] < 0) == (lado == 'e'): k = 2 * eixo - x[c]; k = abs(k) if lado == 'e' else min(k, 1279 - k); k = k if m is None else m - abs(k % (2 * m) - m) if lado == 'e' else k; o[:, c] = s.F[:, int(np.clip(k, 0, 639))]
    s.a = o
def escurece(s, u0=0., u1=107., fim=.0):
    """A vinheta do close continua até o preto."""
    x = np.arange(W) + .5 - LADO; u = np.where(x < 0, -x, np.where(x > 640, x - 640, 0)); f = 1 - (1 - fim) * np.clip((u - u0) / (u1 - u0), 0, 1) ** 1.3; s.a = np.where(s.fora[None, :, None], s.a * f[None, :, None], s.a)
def tronco(s, lado, larg, cor=(14, 14, 18), risco=(38, 52, 50), pe=22, semente=3):
    """Árvore em primeiro plano, quase preta, com a beira de dentro reta no fim do palco: quem entra em cena sai de trás dela."""
    r = np.random.default_rng(semente); e, sg = (0, -1) if lado == 'e' else (640, 1); X = lambda u: e + sg * u; y = np.linspace(-6, 486, 30); t = np.clip(y, 0, 480) / 480
    fora = larg + 14 * (1 - t) ** 4 + pe * t ** 5 + ndi.gaussian_filter1d(r.normal(0, 7, 30), 2); s.pinta([np.vstack([np.column_stack([X(0 * y - 2), y]), np.column_stack([X(fora), y])[::-1]])], s.campo(cor, 2, 2), .5)
    for y0, d, w in ((70, 46, 11), (150, 30, 7)): b = float(np.interp(y0, y, fora)); s.traco([(X(b - 6), y0 + 12), (X(b + d * .4), y0 - 6), (X(b + d), y0 - 34)], w, s.campo(cor, 2, 2), .15, .5)
    for k in (.18, .4, .62, .84):
        a = r.uniform(-10, 60)
        while a < 470: z = a + r.uniform(90, 200); q = np.linspace(a, z, 6); s.traco([(X(np.interp(v, y, fora) * k + r.normal(0, 1.6)), v) for v in q], 1.7, risco, .3, .5, .75); a = z + r.uniform(10, 40)

def intro_front_door(s):
    s.pinta([s.ret(-114, -5, 2, 484)], s.tecido('e', 0, 346.6, alc=60, liso=9, grao=3.4, sem=[[(92, -5), (160, -5), (160, 350), (18, 350)]])); s.pinta([s.ret(638, -5, 754, 484)], s.fluxo('d', [cte(349.9), cte(480)], alc=60, perto=16, semente=2, sem=[[(520, 349.9), (642, 349.9), (642, 392), (520, 392)], [(478, -5), (566, -5), (622, 350), (478, 350)]]))
    s.pinta([s.ret(638, 349.9, 754, 484)], s.campo(s.cor(620, 440, 5), 1.6, 1.4)); s.pinta([s.ret(-114, 347, 2, 484)], s.campo(s.cor(20, 440, 5), 1.6, 1.4)); s.pinta([[(638, 376), (641, 379), (638, 382)]], s.cor(630, 372, 1))
    s.pingos([(668, 60, 13, -14), (700, 170, 14, -14), (726, 90, 12, -12), (690, 280, 13, -16)], (176, 84, 88), .8, 2.6); s.pingos([(-70, 60, 13, 24), (-92, 190, 14, 24), (-66, 270, 13, 22)], (170, 76, 72), .8, 2.6)
    poste_perto(s)
# o poste de perto: (x da beira direita, y), de cima para baixo. O Wesley sai de trás dela: lados_saidas apara os quadros dele por aqui
POSTE = dict(fuste=[(-3, -6), (-9, 408)], anel=[(-5.4, 408), (-4.4, 412), (-6.6, 421)], pe=[(-5.6, 421), (-3, 429), (-.6, 439), (-1.6, 449), (-7, 457), (-14, 460)])
def poste_perto(s):
    """Uma terceira coluna da varanda, igual às duas da porta, mais perto de quem olha: fuste, anel e pé fechados dos dois lados, luz da porta à direita. O pé desce abaixo do pé do Wesley, que passa por trás."""
    esc, luz, pe, clara, l = s.cor(60, 300, 4), s.cor(133, 250, 3), s.cor(22, 374, 3), s.cor(100, 371, 3), (30, 25, 25); r = np.random.default_rng(3); F, A, P = (POSTE[k] for k in ('fuste', 'anel', 'pe'))
    s.pinta([[(-102, 452), (-20, 452), (-8, 460), (-24, 468), (-96, 468)]], s.campo((22, 17, 19), 1, 1), 2.4)
    fuste = [*F, (-66, 408), (-52, -6)]; s.pinta([fuste], s.campo(esc, 2, 2.4), .4); s.pinta([[F[0], F[1], (-16, 408), (-9, -6)]], s.campo(luz, 2, 2), 1.4)
    for _ in range(1500):                                  # a passagem da luz é salpicada a pincel seco, como nas outras
        y = r.uniform(0, 407); b = np.interp(y, [-6, 408], [-3, -9]); u = r.exponential(5.5) + 4; x = b - u
        if x > np.interp(y, [-6, 408], [-52, -66]) + 3: c = r.uniform(.5, 1.5); s.pinta([[(x - c / 2, y - c), (x + c / 2, y - c * .7), (x + c * .4, y + c), (x - c * .5, y + c * .8)]], luz if u > 8 else esc, .3, .7)
    s.traco([(-52, -6), (-66, 408)], 2.6, l, 1, reto=True); s.traco([(F[0][0] - .9, -6), (F[1][0] - .9, 408)], 1.8, l, 1, reto=True)
    corpo = [*curva(P), (-70, 460), *curva([(-78, 457), (-84.4, 449), (-85, 439), (-80, 429), (-74, 421)])]; s.pinta([corpo], s.campo(pe, 2, 2), .4); s.pinta([[*curva(P), (-26, 460), (-24, 421)]], s.campo(clara, 2.4, 2), .5)
    s.traco([*P], 1.9, l, 1); s.traco([(-14, 460), (-42, 461), (-70, 460), (-78, 457), (-84.4, 449), (-85, 439), (-80, 429), (-74, 421)], 2.2, l, 1)
    anel = [*A, (-75, 421), (-76.6, 412), (-73, 408)]; s.pinta([anel], s.campo(pe * .84, 2, 2), .4); s.pinta([[*A, (-24, 421), (-23, 408)]], s.campo(clara * .66, 2, 2), .5); s.traco([*anel, anel[0]], 1.8, l, 1, reto=True)
def bosque(s, lado, verde, oliva, galho):
    """Outro Sc.26: o que se vê por trás da árvore da beira: céu, mata clara, morro, moita, chão, estrada e copa."""
    e, sg = (0, -1) if lado == 'e' else (640, 1); X = lambda u: e + sg * u; P = lambda L: [(X(u), y) for u, y in L]; ceu, mata, morro, moita, chao, copa = (s.cor(*q) for q in ((130, 150, 2) if lado == 'e' else (634, 205, 3), (120, 215, 1), (130, 260, 5), (120, 345, 2), (20, 395, 4) if lado == 'e' else (634, 400, 3), (4, 45, 3) if lado == 'e' else (636, 60, 3)))
    s.pinta([P([(-2, -5), (114, -5), (114, 484), (-2, 484)])], s.campo(ceu, 4, 3), 0); g = verde; s.pinta([curva(P([(-3, g + 4), (10, g - 6), (24, g - 16), (38, g - 12), (43, g + 6), (53, g + 5), (62, g - 18), (80, g - 30), (97, g - 21), (104, g + 2), (114, g + 6)])).tolist() + P([(114, 330), (-3, 330)])], s.campo(mata, 3, 2), 1.2)
    for u, y in ((22, g + 14), (79, g + 2)): s.traco(P([(u, y - 12), (u + 1, y + 10)]), 2, (190, 200, 190), .6, .8, .6); s.traco(P([(u + 9, y - 8), (u + 1, y + 3)]), 1.6, (190, 200, 190), .4, .8, .6)
    s.pinta([P([(-3, oliva), (60, oliva - 9), (114, oliva - 13), (114, 400), (-3, 400)])], s.campo(morro, 5, 3), .6)
    r = np.random.default_rng(7 if lado == 'e' else 9); L = []; u = -3.
    while u < 114: h = 326 - 16 * np.sin(u / 17.) ** 2 - r.uniform(0, 9); L += [(u, h + 12), (u + 3.2, h), (u + 5.4, h + 9)]; u += r.uniform(6, 9)
    s.pinta([P(L + [(114, 390), (-3, 390)])], s.campo(moita, 5, 2), .5); s.pinta([P([(-3, 354.4 if lado == 'e' else 386), (114, 355 if lado == 'e' else 374), (114, 484), (-3, 484)])], s.campo(chao, 3, 2), .5); y0 = 428 if lado == 'e' else 447; est = s.tecido(lado, 430, 480, alc=90, P=20, O=7, tom=False, semente=3, sem=[[(-5, 380), (90, 400), (-5, 436)], [(645, 380), (545, 400), (645, 456)]]); s.pinta([P([(-3, y0 - (1 if lado == 'e' else 2.6)), (114, y0 + (54 if lado == 'e' else 62)), (114, 500), (-3, 500)])], est, .5)
    if lado == 'd': s.pinta([P([(-3, -5), (40, -5), (36, 98), (20, 118), (-3, 136)])], s.campo(copa, 3, 1.4), .5)   # a copa desce até o galho, como no palco
    s.pinta([P(galho)], s.campo((104, 108, 136), 4, 4), .5); n = len(galho) // 2; roxo = (72, 76, 104)
    for a in (galho[:n], galho[n:]): s.traco(P(a), 3.4, roxo, .8, .45, .95)
    L = []; u = -3.
    while u < 114: h = (100 if lado == 'e' else 104) + 13 * np.sin(u / 21. + 1) + r.uniform(0, 8); L += [(u, h - 12), (u + 2.6, h), (u + 6, h - 9)]; u += r.uniform(7, 10)
    s.pinta([P([(-3, -5)] + L + [(114, -5)])], s.campo(copa, 3, 1.4), .5)
    if lado == 'e': s.pinta([P([(-3, 74), (.6, 78), (2, 90), (3.4, 85), (4.6, 97), (6.4, 93), (8, 112), (-3, 116)])], s.campo((106, 112, 142), 4, 4), .5)   # a beira de lá do tronco, por dentro da copa

def nuvem_a(s):
    """Intro A, esquerda: a nuvem parda de rebordo branco que a borda corta. É a do próprio miolo, entre a borda e o tronco, virada para fora e entortada: as bordas dela sobem, descem e se abrem, então não vira nem espelho nem faixa."""
    r = np.random.default_rng(12); onda = lambda a, b, f: (lambda n: f * n / n.std())(ndi.gaussian_filter(r.standard_normal((ALT, W)), (a, b))); D1, D2, D3 = onda(16, 24, 5.), onda(22, 22, 6.), onda(9, 13, 1.6)
    def de(x, y, n1, n2, n3):
        u = np.maximum(-x, 0); solta = np.clip(u / 26, 0, 1); X = 1.2 + u * .92 - np.maximum(u - 34, 0) * .5 + solta * n2; Y = y + solta * (n1 + n3) + 13 * np.sin(np.minimum(u, 90) / 27.) * solta - .16 * np.maximum(u - 60, 0)
        X = np.clip(np.abs(X), .5, np.interp(Y, [100, 130, 150, 180, 230], [78, 76, 66, 48, 14])); Y = np.where(Y > 184, 184 - (Y - 184) * .6, Y); topo = np.interp(X, [0, 20, 46, 60, 90], [60, 70, 86, 82, 98]); return np.where(Y < topo, topo + (topo - Y) * .3, Y), X
    X, Y = np.meshgrid(np.arange(W) + .5 - LADO, np.arange(ALT) + .5); q = lambda a, y, x: np.stack([ndi.map_coordinates(a[..., k], [y, x], order=1, mode='nearest') for k in range(3)], -1); v, h = de(X, Y, D1, D2, D3); mole = lambda a, k: np.stack([ndi.gaussian_filter(a[..., c], k) for c in range(3)], -1); grao = s.campo((100, 100, 100), 3., 1.) / 100; o = q(mole(s.F, 1.1), v - .5, h - .5)      # o grão entortado vira água: sai, e entra grão limpo
    if not hasattr(s, 'G'): return o * grao
    from lados_fino import Tinta, XS, YS, K
    X, Y = np.meshgrid(XS, YS); N = [ndi.map_coordinates(n, [Y - .5, X + LADO - .5], order=1, mode='nearest') for n in (D1, D2, D3)]; v, h = de(X, Y, *N); return Tinta(o, q(mole(s.G, 1.1 * K), v * K - .5, h * K - .5)) * grao
def intro_sc_a(s):
    f = np.array(s.a); L = [linha((-107, 18), (0, 32)), linha((-107, 30), (0, 54)), cte(136), linha((-107, 396), (0, 262)), linha((-107, 396.8), (0, 405))]; s.pinta([s.ret(-114, -5, 2, 484)], s.fluxo('e', L, alc=26, perto=9, P=14, O=5, semente=1, sem=[[(-5, 150), (60, 150), (60, 400), (-5, 400)]]), 0)
    from lados_mato import ceu_corrido, cola
    claro = s.cor(6, 184, 3); alto = s.cor(6, 14, 4); s.pinta([[(-114, -5), (2, -5), (2, 30), (-114, 16)]], ceu_corrido(s, 'e', (1, 12), .05, 1.5, 1, [(14, alto), (480, alto)]), 1)
    s.pinta([[(-114, 33), (2, 56), (2, 275), (-114, 275)]], nuvem_a(s), 1.2)
    s.pinta([s.faixa('e', lambda x: np.maximum(linha((-107, 396), (0, 262))(x), 0), linha((-107, 396.8), (0, 405)))], s.tecido('e', 262, 405, alc=60, P=24, O=8, tom=False, semente=2, sem=[[(-5, -5), (60, -5), (60, 180), (-5, 285)]]), .5); s.pinta([s.faixa('e', linha((-107, 398), (0, 406)), 484)], s.tecido('e', 410, 480, alc=60, liso=8, grao=3., perto=30, sem=[[(-5, 400), (60, 400), (60, 432)]]))
    s.pinta([s.faixa('e', lambda x: 202 + 9 * np.sin(np.asarray(x) / 9. - .52), lambda x: np.maximum(linha((-107, 396), (0, 262))(x), 206))], s.campo(s.cor(6, 225, 3), 3, 2), .5); beira = linha((-107, 396), (0, 262)); s.pinta([s.faixa('e', beira, desl(beira, 26))], s.campo((20, 18, 14), 2, 2), .6)
    s.pinta([s.ret(638, -5, 754, 484)], s.fluxo('d', [cte(318), linha((640, 377), (747, 430)), cte(480)], alc=50, perto=12, semente=3, sem=[[(478, 100), (642, 100), (642, 290), (478, 290)]])); mato = s.cor(636, 300, 2)
    s.pinta([s.ret(638, -5, 754, 262)], ceu_corrido(s, 'd', (628, 639), .08, 7, 4, [(96, s.cor(632, 92, 4)), (150, (196, 208, 214)), (200, (236, 238, 236)), (480, (236, 238, 236))]), 0); s.pinta([[(638, 246), (672, 238), (690, 226), (704, 222), (716, 230), (727, 236), (738, 224), (754, 220), (754, 318), (638, 318)]], s.campo(mato, 3, 2), .5); tronco(s, 'd', 62, semente=5, risco=(44, 74, 64))
def intro_sc_b(s):
    """À esquerda as nuvens seguem na inclinação delas; refletidas, a faixa escura virava um V. A dobra fica só nos primeiros pontos, para a beira casar."""
    espelho(s, 'd'); espelho(s, 'e'); e = s.a.copy(); s.a = s.fluxo('e', [linha((-107, 90), (0, 75)), linha((-107, 172), (0, 150)), linha((-107, 252), (0, 221)), linha((-107, 326), (0, 330)), linha((-107, 446), (0, 432))], alc=70, semente=3, suave=2)
    v = LADO - np.arange(LADO) - .5; w = np.exp(-(v / 9) ** 2)[None, :, None]; s.a[:, :LADO] = s.a[:, :LADO] * (1 - w) + e[:, :LADO] * w; s.a[:, LADO:] = e[:, LADO:]
def cerca(s):
    """Intro C, esquerda: o Wesley entra de trás da árvore."""
    from lados_mato import enxerta, pinheiro
    s.pinta([s.ret(-114, -5, 2, 270)], enxerta(s, 'e', 420, 4, some=40), 0); s.pinta([s.ret(-114, 128, 2, 270)], enxerta(s, 'e', 352, 0, some=40, estica=3.6), 7)
    for x, y0, l in ((-104, 206, 20), (-89, 152, 27), (-74, 226, 17), (-60, 188, 22), (-47, 214, 18)): pinheiro(s, x, y0, 268, l, s.campo((22, 21, 24), 2, 1.4), (66, 70, 58), .3, 1)
    s.pinta([[(-114, 256), (-90, 252), (-66, 255), (-40, 251), (2, 254), (2, 270), (-114, 270)]], s.campo((24, 24, 28), 2, 1.4), .4); ferro = (26, 18, 10); L = [cte(262), linha((-107, 410), (0, 384))]
    s.pinta([s.ret(-114, 262, 2, 484)], s.fluxo('e', [L[1], cte(480)], alc=26, perto=9, semente=1), .5); s.pinta([s.faixa('e', *L)], s.tecido('e', *L, alc=40, liso=8, grao=4., perto=30, alto=4, sem=[[(1, 270), (9, 270), (9, 365), (1, 365)], [(14, 270), (24, 270), (24, 365), (14, 365)], [(28, 270), (42, 270), (42, 384), (24, 384)], [(-5, 296), (160, 296), (160, 303), (-5, 303)], [(-5, 340), (160, 340), (160, 347), (-5, 347)]]), .5)

    for x in (-56, -72, -88, -104): s.traco([(x, 284), (x - 2, 362)], 2.2, ferro, 1, reto=True); s.pinta([[(x - 4, 290), (x, 277), (x + 4, 290)]], ferro)
    for y in (300, 344): s.traco([(-40, y), (-114, y + 2)], 2.2, ferro, 1, reto=True)
    tronco(s, 'e', 34, semente=9, risco=(58, 70, 34))
def respinga(s, lado, y0, y1, semente, n=15, cor=(20, 23, 21)):
    """Os respingos pretos da parede vermelha, em borrifadas: muitos ciscos e uns poucos pingos maiores. Tecidos em retalho, repetiam-se em fila."""
    r = np.random.default_rng(semente); X = lambda u: -u if lado == 'e' else 640 + u
    def pingo(u, y, d):
        if not (0 < u < 112 and y0 + 3 < y < y1 - 2 - d): return
        k = 8; g = np.arange(k) / k * 2 * np.pi; q = d / 2 * r.uniform(.72, 1.2, k); s.pinta([np.stack([X(u) + q * np.cos(g) * r.uniform(.85, 1.15), y + q * np.sin(g)], 1)], cor, .3, .95)
    for j in range(n):
        u, y, ang = 6 + 104 * ((j * .618) % 1), y0 + (y1 - y0) * (j + r.uniform(.2, .8)) / n, r.uniform(0, np.pi); c, z = np.cos(ang), np.sin(ang)
        for _ in range(r.integers(9, 20)): v, w = r.normal(0, 17), r.normal(0, 6); pingo(u + v * c - w * z, y + v * z + w * c, float(np.clip(r.lognormal(.38, .55), .7, 4.6)))
    for _ in range(70): pingo(r.uniform(0, 110), r.uniform(y0, y1), r.uniform(.6, 1.2))
def intro_sc_i(s):
    a = linha((-107, 384), (0, 386.6)); s.pinta([s.ret(-114, -5, 2, 484)], s.tecido('e', 0, a, sem=[[(50, 40), (160, 40), (160, 400), (44, 400)]], alc=90, P=22, O=9, liso=11, limpa=26, grao=1.5, semente=1, perto=34, mancha=3.8), 0); respinga(s, 'e', 0, 380, 13); s.pinta([s.faixa('e', a, 484)], s.campo(s.cor(20, 430, 5), 1.8, 1.4))
    a = linha((640, 456), (747, 462)); s.pinta([s.ret(638, -5, 754, 484)], s.tecido('d', 0, a, sem=[[(545, 166), (642, 60), (642, 400), (610, 340)], [(478, 170), (500, 170), (614, 460), (478, 460)]], alc=158, P=22, O=8, alcance_y=70, resto=1, semente=2, tom=False), 0); s.pinta([s.faixa('d', a, 484)], s.campo(s.cor(560, 474, 2), 1.8, 1.4))
    lados_abertura.poster(s)
def intro_sc_k(s):
    s.pinta([s.ret(-114, -5, 2, 484)], s.fluxo('e', [linha((-107, 334), (-16, 229), (0, 210)), linha((-75, 480), (0, 366)), cte(900)], alc=30, perto=12, P=14, O=5, semente=1), 0); s.pinta([s.faixa('e', -5, linha((-107, 334), (-16, 229), (0, 210)))], s.tecido('e', 0, 206, alc=70, liso=9, grao=3., perto=30, alto=14, sem=[[(100, -5), (160, -5), (160, 220), (-5, 220), (-5, 196), (60, 120)]]), 1.2); s.pinta([s.faixa('e', linha((-107, 334), (-16, 229), (0, 210)), linha((-75, 480), (0, 366)))], s.tecido('e', linha((-107, 334), (-16, 229), (0, 210)), linha((-75, 480), (0, 366)), modo='segue', H=195, alc=90, P=24, O=8, tom=False, semente=2, sem=[[(80, -5), (160, -5), (160, 150), (100, 210)]]), .5)
    lados_abertura.painel_k(s); lados_abertura.mostradores(s)
def intro_lab_wide(s): lados_abertura.laboratorio(s)
def intro_sc_m(s): s.pinta([s.ret(-114, -5, 2, 484)], s.fluxo('e', [linha((-107, 172), (0, 196))], alc=80, semente=1)); s.pinta([s.ret(638, -5, 754, 484)], s.fluxo('d', [linha((640, 349), (747, 372))], alc=60, semente=2))
def bedroom_2_closeup(s):
    """O redemoinho segue com um trecho inteiro dele, de cabeça para baixo; o espelho é curto e só fecha a mancha que a borda corta (largo, virava borboleta)."""
    X, Y = np.meshgrid(np.arange(W) + .5 - LADO, np.arange(ALT) + .5); q = lambda x, y: np.stack([ndi.map_coordinates(s.F[..., k], [y - .5, x - .5], order=1, mode='nearest') for k in range(3)], -1)
    Z = q(np.where(X < 0, 96 - X, 798 - X), 480 - Y); v = np.where(X < 0, -X, X - 640); w = np.exp(-(np.maximum(v, 0) / 7) ** 2)[..., None]; s.a[:, s.fora] = (Z * (1 - w) + q(np.where(X < 0, -X, 1280 - X), Y) * w)[:, s.fora]
def lab_closet_closeup(s): 
    from lados_mato import raios, cola, lado_todo
    s.F[:, 637:] = s.F[:, 636:637]
    for l in 'ed': s.pinta([lado_todo(s, l)], raios(s, l, 320, 215), 0); cola(s, l, some=20, alto=4, n=3)
def game_room_closeup(s):
    s.pinta([s.ret(-114, -5, 2, 484)], s.tecido('e', 0, 480, alc=70, P=30, O=10, alcance_y=16, tom=False, semente=1), 0); s.pinta([s.ret(638, -5, 754, 484)], s.tecido('d', 0, 480, alc=130, P=30, O=10, alcance_y=80, tom=False, semente=2, sem=[[(478, 30), (596, 30), (596, 420), (478, 420)], [(520, -5), (575, -5), (575, 60), (520, 60)], [(580, 215), (620, 215), (620, 275), (580, 275)]]), 0); s.pingos([(684, 120, 24, 2), (716, 330, 22, 2)], (92, 104, 128), .6, 4)
def library_closeup(s):
    from lados_mato import cola
    for l in 'ed': s.pinta([s.ret(-114, -5, 2, 484) if l == 'e' else s.ret(638, -5, 754, 484)], s.fluxo(l, [cte(0), cte(480)], alc=24, perto=8, semente=1, suave=2), 0)
    escurece(s, 0, 100); cola(s, 'e', some=44, alto=5, n=4); cola(s, 'd', some=44, alto=5, n=4)
def kitchen_closeup(s):
    s.pinta([s.ret(-114, -5, 2, 484)], s.fluxo('e', [linha((-107, -52), (0, 10)), linha((-107, 9), (0, 77.5)), linha((-107, 184), (0, 166)), cte(480)], alc=30, perto=12, semente=1), 0); s.pinta([s.faixa('e', linha((-107, 184), (0, 166)), 484)], s.tecido('e', 166, 480, alc=70, liso=9, grao=1., perto=30, sem=[[(-5, -5), (110, 145), (-5, 172)]]), 3)
    s.pinta([s.ret(638, -5, 754, 484)], s.fluxo('d', [linha((640, 95), (747, 109)), linha((640, 131), (747, 147)), cte(480)], alc=40, semente=2), 0)
def laundry_room_closeup(s):
    s.pinta([s.ret(-114, -5, 2, 484)], s.tecido('e', 0, 480, alc=158, P=30, O=10, alcance_y=60, resto=.5, semente=1), 0); s.pinta([s.ret(638, -5, 754, 484)], s.tecido('d', 0, 480, alc=70, P=30, O=12, alcance_y=20, tom=False, semente=2), 0)
def outro_sc_26(s):
    bosque(s, 'e', 204, 224, [(-3, 74), (10, 66), (24, 56), (30, 74), (14, 108), (-3, 139)]); bosque(s, 'd', 244, 267, [(-3, 134.6), (24, 113.5), (52, 84), (62, 86), (34, 125.5), (-3, 151.8)])
    r = np.random.default_rng(26)                          # o salpicado laranja do galho de 1996 vai rareando para a ponta
    for _ in range(420):
        u = 46 * r.random() ** 1.7; t = r.random(); a, b = np.interp(u, [-3, 24, 52], [134.6, 113.5, 84]) + 3.4, np.interp(u, [-3, 34, 62], [151.8, 125.5, 86]) - 3; y = a + (b - a) * t ** .8; c = r.uniform(.6, 1.9) * (1 - u / 70); d = r.uniform(.4, .8)
        s.pinta([[(640 + u, y), (640 + u + c, y - c * .6 - d / 2), (640 + u + c * .9, y - c * .5 + d), (640 + u - .1, y + d)]], (196, 122, 74), .25, .8)
def final(s): s.pinta([s.ret(-114, -5, 2, 484)], s.cor(5, 240, 3), 0); s.pinta([s.ret(638, -5, 754, 484)], s.cor(635, 240, 3), 0)
def inventory(s):
    for l in 'ed': s.pinta([s.ret(-114, -5, 2, 484) if l == 'e' else s.ret(638, -5, 754, 484)], s.tecido(l, 0, 480, alc=46, liso=9, limpa=12, P=16, alcance_y=60, semente=1), 0)
MONT = None
CENAS = {k.replace('_', '-'): v for k, v in list(globals().items()) if callable(v) and k.split('_')[0] in ('intro', 'outro', 'final', 'credits', 'inventory') or k.endswith('_closeup')}
CENAS['intro-sc-w'] = intro_sc_i
