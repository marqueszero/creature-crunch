# Ferramentas das cenas (Foyer, Game Room, Pool, Furnace, Green House, Lab, Lab Closet e as soltas). Tudo em pontos do palco. Ver amplo_tracos.py.
# Uma peça = camadas(…), do fundo para a frente: cor(forma, cor), tr(curva, grossura), vaza(forma), e os prontos dentes(…), lingua(…), nariz(…), zigue(…).
from amplo_tracos import *
BRANCO, VINHO, MAGENTA, ROSA, LARANJA, BRIM, CREME = (250, 253, 248), (160, 34, 96), (236, 30, 224), (255, 132, 210), (232, 106, 4), (0, 0, 120), (250, 255, 196)
G, GI, GD = .8, .6, .42                                                 # grossura do contorno, da linha de dentro e do risco entre dentes

def camadas(*L, de_novo=False):
    """de_novo = a peça começa vazia; senão desenha por cima do que o pacote tem."""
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
def fundo(F, c=PELE): return ('fundo', F, c, None)                       # cor só por baixo do que já existe (fecha fresta sem tocar no traço)
def vaza(F, dentro=None): return ('vaza', F, None, dentro)
def tr(P, g=G, solto=True): return [] if not len(P) else ('tr', liso(*P) if solto else reta(*P), g, None)
def volta(F, c, g=GI): return [cor(F, c), ('tr', junta(F, F[:1]), g, None)]   # forma fechada com contorno

def lado(C, h, f=None):
    """A curva C afastada h (número ou (no começo, no fim)); positivo = para baixo de quem anda para a direita, para cima de quem anda para a esquerda."""
    C = np.asarray(C, float); d = np.gradient(C, axis=0); n = np.c_[-d[:, 1], d[:, 0]] / np.maximum(np.hypot(*d.T), 1e-6)[:, None]; s = np.r_[0, np.cumsum(np.hypot(*np.diff(C, axis=0).T))]; s /= s[-1]; a, b = h if np.ndim(h) else (h, h); return C + n * (a + (b - a) * s)[:, None]
def trecho(C, a, b):
    C = np.asarray(C, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(C, axis=0).T))]; t = np.linspace(a, b, max(8, int(60 * abs(b - a)))) * s[-1]; return np.c_[np.interp(t, s, C[:, 0]), np.interp(t, s, C[:, 1])]
def dentes(C, h, n, a=0., b=1., g=GI, gd=GD, meio=False, c=BRANCO, outra=None):
    """Fileira de n dentes presa à curva C (de a até b), com altura h, ou até a curva `outra`. meio = duas fileiras, com a linha entre elas."""
    A = trecho(C, a, b); B = trecho(outra, a, b) if outra is not None else lado(A, h); F = junta(A, B[::-1]); k = [int(round(i * (len(A) - 1) / n)) for i in range(1, n)]
    return [cor(F, c), *[('tr', np.array([A[i], B[i]]), gd, None) for i in k], *([('tr', (A + B) / 2, gd, None)] if meio else []), ('tr', junta(A, B[::-1], A[:1]), g, None)]
def lingua(F, F2, dentro=None): return [cor(F, MAGENTA, dentro), cor(F2, ROSA, dentro)]
def nariz(x, y, rx=1.7, ry=1.1, g=0, t=.68): return volta(elipse(x, y, rx, ry, g), PELE, t)
def zigue(*P, pontas=(), g=.74):
    """Linha macia que acaba em zigue-zague (o canto da boca do Wesley emburrado)."""
    return ('tr', junta(liso(*P), pontas) if len(pontas) else liso(*P), g, None)
