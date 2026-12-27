"""Find missing strokes, eyes, noses, mouths, teeth, fingers, letters or patches. For each scene write
OUTPUT/<folder>.json ranked worst first and OUTPUT/<folder>.jpg comparing old and new crops.
  [CC_JUNTOS=4] amplo_some.py PACKAGE OUTPUT [--antes PREVIOUS_PACKAGE] [--quantas 60] [--limiar 14] [Scene …]
Default to all scenes. A parallel run on 33 scenes took about 80 s.
After a rebuild use --antes to show only new losses alongside 1996 and the previous version. Supply a
package or a single scene directory (pacote-antes/lab-game-221855).

Extract small or thin features at 3, 5 and 9 points, light and dark, in RGB, red−green and yellow−blue.
Search within 1.5 points in the new art. Score each feature by strength times missing fraction. Stronger
color or thicker lines incur no penalty. Group consecutive frames with the same loss (+3).

On 23 Dec 2026, amplo_some_prova.py tested this threshold on 219 hand-marked details in 75 drawings (eyes,
noses, mouths, teeth, fingers, letters, buttons, patches and lines).
Detected 219/219 complete erasures, 217 faded to 30%, 205 half erased and 189 blurred (2/16 under 4 points).
Random strokes in 600 drawings yielded 50% at 1 point, 89% at 2, 95% at 3 and 99% at 4 or more.
The 33 scenes had 287 flags, averaging 9 per scene and peaking at 32 in Hall 2. By size, 180 up to 3 points,
64 at 4–5, 20 at 6–9, 16 at 10–19 and 7 at 20 or more.
Lab 550 peaked at 81 without the nose and still scored 56 and 43 after manual repair (false positives).

Check small face shapes visually. Full-length Wesley stands up to about 135 points tall with about 25 from
brow to chin. This checks ink coverage and misses distorted features. Of 30 Bedroom 2 drawings rejected
visually on 23 Dec (warped faces, broken eyes or mouths, slit pupils), only 1 triggered. At 1996 size they
match. Inspect close-ups and use amplo_pisca.py between frames.
Other blind spots include single points, low contrast, the stage edge with corrupt disc colors and details
added in the new art.
Common false positives include intentionally removed dust, brain stems in the jar, soft shadows and noses
and mouths from amplo_nariz.py."""
import sys, os, io, json, multiprocessing as mp
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from numba import njit
from amplo_folhas import unicos
from pacote4k import peca
from recorta import MIDIA
K = 4.5; P = 6; F = (127, 158, 190); RC = 7                      # P gives padding, F the background color and RC the half-width of the original crop used to identify duplicates
AJ = dict(limiar=14., g0=.6, emin=10.)                           # g0 sets the fraction needed to count a detail as intact. Ignore features weaker than emin.
def ajusta(a): AJ.update(a)
JAN = np.exp(-(np.arange(-3, 4) ** 2) / (2 * 1.3 ** 2)).astype(np.float32); JAN = np.outer(JAN, JAN); JAN /= JAN.sum()
PASSOS = np.array(sorted([(a, b) for a in range(-3, 4) for b in range(-3, 4) if a * a + b * b <= 10], key=lambda t: t[0] ** 2 + t[1] ** 2), np.int64)

def abre(pac, c):
    """Like amplo_contato.py, also accepting a single scene directory."""
    d = pac if os.path.exists(pac + '/arte.json') else f"{pac}/{MIDIA['cenas'][c]['pasta']}"; A = json.load(open(d + '/arte.json'))['g']; f = open(d + '/g.bin', 'rb')
    def um(i):
        if i >= len(A) or A[i] is None: return None
        n, b, X, Y, _, _ = A[i]; f.seek(n); return Image.open(io.BytesIO(f.read(b))).convert('RGBA'), X, Y
    return um

@njit(cache=True, fastmath=True)
def area(g, H, W, y0, x0, p):
    """Convert RGBA to premultiplied RGBA (0–255) by exact area in squares of side p starting at (y0, x0).
    Treat the exterior as transparent."""
    h, w = g.shape[:2]; T = np.zeros((H, w, 4), np.float32); S = np.zeros((H, W, 4), np.float32)
    for i in range(H):
        a, b = max(y0 + i * p, 0.), min(y0 + (i + 1) * p, float(h))
        for y in range(int(max(a, 0)), min(int(np.ceil(b)), h)):
            f = (min(b, y + 1.) - max(a, float(y))) / p
            if f <= 0: continue
            for x in range(w):
                al = g[y, x, 3] * f; T[i, x, 3] += al; al /= 255.
                for k in range(3): T[i, x, k] += g[y, x, k] * al
    for j in range(W):
        a, b = max(x0 + j * p, 0.), min(x0 + (j + 1) * p, float(w))
        for x in range(int(max(a, 0)), min(int(np.ceil(b)), w)):
            f = (min(b, x + 1.) - max(a, float(x))) / p
            if f <= 0: continue
            for i in range(H):
                for k in range(4): S[i, j, k] += T[i, x, k] * f
    return S

def alinha(o, x, y, r):
    """Composite old and new over F with padding P. Sample the new art every half point with a footprint of one
    original point. B[2i + a, 2j + b] samples (i, j) shifted by (a, b)/2."""
    g, X, Y = r; h, w = o.shape[:2]; f = np.array(F, np.float32); a = np.pad(o.astype(np.float32), ((P, P), (P, P), (0, 0))); q = a[..., 3:] / 255; O = a[..., :3] * q + f * (1 - q)
    N = area(np.ascontiguousarray(g), 2 * (h + 2 * P) + 1, 2 * (w + 2 * P) + 1, (y - P) * K - Y, (x - P) * K - X, K / 2); N = N[..., :3] + f * (1 - N[..., 3:] / 255); B = (N[:-1, :-1] + N[1:, :-1] + N[:-1, 1:] + N[1:, 1:]) / 4
    for m in (np.arange(O.shape[1]) - P + x <= 0, np.arange(O.shape[1]) - P + x >= 639): O[:, m] = B[::2, ::2][:O.shape[0], :O.shape[1]][:, m]      # ignore everything offstage and the edge column with corrupt disc colors
    return O, B

def canais(z):
    """Add red−green and yellow−blue channels to RGB. Pale eyes and pink noses against
    skin show up mainly there."""
    r, g, b = z[..., 0], z[..., 1], z[..., 2]; return z, ((r - g) * .9)[..., None], (((r + g) / 2 - b) * .7)[..., None]

@njit(cache=True, fastmath=True)
def some(D, BG, B, J, passos, emin, g0, V):
    """For each original detail D above background BG, measure the matching fraction in the new
    art. V keeps the worst loss."""
    h, w, nc = D.shape; R = 3
    for y in range(R, h - R):
        for x in range(R, w - R):
            e = 0.
            for a in range(-R, R + 1):
                for b in range(-R, R + 1):
                    for c in range(nc): d = D[y + a, x + b, c]; e += J[a + R, b + R] * d * d
            if e < emin * emin: continue
            m = -9.
            for s in range(len(passos)):
                dy, dx = passos[s]; n = 0.
                for a in range(-R, R + 1):
                    yy = min(max(2 * (y + a) + dy, 0), B.shape[0] - 1)
                    for b in range(-R, R + 1):
                        xx = min(max(2 * (x + b) + dx, 0), B.shape[1] - 1)
                        for c in range(nc): n += J[a + R, b + R] * D[y + a, x + b, c] * (B[yy, xx, c] - BG[y + a, x + b, c])
                m = max(m, n / (e + 60.) - .02 * (dy * dy + dx * dx))
                if m >= g0: break
            v = np.sqrt(e) * min(1 - m / g0, 1.3)
            if v > V[y, x]: V[y, x] = v

def mapa(O, B, ks=(3, 5, 9)):
    V = np.zeros(O.shape[:2], np.float32)
    for a, b in zip(canais(O), canais(B)):
        a, b = np.ascontiguousarray(a), np.ascontiguousarray(b)
        for k in ks:
            for op in (ndi.grey_closing, ndi.grey_opening): bg = op(a, (k, k, 1)); some(a - bg, bg, b, JAN, PASSOS, AJ['emin'], AJ['g0'], V)
    return V

def faltas(V, V0=None):
    """Return (score, x, y, size, peak, points) in drawing coordinates, worst first. With previous map V0, keep
    only details present in that version."""
    T = AJ['limiar']; L, n = ndi.label(ndi.binary_dilation(V > T, np.ones((3, 3)))); R = []
    for k, s in enumerate(ndi.find_objects(L), 1):
        v = np.where(L[s] == k, V[s], 0); m = v > T; yy, xx = np.nonzero(m); p = v[m]
        if V0 is not None and V0[s][m].max() > max(T, .6 * p.max()): continue
        R.append((float(p.max() * m.sum() ** .25), float((xx * p).sum() / p.sum()) + s[1].start - P, float((yy * p).sum() / p.sum()) + s[0].start - P, int(max(np.ptp(yy), np.ptp(xx)) + 1), float(p.max()), int(m.sum())))
    return sorted(R, reverse=True)

def um(t):
    pac, antes, c, L = t; a = abre(pac, c); b = antes and abre(antes, c); S = []
    for i in L:
        try:
            r = a(i); o, x, y = peca(c, i)
            if r is None: continue
            O, B = alinha(o, x, y, (np.asarray(r[0]), *r[1:])); V = mapa(O, B); V0 = None
            if b and V.max() > AJ['limiar']:
                r0 = b(i)
                if r0 is not None: V0 = mapa(*alinha(o, x, y, (np.asarray(r0[0]), *r0[1:])))
            q = np.pad(O, ((RC + 2,) * 2, (RC + 2,) * 2, (0, 0)), mode='edge')
            for f in faltas(V, V0): cy, cx = int(round(f[2])) + P, int(round(f[1])) + P; S.append((c, i, *f, q[cy:cy + 2 * RC + 5, cx:cx + 2 * RC + 5].astype(np.int16)))
        except Exception as e: S.append((c, i, -1., repr(e)[:120]))
    return S

def junta(S):
    """Group consecutive losses as (worst, drawings) when the surrounding original crops match within a shift
    of less than 2 points."""
    G = []; C = []
    for f in sorted(S, key=lambda f: -f[2]):
        q = f[-1]; m = q[2:-2, 2:-2]; achou = -1
        if C:
            Z = np.stack(C); d = np.full(len(C), 1e9)
            for a in range(5):
                for b in range(5): d = np.minimum(d, np.abs(Z[:, a:a + m.shape[0], b:b + m.shape[1]] - m).max(-1).mean((1, 2)))
            j = int(d.argmin()); achou = j if d[j] < 24 else -1
        if achou < 0: G.append((f, [f[1]])); C.append(q)
        else: G[achou][1].append(f[1])
    return G

def recorte(c, i, R, cx, cy, m, lado=170):
    """Show the original and each version in R around (cx, cy) with m points on each side."""
    o, x, y = peca(c, i); q = Image.new('RGB', ((lado + 4) * (len(R) + 1) - 4, lado + 12), (20, 20, 24)); B = (cx - m, cy - m, cx + m, cy + m); L = [(Image.fromarray(o), 0, B)]
    for r in R: L.append((r[0], 2, tuple((v + (x, y)[j % 2]) * K - r[1 + j % 2] for j, v in enumerate(B))) if r else (Image.new('RGBA', (1, 1)), 0, B))
    for k, (im, e, C) in enumerate(L): v = Image.new('RGBA', im.size, F + (255,)); v.alpha_composite(im); q.paste(v.convert('RGB').transform((lado, lado), Image.EXTENT, C, e, fillcolor=F), (k * (lado + 4), 12))
    return q

def folha(c, pacs, G, sai, col=5):
    U = [abre(p, c) for p in pacs]; Z = []
    for n, (f, L) in enumerate(G, 1): _, i, v, x, y, t = f[:6]; k = len(set(L)) - 1; z = recorte(c, i, [u(i) for u in U], x + .5, y + .5, max(11, t * .5 + 7)); ImageDraw.Draw(z).text((2, 0), f"{n}: {MIDIA['cenas'][c]['pasta'][:18]} {i} ({x:.0f},{y:.0f}) {v:.0f}" + f' +{k}' * (k > 0), fill=(255, 255, 0)); Z.append(z)
    if Z: w, h = Z[0].size; o = Image.new('RGB', (col * (w + 6), -(-len(Z) // col) * (h + 4)), (20, 20, 24)); [o.paste(z, (j % col * (w + 6), j // col * (h + 4))) for j, z in enumerate(Z)]; o.save(sai, quality=92)

def fecha_cena(pac, antes, sai, c, R, quantas):
    E = [s for s in R if s[2] < 0]; R = [s for s in R if s[2] >= 0]; G = junta(R); past = MIDIA['cenas'][c]['pasta']
    json.dump([dict(nota=round(f[2], 1), pico=round(f[6], 1), desenho=f[1], x=round(f[3], 1), y=round(f[4], 1), tam=f[5], pts=f[7], iguais=sorted(set(L))) for f, L in G], open(f'{sai}/{past}.json', 'w')); folha(c, [antes, pac] if antes else [pac], G[:quantas], f'{sai}/{past}.jpg')
    return f'{c}: {len(G)} faltas diferentes, {len(R)} ao todo, em {len({s[1] for s in R})} desenhos; notas {[round(f[2]) for f, _ in G[:10]]}' + (f' ERROS {len(E)} {E[:2]}' if E else '')

if __name__ == '__main__':
    a = sys.argv[1:]; op = {}
    for k in ('antes', 'quantas', 'limiar', 'g0', 'emin'):
        if '--' + k in a: j = a.index('--' + k); op[k] = a[j + 1] if k == 'antes' else float(a[j + 1]); del a[j:j + 2]
    antes = op.pop('antes', None); quantas = int(op.pop('quantas', 60)); pac, sai, *C = a; os.makedirs(sai, exist_ok=True); so = lambda d, m: os.path.exists(f"{d}/arte.json") or os.path.exists(f"{d}/{m['pasta']}/arte.json")
    C = C or [c for c, m in MIDIA['cenas'].items() if so(pac, m) and (not antes or so(antes, m))]; T = {}
    for c in C: D = MIDIA['cenas'][c]['desenhos']; u = sorted(set(unicos(c).values()), key=lambda i: -D[i][3] * D[i][4]); n = max(1, len(u) // 20); T[c] = [(pac, antes, c, u[k::n]) for k in range(n)]
    with mp.get_context('spawn').Pool(min(int(os.environ.get('CC_JUNTOS', 4)), 4), ajusta, (op,)) as p:
        S = {c: p.map_async(um, t, 1) for c, t in T.items()}
        for c in C: print(fecha_cena(pac, antes, sai, c, [s for l in S[c].get() for s in l], quantas), flush=True)
