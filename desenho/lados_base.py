"""Base das salas largas em 1× (854×480, como se fossem de 1996). O miolo é o do disco; as laterais são tecidas com a tinta dele e desenhadas por cima.
Coordenadas do jogo: o palco vai de 0 a 640, o largo de -107 a 747. Lado 'e' = esquerda, 'd' = direita."""
import os
import numpy as np
from scipy import ndimage as ndi
from PIL import Image
import contorno
from retalho import tece as _tece
from lab_lados import curva
from recorta import RAIZ, MIDIA, desenho, acerta
LADO, ALT, W = 107, 480, 854

def cte(v): return lambda x: np.zeros_like(np.asarray(x, float)) + v
def fun(f): return f if callable(f) else cte(f)
def desl(f, d): return lambda x: fun(f)(x) + d
def linha(*pts):
    """Linha quebrada por pontos (x crescente), que segue reta para fora das pontas."""
    p = np.array(sorted(pts), float)
    def f(x):
        x = np.asarray(x, float); y = np.interp(x, p[:, 0], p[:, 1]); a, b = p[0], p[1]; c, d = p[-2], p[-1]
        y = np.where(x < a[0], a[1] + (x - a[0]) * (b[1] - a[1]) / (b[0] - a[0]), y); return np.where(x > d[0], d[1] + (x - d[0]) * (d[1] - c[1]) / (d[0] - c[0]), y)
    return f

def tece(f, ok, *a, solto=None, **k):
    """Se a limpeza não deixou retalho inteiro, tece com a tinta sem limpar."""
    try: return _tece(f, ok, *a, **k)
    except ValueError:
        if solto is None: raise
        return _tece(f, solto, *a, **k)

class Sala:
    def __init__(s, pasta, semente=1996):
        s.pasta = pasta; im = np.array(Image.open(f'{RAIZ}/cenas/{pasta}/fundo.webp').convert('RGB')).astype(np.float32); s.r = np.random.default_rng(semente); s.n = semente
        for c, v in ((0, 1), (639, 638)):                   # coluna da borda com vermelho e azul trocados em 30 fundos: repete a vizinha
            if np.abs(im[:, c] - im[:, v]).mean() > 6: im[:, c] = im[:, v]
        s.F = im; s.a = np.zeros((ALT, W, 3), np.float32); s.a[:, LADO:LADO + 640] = im; s.fora = np.ones(W, bool); s.fora[LADO:LADO + 640] = False
        s.L = im @ np.array([.3, .59, .11], np.float32)
    def usa(s, L=()):
        """De onde sai a tinta: o cenário, ou o cenário com estes desenhos por cima (tapete e rodapé que estão sempre na cena)."""
        if not hasattr(s, 'F0'): s.F0 = s.F.copy()
        o = Image.fromarray(s.F0.astype(np.uint8)).convert('RGBA'); n = next(k for k, c in MIDIA['cenas'].items() if c['pasta'] == s.pasta)
        for i in L: im, x, y = desenho(n, i); im = Image.fromarray(acerta(np.array(im), x)); o.alpha_composite(im.crop((max(-x, 0), max(-y, 0), im.width, im.height)), (max(x, 0), max(y, 0)))
        s.F = np.asarray(o.convert('RGB')).astype(np.float32)
    def copia(s, pol, dx, dy, ex=1., ey=1., macio=.35, tom=1.):
        """Um pedaço do miolo (polígono) repetido em outro lugar, fora do palco: o ponto p vai para p·(ex, ey) + (dx, dy)."""
        x = (np.arange(W) + .5 - LADO - dx) / ex; y = (np.arange(ALT) + .5 - dy) / ey; Y, X = np.meshgrid(y, x, indexing='ij')
        z = np.stack([ndi.map_coordinates(s.F[..., k], [Y - .5, X - .5], order=1, mode='nearest') for k in range(3)], -1); s.pinta([np.asarray(pol, float) * [ex, ey] + [dx, dy]], z * np.asarray(tom, np.float32), macio)
    # ---------- medir no miolo
    def cor(s, x, y, r=2): x, y = int(x), int(y); return np.median(s.F[max(y - r, 0):y + r + 1, max(x - r, 0):x + r + 1].reshape(-1, 3), 0)
    def reta(s, p, q, alc=4., perto=None):
        """Reta que encosta na borda de cor que passa perto de p–q, seguida para fora. perto = x em que ela tem de acertar mais (a emenda)."""
        (x0, y0), (x1, y1) = p, q; n = 60; x = np.linspace(x0, x1, n); y = np.interp(x, sorted((x0, x1)), (y0, y1) if x0 < x1 else (y1, y0)); d = np.arange(-alc, alc + .01, .25)
        G = np.stack([ndi.gaussian_filter1d(s.F[..., k], .8, axis=0, order=1) for k in range(3)], -1); Y = y[:, None] + d
        g = sum(np.abs(ndi.map_coordinates(G[..., k], [Y - .5, np.repeat(x[:, None], len(d), 1) - .5], order=1, mode='nearest')) for k in range(3)); g = ndi.gaussian_filter1d(g, 2, axis=0) * np.exp(-(d / alc) ** 2)
        o = d[g.argmax(1)]; w = np.ones(n); perto = (0 if abs(x0) < 320 else 640) if perto is None else perto; w *= 1 + 3 * np.exp(-((x - perto) / 25) ** 2)
        for _ in range(6): a, b = np.polyfit(x - perto, y + o, 1, w=w); w = w / (1 + np.abs(y + o - a * (x - perto) - b))
        return lambda t: b + a * (np.asarray(t, float) - perto)
    # ---------- pintar (só fora do palco)
    def mascara(s, pols, macio=.35):
        m = contorno.pinta([np.asarray(p, float) + [LADO, 0] for p in pols], ALT, W, 1.); m = ndi.gaussian_filter(m, macio, mode='nearest') if macio else m; return m * s.fora
    def pinta(s, pols, tinta, macio=.35, forca=1.):
        if isinstance(pols, np.ndarray) or not isinstance(pols[0][0], (list, tuple, np.ndarray)): pols = [pols]
        m = (s.mascara(pols, macio) * forca)[..., None]; s.a = s.a * (1 - m) + np.asarray(tinta, np.float32) * m
    def ruido(s, sig=0):
        z = s.r.standard_normal((ALT, W)); z = ndi.gaussian_filter(z, sig) if sig else z; return (z / z.std()).astype(np.float32)
    def campo(s, cor, grao=3., mancha=3.):
        c = np.asarray(cor, np.float32); l = 1 + (grao * (.7 * s.ruido() + .6 * s.ruido(.6)) + mancha * s.ruido(6)) / max(float(c.mean()), 20); return c * l[..., None]
    def traco(s, pts, larg, tinta, ponta=.35, macio=.35, forca=1., reto=False):
        p = np.asarray(pts, float) if reto else curva(pts, 20)
        if reto: d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; u = np.linspace(0, d[-1], max(int(d[-1] / 2), 4)); p = np.stack([np.interp(u, d, p[:, k]) for k in (0, 1)], 1)
        t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; n = np.column_stack([-t[:, 1], t[:, 0]]); u = np.linspace(0, 1, len(p)); w = larg / 2 * (ponta + (1 - ponta) * np.sin(np.pi * u) ** .6)
        s.pinta([np.vstack([p + n * w[:, None], (p - n * w[:, None])[::-1]])], tinta, macio, forca)
    def ret(s, x0, y0, x1, y1): return np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], float)
    def pingos(s, L, cor, forca=.8, larg=3.):
        """Os risquinhos soltos da tinta de 1996. L = [(x, y, comprimento, graus)]"""
        for x, y, c, g in L: d = np.array([np.sin(np.deg2rad(g)), np.cos(np.deg2rad(g))]) * c / 2; s.traco([(x - d[0], y - d[1]), (x + .4, y), (x + d[0], y + d[1])], larg, s.campo(cor, 4, 2), .25, .45, forca)
    def faixa(s, lado, T, B, x0=None, x1=None, passo=4):
        """Polígono entre duas linhas, do palco para fora."""
        x0 = (-LADO - 4 if lado == 'e' else 638) if x0 is None else x0; x1 = (2 if lado == 'e' else 640 + LADO + 4) if x1 is None else x1; x = np.linspace(x0, x1, max(int((x1 - x0) / passo), 2)); return np.vstack([np.column_stack([x, fun(T)(x)]), np.column_stack([x, fun(B)(x)])[::-1]])
    def tecido(s, lado, T, B, modo='reto', alc=150, P=20, O=None, sem=(), limpa=None, resto=.35, margem=1.5, alcance_y=40, semente=1, H=None, borda=True, tom=True, perto=45, liso=None, mancha=1.2, grao=None, alto=6, nitido=False, inteiro=False, guarda=None, encosta=True):
        """Imagem 480×854 com a tinta do miolo entre T e B continuada para fora. modo: 'reto' (a tinta não entorta), 'segue' (acompanha T), 'estica' (T e B viram 0 e 1).
        liso = largura do borrão que separa o grão do tom: só o grão é tecido, e o tom da beira segue em degradê (parede, céu); None = a mancha faz parte da textura (chão, pedra).
        nitido = salpico de um ponto não é misturado (piso, tapete): amostra cheia, senão o ampliador lê borrão. inteiro = em vez de retalhos, um trecho corrido do miolo, no passo em que o desenho emenda melhor (barra, friso).
        sem = polígonos do miolo que não servem de tinta; limpa = tira de fonte o que difere da vizinhança mais que isso (riscos)."""
        T, B = fun(T), fun(B); sg = 1 if lado == 'd' else -1; X = lambda u: 640 + u if lado == 'd' else -u; e = 640. if lado == 'd' else 0.
        U = np.arange(-alc, 0) + .5; x = X(U)
        if modo == 'reto': H = ALT; V = lambda y, x: y; Yv = np.repeat(np.arange(H)[:, None] + .5, alc, 1)
        elif modo == 'segue': H = H or int(np.ceil(max((B(np.array([e, e + sg * LADO])) - T(np.array([e, e + sg * LADO]))).max(), 4))); V = lambda y, x: y - T(x); Yv = np.arange(H)[:, None] + .5 + T(x)
        else: H = H or max(int(round(float(B(e) - T(e)))), 3); V = lambda y, x: (y - T(x)) / (B(x) - T(x)) * H; Yv = T(x) + (np.arange(H)[:, None] + .5) / H * (B(x) - T(x))
        q = lambda a, y, x, m='nearest', o=1: np.stack([ndi.map_coordinates(a[..., k], [y - .5, x - .5], order=o, mode=m) for k in range(a.shape[-1])], -1)
        ordem = 0 if nitido else 1; f = q(s.F, Yv, np.broadcast_to(x, Yv.shape), 'nearest', ordem); ok = np.ones(f.shape[:2], bool)
        if modo != 'estica': ok &= (Yv >= T(x) + margem) & (Yv <= B(x) - margem)
        ok &= (Yv >= 0) & (Yv <= ALT)
        for p in sem: m = contorno.pinta([np.asarray(p, float)], ALT, 640, 1.); ok &= q(m[..., None], Yv, np.broadcast_to(x, Yv.shape))[..., 0] < .05
        solto = ok.copy()
        if limpa: m = np.stack([ndi.median_filter(f[..., k], 13) for k in range(3)], -1); ok &= ~ndi.binary_dilation(np.abs(f - m).max(-1) > limpa, np.ones((3, 3)))
        P = min(P, H); O = O or max(P // 3, 1)
        if inteiro:
            O = 14; g = ndi.gaussian_filter(f, (.7, .7, 0)); D = range(LADO + 6, alc - O + 1); d = min(D, key=lambda d: float(np.abs(g[:, alc - O:] - g[:, alc - O - d:alc - d]).mean()) + 99 * (~ok[:, alc - O - d:alc - d + LADO + 6]).mean()); r = f[:, alc - d:alc - d + LADO + 6].copy(); cru, ini = r, d
        elif liso:
            w = ok.astype(np.float32); g = lambda a, sig: ndi.gaussian_filter(a, sig, mode='nearest'); den = np.maximum(g(w, liso), 1e-3); baixo = np.stack([g(f[..., k] * w, liso) / den for k in range(3)], -1)
            r = tece(f - baixo + 128, ok, LADO + 6, P=P, O=O, alcance_y=alcance_y, semente=semente + s.n, borda=borda, tenta=200, solto=solto) - 128 if grao is None else ((ndi.gaussian_filter(s.r.standard_normal((H, LADO + 6)), .55) / .5 + .4 * s.r.standard_normal((H, LADO + 6))) * grao)[..., None].repeat(3, 2)
            z = w * np.exp(-(np.arange(alc)[::-1] / (perto / 2.5))); den = ndi.gaussian_filter1d(z.sum(1), alto, mode='nearest'); t = np.stack([ndi.gaussian_filter1d((f[..., k] * z).sum(1), alto, mode='nearest') / np.maximum(den, 1e-6) for k in range(3)], -1); bom = den > .5
            if bom.any(): t = np.stack([np.interp(np.arange(H), np.nonzero(bom)[0], t[bom, k]) for k in range(3)], -1)
            nv = s.r.standard_normal((H + 40, LADO + 46)); nv = ndi.gaussian_filter(nv, 14)[20:20 + H, 20:26 + LADO]; nv = nv / nv.std() * mancha / 100 * np.minimum(np.arange(LADO + 6) / 30, 1); r = np.clip(r + t[:, None] * (1 + nv[..., None]), 0, 255); tom = False
        else: r = tece(f, ok, LADO + 6, P=P, O=O, alcance_y=alcance_y, semente=semente + s.n, borda=borda, tenta=200, solto=solto)
        if tom:                                             # o tom vem do miolo, altura por altura; a mancha larga dos retalhos sai quase toda
            med = np.stack([ndi.median_filter(r[..., k], 7) for k in range(3)], -1); sg_ = min(9, H / 4); bx = np.stack([ndi.gaussian_filter(med[..., k], sg_, mode='nearest') for k in range(3)], -1)
            z = ok.copy(); z[:, :-perto] = False; ys = np.nonzero(z.sum(1) > 6)[0]
            if len(ys) > 3: t = np.array([np.median(f[j][z[j]], 0) for j in ys]); t = np.stack([ndi.gaussian_filter1d(np.interp(np.arange(H), ys, t[:, k]), min(7, H / 5)) for k in range(3)], -1)[:, None]; r = np.clip(r - bx + resto * (bx - bx.mean(1, keepdims=True)) + t, 0, 255)
        ej = ok[:, -4:].sum(1) >= 2; w = ej.astype(float)
        if encosta and ej.any():                                 # e a emenda fica no tom exato da borda, soltando devagar
            d = np.where(ej[:, None], np.median(f[:, -5:], 1) - np.median(r[:, :5], 1), 0); g = lambda a: ndi.gaussian_filter1d(a, 2.5, axis=0, mode='nearest'); d = np.clip(g(ndi.median_filter(d, (5, 1), mode='nearest') * w[:, None]) / np.maximum(g(w), .05)[:, None], -30, 30)
            r = np.clip(r + d[:, None] * np.exp(-(np.arange(r.shape[1]) / 24.) ** 1.4)[None, :, None], 0, 255)
        if guarda is not None: guarda.update(H=H, V=V, r=r, f=f, d=ini if inteiro else 0, cru=cru if inteiro else None)   # para o lados_fino
        xs = np.arange(W) + .5 - LADO; Y = np.arange(ALT)[:, None] + .5; XX = np.broadcast_to(xs, (ALT, W)); u = (XX - 640) if lado == 'd' else -XX
        return q(r, np.clip(V(np.broadcast_to(Y, XX.shape), XX), .5, H - .5), np.clip(u, .5, LADO + 5), 'nearest', ordem)
    def fluxo(s, lado, linhas, alc=120, sem=(), sig=12, perto=30, P=16, O=6, semente=1, limpa=None, graos=1., alcance_y=20, suave=0):
        """Imagem 480×854 em que cada altura da beira segue para fora entre as linhas dadas (prateleiras, tábuas, tetos em fuga): o perfil da beira é mantido nítido e só o grão é tecido."""
        e = 640. if lado == 'd' else 0.; L = sorted(linhas, key=lambda f: float(f(e))); k = np.array([float(f(e)) for f in L]); X = (lambda u: 640 + u) if lado == 'd' else (lambda u: -u)
        def col(x): v = np.array([float(f(x)) for f in L]); a, b, c = np.r_[v[0] - 400, v, v[-1] + 400], np.r_[k[0] - 400, k, k[-1] + 400], None; return a, b
        ys = np.arange(ALT) + .5; xs = X(np.arange(-alc, 0) + .5); Yv = np.stack([np.interp(ys, *col(x)[::-1]) for x in xs], 1); q = lambda a, y, x, o=1: np.stack([ndi.map_coordinates(a[..., j], [y - .5, x - .5], order=o, mode='nearest') for j in range(a.shape[-1])], -1)
        XX = np.broadcast_to(xs, Yv.shape); f = q(s.F, Yv, XX); ok = (Yv >= 0) & (Yv <= ALT)
        for p in sem: m = contorno.pinta([np.asarray(p, float)], ALT, 640, 1.); ok &= q(m[..., None], Yv, XX)[..., 0] < .05
        solto = ok.copy()
        if limpa: m = np.stack([ndi.median_filter(f[..., j], (1, 21)) for j in range(3)], -1); ok &= ~ndi.binary_dilation(np.abs(f - m).max(-1) > limpa, np.ones((1, 5)))
        w = ok.astype(np.float32); g = lambda a: ndi.gaussian_filter1d(a, sig, axis=1, mode='nearest'); den = np.maximum(g(w), 1e-3); baixo = np.stack([g(f[..., j] * w) / den for j in range(3)], -1); r = tece((f - baixo) * graos + 128, ok, LADO + 6, P=P, O=O, alcance_y=alcance_y, semente=semente + s.n, borda=True, tenta=200, solto=solto) - 128
        z = w * np.exp(-(np.arange(alc)[::-1] / perto)); den = z.sum(1); t = (f * z[..., None]).sum(1) / np.maximum(den, 1e-6)[:, None]; bom = den > 2; t = np.stack([np.interp(np.arange(ALT), np.nonzero(bom)[0], t[bom, j]) for j in range(3)], -1)
        if suave: t = ndi.gaussian_filter1d(t, suave, axis=0, mode='nearest')
        n = ndi.gaussian_filter(s.r.standard_normal((ALT, LADO + 46)), 14)[:, 20:26 + LADO]; r = np.clip(r + t[:, None] * (1 + (n / n.std() * .012 * np.minimum(np.arange(LADO + 6) / 30, 1))[..., None]), 0, 255); xs = np.arange(W) + .5 - LADO; o = s.a.copy()
        for c in np.nonzero(s.fora)[0]: V = np.interp(ys, *col(xs[c])); o[:, c] = q(r, np.clip(V, .5, ALT - .5), np.full(ALT, np.clip((xs[c] - 640) if lado == 'd' else -xs[c], .5, LADO + 5)))
        return o
    def beirada(s, lado, linhas, x1=None, grao=2.6, mancha=1.6, usa=3):
        """Uma tira curta (até uns 30 pontos): a coluna da borda segue entre as linhas dadas, só com grão por cima. Para o que logo some atrás de alguma coisa."""
        e = 640. if lado == 'd' else 0.; L = sorted(linhas, key=lambda f: float(f(e))); k = np.array([float(f(e)) for f in L]); ys = np.arange(ALT) + .5; F = s.F[:, 640 - usa:] if lado == 'd' else s.F[:, :usa]; c = np.median(F, 1); o = s.campo((100, 100, 100), grao, mancha) / 100.; xs = np.arange(W) + .5 - LADO
        for j in np.nonzero(s.fora)[0]:
            if (xs[j] < 0) == (lado == 'e'): v = np.array([float(f(xs[j])) for f in L]); V = np.interp(ys, np.r_[v[0] - 400, v, v[-1] + 400], np.r_[k[0] - 400, k, k[-1] + 400]); o[:, j] *= np.stack([np.interp(np.clip(V, .5, ALT - .5), ys, c[:, q]) for q in range(3)], -1)
        s.pinta([s.ret(-114, -5, 2, 484) if lado == 'e' else s.ret(638, -5, 754, 484)], o, 0)
    def banda(s, lado, T, B, macio=.35, x0=None, x1=None, **k): z = s.tecido(lado, T, B, **k); s.pinta([s.faixa(lado, T, B, x0, x1)], z, macio); return z
    def sombra(s, pols, f, macio=1.2):
        if isinstance(pols, np.ndarray) or not isinstance(pols[0][0], (list, tuple, np.ndarray)): pols = [pols]
        m = s.mascara(pols, macio)[..., None]; s.a = s.a * (1 - m) + s.a * np.asarray(f, np.float32) * m
    def iguala(s, lado, y0=0, y1=ALT, n=12, some=60., alto=9, teto=26):
        """O degrau de tom que sobra na borda, altura por altura, se desfaz para fora em `some` pontos. Contorno e risco não entram na conta (mediana)."""
        d, f = (slice(LADO, LADO + n), slice(LADO - n, LADO)) if lado == 'e' else (slice(LADO + 640 - n, LADO + 640), slice(LADO + 640, LADO + 640 + n))
        a = s.a.astype(float); k = np.median(a[y0:y1, d], 1) - np.median(a[y0:y1, f], 1); k = np.where(np.abs(k).max(1, keepdims=True) > teto, np.nan, k); k = np.stack([np.interp(np.arange(len(k)), np.nonzero(~np.isnan(q))[0], q[~np.isnan(q)]) if (~np.isnan(q)).any() else q * 0 for q in k.T], 1); k = ndi.gaussian_filter1d(ndi.median_filter(k, (2 * alto + 1, 1), mode='nearest'), alto / 2, axis=0, mode='nearest')
        u = np.arange(LADO)[::-1] if lado == 'e' else np.arange(LADO); w = np.exp(-(u / some) ** 1.5)[None, :, None]; F = slice(0, LADO) if lado == 'e' else slice(LADO + 640, W); s.a[y0:y1, F] = np.clip(a[y0:y1, F] + k[:, None] * w, 0, 255)
    def imagem(s): o = s.a.round().clip(0, 255).astype(np.uint8); return Image.fromarray(o)
