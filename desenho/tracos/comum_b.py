# Ferramentas das cenas (quartos, banheiro, lavanderia, cozinha, abertura e final). Tudo em pontos do palco. Ver amplo_tracos.py.
from amplo_tracos import *
VINHO, ROSA, LARANJA, BRANCO = (160, 34, 96), (236, 84, 190), (232, 106, 4), (250, 250, 240)

def em(C, f):
    """Ponto da curva C na fração f do comprimento."""
    C = np.asarray(C, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(C, axis=0).T))]; return np.array([np.interp(f * s[-1], s, C[:, k]) for k in (0, 1)])
def corta(C, x0=None, x1=None):
    """Pedaço da curva entre x0 e x1."""
    C = np.asarray(C, float); return C[(C[:, 0] >= (x0 if x0 is not None else -1e9)) & (C[:, 0] <= (x1 if x1 is not None else 1e9))]
def grade(sup, inf, n, meio=False, a=0., b=1.):
    """Riscos entre n dentes, da curva de cima à de baixo; meio = a linha entre as duas fileiras."""
    R = [[tuple(em(sup, a + (b - a) * k / n)), tuple(em(inf, a + (b - a) * k / n))] for k in range(1, n)]
    if meio: R.append([tuple((em(sup, f) + em(inf, f)) / 2) for f in np.linspace(0, 1, 12)])
    return R

def fala(pele=(), limpa=(), dentro=None, cor=VINHO, lingua=None, dentes=(), cheio=(), tr=(), gi=.62, gd=.36):
    """Só o meio da peça, de novo. Na ordem: pele = formas na cor da pele; limpa = formas transparentes; dentro = a boca aberta, com língua e riscos dos dentes cortados por ela; cheio = [(forma, cor)]; tr = [(curva, grossura)]."""
    def f(u, canto):
        from amplo_mao import Tela
        t = Tela(u, canto)
        for P in pele: pinta(t, forma(t, P), PELE)
        for P in limpa: t.u = t.u * (1 - forma(t, P))
        if dentro is not None:
            m = forma(t, dentro); pinta(t, m, cor)
            if lingua is not None: pinta(t, np.minimum(m, forma(t, lingua)), ROSA)
            for d in dentes: risca(t, d, gd)
            risca(t, junta(dentro, dentro[:1]), gi)
        for P, c in cheio: pinta(t, forma(t, P), c)
        for P, g in tr: risca(t, P, g)
        return t.u.astype(np.float32)
    return f

def bocarra(sup, inf, x0, vao=(), pele=None, fora=(), g=.78, dentes=0, meio=False, lingua=None, cor=VINHO, frente=None, mais=(), cheio=(), zig=()):
    """Boca aberta do Wesley: lábio de cima (sup) e de baixo (inf), da ponta da frente ao canto, onde se juntam. x0 = (x no de cima, x no de baixo) em que começa o escuro; antes dele o vão entre os lábios é vazado.
    vao = pontos da beira da frente do escuro; fora = pontos por fora do vão, da ponta de cima à de baixo; pele = formas a cobrir antes; zig = canto em zigue-zague."""
    A, B = liso(*sup), liso(*inf); s = 1 if A[-1][0] > A[0][0] else -1; a0, b0 = x0
    d = lambda C, x: C[(C[:, 0] - x) * s >= 0]; e = lambda C, x: C[(C[:, 0] - x) * s <= 0]
    V = liso(tuple(d(A, a0)[0]), *vao, tuple(d(B, b0)[0])); D = junta(d(A, a0), d(B, b0)[::-1], V[::-1]); vazio = junta(e(A, a0), V, e(B, b0)[::-1], fora[::-1])
    if len(zig): D = junta(d(A, a0), zig, d(B, b0)[::-1], V[::-1]); mais = [*mais, (junta(A[-1:], zig, B[-1:]), .6)]      # os dentinhos do canto: pontas do fim do lábio de cima até o fim do de baixo
    if not fora: k = np.array([-1.2 * s, 0]); fora = [tuple(A[0] + k + [0, .5]), tuple(A[0] * .5 + B[0] * .5 + 2 * k), tuple(B[0] + k)]; vazio = junta(e(A, a0), V, e(B, b0)[::-1], fora[::-1])
    if pele is None:                                                    # cobre a linha velha de cima e as cerdas de baixo, sem encostar na ponta do queixo
        z = np.clip(np.linspace(-.1, 1.7, len(B)), 0, 1)[:, None]; pele = [junta(A + np.array([0, -.75]) - np.linspace(0, 1.6, len(A))[:, None] * [0, 1], [A[-1] + [1.5 * s, -.6], A[-1] + [1.2 * s, 1.3], *([(A[-1] + [.4 * s, 2.6])] if len(zig) else [])], (B + [0, .6] + z * [0, 1.5])[::-1])]
    R = grade(d(A, a0), d(B, b0), dentes, meio) if dentes else ()
    return fala(pele, [vazio], D, BRANCO if dentes else cor, lingua, R, cheio, [(A, g), (B, g), *mais])

def nariz(x, y, rx=1.6, ry=1.1, g=0, t=.66): E = elipse(x, y, rx, ry, g); return (E, PELE), (junta(E, E[:1]), t)
def risco(*P, g=.72, quina=()): return (junta(liso(*P), quina) if len(quina) else liso(*P), g)    # linha macia que acaba em zigue-zague de pontas retas
def retoque(pele=(), narizes=(), tr=(), **k): return fala(pele, cheio=[n[0] for n in narizes], tr=[*tr, *[n[1] for n in narizes]], **k)

# Segunda volta (23/12, 13:50): olho entediado e traço, pela irmã grande (Bathroom 452 e 454: pálpebra preta que afina na ponta, meia-lua creme de contorno fino, pupila encostada no lado para onde ele olha, bolsa fina embaixo)
from amplo_olhos import meia
def olhar(E, limpa=(), pele=(), tr=(), cheio=(), antes=()):
    """Olhos em meia-lua pendurados na pálpebra. E = [(x0, y0, x1, y1, altura, pupila ao longo da pálpebra ou None, raio dela, fundo 0 a 1[, cor, contorno, altura da pupila])]. Na ordem: limpa (transparente), pele, antes [(forma, cor)], olhos, cheio, tr."""
    def f(u, canto):
        from amplo_mao import Tela
        t = Tela(u, canto)
        for P in limpa: t.u = t.u * (1 - forma(t, P))
        for P in pele: pinta(t, forma(t, P), PELE)
        for P, c in antes: pinta(t, forma(t, P), c)
        for e in E:
            x0, y0, x1, y1, h, p, r, k, *z = e; B, q = meia(x0, y0, x1, y1, h, p, r or 1, k, z[2] if len(z) > 2 else None); m = forma(t, B); pinta(t, m, z[0] if z and z[0] else OLHO)
            if q: pinta(t, np.minimum(m, forma(t, elipse(*q))), PRETO)
            risca(t, B, z[1] if len(z) > 1 else .6)
        for P, c in cheio: pinta(t, forma(t, P), c)
        for P, g in tr: risca(t, P, g)
        return t.u.astype(np.float32)
    return f

def engrossa(r, caixa=None, lim=.42):
    """Todo traço preto da peça r pontos mais grosso de cada lado (só dentro da caixa, se houver), para combinar com o quadro vizinho."""
    from scipy import ndimage as ndi
    def f(u, canto):
        a = u[..., 3]; v = u[..., :3].max(-1) / np.maximum(a, 1e-6); k = np.clip((lim - v) / .22, 0, 1) * a; k[(u[..., 2] - u[..., 0] > .12 * a)] = 0      # o calção azul-escuro não é traço
        z = 3; R = int(np.ceil(r * 4 * z)); y, x = np.mgrid[-R:R + 1, -R:R + 1]; g = ndi.grey_dilation(ndi.zoom(k, z, order=1), footprint=x * x + y * y <= (r * 4 * z) ** 2 + .5); h, w = k.shape; g = np.maximum(g[:h * z, :w * z].reshape(h, z, w, z).mean((1, 3)), k)
        if caixa: Y, X = np.mgrid[:h, :w] / 4 - 4 + .125; X = X + canto[0]; Y = Y + canto[1]; g = np.where((X > caixa[0]) & (X < caixa[2]) & (Y > caixa[1]) & (Y < caixa[3]), g, 0)
        g = g[..., None]; o = u * (1 - g); o[..., 3:] += g; return o.astype(np.float32)
    return f

def junto(*F):
    """Um conserto depois do outro."""
    def f(u, canto):
        for g in F: u = g(u, canto)
        return u
    return f

def pontas(e, q, k=.72, s=1, alto=1., g=.66, limpa=(), solto=None):
    """O canto da boca fechada em zigue-zague, o «M» da irmã grande (Hall 2 475, Bedroom 2 1163), no lugar da ponta única. e = onde a linha da boca acaba e começa o zigue-zague; q = um ponto da linha que fica, uns 3 pontos para a frente.
    s = 1: o rosto olha para a direita; -1: para a esquerda. k = tamanho (1 = o da irmã); alto = estica a altura; limpa = formas a mais na cor da pele; solto = pontas próprias, contadas de e."""
    x, y = e; M = [(x + s * a * k, y + b * k * alto) for a, b in (solto or ((0, 0), (-.2, -4), (-2.7, -.3), (-3.5, -4.9), (-6.9, .5)))]; w = max(4.8, 7 * k)
    p = [(x - s * w, y - 5 * k * alto), (x + s * .3, y - 4.6 * k * alto), (x + s * .9, y - 1.3), (x + s * .5, y + .8), (x - s * .4 * w, y + 2.4), (x - s * w, y + 2.4)]
    def f(u, canto):
        c = round((q[0] - canto[0] + 4) * 4); l = (np.arange(u.shape[0]) + .5) / 4 - 4 + canto[1]; d = u[:, c - 1:c + 2, 3].mean(1) * (u[:, c - 1:c + 2, :3].max((1, 2)) < .35) * (abs(l - q[1]) < 1.6); b = (l * d).sum() / d.sum() if d.sum() > .5 else q[1]      # o ponto da frente cai no meio da linha que já está lá
        return fala([p, *limpa], tr=[([(q[0], b), e], g + .06), (reta(*M), g)])(u, canto)
    return f

def miudo(pal, sil, linha, fundo, E, n, pontas_=((.5, -1.5), (1.1, .5), (1.7, -1.1), (2.6, .9)), g=.6, dorso=(), mais=()):
    """Rosto de uns 20 pontos, olhando para a esquerda, da pálpebra para baixo, de novo: pal = pálpebra; sil = perfil dela até a boca; linha = a boca, da frente ao começo do zigue-zague; fundo = por onde passa a área a limpar, da frente da boca à outra ponta da pálpebra; E = olhos de `olhar`; n = centro do nariz."""
    S = liso(*sil); L = liso(*linha); e = L[-1]; N = elipse(*n, 1.05, .62, -6)
    return olhar(E, limpa=[junta(S, [(x - 3, y + .2) for x, y in S[::-1]])], pele=[junta(S, fundo, liso(*pal)[::-1])], cheio=[(N, PELE)], tr=[(S, g), (junta(L, [e + np.array(q) for q in pontas_]), g), (junta(N, N[:1]), .48), (liso(*pal), .8), *mais])

def narina(x, y, a=2.1, b=1.1, r=0, folga=1.15, limpa=(), tr=(), g=.52):
    """O nariz aberto onde virou mancha preta; folga = quanto a pele limpa passa dele."""
    N = elipse(x, y, a, b, r); return fala([elipse(x, y, a + folga, b + folga, r)] * (folga > 0) + [*limpa], cheio=[(N, PELE)], tr=[(junta(N, N[:1]), g), *tr])
def canto(e, q, L=8.4, h=3, d=1, s=-1, limpa=(), g=.7, bicos=None):
    """O zigue-zague de três bicos: L = comprimento, h = altura, d = quanto desce até o fim. A limpeza segue a mesma descida."""
    bicos = bicos or (((.03, -1), (.27, .05), (.35, -1.05), (.6, .1), (.68, -.75), (1, .1)) if L > 7 else ((.03, -1), (.38, .02), (.5, -1.1), (1, .1)))
    f = lambda t, y: (-s * L * t, y + d * t)
    pts = [(0, 0)] + [f(t, y * h) for t, y in bicos]
    x, y = e; P = [(x + a, y + b) for a, b in (f(-.02, -h - .6), f(1.18, -h - .4), f(1.18, 1.9), f(-.02, 1.9))]
    return pontas(e, q, k=.3, s=s, g=g, solto=[(a * s / .3, b / .3) for a, b in pts], limpa=[P, *limpa])

def fecha_embaixo(x0, x1, g=.75):
    """Contorno que falta embaixo da peça: linha pela borda da pele, de x0 a x1."""
    def f(u, canto):
        a = u[..., 3] > .5; X = (np.arange(a.shape[1]) + .5) / 4 - 4 + canto[0]; Y = (np.arange(a.shape[0]) + .5) / 4 - 4 + canto[1]
        P = [(X[c], Y[np.flatnonzero(a[:, c])[-1]] - .3) for c in np.flatnonzero((X > x0) & (X < x1)) if a[:, c].any()]; return fala(tr=[(liso(*P[::6], P[-1]), g)])(u, canto)
    return f
