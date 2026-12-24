"""Confere o pacote pelo próprio arquivo: abre cada desenho, reduz a 1996 e acusa mancha de tom errado, buraco e tinta a mais.
fraco: risco ou textura de pouco contraste (6 a 45 em 255) que mudou;
tom: área lisa do original (3×3 iguais) que ficou com outra cor; furo: ponto cheio e cercado que ficou transparente; sobra: tinta onde só havia vazio.
Uso: tom.py PASTA(lote ou pacote) SAIDA.json [cena …]"""
import sys, os, json
import numpy as np
from scipy import ndimage as ndi
from multiprocessing import Pool
import encosto, pacote4k, mede
def maior(m):
    L, n = ndi.label(m)
    if not n: return 0, 0, 0
    q = np.bincount(L.ravel())[1:]; k = q.argmax(); y, x = np.nonzero(L == k + 1); return int(q[k]), int(np.median(x)), int(np.median(y))
def um(a):
    L, c, i = a; encosto.ONDE or encosto.pasta(L); z = encosto.nova(c, i, 'g')
    im, x, y = pacote4k.peca(c, i); h, w = im.shape[:2]
    if z is None: return (c, i, dict(vazio=int((im[..., 3] > 0).sum())))
    o, X, Y = z; fy, fx = round(y * 4.5 - Y, 3), round(x * 4.5 - X, 3); H, W = o.shape[:2]
    if fx or fy: o = np.pad(o, ((0, 1), (0, 1), (0, 0)))[int(round(fy)):, int(round(fx)):]     # meio ponto: some no 1×
    H, W = int(np.ceil(h * 4.5)), int(np.ceil(w * 4.5)); o = np.pad(o, ((0, max(0, H - o.shape[0])), (0, max(0, W - o.shape[1])), (0, 0)))[:H, :W]
    n = mede.reduz(o, h, w) * 255; v = mede.premul(im) * 255; d = np.abs(n - v).max(-1)
    liso = (ndi.maximum_filter(v, (3, 3, 1)) - ndi.minimum_filter(v, (3, 3, 1))).max(-1) <= 4; op = v[..., 3] > 250
    r = {}
    for nome, m, minimo in (('tom', liso & op & (d > 12), 12), ('furo', ndi.minimum_filter(v[..., 3], 3) > 250, 3), ('sobra', ndi.maximum_filter(v[..., 3], 3) < 5, 3), ('fraco', op, 10)):
        if nome == 'furo': m = m & (n[..., 3] < 235)
        if nome == 'sobra': m = m & (n[..., 3] > 40)
        if nome == 'fraco':                                 # longe da tinta: a faixa 5×5 inteira é de cores vizinhas
            f = (ndi.maximum_filter(v, (5, 5, 1)) - ndi.minimum_filter(v, (5, 5, 1))).max(-1); m = m & (f >= 6) & (f <= 45) & (d > 8); q = int(m.sum())
            if q >= 40: r[nome] = (q, *maior(m)[1:])
            continue
        k = maior(m)
        if k[0] >= minimo: r[nome] = k
    return c, i, r
if __name__ == '__main__':
    L, sai, *so = sys.argv[1:]; encosto.pasta(L); V = set(); A = []
    for c, m in encosto.M.items():
        if (so and c not in so) or m['pasta'] not in encosto.ONDE: continue
        for i, d in enumerate(m['desenhos']):
            k = (c, *d[:5])
            if k not in V: V.add(k); A.append((L, c, i))
    with Pool(int(os.environ.get('CC_JUNTOS', 4))) as p: R = [r for r in p.imap_unordered(um, A, 16) if r[2]]
    json.dump(R, open(sai, 'w')); print(len(A), 'desenhos;', {k: sum(k in r[2] for r in R) for k in ('tom', 'furo', 'sobra', 'vazio', 'fraco')})
    for k in ('tom', 'furo', 'sobra', 'vazio', 'fraco'):
        for r in sorted((r for r in R if k in r[2]), key=lambda r: -(r[2][k] if k == 'vazio' else r[2][k][0]))[:14]: print(k, r[0], r[1], r[2][k])
