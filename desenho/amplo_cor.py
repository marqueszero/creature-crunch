"""Cor trocada ou rajada: cada área que em 1996 é de uma cor só, e o que o desenho novo tem ali (nariz quase preto que virou rabisco, tampa que clareou, branco de olho rosado).
Uso: [CC_JUNTOS=3] amplo_cor.py PACOTE SAIDA [Cena …]      → SAIDA/<pasta>.jpg (1996 | novo, do pior para o melhor) e uma linha por cor: cor de 1996 → cor de agora, em quantos desenhos, quais. As 35 cenas levam cerca de 1 minuto.
Só conta área de 4 pontos ou mais fora do contorno. «troca» = a cor do meio da área mudou mais de 12; «rajada» = um quinto da área ou mais está longe da cor (mais de 12)."""
import sys, os, multiprocessing as mp
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from collections import defaultdict
from amplo_folhas import unicos
from amplo_some import abre, alinha, recorte, P
from pacote4k import peca
from recorta import MIDIA

N = int(os.environ.get('CC_MIUDO', 3))      # CC_MIUDO=2: também a área de 2 × 2 pontos (branco de olho, dente); aí há mais alarme falso, na beira do traço

def um(t):
    pac, c, L = t; a = abre(pac, c); S = []
    for i in L:
        r = a(i); o, x, y = peca(c, i)
        if r is None or min(o.shape[:2]) < 5: continue
        q = o.astype(np.int16); k = (ndi.minimum_filter(q[..., 3], N) > 252) & ((ndi.maximum_filter(q[..., :3], (N, N, 1)) - ndi.minimum_filter(q[..., :3], (N, N, 1))).max(-1) <= 3); k = ndi.binary_dilation(k, np.ones((2, 2)), origin=-1) if N == 2 else k; G, n = ndi.label(k)
        if not n: continue
        O, B = alinha(o, x, y, (np.asarray(r[0]), *r[1:])); O = O[P:-P, P:-P]; D = B[::2, ::2][P:P + O.shape[0], P:P + O.shape[1]] - O
        for j, s in enumerate(ndi.find_objects(G), 1):
            m = G[s] == j; t = int(m.sum())
            if t < 4: continue
            d = D[s][m]; e = np.abs(d).max(-1); v = float((e > 12).mean()); md = np.median(d, 0)
            if np.abs(md).max() > 12 or v > .2: yy, xx = np.nonzero(m & (np.abs(D[s]).max(-1) > 12)); S.append((c, i, t * v, int(s[1].start + np.median(xx)), int(s[0].start + np.median(yy)), 'troca' if np.abs(md).max() > 12 else 'rajada', tuple(int(z) // 4 * 4 for z in O[s][m][0]), tuple(int(z) for z in O[s][m][0] + md), t, max(np.ptp(yy), np.ptp(xx))))
    return S

if __name__ == '__main__':
    pac, sai, *C = sys.argv[1:]; os.makedirs(sai, exist_ok=True); C = C or [c for c, m in MIDIA['cenas'].items() if os.path.exists(f"{pac}/{m['pasta']}/arte.json")]
    with mp.get_context('spawn').Pool(min(int(os.environ.get('CC_JUNTOS', 3)), 4)) as p:
        T = {c: p.map_async(um, [(pac, c, u[k::8]) for u in [sorted(set(unicos(c).values()))] for k in range(8)], 1) for c in C}
        for c in C:
            G = defaultdict(list); [G[f[5], f[6]].append(f) for l in T[c].get() for f in l]; H = sorted(G.values(), key=lambda g: -sum(f[2] for f in g)); Z = []; u = abre(pac, c); print(f'{c}: {len(H)} cores, {sum(map(len, H))} áreas', flush=True)
            for g in H[:24]:
                g.sort(key=lambda f: -f[2]); print('  ', g[0][5], g[0][6], '→', g[0][7], f'{len(g)} áreas, {round(sum(f[2] for f in g))} pontos:', ' '.join(str(i) for i in dict.fromkeys(f[1] for f in g[:14])))
                for f in g[:2]: z = recorte(c, f[1], [u(f[1])], f[3] + .5, f[4] + .5, max(10, f[9] * .6 + 5)); ImageDraw.Draw(z).text((2, 0), f'{f[1]} ({f[3]},{f[4]}) {f[5]} {len(g)}x', fill=(255, 255, 0)); Z.append(z)
            if Z: w, h = Z[0].size; o = Image.new('RGB', (5 * (w + 6), -(-len(Z) // 5) * (h + 4)), (20, 20, 24)); [o.paste(z, (j % 5 * (w + 6), j // 5 * (h + 4))) for j, z in enumerate(Z)]; o.save(f"{sai}/{MIDIA['cenas'][c]['pasta']}.jpg", quality=92)
