"""Finish a scene's layers with manual patches (amplo_encaixe.py), then fill seams between matching sprites
with the original flat color.
Tests on 23 Dec 2026 ruled out filling gaps between strokes (speckling) and automatically covering exposed
lines (most are invisible, under half a point, and the patch adds a step). Fix visible cases by hand.
amplo_pacote.py calls this at the end of cena (scene) on every rebuild. For a finished package run
  [CC_JUNTOS=8] amplo_fecha.py PACKAGE [Scene …]
This rewrites g.bin, p.bin and arte.json for the scene. Unchanged data stays byte-identical.
Detect seams as in amplo_camadas.py. Paint on the sprite visible at that point in 1996. For sprites shared
across bodies, reject any pixel that would look wrong on one of them."""
import sys, os, io, json, time
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from amplo_camadas import CENA, analisa, combos, monta1, caixa, NADA
import amplo_encaixe
from amplo_folhas import unicos
from recorta import MIDIA
from pacote4k import ESC, peca
T0 = 18.; K = 9                                       # K subpixels per 1996 point. Both scales and all offsets fit the grid exactly.

def acha(a):
    """For one combination return (drawing, y9, x9, colors) tuples in subpixels from the drawing's corner."""
    c, pac, k = a; z = CENA(pac, c); r = analisa(z, k, T0=T0)
    if r is None: return []
    S, Q, Z, _, X0, Y0, P1, C1, P2, C2, (x0, y0, _, _) = r; sai = []
    if not (Z == 4).any(): return []
    n = len(k); R = np.ones(P1.shape[1:3], np.float32); V = np.zeros((n, *R.shape), np.float32)
    for j in range(n - 1, -1, -1): f = P1[j, ..., 3] / 255.; V[j] = R * f; R = R * (1 - f)
    dono = V.argmax(0); H, W = R.shape
    chapa = (ndi.maximum_filter(C1, (3, 3, 1)) - ndi.minimum_filter(C1, (3, 3, 1))).max(-1) < 24; chapa &= ndi.minimum_filter(1 - R, 3) > .98; media = ndi.uniform_filter(C1, (3, 3, 1))
    g4 = np.ix_(*[np.clip(((np.arange(S.shape[a]) + (Y0, X0)[a] + .5) / 4.5 - (y0, x0)[a]).astype(int), 0, (H, W)[a] - 1) for a in (0, 1)]); larga = ndi.binary_dilation(Z == 4, iterations=2) & chapa[g4]      # extend slightly beyond the line into the solid fill
    C2 = r[9]; y, x = np.nonzero(larga); i, j = [np.clip(((v + o + .5) / 4.5 - z0).astype(int), 0, n0 - 1) for v, o, z0, n0 in ((y, Y0, y0, H), (x, X0, x0, W))]; d = dono[i, j]; cor = media[i, j]; e = cor.max(-1) > 70; y, x, d, cor = y[e], x[e], d[e], cor[e]; e = (Z[y, x] == 4) | (np.abs(C2[y, x] - cor).max(-1) < 60); y, x, d, cor = y[e], x[e], d[e], cor[e]      # nearby, paint only similar colors. Protect other details and avoid thickening black strokes.
    for p in range(n): d = np.where(P2[p][y, x, 3] > 8, np.maximum(d, p), d)      # paint on the topmost sprite reaching this point so its fringe cannot cover the fix
    for p in np.unique(d): e = d == p; _, px, py = z.velha(k[p]); sai.append((k[p], (y[e] + Y0) * 2 - py * K, (x[e] + X0) * 2 - px * K, cor[e].round().astype(np.uint8)))
    return sai

def errado(a):
    """Forced pixels that disagree with the 1996 composite for this combination, as (unique drawing, y9, x9)."""
    c, pac, k, T = a; z = CENA(pac, c); sai = []; r = (0, 0, 640, 480); P1 = C1 = None
    for n, i in enumerate(k):
        if z.u[i] not in T: continue
        if C1 is None: P1, C1 = monta1([z.velha(j) for j in k], *r)
        _, px, py = z.velha(i); y, x, cor = T[z.u[i]]; Y = (y + py * K + 1) / K; X = (x + px * K + 1) / K; ok = np.zeros(len(y), bool); fora = (Y < 0) | (X < 0) | (Y >= 480) | (X >= 640)
        for a_, b_ in ((-.5, -.5), (-.5, .5), (.5, -.5), (.5, .5)):
            u, v = np.clip((Y + a_).astype(int), 0, 479), np.clip((X + b_).astype(int), 0, 639); ok |= np.abs(C1[u, v] - cor).max(-1) < 30
            for m in range(n + 1, len(k)): ok |= P1[m, u, v, 3] > 127        # hidden behind another layer
        f = ~ok & ~fora
        if f.any(): sai.append((z.u[i], y[f], x[f]))
    return sai

def pinta(b, esc, fy, fx, L):
    """Overlay subpixel fills L = (y9, x9, colors) as 2×2 squares on the finished 8-bit RGBA drawing."""
    H, W = b.shape[:2]; p = b.astype(np.float32) / 255; p[..., :3] *= p[..., 3:]; q = int(K / esc); dy, dx = round(fy * q), round(fx * q); A = np.zeros((H * q, W * q, 4), np.float32); y, x, cor = L
    for a in (0, 1):
        for e in (0, 1): u, v = y + a + dy, x + e + dx; m = (u >= 0) & (v >= 0) & (u < H * q) & (v < W * q); A[u[m], v[m], :3] = cor[m] / 255.; A[u[m], v[m], 3] = 1
    A = A.reshape(H, q, W, q, 4).mean((1, 3)); p = A + p * (1 - A[..., 3:])
    a = p[..., 3:]; return (np.dstack([np.where(a > 0, p[..., :3] / np.maximum(a, 1e-4), 0), a]).clip(0, 1) * 255).round().astype(np.uint8)

def codifica(o, q=92):
    """Reduce WebP loss on this second encode. Extend neighboring colors 6 points into transparent margins to
    prevent compression bleed into fresh paint. Farther out, a flat color costs little."""
    b = io.BytesIO(); a = o[..., 3]
    if a.min() == 255: o = o[..., :3]
    elif a.max() > 7:
        d, (y, x) = ndi.distance_transform_edt(a < 8, return_indices=True); o = o.copy(); o[..., :3] = o[y, x, :3]; H, W = a.shape; h, w = -(-H // 16), -(-W // 16)
        longe = np.pad(d > 6, ((0, h * 16 - H), (0, w * 16 - W)), constant_values=True).reshape(h, 16, w, 16).all((1, 3)); o[np.repeat(np.repeat(longe, 16, 0), 16, 1)[:H, :W], :3] = 128
    Image.fromarray(o).save(b, 'WEBP', quality=q, method=4, alpha_quality=100, exact=True); return b.getvalue()

def grava(pasta, c, muda):
    """Rewrite the package. muda (edit) takes index, finished drawing, X, Y and scale. Return (drawing, X, Y)
    or None for no change."""
    A = json.load(open(pasta + '/arte.json'))
    for q, e in ESC.items():
        velho = open(f'{pasta}/{q}.bin', 'rb').read(); pos = {}; n = 0; novo = []
        with open(f'{pasta}/{q}.bin.novo', 'wb') as f:
            for i, a in enumerate(A[q]):
                if a is None: novo.append(None); continue
                b = velho[a[0]:a[0] + a[1]]; k = a[0]; onde = a[2:]; m = muda(i, lambda: np.asarray(Image.open(io.BytesIO(b)).convert('RGBA')), a[2], a[3], e)
                if m: o, X, Y = m; b = codifica(o); k = b; onde = [X, Y, o.shape[1], o.shape[0]]
                if k not in pos: f.write(b); pos[k] = n, len(b); n += len(b)
                novo.append([*pos[k], *onde])
        A[q] = novo
    for q in ESC: os.replace(f'{pasta}/{q}.bin.novo', f'{pasta}/{q}.bin')
    json.dump(A, open(pasta + '/arte.json.novo', 'w'), separators=(',', ':')); os.replace(pasta + '/arte.json.novo', pasta + '/arte.json')

def volta(pac, c, p, S):
    """Run one pass over combinations S. Return ({unique drawing: (y9, x9, colors)}, applied
    points, rejected points)."""
    u = unicos(c); V = {}; T = {}; ruim = {}; fora = 0; fim = {}; pts = 0
    for r in p.imap_unordered(acha, [(c, pac, k) for k in S], 8):
        for i, y, x, cor in r: V.setdefault(u[i], []).append((y, x, cor))
    for i, L in V.items(): y, x, cor = (np.concatenate(v) for v in zip(*L)); _, w = np.unique(np.stack([y // 2, x // 2]), axis=1, return_index=True); T[i] = y[w], x[w], cor[w]
    for r in p.imap_unordered(errado, [(c, pac, k, {u[i]: T[u[i]] for i in k if u[i] in T}) for k in S if any(u[i] in T for i in k)], 8):
        for i, y, x in r: ruim.setdefault(i, []).append(np.stack([y, x], 1))
    for i, (y, x, cor) in T.items():
        if i in ruim: R = {tuple(v) for v in np.unique(np.concatenate(ruim[i]), axis=0).tolist()}; m = np.array([v not in R for v in zip(y.tolist(), x.tolist())]); fora += int((~m).sum()); y, x, cor = y[m], x[m], cor[m]
        if len(y): pts += len(y); fim[i] = y, x, cor
    return fim, pts, fora

def cena(pac, c, p, voltas=2):
    """Finish scene c in package pac with pool p. Apply manual patches, then run two passes because the first
    can reveal more of a seam. Return (drawings changed, 1996 points applied, points rejected)."""
    pasta = f"{pac}/{MIDIA['cenas'][c]['pasta']}"; D = MIDIA['cenas'][c]['desenhos']; u = unicos(c); mao = {i: L for (q, i), L in amplo_encaixe.ENCAIXE.items() if q == c}; mudou = set(mao); pts = fora = 0; S = [] if c == 'Titles' else sorted(combos(c))      # overlapping fading letters developed jagged edges when filled
    if mao: grava(pasta, c, lambda i, b, X, Y, e: amplo_encaixe.veste(b(), X, Y, e, mao[i]) if i in mao else None)
    for _ in range(voltas if S else 0):
        fim, a, b = volta(pac, c, p, S); pts += a; fora += b; mudou |= set(fim)
        def tapa(i, b, X, Y, e):
            if u[i] not in fim: return None
            x, y = peca(c, i)[1:] if c == 'Lab' else D[i][5:7]; return pinta(b(), e, y * e - Y, x * e - X, fim[u[i]]), X, Y
        if not fim: break
        grava(pasta, c, tapa)
    return len(mudou), round(pts / 20.25, 1), round(fora / 20.25, 1)

if __name__ == '__main__':
    from multiprocessing import Pool
    pac, *L = sys.argv[1:]
    for c in L or [c for c in MIDIA['cenas'] if os.path.exists(f"{pac}/{MIDIA['cenas'][c]['pasta']}/arte.json")]:
        with Pool(int(os.environ.get('CC_JUNTOS', 4))) as p: t = time.time(); print(c, *cena(pac, c, p), f'{time.time() - t:.0f} s', flush=True)
