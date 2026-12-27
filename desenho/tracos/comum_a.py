# Fit the animator's mouth chart to each head profile. Add a tongue where the original shows pink. Chart
# coordinates start at the large drawing's 1996 corner (0, 0).
from amplo_tracos import *
import amplo_carta as _K
# each chart entry gives the upper lip tip meeting the profile, the nose stroke to trim and the tongue ellipse
# (x, y, rx, ry, rotation) inside the mouth
P = {'lab-closet-559': ((8.1, 10.8), [(-4, -4), (14.5, -4), (14.5, 9.8), (-4, 9.8)], (16, 24, 3.6, 2.4, 20)),
     'lab-closet-593': ((28.6, 19.6), [(22.5, -4), (37, -4), (37, 18.6), (22.5, 18.6)], (17.5, 30, 5.2, 2.6, -8)),
     'lab-closet-595': ((28.2, 12), [(22, -4), (39, -4), (39, 11), (22, 11)], (17, 22, 5.6, 3.6, -12)),
     'lab-closet-594': ((30, 13.6), [(23, -4), (43, -4), (43, 12.4), (23, 12.4)], (27, 15.6, 4, 2.6, -8)),
     'lab-closet-592': ((30, 12.6), [(23, -4), (43, -4), (43, 11.4), (23, 11.4)], None),
     'lab-closet-561': ((3.2, 13), [(-4, -4), (10, -4), (10, 12.8), (-4, 12.8)], None),
     'lab-closet-560': ((12.4, 10), [(6.5, -4), (24, -4), (24, 9), (6.5, 9)], None),
     'bedroom-2-closeup-28': ((64, 33), [(50, -4), (90, -4), (90, 31), (50, 31)], None),
     'lab-closet-555': ((24.5, 9), [(18, -4), (34, -4), (34, 7), (18, 7)], None)}
ESQ = {'lab-closet-557', 'lab-closet-558', 'lab-closet-559', 'lab-closet-560', 'lab-closet-561'} | {f'game-room-{i}' for i in range(932, 944)}      # left-facing chart entries
def leva(A, p): x, y = p; a, b, c, d, e, f = A; return (a * x + b * y + c, d * x + e * y + f)
def _macio(f, q):
    """Fade the chart skin to the left of q. A hard cut over the underlying skin left a light line."""
    if q is None: return f
    def h(u, canto):
        from amplo_mao import E, M
        a = f(u, canto); Y = canto[1] - M + (np.arange(a.shape[0]) + .5) / E; X = canto[0] - M + (np.arange(a.shape[1]) + .5) / E
        r = np.clip((Y - q[1] + .2) / 1.8, 0, 1)[:, None]; k = np.clip((X - q[0] + .3) / .6, 0, 1)[None]; return (a * np.maximum(r, k)[..., None]).astype(np.float32)
    return h
def boca_de(nome, A, n=None, k=1, em=None, gira=0, lingua=False, labio=None, olho=None, linha=.76, dentro=.5, corta=(), tr=(), por_cima=()):
    """Anchor a chart entry under the nose at n where the profile starts (None leaves the entry in place).
    labio shifts the whole entry to place the upper lip tip. Clip above olho (eye height, default n's
    height). Scale by k around em (stage pivot, default lip). lingua selects the tongue from the table with
    True or gives (x, y, rx, ry, rotation)."""
    lab, cor, lin = P.get(nome, (None, None, None)); q = em or (leva(A, lab) if lab else None)
    if labio and lab: z = leva(A, lab); A = (*A[:2], A[2] + labio[0] - z[0], *A[3:5], A[5] + labio[1] - z[1]); q = em or labio
    if k != 1 or gira: A = aumenta(A, k, *q, gira)
    macio = None; base = []; t = list(tr); c = list(corta)
    if n is not None and lab:
        z = leva(A, lab); c.append([leva(A, p) for p in cor]); s = (1 if A[0] > 0 else -1) * (-1 if nome in ESQ else 1); y = olho if olho is not None else min(n[1], z[1]) - .2; c.append([(n[0] - 2.6, y - 40), (n[0] + 40, y - 40), (n[0] + 40, y), (n[0] - 2.6, y)]); macio = (n[0] - 2.6, y); m = ((n[0] + z[0]) / 2 - .12 * s, (n[1] + z[1]) / 2)
        base = [([n, m, z, (z[0] - 4.5 * s, z[1] + .3), (n[0] - 3.5 * s, n[1] + .2)], PELE)]; t.append((liso(n, m, z), .74))
    f = _macio(carta(nome, A, linha=linha, dentro=dentro, corta=c, por_baixo=base, tr=t, por_cima=por_cima), macio); g = lin if lingua is True else lingua
    if not g: return f
    e = np.array([leva(A, (g[0] + g[2] * np.cos(w) * np.cos(np.radians(g[4])) - g[3] * np.sin(w) * np.sin(np.radians(g[4])), g[1] + g[2] * np.cos(w) * np.sin(np.radians(g[4])) + g[3] * np.sin(w) * np.cos(np.radians(g[4])))) for w in np.linspace(0, 2 * np.pi, 24, endpoint=False)])
    def h(u, canto):
        from amplo_mao import Tela
        t = Tela(f(u, canto), canto); a = t.u; r = np.clip(1 - np.abs(a[..., :3] - np.array((160, 34, 96)) / 255 * a[..., 3:]).max(-1, keepdims=True) / .3, 0, 1); m = forma(t, e) * r; t.u = a * (1 - m) + np.array([*np.array(LINGUA) / 255, 1], np.float32) * m; return t.u.astype(np.float32)
    return h
def depois(*F):
    """Apply functions in sequence to clear, redraw and overlay the chart entry
    (mantem=True preserves the base)."""
    def f(u, canto):
        for g in F: u = g(u, canto)
        return u
    return f
def anel(x, y, k=.14, gira=0, lado=1, nome='bedroom-2-closeup-28', linha=.7, dentro=.45):
    """Center the round lips from close-up 28 (the “ô” sound) at stage point (x, y). lado = −1 faces left."""
    A = aumenta((k * lado, 0, x - 66 * k * lado, 0, k, y - 50 * k), 1, x, y, gira); s = lado
    return carta(nome, A, linha=linha, dentro=dentro, mantem=True, corta=[[leva(A, q) for q in ((-10, -10), (47, -10), (47, 68), (53, 100), (-10, 100))], [leva(A, q) for q in ((40, -10), (100, -10), (100, 29), (40, 29))], [leva(A, q) for q in ((40, 79), (100, 79), (100, 100), (40, 100))]])
def beijo(n, x, y, fundo, K, r=(.75, 1.15), alto=2.4, baixo=2.3, pregas=(), volta=None):
    """Small pursed lips facing right along the original outline. Trace from nose n to upper lip, opening (x,
    y) at the face edge, lower lip, chin front down to y = fundo and line to K."""
    cima = liso(n, ((n[0] + x) / 2 + .1, min((n[1] + y - alto) / 2, y - alto + .1)), (x - .3, y - alto + .1), (x + 1, y - alto + 1), (x + .9, y - alto + 1.8), (x - .1, y - r[1] + .1))
    sob = liso((x - .1, y + r[1] - .1), (x + 1, y + r[1] + .5), (x + .8, y + r[1] + 1.4), (x - .2, y + baixo), (x - .3, (y + baixo + fundo) / 2 + .2), (x - 1.1, fundo - .5), (x - 3, fundo), ((x - 3 + K[0]) / 2, (fundo + K[1]) / 2 + .15), K)
    furo = elipse(x, y, *r); v = volta or [(K[0], K[1] - 1), (K[0] + .6, y), (n[0] - 3, n[1])]
    return nova([(junta(cima, [(x - .3, y)], sob, v), PELE), (furo, ESCURO)], [(cima, .74), (sob, .76), (furo, .6), *[(liso(*q), .5) for q in pregas]])
CINZA = (172, 172, 172)
def chave(a, b, r=1.95, lado=1, w=.95, furo=None):
    """Draw a key with ring centered at a, tip at b and two teeth on the given side. furo places the hole,
    centered by default."""
    a, b, r = np.array(a, float), np.array(b, float), r + .3; d = (b - a) / np.hypot(*(b - a)); n = np.array((-d[1], d[0])) * lado; p = lambda s, t: tuple(b - d * s + n * t)
    H = np.array([tuple(a + n * w), p(3.1, w), p(3.1, w + 1), p(2.1, w + 1), p(2.1, w), p(1.2, w), p(1.2, w + 1), p(.1, w + 1), p(0, -w * .4), p(.3, -w), tuple(a - n * w), tuple(a + n * w)]); f = elipse(*(furo or a), .5, .6)
    return depois(por_cima(cheio=[(H, CINZA)], tr=[(H, .56)]), por_cima(cheio=[(elipse(*a, r, r), CINZA), (f, PRETO)], tr=[(elipse(*a, r, r), .6)]))
def dentes(P, meio=None, riscos=(), g=.62, gd=.42, limpa=(), cheio=(), tr=()):
    """Overlay a row of teeth at its original position. P gives the outline, meio divides upper and lower rows
    and riscos separates teeth."""
    L = liso(*P, P[0])
    return por_cima(limpa=limpa, cheio=[*cheio, (L, DENTE)], tr=[(L, g), *([(liso(*meio), g * .85)] if meio else []), *[(reta(*r), gd) for r in riscos], *tr])
def fala_dentes(n, cima, baixo, beico, queixo, canto, riscos, lingua=None, g=.6):
    """Small right-facing speech pose on the original profile. n starts under the nose. cima and baixo bound
    the teeth from lip to corner. beico marks the lower lip tip. queixo runs around the chin to the neck.
    canto gives zigzag tips from the corner and riscos the tooth dividers."""
    a, b = liso(*cima), liso(*baixo); perfil = liso(n, ((n[0] + cima[0][0]) / 2 - .1, (n[1] + cima[0][1]) / 2), cima[0]); Q = liso(beico, *queixo); B = liso(beico, *baixo)
    x = min(canto[-1][0], queixo[-1][0]) - 1.2; pele = junta(perfil, [baixo[0]], [beico], Q, [(x, queixo[-1][1] - 1.2), (x, cima[0][1]), (n[0] - 3, n[1])]); faixa = junta(a, b[::-1])
    L = [(elipse(*lingua), LINGUA)] if lingua else []; t = [(liso(*[(lingua[0] + lingua[2] * np.cos(w), lingua[1] + lingua[3] * np.sin(w)) for w in np.linspace(-.5, 3.4, 7)]), .5)] if lingua else []
    return nova([(pele, PELE), (faixa, DENTE), *L], [(perfil, .74), (Q, .76), (a, g), (B, g), (reta(cima[-1], *canto), .56), *[(reta(*r), .4) for r in riscos], *t])
def fala_aberta(n, labio, F, C, T, Z, G, beico, queixo, lingua=None, dentes=None, canto=None):
    """Small right-facing speech pose with the original mouth opening. n starts below the nose and labio marks
    the upper lip tip. Purple anchors F, C, T, Z and G mark upper front, upper rear, back, corner and lower
    front. beico marks the lower lip tip. queixo follows the chin to the neck. Clip tongue lingua = (x, y,
    rx, ry[, rotation]) to the mouth. dentes sets upper tooth height front to back. canto gives zigzag tips."""
    cima, baixo = liso(F, ((F[0] + C[0]) / 2, (F[1] + C[1]) / 2 - .1), C, T, Z), liso(Z, ((Z[0] + G[0]) / 2, (Z[1] + G[1]) / 2 + .15), G); dentro = junta(cima, baixo, [F])
    canto = canto or [(Z[0] - .5, Z[1] + .9), (Z[0] - .9, Z[1] - .6), (Z[0] - 1.7, Z[1] + .6)]; x = min(canto[-1][0], queixo[-1][0]) - 1; ex = []; ri = []
    if dentes:
        k = max(2, round((F[0] - C[0]) / 1.5)); f = lambda w: (F[0] + (C[0] - F[0]) * w, F[1] + (C[1] - F[1]) * w); ex = [(reta(f(0), f(.5), f(1), (f(1)[0] + .1, f(1)[1] + dentes * .8), (f(.5)[0], f(.5)[1] + dentes), (f(0)[0], f(0)[1] + dentes)), DENTE)]
        ri = [(reta(ex[0][0][3], ex[0][0][4], ex[0][0][5]), .42), *[(reta(f(w), (f(w)[0], f(w)[1] + dentes)), .38) for w in np.arange(1, k) / k]]
    m = ((n[0] + labio[0]) / 2 - .1, (n[1] + labio[1]) / 2)
    F_ = boca([n, m, labio], [beico, *queixo], [(x, queixo[-1][1] - 1), (x, C[1]), (n[0] - 3, n[1] + .4)], dentro=dentro, cor=(160, 34, 96), lingua=elipse(*lingua) if lingua else None, vao=[labio, F, G, beico], beira=[(reta(labio, F), .62), (liso(G, ((G[0] + beico[0]) / 2, (G[1] + beico[1]) / 2 + .12), beico), .7), (reta(Z, *canto), .56)], g=.75, gi=.6)
    return depois(F_, por_cima(cheio=ex, tr=[*ri, (cima, .6)])) if ex else F_
LARANJA = (222, 110, 24)
def orelha(a, p, b, fora, dentro, e=.9, risco=True, antes=()):
    """Ear crossing the head during a turn, modeled on Hall 2 no. 288 and Lab Closet 371. a starts the flap, p
    marks the tip and b the lower corner. fora and dentro trace the lower edges of the orange slice and flap
    from b to p. e sets the clear margin."""
    aba = liso(a, ((a[0] + p[0]) / 2, (a[1] + p[1]) / 2 + .45), p); F, D = liso(b, *fora, p), liso(b, *dentro, p); V = np.array([a, p, *fora[::-1], b], float); c = V.mean(0); d = V - c; V = c + d * (1 + e / np.maximum(np.hypot(d[:, 0], d[:, 1]), .1))[:, None]
    q, r = np.array(dentro[len(dentro) // 2], float), np.array(fora[len(fora) // 2], float); R = [(reta(tuple(q + (r - q) * .12), tuple(q + (r - q) * .6)), .34)] if risco else []
    return por_cima(cheio=[(V, PELE), (junta(F, D[::-1]), LARANJA), *antes], tr=[(aba, .6), (D, .5), (F, .66), *R])
def ziguezague(x, y, k=1, g=.56, alto=2.1, giro=0, lado=1):
    """Closed mouth when walking away. End the line from the face edge at (x, y) with pointed tips (Wesley
    reference sheet, item 1). k sets size and lado = −1 faces right."""
    c, s = np.cos(np.radians(giro)), np.sin(np.radians(giro)); P = [(0, 0), (1.6, .1), (2.3, -1.6), (3, .5), (3.7, -1), (4.4, .8)]
    return por_cima(cheio=[(elipse(x + 3.2 * k * lado, y - .2, 2.5 * k, alto * k, giro), PELE)], tr=[(reta(*[(x + k * lado * (a * c - b * s), y + k * (a * s + b * c)) for a, b in P]), g)])
def clareia(u, canto):
    """Whiten gray teeth on mouth sprites only. Change neutral gray while keeping black
    lines, skin and tongue intact."""
    u = np.array(u, np.float32); c = u[..., :3] * 255; v = c.mean(2); w = np.clip((30 - (c.max(2) - c.min(2))) / 10, 0, 1)[..., None]
    u[..., :3] = c * (1 - w) + np.clip((v - 70) / 130, 0, 1)[..., None] * np.array(DENTE, np.float32) * w; u[..., :3] /= 255
    return u
def clareia_em(D, *I):
    for i in I: D[i] = depois(D[i], clareia) if i in D else clareia
