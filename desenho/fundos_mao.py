"""O que o ampliador errou nos cenários, consertado à mão. Coordenadas em pontos de 1996 (640×480), canto de cima à esquerda.
Uso: fundos_mao.py PASTA_DOS_FUNDOS [cena …]. Lê <pasta>/ampliador-g.webp (na primeira vez, guarda ali o fundo-g do ampliador) e grava fundo-g.webp e fundo-p.webp; repetir dá o mesmo resultado.
Se fundos4k.py refizer uma cena daqui, apague o ampliador-g.webp dela antes de rodar de novo."""
import sys, os, shutil
import numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
from multiprocessing import Pool
from recorta import RAIZ
E, W, H = 4.5, 2880, 2160
TUDO = [(0, 0), (640, 0), (640, 480), (0, 480)]
cx = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
borra = lambda a, s: np.stack([ndi.gaussian_filter(a[..., k], s, mode='nearest') for k in range(3)], -1)

def _area(P, borda=0.):
    im = Image.new('L', (W * 2, H * 2)); ImageDraw.Draw(im).polygon([(x * E * 2, y * E * 2) for x, y in P], 255); m = np.asarray(im.reduce(2), np.float32) / 255
    return ndi.gaussian_filter(m, borda * E, mode='nearest') if borda else m
def _linha(P, g, borda=0.):
    im = Image.new('L', (W * 2, H * 2)); d = ImageDraw.Draw(im); L = [(x * E * 2, y * E * 2) for x, y in P]; r = g * E; d.line(L, 255, max(int(round(2 * r)), 1), 'curve')
    for x, y in L: d.ellipse((x - r, y - r, x + r, y + r), 255)
    m = np.asarray(im.reduce(2), np.float32) / 255; return ndi.gaussian_filter(m, borda * E) if borda else m

def de1996(P, forca=1., borda=.5, linha=None):
    """Volta ao desenho de 1996, ampliado macio, dentro da área (ou ao longo da linha de largura dada): onde ele é fora de foco ou quase liso, o ampliador inventou."""
    def f(a, o): m = (_area(P, borda) if linha is None else _linha(P, linha, borda))[..., None] * forca; return a * (1 - m) + o * m
    return f
def remenda(P, g, dx, dy):
    """Risco que não existe em 1996: leva o grão do lado (dx, dy) com o tom de 1996."""
    def f(a, o):
        m = _linha(P, g, .3)[..., None]; v = np.roll(a, (-round(dy * E), -round(dx * E)), (0, 1)); return a * (1 - m) + (borra(o, 1.5 * E) + v - borra(v, 1.5 * E)) * m
    return f
def traco(P, g, cor, forca=1.):
    def f(a, o): m = _linha(P, g, .08)[..., None] * forca; return a * (1 - m) + np.array(cor, np.float32) * m
    return f
def cheio(P, cor):
    def f(a, o): m = _area(P, .08)[..., None]; return a * (1 - m) + np.array(cor, np.float32) * m
    return f
def liso(lim=1):
    """Onde 1996 é uma cor só (5×5 pontos sem variar mais que lim), o novo também é."""
    def f(a, o):
        o1 = np.stack([np.asarray(Image.fromarray(o[..., k]).resize((640, 480), Image.BOX)) for k in range(3)], -1); v = (ndi.maximum_filter(o1, (5, 5, 1)) - ndi.minimum_filter(o1, (5, 5, 1))).max(-1)
        m = np.asarray(Image.fromarray((v <= lim).astype(np.float32)).resize((W, H), Image.BILINEAR))[..., None]; return a * (1 - m) + o * m
    return f

def canto_claro(y0, y1, eixo, ate):
    """Vazamento claro na beira esquerda, que é do disco: na tela larga cai no meio da imagem. A beira recebe o outro lado da mancha escura que está ali, espelhado em x = eixo."""
    def f(a, o):
        x, y = (np.arange(W) + .5) / E, (np.arange(H) + .5) / E; m = np.clip((ate + 1.2 - x) / 2.4, 0, 1)[None] * (np.clip((y - y0) / 6, 0, 1) * np.clip((y1 - y) / 6, 0, 1))[:, None]; k = np.clip(np.round(2 * eixo * E - 1 - np.arange(W)), 0, W - 1).astype(int); return a * (1 - m[..., None]) + a[:, k] * m[..., None]
    return f

def beira_direita(de, y0=-9, y1=489, dx=.4, dy=.5):
    """Última coluna de 1996 de outra cor: era o canto da tela e na tela larga vira um risco em pé na emenda. De x = de em diante entra o que está logo antes, espelhado."""
    def f(a, o):
        x, y = (np.arange(W) + .5) / E, (np.arange(H) + .5) / E; m = np.clip((x - de) / dx + .5, 0, 1)[None] * (np.clip((y - y0) / dy, 0, 1) * np.clip((y1 - y) / dy, 0, 1))[:, None]; k = np.where(x > de - dx / 2, np.round(2 * (de - dx / 2) * E - 1 - np.arange(W)), np.arange(W)).clip(0, W - 1).astype(int); return a * (1 - m[..., None]) + a[:, k] * m[..., None]
    return f
def beira_esquerda(ate, y0=-9, y1=489):
    f = beira_direita(640 - ate, y0, y1); return lambda a, o: f(a[:, ::-1], o)[:, ::-1]

OLIVA = (187, 187, 125)
MAO = {   # cena: [(o que estava errado, conserto), …]
 **{n: [('clarão do disco na beira esquerda, no alto, x 0–8', canto_claro(-9, 72, 8.8, 7.6)), ('idem, embaixo', canto_claro(425, 489, 13, 10.5))] for n in ('intro-sc-u', 'intro-sc-s', 'intro-drod-closeup')},
 'hall-2': [('risco amarelo na última coluna, 639,(386–396)', beira_direita(638.3, 385, 396.4))],
 'lab-closet-closeup': [('última coluna preta de alto a baixo, x 639', beira_direita(637.6)), ('contorno esquerdo do clipe da caneta virou uma bolinha clara em 268,267', traco([(269.2, 263.6), (267.8, 266.2), (266.3, 269.6), (264.7, 273.8)], 1.15, (6, 5, 8)))],
 'lab-game': [('fundo fora de foco da direita ganhou bolhas de borda dura (608,93; 574,200; 558,59)', de1996([(318, 0), (640, 0), (640, 480), (318, 480)], 1, 2)), ('resto de mancha na última coluna, 636–640,(400–476)', beira_direita(634, 396, 474, 5, 14))],
 'outro-sc-25': [('risco claro na primeira coluna da parede, x 0–1', beira_esquerda(1.9, -9, 352))],
 'game-room': [('tique claro na primeira coluna, 0,(324–332)', beira_esquerda(1.8, 322, 334))],
 'hall-1': [('risco que não existe na parede, 288,(254–345)', remenda([(288.2, 254), (288.3, 300), (289.2, 346)], 2, 6, 0)), ('risco que não existe, 314,(183–217)', remenda([(315.4, 183), (314.4, 192), (315.4, 217)], 2, -5, 0))],
 'intro-sc-b': [('céu fora de foco ganhou areia e fiapos, sobretudo de x = 220 em diante', de1996(TUDO, .88, 0))],
 'intro-sc-c': [('risco diagonal que não existe no céu, 316–363,(157–150)', remenda([(314, 157), (331, 155.3), (346, 152.9), (364, 149.8)], 2.6, 0, -5))],
 'intro-sc-f': [('árvores fora de foco ganharam contorno duro, dentes e fiapos (75,446; 180,388; 33,302)', de1996(TUDO, .88, 0))],
 'intro-sc-h': [('preto liso ganhou riscos', liso())],
 'intro-sc-p': [('preto liso ganhou riscos, x > 222', liso())],
 'final': [('cinza liso ganhou riscos', liso())],
 'greenhouse-closeup': [('verde liso do fundo ganhou rabiscos quase invisíveis', liso())],
 'intro-sc-k': [('borda direita do mostrador dobrada, com fio branco no meio, 455,205', traco([(458.8, 197.8), (456.3, 205.5), (453, 216), (451.5, 221.5)], 1.3, (14, 16, 16))),
                ('falhas brancas no contorno da tela, 366–388,(425–470)', de1996([(392, 421.3), (386, 427), (377.7, 439), (371.4, 451), (367.3, 463), (364.6, 474)], .75, .4, 2.6)),
                ('o mesmo contorno, refeito', traco([(396, 419), (391.5, 421.6), (385.6, 427), (377.2, 439), (370.9, 451), (366.8, 463), (364.3, 474), (363.4, 480)], 1.25, (8, 8, 8)))],
 'intro-lab-wide': [('fecho do baú, preto em 1996, saiu roxo, 442,187', cheio([(439.9, 187.9), (444.7, 184.9), (445.3, 186.8), (444.3, 187.6), (440.9, 189)], (9, 10, 11)))],
 'hall-closet': [('arco quase apagado de 1996 virou risco forte, 87,304', de1996([(79, 315), (83.5, 308.5), (86.8, 304), (89, 302.8), (91.4, 304.5), (94, 311)], .9, .5, 3)),
                 ('friso verde do rodapé virou duas linhas, 235–301,393', cheio([(234, 393.1), (301.2, 392), (301.2, 393.7), (234, 394.6)], OLIVA)),
                 ('mancha do chão virou folha com nervuras, 266,410', de1996([(252, 410), (284, 407), (284, 419), (252, 419)], .92, .5))],
 'bedroom-2-closeup': [('manchas fora de foco ganharam fiapos no quadro todo (548,405; 465,329; 477,116)', de1996(TUDO, .85, 0))],
 'bathroom': [('pontilhado claro na última coluna do piso, 639', beira_direita(638.2, 402, 489)), ('tira parda no piso, 0–5', beira_esquerda(5.2, 452, 489)), ('pontinhos amarelos fortes sob a barra, 105–165,(328–365)', de1996([(105, 330), (120, 330), (122, 328), (139, 340), (141, 347), (151, 347), (153, 338), (165, 338), (165, 365), (105, 365)], .55, .8))],
 'ante-room': [('tira rosada na primeira coluna da parede, que era o canto da tela, x 0–2,(150–417)', beira_esquerda(2.8, 150, 417)), 
   ('a mísula da esquerda é cortada pela tela de 1996: fecha a volta do caracol que começa na lateral, x 0–3,(72–85)', cheio([(-1, 72.6), (1.2, 73.3), (2.5, 76.4), (2.6, 80.2), (1.6, 83.4), (-1, 85.2)], (174, 121, 206))), ('idem, o traço', traco([(-.6, 75), (.7, 75.8), (1.5, 77.6), (1.6, 80), (1, 82), (-.6, 83.1)], 1.5, (88, 66, 106))),
   *[('idem, o contorno da base clareia aos poucos', traco([(x, 139 + .152 * x), (x + 2.1, 139.3 + .152 * x)], 2.9, (88, 66, 106), round(1 - x / 16, 2))) for x in range(0, 16, 2)], ('o saguão visto pela porta, fora de foco, saiu recortado e pontilhado, 113–226,(178–428)', de1996([(114, 230), (119, 214.5), (128, 199.5), (139, 189.5), (151, 182.5), (166, 178.5), (182, 178), (197, 182), (209, 193), (216.5, 206), (220.5, 220), (224, 240), (225, 260), (225, 424), (114, 428)], .75, .5))],
 'dining-room-closeup': [('parede macia ganhou furinhos no quadro todo', de1996(TUDO, .5, 0))],
 'kitchen': [('salpicado do tampo da pia virou veias, 259–477,(315–333)', de1996([(260, 315.2), (476.5, 328.4), (476, 333.2), (260, 325.8)], .65, .3)),
             ('salpicado do tampo da esquerda virou veias, 0–133,(259–341)', de1996([(0, 259.5), (132.6, 334), (132.6, 340), (0, 273.3)], .65, .3)),
             ('furinhos fortes na parede em volta da pia, 258–312 e 350–470', de1996([(258, 282), (312, 284), (312, 313), (258, 310)], .5, 1)), ('idem', de1996([(350, 284), (380, 284), (380, 268), (470, 268), (470, 324), (350, 316)], .5, 1))],
 'laundry': [('risquinho amarelo ao lado do cinza virou borrão, 554,210', traco([(554.5, 207.6), (554.5, 212.4)], 1, (212, 198, 64), .9)),
             ('quatro pingos beges no alto da parede branca saíram vermelhos, 285–318,142', de1996(cx(283, 141.4, 292.5, 144), 1, .25)), ('idem', de1996(cx(311, 141.4, 319, 144), 1, .25))],
 'pool': [('dois riscos quase apagados no topo do nicho saíram escuros, 105,127 e 110,132', de1996([(99.3, 125.3), (105, 125.3), (109.2, 128.3), (109.2, 130), (99.3, 129.3)], .85, .35)), ('idem', de1996([(105.2, 130.6), (110, 130.6), (113.8, 132.8), (113.8, 134.4), (105.2, 133.3)], .85, .35)),
          ('tracinho que não existe na borda do nicho, 120,143', de1996(cx(118, 141.4, 121.4, 144.6), .9, .3))],
}

def um(a):
    F, n = a; p = f'{F}/{n}'; g = p + '/ampliador-g.webp'
    if not os.path.exists(g): shutil.copy2(p + '/fundo-g.webp', g)
    o = np.asarray(Image.open(f'{RAIZ}/cenas/{n}/fundo.webp').convert('RGB'), np.float32); o = np.stack([np.asarray(Image.fromarray(o[..., k]).resize((W, H), Image.BICUBIC)) for k in range(3)], -1).clip(0, 255)
    k = np.asarray(Image.open(g).convert('RGB'), np.float32); r = k
    for _, f in MAO[n]: r = f(r, o)
    im = Image.fromarray(r.clip(0, 255).round().astype(np.uint8))
    for q, z in (('g', im), ('p', im.resize((1440, 1080), Image.LANCZOS))): z.save(f'{p}/.novo-{q}.webp', quality=90, method=4); os.replace(f'{p}/.novo-{q}.webp', f'{p}/fundo-{q}.webp')
    return n, round(float((np.abs(r - k).max(-1) > 6).mean() * 100), 2)

if __name__ == '__main__':
    F, *L = sys.argv[1:]
    with Pool(int(os.environ.get('CC_JUNTOS', 3))) as p:
        for n, m in p.imap_unordered(um, [(F, n) for n in L or MAO]): print(n, f'{m}% do quadro mudou', flush=True)
