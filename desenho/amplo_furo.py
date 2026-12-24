"""Furo ou mancha que o ampliador inventou: no desenho novo, buraco (transparente) ou mancha de outra cor, solta, onde 1996 é liso e cheio. É o contrário do amplo_some.py, que procura o que faltou.
Uso: [CC_JUNTOS=3] amplo_furo.py PACOTE SAIDA [Cena …]      → SAIDA/<pasta>.jpg (1996 | novo, do maior para o menor) e uma linha por cena"""
import sys, os, multiprocessing as mp
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from amplo_folhas import unicos
from amplo_some import abre, recorte, K
from pacote4k import peca
from recorta import MIDIA

def um(t):
    pac, c, L = t; u = abre(pac, c); S = []
    for i in L:
        r = u(i); o, x, y = peca(c, i)
        if r is None or min(o.shape[:2]) < 5: continue
        g, X, Y = np.asarray(r[0]), r[1], r[2]; a = o[..., 3] > 200; q = o[..., :3].astype(np.int16); J = np.ones((3, 3))
        d = np.stack([ndi.maximum_filter(np.where(a, q[..., k], -999), footprint=J) - ndi.minimum_filter(np.where(a, q[..., k], 999), footprint=J) for k in range(3)]).max(0); lisa = a & (d < 24) & (ndi.uniform_filter(a.astype(np.float32), 3) > .6)
        yy = np.floor((np.arange(g.shape[0]) + .5 + Y) / K - y).astype(int); xx = np.floor((np.arange(g.shape[1]) + .5 + X) / K - x).astype(int); my = (yy >= 0) & (yy < o.shape[0]); mx = (xx >= 0) & (xx < o.shape[1]); cy, cx = yy.clip(0, o.shape[0] - 1), xx.clip(0, o.shape[1] - 1)
        l = lisa[cy][:, cx] & my[:, None] & mx; v = q[cy][:, cx]
        for tipo, m in (('furo', g[..., 3] < 150), ('mancha', (g[..., 3] >= 150) & (np.abs(g[..., :3].astype(np.int16) - v).max(-1) > 45))):
            G, n = ndi.label(m)
            if not n: continue
            B = ndi.find_objects(G); T = np.bincount(G.ravel()); D = np.bincount(G.ravel(), l.ravel())
            for j in np.nonzero((T >= K * K * .7) & (D > .75 * T))[0]:
                if j: s = B[j - 1]; S.append((float(T[j]) / K / K, c, i, tipo, float(cx[s[1]].mean()), float(cy[s[0]].mean()), max(s[0].stop - s[0].start, s[1].stop - s[1].start) / K))
    return S

if __name__ == '__main__':
    pac, sai, *C = sys.argv[1:]; os.makedirs(sai, exist_ok=True); C = C or [c for c, m in MIDIA['cenas'].items() if os.path.exists(f"{pac}/{m['pasta']}/arte.json")]
    with mp.get_context('spawn').Pool(min(int(os.environ.get('CC_JUNTOS', 3)), 4)) as p:
        T = {c: p.map_async(um, [(pac, c, sorted(set(unicos(c).values()))[k::8]) for k in range(8)], 1) for c in C}
        for c in C:
            L = sorted((f for l in T[c].get() for f in l), reverse=True); u = abre(pac, c); print(f'{c}: {len(L)} em {len({f[2] for f in L})} desenhos', ' '.join(f'{f[2]}{f[3][0]}{f[0]:.1f}' for f in L[:14]), flush=True); Z = []
            for f in L[:40]: z = recorte(c, f[2], [u(f[2])], f[4] + .5, f[5] + .5, max(10, f[6] * .6 + 6)); ImageDraw.Draw(z).text((2, 0), f'{f[2]} ({f[4]:.0f},{f[5]:.0f}) {f[3]} {f[0]:.1f}', fill=(255, 255, 0)); Z.append(z)
            if Z: w, h = Z[0].size; o = Image.new('RGB', (5 * (w + 6), -(-len(Z) // 5) * (h + 4)), (20, 20, 24)); [o.paste(z, (j % 5 * (w + 6), j // 5 * (h + 4))) for j, z in enumerate(Z)]; o.save(f"{sai}/{MIDIA['cenas'][c]['pasta']}.jpg", quality=92)
