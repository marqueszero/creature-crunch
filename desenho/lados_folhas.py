"""As peças continuadas de uma sala em folha própria para o ampliador (mesmo encaixe do amplo_folhas). Uso: lados_folhas.py SAIDA cena|pasta …  → SAIDA/<pasta>-pecas-NN.png e .json"""
import sys, os, json
import numpy as np
from PIL import Image
from recorta import MIDIA
from amplo_folhas import M, cor_da_folha, encaixa, sobre
import desenha, lados_pecas
E0, D1 = lados_pecas.E0, lados_pecas.D1
def moldura(c, i):
    """A peça com folga em volta; onde ela sai do quadro largo, a beira continua folga adentro, para o ampliador não inventar um fim."""
    im, x, y = lados_pecas.estende(c, i); o = desenha.emoldura(im, M); e = np.pad(im, ((M, M), (M, M), (0, 0)), mode='edge'); h, w = im.shape[:2]
    if x <= E0: o[:, :M] = e[:, :M]
    if x + w >= D1: o[:, -M:] = e[:, -M:]
    if y <= 0: o[:M] = e[:M]
    if y + h >= 480: o[-M:] = e[-M:]
    return o, x, y
def cena(c, sai):
    L = [(i, moldura(c, i)[0]) for i in sorted(lados_pecas.QUEM.get(c, {}))]
    if not L: return 0
    D = dict(L); cor = cor_da_folha(c); F = encaixa(L, 640, 480); n0 = MIDIA['cenas'][c]['pasta']
    for n, (w, h, pos) in enumerate(F):
        h = -(-(max(Y + D[i].shape[0] for i, (X, Y) in pos.items()) + 8) // 16) * 16; w = -(-(max(X + D[i].shape[1] for i, (X, Y) in pos.items()) + 8) // 16) * 16; o = np.empty((h, w, 3), np.uint8); o[:] = cor
        for i, (X, Y) in pos.items(): z = D[i]; v = o[Y:Y + z.shape[0], X:X + z.shape[1]]; m = z[..., 3] > 0; v[m] = sobre(z, cor)[m]
        Image.fromarray(o).save(f'{sai}/{n0}-pecas-{n:02d}.png'); json.dump(dict(cena=c, cor=cor, pecas={i: [*p, D[i].shape[1], D[i].shape[0]] for i, p in pos.items()}), open(f'{sai}/{n0}-pecas-{n:02d}.json', 'w'))
    return len(F)
if __name__ == '__main__':
    sai, *L = sys.argv[1:]; os.makedirs(sai, exist_ok=True); P = {c['pasta']: n for n, c in MIDIA['cenas'].items()}
    for c in L: c = P.get(c, c); print(c, cena(c, sai), 'folhas')
