"""Desenhos que acabam a 1–3 pontos da borda com corte reto (o lados_ver só olha quem encosta nela). Uso: lados_quase.py estados.json"""
import sys, json
import numpy as np
from recorta import desenho
E = json.load(open(sys.argv[1]))
for c, L in E.items():
    tot = sum(e[0] for e in L); q = {}
    for e in L:
        for n, i in e[2]: q[(n, i)] = q.get((n, i), 0) + e[0]
    for (n, i), k in sorted(q.items()):
        im, x, y = desenho(n, i); a = np.asarray(im)[..., 3] > 200; w = a.shape[1]
        for lado, d, col in (('esq', x, 0), ('dir', 640 - x - w, w - 1)):
            if 1 <= d <= 3 and a[:, col].sum() >= 9: print(f'{c}: {lado} {n} #{i} a {d} da borda, {int(a[:, col].sum())} px opacos, y{y} {im.size}, em {100 * k / tot:.1f}%')
