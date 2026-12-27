"""Wesley's profile mouths for tracos/<folder>.py. Use the six Hall 1 mouths as templates in every room,
anchored to each face by a few stage points. Works in either direction.
perfil runs from nose to upper lip tip (U). queixo starts at the lower lip tip (L) and follows the chin to
the end of its outline. canto is the inner mouth corner. volta closes the shape inside
the face without a stroke."""
import numpy as np
from amplo_tracos import PELE, OLHO, PRETO, ESCURO, LINGUA, DENTE, risca, liso, junta, elipse, forma, pinta

def arco(a, b, h, fora, k=.5, n=20):
    """Curve from a to b, bowing away from the reference point by h times the distance. k locates the peak."""
    a, b = np.array(a, float), np.array(b, float); d = b - a; m = np.array([-d[1], d[0]]); m = m * (1 if np.dot(m, a + d / 2 - np.array(fora, float)) > 0 else -1); t = np.linspace(0, 1, n)[:, None]; c = a + d * k + m * 2 * h
    return (1 - t) ** 2 * a + 2 * t * (1 - t) * c + t ** 2 * b

def _em(P, f): i = f * (len(P) - 1); j = min(int(i), len(P) - 2); return P[j] + (P[j + 1] - P[j]) * (i - j)

def fala(tipo, perfil, queixo, canto, volta, cima=.16, baixo=.1, frente=.12, n=3, lingua=(.1, .8, .3), faixa=1.35, pregas=(), quina=.9, g=.72, gi=.6, gd=.4, kc=.5, kb=.5):
    """Mouth types (tipo) are 'fechada' (closed line), 'dentes' (clenched, n strokes), 'duas' (clenched, two
    rows), 'aberta' (open with tongue), 'cima' (open with upper teeth, n strokes) and
    'escura' (open without tongue).
    cima and baixo set the arch of the upper and lower lips. frente indents an open mouth or projects the
    teeth. lingua gives tongue start, end and height along the lower lip. pregas
    holds separate cheek creases."""
    A, B = liso(*perfil), liso(*queixo); U, L, C = A[-1], B[0], np.array(canto, float); meio = B.mean(0); alto = np.array(perfil[0], float)
    s = arco(U, C, cima, meio, kc); i = arco(C, L, baixo, U if np.hypot(*(U - L)) > .3 else alto, kb); cerrado = tipo in ('dentes', 'duas')
    v = arco(L, U, frente, C if cerrado else (U + L) / 2 + ((U + L) / 2 - C)) if np.hypot(*(U - L)) > .3 else np.array([L, U]); D = junta(s, i, v)
    def f(u, canto_):
        from amplo_mao import Tela
        t = Tela(np.zeros_like(u), canto_); pinta(t, forma(t, junta(A, v[::-1], B, volta)), PELE)
        if tipo == 'fechada':
            risca(t, s, g)
            if quina: d = C - _em(s, .85); d = d / np.hypot(*d); m = np.array([-d[1], d[0]]); risca(t, liso(C + m * quina - d * .1, C + d * .35, C - m * quina - d * .1), gi)
        else:
            m = forma(t, D); pinta(t, m, DENTE if cerrado else ESCURO)
            if tipo in ('aberta', 'cima'):
                a, b, h = lingua; k = i[int(a * 19):int(b * 19) + 1]; q = arco(k[-1], k[0], h, meio, .5); pinta(t, np.minimum(m, forma(t, junta(k + (meio - k.mean(0)) * .15, q))), LINGUA)
            if tipo == 'cima':
                e = i[10] - s[10]; e = e / np.hypot(*e) * faixa; k = s[:18]; w = k + e * np.linspace(1, .55, 18)[:, None]; T = junta(k, w[::-1]); m2 = np.minimum(m, forma(t, T)); pinta(t, m2, DENTE); risca(t, w, gd); risca(t, [w[0], k[0]], gd)
                for j in range(1, n + 1): x = j / (n + 1) * .9; risca(t, [_em(k, x), _em(w, x)], gd)
            if cerrado:
                for j in range(1, n + 1): x = j / (n + 1); risca(t, [_em(s, x), _em(i, 1 - x)], gd)
                if tipo == 'duas': risca(t, arco((U + L) / 2, C, cima * .5, meio), gd)
                risca(t, v, gi)
            risca(t, s, g); risca(t, i, gi)
        risca(t, A, g); risca(t, B, g)
        for P in pregas: risca(t, liso(*P), .5)
        return t.u.astype(np.float32)
    return f

def bico(perfil, queixo, volta, x, y, r=1.5, giro=0, tipo='u', pregas=(), g=.72, furo=False):
    """Pursed lips at the end of the profile. Use 'u' for two round lips or 'o' for a ring. Center at (x, y),
    with r the height of one lip and giro the rotation in degrees."""
    A, B = liso(*perfil), liso(*queixo); c, s = np.cos(np.radians(giro)), np.sin(np.radians(giro)); p = lambda a, b: (x + (a * c - b * s) * r, y + (a * s + b * c) * r)
    if tipo == 'u': E = [(elipse(*p(-.12, .72), 1.15 * r, .82 * r, giro - 14), PELE), (elipse(*p(0, -.7), 1.25 * r, .84 * r, giro + 16), PELE)]; G = [.6, .6]
    if furo: E.append((elipse(*p(.55, .02), .5 * r, .34 * r, giro), ESCURO)); G.append(.35)
    else: E = [(elipse(*p(0, 0), 1.15 * r, 1.95 * r, giro), PELE), (elipse(*p(.2, 0), .55 * r, 1.15 * r, giro), ESCURO)]; G = [.62, .4]
    def f(u, canto_):
        from amplo_mao import Tela
        t = Tela(np.zeros_like(u), canto_); pinta(t, forma(t, junta(A, B, volta)), PELE); risca(t, A, g); risca(t, B, g)
        for (P, cor), q in zip(E, G): pinta(t, forma(t, P), cor); risca(t, P, q)
        for P in pregas: risca(t, liso(*P), .5)
        return t.u.astype(np.float32)
    return f
