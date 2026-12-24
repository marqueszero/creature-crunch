# A carta do animador presa ao perfil de cada cabeça, com língua onde 1996 tem rosa. Tudo da carta em pontos dela (0,0 = canto do desenho grande em 1996).
from amplo_tracos import *
import amplo_carta as _K
# por carta: ponta do lábio de cima (onde o perfil do rosto chega) | o que cortar (o risco de nariz que ela traz) | língua (x, y, rx, ry, giro) dentro da boca
P = {'lab-closet-559': ((8.1, 10.8), [(-4, -4), (14.5, -4), (14.5, 9.8), (-4, 9.8)], (16, 24, 3.6, 2.4, 20)),
     'lab-closet-593': ((28.6, 19.6), [(22.5, -4), (37, -4), (37, 18.6), (22.5, 18.6)], (17.5, 30, 5.2, 2.6, -8)),
     'lab-closet-595': ((28.2, 12), [(22, -4), (39, -4), (39, 11), (22, 11)], (17, 22, 5.6, 3.6, -12)),
     'lab-closet-594': ((30, 13.6), [(23, -4), (43, -4), (43, 12.4), (23, 12.4)], (27, 15.6, 4, 2.6, -8)),
     'lab-closet-592': ((30, 12.6), [(23, -4), (43, -4), (43, 11.4), (23, 11.4)], None),
     'lab-closet-561': ((3.2, 13), [(-4, -4), (10, -4), (10, 12.8), (-4, 12.8)], None),
     'lab-closet-560': ((12.4, 10), [(6.5, -4), (24, -4), (24, 9), (6.5, 9)], None),
     'bedroom-2-closeup-28': ((64, 33), [(50, -4), (90, -4), (90, 31), (50, 31)], None),
     'lab-closet-555': ((24.5, 9), [(18, -4), (34, -4), (34, 7), (18, 7)], None)}
ESQ = {'lab-closet-557', 'lab-closet-558', 'lab-closet-559', 'lab-closet-560', 'lab-closet-561'} | {f'game-room-{i}' for i in range(932, 944)}      # cartas que olham para a esquerda
def leva(A, p): x, y = p; a, b, c, d, e, f = A; return (a * x + b * y + c, d * x + e * y + f)
def _macio(f, q):
    """A pele da carta acaba em rampa, e não em corte, à esquerda de q: corte seco sobre a pele deixava um fio claro."""
    if q is None: return f
    def h(u, canto):
        from amplo_mao import E, M
        a = f(u, canto); Y = canto[1] - M + (np.arange(a.shape[0]) + .5) / E; X = canto[0] - M + (np.arange(a.shape[1]) + .5) / E
        r = np.clip((Y - q[1] + .2) / 1.8, 0, 1)[:, None]; k = np.clip((X - q[0] + .3) / .6, 0, 1)[None]; return (a * np.maximum(r, k)[..., None]).astype(np.float32)
    return h
def boca_de(nome, A, n=None, k=1, em=None, gira=0, lingua=False, labio=None, olho=None, linha=.76, dentro=.5, corta=(), tr=(), por_cima=()):
    """Carta presa ao nariz: n = onde o perfil sai de baixo do nariz (ou None: a carta vai como está). labio = para onde vai a ponta do lábio de cima (a carta inteira anda). olho = acima desta altura a carta não entra, para não cobrir o olho (sem ele, a altura de n). k = quanto cresce, em volta de `em` (ponto do palco; sem ele, o lábio). lingua: True = a da tabela; ou (x, y, rx, ry, giro)."""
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
    """Uma função atrás da outra na mesma peça: limpa, redesenha, põe a carta por cima (mantem=True)."""
    def f(u, canto):
        for g in F: u = g(u, canto)
        return u
    return f
def anel(x, y, k=.14, gira=0, lado=1, nome='bedroom-2-closeup-28', linha=.7, dentro=.45):
    """Só o beiço redondo da carta 28 do closeup («ô»), com o meio em (x, y) do palco; lado = -1 olha para a esquerda."""
    A = aumenta((k * lado, 0, x - 66 * k * lado, 0, k, y - 50 * k), 1, x, y, gira); s = lado
    return carta(nome, A, linha=linha, dentro=dentro, mantem=True, corta=[[leva(A, q) for q in ((-10, -10), (47, -10), (47, 68), (53, 100), (-10, 100))], [leva(A, q) for q in ((40, -10), (100, -10), (100, 29), (40, 29))], [leva(A, q) for q in ((40, 79), (100, 79), (100, 100), (40, 100))]])
def beijo(n, x, y, fundo, K, r=(.75, 1.15), alto=2.4, baixo=2.3, pregas=(), volta=None):
    """Bico pequeno de lado, olhando para a direita, no contorno de 1996: do nariz n ao beiço de cima, o furinho em (x, y) na beira do rosto, o beiço de baixo, a frente do queixo até y = fundo e a linha até K."""
    cima = liso(n, ((n[0] + x) / 2 + .1, min((n[1] + y - alto) / 2, y - alto + .1)), (x - .3, y - alto + .1), (x + 1, y - alto + 1), (x + .9, y - alto + 1.8), (x - .1, y - r[1] + .1))
    sob = liso((x - .1, y + r[1] - .1), (x + 1, y + r[1] + .5), (x + .8, y + r[1] + 1.4), (x - .2, y + baixo), (x - .3, (y + baixo + fundo) / 2 + .2), (x - 1.1, fundo - .5), (x - 3, fundo), ((x - 3 + K[0]) / 2, (fundo + K[1]) / 2 + .15), K)
    furo = elipse(x, y, *r); v = volta or [(K[0], K[1] - 1), (K[0] + .6, y), (n[0] - 3, n[1])]
    return nova([(junta(cima, [(x - .3, y)], sob, v), PELE), (furo, ESCURO)], [(cima, .74), (sob, .76), (furo, .6), *[(liso(*q), .5) for q in pregas]])
CINZA = (172, 172, 172)
def chave(a, b, r=1.95, lado=1, w=.95, furo=None):
    """Uma chave: argola com o meio em a, ponta em b, dois dentes do lado dado; furo = onde fica o furo da argola (sem ele, no meio)."""
    a, b, r = np.array(a, float), np.array(b, float), r + .3; d = (b - a) / np.hypot(*(b - a)); n = np.array((-d[1], d[0])) * lado; p = lambda s, t: tuple(b - d * s + n * t)
    H = np.array([tuple(a + n * w), p(3.1, w), p(3.1, w + 1), p(2.1, w + 1), p(2.1, w), p(1.2, w), p(1.2, w + 1), p(.1, w + 1), p(0, -w * .4), p(.3, -w), tuple(a - n * w), tuple(a + n * w)]); f = elipse(*(furo or a), .5, .6)
    return depois(por_cima(cheio=[(H, CINZA)], tr=[(H, .56)]), por_cima(cheio=[(elipse(*a, r, r), CINZA), (f, PRETO)], tr=[(elipse(*a, r, r), .6)]))
def dentes(P, meio=None, riscos=(), g=.62, gd=.42, limpa=(), cheio=(), tr=()):
    """Fileira de dentes no lugar da de 1996: P = contorno; meio = a linha entre os de cima e os de baixo; riscos = as divisórias. Vai por cima do que está lá."""
    L = liso(*P, P[0])
    return por_cima(limpa=limpa, cheio=[*cheio, (L, DENTE)], tr=[(L, g), *([(liso(*meio), g * .85)] if meio else []), *[(reta(*r), gd) for r in riscos], *tr])
def fala_dentes(n, cima, baixo, beico, queixo, canto, riscos, lingua=None, g=.6):
    """Fala miúda de lado, olhando para a direita, no contorno de 1996: n = saída do nariz; cima/baixo = as beiras da faixa de dentes, do lábio ao canto; beico = ponta do beiço de baixo; queixo = dali pela frente e por baixo até o pescoço; canto = as pontas do zigue-zague, a partir do canto; riscos = divisórias."""
    a, b = liso(*cima), liso(*baixo); perfil = liso(n, ((n[0] + cima[0][0]) / 2 - .1, (n[1] + cima[0][1]) / 2), cima[0]); Q = liso(beico, *queixo); B = liso(beico, *baixo)
    x = min(canto[-1][0], queixo[-1][0]) - 1.2; pele = junta(perfil, [baixo[0]], [beico], Q, [(x, queixo[-1][1] - 1.2), (x, cima[0][1]), (n[0] - 3, n[1])]); faixa = junta(a, b[::-1])
    L = [(elipse(*lingua), LINGUA)] if lingua else []; t = [(liso(*[(lingua[0] + lingua[2] * np.cos(w), lingua[1] + lingua[3] * np.sin(w)) for w in np.linspace(-.5, 3.4, 7)]), .5)] if lingua else []
    return nova([(pele, PELE), (faixa, DENTE), *L], [(perfil, .74), (Q, .76), (a, g), (B, g), (reta(cima[-1], *canto), .56), *[(reta(*r), .4) for r in riscos], *t])
def fala_aberta(n, labio, F, C, T, Z, G, beico, queixo, lingua=None, dentes=None, canto=None):
    """Fala miúda de lado, olhando para a direita, na abertura de 1996. n = saída do nariz; labio = ponta do beiço de cima; o roxo: F frente alta, C fundo alto, T fundo, Z canto, G frente baixa; beico = ponta do beiço de baixo; queixo = dali pela frente e por baixo até o pescoço; lingua = (x, y, rx, ry[, giro]), cortada pela boca; dentes = altura da fileira de cima, da frente ao fundo; canto = pontas do zigue-zague."""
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
    """A orelha passando pelo meio da cabeça na virada (modelo: 288 do Hall 2, Lab Closet 371): a = começo da aba, p = a ponta, b = canto de baixo; fora = a beira de baixo da fatia laranja, de b a p; dentro = a beira de baixo da aba, de b a p. e = quanto apagar em volta."""
    aba = liso(a, ((a[0] + p[0]) / 2, (a[1] + p[1]) / 2 + .45), p); F, D = liso(b, *fora, p), liso(b, *dentro, p); V = np.array([a, p, *fora[::-1], b], float); c = V.mean(0); d = V - c; V = c + d * (1 + e / np.maximum(np.hypot(d[:, 0], d[:, 1]), .1))[:, None]
    q, r = np.array(dentro[len(dentro) // 2], float), np.array(fora[len(fora) // 2], float); R = [(reta(tuple(q + (r - q) * .12), tuple(q + (r - q) * .6)), .34)] if risco else []
    return por_cima(cheio=[(V, PELE), (junta(F, D[::-1]), LARANJA), *antes], tr=[(aba, .6), (D, .5), (F, .66), *R])
def ziguezague(x, y, k=1, g=.56, alto=2.1, giro=0, lado=1):
    """A boca fechada das andadas de costas: a linha que entra em (x, y), vindo da beira do rosto, acaba em pontas (a ficha do Wesley, item 1). k = tamanho; lado = -1: o rosto olha para a direita."""
    c, s = np.cos(np.radians(giro)), np.sin(np.radians(giro)); P = [(0, 0), (1.6, .1), (2.3, -1.6), (3, .5), (3.7, -1), (4.4, .8)]
    return por_cima(cheio=[(elipse(x + 3.2 * k * lado, y - .2, 2.5 * k, alto * k, giro), PELE)], tr=[(reta(*[(x + k * lado * (a * c - b * s), y + k * (a * s + b * c)) for a, b in P]), g)])
def clareia(u, canto):
    """Dente cinza vira branco sem mexer no desenho: só o que não tem cor (cinza) muda; linha preta, pele e língua ficam. Só em peça de boca."""
    u = np.array(u, np.float32); c = u[..., :3] * 255; v = c.mean(2); w = np.clip((30 - (c.max(2) - c.min(2))) / 10, 0, 1)[..., None]
    u[..., :3] = c * (1 - w) + np.clip((v - 70) / 130, 0, 1)[..., None] * np.array(DENTE, np.float32) * w; u[..., :3] /= 255
    return u
def clareia_em(D, *I):
    for i in I: D[i] = depois(D[i], clareia) if i in D else clareia
