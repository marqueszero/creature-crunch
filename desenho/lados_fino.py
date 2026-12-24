"""A sala larga tecida em 4 vezes e reduzida a 1× só no fim, pela média da área, como o desenho de 1996: a borda da lateral sai tão seca quanto a do miolo.
O caminho em 1× (lados_base.Sala) roda igual e escolhe os retalhos; aqui eles são postos de novo, no mesmo lugar, com a tinta do cenário já ampliado e consertado (fundo-g). Só as salas de FINAS passam por aqui."""
import os
import numpy as np
from scipy import ndimage as ndi
from PIL import Image
import contorno, retalho
from lados_base import Sala, LADO, ALT, W, fun
from recorta import RAIZ, MIDIA, desenho, acerta
K = 4; N = LADO * K; FUNDOS = os.environ.get('CC_FUNDOS_G', '../dados/fundos')
XS = np.r_[(np.arange(N) + .5) / K - LADO, 640 + (np.arange(N) + .5) / K]; YS = (np.arange(ALT * K) + .5) / K   # as duas laterais lado a lado, em pontos do jogo
LUZ = np.array([.3, .59, .11], np.float32)

def rep(a, k=K): return np.repeat(np.repeat(a, k, 0), k, 1)
def fora(a): return np.concatenate([a[:, :LADO], a[:, LADO + 640:]], 1)
def sobe(a, k=K):
    a = np.asarray(a, np.float32); h, w = a.shape[:2]; z = [np.asarray(Image.fromarray(a[..., c], 'F').resize((w * k, h * k), Image.BILINEAR)) for c in range(a.shape[2])]; return np.stack(z, -1)
def le(a, y, x): return np.stack([ndi.map_coordinates(a[..., c], [y, x], order=1, mode='nearest') for c in range(a.shape[-1])], -1)
class Tinta:
    """Uma imagem da sala nos dois tamanhos: a = 480×854 em 1×; g = só as laterais, em K vezes. Conta e espelho valem para as duas."""
    __array_priority__ = 100; __array_ufunc__ = None
    def __init__(s, a, g): s.a, s.g = a, g
    def __array__(s, dtype=None, copy=None): return np.asarray(s.a, dtype)
    def _outro(s, o):
        if isinstance(o, Tinta): return o.a, o.g
        o = np.asarray(o, np.float32)
        if o.ndim < 2: return o, o
        g = o
        if o.shape[0] == ALT: g = np.repeat(g, K, 0)
        if o.shape[1] == W: g = np.repeat(fora(g), K, 1)
        return o, g
    def _faz(s, o, f): a, g = s._outro(o); return Tinta(f(s.a, a), f(s.g, g))
    def __mul__(s, o): return s._faz(o, lambda a, b: a * b)
    __rmul__ = __mul__
    def __add__(s, o): return s._faz(o, lambda a, b: a + b)
    __radd__ = __add__
    def __getitem__(s, i): assert i == (slice(None), slice(None, None, -1)); return Tinta(s.a[i], s.g[i])

def replica(f, esc, largura, P, O, ok):
    """O tecido do retalho.tece com os mesmos retalhos, na imagem K vezes maior: cada um acerta a emenda em até meio ponto, e o corte é refeito fino."""
    H, L = f.shape[:2]; p, o = P * K, O * K; S = p - o; ny = max(j for j, *_ in esc) + 1; nx = max(i for _, i, *_ in esc) + 1; tela = np.zeros((ny * S + o, o + nx * S + o, 3), np.float32); tem = np.zeros(tela.shape[:2], bool); tela[:H, :o] = f[:, L - o:]; tem[:H, :o] = rep(ok[:, -O:])
    for j, i, Y, X in esc:
        y, x = j * S, i * S; alvo = tela[y:y + p, x:x + p]; t = tem[y:y + p, x:x + p]; Y, X = Y * K, X * K; m_ = t[::2, ::2, None]; n = max(m_.sum(), 1); C = []
        for a in (0, -2, 2, -1, 1):
            for b in (0, -2, 2, -1, 1):
                if 0 <= Y + a and Y + a + p <= H and 0 <= X + b and X + b + p <= L: C.append(((((f[Y + a:Y + a + p:2, X + b:X + b + p:2] - alvo[::2, ::2]) ** 2) * m_).sum() / n, a, b))
        _, a, b = min(C); g = f[Y + a:Y + a + p, X + b:X + b + p]; d = ((g - alvo) ** 2).sum(-1); v = np.zeros((p, p), np.float32)
        if t[:, :o].all(): v[:, :o] = retalho._corte(d[:, :o])
        elif t[:, :o].any(): v[:, :o] = np.where(t[:, :o], np.linspace(1, 0, o), 0)
        if j: v[:o] = np.maximum(v[:o], retalho._corte(d[:o].T).T)
        m = (v * t)[..., None]; alvo[:] = alvo * m + g * (1 - m); tem[y:y + p, x:x + p] = True
    return tela[:H, o:o + largura * K]

class Fina(Sala):
    seco = .3                                                # quanto sobra do macio das beiras desenhadas (1× já amacia sozinho ao reduzir)
    def __init__(s, pasta, semente=1996):
        super().__init__(pasta, semente); g = Image.open(f'{FUNDOS}/{pasta}/fundo-g.webp').convert('RGB'); s.G = s._casa(np.asarray(g.resize((640 * K, 480 * K), Image.LANCZOS), np.float32), s.F); s.G0 = s.G; s.C = s.C0 = s.cheia(s.G, s.F); s.g = np.zeros((ALT * K, 2 * N, 3), np.float32)
    def _casa(s, G, F):
        """O grão miúdo que o ampliador alisou volta, fora das bordas; o tom fica o de 1996. A coluna da beira, que o disco traz com cor trocada, repete a vizinha."""
        for c, v in ((slice(0, 6), slice(6, 12)), (slice(-6, None), slice(-12, -6))): G[:, c] = G[:, v][:, ::-1]
        d = F - np.stack([np.asarray(Image.fromarray(G[..., k], 'F').reduce(K)) for k in range(3)], -1); L = F @ LUZ; b = np.exp(-(ndi.maximum_filter(ndi.gaussian_gradient_magnitude(L, .8), 3) / 12.) ** 2)[..., None]; lento = np.stack([ndi.gaussian_filter(d[..., k], 3) for k in range(3)], -1)
        return np.clip(G + sobe(lento) + rep((d - lento) * b), 0, 255)
    def cheia(s, G, F):
        """Para a textura forte (racha, salpico): reduzida, é exatamente a de 1996."""
        return np.clip(G + rep(F - np.stack([np.asarray(Image.fromarray(G[..., k], 'F').reduce(K)) for k in range(3)], -1)), 0, 255)
    def usa(s, L=()):
        super().usa(L)
        if not len(L): s.G, s.C = s.G0, s.C0; return
        o = Image.fromarray(s.G0.round().astype(np.uint8)).convert('RGBA'); n = next(k for k, c in MIDIA['cenas'].items() if c['pasta'] == s.pasta)
        for i in L: im, x, y = desenho(n, i); im = s._peca(n, i, Image.fromarray(acerta(np.array(im), x))); X, Y = x * K, y * K; o.alpha_composite(im.crop((max(-X, 0), max(-Y, 0), im.width, im.height)), (max(X, 0), max(Y, 0)))
        s.G = np.asarray(o.convert('RGB')).astype(np.float32); s.C = s.cheia(s.G, s.F)
    def _peca(s, n, i, im):
        a = np.asarray(im, np.float32); a = np.concatenate([a[..., :3] * a[..., 3:] / 255, a[..., 3:]], -1); z = np.stack([np.asarray(Image.fromarray(a[..., k], 'F').resize((im.width * K, im.height * K), Image.BICUBIC)) for k in range(4)], -1)
        al = np.clip((z[..., 3:] - 127.5) * 2.2 + 127.5, 0, 255); return Image.fromarray(np.concatenate([np.clip(z[..., :3] / np.maximum(z[..., 3:], 1) * 255, 0, 255), al], -1).round().astype(np.uint8))
    # ---------- pintar: em 1× como sempre, e nas laterais em K vezes, só no retângulo do polígono
    def _mask(s, pols, macio):
        sg = macio * K * (s.seco if macio <= .6 else 1); f = int(3 * sg) + 2; R = []
        for x0, c0 in ((-LADO, 0), (640, N)):
            P = [(np.asarray(p, float) - [x0, 0]) * K for p in pols]; q = np.vstack(P); a, b = max(int(q[:, 0].min()) - f, 0), min(int(q[:, 0].max()) + f + 1, N); c, d = max(int(q[:, 1].min()) - f, 0), min(int(q[:, 1].max()) + f + 1, ALT * K)
            if a >= b or c >= d: continue
            a_, b_, c_, d_ = a - f, b + f, c - f, d + f; m = contorno.pinta([p - [a_, c_] for p in P], d_ - c_, b_ - a_, 1.); m = ndi.gaussian_filter(m, sg, mode='nearest') if sg > .2 else m; R.append((slice(c, d), slice(c0 + a, c0 + b), m[c - c_:d - c_, a - a_:b - a_]))
        return R
    @staticmethod
    def _lista(pols): return [pols] if isinstance(pols, np.ndarray) or not isinstance(pols[0][0], (list, tuple, np.ndarray)) else pols
    def _corta(s, t, ys, xs):
        if isinstance(t, Tinta): return t.g[ys, xs]
        t = np.asarray(t, np.float32)
        if t.ndim < 2: return t
        c = np.arange(xs.start, xs.stop) // K; c = np.where(c >= LADO, c + 640, c); return t[np.arange(ys.start, ys.stop)[:, None] // K, c[None]]
    def pinta(s, pols, tinta, macio=.35, forca=1.):
        super().pinta(pols, tinta, macio, forca)
        for ys, xs, m in s._mask(s._lista(pols), macio): m = (m * forca)[..., None]; s.g[ys, xs] = s.g[ys, xs] * (1 - m) + s._corta(tinta, ys, xs) * m
    def sombra(s, pols, f, macio=1.2):
        super().sombra(pols, f, macio)
        for ys, xs, m in s._mask(s._lista(pols), macio): m = m[..., None]; s.g[ys, xs] *= 1 - m + np.asarray(f, np.float32) * m
    def copia(s, pol, dx, dy, ex=1., ey=1., macio=.35, tom=1.):
        x = (np.arange(W) + .5 - LADO - dx) / ex; y = (np.arange(ALT) + .5 - dy) / ey; Y, X = np.meshgrid(y, x, indexing='ij'); Yg, Xg = np.meshgrid((YS - dy) / ey, (XS - dx) / ex, indexing='ij'); t = np.asarray(tom, np.float32)
        s.pinta([np.asarray(pol, float) * [ex, ey] + [dx, dy]], Tinta(le(s.F, Y - .5, X - .5) * t, le(s.G, Yg * K - .5, Xg * K - .5) * t), macio)
    # ---------- tinta
    def _anota(s, faz, *a, **k):
        """Roda o caminho de 1× guardando os retalhos escolhidos."""
        import lados_base; s.nota = {}; z = lados_base._tece
        def anotado(f, ok, *b, **c): esc = []; r = z(f, ok, *b, anota=esc, **c); s.nota.update(esc=esc, ok=ok, fonte=f, bruto=r, P=c['P'], O=c['O']); return r
        lados_base._tece = anotado
        try: return faz(*a, **k)
        finally: lados_base._tece = z
    def tecido(s, lado, T, B, modo='reto', alc=150, **k):
        a = s._anota(super().tecido, lado, T, B, modo=modo, alc=alc, guarda=s.__dict__.setdefault('meio', {}), **k); 
        if modo == 'reto' or k.get('nitido'): return Tinta(a, rep(fora(a)))     # sem entortar, o 1× já é o ponto de 1996 inteiro
        g = s.meio; H, r, f1 = g['H'], g['r'], g['f']; V = g['V']; T, B = fun(T), fun(B); e, sg = (640., 1) if lado == 'd' else (0., -1); x = e + sg * ((np.arange(-alc * K, 0) + .5) / K); v = (np.arange(H * K) + .5)[:, None] / K
        Y = np.repeat(v, len(x), 1) if modo == 'reto' else v + T(x) if modo == 'segue' else T(x) + v / H * (B(x) - T(x)); Y = np.broadcast_to(Y, (H * K, len(x)))
        if 'esc' in s.nota:
            n = s.nota; f = le(s.C, Y * K - .5, np.broadcast_to(x * K - .5, Y.shape)); base = n['fonte'] - f1; R = replica(f + sobe(base), n['esc'], LADO + 6, n['P'], n['O'], n['ok']) + sobe(r - n['bruto'])
        elif k.get('inteiro'): f = le(s.C, Y * K - .5, np.broadcast_to(x * K - .5, Y.shape)); c = (alc - g['d']) * K; R = f[:, c:c + (LADO + 6) * K] + sobe(r - g['cru'])
        else: R = rep(r)
        XX = np.broadcast_to(XS, (ALT * K, 2 * N)); u = (XX - 640) if lado == 'd' else -XX; Yg = np.broadcast_to(YS[:, None], XX.shape); return Tinta(a, np.clip(le(R, np.clip(V(Yg, XX), .5 / K, H - .5 / K) * K - .5, np.clip(u, .5 / K, LADO + 5) * K - .5), 0, 255))
    def fluxo(s, lado, linhas, alc=120, sem=(), sig=12, perto=30, suave=0, graos=1., **k):
        """O perfil da beira, altura por altura, é a mediana das colunas perto dela: a borda fica seca mesmo onde a linha medida erra meio ponto. O grão perde o que sobrou das bordas e volta com a força que tem em cada altura."""
        a = s._anota(super().fluxo, lado, linhas, alc=alc, sem=sem, sig=sig, perto=perto, suave=suave, graos=graos, **k); n = s.nota; e = 640. if lado == 'd' else 0.; L = sorted(linhas, key=lambda f: float(f(e))); k0 = np.array([float(f(e)) for f in L]); k_ = np.r_[k0[0] - 400, k0, k0[-1] + 400]
        x = e + (1 if lado == 'd' else -1) * (np.arange(-alc * K, 0) + .5) / K; C = np.stack([np.asarray(f(x), float) * np.ones(len(x)) for f in L]); C = np.vstack([C[:1] - 400, C, C[-1:] + 400]); Y = np.stack([np.interp(YS, k_, C[:, j]) for j in range(len(x))], 1); X = np.broadcast_to(x, Y.shape); f = le(s.G, Y * K - .5, X * K - .5); ok = (Y >= 0) & (Y <= ALT)
        for p in sem: m = contorno.pinta([np.asarray(p, float)], ALT, 640, 1.); ok &= ndi.map_coordinates(m, [Y - .5, X - .5], order=1, mode='nearest') < .05
        w = ok.astype(np.float32); q = np.exp(-(np.arange(alc * K)[::-1] / K / perto)).astype(np.float32); z = w * q; soma = z.sum(1); bom = soma > 1.4 * K
        ordem = np.argsort(f, 1); t = np.empty((ALT * K, 3), np.float32)
        for c in range(3): acum = np.cumsum(np.take_along_axis(z, ordem[..., c], 1), 1); i = (acum < soma[:, None] / 2).sum(1).clip(0, alc * K - 1); t[:, c] = np.take_along_axis(f[..., c], np.take_along_axis(ordem[..., c], i[:, None], 1), 1)[:, 0]
        t = np.stack([np.interp(np.arange(ALT * K), np.nonzero(bom)[0], t[bom, c]) for c in range(3)], -1)
        if suave: t = ndi.gaussian_filter1d(t, suave * K, axis=0, mode='nearest')
        # perto de borda forte o que sobra não é grão, é a linha medida errando meio ponto: ali entra o grão limpo do lado, espelhado
        forte = ndi.maximum_filter1d(np.abs(ndi.gaussian_filter1d(t, .5 * K, axis=0, order=1, mode='nearest')).max(-1) * K, 3 * K) > 14; limpo = np.nonzero(~forte)[0]
        # tom local ao longo da linha e o que sobra: o grão
        g = lambda a_: ndi.gaussian_filter1d(a_, sig * K, axis=1, mode='nearest'); den = np.maximum(g(w), 1e-3); res = np.stack([f[..., c] - g(f[..., c] * w) / den for c in range(3)], -1) * w[..., None]
        if len(limpo) > 20: j = np.arange(ALT * K); c = limpo[np.abs(limpo[None] - j[:, None]).argmin(1)]; v = np.clip(2 * c - j, 0, ALT * K - 1); v = np.where(forte[v], c, v); v = np.where(forte, v, j); res, ok = res[v], ok[v]
        if sig <= 12:
            f0 = np.sqrt((res[:, ::3] ** 2).mean((1, 2)))
            for eixo in (1, 0): res = res - .85 * ndi.gaussian_filter1d(res, 2.2 * K, axis=eixo, mode='nearest')
            res *= np.clip(ndi.gaussian_filter1d(f0, 2 * K) / np.maximum(ndi.gaussian_filter1d(np.sqrt((res[:, ::3] ** 2).mean((1, 2))), 2 * K), .1), 1, 1.25)[:, None, None]     # tracinho deitado não é grão (com sig largo é textura: tijolo, tábua)
        l = np.abs(res).max(-1); l[~ok] = np.nan
        with np.errstate(all='ignore'):
            import warnings; warnings.simplefilter('ignore'); mad = np.nanmedian(l, 1) * 1.48
        mad = np.nan_to_num(mad, nan=float(np.nanmedian(mad))); mad = ndi.minimum_filter1d(ndi.median_filter(mad, 3 * K, mode='nearest'), 5 * K, mode='nearest'); mad = np.maximum(ndi.gaussian_filter1d(mad, 1.5 * K, mode='nearest'), .4); m = np.abs(res).max(-1) / mad[:, None]; corta = np.minimum(2.6 / np.maximum(m, 1e-6), 1); res = res * (corta / mad[:, None])[..., None]
        fina = float(np.median(mad)) * .7; mad_ = np.maximum(mad, fina); res = res * (mad / mad_)[:, None, None]   # altura quase lisa não empresta o grão dela aumentado
        r = replica(res, n['esc'], LADO + 6, n['P'], n['O'], n['ok']) * mad[:, None, None] * graos; nv = s.r2.standard_normal((ALT, LADO + 46)) if hasattr(s, 'r2') else np.random.default_rng(s.n).standard_normal((ALT, LADO + 46)); nv = ndi.gaussian_filter(nv, 14)[:, 20:26 + LADO]; nv = sobe((nv / nv.std() * .012 * np.minimum(np.arange(LADO + 6) / 30, 1))[..., None]); r = np.clip(r + t[:, None] * (1 + nv), 0, 255)
        XX = XS; C = np.stack([np.asarray(f_(XX), float) * np.ones(len(XX)) for f_ in L]); C = np.vstack([C[:1] - 400, C, C[-1:] + 400]); V = np.stack([np.interp(YS, C[:, j], k_) for j in range(len(XX))], 1); u = (XX - 640) if lado == 'd' else -XX
        o = le(r, np.clip(V, .5 / K, ALT - .5 / K) * K - .5, np.broadcast_to(np.clip(u, .5 / K, LADO + 5) * K - .5, V.shape)); o[:, u < 0] = s.g[:, u < 0]; return Tinta(a, o)
    def beirada(s, lado, linhas, x1=None, grao=2.6, mancha=1.6, usa=3):
        e = 640. if lado == 'd' else 0.; L = sorted(linhas, key=lambda f: float(f(e))); k = np.array([float(f(e)) for f in L]); k_ = np.r_[k[0] - 400, k, k[-1] + 400]; F = s.F[:, 640 - usa:] if lado == 'd' else s.F[:, :usa]; Fg = s.G[:, (640 - usa) * K:] if lado == 'd' else s.G[:, :usa * K]; c, cg = np.median(F, 1), np.median(Fg, 1); o = s.campo((100, 100, 100), grao, mancha) / 100.; g = rep(fora(o))
        for a, X, Y, col, q in ((o, np.arange(W) + .5 - LADO, np.arange(ALT) + .5, c, .5), (g, XS, YS, cg, .5 / K)):
            for j in np.nonzero((X < 0) if lado == 'e' else (X > 640))[0]: v = np.array([float(f(X[j])) for f in L]); V = np.clip(np.interp(Y, np.r_[v[0] - 400, v, v[-1] + 400], k_), q, ALT - q); a[:, j] *= np.stack([np.interp(V, Y, col[:, i]) for i in range(3)], -1)
        s.pinta([s.ret(-114, -5, 2, 484) if lado == 'e' else s.ret(638, -5, 754, 484)], Tinta(o, g), 0)
    # ---------- a emenda, medida e desfeita em K vezes
    def _tira(s, lado): return s.g[:, :N][:, ::-1] if lado == 'e' else s.g[:, N:]            # vista: a coluna 0 é a da emenda
    def iguala(s, lado, y0=0, y1=ALT, n=12, some=60., alto=9, teto=26):
        super().iguala(lado, y0, y1, n, some, alto, teto); G = s.G if lado == 'd' else s.G[:, ::-1]; t = s._tira(lado); y = slice(y0 * K, y1 * K); k = np.median(G[y, -n * K:], 1) - np.median(t[y, :n * K], 1); k = np.where(np.abs(k).max(1, keepdims=True) > teto, np.nan, k); k = np.stack([np.interp(np.arange(len(k)), np.nonzero(~np.isnan(q))[0], q[~np.isnan(q)]) if (~np.isnan(q)).any() else q * 0 for q in k.T], 1)
        k = ndi.gaussian_filter1d(ndi.median_filter(k, ((2 * alto + 1) * K, 1), mode='nearest'), alto / 2 * K, axis=0, mode='nearest'); t[y] = np.clip(t[y] + k[:, None] * np.exp(-(np.arange(N) / K / some) ** 1.5)[None, :, None], 0, 255)
    def cola(s, lado, y0=0, y1=ALT, some=14., alto=1.5, n=2, teto=60, some_y=0):
        G = s.G if lado == 'd' else s.G[:, ::-1]; t = s._tira(lado); y = slice(y0 * K, y1 * K); k = np.clip(ndi.gaussian_filter1d(G[y, -n * K:].mean(1) - t[y, :n * K].mean(1), alto * K, axis=0, mode='nearest'), -teto, teto)
        if some_y: k = k * np.clip((y1 - np.arange(y0 * K, y1 * K) / K) / some_y, 0, 1)[:, None]
        t[y] = np.clip(t[y] + k[:, None] * np.exp(-(np.arange(N) / K / some) ** 1.6)[None, :, None], 0, 255)
    def enxerta(s, a, lado, x0, dy=0, vira=False, some=60., alto=8, n=6, estica=1.):
        u = (np.arange(N) + .5) / K; X = x0 + (u if (lado == 'd') != vira else -u) / estica; Y = np.broadcast_to(YS[:, None] - dy, (ALT * K, N)); Z = le(s.G, Y * K - .5, np.broadcast_to(X, Y.shape) * K - .5); G = s.G if lado == 'd' else s.G[:, ::-1]; d = G[:, -n * K:].mean(1) - Z[:, :n * K].mean(1); g = ndi.gaussian_filter1d(d, alto / 2 * K, axis=0, mode='nearest')
        Z = np.clip(Z + g[:, None] * np.exp(-(u / some) ** 1.6)[None, :, None] + (d - g)[:, None] * np.exp(-(u / (some * .4)) ** 1.6)[None, :, None], 0, 255); o = s.g.copy()
        if lado == 'd': o[:, N:] = Z
        else: o[:, :N] = Z[:, ::-1]
        return Tinta(a, o)
    aperta = .5
    def _seca(s, z):
        """A borda de 1996 cabe quase toda em um ponto; a média da área deixa um pouco menos. Aperta só onde há borda, sem passar das cores vizinhas."""
        b = np.stack([ndi.gaussian_filter(z[..., k], .7) for k in range(3)], -1); a, c = ndi.minimum_filter(z, (3, 3, 1)), ndi.maximum_filter(z, (3, 3, 1)); m = np.clip(((c - a).max(-1) - 18) / 24, 0, 1)[..., None]; return np.clip(z + s.aperta * m * (z - b), a, c)
    def imagem(s):
        g = np.stack([np.asarray(Image.fromarray(s.g[..., k], 'F').reduce(K)) for k in range(3)], -1); g = np.concatenate([s._seca(g[:, :LADO]), s._seca(g[:, LADO:])], 1); o = s.a.copy(); o[:, :LADO] = g[:, :LADO]; o[:, LADO + 640:] = g[:, LADO:]; return Image.fromarray(o.round().clip(0, 255).astype(np.uint8))
FINAS = {'ante-room', 'bathroom', 'game-room', 'bedroom', 'bedroom-2', 'foyer', 'furnace', 'game-room-closeup', 'green-house', 'greenhouse-closeup', 'hall-1', 'hall-3', 'intro-sc-a', 'intro-sc-c', 'intro-sc-d', 'intro-sc-i', 'intro-sc-k', 'intro-sc-w', 'kitchen', 'lab-closet', 'library', 'outro-sc-24', 'outro-sc-26'}
def sala(n): return Fina(n) if n in FINAS and not os.environ.get('CC_GROSSA') else Sala(n)
