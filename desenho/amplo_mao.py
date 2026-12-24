"""O que é desenhado à mão por cima do ampliado: retoca(cena, desenho, u, o) → u. u = RGBA premultiplicado 4× com a folga M; as curvas são escritas em pontos de 1996, com 0,0 no canto do desenho."""
import numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
import amplo_consertos, amplo_letras, amplo_nariz, amplo_olhos, amplo_rostos, amplo_tracos
E, M, Q = 4, 4, 4                                           # Q = amostras por pixel do que é desenhado aqui

def vazia(*C):
    """Resto do recorte fora do desenho: nas caixas fica vazio."""
    def f(u, o):
        u = u.copy()
        for x0, y0, x1, y1 in C: u[round((y0 + M) * E):round((y1 + M) * E), round((x0 + M) * E):round((x1 + M) * E)] = 0
        return u
    return f

def curva(P, n=16):
    """Curva macia que passa pelos pontos (Catmull-Rom)."""
    P = np.array([P[0], *P, P[-1]], float); t = np.linspace(0, 1, n)[:, None]; R = []
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]): R.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.concatenate(R)

class Tela:
    """Desenha em pontos do palco sobre u (4× com folga); canto = lugar da peça no palco."""
    def __init__(s, u, canto): s.u = u.copy(); s.o = np.array(canto, float); s.t = (u.shape[1] * Q, u.shape[0] * Q)
    def _p(s, P): return [tuple(v) for v in (np.asarray(P, float) - s.o + M) * E * Q]
    def _poe(s, im, cor): a = np.asarray(im.reduce(Q), np.float32)[..., None] / 255; s.u = s.u * (1 - a) + np.array([*(c / 255 for c in cor), 1], np.float32) * a
    def cor(s, P, cor): im = Image.new('L', s.t); ImageDraw.Draw(im).polygon(s._p(P), 255); s._poe(im, cor)
    def traco(s, P, g, cor=(0, 0, 0)):
        im = Image.new('L', s.t); d = ImageDraw.Draw(im); L = s._p(P); r = g * E * Q / 2; d.line(L, 255, int(round(2 * r)), 'curve')
        for x, y in L: d.ellipse((x - r, y - r, x + r, y + r), 255)
        s._poe(im, cor)

def alavanca(u, o):
    """439: a ponta que passa da borda antiga (x = 640) tinha um degrau de 2 pontos; refeita seguindo as linhas de dentro do palco."""
    t = Tela(u, (582, 248)); x = np.arange(u.shape[1]) / E - M + 582; corte = np.clip((x - 637.6) / .8, 0, 1)[None, :, None].astype(np.float32); velho = u.copy(); t.u[:, x > 637] = 0
    m = [(635.75, 328), (641.2, 338.8), (636, 343.9), (634, 345.6)]; c = curva([(634.6, 347), (638.65, 356), (641.3, 360.6), (644.2, 364.6), (646.3, 367.9), (646.2, 370), (643.6, 370.9), (640.6, 371.1), (638.2, 370.8), (636.8, 369.4)])
    roxo, cinza = (np.median(o[..., :3][(o[..., 3] > 250) & (np.abs(o[..., :3].astype(int) - k).max(-1) < 14)], 0) for k in ((110, 86, 108), (138, 126, 136)))
    t.cor([(630, 328), *m, (630, 345)], roxo); t.cor([(632, 350), *c, (633, 360)], cinza); t.traco(m, 1.75); t.traco(c, 1.75)
    return velho * (1 - corte) + t.u * corte

def frasco(u, o):
    """509: a coluna 0 do disco veio suja. A faixa dela é refeita com o que há dos dois lados, levando cada contorno de um lado ao outro em linha reta."""
    x0 = (107 + M) * E; a, b = x0 - 7, x0 + 13; L, R = u[:, a - 1], u[:, b]; Y = np.arange(len(u))
    def beiras(c): t = c[:, 3] * (c[:, :3].max(-1) < .3 * c[:, 3] + .02) > .5; t = ndi.binary_opening(t, iterations=2); return np.nonzero(np.diff(t.astype(int)))[0] + 1.
    p, q = beiras(L), beiras(R)
    if len(p) != len(q) or np.abs(p - q).max() > 60: raise ValueError(f'frasco: contornos não casam {p} {q}')
    p, q = np.r_[0, p, len(Y)], np.r_[0, q, len(Y)]; le = lambda c, y: np.stack([np.interp(y, Y, c[:, k]) for k in range(4)], -1); u = u.copy()
    for x in range(a, b): f = (x - a + 1) / (b - a + 1); m = (1 - f) * p + f * q; u[:, x] = (1 - f) * le(L, np.interp(Y, m, p)) + f * le(R, np.interp(Y, m, q))
    return u

def furo(u, o):
    """511: um ponto do vidro do monitor ficou furado no recorte."""
    y, x = (217 + M) * E, (136 + M) * E; b = np.s_[y - 7:y + 11, x - 7:x + 11]; z = u[b]; ruim = ndi.binary_dilation((z[..., 3] < .97) | (z[..., :3].max(-1) < .72), iterations=1); ij = ndi.distance_transform_edt(ruim, return_distances=False, return_indices=True); u = u.copy(); u[b] = z[ij[0], ij[1]]; return u

def olho_branco(x0, y0, x1, y1, cor=(255, 255, 255)):
    """O recorte de 1996 deixou o branco do olho vazado neste quadro (nos vizinhos ele é branco): enche os buracos fechados dentro da caixa, em pontos da peça."""
    def f(u, o):
        L, n = ndi.label(u[..., 3] < .9); fora = set(np.unique(np.r_[L[0], L[-1], L[:, 0], L[:, -1]])); m = np.zeros(L.shape, bool); c = np.zeros(L.shape, bool); c[(y0 + M) * E:(y1 + M) * E, (x0 + M) * E:(x1 + M) * E] = True
        for k in range(1, n + 1):
            if k not in fora and (c & (L == k)).sum() > .8 * (L == k).sum(): m |= L == k
        m = ndi.binary_dilation(m, iterations=1)[..., None]; return np.where(m, u + (1 - u[..., 3:]) * np.array([*(v / 255 for v in cor), 1]), u).astype(np.float32)
    return f

def tira(u, o):
    """124 (gêmeos: 147 do Hall 2, 241 do Hall 3): a coluna 0 do disco veio com cor estranha de cima a baixo; vale a que vem logo depois do ponto 1 (no cabelo e na testa, 1 ponto depois, que ali a mancha é mais larga)."""
    u = u.copy(); a = M * E - E; k = (M + 1) * E; h = (M + 20) * E; u[:h, a:k + 4] = u[:h, k + 4:k + 5]; u[h:, a:k + 1] = u[h:, k + 2:k + 3]; return u

def tomadas(u, o):
    """Lab 518–529: as tomadas do ursinho são cinza escuro em 1996 (75, 71, 71); o ampliado as fez avermelhadas, esverdeadas ou pontilhadas."""
    c = o[..., :3].astype(int); m = (o[..., 3] > 200) & (c.max(-1) > 20) & (c.max(-1) < 100) & (c.max(-1) - c.min(-1) < 9); m &= ndi.binary_opening(m | ((o[..., 3] > 235) & (c.max(-1) < 20)), np.ones((4, 4))); L, n = ndi.label(ndi.binary_dilation(m, np.ones((3, 3)))); t = np.bincount(L.ravel(), m.ravel(), minlength=n + 1); m &= (t >= 8)[L]
    if not m.any(): return u
    r = np.repeat(np.repeat(ndi.binary_dilation(m, np.ones((3, 3))) & (o[..., 3] > 235), E, 0), E, 1); u = u.copy(); k = u[..., :3]; r &= (k.max(-1) - k.min(-1) < .28) & (k.max(-1) < .5); g = ndi.median_filter(np.where(r, k.mean(-1), 0), 5); teto = 73 / 255; v = np.asarray(Image.fromarray(np.where(m, c.mean(-1), 0).astype(np.float32)).resize(r.shape[::-1], Image.BICUBIC)) / 255; g = np.clip(np.maximum(g * 1.15, v * .9), 0, teto)
    u[r] = np.column_stack([g[r] * 1.03, g[r] * .98, g[r] * .98, np.ones(r.sum())]); return u.astype(np.float32)

def cara176(u, o):
    """Bedroom 1 Closet 176: o nariz oval de 1996 (igual ao do 175) tinha virado dois riscos, a ruga sob o olho veio partida e sobrou um vão de pele dentro do aro de cada olho."""
    t = Tela(u, (0, 0)); pele = np.median(o[(62 + M):(66 + M), (33 + M):(37 + M), :3].reshape(-1, 3), 0); branco = np.array(u[int((58.4 + M) * E), int((52.2 + M) * E), :3]) * 255; a = np.linspace(0, 2 * np.pi, 40)
    t.cor([(44.95, 61.1), (45.7, 60.25), (49.6, 60.25), (49.6, 62.6), (44.4, 62.6)], pele); t.cor([(37.6, 62.8), (40.2, 62.7), (40.5, 61.85), (43.4, 61.95), (43.4, 63.1), (40.5, 64.1), (37.6, 64.1)], pele)
    t.traco(np.c_[47.1 + 1.95 * np.cos(a), 61.35 + 1.0 * np.sin(a) - .2 * np.cos(a)], .62); t.traco(curva([(38.3, 63.45), (40.4, 63.2), (42.6, 62.5)]), .5)
    t.cor([(47.95, 57.75), (50.1, 57.05), (50.1, 59.35), (48.3, 59.2), (47.85, 58.9)], branco); t.cor([(39.8, 59.5), (41.9, 59.2), (41.9, 60.7), (40.9, 60.45)], branco)
    return t.u.astype(np.float32)

def varios(*F):
    def f(u, o):
        for g in F: u = g(u, o)
        return u
    return f

def tapa(x0, y0, x1, y1, cor):
    """Pinta por baixo, na caixa: o que está vazado ou com resto da folha vira a cor dada; o traço fica."""
    def f(u, o):
        u = u.copy(); b = np.s_[round((y0 + M) * E):round((y1 + M) * E), round((x0 + M) * E):round((x1 + M) * E)]; z = u[b]; u[b] = z + (1 - z[..., 3:]) * np.array([*(v / 255 for v in cor), 1]); return u.astype(np.float32)
    return f

def preto(x0, y0, x1, y1):
    """O ponto claro que sobrou num traço cheio vira tinta."""
    def f(u, o): u = u.copy(); u[round((y0 + M) * E):round((y1 + M) * E), round((x0 + M) * E):round((x1 + M) * E)] = (0, 0, 0, 1); return u
    return f

def veia(u, o):
    """Lab Closet 540: a veia nascia de um borrão preto; em 1996 ela só encosta no contorno."""
    t = Tela(u, (0, 0)); t.cor([(20.6, 11.75), (23.7, 11.1), (23.9, 13.2), (22.9, 13.9), (20.6, 13.9)], (240, 240, 162)); t.traco([(22.1, 12.0), (22.7, 13.0), (23.4, 14.0), (24.2, 15.2)], .85, (74, 140, 78)); t.traco([(19.6, 11.79), (25, 10.08)], 1.15); return t.u

def unhas(u, o):
    """Intro Front Door 8: as unhas dos dois dedos dobrados viraram «!» e «5»; voltam a ser unhas, como nos quadros 7 e 9."""
    t = Tela(u, (0, 0)); pele, unha = (178, 179, 127), (198, 184, 160)
    t.cor([(34, 26), (39.2, 26), (39, 30), (38.3, 32), (37.5, 32.9), (33.9, 33.3)], pele); t.cor([(32.9, 36.6), (36.2, 36.4), (36.2, 40), (35.2, 42.4), (34.4, 43.4), (31.4, 43.4), (31.6, 41), (32.8, 39.6)], pele)
    for P in ([(35.5, 28.1), (36.3, 27.4), (37.5, 27.5), (38, 28.5), (37.6, 30.2), (37.2, 32.1), (36.2, 32.5), (34.9, 32.3), (35.2, 30.2)], [(33.6, 37.7), (34.4, 37.3), (35.1, 37.9), (35, 39.6), (34.6, 41.5), (33.9, 42.7), (32.9, 42.6), (32.7, 41.4), (33.2, 39.5)]): c = curva([*P, P[0]]); t.cor(c, unha); t.traco(c, .8)
    return t.u.astype(np.float32)

def talo(u, o):
    """Inventory 16: o talo fino da planta ficou furado e manchado entre os dois contornos; em 1996 é verde."""
    c = o[..., :3][(o[..., 3] > 250) & (o[..., 1] > 150)]; t = Tela(u, (0, 0)); t.cor([(40.4, 39.9), (41.3, 40), (40.9, 41.4), (39.4, 45), (37.6, 48.9), (36, 48.7), (37.75, 45), (39.6, 41.3)], tuple(np.median(c, 0))); t.traco(curva([(41.4, 41), (40.1, 43.6), (38.4, 47), (37.2, 50), (36.5, 52)]), .95); return t.u.astype(np.float32)

def esfumado(u, o):
    """Intro Sc.H 48: a sombra macia no branco do olho virou pontinhos. Só os pontos claros e cinzentos se alisam, entre si; traço, pupila e veia ficam."""
    c = u[..., :3]; m = (u[..., 3] > .98) & (c.max(-1) - c.min(-1) < .08); L, n = ndi.label(m & (c.max(-1) < .55), np.ones((3, 3))); t = np.bincount(L.ravel()); t[0] = 0; tinta = (t > 60)[L]; m &= ~ndi.binary_dilation(tinta, iterations=2)      # pontinho escuro solto também é sombra
    w = m.astype(np.float32); b = ndi.gaussian_filter(w, 4); s = np.stack([ndi.gaussian_filter(c[..., k] * w, 4) for k in range(3)], -1) / np.maximum(b, 1e-3)[..., None]; u = u.copy(); u[..., :3][m] = s[m]; return u.astype(np.float32)

def furos(lim=.55):
    """Intro Sc.M 10, 11 e 17: o contorno do cabelo e a sobrancelha saíram furadinhos de claro num quadro e cheios nos vizinhos. A falha clara mais estreita que 1 ponto se fecha, e só onde 1996 já é escuro; linha fina, dente e brilho do olho ficam."""
    def f(u, o):
        H, W = u.shape[:2]; o = np.asarray(o, np.float32); o = o / 255 if o.max() > 1.5 else o; hh, ww = o.shape[0] * E, o.shape[1] * E; k, h = (H - hh) // 2, (W - ww) // 2
        z = np.zeros((H, W), np.float32); z[k:k + hh, h:h + ww] = ndi.zoom(np.where(o[..., 3] > .9, o[..., :3].max(-1), 1), E, order=1, grid_mode=True, mode='nearest'); b = u[..., :3].max(-1); a = ndi.grey_opening(np.where(u[..., 3] > .9, b, 1), size=(6, 6)); m = (z > 0) & (z < lim) & (b > a + .02) & (u[..., 3] > .9)
        u = u.copy(); u[..., :3][m] *= (a[m] / np.maximum(b[m], .01))[:, None]; return u.astype(np.float32)
    return f

def mediana(u, o):
    """Intro Sc.B 28, 52, 55 e 56: o contorno macio de 1996 virou pontilhado em volta do olho, da sobrancelha e do cabelo. A mediana junta o pontilhado ao traço ou à cor; o traço, bem mais grosso que ela, fica no lugar."""
    return np.stack([ndi.median_filter(u[..., k], 7) for k in range(4)], -1).astype(np.float32)

def chapado(lim=.05, luz=.6, antes=None):
    """O granulado do ampliado no claro (Intro Lab Wide 339 a 347, a roupa do Wesley no choque: forte num quadro e fraco no outro) volta à cor chapada de 1996 daquele lugar. Só o que tem o mesmo matiz dela e pouca diferença, mais o pontinho solto; traço, veia e sombra de verdade ficam."""
    def f(u, o):
        u = antes(u, o) if antes else u; H, W = u.shape[:2]; o = np.asarray(o, np.float32); o = o / 255 if o.max() > 1.5 else o; hh, ww = o.shape[0] * E, o.shape[1] * E; k, h = (H - hh) // 2, (W - ww) // 2
        d = (ndi.maximum_filter(o, (3, 3, 1)) - ndi.minimum_filter(o, (3, 3, 1))).max(-1); m = (d < lim) & (ndi.minimum_filter(o[..., 3], 3) > .98) & (o[..., :3].max(-1) > luz)
        if not m.any(): return u
        w = m.astype(np.float32); b = ndi.gaussian_filter(w, 1); s = np.stack([ndi.gaussian_filter(o[..., q] * w, 1) for q in range(3)], -1) / np.maximum(b, 1e-3)[..., None]
        D, (a, z) = ndi.distance_transform_edt(~m, return_indices=True); S = np.zeros((H, W, 3), np.float32); P = np.zeros((H, W), bool); S[k:k + hh, h:h + ww] = np.kron(s[a, z], np.ones((E, E, 1))); P[k:k + hh, h:h + ww] = np.kron(D <= 4, np.ones((E, E))) > 0
        c = u[..., :3]; e = c - S; matiz = abs(e - S * ((e * S).sum(-1) / np.maximum((S * S).sum(-1), .01))[..., None]).max(-1) < .028; P &= u[..., 3] > .98
        L, n = ndi.label(~P | (e.min(-1) < -.2), np.ones((3, 3))); t = np.bincount(L.ravel(), minlength=n + 1); solto = ndi.binary_dilation((t < 40)[L] & (L > 0), iterations=2); traco = ndi.binary_dilation((t >= 40)[L] & (L > 0), iterations=1)
        M = P & ~traco & ((matiz & (abs(e).max(-1) < .22) & (e.max(-1) < .03)) | solto); u = u.copy(); u[..., :3][M] = S[M]
        pr = np.zeros((H, W), bool); pr[k:k + hh, h:h + ww] = np.kron((ndi.maximum_filter(o[..., :3].max(-1), 3) < .3) & (ndi.minimum_filter(o[..., 3], 3) > .98), np.ones((E, E))) > 0; L, n = ndi.label((u[..., :3].max(-1) > .16) | ~pr, np.ones((3, 3))); t = np.bincount(L.ravel(), minlength=n + 1); u[..., :3][ndi.binary_dilation((t < 40)[L] & (L > 0), iterations=2) & pr] = 0      # furinho claro no meio do preto
        return u.astype(np.float32)
    return f

def haste(*L, g=.85, cor=(104, 40, 102)):
    """A haste do cérebro no vidro (Lab) saiu listrada de claro; em 1996 o miolo dela é roxo cheio, entre os dois contornos."""
    def f(u, o):
        t = Tela(u, (0, 0))
        for P in L: t.traco(curva(P), 1.75); t.traco(curva(P), g, cor)
        return t.u.astype(np.float32)
    return f

def tampa(u, o):
    """Lab 491: a beira de baixo saiu em duas linhas com fiapos; em 1996 é uma só, grossa."""
    t = Tela(u, (0, 0)); L = curva([(1.7, 18.4), (6.5, 16), (12, 13.4), (18, 11.1), (26.4, 9)]); H, W = u.shape[:2]; im = Image.new('L', t.t); ImageDraw.Draw(im).polygon(t._p([*L, (31, 9), (31, 24), (-3, 24), (-3, 18.4)]), 255)
    t.u = t.u * (1 - np.asarray(im.reduce(Q), np.float32)[..., None] / 255); t.traco(L, 1.45); return t.u.astype(np.float32)

def cisco(u, o):
    """Pontinho solto que em 1996 é quase invisível e o ampliado escureceu: sai. Só nos desenhos da lista (bolha e faísca têm ponto de verdade)."""
    L, n = ndi.label(u[..., 3] > .08, np.ones((3, 3))); H, W = u.shape[:2]; a = np.zeros((H, W)); z = np.kron(o[..., 3], np.ones((E, E))); k = (H - z.shape[0]) // 2; h = (W - z.shape[1]) // 2; a[k:k + z.shape[0], h:h + z.shape[1]] = z
    if not n: return u
    I = np.arange(1, n + 1); ruim = (ndi.sum_labels(np.ones((H, W)), L, I) < 60) & (ndi.maximum(ndi.maximum_filter(a, 5), L, I) < 110); return (u * ~np.r_[False, ruim][L][..., None]).astype(np.float32)

def dentes(u, o):
    """Hall 2 613: a boca com dentes cinzentos virou um olho; volta a ser boca, como nos quadros 602 e 609."""
    t = Tela(u, (0, 0)); P = [(4.9, 6.9), (5.7, 5.5), (7.1, 4.4), (8.9, 3.7), (10.6, 3.5), (11.9, 4.2), (11.9, 5.3), (10.9, 5.9), (9, 6.4), (7, 7.1)]; c = curva([*P, P[0]])
    t.cor(c, (205, 212, 203)); [t.traco(L, .5) for L in ([(7.2, 4.4), (7.6, 6.9)], [(8.9, 3.7), (9.3, 6.3)], [(10.5, 3.5), (10.8, 5.9)])]; t.traco(c, .85); return t.u.astype(np.float32)

def risco(*L, g=.75):
    """Traço que existe em 1996 e o ampliado deixou de fazer."""
    def f(u, o):
        t = Tela(u, (0, 0)); [t.traco(P, g) for P in L]; return t.u.astype(np.float32)
    return f

def tinta(*P):
    """Mancha escura que saiu salpicada de claro: volta a ser cheia."""
    def f(u, o):
        t = Tela(u, (0, 0)); [t.cor(L, (0, 0, 0)) for L in P]; return t.u.astype(np.float32)
    return f

def vidro(cor):
    """Vão estreito de vidro entre traços que saiu preto meio transparente (os discos da máquina, Intro Lab Wide): vira vidro, com o traço por cima. Só onde 1996 não tem vazio por perto."""
    V = np.array(cor, np.float32) / 255; V[:3] *= V[3]
    def f(u, o):
        a = u[..., 3]; g = ndi.minimum_filter(o[..., 3], 3) > 90; g = np.repeat(np.repeat(g, E, 0), E, 1)
        if g.shape != a.shape: g = np.pad(g, M * E)
        k = g & (a < .97) & ((u[..., :3].max(-1) < .3 * a + .02) | (a < .95 * V[3])); t = np.clip((a - V[3]) / (1 - V[3]), 0, 1)[..., None]; u = u.copy(); u[k] = (V * (1 - t) + np.array([0, 0, 0, 1], np.float32) * t)[k]; return u.astype(np.float32)
    return f

def boca382(u, o):
    """Intro Lab Wide 382: a boca de lado virou dois borrões; volta a ser um risco, com a narina em cima, como em 1996."""
    t = Tela(u, (0, 0)); t.cor([(29.4, 32.6), (32, 31.2), (34.6, 30.4), (35.5, 31.6), (36.2, 33.2), (35.6, 35), (33, 36), (29.4, 36.6)], (255, 186, 0))
    t.traco(curva([(30.3, 34.6), (31.4, 33.7), (32.4, 32.6), (33.4, 33.4), (34.4, 33.5)]), .8); t.traco(curva([(34.3, 31.7), (35, 30.8), (36.2, 30.2)]), .8); t.traco([(35.2, 32.2), (36.7, 32.7)], .8); return t.u.astype(np.float32)

def _k(o, f, n=3): return np.repeat(np.repeat(f(o, (n, n, 1)), E, 0), E, 1).astype(np.float32) / 255

def _caixas(u, C):
    k = np.zeros(u.shape[:2], bool)
    for x0, y0, x1, y1 in C: k[round((y0 + M) * E):round((y1 + M) * E), round((x0 + M) * E):round((x1 + M) * E)] = True
    return k if C else ~k

def teto(*C):
    """Língua que saiu mais clara que em 1996: nas caixas, nenhum canal passa do maior que 1996 tem em volta."""
    def f(u, o):
        c = o.astype(np.float32); c[..., :3] *= c[..., 3:] / 255; k = _caixas(u, C) & (u[..., 3] > .97); u = u.copy(); u[k] = np.minimum(u, _k(c, ndi.maximum_filter))[k]; return u.astype(np.float32)
    return f

def roda(u, o):
    """Hall Closet, avião: o miolo da rodinha, roxo escuro em 1996, saiu vazado ou acinzentado. Miolo miúdo, fechado em tinta, que em 1996 tem roxo: enche de roxo."""
    c = o.astype(np.float32); r, g, b = c[..., 0], c[..., 1], c[..., 2]; roxo = (c[..., 3] > 110) & (b > r + 5) & (r > g * 1.35) & (b < 130) & (b > 18); roxo = np.repeat(np.repeat(ndi.maximum_filter(roxo, 3), E, 0), E, 1); lum = u[..., :3].max(-1)
    L, n = ndi.label((lum > .12) | (u[..., 3] < .8)); u = u.copy()
    for i, s in enumerate(ndi.find_objects(L), 1):
        k = L[s] == i; t = k.sum()
        if 6 <= t <= 260 and roxo[s][k].mean() > .6: z = tuple(slice(max(v.start - 2, 0), v.stop + 2) for v in s); k = ndi.gaussian_filter(ndi.binary_dilation(L[z] == i, iterations=1).astype(np.float32), .7)[..., None]; u[z] = u[z] * (1 - k) + np.array([62 / 255, 30 / 255, 82 / 255, 1], np.float32) * k
    return u.astype(np.float32)

def grao(u, o):
    """Pontinho escuro solto dentro de uma cor lisa, que em 1996 é só um tom abaixo: volta à cor em volta."""
    c = o[..., :3].max(-1).astype(np.float32); m = u[..., :3].max(-1); g = ndi.median_filter(m, 25); L, n = ndi.label((u[..., 3] > .97) & (m < .82 * g), np.ones((3, 3)))
    if not n: return u
    I = np.arange(1, n + 1); raso = np.repeat(np.repeat(ndi.minimum_filter(c, 3) > .62 * ndi.median_filter(c, 5), E, 0), E, 1); t = ndi.sum_labels(np.ones_like(m), L, I); q = ndi.minimum(raso, L, I); k = np.r_[False, (t < 60) & (q > 0)][L]
    if not k.any(): return u
    k = ndi.binary_dilation(k, iterations=3); u = u.copy(); j = ndi.distance_transform_edt(k, return_distances=False, return_indices=True); u[k] = u[j[0], j[1]][k]; return u

def limpo(u, o):
    """Pintura com ruído do disco (bola 126 e pote 725 do Hall Closet): o ampliado fez dele chuvisco, em volta e por dentro. Fora, a sombra rala sai; dentro, some o cisco e a cor, a de 1996, se alisa entre os traços."""
    u = u.copy(); a = u[..., 3]; esc = u[..., :3].max(-1) < .3 * a + .02; t = np.clip((a - .4) / .45, 0, 1); f = np.where(esc & (a < .97), t / np.maximum(a, 1e-3), 1)[..., None]; u = u * f
    L, n = ndi.label(u[..., 3] > .06, np.ones((3, 3))); t = np.bincount(L.ravel()); t[0] = 0; u[(t < 200)[L]] = 0
    lum = u[..., :3].max(-1); cheio = u[..., 3] > .97; L, n = ndi.label(cheio & (lum < .55), np.ones((3, 3))); t = np.bincount(L.ravel()); t[0] = 0; tinta = (t >= 36)[L] & (lum < .55); m = cheio & ~ndi.binary_dilation(tinta, iterations=1); vale = m & (lum > .4); w = vale.astype(np.float32)
    def macio(c, w, r): return np.stack([ndi.gaussian_filter(c[..., k] * w, r) for k in range(3)], -1) / np.maximum(ndi.gaussian_filter(w, r), 1e-3)[..., None]
    s = macio(u[..., :3], w, 2.5); q = np.repeat(np.repeat(o[..., :3].astype(np.float32) / 255 * (o[..., 3:] > 250), E, 0), E, 1); wq = (q.max(-1) > .55) * w; s += macio(q - s, wq, 5); u[..., :3][m] = np.clip(s, 0, 1)[m]; return u.astype(np.float32)

def boca237(u, o):
    """Hall Closet 237: a boquinha vermelha virou um borrão com um furo cor de pele; refeita como nos quadros 225 e 230."""
    t = Tela(u, (0, 0)); t.cor([(4.2, 9.2), (8.2, 9.2), (9.6, 11.5), (9.6, 15.2), (6, 15.4), (4.2, 13)], (240, 206, 152)); c = curva([(5.1, 10.2), (7, 10.6), (8.5, 12), (8.9, 13.6), (8, 14.8), (6.6, 14.3), (5.9, 12.6), (5.1, 10.2)])
    t.cor(c, (132, 36, 36)); t.cor([(7.3, 14.3), (7.4, 13.3), (8.3, 12.7), (8.6, 13.6), (8, 14.5)], (150, 96, 146)); t.traco(c, .85); return t.u.astype(np.float32)

def canto563(u, o):
    """Hall Closet 563: o canto da boca virou uma argola; em 1996 é um risco que sobe."""
    t = Tela(u, (0, 0)); t.cor([(19.9, 26.3), (22.6, 26.3), (22.6, 29.3), (19.9, 29.3)], (240, 190, 125)); t.traco(curva([(18.9, 28.6), (20.2, 28.5), (21.6, 27.5)]), .8); return t.u.astype(np.float32)

def leva_cor(de, para, x1=999, raio=.07, claro=2):
    """Quadro cortado na beira do palco, com pouca cor para o ampliado se guiar: a cor chapada volta à de 1996."""
    a, b = np.array(de, np.float32) / 255, np.array(para, np.float32) / 255
    def f(u, o):
        u = u.copy(); c = u[..., :3]; m = np.maximum(c.max(-1, keepdims=True), 1e-3); k = (np.abs(c / m - a / a.max()).max(-1) < raio) & (m[..., 0] < claro); k[:, round((x1 + M) * E):] = False; c[k] = np.minimum(c * b / a, u[..., 3:])[k]; return u
    return f

def limpa(u, o): return cisco(grao(u, o), o)

def boca142(u, o):
    """Bedroom 142: a boca em zigue-zague virou pontinhos soltos."""
    t = Tela(u, (0, 0)); t.cor([(20.6, 66.1), (23, 65.2), (26, 63.6), (31.6, 63.6), (31.6, 67.2), (28, 69.5), (24, 69.5), (20.6, 68)], (255, 184, 0))
    t.traco(curva([(20.6, 66.7), (22.4, 67.4), (24.2, 67.2)]), .8); t.traco(np.array([(24.2, 67.2), (24.9, 68.3), (27, 65.3), (26.5, 68.8), (29, 65.4), (28.8, 67.5), (30.8, 65.8)], float), .8); return t.u.astype(np.float32)

def azul(u, o):
    """Bedroom, fronha: a listra azul que saiu acinzentada sobe até o azul de 1996; a que já está nele não muda."""
    v = leva_cor((180, 203, 205), (195, 220, 230), raio=.045)(u, o); b = np.array([195, 220, 230], np.float32) / 255; v[..., :3] = np.maximum(u[..., :3], np.minimum(v[..., :3], b)); return v

def cinza(u, o):
    """Hall 3, o avô: a sobrancelha é cinza quase preta em 1996 (36, 36, 37) e saiu no verde-escuro da roupa do gladiador, a cor mais perto dela na cena."""
    c = o[..., :3].astype(int); k = (o[..., 3] > 200) & (np.abs(c - (36, 36, 37)).max(-1) < 12); k = np.repeat(np.repeat(ndi.maximum_filter(k, 3), E, 0), E, 1); v = u[..., :3]; m = v.max(-1); k &= (m > .02) & (m < .24) & (v[..., 1] > v[..., 0] + .008); u = u.copy(); u[..., :3][k] = (m[k] * .84)[:, None]; return u.astype(np.float32)

def puxador(u, o):
    """Hall 3 233: o puxador da porta virou rodelas soltas; volta a ser um puxador só, como nos quadros 209 e 210."""
    m = np.median(o[M + 66:M + 88, M + 30][:, :3], 0); t = Tela(u, (0, 0)); t.cor([(30, 67.6), (34.6, 67.6), (34.5, 86), (30, 86)], tuple(m))
    c = curva([(31.3, 69.9), (32.2, 68.9), (33.3, 69.4), (33.7, 71.2), (34.6, 74), (34.9, 77), (34.4, 80), (33.7, 82.6), (32.9, 84.4), (31.8, 84.2), (31.7, 82.3), (32.8, 79.6), (33.2, 76.8), (32.9, 74), (31.9, 72), (31.3, 69.9)])
    t.cor(c, (196, 190, 128)); t.traco(c, .75); return t.u.astype(np.float32)

PELE = (255, 184, 0)
def labios(ys, cor=(84, 20, 48), x=0.):
    """Hall 3, boca de frente num pedaço de 13 pontos: o bico dos lábios, à direita, virou um olho ou um rabisco. Volta a ser dois lábios com o vão escuro no meio (ys = começo, vão e fim)."""
    a, b, c = ys
    def f(u, o):
        t = Tela(u, (0, 0)); t.cor([(8.4, a - .2), (13 + x, a - .2), (13 + x, c + .2), (8.4, c + .2)], PELE); t.u[:, round((12.9 + x + M) * E):] = 0
        fora = curva([(10.3 + x, a - .3), (11.6 + x, a + .1), (12.4 + x, a + 1.1), (12.1 + x, b - .55), (11.6 + x, b), (12.2 + x, b + .6), (12.4 + x, c - 1), (11.6 + x, c - .1), (10.6 + x, c + .3)])
        im = Image.new('L', t.t); ImageDraw.Draw(im).polygon(t._p([*fora, (14 + x, c + .3), (14 + x, a - .3)]), 255); t.u = t.u * (1 - np.asarray(im.reduce(Q), np.float32)[..., None] / 255)
        t.traco(fora, .8); v = curva([(11.8 + x, b), (10.9 + x, b - .75), (10.1 + x, b - .1), (10.8 + x, b + .75), (11.8 + x, b)]); t.cor(v, cor); t.traco(v, .6); return t.u.astype(np.float32)
    return f

def dentes478(u, o):
    """Hall 3 478: um dente ganhou pupila."""
    t = Tela(u, (0, 0)); P = [(3.7, 7.9), (4, 6.6), (5.2, 5.4), (7, 4.7), (8.6, 4.1), (9.5, 4.7), (10.2, 5.7), (8.6, 6.4), (6.7, 7.4), (5, 8.2)]; c = curva([*P, P[0]]); t.cor(c, (226, 230, 226)); [t.traco(L, .55) for L in ([(5.4, 5.4), (5.9, 7.7)], [(7.2, 4.7), (7.8, 6.8)], [(8.7, 4.2), (9.4, 6)])]; t.traco(c, .8); return t.u.astype(np.float32)

def boca479(u, o):
    """Hall 3 479: a boca aberta é roxa escura em 1996; saiu com dentes verdes."""
    t = Tela(u, (0, 0)); P = [(3.6, 7.2), (4.2, 6), (5.4, 4.7), (6.9, 3.7), (8.3, 3.4), (8.2, 4.7), (7.4, 5.8), (5.6, 6.5)]; c = curva([*P, P[0]]); t.cor(c, (66, 26, 58)); t.traco(c, .75); return t.u.astype(np.float32)

def nariz(*L, limpa=(), g=.75):
    """Rosto miúdo: limpa a caixa com a cor da pele e refaz o traço."""
    def f(u, o):
        t = Tela(u, (0, 0)); [t.cor(P, PELE) for P in limpa]; [t.traco(curva(P), g) for P in L]; return t.u.astype(np.float32)
    return f

def pupila(u, o):
    """Bedroom 1 Closet, o olho que rola: a pupila é cinza quase preta em 1996 (26, 26, 26) e saiu marrom, a cor mais perto dela na cena."""
    c = o[..., :3].astype(int); k = (o[..., 3] > 200) & (c.max(-1) < 36) & (c.max(-1) - c.min(-1) < 7) & (c.max(-1) > 14); k = np.repeat(np.repeat(ndi.maximum_filter(k, 3), E, 0), E, 1); v = u[..., :3]; m = v.max(-1); k &= (m > .02) & (m < .2) & (v[..., 0] > v[..., 2] + .012); u = u.copy()
    u[..., :3][k] = np.minimum(m[k], 26 / 255)[:, None]; return u.astype(np.float32)

def sarda168(u, o):
    """Bedroom 1 Closet 168: a pinta do meio virou uma vírgula; volta a ser oval, como nos outros quadros."""
    t = Tela(u, (0, 0)); t.cor([(46.6, 39.3), (50.9, 39.3), (50.9, 45.4), (46.6, 45.4)], PELE); a = np.linspace(0, 2 * np.pi, 40); g = .3
    t.cor(np.stack([48.7 + 1.35 * np.cos(a) * np.cos(g) - 2.2 * np.sin(a) * np.sin(g), 42 + 1.35 * np.cos(a) * np.sin(g) + 2.2 * np.sin(a) * np.cos(g)], -1), (222, 110, 24)); return t.u.astype(np.float32)

def macico(u, o, lim=60):
    """Sobrancelha preta e grossa que saiu rala, como pincel seco: fecha os riscos claros só no miolo do que é preto cheio em 1996; a beira não muda."""
    k = ndi.minimum_filter((o[..., 3] > 165) & (o[..., :3].max(-1) < lim), 3); k = ndi.binary_dilation(np.repeat(np.repeat(k, E, 0), E, 1), np.ones((3, 3)), 2)
    d = np.clip(u[..., 3] - u[..., :3].max(-1), 0, 1); s = np.where(k, (ndi.grey_closing(d, 9) - d) / np.maximum(1 - d, 1e-3), 0)[..., None]; return (u * (1 - s) + np.array([0, 0, 0, 1], np.float32) * s).astype(np.float32)

BE = {**{i: azul for i in range(198, 272)}, **{i: leva_cor((148, 160, 116), (118, 148, 102), claro=.72) for i in range(423, 434)}, **{i: limpa for i in (313, 314, 315, 316, 317, 318, 324, 628, 632)}, **{i: grao for i in (367, 368, 369)}, 142: boca142, 358: risco([(45.5, 2), (45, 132.2)], [(11, 19.3), (37.7, 15.4), (36.5, 114.9), (10.3, 111.8), (11, 19.3)])}
HC = {**{i: grao for i in (214, 264, 286, 304, 305, 308, 792)}, **{i: cisco for i in (269, 271, 274, 279, 291, 293, 298, 473, 478, 481, 482, 801, 808, 809, 811, 812, 815)}, 697: leva_cor((205, 199, 199), (195, 199, 207), 12.5), 715: leva_cor((133, 85, 127), (120, 84, 136)),
      803: teto((49, 85, 63, 95)), 804: teto((53, 87, 66, 97)), 805: teto((40, 87, 53, 98)), 806: teto((42, 86, 56, 98)), **{i: roda for i in range(10, 51)}, 237: boca237, 563: canto563, 126: limpo, 725: limpo, 9: risco([(47.4, 19.6), (50, 21.9), (52.4, 23.8), (54.9, 21.4)], g=.8)}
H3 = {233: puxador, **{i: cisco for i in (290, 294, 342, 343, 344, 345, 346, 347, 348, 349, 350, 351, 352, 353, 354, 356, 365, 368, 392, 397, 409, 442, 124, 99, 111, 85)}, 96: vazia((10.3, 36, 14, 56)), **{i: cinza for i in (72, 73, 74, 306, 307, 308, 310, 311, 317)}, 474: labios((2, 5.4, 8)), 476: labios((1.6, 5, 8)), 523: labios((2.2, 6.4, 9.4), x=1), 478: dentes478, 479: boca479,
      177: nariz([(23.9, 32.6), (22.4, 32.5), (21.6, 31.6), (22.4, 30.7), (23.8, 31)], [(20.2, 34.2), (21.8, 33.4), (23.4, 33.2), (25.4, 32.5)], limpa=[[(20.1, 30.4), (23.4, 30.2), (24, 32.6), (23.8, 34.2), (20.1, 34.8)]]),
      178: nariz([(24.1, 32.6), (22.6, 32.5), (21.8, 31.6), (22.6, 30.7), (24, 31)], [(20.2, 34.9), (21.8, 33.9), (23.6, 33.4), (25.6, 32.6)], limpa=[[(20.2, 30.4), (23.6, 30.2), (24.2, 32.8), (24, 34.6), (22, 35.4), (20.2, 34.6)]]),
      235: nariz([(7, 24.7), (8.4, 24.4), (9.6, 25), (10.3, 26.1)], limpa=[[(6.3, 23.8), (11.2, 23.8), (11.2, 26.6), (6.3, 26.2)]]), 160: nariz(limpa=[[(23.7, 34.9), (25.3, 34.9), (25.1, 36.2), (23.7, 36.2)]])}
B1 = {**{i: pupila for i in (95, 96, 97, *range(115, 139))}, **{i: leva_cor((164, 126, 66), (124, 98, 42), claro=.74) for i in (12, 13, 14, 17)}, **{i: cisco for i in (38, 67, 68, 70, 195, 204, 208, 300, 343)}, 168: sarda168}
IK = {i: cisco if i in (12, 68, 86) else limpa for i in range(1, 202) if i not in (15, 22, 42)}      # 15, 22 e 42 têm barba de pontinhos; em 12, 68 e 86 a limpeza de dentro come traço
IDC = {**{i: cisco for i in range(156)}, 14: varios(cisco, macico, tapa(144, 238, 148, 242.5, (10, 10, 10)))}      # Intro Drod Closeup: ciscos soltos fora do desenho; 14 tinha furinho na ponta da sobrancelha e riscos cinza na pupila
B2 = {i: cisco for i in (1136, 1139, 1140, 1141, 1145)}      # Bedroom 2: ciscos soltos fora dos frascos
def grosso(u, o): return macico(u, o, 95)      # sobrancelha em marrom-escuro, mais rala em 1996
BA = {**{i: varios(grosso, cisco) for i in range(425, 451)}, **{i: cisco for i in (749, 750, 751, 752)}, 311: vazia((19.5, 14.6, 23, 17))}      # Bathroom: sobrancelha grossa rala em KITTY LITTER, ciscos soltos e fiapo sob o olho no 311

def sobra(x0, y0, x1, y1):
    """Na caixa, o claro sem cor que sobrou da folha entre dois contornos sai (Hall Closet 258: um filete branco entre a manga e a lapela do gênio, à vista sobre o corpo vermelho)."""
    def f(u, o):
        u = u.copy(); b = np.s_[round((y0 + M) * E):round((y1 + M) * E), round((x0 + M) * E):round((x1 + M) * E)]; z = u[b]; u[b] = z * (1 - ndi.gaussian_filter(ndi.binary_dilation(z[..., :3].min(-1) > .33).astype(np.float32), .5))[..., None]; return u.astype(np.float32)
    return f

def guidao(canos, extra, g=(1.8, .95)):
    """Intro Sc.A 10 e 12: os canos do guidão saíram com o contorno pontilhado e manchas rosadas; refeitos em linha limpa, no cinza de 1996 e na grossura dos outros quadros. g = grossura com o contorno e só do cinza."""
    def f(u, o):
        t = Tela(u, (0, 0)); c = o[..., :3].astype(int); q = np.zeros(c.shape[:2], bool); q[31 + M:40 + M, 19 + M:31 + M] = True; q &= (o[..., 3] > 240) & (c[..., 2] - c[..., 0] > 14) & (c[..., 2] - c[..., 0] < 40) & (c.max(-1) > 95) & (c.max(-1) < 150); cinza = tuple(np.median(c[q], 0))
        for k, cor in zip(g, ((0, 0, 0), cinza)): [t.traco(P, k, cor) for P in canos]
        extra(t, c, cinza); return t.u.astype(np.float32)
    return f

def _g10(t, c, cinza):
    t.traco([(25.5, 37.9), (25.3, 39)], 1.5, cinza)
    P = [(20.9, 37.3), (23.4, 38.4), (23.4, 39.7), (21.3, 39.5)]; t.cor(P, (0, 0, 0)); im = Image.new('L', t.t); ImageDraw.Draw(im).polygon(t._p([(21.1, 37.3), (23.3, 38.75), (22.5, 39), (21.6, 38.6)]), 255); t.u = t.u * (1 - np.asarray(im.reduce(Q), np.float32)[..., None] / 255)      # o caco claro entre a perna e o cano é fundo em 1996

def _g12(t, c, cinza):
    t.cor([(15.9, 37.1), (17, 37.1), (18.3, 37.2), (19.4, 36.8), (19.9, 36.1), (21.2, 36.7), (21.3, 37.5), (20.3, 38.5), (18.7, 38.8), (17, 38.6), (16.2, 38.1)], tuple(np.median(c[37 + M:39 + M, 17 + M:20 + M].reshape(-1, 3), 0)))      # barra da camisa sem os ciscos

MAO = {('Hall Closet', 258): sobra(30.4, 33, 32.4, 52), ('Intro Sc.A', 10): guidao([[(18, 33.6), (27.9, 31.1)], [(27.2, 32), (25.7, 37.4), (25.3, 39.1)], [(19.8, 34.8), (25.3, 38.1)]], _g10), ('Intro Sc.A', 12): guidao([[(19.9, 34.6), (29.1, 30.6)]], _g12, (1.62, 1.14)),
       **{(c, i): grosso for c, L in {'Hall 1': (405, 406, 407), 'Hall 2': (576, 577, 578)}.items() for i in L}, **{('Intro Sc.M', i): macico for i in (0, 1, 3, 12, 13, 14, 15, 17, 20)}, ('Intro Sc.M', 17): varios(macico, tinta([(150, 150.8), (153.4, 150.6), (153.4, 152.6), (150, 153.4)])), ('Intro Sc.M', 20): varios(macico, tinta([(128.6, 113.9), (129.6, 112.4), (131.8, 112), (131.4, 113.8), (129.4, 114.6)])), **{('Intro Drod Closeup', i): f for i, f in IDC.items()}, **{('Bedroom 2', i): f for i, f in B2.items()}, **{('Bathroom', i): f for i, f in BA.items()}, ('Trophy Room Closeup', 1): cisco, **{('Intro Sc.K', i): f for i, f in IK.items()}, **{('Bedroom 1 Closet', i): f for i, f in B1.items()}, **{('Hall 3', i): f for i, f in H3.items()}, **{('Bedroom', i): f for i, f in BE.items()}, **{('Hall Closet', i): f for i, f in HC.items()},
       ('Intro Lab Wide', 382): boca382, **{('Intro Lab Wide', i): vidro((245, 249, 209, 128)) for i in (215, 217)}, **{('Intro Lab Wide', i): vidro((243, 177, 235, 128)) for i in range(71, 82)}, **{('Intro Lab Wide', i): esfumado for i in (354, 355, 356)}, **{('Intro Lab Wide', i): chapado() if i < 348 else esfumado for i in range(338, 354)}, **{('Intro Sc.B', i): mediana for i in (28, 52, 55, 56)}, **{('Intro Sc.M', i): furos() for i in (11, 17)}, ('Bedroom 1 Closet', 176): cara176, ('Lab Game', 11): vazia((40, -2, 50.4, 6)), ('Intro Sc.M', 10): varios(furos(), preto(183.4, 74.6, 185, 77), preto(183.4, 77, 186, 79.2)), **{('Intro Sc.I', i): tapa(6.8, 6.3, 9.3, 14.5, (247, 214, 185)) for i in range(10, 15)},      # Sc.I: a borda da mandíbula deixava à vista um fio do contorno da cabeça de trás
       
       ('Hall 2', 613): dentes, ('Hall 2', 377): risco([(24, 71.5), (24.3, 68.5)], [(26.7, 72.8), (27.2, 70.2)]), ('Hall 2', 385): tinta([(20.8, 50.4), (18.6, 52.5), (17.9, 55), (17.4, 57), (18.5, 56.5), (19.8, 54.5), (20.7, 52.5)], [(6, 34.6), (7.6, 35.8), (9.1, 36.8), (8.6, 37.5), (6.6, 36.4)]),
       ('Lab', 228): haste([(10.3, 25), (9.8, 27), (9.2, 29.2)], [(13.2, 25), (13.4, 27), (13.4, 29.2)], g=.75), ('Lab', 469): haste([(11.2, 32.6), (12.9, 36), (14.6, 39.2)], [(14.3, 31.6), (16.4, 33.2), (18.7, 34.8)]), ('Lab', 477): haste([(15.6, 35), (16.4, 37.6), (16.8, 40), (16.6, 41.7)], [(19.6, 34), (20.4, 36), (20.9, 38)]), ('Lab', 480): haste([(21.4, 34.6), (22.3, 36.6), (23.2, 38.6)]),
       ('Lab', 491): tampa, **{('Lab', i): cisco for i in (270, 364, 485, 486, 487, 508, 512, 533)}, ('Intro Sc.H', 48): esfumado, ('Inventory', 16): talo, ('Intro Front Door', 8): unhas, ('Intro Sc.A', 15): olho_branco(13, 13, 25, 25), ('Hall 1', 124): tira, ('Hall 2', 147): tira, ('Hall 3', 241): tira, ('Hall 1', 22): olho_branco(9, 24, 27, 38, (238, 246, 204)), ('Lab Closet', 117): preto(50, 99.6, 52.8, 101.3), ('Lab Closet', 504): varios(tapa(40, 53, 45, 60, (238, 238, 238)), tapa(47.5, 44.5, 52.5, 48.5, (179, 179, 127))), ('Lab Closet', 540): veia,
       **{('Lab', i): tomadas for i in range(518, 530)}, ('Lab', 439): alavanca, ('Lab', 509): frasco, ('Lab', 511): furo}      # {(cena, desenho): função(u, o) → u}
# Rostos que esperam outra tentativa ficam como o ampliado os fez: {cena: desenhos}. Vazio desde 22/12: os quatro grupos que estavam aqui foram redesenhados em amplo_nariz.py.
ESPERA = {}
def rosto(c, i, u, o):
    """Nariz e boca do Wesley pequeno: os redesenhados à mão (amplo_nariz.py) ou os que o amplo_transplante.py trouxe de um quadro vizinho que saiu bem."""
    if i in ESPERA.get(c, ()): return u
    if (c, i) in amplo_nariz.FEITOS: return amplo_nariz.FEITOS[c, i](u, o)
    if (c, i) not in amplo_rostos.ROSTOS: return u
    import base64, io
    x, y, b = amplo_rostos.ROSTOS[c, i]; z = np.asarray(Image.open(io.BytesIO(base64.b64decode(b))).convert('RGBA'), np.float32) / 255; h = len(z) // 2; m = z[:h, :, 3:]; s = np.s_[y:y + h, x:x + z.shape[1]]; u = u.copy(); u[s] = u[s] * (1 - m) + np.dstack([z[:h, :, :3], z[h:, :, :1]]) * m; return u.astype(np.float32)

def retoca(c, i, u, o):
    l = amplo_letras.letreiro(c, i, o); f = MAO.get((c, i)); u = u if l is None else l; return amplo_tracos.refaz(c, i, amplo_olhos.risca_olhos(c, i, amplo_consertos.conserta(c, i, u, rosto(c, i, f(u, o) if f else u, o), o), o), o)
