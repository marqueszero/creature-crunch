"""As salas largas, uma função por cenário. Uso: lados_salas.py SAIDA [pasta …]  → SAIDA/<pasta>.png (854×480)"""
import sys, os
import numpy as np
from multiprocessing import Pool
from lados_base import *
import lados_madeira
from lados_saguao import foyer

def risco(p, q, w=2.4): return [(p[0], p[1] - w), (q[0], q[1] - w), (q[0], q[1] + w), (p[0], p[1] + w)]   # faixa em volta de uma junta, para a tinta não sair dali

def bathroom(s):
    # ---------- esquerda
    chao = s.reta((2, 449.5), (14, 447.5)); chao = linha((0, float(chao(0))), (14, float(chao(0)) - 2.6))
    porta = [(12, 130), (100, 130), (100, 460), (12, 460)]; quadro = [(94, 120), (150, 120), (150, 480), (94, 480)]; cano = [(95, 0), (150, 0), (150, 120), (95, 0)]
    s.banda('e', 0, chao, sem=[porta, quadro, cano], alcance_y=50, semente=1, limpa=16, liso=7)
    s.pinta([s.faixa('e', chao, 484)], s.tecido('e', desl(chao, 2.5), 484, modo='segue', H=60, tom=False, alcance_y=20, semente=2, P=16, O=6, alc=110, sem=[risco((0, 464.8), (245, 444.6)), risco((5, 477), (131, 428)), [(-2, 440), (6, 440), (6, 484), (-2, 484)]]))
    azul = (86, 78, 190); s.pingos([(-14, 34, 13, -38), (-34, 88, 14, -35), (-68, 30, 12, -40), (-82, 118, 15, -28), (-52, 166, 14, -20), (-95, 214, 13, -12), (-30, 246, 13, -8), (-74, 292, 14, -4), (-98, 366, 13, 0), (-22, 344, 12, 0), (-60, 402, 13, 3)], azul, .5, 2.6)
    junta = (31, 24, 22); s.traco([(3, 464.8), (-112, 474.4)], 1.7, junta, 1, forca=.9, reto=True); s.traco([(-30, float(chao(-30)) + 1), (-74, 484)], 1.6, junta, .8, forca=.9, reto=True)
    # ---------- direita
    chao = s.reta((600, 403), (639, 402.6)); pia = [(500, 60), (636, 60), (636, 402), (500, 402)]
    s.banda('d', 0, chao, sem=[pia], alcance_y=60, semente=3, limpa=16, alc=230, liso=7); s.pinta([s.faixa('d', chao, 484)], s.tecido('d', desl(chao, 2.5), 484, modo='segue', H=90, tom=False, alcance_y=20, semente=4, P=16, O=6, alc=190, sem=[risco(*q) for q in (((245, 444.6), (640, 406)), ((405, 414.5), (614, 475.6)), ((483, 474.6), (640, 447.8)), ((561, 405.4), (640, 416)))]))
    s.pingos([(656, 42, 13, 20), (690, 96, 14, 14), (727, 38, 13, 18), (663, 158, 13, 10), (712, 196, 14, 8), (738, 264, 13, 6), (672, 288, 14, 6), (702, 352, 14, 8), (735, 384, 12, 8), (654, 372, 12, 8)], azul, .5, 2.6)
    for q, w in (([(638, 406.2), (682, 401.9)], 1.7), ([(638, 448.2), (754, 428.5)], 1.7), ([(638, 415.7), (754, 431.3)], 1.3)): s.traco(q, w, junta, 1, forca=.9, reto=True)

def tabique(s, z, veio, claro, escuro, batente, risca=True):
    """O corredor acaba num batente bem na beira do palco; dali para fora é a parede de um tabique, na sombra. Quem sobe a escada some por trás dele."""
    s.pinta([s.ret(-114, -5, 2, 484)], z, 0)
    if risca:
        for p in ([(-30, -5), (-31, 90), (-27, 180), (-34, 260), (-33, 400)], [(-55, -5), (-53, 60), (-60, 130), (-58, 230), (-66, 300), (-64, 420)], [(-88, -5), (-90, 120), (-84, 210), (-92, 330), (-91, 420)]): s.traco(p, 1.9, veio, .8, .45, .75)
    s.pingos([(-44, 48, 16, 0), (-76, 92, 15, 2), (-98, 30, 14, 0)], claro, .5, 4.4); s.pingos([(-40, 150, 13, 2), (-72, 196, 14, 0), (-101, 250, 13, 0)], escuro, .7, 3.4); b = np.array(batente, float)
    s.pinta([s.ret(-13, -5, 2, 484)], s.campo(b, 3, 2)); s.pinta([s.ret(-13, -5, -9.4, 484)], s.campo(b * .64, 2, 1), .5); s.pinta([s.ret(-3, -5, 2, 484)], s.campo(np.minimum(b * 1.34, 255), 3, 2), .7)

def hall_1(s):
    # ---------- direita: a parede do corredor segue, com o veio que abre em leque
    rt, rb = s.reta((560, 383), (639, 402.5)), s.reta((560, 393), (639, 413)); veio = (128, 118, 84)
    s.banda('d', 0, rt, alcance_y=22, semente=1, limpa=14, liso=7)
    for p, w in (([(638.8, 302), (640.6, 326), (644, 370), (646.6, float(rt(646.6)))], 1.6), ([(655, -5), (657, 80), (662, 150), (668, 230), (676, 300), (680, 370), (682, float(rt(682)))], 1.9), ([(690, -5), (691, 60), (687, 120), (695, 180), (712, 230), (719, 300), (722, 372), (724, float(rt(724)))], 2.), ([(727, -5), (730, 90), (738, 190), (744, 280), (754, 340)], 2.1)): s.traco(p, w, veio, .7, .45, .75)
    s.pingos([(668, 60, 15, 2), (710, 130, 14, 3), (735, 40, 14, 0), (700, 300, 14, 3)], (232, 220, 160), .6, 4.4); s.pingos([(676, 180, 13, 2), (735, 250, 14, 2), (662, 330, 12, 2)], (176, 118, 58), .7, 3.6)
    s.banda('d', rt, rb, modo='estica', alc=150, inteiro=True, tom=False); s.banda('d', rb, 480, modo='segue', H=100, alcance_y=14, semente=6, P=32, O=11, tom=False, nitido=True, alc=130)
    # ---------- esquerda: acaba a parede do corredor; a escada sobe por trás de um tabique, e é por ali que o Wesley some
    lt, lb = s.reta((2, 385), (80, 375)), s.reta((2, 400), (80, 388)); tom = np.array((.70, .66, .60))
    tabique(s, s.tecido('e', 0, lt, alcance_y=22, semente=7, limpa=14, liso=7) * tom, (84, 68, 40), (190, 165, 105), (120, 62, 32), (92, 88, 58))

def cortina(s, lado, cor, x1=0, x0=-114, pregas=7, semente=3, escuro=.72, barra=None):
    """Cortina do teto ao chão com a beira de dentro reta no fim do palco: esconde quem sai voando por ali."""
    r = np.random.default_rng(semente); e, sg = (0, 1) if lado == 'e' else (640, -1); X = lambda u: e + sg * u; ys = np.linspace(-6, 486, 14); s.pinta([[(X(x1 + 2), -6), (X(x1 + 2), 486), (X(x0), 486), (X(x0), -6)]], s.campo(cor, 3, 3), 0)
    c = np.array(cor, float); q = np.r_[0, np.cumsum(r.uniform(.5, 1.6, pregas))]; us = x1 + (x0 - x1) * q / q[-1]
    for a, b in zip(us, us[1:]):
        w = a - b; f = lambda t, k: np.column_stack([X(a - w * t - k * np.sin(ys / 150 + a) * 1.5), ys])
        s.pinta([np.vstack([f(.62, 1), f(.98, 1)[::-1]])], s.campo(c * (escuro + .12), 3, 3), 3., .9); s.pinta([np.vstack([f(.12, 1), f(.34, 1)[::-1]])], s.campo(np.minimum(c * 1.08, 255), 3, 3), 2.4, .8)
        s.traco(np.column_stack([X(b - np.sin(ys / 150 + b) * 1.5 - w * .1 * np.sin(ys / 480 * np.pi)), ys]), 1.8, c * escuro * .8, .7, .5, .7)
    s.traco([(X(x1 - .6), -6), (X(x1 - .6), 486)], 1.8, c * escuro * .7, 1., reto=True)

def hall_2(s):
    s.usa([226]); tom = np.array((.74, .66, .62)); lt = linha((0, 384), (160, 364)); s.usa()
    tabique(s, s.tecido('e', 0, lt, alcance_y=22, semente=7, limpa=14, liso=7, sem=[[(112, 80), (165, 80), (165, 380), (112, 380)]]) * tom, None, (214, 176, 98), (128, 62, 30), (74, 76, 70), False)
    # ---------- direita: a parede segue; rodapé, faixa de flores e passadeira vêm do desenho que está sempre na cena
    s.usa([226])
    a, b, c, d = linha((480, 355.4), (640, 397.4)), linha((480, 359.3), (640, 406.2)), linha((480, 367), (640, 429.8)), linha((480, 372.4), (640, 450.2))
    janela = [[(495, 62), (627, 55), (627, 400), (495, 400)], [(480, -5), (568, -5), (480, 160)]]; lisa = s.tecido('d', 0, a, liso=7, sem=janela, alc=160, perto=30, grao=3.); s.pinta([s.faixa('d', 0, a)], lisa)
    m = np.clip((118 - np.arange(ALT)) / 60, 0, 1)[:, None, None]; suja = s.tecido('d', 0, a, alcance_y=24, semente=1, liso=9, P=16, sem=janela, alc=160, perto=30); s.pinta([s.faixa('d', 0, a)], lisa * (1 - m) + suja * m); s.pingos([(668, 170, 15, 2), (712, 150, 14, 3), (733, 210, 13, 0), (690, 250, 14, 2), (728, 330, 13, 2), (660, 290, 13, 2)], (196, 122, 40), .7, 3.6)
    s.pinta([s.faixa('d', a, b)], s.campo(s.cor(637, float(a(637)) + 2.6, 1), 2, 1))
    s.banda('d', b, c, modo='estica', alc=150, P=20, O=7, resto=1, semente=6); s.banda('d', c, d, modo='estica', alc=150, P=16, O=5, resto=1, semente=7); s.banda('d', d, 480, modo='segue', H=60, alcance_y=14, semente=8, P=20, limpa=22)
    s.traco([(638, float(b(638))), (752, float(b(752)))], 1.2, (30, 22, 24), 1., reto=True); s.traco([(638, float(c(638))), (752, float(c(752)))], 1.4, (30, 22, 24), 1., reto=True)
    s.pingos([(690, 474, 13, 90)], (96, 104, 170), .6, 4)

def hall_3(s):
    lt, rt = s.reta((2, 383), (100, 372)), s.reta((560, 377.5), (639, 397)); s.banda('e', 0, lt, alcance_y=30, semente=1, limpa=14, liso=7, sem=[[(26, 50), (185, 50), (185, 390), (26, 390)]]); s.banda('d', 0, rt, alcance_y=30, semente=2, limpa=14, liso=7)
    s.pingos([(-24, 60, 17, 2), (-70, 120, 16, 0), (-92, 40, 18, 2), (-86, 250, 15, 0), (-58, 330, 15, 2), (690, 60, 26, 4), (728, 130, 20, 4), (712, 240, 18, 4), (735, 330, 20, 3), (668, 300, 17, 4)], (116, 80, 112), .7, 4)
    preto, roxo = (38, 37, 40), (98, 84, 118); s.pinta([s.faixa('e', lt, 484)], s.campo(preto, 1.1, 1.2)); s.pinta([s.faixa('d', rt, 484)], s.campo(preto, 2.4, 1.2))
    s.traco([(3, 384.6), (-40, 389), (-80, 390), (-114, 395)], 2, roxo, .8, forca=.8); s.traco([(638, 408.4), (676, 411), (752, 417)], 2, roxo, .8, forca=.8)
    s.usa([365]); a, b = linha((0, 403.1), (100, 386.6)), linha((0, 418.2), (100, 400.4)); s.pinta([s.faixa('e', b, 484)], s.campo(s.cor(20, 460), .5, .3), 0); s.pinta([s.faixa('e', a, b)], s.campo((224, 171, 29), .4, .3), .3); q = lambda L: [(1.4 - u, float(a(1.4 - u)) + v * float(b(1.4 - u) - a(1.4 - u))) for u, v in L]
    for L in ([(0, .4), (5, .36), (12, .2), (21, .16), (27, .38), (23, .62), (17, .5), (20, .26), (30, .2), (40, .42), (46, .7), (55, .8), (60, .56), (54, .4), (49, .56), (55, .82), (66, .74), (74, .4), (84, .18), (93, .3), (94, .6), (87, .74), (82, .54), (89, .32), (101, .3), (113, .5)],
              [(0, .7), (7, .8), (15, .82), (26, .66), (34, .72), (39, .9)], [(43, .1), (37, .3), (33, .62), (28, .92)], [(48, .08), (58, .26), (68, .2), (72, .1)], [(62, .94), (69, .62), (77, .66), (86, .9)], [(92, .92), (100, .66), (113, .8)]): s.traco(q(L), 1.1, (126, 36, 18), .9)
    for g in (a, desl(b, -.3)): s.traco([(2, float(g(2))), (-112, float(g(-112)))], 1.1, (120, 22, 24), 1., reto=True)
    a, b = linha((560, 388.6), (640, 412)), linha((560, 402.8), (640, 437.6)); s.pinta([s.faixa('d', b, 484)], s.campo(s.cor(620, 470), .5, .3), 0); s.pinta([s.faixa('d', a, b)], s.campo((224, 171, 29), .4, .3), .3); q = lambda L: [(638.6 + u, float(a(638.6 + u)) + v * float(b(638.6 + u) - a(638.6 + u))) for u, v in L]
    for L in ([(0, .13), (7, .2), (13, .5), (9, .78), (3, .7), (4, .45), (13, .3), (23, .42), (27, .72), (21, .84), (18, .6), (26, .3), (37, .2), (43, .42), (38, .62), (33, .48), (41, .3), (52, .5), (55, .78), (47, .86), (46, .62), (57, .4), (68, .22), (75, .4), (71, .62), (64, .5), (70, .28), (83, .36), (89, .66), (82, .82), (79, .6), (90, .34), (101, .2), (112, .3)],
              [(0, .33), (6, .4), (14, .72), (24, .9), (33, .7), (39, .82), (45, .74), (58, .62), (67, .84), (77, .86), (87, .5), (95, .6), (97, .82), (91, .84), (93, .62), (103, .5), (113, .7)], [(0, .66), (4, .86), (12, .92), (16, .84)], [(28, .12), (32, .26), (30, .38)], [(60, .14), (62, .3), (58, .34)]): s.traco(q(L), 1.25, (126, 36, 18), .9)
    for g in (a, desl(b, .6)): s.traco([(638, float(g(638))), (752, float(g(752)))], 1.5, (120, 22, 24), 1., reto=True)

def bedroom(s):
    # ---------- esquerda: cortina; o abajur e o relógio saem voando por trás dela
    from lados_saguao import pano, bando
    s.PANO = tuple(np.array(c, float) for c in ((146, 160, 206), (92, 104, 162), (70, 80, 130))); s.pinta([s.ret(-114, -5, 2, 484)], s.campo((66, 74, 120), 2, 2), 0); pano(s, 'e', 60, 12, (66, 74, 120)); s.traco([(-.8, 30), (-.8, 484)], 2.4, s.campo(s.PANO[1], 2, 1), 1, reto=True); bando(s, 'e', 60)
    # ---------- direita
    f = s.reta((604, 420), (639, 427)); s.banda('d', 0, f, alcance_y=40, semente=2, limpa=16, liso=7, sem=[[(400, 175), (606, 175), (606, 430), (400, 430)], [(540, -5), (640, -5), (640, 118), (596, 100), (598, 40)]], alc=230)
    s.banda('d', f, 480, modo='segue', H=60, alcance_y=14, semente=3, limpa=18, liso=7, alc=34, P=12); s.traco([(638, float(f(638))), (752, float(f(752)))], 1.6, (206, 150, 170), 1., reto=True, forca=.5)
    s.pingos([(662, 150, 14, 0), (706, 190, 15, 0), (735, 150, 13, 0), (690, 290, 14, 0), (724, 350, 14, 0), (655, 330, 13, 0)], (168, 196, 240), .7, 2.8); s.pingos([(664, 452, 12, 118), (700, 446, 13, 118), (726, 470, 13, 118), (684, 474, 12, 118)], (226, 128, 128), .7, 2.6)
    pau, ouro = s.tecido('d', 0, 111, sem=[[(500, 6), (560, 6), (622, 40), (601, 70), (622, 96), (622, 112), (500, 112)]], alc=70, P=12, alcance_y=60, liso=8, limpa=14, semente=8), (124, 86, 30)
    s.copia([(118, -5), (166, -5), (164, 60), (163, 96), (142, 100), (134, 114), (118, 113)], 541, 1, 1.25, 1.06)
    s.pinta([[(636, -5), (693, -5), (690, 57), (698, 66), (706, 80), (707, 92), (692, 96), (693, 121), (668, 116), (636, 110.4)]], pau, .5)
    s.traco([(637, 99), (664, 103), (691, 107)], 1.6, ouro, .8, forca=.8); s.traco([(637, 86), (652, 88), (666, 80), (671, 64), (664, 50), (650, 44), (637, 46)], 1.9, ouro, .8, forca=.85); s.traco([(637, 70), (645, 73), (653, 70), (656, 62), (650, 56), (643, 57), (637, 58)], 1.8, ouro, .8, forca=.85)
    for p in ([(636, 26), (656, 32), (676, 42), (690, 50)], [(636, 4), (660, 12), (691, 24)], [(660, -5), (692, 6)]): s.traco(p, 1.8, ouro, .8, forca=.8)

def montante(s, lado, larg, cor, y0=-6, y1=486, luz=1.5, sombra=.7):
    """Montante escuro em primeiro plano, com a aresta de dentro na beira do palco."""
    e, sg = (0, -1) if lado == 'e' else (640, 1); X = lambda u: e + sg * u; c = np.array(cor, float); r = lambda a, b: [(X(a), y0), (X(b), y0), (X(b), y1), (X(a), y1)]
    s.sombra(np.array(r(larg, larg + 9), float), sombra, 2.5); s.pinta([r(-2, larg)], s.campo(c, 2.4, 2)); s.pinta([r(larg * .12, larg * .34)], s.campo(np.minimum(c * luz, 255), 2.4, 2), 1.2, .55); s.pinta([r(larg - 1.6, larg)], s.campo(c * .55, 1, 1), .4)

def lab_closet(s):
    ard = s.cor(60, 365, 4); s.usa([547])
    L = [s.reta(p, q) for p, q in (((2, 37), (150, 81)), ((2, 47), (150, 92)), ((2, 84), (150, 125)), ((2, 247), (150, 267)), ((2, 259), (150, 278)), ((2, 343), (150, 353.5)))] + [cte(390), cte(480)]
    s.usa(); s.pinta([s.ret(-114, -5, 2, 484)], s.fluxo('e', L, alc=150, semente=2), 0); s.pinta([s.faixa('e', L[1], desl(L[2], -2.4))], s.tecido('e', L[1], L[2], modo='estica', H=37, alc=150, P=20, O=7, alcance_y=3, semente=12, tom=False, sem=[[(-5, 40), (152, 87), (152, 94), (-5, 49.5)], [(-5, 80), (152, 121), (152, 130), (-5, 90)]]), .3); riscos = [[(-5, 429), (160, 412), (160, 422), (-5, 437)], [(-5, 466), (160, 470), (160, 479), (-5, 474)], [(40, 484), (160, 446), (160, 455), (70, 484)], [(-5, 388), (160, 392), (160, 400), (-5, 394)]]
    chao = s.tecido('e', 390.5, 480, alcance_y=30, semente=3, P=20, tom=False, sem=riscos); s.pinta([s.ret(-114, 390.5, 2, 484)], chao); fio = (92, 104, 8)
    for p in ([(3, 432), (-114, 444)], [(3, 469), (-114, 465)], [(-50, 484), (-114, 474)]): s.traco(p, 2.4, s.campo(fio, 6, 5), .9, .5, .85)
    s.usa([547]); dy = float(L[5](-20) - L[5](222)); s.copia([(112, 277), (223, 291), (223, 357.6), (112, 351)], -237, dy, tom=.92); s.usa(); s.pinta([s.faixa('e', L[5], 390.5)], s.campo(ard, 2, 2))
    R = [s.reta(p, q) for p, q in (((580, 66), (638, 36)), ((545, 94), (638, 51)), ((580, 150), (638, 131)), ((545, 162), (638, 144)), ((580, 224), (638, 214)), ((545, 241), (638, 227)), ((580, 307), (638, 297)), ((545, 322), (638, 311)), ((545, 382), (638, 378)), ((545, 402), (638, 409)))] + [linha((560, 482), (640, 482))]
    s.pinta([s.ret(638, -5, 754, 484)], s.fluxo('d', R, alc=58, perto=20, semente=4, limpa=26, P=12, O=4), 0); s.pinta([s.faixa('d', R[9], 484)], chao[:, ::-1] * np.array((1.1, .72, .9)))
    for p in ([(638, 421), (754, 427)], [(638, 437), (754, 440)], [(638, 470), (672, 486)]): s.traco(p, 2.2, s.campo((92, 100, 6), 6, 5), .9, .5, .8)
    montante(s, 'e', 15, ard * 1.02); montante(s, 'd', 15, s.cor(600, 392, 3) * 1.1)

def hall_closet(s):
    s.usa(); rod, chao = linha((-107, 419), (0, 405.5)), linha((-107, 455), (0, 440.5)); preto = s.cor(131, 330, 1)
    est = [(-5, 188), (140, 210), (140, 484), (-5, 484)]; z = s.tecido('e', 0, rod, sem=[est], limpa=26, P=12, liso=8, alc=158, alcance_y=60, semente=2, perto=60); areia = s.tecido('e', chao, 480, modo='segue', H=60, sem=[[(-5, 380), (200, 380), (200, 447), (-5, 460)]], alc=158, alcance_y=20, semente=3, liso=7, limpa=24, P=12, perto=60); veio = (120, 160, 172)
    s.pinta([s.ret(-114, -5, 2, 484)], z, 0); s.pinta([s.faixa('e', rod, chao)], s.campo(preto, 1.6, 1)); s.pinta([s.faixa('e', chao, 484)], areia)
    for p in ([(-26, -5), (-28, 70), (-23, 150), (-29, 240), (-27, 409)], [(-55, -5), (-52, 90), (-60, 150), (-58, 260), (-63, 413)], [(-84, -5), (-88, 120), (-82, 200), (-86, 300), (-85, 416)]): s.traco(p, 2.4, veio, .8, .5, .6)
    s.pingos([(-42, 60, 16, 0), (-70, 110, 16, 0), (-98, 50, 15, 0), (-40, 330, 16, 0), (-74, 350, 15, 0)], (126, 158, 186), .7, 4)
    s.sombra([(-26, 190), (0, 190), (0, 458), (-26, 462)], .8, 3); s.pinta([[(2, 191.4), (-13, 189.4), (-13, 458), (2, 456)]], s.campo(preto, 1.6, 1))
    # ---------- direita: a mesma parede na sombra, o montante do armário e uma caixa de papelão que esconde pista, carros e helicóptero
    v = lambda f: (lambda x: f(640 - np.asarray(x, float))); t = np.array((.72, .70, .74)); s.pinta([s.ret(638, -5, 754, 484)], z[:, ::-1] * t, 0); s.pinta([s.faixa('d', v(rod), v(chao))], s.campo(preto, 1.6, 1)); s.pinta([s.faixa('d', v(chao), 484)], areia[:, ::-1] * .9)
    for p in ([(676, -5), (679, 90), (673, 190), (680, 300), (677, 420)], [(708, -5), (704, 110), (713, 210), (709, 330)], [(735, -5), (738, 120), (731, 230), (736, 360)]): s.traco(p, 2.4, np.array(veio) * t, .8, .5, .6)
    s.pingos([(692, 70, 16, 0), (722, 150, 16, 0), (694, 240, 15, 0), (724, 300, 15, 0)], np.array((126, 158, 186)) * t, .7, 4)
    s.sombra(s.ret(654, -5, 666, 484), .75, 3); s.pinta([s.ret(638, -5, 655, 484)], s.campo(preto, 1.6, 1)); s.pinta([s.ret(642, -5, 645.4, 484)], s.campo(np.array((44, 48, 50)), 1.6, 1), .8, .8)
    pap = np.array((178, 146, 96)); s.sombra([(640, 340), (754, 330), (754, 484), (640, 484)], .8, 5); s.pinta([[(638, 352), (754, 344), (754, 484), (638, 484)]], s.campo(pap, 4, 3)); s.pinta([[(638, 352), (754, 344), (754, 361), (638, 370)]], s.campo(pap * 1.1, 4, 3)); lin = pap * .42
    s.traco([(640, 352), (754, 344)], 2.2, lin, 1, reto=True); s.traco([(640, 370), (754, 361)], 1.8, lin, 1, reto=True); s.traco([(640.6, 350), (640.6, 486)], 2.2, lin, 1, reto=True); s.traco([(700, 348), (701, 365)], 1.6, lin, 1, reto=True); s.pinta([[(692, 365.8), (712, 364.2), (712, 392), (707, 389), (702, 394), (697, 390), (692, 393)]], s.campo(pap * 1.16, 4, 2)); s.pingos([(664, 410, 16, 80), (672, 436, 12, 84), (728, 420, 15, 82), (690, 460, 14, 86)], pap * .7, .7, 2.4)

def folha_de_porta(s, lado, cor, veio, semente=4):
    """Armário visto de fora: a folha da porta aberta, na sombra, com a aresta na beira do palco."""
    r = np.random.default_rng(semente); e, sg = (0, -1) if lado == 'e' else (640, 1); X = lambda u: e + sg * u; c = np.array(cor, float); q = lambda a, b, y0, y1: [(X(a), y0), (X(b), y0), (X(b), y1), (X(a), y1)]
    s.pinta([q(-2, 114, -6, 486)], s.campo(c, 2.6, 3), 0)
    for a, b, g in ((22, 114, 26), (3, 20, 5)):
        for u in np.arange(a + 5, b, g if g < 20 else 13):
            y0 = -10 + r.uniform(0, 60)
            while y0 < 480: y1 = y0 + r.uniform(90, 220); k = r.uniform(-3, 3); s.traco([(X(u + k * np.sin(y / 60) + r.normal(0, .5)), y) for y in np.linspace(y0, y1, 5)], r.uniform(1.1, 1.8), veio, .3, .45, .5); y0 = y1 + r.uniform(10, 50)
    for y0, y1 in ((-20, 214), (244, 500)):                 # dois almofadados rebaixados
        s.pinta([q(24, 114, y0, y1)], s.campo(c * .8, 2.4, 3), .5); s.pinta([q(24, 29, y0, y1)], s.campo(c * .55, 2, 1), .7)
        for a, k in ((y0, .55), (y1 - 5, 1.35)): s.pinta([q(24, 114, a, a + 5)], s.campo(np.minimum(c * k, 255), 2, 1), .7)
        for u in (40, 57, 78, 99): s.traco([(X(u + r.normal(0, 1.5)), y) for y in np.linspace(max(y0, -8) + 14, min(y1, 488) - 14, 6)], 1.5, veio, .3, .45, .45)
    s.pinta([q(-2, 3.4, -6, 486)], s.campo(np.minimum(c * 1.5, 255), 2.4, 1), .5); s.pinta([q(-1, .9, -6, 486)], s.campo(c * .4, 1, 1), .3)

def bedroom_1_closet(s): folha_de_porta(s, 'e', s.cor(100, 450, 6) * 1.08, (72, 82, 108), 4); folha_de_porta(s, 'd', s.cor(600, 400, 6) * 1.08, (72, 82, 108), 9)
def bedroom_2_closet(s): folha_de_porta(s, 'e', s.cor(60, 300, 4) * .92, (122, 40, 42), 6); folha_de_porta(s, 'd', s.cor(560, 420, 4) * 1.06, (122, 40, 42), 7)

def bedroom_2(s):
    a, b = s.reta((2, 370), (60, 364)), s.reta((2, 384), (60, 376)); porta = [(58, 170), (160, 170), (160, 390), (56, 390)]; z = s.tecido('e', 0, a, sem=[porta], alcance_y=26, P=28, semente=1, alc=158, resto=.7); s.pinta([s.ret(-114, -5, 2, 484)], z, 0)
    s.pinta([s.faixa('e', a, b)], s.campo(s.cor(20, 374), 3, 2)); s.pinta([s.faixa('e', b, 484)], s.tecido('e', b, 480, modo='segue', H=140, alcance_y=20, P=28, semente=2, alc=158, tom=False))
    a, b = s.reta((630, 367), (639, 368)), s.reta((630, 381), (639, 382)); a, b = linha((0, float(a(640)) - 64), (640, float(a(640)))), linha((0, float(b(640)) - 70), (640, float(b(640)))); portal = [(544, 178), (634, 178), (634, 386), (544, 386)]
    s.pinta([s.ret(638, -5, 754, 484)], s.tecido('d', 0, a, sem=[portal, [(478, -5), (640, -5), (640, 20), (600, 40), (478, 70)]], alcance_y=26, P=28, semente=3, alc=158, resto=.7), 0); s.pinta([s.faixa('d', a, b)], s.campo(s.cor(637, 375, 1), 3, 2)); s.pinta([s.faixa('d', b, 484)], s.tecido('d', b, 480, modo='segue', H=110, alcance_y=20, P=28, semente=4, alc=158, tom=False))
    # viga em pé, da mesma madeira das do teto: as plumas do travesseiro e o tripé saem por trás dela
    pau = s.cor(505, 40, 1); montante(s, 'd', 24, pau * 1.05, luz=1.35); v = (88, 104, 70)
    for u, k in ((7, 2), (13, 1.5), (19, 2.4)):
        for y0, y1 in ((-8, 130 + 9 * u), (150 + 9 * u, 486)): s.traco([(640 + u + k * np.sin(y / 40 + u), y) for y in np.linspace(y0, y1, 9)], 1.5, v, .4, .45, .8)

def library(s):
    L = [s.reta(p, q) for p, q in (((2, 27), (60, 38)), ((2, 63), (62, 75)), ((2, 70), (80, 82)), ((2, 110), (62, 118)), ((2, 116), (80, 125)), ((2, 149), (62, 155)), ((2, 155), (80, 162)), ((2, 191), (62, 196)), ((2, 197), (80, 203)), ((2, 231), (62, 235)), ((2, 237), (80, 243)), ((2, 275), (62, 278)), ((2, 285.4), (62, 288)), ((2, 316), (62, 318)), ((2, 322), (80, 324)), ((2, 346), (62, 349)))] + [cte(378), cte(480)]
    s.pinta([s.ret(-114, -5, 2, 484)], s.fluxo('e', L, alc=62, perto=25, semente=1, P=14, O=5, limpa=20), 0); s.pinta([s.ret(-114, 379, 2, 484)], s.campo(s.cor(22, 446, 6), 2., 1.2))
    az = s.campo((55, 66, 103), 2.5, 2)                       # os veios do assoalho saem de onde 1996 os corta e acabam em ponta, longos como os de lá
    for w, L in ((.9, [(3, 387.6), (-14, 387.4), (-38, 388.2), (-63, 387.6)]), (1., [(3, 391.6), (-10, 391.8), (-27, 391.2)]), (.8, [(3, 394.4), (-20, 395), (-49, 396.2), (-80, 395.4), (-112, 396)]), (.9, [(3, 405.4), (-13, 404.6), (-34, 404), (-52, 404.6)]), (1.6, [(3, 409.9), (-17, 411), (-41, 411.4), (-70, 409.6), (-96, 409.4), (-116, 410.2)]), (1.1, [(3, 418.2), (-22, 419.2), (-48, 421), (-71, 420.4), (-90, 418.6)]), (1.7, [(3, 424.8), (-15, 425), (-33, 426.4), (-45, 428.4), (-35, 430.6), (-16, 431.6), (3, 431.4)]), (1.3, [(3, 438.9), (-24, 439.6), (-52, 438.4), (-83, 440), (-116, 439.4)]), (1.8, [(3, 451.2), (-20, 451.6), (-46, 450), (-72, 450.6), (-116, 453)]), (1.1, [(3, 475.8), (-18, 474.6), (-40, 471), (-66, 470), (-92, 472)]), (1.2, [(3, 477.4), (-26, 477.6), (-58, 476.4), (-90, 478), (-116, 477)]),
                 (1.3, [(-70, 401.6), (-88, 400.6), (-104, 401.4)]), (1.5, [(-62, 429.8), (-84, 430.8), (-116, 428.6)]), (1.6, [(-26, 461.4), (-43, 460), (-63, 461.6)]), (1.1, [(-74, 462.6), (-94, 463.6), (-116, 462.4)]), (1.4, [(-20, 444.8), (-31, 444.2), (-42, 445)])): s.traco(L, w, az, .5 if L[0][0] == 3 else .1, .3, .85)
    R = [s.reta(p, q) for p, q in (((582, 38), (638, 23)), ((582, 45), (638, 32)), ((582, 83), (638, 72)), ((582, 90), (638, 79)), ((582, 135), (638, 128)), ((582, 143), (638, 135)), ((582, 181), (638, 175)), ((582, 189), (638, 182)), ((582, 226), (638, 222)), ((582, 234), (638, 229)), ((582, 273), (638, 270)), ((582, 279), (638, 276)), ((582, 317), (638, 316)), ((582, 324), (638, 323)), ((582, 357), (638, 359)), ((540, 389), (638, 396)))] + [cte(447), cte(468), cte(484)]
    s.pinta([s.ret(638, -5, 754, 484)], s.fluxo('d', R, alc=58, perto=25, semente=3, P=14, O=5), 0)
    s.iguala('e'); s.iguala('d', 0, 380)
    # a estante baixa, que a borda cortava: o livro vermelho acaba e o montante de cá sobe até a ponta do arco, na altura do de lá
    preto = (8, 6, 6); s.sombra(np.array([(653, 330), (664, 338), (666, 484), (653, 484)], float), .62, 3)
    s.pinta([[(638, 309.4), (647.6, 311.4), (650, 330), (650, 400), (638, 400)]], s.campo((180, 50, 38), .5, .3), .4); s.traco([(637, 309.2), (647.6, 311.4), (650, 330)], 1.7, preto, 1, reto=True)
    pau, esc = s.cor(605, 405, 1), np.array((143, 127, 84)); s.pinta([[(640.6, 486), (640.6, 321), (644, 319), (650, 321.4), (653, 328), (653.4, 486)]], s.campo(esc, 2, 2), .4); s.pinta([[(640.6, 486), (640.6, 321), (643.6, 319.4), (643.8, 486)]], s.campo(esc * .72, 2, 2), .4)
    s.traco([(640.6, 486), (640.6, 321), (644, 319), (650, 321.4), (653, 328), (653.4, 486)], 1.8, preto, 1, reto=True)

def trophy_room(s):
    L = [s.reta((2, 278), (55, 291)), s.reta((2, 409), (48, 399)), s.reta((2, 431), (72, 415))]; folha = [(56, 98), (160, 98), (160, 440), (48, 440), (48, 398), (56, 398)]
    s.pinta([s.ret(-114, -5, 2, 484)], s.tecido('e', 0, L[0], sem=[folha], alc=158, liso=8, limpa=20, alcance_y=60, semente=1), 0); s.pinta([s.faixa('e', L[0], L[1])], s.campo(s.cor(15, 350, 5), .7, .6)); s.pinta([s.faixa('e', L[1], L[2])], s.campo(s.cor(15, 417, 2), 2.6, 1.6))
    s.pinta([s.faixa('e', L[2], 484)], s.tecido('e', L[2], 484, modo='segue', H=80, P=22, O=8, alcance_y=10, semente=2, tom=False, alc=70)); s.pingos([(-30, 50, 13, 0), (-66, 110, 14, 0), (-92, 40, 12, 0), (-48, 190, 13, 0), (-85, 220, 12, 0)], (112, 122, 82), .7, 3.4)
    R = [s.reta((500, 311), (638, 249)), s.reta((500, 369), (638, 387)), s.reta((500, 379), (638, 413))]; z = s.tecido('d', 0, R[0], alc=140, liso=8, limpa=20, alcance_y=60, semente=3); f = 1
    s.pinta([s.ret(638, -5, 754, 484)], z * f, 0); s.pinta([s.faixa('d', R[0], R[1])], s.campo(s.cor(625, 330, 5) * f, .7, .6)); s.pinta([s.faixa('d', R[1], R[2])], s.campo(s.cor(625, 398, 3) * f, 2.6, 1.6)); s.pinta([s.faixa('d', R[2], 484)], s.tecido('d', R[2], 484, modo='segue', H=70, P=22, O=8, alcance_y=10, semente=4, tom=False, alc=70) * f)
    s.pingos([(690, 60, 13, 0), (724, 130, 14, 0), (680, 190, 12, 0)], np.array((112, 122, 82)) * f, .7, 3.4)

def dining_room(s):
    a, b = s.reta((1, 372), (6, 371.5)), s.reta((1, 387), (6, 386)); a, b = linha((-107, float(a(0)) + 13), (0, float(a(0)))), linha((-107, float(b(0)) + 16), (0, float(b(0)))); fora = [[(4, 182), (160, 182), (160, 484), (-5, 484), (-5, 372), (4, 372)], [(16, 108), (84, 108), (84, 182), (16, 182)], [(84, -5), (160, -5), (160, 484), (124, 484), (124, 20)]]
    s.pinta([s.ret(-114, -5, 2, 484)], s.tecido('e', 0, a, sem=fora, alc=158, liso=8, limpa=16, alcance_y=70, semente=1), 0); s.pinta([s.faixa('e', a, b)], s.campo(s.cor(2, 380, 1), 3, 2))
    z = s.tecido('e', b, 484, modo='segue', H=110, sem=[], alc=60, liso=9, grao=3., perto=20); s.pinta([s.faixa('e', b, 484)], z); rx = (102, 88, 72); g = lambda x0, y0: [(3, y0 + 2), (x0 * .5, y0 - .42 * -x0 * .92), (x0, float(b(x0)) + 1)]
    s.pinta([np.vstack([curva([(3, 405), (-10, 396), (-19, 391)]), curva([(-27, 391.5), (-12, 404), (3, 416)])])], s.campo(s.cor(30, 437, 1), 3, 2), .5, .8)
    for q in ([(3, 395), (-7, 389.5)], [(3, 406), (-10, 397), (-19, 391)], [(3, 418), (-12, 405.5), (-29, 392)], [(3, 460), (-20, 440), (-46, 420), (-76, 399.5)], [(-6, 484), (-40, 455), (-70, 433), (-100, 404)], [(3, 438), (-24, 416), (-50, 396)], [(-44, 484), (-76, 457), (-114, 430)], [(-84, 484), (-114, 460)]): s.traco(q, 2, rx, .7, .5, .75)
    s.pinta([np.vstack([curva([(-14, 484), (-46, 456), (-74, 436)]), curva([(-86, 432), (-58, 455), (-28, 484)])])], s.campo(s.cor(30, 437, 1), 3, 2), .6, .55)
    s.pingos([(-24, 40, 13, 3), (-61, 86, 14, 2), (-92, 30, 12, 3), (-40, 170, 13, 2), (-84, 214, 14, 2), (-28, 290, 13, 0), (-70, 330, 12, 0)], (142, 126, 112), .7, 3.2)
    a, b = s.reta((580, 368), (638, 376)), s.reta((580, 375), (638, 389)); porta = [(478, 186), (578, 186), (578, 384), (478, 384)]
    s.pinta([s.ret(638, -5, 754, 484)], s.tecido('d', 0, a, sem=[porta], alc=158, liso=8, limpa=16, alcance_y=70, semente=3), 0); s.pinta([s.faixa('d', a, b)], s.campo(s.cor(620, 379, 1), 3, 2)); s.pinta([s.faixa('d', b, 484)], s.tecido('d', b, 484, modo='segue', H=100, alc=158, liso=9, limpa=12, P=14, alcance_y=40, semente=4))
    for p, w in (([(638, 404), (680, 408), (754, 420)], 2), ([(638, 426), (690, 432), (754, 446)], 2.2), ([(638, 451), (700, 462), (754, 468)], 2)): s.traco(p, w, rx, .7, .5, .75)
    s.pingos([(728, 60, 14, 0), (738, 180, 13, 0), (730, 300, 13, 0)], (142, 134, 118), .7, 3.2)
    # fuste de coluna como a da direita, em primeiro plano: o carro do guarda some por trás dele
    pedra = np.array((131, 122, 103)); s.sombra(s.ret(-58, -5, -48, 484), .75, 3); s.pinta([s.ret(-49, -5, 2, 484)], s.campo(pedra, 1.6, 1.2), .4)
    for u, w in ((49, 3), (37.5, 1.6), (24.5, 1.6), (11.5, 1.6), (.6, 2.4)): s.traco([(-u, -6), (-u, 486)], w, (12, 12, 12), 1, reto=True)

def kitchen(s):
    L = [linha((0, 14), (120, 118)), linha((0, 33), (25, 51)), linha((0, 175), (8, 179)), linha((0, 192), (90, 246)), linha((0, 218), (66, 250)), cte(480)]
    s.pinta([s.ret(-114, -5, 2, 484)], s.fluxo('e', L, alc=20, perto=12, sig=13, P=10, O=3, semente=1, sem=[[(17, 30), (40, 30), (30, 190), (3, 190)]], alcance_y=3), 0); s.pinta([s.faixa('e', L[1], L[2])], s.tecido('e', L[1], L[2], sem=[[(22, -5), (36, -5), (17, 190), (3, 190)], [(64, -5), (90, -5), (68, 240), (46, 240)], [(113, -5), (160, -5), (160, 300), (91, 300)], [(-5, 200), (0, 170), (92, 214), (92, 300), (-5, 300)]], alc=112, liso=9, P=20, O=7, alcance_y=130, semente=2)); m = s.cor(20, 100, 1); pe = linha((-107, 425), (0, 434.6)); par = linha((-107, 217), (0, 257.4)); s.pinta([s.faixa('e', L[4], par)], s.tecido('e', L[4], par, modo='segue', alc=70, liso=7, limpa=16, P=12, O=4, alcance_y=12, semente=5), .3); s.pinta([s.faixa('e', desl(pe, -9), pe)], s.campo(s.cor(4, 422, 2), 3, 2), .3); s.pinta([s.faixa('e', pe, desl(pe, 7))], s.campo(s.cor(20, 442, 2), 1, 1), .3); s.pinta([[(-16, 22), (-10, 25), (-17, 170), (-24, 166)]], s.campo(m, 3, 2)); s.pinta([[(-74, -20), (-68, -18), (-76, 130), (-83, 126)]], s.campo(m, 3, 2))
    a, b = s.reta((595, 384), (638, 384)), s.reta((585, 412), (638, 419)); porta = [(478, -5), (606, -5), (478, 100), (478, 484), (592, 484), (592, 300), (572, 60)]
    s.pinta([s.ret(638, -5, 754, 484)], s.tecido('d', 0, a, sem=[[(478, -5), (606, -5), (572, 40), (592, 390), (478, 390)]], alc=158, liso=8, limpa=14, P=16, alcance_y=70, semente=2), 0); s.pinta([s.faixa('d', a, b)], s.campo(s.cor(625, 400, 4), 2.6, 1.6)); s.pinta([s.faixa('d', b, 484)], s.tecido('d', b, 484, modo='segue', H=80, alc=158, liso=8, limpa=10, P=14, alcance_y=40, semente=3)); lin = (228, 220, 166)
    for p in ([(638, 446.8), (754, 447.4)], [(638, 461), (700, 484)], [(638, 457.6), (708, 484)], [(676, 425), (754, 452)]): s.traco(p, 1.5, lin, 1, forca=.7, reto=True); s.pingos([(676, 100, 11, 0), (712, 210, 12, 0), (690, 320, 11, 0)], (196, 204, 120), .6, 2.4)
    # canto de um balcão baixo, igual ao da esquerda, em primeiro plano: a tigela do gato escorrega para trás dele
    pau, tampo = s.cor(625, 400, 4) * 0 + np.array((151, 139, 96)), np.array((30, 28, 32)); s.sombra([(640, 372), (754, 364), (754, 484), (640, 484)], .85, 5); s.pinta([[(638, 392), (754, 384), (754, 484), (638, 484)]], s.campo(pau, 2, 1.6), .4); s.pinta([[(638, 381), (754, 372), (754, 384), (638, 393)]], s.campo(tampo, 1.6, 1), .4)
    s.traco([(638, 381), (754, 372)], 2.2, (6, 6, 8), 1, reto=True); s.traco([(638, 393), (754, 384)], 2., (6, 6, 8), 1, reto=True); s.traco([(640.6, 380), (640.6, 486)], 2.2, (6, 6, 8), 1, reto=True)

def ante_room(s):
    L = [linha((0, 420), (110, 417.6)), linha((0, 435), (100, 432)), linha((0, 449), (158, 442)), linha((0, 459), (158, 450.6))]; s.usa(); porta = [(108, 172), (160, 172), (160, 440), (108, 440)]
    s.pinta([s.ret(-114, -5, 2, 484)], s.tecido('e', 140, L[0], sem=[porta], alc=158, liso=8, limpa=22, P=14, alcance_y=60, semente=1), 0); s.pinta([s.faixa('e', L[0], 484)], s.fluxo('e', L, alc=90, semente=2)); s.pinta([s.faixa('e', L[3], 484)], s.tecido('e', L[3], 484, modo='segue', H=44, P=17, O=6, alcance_y=2, alc=158, tom=False, semente=3))
    s.usa(JANELAS); s.copia([(50, -5), (165.6, -5), (165.6, 166), (150, 166), (146, 158), (50, 149)], -165, -20, 1, 1); s.copia([(50, 146), (150, 157), (150, 166), (50, 156)], -165, -20); s.usa()
    s.pinta([s.ret(-114, -30, 2, -20)], (0, 0, 0)); s.pingos([(-26, 200, 14, 0), (-60, 250, 14, 0), (-88, 190, 13, 0), (-44, 320, 15, 0), (-78, 370, 13, 0)], (240, 150, 60), .8, 3.4)
    R = [s.reta((500, 410), (638, 407)), s.reta((500, 418), (638, 414)), s.reta((500, 427), (638, 423)), s.reta((500, 432), (638, 429))]
    s.pinta([s.ret(638, -5, 754, 484)], s.tecido('d', 215, R[0], sem=[[(478, -5), (640, -5), (640, 222), (478, 205)]], alc=158, liso=8, limpa=22, P=14, alcance_y=60, semente=4), 0); s.pinta([s.faixa('d', R[0], 484)], s.fluxo('d', R, alc=90, semente=5)); s.pinta([s.faixa('d', R[3], 484)], s.tecido('d', R[3], 484, modo='segue', H=70, P=34, O=9, alcance_y=2, alc=158, tom=False, semente=6))
    s.usa(JANELAS); s.copia([(497, -60), (614, -60), (614, 222), (520, 206), (497, 206)], 141, 48, 1, .855); s.usa()
    s.iguala('e', 150, 418); s.iguala('d', 226, 400); lados_madeira.alto(s); lados_madeira.voluta(s); lados_madeira.coluna(s)
    s.pinta([[(-9.4, 461), (3, 460.4), (3, 484), (-9.4, 484)]], s.campo(s.cor(14, 463, 1), 2, 1), .5); lar = s.campo((176, 88, 42), 4, 2); s.traco([(-13, 471.2), (-7, 473), (-2, 472), (3, 470.4)], 2.3, lar, .8); s.traco([(-6, 472.8), (-1, 473), (3, 474.6)], 1.8, lar, .7)   # os dois riscos do tapete que a borda corta

def grao(s, x0, y0, x1, y1, lim=9., P=(9, 14)):
    """O grão de 1996 (só o miúdo, sem o tom) tirado dos trechos limpos deste retângulo do miolo e espalhado pelas laterais. Imagem 480×854 em volta de zero."""
    f = s.F[y0:y1, x0:x1]; g = np.stack([ndi.gaussian_filter(f[..., k], 3) for k in range(3)], -1); m = np.stack([ndi.median_filter(f[..., k], 13) for k in range(3)], -1); r = f - g; v = 3.2 * np.median(np.abs(r)) * 1.48; limpo = (np.abs(g - m).max(-1) < lim) & (np.abs(r).max(-1) < v) & (np.abs(ndi.gaussian_filter(r, (0, 2, 0))).max(-1) < v / 2.6) & (np.abs(ndi.gaussian_filter(r, (2, 0, 0))).max(-1) < v / 2.6); h, w = P
    c = np.argwhere(ndi.uniform_filter(limpo.astype(float), (h, w), origin=(-(h // 2), -(w // 2)))[:-h, :-w] > .995); assert len(c) > 20, len(c); j = np.outer(np.hanning(h + 2)[1:-1], np.hanning(w + 2)[1:-1])[..., None]; z = np.zeros((ALT + h, W + w, 3)); q = np.zeros((ALT + h, W + w, 1))
    for y in range(0, ALT, h // 2):
        for x in range(0, W, w // 2):
            if LADO + 4 < x < LADO + 636 - w: continue
            v, u = c[s.r.integers(len(c))]; z[y:y + h, x:x + w] += r[v:v + h, u:u + w] * j; q[y:y + h, x:x + w] += j ** 2
    return (z / np.sqrt(np.maximum(q, 1e-3)))[:ALT, :W].astype(np.float32)
def furnace(s):
    from lados_mato import cola
    par, esc, chao, rod = s.cor(15, 50, 3), s.cor(20, 5, 1), s.cor(60, 462, 3), s.cor(615, 440, 1); gp, gt = grao(s, 0, 22, 34, 108, 16., (8, 10)), grao(s, 0, 300, 145, 440)
    s.pinta([s.ret(-114, -5, 2, 484)], s.campo(par, 0, 1.6) + gp, 0); s.pinta([s.faixa('e', linha((0, 402), (100, 372)), 470)], s.campo(par * 1.03 + 6, 0, 2) + gp, 30); s.pinta([[(3, -5), (3, 9), (-30, -5)]], s.campo(esc, 3, 2)); s.pingos([(-24, 70, 15, 0), (-62, 130, 15, 0), (-92, 60, 15, 0), (-84, 230, 15, 0), (-98, 330, 14, 0)], par * .62, .8, 3.6)
    s.pinta([[(-114, 436), (-60, 420), (-60, 484), (-114, 484)]], s.campo(rod, 3, 2)); s.pinta([s.faixa('e', linha((-114, 452), (0, 447)), 484)], s.campo(chao, 3.4, 4)); s.pinta([[(-114, 452), (-60, 436), (-60, 484), (-114, 484)]], s.campo(chao, 3.4, 4)); cola(s, 'e', 10, 100, some=16, alto=8)
    # a chaminé: tijolo liso na cor de 1996, os rejuntes seguindo os medidos na borda e o fim da face clara, salpicado
    beira = curva([(3, 110.3), (-7, 121.6), (-17, 132.4), (-32, 151.4), (-48, 186), (-60, 230), (-68, 290), (-72, 360), (-74, 466)]); corpo = [np.vstack([beira, [[-60, 463], [3, 446.4]]])]; x = np.arange(W) + .5 - LADO; y = np.arange(ALT)[:, None] + .5
    pele = np.stack([np.interp(y, [110, 150, 250, 340, 445], v) for v in ((107, 107, 104, 107, 104), (114, 115, 111, 115, 112), (101, 102, 98, 102, 100))], -1); luz = np.array((158, 140, 116)); n = s.ruido(.75); d = x[None] - (1 - .29 * (y - 262))
    m = np.clip((np.clip(1.2 + np.minimum(d / 3, 1.5) - np.clip((y - 264) / 9, 0, None), -4, 3) + n * .9) * 1.6, 0, 1) * (y > 252) * np.clip(d / 2 + 1, 0, 1); s.pinta(corpo, (pele * (1 - m[..., None]) + luz * m[..., None]) * (s.campo((100, 100, 100), 0, 1.4) / 100) + gt, .5); J = np.array((82, 90, 76))
    F = [(135.1, -.14, 2.4), (156.8, -.1, 2.2), (164.1, -.15, 2.4), (184.2, -.06, 2.6), (206.7, -.1, 2.4), (225, -.04, 2.4), (251, -.02, 2.6), (297.4, -.2, 3.4), (311.2, -.14, 2.4), (321, -.05, 2.8), (328.6, .05, 2.2), (345.6, 0, 2.4), (359.6, -.02, 3.4), (400.8, -.05, 3.2), (413.4, 0, 3), (430.8, -.02, 2.4)]; bx = lambda v: float(np.interp(v, beira[:, 1], beira[:, 0])); alt = []
    for k, (y0, inc, l) in enumerate(F):                    # cada fiada treme um pouco, como à mão
        f = lambda q, y0=y0, inc=inc: y0 + inc * q; fim = next((q for q in np.arange(0, -80, -.5) if q < bx(f(q)) + 1), -72); X = np.linspace(2, fim, 7); Y = np.array([f(q) for q in X]) + np.r_[0, 0, s.r.normal(0, .35, 5)]; s.traco(list(zip(X, Y)), l, s.campo(J, 2, 2) + gt * .6, .9, .45, .95); alt.append((f, fim))
    T = [(-9,), (), (), (-20,), (-34,), (-12, -44), (-30,), (-52,), (-18, -50), (-34,), (-60, -10), (-26, -56), (-14, -46), (-36,), (-58, -8)]; T = dict(enumerate(T))
    for k in range(len(F) - 1):
        for q in T[k]:
            c, i = alt[k][0](q), alt[k + 1][0](q); v = (i - c) * (.24 if k < 6 else .05 + .12 * s.r.random())
            if q - v > bx(i) + 3: s.traco([(q, c), (q - v * .4 + s.r.normal(0, .3), (c + i) / 2), (q - v, i - .4)], 2. + .5 * s.r.random(), s.campo(J, 2, 2) + gt * .6, .7, .45, .9)
    s.traco(beira, 4.5, s.campo(np.array((78, 86, 72)), 2, 2) + gt * .5, .95, .5, .95, reto=True)
    R = [s.reta(p, q) for p, q in (((490, 8), (600, -28)), ((482, 57), (638, 7)), ((482, 92), (638, 53)), ((482, 122), (638, 74)))] + [s.reta((618, 411), (638, 415.6)), s.reta((615, 428), (638, 436)), cte(484)]
    s.pinta([s.ret(638, -5, 754, 484)], s.fluxo('d', R, alc=24, perto=12, P=12, O=4, semente=3), 0); s.pinta([s.faixa('d', R[3], R[4])], s.tecido('d', R[3], R[4], sem=[[(478, 100), (622, 100), (622, 484), (478, 484)]], alc=60, liso=8, grao=4., perto=30, alto=26)); s.pinta([s.faixa('d', R[5], 484)], s.tecido('d', R[5], 484, modo='segue', H=70, alc=130, liso=8, grao=3.4, perto=30)); s.pingos([(676, 130, 16, 0), (716, 230, 16, 0), (690, 330, 15, 0), (735, 150, 15, 0)], s.cor(630, 130, 1) * .62, .8, 3.6); s.pingos([(682, 462, 14, 86), (722, 472, 13, 84)], (150, 60, 36), .7, 2.6)
    cola(s, 'e', 120, 248, some=7, alto=2.5); cola(s, 'e', 302, 444, some=7, alto=2.5)

def game_room(s):
    a, b, r = linha((0, 50.9), (130, 74)), linha((0, 296), (10, 295.4)), linha((0, 306.4), (20, 301)); lil = s.tecido('e', a, b, sem=[[(3, 130), (160, 130), (160, 400), (9, 400)], [(100, -5), (160, -5), (160, 484), (128, 484)]], alc=130, liso=8, limpa=9, P=14, alcance_y=80, semente=1, perto=20)
    s.pinta([s.ret(-114, -5, 2, 484)], lil, 0); s.pinta([s.faixa('e', -5, a)], s.campo(s.cor(8, 24, 5), .9, 1.6)); lin = (52, 34, 70); s.traco([(3, float(a(3))), (-114, float(a(-114)))], 2.4, lin, 1, .5, .9, reto=True); s.pingos([(-24, 14, 14, 80), (-58, 26, 13, 78), (-82, 6, 14, 80)], (104, 96, 116), .7, 2.6); s.pingos([(-20, 110, 16, 0), (-48, 170, 15, 0), (-80, 120, 15, 0), (-66, 250, 14, 0), (-96, 220, 13, 0)], (120, 72, 140), .7, 2.8); s.cola('e', 0, 48, some=40, alto=5)
    s.pinta([s.faixa('e', lambda x: b(x) - .2 * np.asarray(x, float) * -.6, 484)], s.campo(s.cor(4, 301, 1), 1.2, 1.6)); r = linha((-107, 324), (0, 306.6)); s.pinta([s.faixa('e', r, 484)], s.fluxo('e', [r, linha((0, 325), (60, 316)), linha((0, 340), (110, 324)), linha((0, 380), (158, 342)), linha((0, 430), (158, 394))], alc=60, perto=20, semente=2, P=20, sem=[[(16, 280), (160, 270), (160, 316), (16, 305)]]))
    s.usa(); R = [cte(299), s.reta((600, 301), (638, 301.6)), s.reta((600, 320), (638, 321.4))]; s.pinta([s.ret(638, -5, 754, 484)], s.fluxo('d', R, alc=44, semente=3, limpa=20, alcance_y=5, sem=[[(560, 318), (645, 318), (645, 484), (560, 484)]]), 0)
    s.pinta([s.faixa('d', R[2], 484)], s.tecido('d', R[2], 484, modo='segue', H=170, alc=50, liso=8, grao=1.6, limpa=10, perto=20)); s.pingos([(722, 60, 14, 0), (735, 150, 14, 0), (716, 230, 13, 0)], (58, 60, 92), .8, 3)
    for p in ([(638, 361), (656, 346), (676, 331)], [(638, 381.5), (668, 356), (700, 334)], [(638, 404.5), (662, 384), (700, 356), (754, 324)], [(690, 452), (724, 422), (754, 398)]): s.traco(p, 1.8, (44, 52, 56), .8, .5, .8)

def laundry(s):
    a = s.reta((2, 426), (120, 389)); fora = [[(78, -5), (160, -5), (160, 120), (90, 6)], [(78, 104), (136, 104), (136, 202), (78, 202)], [(134, 220), (160, 220), (160, 400), (134, 400)]]
    s.pinta([s.ret(-114, -5, 2, 484)], s.tecido('e', 0, a, sem=fora, alc=158, liso=8, limpa=16, P=16, alcance_y=70, semente=1), 0); piso = lambda l, A, k: s.tecido(l, A, 484, modo='segue', H=110, alc=110, liso=9, limpa=12, P=12, alcance_y=40, semente=k); s.pinta([s.faixa('e', a, 484)], piso('e', a, 2)); lin, tufo = (200, 214, 162), (190, 184, 70)
    for p in ([(3, 453.6), (-114, 455)], [(3, 458), (-60, 484)], [(-60, 446.5), (-114, 474)]): s.traco(p, 2.2, lin, 1, forca=.8, reto=True)
    s.pingos([(-30, 470, 11, 90), (-84, 466, 11, 90)], tufo, .8, 3); s.pingos([(-20, 44, 15, 0), (-52, 120, 15, 0), (-86, 60, 14, 0), (-40, 350, 14, 0), (-78, 390, 14, 0), (-94, 330, 13, 0)], (190, 202, 206), .8, 3.6)
    a, b = s.reta((625, 409.6), (638, 413)), s.reta((615, 428), (638, 436)); s.pinta([s.ret(638, -5, 754, 484)], s.tecido('d', 0, a, sem=[[(478, -5), (640, -5), (640, 20), (478, 140)], [(478, 100), (622, 100), (622, 484), (478, 484)]], alc=60, liso=8, grao=3., perto=14), 0); s.pinta([s.faixa('d', a, b)], s.campo(s.cor(632, 424, 2), 2, 1.4)); s.pinta([s.faixa('d', b, 484)], piso('d', b, 4))
    s.traco([(638, 451.4), (680, 451.6)], 2.2, lin, 1, forca=.8, reto=True); s.traco([(638, 477), (650, 484)], 2.2, lin, 1, forca=.8, reto=True); s.pingos([(690, 470, 12, 90), (728, 464, 11, 90)], tufo, .8, 3); s.pingos([(672, 60, 15, 0), (706, 150, 15, 0), (735, 90, 14, 0), (684, 270, 15, 0), (722, 330, 14, 0)], (188, 206, 206), .8, 3.6)

def pool(s):
    a, b = s.reta((2, 434), (110, 394)), s.reta((612, 440), (638, 448)); s.pinta([s.ret(-114, -5, 2, 484)], s.tecido('e', 0, a, sem=[[(100, -5), (160, -5), (160, 90)], [(74, 110), (126, 110), (126, 222), (74, 222)], [(124, 190), (160, 190), (160, 400), (124, 400)]], alc=158, liso=8, limpa=14, P=16, alcance_y=70, semente=1), 0)
    s.pinta([s.faixa('e', a, 484)], s.tecido('e', a, 484, modo='segue', H=96, P=26, O=8, alcance_y=30, alc=130, tom=False, semente=2, sem=[[(76, 380), (160, 380), (160, 426), (76, 426)]])); s.pingos([(-24, 60, 14, 0), (-60, 150, 14, 0), (-88, 80, 14, 0), (-36, 280, 14, 0), (-80, 330, 14, 0)], (218, 214, 134), .8, 3.8)
    s.pinta([s.ret(638, -5, 754, 484)], s.tecido('d', 0, b, sem=[[(478, -5), (512, -5), (478, 60)], [(478, 140), (616, 140), (616, 484), (478, 484)]], alc=60, liso=8, limpa=14, P=12, alcance_y=70, semente=3, perto=16), 0); s.pinta([s.faixa('d', b, 484)], s.tecido('d', b, 484, modo='segue', H=60, P=22, O=7, alcance_y=20, alc=150, tom=False, semente=4, sem=[[(478, 380), (612, 380), (612, 442), (478, 410)]])); s.pingos([(676, 90, 15, 0), (712, 190, 14, 0), (735, 100, 14, 0), (690, 300, 14, 0), (728, 370, 14, 0)], (218, 214, 134), .8, 3.8)

def green_house(s):
    verde = s.tecido('e', 0, 420, sem=[[(112, -5), (160, -5), (160, 100), (112, 30)], [(-5, 312), (160, 312), (160, 484), (-5, 484)]], alc=150, liso=9, limpa=16, P=16, alcance_y=90, semente=1); s.pinta([s.ret(-114, -5, 2, 484)], verde, 0); cinza = s.cor(60, 400, 1) * 0 + np.array((112, 110, 104)); a = s.reta((2, 411), (100, 402))
    s.pinta([[(3, 372), (-8, 384), (-20, 362), (-30, 392), (-52, 344), (-60, 380), (-84, 350), (-96, 372), (-114, 340), (-114, 430), (3, 414)]], s.campo(cinza, 3, 4), .5); s.pinta([s.faixa('e', a, 484)], s.tecido('e', a, 484, modo='segue', H=80, alc=130, liso=9, limpa=14, P=14, alcance_y=30, semente=2)); s.pingos([(-20, 436, 14, 84), (-62, 450, 14, 82), (-92, 436, 12, 84)], (170, 116, 84), .8, 3)
    s.pinta([s.ret(638, -5, 754, 484)], s.tecido('d', 0, 400, sem=[[(478, -5), (608, -5), (608, 60), (478, 60)], [(478, 352), (640, 352), (640, 484), (478, 484)], [(478, 60), (500, 60), (500, 300), (478, 300)]], alc=150, liso=9, limpa=16, P=16, alcance_y=90, semente=3), 0)
    s.pinta([[(638, 407), (656, 424), (668, 384), (690, 414), (700, 372), (722, 398), (734, 362), (754, 392), (754, 484), (638, 484)]], s.campo(s.cor(625, 440, 4), 3, 4), .5)

def ponto_a_ponto(a, Y, X): return np.stack([ndi.map_coordinates(a[..., k], [Y - .5, X - .5], order=1, mode='nearest') for k in range(3)], -1)
def lab_game(s):
    from lados_mato import enxerta, melhor, lado_todo
    X, Y = np.meshgrid(np.arange(640) + .5, np.arange(ALT) + .5); w = (np.clip((X - 631.5) / 5, 0, 1) * np.clip((Y - 396) / 14, 0, 1) * np.clip((474 - Y) / 14, 0, 1))[..., None]
    s.F = s.F * (1 - w) + ponto_a_ponto(s.F, Y, np.minimum(X, 2 * 631.5 - X)) * w; s.a[:, LADO:LADO + 640] = s.F   # fiapo na última coluna, y 400–470: sai daqui e do fundo (fundos_mao)
    F = s.F.copy()                                           # as manchas que tocam a borda saem da conta do tom, e depois cada uma ganha a outra metade
    for l, L in (('e', ((258, 26), (320, 14))), ('d', ((85, 20), (290, 34)))):
        c = slice(0, 20) if l == 'e' else slice(-20, None)
        for y, m in L: a, b = y - m, min(y + m, ALT - 1); q = np.linspace(0, 1, b - a)[:, None, None]; s.F[a:b, c] = F[a - 6:a, c].mean(0) * (1 - q) + F[b - 2:b + 4, c].mean(0) * q
        x0, vira, dy = melhor(s, l, (312, 585), (0, -14, 14)); s.pinta([lado_todo(s, l)], enxerta(s, l, x0, dy, vira, some=36), 0)
    s.F[:] = F; X, Y = np.meshgrid(np.arange(W) + .5 - LADO, np.arange(ALT) + .5)
    for l, x, y, a, b in (('e', 4, 258, 26, 24), ('e', 0, 319, 12, 14), ('d', 639, 85, 20, 20), ('d', 628, 289, 34, 32)):   # a metade que falta é a outra, virada em torno do centro da mancha; o centro é o que melhor casa a coluna da beira
        e = 0. if l == 'e' else 640.; d = .5 if l == 'e' else -.5; v = np.arange(y - b * .7, y + b * .7); alvo = ponto_a_ponto(F, v, np.full(len(v), e + d)); f = lambda p: np.abs(ponto_a_ponto(F, 2 * p[1] - v, np.full(len(v), 2 * p[0] - e + d)) - alvo).mean()
        cx, cy = min(((p, q) for p in np.arange(x - 4, x + 4.1, .5) if (p >= 0 if l == 'e' else p <= 640) for q in np.arange(y - 5, y + 5.1, .5)), key=f)
        q = ponto_a_ponto(F, Y if y == 85 else 2 * cy - Y, 1280 - X if y == 85 else 2 * cx - X); m = np.clip(1.7 - 1.7 * np.hypot((X - cx) / a, (Y - cy) / b), 0, 1); m = (m * m * (3 - 2 * m) * ((X < 0) if l == 'e' else (X > 640)))[..., None]; s.a = s.a * (1 - m) + q * m

JANELAS = [282, 300, 323, 302, 325, 333, 335, 346]   # vidro das janelas da Ante Room
SALAS = dict(foyer=foyer, bathroom=bathroom, bedroom=bedroom, **{'hall-1': hall_1, 'hall-2': hall_2, 'hall-3': hall_3, 'lab-closet': lab_closet, 'hall-closet': hall_closet,
    'bedroom-1-closet': bedroom_1_closet, 'bedroom-2-closet': bedroom_2_closet, 'bedroom-2': bedroom_2, 'library': library, 'trophy-room': trophy_room, 'dining-room': dining_room, 'kitchen': kitchen,
    'ante-room': ante_room, 'furnace': furnace, 'game-room': game_room, 'laundry': laundry, 'pool': pool, 'green-house': green_house, 'lab-game': lab_game})
import lados_cenas
lados_cenas.MONT = montante; SALAS.update(lados_cenas.CENAS)
from lados_fino import sala
def faz(a): n, sai = a; s = sala(n); SALAS[n](s); s.imagem().save(f'{sai}/{n}.png'); return n
if __name__ == '__main__':
    sai, *L = sys.argv[1:]; os.makedirs(sai, exist_ok=True)
    with Pool(4) as p: print(p.map(faz, [(n, sai) for n in L or SALAS], 1))
