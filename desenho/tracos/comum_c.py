# Stage-coordinate helpers for Foyer, Game Room, Pool, Furnace, Green House, Lab, Lab Closet and individual
# sprites. See amplo_tracos.py.
# Build each sprite with camadas (layers) back to front. Use cor for fills, tr for strokes, vaza to clear and
# dentes, lingua, nariz and zigue for teeth, tongue, nose and zigzag.
from amplo_tracos import *
BRANCO, VINHO, MAGENTA, ROSA, LARANJA, BRIM, CREME = (250, 253, 248), (160, 34, 96), (236, 30, 224), (255, 132, 210), (232, 106, 4), (0, 0, 120), (250, 255, 196)
G, GI, GD = .8, .6, .42                                                 # widths of the outline, inner line and tooth dividers

def camadas(*L, de_novo=False):
    """de_novo starts empty. Otherwise draw over the packaged sprite."""
    P = []
    def abre(q):
        for x in q:
            if isinstance(x, list): abre(x)
            elif x: P.append(x)
    abre(L)
    def f(u, canto):
        from amplo_mao import Tela
        t = Tela(np.zeros_like(u) if de_novo else u, canto)
        for k, F, v, dentro in P:
            if k == 'tr': risca(t, F, v); continue
            m = forma(t, F)
            if dentro is not None: m = np.minimum(m, forma(t, dentro))
            if k == 'vaza': t.u = t.u * (1 - m)
            elif k == 'fundo': t.u = t.u + np.array([*(q / 255 for q in v), 1], np.float32) * (m * (1 - t.u[..., 3:]))
            else: pinta(t, m, v)
        return t.u.astype(np.float32)
    return f
def cor(F, c=PELE, dentro=None): return ('cor', F, c, dentro)
def fundo(F, c=PELE): return ('fundo', F, c, None)                       # fill underneath to close gaps without touching strokes
def vaza(F, dentro=None): return ('vaza', F, None, dentro)
def tr(P, g=G, solto=True): return [] if not len(P) else ('tr', liso(*P) if solto else reta(*P), g, None)
def volta(F, c, g=GI): return [cor(F, c), ('tr', junta(F, F[:1]), g, None)]   # closed shape with outline

def lado(C, h, f=None):
    """Offset curve C by h, a constant or (start, end) pair. Positive offsets point down when moving right and
    up when moving left."""
    C = np.asarray(C, float); d = np.gradient(C, axis=0); n = np.c_[-d[:, 1], d[:, 0]] / np.maximum(np.hypot(*d.T), 1e-6)[:, None]; s = np.r_[0, np.cumsum(np.hypot(*np.diff(C, axis=0).T))]; s /= s[-1]; a, b = h if np.ndim(h) else (h, h); return C + n * (a + (b - a) * s)[:, None]
def trecho(C, a, b):
    C = np.asarray(C, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(C, axis=0).T))]; t = np.linspace(a, b, max(8, int(60 * abs(b - a)))) * s[-1]; return np.c_[np.interp(t, s, C[:, 0]), np.interp(t, s, C[:, 1])]
def dentes(C, h, n, a=0., b=1., g=GI, gd=GD, meio=False, c=BRANCO, outra=None):
    """Attach n teeth to C between a and b with height h or extending to outra (other
    curve). meio divides two rows."""
    A = trecho(C, a, b); B = trecho(outra, a, b) if outra is not None else lado(A, h); F = junta(A, B[::-1]); k = [int(round(i * (len(A) - 1) / n)) for i in range(1, n)]
    return [cor(F, c), *[('tr', np.array([A[i], B[i]]), gd, None) for i in k], *([('tr', (A + B) / 2, gd, None)] if meio else []), ('tr', junta(A, B[::-1], A[:1]), g, None)]
def lingua(F, F2, dentro=None): return [cor(F, MAGENTA, dentro), cor(F2, ROSA, dentro)]
def nariz(x, y, rx=1.7, ry=1.1, g=0, t=.68): return volta(elipse(x, y, rx, ry, g), PELE, t)
def zigue(*P, pontas=(), g=.74):
    """Smooth line ending in the zigzag at the corner of Wesley's sulking mouth."""
    return ('tr', junta(liso(*P), pontas) if len(pontas) else liso(*P), g, None)
