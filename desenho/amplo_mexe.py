"""Measure jitter across distinct scene animations. Show consecutive frames of the longest and shakiest
sequences, with the original above the new art.
  [CC_JUNTOS=4] amplo_mexe.py PACKAGE SCENE OUTPUT_DIR [strips=3] [FILE:SECTION:FRAME …]
File:section:frame arguments select just those strips starting at the specified transition."""
import sys, os, multiprocessing as mp
import numpy as np
from PIL import Image, ImageDraw
from recorta import MIDIA
from amplo_contato import abre
import amplo_video as V

def chaves(c, arq, s):
    sec = MIDIA['cenas'][c]['videos'][arq][s]; F = [V.expande(f) for f in sec['faixas']]; R = []
    for q in range(sec['quadros']):
        t = tuple(f[min(q, len(f) - 1)] for f in F if f)
        if not R or R[-1] != t: R.append(t)
    return R
def le(c, arq, s, a, b):
    """Keep only transitions a…b, each distinct frame once."""
    um = abre(PAC, c); cx = V.caixa_de(c, arq, s); L = []; ant = None
    for z in V.quadros(c, arq, s, um, cx):
        if ant is not None and (z[0] == ant[0]).all() and (z[1] == ant[1]).all(): continue
        ant = z; L.append(z)
        if len(L) >= b: break
    return L[a:]
def mede(t):
    c, arq, s, n = t
    try: L = le(c, arq, s, 0, 60); k = V.tremor(L); return arq, s, n, *k
    except Exception as e: return arq, s, n, 0, 0, 0, repr(e)[:80]
def tira(c, arq, s, q, sai, n=6):
    L = le(c, arq, s, q, q + n); m = np.any([(a != L[0][0]).any(-1) for a, _ in L], 0); y, x = np.nonzero(m)
    if len(y): x0, x1, y0, y1 = max(x.min() - 8, 0), x.max() + 9, max(y.min() - 8, 0), y.max() + 9; L = [(a[y0:y1, x0:x1], b[int(y0 * 4.5):int(y1 * 4.5), int(x0 * 4.5):int(x1 * 4.5)]) for a, b in L]
    h, w = L[0][0].shape[:2]; n = len(L); f = min(1980 / n / w, 950 / h, 6); t = (int(w * f), int(h * f)); o = Image.new('RGB', ((t[0] + 3) * n, 2 * t[1] + 14)); ImageDraw.Draw(o).text((2, 1), f'{c} {arq} {s} trocas {q}-{q + n - 1}', fill=(255, 255, 0))
    for i, (a, b) in enumerate(L): o.paste(Image.fromarray(a).resize(t, 0), (i * (t[0] + 3), 12)); o.paste(Image.fromarray(b).resize(t, 3), (i * (t[0] + 3), 14 + t[1]))
    o.save(sai, quality=92)
PAC = sys.argv[1] if len(sys.argv) > 1 else ''
if __name__ == '__main__':
    _, _, c, sai, *r = sys.argv; k = int(r[0]) if r else 3; os.makedirs(sai, exist_ok=True)
    if len(r) > 1:
        for j, t in enumerate(r[1:]): a, s, q = t.rsplit(':', 2); tira(c, a, int(s), int(q), f'{sai}/x{j}.jpg')
        sys.exit()
    T = {}
    for arq, S in MIDIA['cenas'][c]['videos'].items():
        for s in range(len(S)):
            try: R = chaves(c, arq, s)
            except Exception: continue
            if len(R) > 2: T.setdefault(frozenset(R), (c, arq, s, len(R)))
    T = sorted(T.values(), key=lambda t: -t[3])[:40]
    with mp.get_context('spawn').Pool(int(os.environ.get('CC_JUNTOS', 4))) as p: M = p.map(mede, T, 1)
    if not M: print(c, 'sem animação de mais de 2 quadros'); sys.exit()
    M.sort(key=lambda m: -(m[5] / max(m[4], 1)) * (m[4] > 300)); print(c, len(T), 'animações; tremor', round(100 * sum(m[5] for m in M) / max(sum(m[4] for m in M), 1), 3), '%')
    for m in M[:4]: print('  ', m[0], m[1], 'trocas', m[2], 'parados', m[4], 'mudaram', m[5], f'{100 * m[5] / max(m[4], 1):.2f}%', *m[6:])
    E = [(t[1], t[2]) for t in T[:k]]; E += [(M[0][0], M[0][1])] if (M[0][0], M[0][1]) not in E else []
    for j, (a, s) in enumerate(E): tira(c, a, s, 1, f'{sai}/{j}.jpg')
