"""Hand redraws of small sprites with distorted mouths and bodies (23 Dec 2026).
Where the original is only a few blurred pixels, preserve the animator's pose, expression and scale while
giving mouths, hands and clothing clear shapes.
Each scene has tracos/<scene folder>.py with D mapping drawing IDs to nova(…) (replace) or por_cima(…)
(overlay). Use stage coordinates from midia.json to align pieces of the same pose.
amplo_mao.py calls refaz(scene, drawing, u, o) last in retoca (retouch).
For example, Hall 1 drawings 427+426+420+419+418 overlap in the stage crop (385, 295)–(425, 335)."""
import importlib.util, functools, os
import numpy as np
from recorta import MIDIA
from amplo_consertos import PELE, OLHO, elipse, forma
from amplo_nariz import risca as _risca
from amplo_olhos import solta, pinta
from amplo_carta import carta, aumenta
def risca(t, P, g): _risca(t, np.asarray(P, float) - t.o, g)          # that function measures from the sprite corner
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
def nova(cheio, tr): return _faz(None, cheio, tr)                      # redraw the whole sprite. cheio lists (shape, color) fills back to front and tr lists (curve, width) strokes.
def por_cima(cheio=(), tr=(), limpa=()): return _faz(limpa, cheio, tr)  # redraw part of the sprite after clearing the shapes in limpa

def boca(perfil, queixo, volta, dentro=None, cor=ESCURO, lingua=None, dentes=(), extra=(), beira=(), g=.72, gi=.55, gd=.38, vao=()):
    """Profile mouth. perfil goes from nose to upper lip tip. queixo follows the chin from lower lip tip to
    neck. volta joins the skin to the face without a stroke.
    dentro outlines the open mouth with background cor. lingua is the tongue clipped to it. dentes separates
    teeth. extra adds (shape, color) fills and beira adds (curve, width) strokes for lips and creases. vao
    runs between lip tips to close dentro and trim excess skin from the open profile."""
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
    N, U = MIDIA['cenas'][c]['desenhos'], unicos(c); R = {}      # duplicates share one stored drawing. Apply strokes at that drawing's position.
    for i, f in m.D.items(): k = U[i]; dx, dy = N[i][5] - N[k][5], N[i][6] - N[k][6]; R[k] = f if k == i else (lambda u, canto, f=f, dx=dx, dy=dy: f(u, (canto[0] + dx, canto[1] + dy)))
    return R

def igual(cena, i):
    """Identical sprite already drawn in another scene."""
    d = MIDIA['cenas'][cena]['desenhos'][i]; return lambda u, canto: _cena(cena)[i](u, (d[5], d[6]))

BORDA = 3
def borda(c, i):
    """How far each side of a redraw may extend beyond the original box within the 4-point margin."""
    return BORDA if i in _cena(c) else 0

def refaz(c, i, u, o):
    f = _cena(c).get(i); d = MIDIA['cenas'][c]['desenhos'][i]
    return f(u, (d[5], d[6])) if f else u
