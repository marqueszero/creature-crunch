"""Detect flicker by tracking each original patch between frames and comparing the new art along the same path.
Flag changes where the original stayed the same.
Also measure the largest mismatch within each frame. Composite layers over the game
background as the player sees them.
  [CC_JUNTOS=6] amplo_pisca.py PACKAGE BACKGROUNDS OUTPUT [--quantas 40] scene …
Write OUTPUT/<folder>-NN.jpg (5 consecutive frames, original above new) and OUTPUT/<folder>.json.
  amplo_pisca.py PACKAGE BACKGROUNDS OUTPUT --tira scene FILE SECTION TRANSITION x0,y0,x1,y1 [n=6] …
Write only the selected strips to OUTPUT/tira.jpg. Backgrounds come from BACKGROUNDS/<folder>/fundo-g.webp."""
import sys, os, json, multiprocessing as mp
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from numba import njit
from recorta import MIDIA, RAIZ
from pacote4k import peca
from amplo_contato import abre
R = 6; J = 9                                                 # maximum travel per frame and patch side length in 1996 points

class Cena:
    def __init__(s, pac, fundos, c):
        s.c, s.um, s.m = c, abre(pac, c), MIDIA['cenas'][c]; f = f"{RAIZ}/cenas/{s.m['pasta']}/fundo.webp"; g = f"{fundos}/{s.m['pasta']}/fundo-g.webp"
        s.a = Image.open(f).convert('RGBA') if os.path.exists(f) else Image.new('RGBA', (640, 480), (127, 158, 190, 255)); s.b = Image.open(g).convert('RGBA') if os.path.exists(g) else Image.new('RGBA', (2880, 2160), (127, 158, 190, 255)); s.G = {}
    def novo(s, i):
        if i not in s.G:
            if len(s.G) > 24: s.G.pop(next(iter(s.G)))
            s.G[i] = s.um(i)
        return s.G[i]
    def trocas(s, arq, n):
        sec = s.m['videos'][arq][n]; F = [[d for d, k in f for _ in range(k)] for f in sec['faixas']]; L = []
        for q in range(sec['quadros']):
            t = tuple(f[min(q, len(f) - 1)] for f in F if f)[::-1]
            if not L or L[-1] != t: L.append(t)
        return L
    def caixa(s, *T, f=8):
        B = [s.m['desenhos'][i][3:7] for t in T for i in t if i >= 0]
        if not B: return None
        x0, y0, x1, y1 = min(b[2] for b in B) - f, min(b[3] for b in B) - f, max(b[2] + b[0] for b in B) + f, max(b[3] + b[1] for b in B) + f
        x0, y0, x1, y1 = max(x0, 0) // 2 * 2, max(y0, 0) // 2 * 2, -(-min(x1, 640) // 2) * 2, -(-min(y1, 480) // 2) * 2; return (x0, y0, x1, y1) if x1 - x0 > 8 and y1 - y0 > 8 else None
    def quadro(s, t, cx):
        x0, y0, x1, y1 = cx; k = [int(v * 4.5) for v in cx]; a, b = s.a.crop(cx), s.b.crop(k)
        for i in t:
            if i < 0: continue
            o, x, y = peca(s.c, i); z = Image.new('RGBA', a.size); z.paste(Image.fromarray(o), (x - x0, y - y0)); a.alpha_composite(z); g = s.novo(i)
            if g: z = Image.new('RGBA', b.size); z.paste(g[0], (g[1] - k[0], g[2] - k[1])); b.alpha_composite(z)
        return a.convert('RGB'), b.convert('RGB')

@njit(cache=True, fastmath=True)
def casa(a0, a1, R, J):
    """For each J×J patch in a1, find the closest match in a0 by mean maximum channel difference. Return the
    distance and (dy, dx) shift, penalizing long steps slightly."""
    H, W = a1.shape[:2]; r = J // 2; best = np.full((H, W), 1e9, np.float32); qy = np.zeros((H, W), np.int8); qx = np.zeros((H, W), np.int8); d = np.empty((H, W), np.float32); s = np.empty((H, W), np.float32); n = float(J * J)
    P = sorted([(abs(dy) + abs(dx), dy, dx) for dy in range(-R, R + 1) for dx in range(-R, R + 1)])
    for c, dy, dx in P:
        for y in range(H):
            yy = min(max(y - dy, 0), H - 1)
            for x in range(W):
                xx = min(max(x - dx, 0), W - 1); d[y, x] = max(abs(a1[y, x, 0] - a0[yy, xx, 0]), abs(a1[y, x, 1] - a0[yy, xx, 1]), abs(a1[y, x, 2] - a0[yy, xx, 2]))
        for x in range(W): s[0, x] = 0
        for k in range(-r, r + 1):
            yy = min(max(k, 0), H - 1)
            for x in range(W): s[0, x] += d[yy, x]
        for y in range(1, H):
            e, f = min(y + r, H - 1), max(y - r - 1, 0)
            for x in range(W): s[y, x] = s[y - 1, x] + d[e, x] - d[f, x]
        custo = .15 * c - (0. if c == 0 else -.3)
        for y in range(H):
            t = 0.
            for k in range(-r, r + 1): t += s[y, min(max(k, 0), W - 1)]
            for x in range(W):
                if x: t += s[y, min(x + r, W - 1)] - s[y, max(x - r - 1, 0)]
                v = t / n + custo
                if v < best[y, x]: best[y, x] = v - (0. if c == 0 else .3); qy[y, x] = dy; qx[y, x] = dx
    return best, qy, qx

@njit(cache=True, fastmath=True)
def segue(b0, b1, alvo, qy, qx, J, passo):
    """Follow the same patch in the new art at 2 samples per point. Allow half a point of slack for moving
    patches and none for stationary ones."""
    H, W = alvo.shape; r = J // 2; S = np.zeros((H, W), np.float32); n = float(4 * J * J)
    for y in range(passo // 2, H, passo):
        for x in range(passo // 2, W, passo):
            if not alvo[y, x]: continue
            dy, dx = 2 * int(qy[y, x]), 2 * int(qx[y, x]); g = 1 if dy or dx else 0; m = 1e9
            for ey in range(-g, g + 1):
                for ex in range(-g, g + 1):
                    t = 0
                    for v in range(2 * (y - r), 2 * (y + r) + 2):
                        a = min(max(v, 0), 2 * H - 1); c = min(max(v - dy - ey, 0), 2 * H - 1)
                        for u in range(2 * (x - r), 2 * (x + r) + 2):
                            p = min(max(u, 0), 2 * W - 1); q = min(max(u - dx - ex, 0), 2 * W - 1); t += max(abs(b1[a, p, 0] - b0[c, q, 0]), abs(b1[a, p, 1] - b0[c, q, 1]), abs(b1[a, p, 2] - b0[c, q, 2]))
                        if t >= m * n: break
                    m = min(m, t / n)
            S[y, x] = m
    return S

def pares(C, t0, t1):
    """Worst patches in this transition as (score, x, y, original error, new error)."""
    cx = C.caixa(*[tuple(i for i in t if i not in u) for t, u in ((t0, t1), (t1, t0))])      # only where a drawing changed
    if not cx: return []
    (a0, b0), (a1, b1) = C.quadro(t0, cx), C.quadro(t1, cx); w, h = a0.size; b0, b1 = (np.asarray(b.resize((w * 2, h * 2), Image.BOX), np.int16) for b in (b0, b1)); a0, a1 = np.asarray(a0, np.int16), np.asarray(a1, np.int16)
    fundo = np.asarray(C.a.crop(cx).convert('RGB'), np.int16); viva = ndi.uniform_filter((np.abs(a1 - fundo).max(-1) > 6).astype(np.float32), J) > .3
    if not viva.any(): return []
    best, qy, qx = casa(a0, a1, R, J); alvo = viva & (best < 16); novo = segue(b0, b1, alvo, qy, qx, J, 3)
    nota = np.where(alvo & (novo > 0), novo - 1.25 * best, 0); return [(*p, float(best[p[2] - cx[1], p[1] - cx[0]]), float(novo[p[2] - cx[1], p[1] - cx[0]])) for p in picos(nota, cx, 7., 3)]

def picos(n, cx, piso, k):
    n = n.copy(); S = []
    for _ in range(k):
        y, x = np.unravel_index(n.argmax(), n.shape); v = float(n[y, x])
        if v < piso: break
        S.append((v, int(x) + cx[0], int(y) + cx[1])); n[max(y - 14, 0):y + 15, max(x - 14, 0):x + 15] = 0
    return S

def longe(C, t):
    """Largest differences from 1996 after reducing the new art to original size and smoothing over 3×3 points."""
    cx = C.caixa(t)
    if not cx: return []
    a, b = C.quadro(t, cx); b = np.asarray(b.resize(a.size, Image.BOX), np.float32); a = np.asarray(a, np.float32); d = np.abs(np.stack([ndi.gaussian_filter(a[..., k] - b[..., k], 1.) for k in range(3)], -1)).max(-1); f = np.asarray(C.a.crop(cx).convert('RGB'), np.float32); d[np.abs(a - f).max(-1) < 4] *= .5
    return picos(d, cx, 22., 3)

_C = {}
def cena(pac, fun, c):
    if c not in _C: _C.clear(); _C[c] = Cena(pac, fun, c)
    return _C[c]
def faz(a):
    pac, fun, c, t0, t1, T = a; C = cena(pac, fun, c)
    try: return ('p', T, pares(C, t0, t1)) if t1 is not None else ('l', T, longe(C, t0))
    except Exception as e: return ('e', T, repr(e)[:120])

def tira(C, L, k, B, n=5, z=1.):
    """Show n frames starting at transition k in box B, original above new, at 4K screen size times z."""
    q = [C.quadro(t, tuple(B)) for t in L[max(k, 0):k + n]]; t = (int((B[2] - B[0]) * 4.5 * z), int((B[3] - B[1]) * 4.5 * z)); o = Image.new('RGB', ((t[0] + 3) * n, 2 * t[1] + 15))
    for j, (a, b) in enumerate(q): o.paste(a.resize(t, 0), (j * (t[0] + 3), 12)); o.paste(b.resize(t, 3), (j * (t[0] + 3), 14 + t[1]))
    return o
def desenha_tira(a):
    pac, fun, c, arq, s, k, x, y, txt = a; C = cena(pac, fun, c); L = C.trocas(arq, s); r = 20; x0, y0 = min(max(x - r, 0), 600) // 2 * 2, min(max(y - r, 0), 440) // 2 * 2; o = tira(C, L, max(k - 2, 0), (x0, y0, x0 + 2 * r, y0 + 2 * r)); ImageDraw.Draw(o).text((2, 0), txt, fill=(255, 255, 0)); return o

if __name__ == '__main__':
    pac, fun, sai, *r = sys.argv[1:]; os.makedirs(sai, exist_ok=True)
    if r[0] == '--tira':
        r = r[1:]; P = []
        while r:
            c, arq, s, k, B, *r = r; n = 6
            if r and r[0].isdigit(): n = int(r.pop(0))
            C = cena(pac, fun, c); B = [int(v) // 2 * 2 for v in B.split(',')]; L = C.trocas(arq, int(s)); z = min(1960 / n / ((B[2] - B[0]) * 4.5), float(os.environ.get('Z', 1.5))); o = tira(C, L, int(k), B, n, z); ImageDraw.Draw(o).text((2, 0), f'{c} {arq} {s} troca {k}: {L[int(k):int(k) + n]}', fill=(255, 255, 0)); P.append(o)
        o = Image.new('RGB', (max(p.width for p in P), sum(p.height for p in P)), (20, 20, 24)); y = 0
        for p in P: o.paste(p, (0, y)); y += p.height
        o.save(f'{sai}/tira.jpg', quality=92); print(o.size); sys.exit()
    Q = 40
    if r[0] == '--quantas': Q = int(r[1]); r = r[2:]
    with mp.get_context('spawn').Pool(int(os.environ.get('CC_JUNTOS', 6))) as p:
        for c in r:
            C = Cena(pac, fun, c); vis = {}; so = {}; V = {}
            for arq, S in C.m['videos'].items():
                for s in range(len(S)):
                    L = V[arq, s] = C.trocas(arq, s)
                    for k, t in enumerate(L):
                        so.setdefault(t, (arq, s, k))
                        if k: vis.setdefault((L[k - 1], t), (arq, s, k))
            W = [(pac, fun, c, a, b, T) for (a, b), T in vis.items()] + [(pac, fun, c, t, None, T) for t, T in so.items()]; W.sort(key=lambda w: w[5]); res = p.map(faz, W, 4); P, D, E = [], [], [z for z in res if z[0] == 'e']
            for tipo, T, L in res:
                if tipo == 'p': P += [(v, *T, x, y, round(o, 1), round(n, 1)) for v, x, y, o, n in L]
                if tipo == 'l': D += [(v, *T, x, y) for v, x, y in L]
            def raros(P):
                P = sorted(P, key=lambda z: -z[0]); S = []
                for z in P:
                    if not any(z[1:3] == w[1:3] and abs(z[3] - w[3]) <= 3 and abs(z[4] - w[4]) + abs(z[5] - w[5]) < 26 for w in S): S.append(z)
                return S
            P, D = raros(P), raros(D); json.dump(dict(pisca=P, longe=D, erros=E), open(f"{sai}/{C.m['pasta']}.json", 'w')); print(c, len(vis), 'trocas,', len(P), 'piscam,', [round(z[0]) for z in P[:12]], len(D), 'longe', [round(z[0]) for z in D[:12]], 'erros', E[:2], flush=True)
            pn = Q * 5 // 8; T = [(pac, fun, c, *z[1:6], f'P{i} {z[0]:.0f} (96 {z[6]}, novo {z[7]}) {z[1]} {z[2]} t{z[3]} ({z[4]},{z[5]}) {V[z[1], z[2]][z[3]]}'[:150]) for i, z in enumerate(P[:pn])] + [(pac, fun, c, *z[1:6], f'L{i} {z[0]:.0f} {z[1]} {z[2]} t{z[3]} ({z[4]},{z[5]}) {V[z[1], z[2]][z[3]]}'[:150]) for i, z in enumerate(D[:Q - pn])]
            I = p.map(desenha_tira, T, 1)
            for n in range(0, len(I), 10):
                g = I[n:n + 10]; w, h = max(i.width for i in g), max(i.height for i in g); o = Image.new('RGB', (2 * w + 6, -(-len(g) // 2) * (h + 4)), (20, 20, 24)); [o.paste(i, (j % 2 * (w + 6), j // 2 * (h + 4))) for j, i in enumerate(g)]; o.save(f"{sai}/{C.m['pasta']}-{n // 10:02d}.jpg", quality=90)
