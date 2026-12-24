"""Peças pequenas desenhadas de novo, à mão (23/12/2026): onde o ampliador derreteu bocas e corpos miúdos.
Onde 1996 só tem um borrão de poucos pontos, vale a intenção do animador, não o ponto: a mesma pose, a mesma expressão e o mesmo tamanho, com forma de boca, mão e roupa de verdade.
Cada cena tem o seu arquivo em tracos/<pasta da cena>.py, com D = {desenho: nova(…) ou por_cima(…)}. Tudo em pontos do palco (o que o disco diz em midia.json), para as peças da mesma pose combinarem.
Quem chama é o fim do `retoca` do amplo_mao.py, com refaz(cena, desenho, u, o), por último."""
import importlib.util, functools, os
import numpy as np
from recorta import MIDIA
from amplo_consertos import PELE, OLHO, elipse, forma
from amplo_nariz import risca as _risca
from amplo_olhos import solta, pinta
from amplo_carta import carta, aumenta
def risca(t, P, g): _risca(t, np.asarray(P, float) - t.o, g)          # a de lá conta do canto da peça
PRETO, ESCURO, LINGUA, DENTE, AZUL, CALCAO = (0, 0, 0), (104, 16, 58), (236, 84, 190), (250, 250, 240), (98, 168, 248), (0, 0, 120)

def reta(*P): return np.array(P, float)
def liso(*P): return solta(P)
def junta(*L): return np.concatenate([np.asarray(p, float).reshape(-1, 2) for p in L])

def _faz(limpa, cheio, tr):
    def f(u, canto):
        from amplo_mao import Tela
        t = Tela(u, canto)
        if limpa is None: t.u = np.zeros_like(t.u)
        for P in limpa or (): t.u = t.u * (1 - forma(t, P))
        for P, c in cheio: pinta(t, forma(t, P), c)
        for P, g in tr: risca(t, P, g)
        return t.u.astype(np.float32)
    return f
def nova(cheio, tr): return _faz(None, cheio, tr)                      # a peça inteira de novo: cheio = [(forma, cor)], do fundo para a frente; tr = [(curva, grossura)]
def por_cima(cheio=(), tr=(), limpa=()): return _faz(limpa, cheio, tr)  # só um pedaço; limpa = formas que ficam transparentes antes

def boca(perfil, queixo, volta, dentro=None, cor=ESCURO, lingua=None, dentes=(), extra=(), beira=(), g=.72, gi=.55, gd=.38, vao=()):
    """Boca de lado. perfil = do nariz à ponta do lábio de cima; queixo = da ponta do lábio de baixo, pela frente do queixo, até o pescoço; volta = o lado de dentro, sem linha, por onde a pele emenda no rosto.
    dentro = contorno da boca aberta (cor = o fundo); lingua = forma, cortada pela boca; dentes = riscos entre os dentes; extra = [(forma, cor)]; beira = [(curva, grossura)] a mais (linha da boca, prega). vao = curva do lábio de cima ao de baixo por onde o rosto acaba, na boca aberta de lado (a mesma que fecha o `dentro`), para a pele não sobrar na frente."""
    A, B = liso(*perfil), liso(*queixo); C = [(junta(A, liso(*vao) if len(vao) else (), B, volta), PELE), *extra]; T = [(A, g), (B, g)]
    def f(u, canto):
        from amplo_mao import Tela
        t = Tela(np.zeros_like(u), canto)
        for P, c in C: pinta(t, forma(t, P), c)
        if dentro is not None:
            m = forma(t, dentro); pinta(t, m, cor)
            if lingua is not None: pinta(t, np.minimum(m, forma(t, lingua)), LINGUA)
            for d in dentes: risca(t, d, gd)
            risca(t, dentro, gi)
        for P, q in (*T, *beira): risca(t, P, q)
        return t.u.astype(np.float32)
    return f

@functools.cache
def _cena(c):
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tracos', MIDIA['cenas'][c]['pasta'] + '.py')
    if not os.path.exists(p): return {}
    s = importlib.util.spec_from_file_location('tracos_' + MIDIA['cenas'][c]['pasta'].replace('-', '_'), p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    from amplo_folhas import unicos
    N, U = MIDIA['cenas'][c]['desenhos'], unicos(c); R = {}      # desenho repetido na cena: o pacote guarda um só, então o risco vale para o que foi guardado, no lugar dele
    for i, f in m.D.items(): k = U[i]; dx, dy = N[i][5] - N[k][5], N[i][6] - N[k][6]; R[k] = f if k == i else (lambda u, canto, f=f, dx=dx, dy=dy: f(u, (canto[0] + dx, canto[1] + dy)))
    return R

def igual(cena, i):
    """A mesma peça, ponto a ponto, já desenhada em outra cena."""
    d = MIDIA['cenas'][cena]['desenhos'][i]; return lambda u, canto: _cena(cena)[i](u, (d[5], d[6]))

BORDA = 3
def borda(c, i):
    """Quantos pontos a peça redesenhada pode passar da caixa de 1996 de cada lado (dentro da folga de 4)."""
    return BORDA if i in _cena(c) else 0

def refaz(c, i, u, o):
    f = _cena(c).get(i); d = MIDIA['cenas'][c]['desenhos'][i]
    return f(u, (d[5], d[6])) if f else u
