"""Cenas de céu, mato e pedra da abertura e do final: nada é refletido na borda. O céu vem de outro trecho do mesmo céu; árvore, moita e pedra são outras, com tamanho e desenho próprios."""
import numpy as np
from lados_base import *

def enxerta(s, lado, x0, dy=0, vira=False, some=60., alto=8, n=6, estica=1.):
    """Imagem 480×854 com outro trecho do cenário, a partir da coluna x0, e o degrau contra a borda solto em `some` pontos. Para céu e fundo sem objeto."""
    o = s.a.copy(); u = np.arange(LADO) + .5; X = x0 + (u if (lado == 'd') != vira else -u) / estica; Y = np.arange(ALT)[:, None] + .5 - dy
    Z = np.stack([ndi.map_coordinates(s.F[..., k], [np.broadcast_to(Y - .5, (ALT, LADO)), np.broadcast_to(X - .5, (ALT, LADO))], order=1, mode='nearest') for k in range(3)], -1)
    b = s.F[:, 640 - n:].mean(1) if lado == 'd' else s.F[:, :n].mean(1); d = b - Z[:, :n].mean(1); g = ndi.gaussian_filter1d(d, alto / 2, axis=0, mode='nearest'); Z = np.clip(Z + g[:, None] * np.exp(-(u / some) ** 1.6)[None, :, None] + (d - g)[:, None] * np.exp(-(u / (some * .4)) ** 1.6)[None, :, None], 0, 255)  # o fino solta antes do largo
    if lado == 'd': o[:, LADO + 640:] = Z
    else: o[:, :LADO] = Z[:, ::-1]
    return s.enxerta(o, lado, x0, dy, vira, some, alto, n, estica) if hasattr(s, 'enxerta') else o
def cola(s, lado, y0=0, y1=ALT, some=14., alto=1.5, n=2, teto=60, some_y=0):
    """O último passo: a coluna de fora encosta na de dentro, altura por altura, e a diferença some em `some` pontos."""
    if hasattr(s, 'cola'): s.cola(lado, y0, y1, some, alto, n, teto, some_y)
    a = s.a.astype(float); B = LADO if lado == 'e' else LADO + 640; d, f = (slice(B, B + n), slice(B - n, B)) if lado == 'e' else (slice(B - n, B), slice(B, B + n)); k = np.clip(ndi.gaussian_filter1d(a[y0:y1, d].mean(1) - a[y0:y1, f].mean(1), alto, axis=0, mode='nearest'), -teto, teto)
    if some_y: k = k * np.clip((y1 - np.arange(y0, y1)) / some_y, 0, 1)[:, None]  # solta aos poucos embaixo, sem corte reto
    u = np.arange(LADO)[::-1] if lado == 'e' else np.arange(LADO); F = slice(0, LADO) if lado == 'e' else slice(B, W); s.a[y0:y1, F] = np.clip(a[y0:y1, F] + k[:, None] * np.exp(-(u / some) ** 1.6)[None, :, None], 0, 255)
def melhor(s, lado, ate, dys=(0,), n=6):
    """O trecho do próprio cenário que melhor casa com a borda: (coluna, vira, dy), sem mancha partida na emenda. `ate` = colunas de onde pode sair."""
    F = ndi.gaussian_filter(s.F.astype(float), (2, 2, 0)); b = F[:, -n:].mean(1) if lado == 'd' else F[:, :n].mean(1); C = []
    for x0 in range(*ate, 3):
        for vira in (False, True):
            q = (lado == 'd') != vira; k = x0 if q else x0 - n
            if not (0 <= k and k + n <= 640 and (x0 + LADO <= ate[1] if q else x0 - LADO >= ate[0])): continue
            for dy in dys: z = np.roll(F[:, k:k + n].mean(1), dy, 0); d = ndi.gaussian_filter1d(np.abs(z - b).mean(-1), 3); C.append((d.mean() + .35 * d.max(), x0, vira, dy))
    return min(C)[1:]
def raios(s, lado, cx, cy, para=.35):
    """Fundo que estoura de um ponto: cada raio passa da borda na direção dele, sem espelho."""
    o = s.a.copy(); x = np.arange(W) + .5 - LADO; m = x < 0 if lado == 'e' else x > 640; X = x[m]; v = -X if lado == 'e' else X - 640; b = 3. if lado == 'e' else 637.; al = b + (1 if lado == 'e' else -1) * para * v; k = (al - cx) / (X - cx); Y = cy + (np.arange(ALT)[:, None] + .5 - cy) * k[None]
    o[:, m] = np.stack([ndi.map_coordinates(s.F[..., c], [Y - .5, np.broadcast_to(al - .5, Y.shape)], order=1, mode='nearest') for c in range(3)], -1); return o
def ceu_corrido(s, lado, cols, nuvem=.05, fino=1.2, semente=1, pontos=None, acima=0):
    """O céu da borda, altura por altura, corrido para fora com nuvem leve por cima: sem remendo de pedaço. `pontos` = [(y, cor)] troca a cor onde a borda não é céu."""
    r = np.random.default_rng(semente); c = np.median(s.F[:, slice(*cols)], 1)
    if pontos: y0 = pontos[0][0]; Y = np.arange(y0, ALT); c[y0:] = np.stack([np.interp(Y, [y for y, _ in pontos], [q[k] for _, q in pontos]) for k in range(3)], -1)
    c[:acima] = c[acima:acima + 4].mean(0); c = ndi.gaussian_filter1d(c, fino, axis=0, mode='nearest'); n = ndi.gaussian_filter(r.standard_normal((ALT, W)), (5, 26)); n /= n.std(); x = np.arange(W) + .5 - LADO; u = np.clip(-x if lado == 'e' else x - 640, 0, None); return np.clip(c[:, None] * (1 + nuvem * n * np.clip(u / 30, 0, 1)[None])[..., None] * s.campo((100, 100, 100), 3, 2) / 100, 0, 255)
def coluna(s, lado, y0, y1, some=20., alto=1.2):
    """Como a cola, mas só pela coluna da borda no disco: para uma nesga de céu que a árvore já tapa dois pontos adiante."""
    c = ndi.gaussian_filter1d((s.F[:, 0] if lado == 'e' else s.F[:, 639])[y0:y1], alto, axis=0, mode='nearest')
    for k, t in ((1, s.a[:, :LADO][:, ::-1] if lado == 'e' else s.a[:, LADO + 640:]), (4, s._tira(lado) if hasattr(s, 'g') else None)):
        if t is None: continue
        y = slice(y0 * k, y1 * k); d = np.repeat(c, k, 0) - ndi.gaussian_filter1d(t[y, :3 * k].mean(1), alto * k, axis=0, mode='nearest'); n = np.arange(y0 * k, y1 * k) / k; q = np.clip((n - y0) / 14, 0, 1) * np.clip((y1 - n) / 14, 0, 1)
        t[y] = np.clip(t[y] + (d * q[:, None])[:, None] * np.exp(-(np.arange(t.shape[1]) / k / some) ** 1.6)[None, :, None], 0, 255)
def lado_todo(s, lado): return s.ret(-114, -5, 2, 484) if lado == 'e' else s.ret(638, -5, 754, 484)
def degrade(s, pts, topo=0., grao=3., mancha=3.):
    """Tinta que muda com a altura abaixo de uma linha: pts = [(profundidade, cor)]."""
    x = np.arange(W) + .5 - LADO; d = np.arange(ALT)[:, None] + .5 - fun(topo)(x)[None]; k = [p for p, _ in pts]; c = np.stack([np.interp(d, k, [q[j] for _, q in pts]) for j in range(3)], -1); l = s.campo((100, 100, 100), grao, mancha) / 100; return c * l
def pinheiro(s, x, y0, y1, l, cor, nervo=None, macio=.35, torto=0.):
    s.pinta([[(x + torto, y0), (x + l * .18, y0 + (y1 - y0) * .28), (x + l * .5, y1), (x - l * .5, y1), (x - l * .2, y0 + (y1 - y0) * .3)]], cor, macio)
    if nervo is not None: s.traco([(x + torto * .6, y0 + (y1 - y0) * .22), (x, y1 - 1)], max(l * .07, 1.2), nervo, .7, max(macio * .6, .3), .8, reto=True)
def folhas(s, x, y, L, cor, macio=.35, forca=1.):
    """Moita de lanças: cada folha sai de (x, y). L = [(graus a partir do alto, comprimento, largura, curva)]."""
    for g, c, l, k in L:
        a = np.deg2rad(g); d = np.array([np.sin(a), -np.cos(a)]); n = np.array([-d[1], d[0]]); b = np.array([x, y]); P = b + d * c; q = curva([b - n * l / 2, b + d * c * .5 - n * l * .42 + n * k * .5, P + n * k]); r = curva([P + n * k, b + d * c * .5 + n * l * .42 + n * k * .5, b + n * l / 2]); s.pinta([np.vstack([q, r])], cor, macio, forca)
def gotas(s, L, cor, larg=5., macio=1.5, forca=.8):
    for x, y, c in L: s.pinta([[(x, y - c / 2), (x + larg / 2, y - c * .1), (x + larg * .4, y + c * .2), (x, y + c / 2), (x - larg * .4, y + c * .2), (x - larg / 2, y - c * .1)]], s.campo(cor, 1, 1), macio, forca)
def pedra(s, pts, cor, macio=.8, mancha=3.): s.pinta([curva(list(pts) + [pts[0]])], s.campo(cor, .8, mancha * .5), macio)

def intro_sc_c(s):
    import lados_cenas; lados_cenas.cerca(s)
    s.pinta([lado_todo(s, 'd')], s.fluxo('d', [cte(480)], alc=12, perto=6, P=8, O=3, suave=1.5), 0); s.pinta([s.ret(638, -5, 754, 172)], enxerta(s, 'd', 392, -6, some=46), 0); s.pinta([s.ret(655, -5, 754, 190)], enxerta(s, 'd', 392, -6, some=46), 9)
    s.pinta([s.ret(638, 236, 754, 330)], degrade(s, [(236, s.cor(612, 236, 1)), (246, s.cor(612, 246, 1)), (252, s.cor(610, 252, 1)), (258, s.cor(609, 258, 1)), (300, s.cor(610, 262, 1))], 0, 3, 2), 2)
    cola(s, 'd', 236, 262, some=9)
    # morro: a crista clara sobe mais um pouco e desce
    top = lambda x: np.interp(x, [600, 640, 662, 690, 720, 754], [298, 293.4, 291.6, 292.4, 296, 302]); pr, ner = (15, 13, 8), (62, 66, 52)
    fundo = lambda: s.campo(pr, 1.6, 1.4)
    for x, y0, y1, l in ((647, 262, 298, 15), (663, 246, 298, 20), (677, 270, 298, 15), (689, 233, 300, 21), (703, 262, 302, 16), (714, 274, 303, 14), (728, 240, 304, 23), (743, 258, 306, 19)): pinheiro(s, x, y0, y1 + 2, l, fundo(), ner, .3)
    s.pinta([[(638, 284), (656, 288), (700, 286), (754, 291), (754, 310), (638, 304)]], fundo(), .4)
    s.pinta([s.faixa('d', top, 484)], degrade(s, [(0, (92, 92, 20)), (9, (90, 88, 20)), (20, (74, 68, 20)), (40, (66, 57, 20)), (62, (60, 44, 17)), (90, (58, 39, 16)), (190, (52, 34, 14))], top, 4, 2), .5)
    s.pingos([(652, 323, 9, 88), (671, 311, 8, 92), (690, 326, 10, 86), (713, 317, 8, 95), (735, 331, 10, 88), (660, 343, 9, 90), (728, 356, 9, 87)], (150, 104, 26), .75, 2.2)
    mato = lambda: s.campo((42, 34, 24), 2, 2)
    folhas(s, 636, 402, [(3, 76, 17, 1), (22, 66, 9, 6), (40, 50, 8, 5)], mato()); folhas(s, 706, 420, [(-42, 58, 8, -5), (-24, 84, 9, -4), (-9, 70, 8, 2), (6, 102, 9, 3), (19, 76, 8, 5), (33, 90, 9, 8), (52, 62, 8, 7), (68, 50, 7, 6)], mato())
    # a moita escura cai para a direita, com as pontas para fora
    esc = s.campo((18, 19, 9), 1.8, 1.4); s.pinta([curva([(636, 396), (650, 397), (668, 404), (684, 416), (697, 432), (706, 452), (712, 486)]).tolist() + [(636, 486)]], esc, .4)
    folhas(s, 672, 440, [(-28, 56, 15, -7), (-8, 50, 15, 5), (14, 58, 15, 9), (33, 56, 15, 10), (50, 60, 15, 9), (66, 56, 14, 9), (82, 64, 14, 8), (99, 56, 13, 7), (114, 60, 13, 5)], esc); folhas(s, 690, 474, [(38, 48, 13, 8), (58, 46, 13, 7), (78, 52, 13, 6), (94, 44, 11, 3)], esc)
    cola(s, 'd', 0, 236, some=9); cola(s, 'd', 293, 322, some=9); cola(s, 'd', 408, 480, some=9)
def intro_sc_f(s):
    s.pinta([lado_todo(s, 'e')], enxerta(s, 'e', 300, 14, some=70, alto=16), 0); s.pinta([lado_todo(s, 'd')], enxerta(s, 'd', 330, 0, some=70, alto=16), 0); c = (20, 17, 13); o = (38, 38, 24)
    def choupo(x, y, l, m=3.4):                              # como o do miolo: ponta fina, ombro à meia altura, mais largo embaixo
        s.pinta([curva([(x, y), (x + l * .2, y + 34), (x + l * .27, y + 112), (x + l * .42, y + 126), (x + l * .42, y + 182), (x + l * .56, y + 236), (x + l * .4, y + 330), (x + l * .3, 500)]).tolist() + curva([(x - l * .28, 500), (x - l * .46, y + 318), (x - l * .52, y + 226), (x - l * .38, y + 172), (x - l * .4, y + 140), (x - l * .22, y + 118), (x - l * .18, y + 40), (x, y)]).tolist()], c, m); s.traco([(x - 2, y + 140), (x - 1, 500)], l * .1, o, .6, m, .8)
    choupo(-88, 148, 88); choupo(-36, 262, 46); s.pinta([[(-114, 440), (-70, 430), (-44, 446), (-20, 468), (-14, 486), (-114, 486)]], c, 4)
    for x, y, l in ((639.6, 443, 42), (668, 392, 34), (690, 452, 26), (727, 366, 42), (752, 430, 34)): s.pinta([curva([(x, y), (x + l * .16, y + 26), (x + l * .34, 500)]).tolist() + curva([(x - l * .34, 500), (x - l * .16, y + 26), (x, y)]).tolist()], (22, 21, 13), 3)
    cola(s, 'd', 0, 480, some=9); cola(s, 'e', 0, 480, some=9)
def outro_sc_23(s):
    # esquerda: o escuro segue; chão com outras pedras
    s.pinta([lado_todo(s, 'e')], s.campo(s.cor(6, 150, 6), 1.2, .3), 0); s.iguala('e', 0, 284, some=80, alto=30); s.pingos([(-20, 62, 15, -8), (-47, 120, 14, 3), (-83, 40, 16, -6), (-70, 196, 12, 5), (-30, 236, 13, -4), (-98, 150, 13, 2), (-97, 262, 11, 4), (-12, 170, 11, 0)], (74, 80, 72), .8, 1.7)
    verde, oliva, roxo, lousa, claro = (130, 146, 104), (126, 126, 88), (142, 134, 128), (104, 104, 106), (156, 164, 120)
    s.pinta([s.ret(-114, 287, 2, 484)], degrade(s, [(287, s.cor(4, 290, 1)), (296, s.cor(4, 295, 1)), (321, s.cor(12, 320, 0)), (345, s.cor(12, 345, 2)), (393, s.cor(14, 393, 2)), (451, s.cor(8, 451, 1)), (480, s.cor(8, 451, 1))], 0, .8, .8), .3); e = lambda y, r=1: s.cor(4, y, r)
    pedra(s, [(3, 306), (3, 318), (-8, 319), (-19, 316), (-18, 309), (-8, 306)], e(310)); pedra(s, [(3, 322.6), (3, 327), (-7, 327.4), (-12, 325), (-6, 322.4)], e(325, 0), .6)
    pedra(s, [(3, 350.6), (3, 384.6), (-10, 384), (-27, 374), (-33, 361), (-22, 352), (-8, 350)], e(368)); pedra(s, [(3, 400), (3, 445.6), (-18, 449), (-39, 443), (-52, 429), (-45, 412), (-26, 402)], e(420)); pedra(s, [(3, 455), (3, 487), (-46, 487), (-42, 472), (-24, 459)], e(470))
    for L, c in (([(-8, 293), (-31, 292), (-39, 295), (-28, 299), (-12, 298)], claro), ([(-48, 293), (-76, 291.6), (-90, 295), (-80, 300), (-54, 299)], roxo), ([(-96, 294), (-118, 293), (-118, 302), (-101, 301)], oliva), ([(-29, 304), (-50, 304), (-66, 309), (-62, 316), (-42, 319), (-28, 313)], oliva), ([(-76, 306), (-98, 304), (-118, 308), (-118, 321), (-94, 322), (-78, 315)], claro), ([(-18, 325), (-41, 323), (-58, 329), (-54, 341), (-33, 345), (-15, 337)], roxo), ([(-68, 328), (-92, 328), (-118, 333), (-118, 350), (-84, 348), (-66, 339)], lousa), ([(-44, 356), (-70, 352), (-98, 359), (-104, 378), (-84, 392), (-55, 386), (-42, 370)], roxo), ([(-112, 366), (-120, 364), (-120, 392), (-114, 384)], verde), ([(-64, 404), (-88, 402), (-120, 408), (-120, 452), (-96, 458), (-70, 446), (-61, 424)], verde), ([(-58, 462), (-84, 464), (-104, 474), (-106, 488), (-56, 488)], claro)): pedra(s, L, c)
    # direita: a porta fecha; a parede amarela e o chão seguem
    s.pinta([lado_todo(s, 'd')], degrade(s, [(0, s.cor(600, 60, 4)), (90, s.cor(560, 90, 4)), (285, s.cor(536, 240, 5))], 0, 1.2, .3), 0); s.iguala('d', 0, 90, some=90, alto=20)
    porta = curva([(636, 94.8), (652, 96), (668, 101), (683, 112), (694, 128), (700, 148), (704, 200), (705.6, 250), (704, 287)]); s.pinta([porta.tolist() + [(636, 287)]], degrade(s, [(100, s.cor(626, 112, 4)), (190, s.cor(626, 190, 5)), (250, s.cor(626, 250, 4)), (277, s.cor(626, 271, 2))], 0, 1.2, 1), .5); [s.traco(L, 9, np.array(s.cor(625, 190, 3)) * k, .3, 4, .5) for L, k in (([(690, 140), (676, 190), (668, 262)], .92), ([(664, 112), (654, 170), (650, 230)], 1.06), ([(698, 180), (692, 230), (690, 270)], 1.05))]; s.pinta([[(636, 277.6), (704, 277.6), (704, 287), (636, 287)]], s.campo(s.cor(600, 282, 1), 1.4, 1), .6); s.traco(porta, 3, (78, 88, 88), 1, .7)
    s.pingos([(655, 46, 15, 0), (724, 78, 16, 4), (716, 160, 11, -4), (735, 214, 15, 2), (694, 26, 12, 3), (722, 262, 10, 0)], (96, 152, 130), .75, 2.2); s.pingos([(662, 150, 12, 3), (684, 196, 11, 0), (650, 224, 13, -3), (676, 246, 9, 2)], (92, 146, 116), .7, 2.4)
    s.pinta([s.ret(638, 286, 754, 484)], degrade(s, [(286, s.cor(620, 291, 1)), (302, s.cor(632, 303, 1)), (324, s.cor(610, 324, 1)), (400, s.cor(570, 402, 2)), (480, s.cor(530, 440, 1))], 0, .8, .8), .3); d = lambda y, r=1: s.cor(636, y, r)
    pedra(s, [(637, 328.8), (650, 329), (664, 333), (661, 340), (650, 342), (637, 340.6)], d(335)); pedra(s, [(637, 358), (656, 358), (673, 367), (674, 381), (661, 393), (646, 396), (637, 393.6)], d(376)); pedra(s, [(637, 409.4), (668, 412), (693, 424), (708, 446), (712, 487), (637, 487)], d(445))
    for L, c in (([(650, 294), (672, 292), (690, 295), (676, 299), (656, 299)], claro), ([(698, 294), (724, 293), (738, 297), (720, 300), (702, 299)], roxo), ([(646, 309), (664, 305), (686, 308), (692, 315), (674, 320), (652, 318)], lousa), ([(702, 306), (730, 304), (756, 308), (756, 318), (724, 320), (706, 315)], oliva), ([(680, 329), (706, 326), (732, 331), (728, 341), (702, 345), (682, 339)], roxo), ([(741, 330), (758, 328), (758, 346), (742, 342)], claro), ([(688, 360), (716, 354), (758, 358), (758, 384), (720, 390), (692, 378)], verde), ([(702, 402), (726, 398), (758, 402), (758, 446), (732, 440), (710, 422)], roxo), ([(724, 456), (758, 458), (758, 488), (726, 488)], claro)): pedra(s, L, c)
    cola(s, 'e', some=10); cola(s, 'd', some=16)
def outro_sc_25(s):
    verde, oliva, roxo, lousa, claro = s.cor(560, 455, 3), s.cor(510, 395, 3), s.cor(40, 445, 3), s.cor(120, 368, 2), s.cor(30, 366, 2); az = s.cor(487, 274, 1)
    s.pinta([lado_todo(s, 'e')], degrade(s, [(0, s.cor(12, 20, 4)), (120, s.cor(12, 110, 4)), (240, s.cor(14, 240, 5)), (355, s.cor(14, 340, 4))], 0, 1., .3), 0); s.pinta([lado_todo(s, 'd')], degrade(s, [(0, s.cor(480, 40, 4)), (240, s.cor(520, 250, 4)), (355, s.cor(600, 335, 4))], 0, 1., .3), 0)
    # a sombra de 1996 desce na diagonal e segue assim até encostar no chão
    s.pinta([curva([(600, 232), (620, 248), (640, 266), (660, 285), (682, 304), (704, 326), (724, 342), (760, 362)]).tolist() + [(760, -30), (600, -30)]], s.campo(s.cor(634, 150, 4), 1., .3), 14)
    s.iguala('d', 0, 352, n=10, some=30, alto=24, teto=60); s.iguala('e', 0, 352, n=10, some=50, alto=14)
    gotas(s, [(-24, 60, 26), (-61, 118, 30), (-88, 34, 24), (-40, 226, 28), (-94, 262, 24), (-13, 300, 20)], az); gotas(s, [(668, 70, 28), (704, 130, 30), (731, 40, 24), (682, 232, 30), (727, 262, 26), (660, 330, 18)], az * .96)
    ch = lambda x: degrade(s, [(356, s.cor(x, 358, 0)), (374, s.cor(80, 376, 1)), (420, s.cor(110, 418, 2)), (480, s.cor(90, 463, 1))], 0, .8, .8); s.pinta([s.ret(-114, 356, 2, 484)], ch(75), .3); s.pinta([s.ret(638, 356, 754, 484)], ch(510), .3)
    e = lambda y: s.cor(4, y, 1); d = lambda y: s.cor(636, y, 1)
    pedra(s, [(3, 360), (3, 371), (-22, 371), (-34, 366), (-20, 360)], e(366), 1.8); pedra(s, [(3, 380), (3, 397.4), (-30, 396), (-48, 389), (-34, 381)], e(389), 1.8); pedra(s, [(3, 407.4), (3, 415.4), (-18, 415), (-29, 412), (-14, 408)], e(411), 1.4); pedra(s, [(3, 428), (3, 461.4), (-34, 460), (-68, 450), (-80, 440), (-56, 431), (-24, 427.6)], e(445), 1.8); pedra(s, [(3, 477.4), (3, 488), (-60, 488), (-30, 481)], e(479), 1.8)
    for L, c in (([(-46, 361), (-80, 359), (-118, 362), (-118, 371), (-74, 371)], lousa), ([(-60, 380), (-90, 378), (-120, 382), (-120, 396), (-84, 397), (-62, 390)], oliva), ([(-38, 405), (-72, 402), (-104, 407), (-98, 416), (-64, 419), (-40, 413)], claro), ([(-94, 428), (-120, 426), (-120, 452), (-98, 444)], oliva), ([(-74, 466), (-104, 462), (-122, 464), (-122, 484), (-88, 482)], verde)): pedra(s, L, c, 1.8)
    pedra(s, [(637, 382.4), (654, 381), (676, 387), (685, 396), (668, 407), (650, 410), (637, 407)], d(395), 1.8); pedra(s, [(637, 451), (664, 458), (682, 467), (664, 476), (637, 479)], d(465), 1.8)
    for L, c in (([(652, 361), (684, 358.6), (716, 362), (706, 370), (668, 371)], oliva), ([(728, 362), (758, 360), (758, 371), (734, 370)], roxo), ([(700, 382), (730, 378), (758, 381), (758, 396), (722, 398), (702, 392)], claro), ([(652, 421), (684, 417), (708, 422), (690, 430), (660, 430)], oliva), ([(716, 410), (744, 406), (760, 408), (760, 430), (736, 430), (718, 421)], lousa), ([(694, 446), (726, 440), (760, 444), (760, 472), (728, 474), (700, 462)], roxo), ([(676, 487), (706, 480), (742, 484), (750, 490), (676, 490)], verde)): pedra(s, L, c, 1.8)
    cola(s, 'e', 356, some=12); cola(s, 'd', 356, some=16); cola(s, 'd', 0, 356, some=34, alto=4); cola(s, 'e', 0, 356, some=34, alto=6)
def credits(s):
    """Mancha fora de foco: o clarão do meio continua a escurecer para as pontas, no passo em que já vinha; por cima, as nuvens de outro canto da mesma tinta, só o claro e o escuro delas."""
    g = lambda a, sig: np.stack([ndi.gaussian_filter(a[..., k], sig, mode='nearest') for k in range(3)], -1); u = np.arange(LADO) + .5; B = g(s.F, 3)
    for l, x0, dy, vira in (('e', 170, -30, False), ('d', 470, 40, True)):
        F = B if l == 'd' else B[:, ::-1]; e = F[:, -4:].mean(1); lento = lambda v, k: ndi.gaussian_filter1d(v, k, axis=0, mode='nearest')
        cai = lento(e, 40) - lento(F[:, -90:-60].mean(1), 40); cai = np.minimum(cai, [-3, -16, -2]) / 75 * [1, .8, 1]                  # quanto a cor cai por ponto, perto da borda
        base = lento(e, 30)[:, None] + (e - lento(e, 30))[:, None] * np.exp(-(u / 70) ** 1.5)[None, :, None] + cai[:, None] * (70 * (1 - np.exp(-u / 70)))[None, :, None]
        X = x0 + (u if (l == 'd') != vira else -u); Y = np.arange(ALT)[:, None] - dy; n = g(s.F, 4) - g(s.F, 45); n = np.stack([ndi.map_coordinates(n[..., k], [np.broadcast_to(Y, (ALT, LADO)), np.broadcast_to(X, (ALT, LADO))], order=1, mode='mirror') for k in range(3)], -1)
        z = np.clip(base + n * .8 * (1 - np.exp(-(u / 45) ** 2))[None, :, None], 0, 255); o = s.a.copy(); o[:, LADO + 640:] = z if l == 'd' else o[:, LADO + 640:]
        if l == 'e': o[:, :LADO] = z[:, ::-1]
        s.pinta([lado_todo(s, l)], o, 0)

CEU = [(176, 174, 179), (203, 201, 206), (206, 203, 208), (208, 204, 206)]       # Intro D: o céu claro à esquerda da árvore, lido na primeira coluna
def intro_sc_d(s):
    # esquerda: as mesmas faixas de nuvem, um pouco inclinadas; a árvore ganha a outra metade
    L = [linha((-107, y0 + dy), (0, y0)) for y0, dy in ((0, -3), (22, 5), (43, -4), (64, 6), (82, 9), (106, 3), (124, 10), (170, 4), (480, 0))]; s.pinta([lado_todo(s, 'e')], s.fluxo('e', L, alc=30, perto=10, P=10, O=4, suave=1.5, semente=1, sem=[[(3, 40), (12, 44), (60, 215), (60, 480), (-5, 480), (-5, 206)]]), 0)
    s.pinta([s.ret(-114, 146, 2, 400)], degrade(s, [(150, CEU[0]), (180, CEU[1]), (205, CEU[2]), (400, CEU[3])], 0, 3, 2.4), 8); cola(s, 'e', 0, 76, some=26, alto=2, n=1, some_y=14); coluna(s, 'e', 62, 191, some=22)
    noite = s.cor(8, 300, 2); s.pinta([[(3, 118), (1, 205), (-10, 300), (-17, 380), (3, 378)]], degrade(s, [(y, s.cor(5, y, 2)) for y in (240, 300, 325, 350, 368)], 0, 2, 1.4), .4)
    for x, y0, y1, l, k in ((-54, 164, 402, 42, 1.), (-93, 236, 416, 34, .92), (-27, 292, 392, 26, .96)): pinheiro(s, x, y0, y1, l, s.campo(noite * k, 2, 1.4), s.cor(35, 300, 1) * .62, .4)
    a, b = linha((-107, 413), (0, 375)), linha((-107, 434), (0, 392)); s.pinta([s.faixa('e', a, 484)], s.campo(s.cor(12, 377, 1), 2, 2), .5); s.pinta([s.faixa('e', b, 484)], degrade(s, [(0, s.cor(6, 397, 2)), (30, s.cor(8, 430, 3)), (90, s.cor(10, 470, 3))], b, 3.4, 3), .5); s.pingos([(-30, 436, 9, 12), (-34, 437, 8, -14), (-71, 458, 9, 10), (-76, 459, 8, -12), (-14, 462, 9, 8)], (86, 84, 40), .6, 1.8)
    # direita: nada entra por aqui, então não há árvore na frente: seguem o céu, a cerca viva, o caminho e o gramado
    s.pinta([lado_todo(s, 'd')], s.fluxo('d', [linha((640, 24), (747, 20)), linha((640, 66), (747, 72)), linha((640, 104), (747, 98)), cte(170), cte(480)], alc=34, perto=14, P=12, O=5, suave=1.5, semente=2, sem=[[(590, 100), (616, 292), (642, 284), (642, 480), (590, 480)]]), 0); s.pinta([s.ret(638, 200, 754, 340)], s.campo(s.cor(626, 230, 3), 1.6, .8), 6); esc = s.cor(636, 306, 2)
    pinheiro(s, 709, 148, 330, 50, s.campo(esc, 2, 1.4), (62, 92, 76), .35, 3); s.traco([(710, 262), (697, 240)], 2.4, (62, 92, 76), .3, .35, .8); s.traco([(711, 238), (722, 214)], 2.2, (62, 92, 76), .3, .35, .8); pinheiro(s, 741, 214, 338, 28, s.campo(esc * .95, 2, 1.4), None, .35)
    s.pinta([[(638, 288), (650, 287), (655, 296), (668, 299), (681, 292), (688, 301), (706, 306), (726, 300), (754, 312), (754, 360), (638, 350)]], s.campo(esc, 2, 1.4), .45)
    c0, c1 = linha((640, 319.4), (747, 344)), linha((640, 347), (690, 327), (747, 316)); s.pinta([s.faixa('d', c0, 484)], s.campo(s.cor(630, 319, 0), 1.6, 1.4), .45); s.pinta([s.faixa('d', desl(c0, 6), 484)], s.campo(s.cor(634, 335, 2), 3, 2), .5)
    g = lambda x: np.maximum(linha((640, 347), (668, 339), (747, 344))(x), c0(x) - 1); s.pinta([s.faixa('d', g, 484)], degrade(s, [(0, s.cor(634, 354, 2)), (18, s.cor(634, 372, 3)), (45, s.cor(634, 398, 4)), (80, s.cor(634, 430, 4)), (133, s.cor(634, 472, 4))], g, 4, 3), .5)
    s.pingos([(662, 372, 9, 14), (666, 373, 8, -10), (694, 392, 10, 12), (699, 393, 8, -14), (722, 370, 9, 10), (680, 432, 9, -12), (712, 446, 10, 10), (655, 452, 9, 12), (733, 420, 8, -10)], (92, 98, 40), .6, 1.9); s.pingos([(676, 402, 11, 6), (680, 404, 10, -6), (729, 402, 10, 8)], (98, 56, 46), .6, 2.4); cola(s, 'd', 0, 286, some=20, alto=2); cola(s, 'd', 318, 480, some=16, alto=2)
def tinta(s, fixo=None, de=None):
    """Intro S, U e close do Drod: a parede salpicada, fora de foco. Os salpicos são de outro trecho da mesma parede, de cabeça para baixo; o tom é o da borda, que segue escurecendo."""
    F = s.F.copy(); k = np.r_[0:72, 425:ALT]; F[k, :16] = F[k, 16:17]; B = F.max(-1);  # o ponto claro dos cantos da esquerda não vira tinta
    base = np.stack([ndi.gaussian_filter(ndi.maximum_filter(ndi.gaussian_filter(F[..., k], 2), 51, mode='nearest'), 20, mode='nearest') for k in range(3)], -1); tex = np.clip((B + 1) / (base.max(-1) + 1), 0, 1.04)
    if de is not None: tex = de
    if fixo == 'manchas': return tex
    x = np.arange(W) + .5 - LADO; guarda = s.a.copy(); s.a[:, LADO:LADO + 640] = F
    for l in 'ed':
        k = slice(0, 4) if l == 'e' else slice(-4, None); borda = np.minimum(tex[:, k].mean(1), 1); cand = [(float(np.abs(borda - tex[::v][:, c0]).mean() + 1.5 * np.abs(borda - tex[::v][:, c0]).max() / 10), c0, v) for v in (1, -1) for c0 in (range(150, 520) if l == 'e' else range(110, 420))]; _, c0, v = min(cand); c0, v = (fixo or {}).get(l, (c0, v))  # o trecho cujas manchas melhor casam com as da borda
        u = -x if l == 'e' else x - 640; m = u > 0; q = slice(2, 34) if l == 'e' else slice(-34, -2); w = (tex[:, q] > .85) + 1e-3; g = lambda a: ndi.gaussian_filter1d(a, 14, axis=0, mode='nearest'); c = g((F[:, q] * w[..., None]).sum(1)) / g(w.sum(1))[:, None]; X = np.clip(c0 + (u[m] if l == 'd' else -u[m]), 0, 639); z = tex[::v][:, X.astype(int)]; o = s.a.copy(); o[:, m] = c[:, None] * (1 - (.03 if l == 'e' else .2) * (u[m] / 107) ** 1.2)[None, :, None] * z[..., None]; z = o[:, m]; z = z if l == 'd' else z[:, ::-1]; b = F[:, :30] if l == 'e' else F[:, -30:]; nv = lambda a: ndi.gaussian_filter1d(np.percentile(a.max(-1), 70, axis=1), 24, mode='nearest') + 2; o[:, m] *= np.clip(nv(b) / nv(z[:, :30]), .5, 1.)[:, None, None]
        if de is not None: C = c.max(-1)[:, None]; o[:, m] *= (o[:, m].max(-1) / C).clip(.02, 1)[..., None] ** (2.2 * (1 - c / C))[:, None]   # luz que cai fica mais azul, não cinza
        s.pinta([lado_todo(s, l)], o, 0)
        s.a[:, m] = np.maximum(s.a[:, m], np.minimum(s.F.min((0, 1)), 14)); cola(s, l, some=40, alto=6, n=4, teto=200)
    s.a[:, LADO:LADO + 640] = guarda[:, LADO:LADO + 640]
def intro_sc_s(s): tinta(s)
def intro_drod_closeup(s): tinta(s)
def intro_sc_u(s): from lados_salas import sala; tinta(s, dict(e=(189, -1), d=(287, -1)), tinta(sala('intro-sc-s'), 'manchas'))   # a mesma parede da S, quase toda no escuro: as manchas e o trecho são os da S
def trophy_room_closeup(s):
    for l in 'ed': s.pinta([lado_todo(s, l)], s.tecido(l, 0, 480, alc=90, liso=16, P=26, O=9, limpa=16, alcance_y=80, semente=1), 0)
    s.pingos([(-46, 96, 26, -6), (-72, 318, 30, 4)], s.cor(60, 200, 5) * .86, .5, 6); s.pingos([(686, 250, 30, -6), (722, 392, 24, 4)], s.cor(600, 60, 5) * .86, .5, 6); cola(s, 'e', some=30, alto=5); cola(s, 'd', some=30, alto=5)
def dining_room_closeup(s):
    """A vinheta de 1996 é um oval; a lateral é o mesmo oval um pouco mais longe, não uma faixa que escurece."""
    X, Y = np.meshgrid(np.arange(W) + .5 - LADO, np.arange(ALT) + .5); R = np.hypot(X - 300, (Y - 340) * .75); r = np.hypot(*(lambda y, x: (x - 300, (y - 340) * .75))(*np.mgrid[0:ALT, 0:640])); k = np.arange(0, 480, 12); c = np.array([np.median(s.F[(r >= a) & (r < a + 12)], 0) if ((r >= a) & (r < a + 12)).sum() > 200 else [6, 5, 5] for a in k]); T = np.stack([np.interp(R, k + 6, ndi.gaussian_filter1d(c[:, j], 1)) for j in range(3)], -1)
    g = s.campo((100, 100, 100), 1.7, 1.2) / 100; s.pinta([s.ret(-114, -5, 754, 484)], T * g, 0); cola(s, 'e', some=46, alto=4, n=2); cola(s, 'd', some=46, alto=4, n=2)
def intro_sc_h(s): s.pinta([s.ret(-114, -5, 754, 484)], s.cor(320, 240, 3), 0)

# ---------- os desenhos que a borda corta
def _j(lado, im, x, y, f): from lados_pecas import junta; return junta(im[:, :640 - x] if lado == 'd' else im, x, y, f, lado)
def _folha(lado): from lados_pecas import Folha, E0, D1; return Folha(E0, 2, 480) if lado == 'e' else Folha(638, D1, 480)
def arremate(lado, prop=.45, teto=30., larg=2.):
    """O que passa da borda acaba redondo: bolha, dedo, olho. Se o desenho já vinha fechando, só falta o fim da curva: a conta sai da altura maior dele."""
    def g(im, x, y):
        f = _folha(lado); k = (2 - x) if lado == 'e' else 637 - x; a = im[:, k]; m = np.nonzero(a[:, 3] > 120)[0]; e, sg = (0, -1) if lado == 'e' else (640, 1); rot = ndi.label(im[..., 3] > 120)[0]
        for q in np.split(m, np.nonzero(np.diff(m) > 1)[0] + 1):
            if len(q) < 4: continue
            u, v = q[0] + y, q[-1] + 1 + y; s = (rot == rot[q[len(q) // 2], k]).sum(0); w0 = np.nonzero(s)[0]; perto = s[:int(k + 40)] if lado == 'e' else s[int(max(k - 40, 0)):]; R = perto.max() / 2; h = (v - u) / 2; fecha = h < R * .93 and len(w0) < 60; d = R - np.sqrt(R * R - h * h) if fecha else min((v - u) * prop, teto); d = max(d, 1.2); o_, a_ = (.84, .05) if d > (v - u) else (.62, .16)
            z = a[q]; w = im[q][:, max(k - 5, 0):k + 6].reshape(-1, 4); w = w[w[:, 3] > 200]; w = w[np.argsort(w[:, :3].sum(1))[len(w) // 2:]] if len(w) else z; c = tuple(int(n) for n in np.median(w, 0)[:3]) + (255,)
            r = (v - u) / 2; L = [(e - 2.4 * sg, u + .9), (e + sg * (d - r), u + 1), (e + sg * (d - .3 * r), u + .3 * r), (e + sg * d, u + r), (e + sg * (d - .3 * r), v - .3 * r), (e + sg * (d - r), v - 1), (e - 2.4 * sg, v - .9)] if d > v - u else [(e - 2.4 * sg, u + .9), (e + sg * d * o_, u + (v - u) * a_), (e + sg * d, u + (v - u) * .5), (e + sg * d * o_, v - (v - u) * a_), (e - 2.4 * sg, v - .9)]; f.cor(curva(L), c, True); f.traco(L, larg)
        return _j(lado, im, x, y, f)
    return g
def queixo(i):
    """Intro S: a mandíbula do Drod passa da borda; os dentes acabam, e o queixo dá a volta neles."""
    tt, tb, jt, jb = {32: (358, 380, 380, 395.6), 33: (357, 384, 384, 397), 34: (357, 371.4, 390, 397), 35: (351, 369.6, 374.6, 390), 36: (341, 368, 370, 383)}[i]
    def g(im, x, y):
        f = _folha('e'); osso, pele = (239, 239, 206, 255), (183, 201, 207, 255); solto = i == 34; ab = 3.6 if i in (34, 35) else 0; d = 34 if solto else 58
        q = [(3, jt + .4), (-16, jt + 1.6), (-d + 6, jt - (0 if solto else 6)), (-d, (jt + jb) / 2 - (0 if solto else 4)), (-d + 8, jb - 1), (-20, jb + .8), (3, jb - .4)]; f.cor(curva(q), pele, True); f.traco(q, 2.2)
        if i == 36: f.cor([(-24, tb - 4), (3, tb - 4), (3, jt + 3), (-24, jt + 3)], pele, True); f.traco([(-24, jt + 1), (3, jt - .6)], 1.9); ab = -1.6
        t = [(3, tt + .4), (-14, tt + 3), (-30, tt + 7), (-37, tt + 13), (-33, tb + 2.6 - ab * 2), (-16, tb + 1.4 - ab), (3, tb - .4)]; f.cor(curva(t), osso, True); f.traco(t, 1.9); f.traco([(-10, tt + 3), (-20, tb + 1)], 1.3)
        if i in (32, 33):                                   # a sobrancelha, e no 32 a órbita, também passam
            a, b = (182, 209) if i == 32 else (181, 225)
            if i == 32: o = [(3, 209), (-7, 212), (-11, 224), (-6, 236), (3, 240)]; f.cor(curva(o), pele, True); f.traco(o, 2)
            h = [(3, 182), (-10, 185), (-20, 191), (-27, 199), (-16, 198), (-24, 207), (-28, 216), (-15, 211), (-20, 228), (-9, 217), (-4, 211), (3, 209)] if i == 32 else [(3, 181), (-6, 183), (-15, 189), (-21, 197), (-12, 196), (-18, 204), (-21, 213), (-11, 208), (-14, 224), (-5, 216), (3, 225)]; f.cor(h, (35, 35, 35, 255), True)
        return _j('e', im, x, y, f)
    return g
def nuvem(i):
    """Intro D: a nuvem de carvão acaba em mais gomos, os mesmos do desenho, que são meias-luas soltas."""
    def g(im, x, y):
        from PIL import Image as I; from recorta import desenho; f = _folha('d'); o = I.new('RGBA', (D1_ - 638, 480)); so, x2, y2 = desenho('Intro Sc.D', 2); so = np.array(so); rot = ndi.label(so[..., 3] > 70)[0]; so[..., 3] = np.where(ndi.binary_dilation(rot == rot[91 - y2, 616 - x2], iterations=1), so[..., 3], 0)
        fonte = I.fromarray(so); caixa, L = (588, 78, 636, 99), {1: [(38, -28, 1.1), (76, -31, .75), (42, -13, .62)], 2: [(46, -23, 1.), (84, -30, .7), (45, -3, .9)]}[i]
        for dx, dy, k in L: a = fonte.crop((caixa[0] - x2, caixa[1] - y2, caixa[2] - x2, caixa[3] - y2)); a = a.resize((round(a.width * k), round(a.height * k)), I.LANCZOS); z = I.new('RGBA', o.size); z.paste(a, (caixa[0] + dx - 638, caixa[1] + dy)); o.alpha_composite(z)
        b = np.asarray(o, float) / 255; b[..., :3] *= b[..., 3:]; f.a[:] = b[:, :f.a.shape[1]]; return _j('d', im, x, y, f)
    return g
D1_ = W - LADO + 6
def pingo(L, larg=1.8):
    def g(im, x, y): f = _folha('d'); f.traco(L, larg, (6, 8, 10, 215), reto=True); return _j('d', im, x, y, f)
    return g
def pote(im, x, y):
    """Trophy Room Closeup: o pote do cérebro, deitado, segue até o vidro da esquerda."""
    f = _folha('e'); agua, vidro = (242, 253, 211, 255), (0, 0, 0, 255); E = [(-20, 84), (-34, 106), (-48, 136), (-59, 174), (-67, 222), (-74, 280), (-81, 336), (-88, 392)]; B = [(-88, 392), (-80, 410), (-46, 432), (3, 451.6)]
    f.cor([(3, 78.4), (-20, 84)] + curva(E).tolist() + curva(B).tolist(), agua, True); f.traco([(3, 78.4), (-20, 84)], 1.8, vidro); f.traco([(3, 50), (-8, 68), *E], 6, vidro); f.traco([(3, 389), (-32, 383), (-64, 383), (-88, 392)], 3, vidro); f.traco(B, 5, vidro)
    f.traco([(3, 414), (-24, 407), (-50, 404), (-64, 408), (-50, 419), (-26, 428), (3, 436)], 3, vidro); return _j('e', im, x, y, f)
def menisco(im, x, y):
    f = _folha('e'); q = [(3, 78), (-10, 80.6), (-21, 84), (-28, 97), (-16, 101), (-6, 95), (3, 97)]; f.cor(q, (240, 251, 209, 255), True); f.traco(q[:3], 2.4); f.traco(q[3:], 1.8); return _j('e', im, x, y, f)
def olho_51(im, x, y):
    f = _folha('e'); b = (255, 253, 254, 255); q = [(3, 377.6), (-16, 385), (-38, 402), (-58, 430), (-70, 458), (-78, 492), (3, 492)]; f.cor(curva(q[:6]).tolist() + [(3, 492)], b, True); f.traco(q[:6], 4.6); f.cor(curva([(-22, 440), (-38, 446), (-52, 466), (-58, 498), (-20, 498), (-11, 466), (-22, 440)]), (0, 0, 0, 255), True); f.traco([(1, 446), (-10, 432), (-14, 418)], 1.4, (222, 74, 74, 255)); return _j('e', im, x, y, f)
def olho_41(im, x, y):
    f = _folha('d'); b = (255, 253, 254, 255)
    for q in ([(637, 95), (644, 99), (647, 112), (643, 128), (637, 141)], [(653, 100), (664, 98), (670, 110), (666, 130), (658, 148), (648, 153), (643, 144), (648, 124), (653, 100)]): f.cor(curva(q), b, True); f.traco(q, 2.6)
    f.cor(curva([(637, 99), (641, 106), (640, 119), (637, 121)]), (0, 0, 0, 255), True); f.cor(curva([(659, 103), (665, 107), (663, 122), (657, 124), (656, 112), (659, 103)]), (0, 0, 0, 255), True); return _j('d', im, x, y, f)
def casa_(g): from lados_plantas import casa; return casa(g, 'd')
def _p(l):
    def g(im, x, y): from lados_pecas import ponta; return ponta(l)(im[:, :640 - x] if l == 'd' else im, x, y)
    return g
PECAS = {'Intro Sc.U': {28: arremate('d', .5, 14, 2.2)}, 'Intro Sc.S': {i: queixo(i) for i in range(32, 37)}, 'Intro Drod Closeup': {142: arremate('e', 1.5, 56, 2.4)}, 'Intro Sc.D': {1: nuvem(1), 2: nuvem(2), 17: _p('e'), 18: pingo([(638, 8), (643, -1)]), 29: pingo([(638, 124), (657, 91)])}, 'Intro Sc.H': {40: arremate('d', .6, 14, 2.6), 41: casa_(olho_41), 51: olho_51},
         'Trophy Room Closeup': {1: menisco, 6: pote, **{i: arremate('e', .55, 14, 2) for i in range(2, 6)}}}
