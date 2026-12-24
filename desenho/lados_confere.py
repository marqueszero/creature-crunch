"""O miolo é o de 1996? Sala: os 640 do centro iguais ao fundo do disco (salvo a coluna da borda com cor trocada). Peça: dentro do palco, igual ao desenho do disco. Uso: lados_confere.py PASTA_1X"""
import sys, glob, os
import numpy as np
from PIL import Image
from lados_ver import NOME
from recorta import RAIZ, desenho, acerta
import lados_pecas
ruim = 0
for f in sorted(glob.glob(sys.argv[1] + '/*.png')):
    n = os.path.basename(f)[:-4]; a = np.asarray(Image.open(f).convert('RGB')).astype(int)[:, 107:747]; b = np.asarray(Image.open(f'{RAIZ}/cenas/{n}/fundo.webp').convert('RGB')).astype(int); d = np.abs(a - b).max(-1); m = int((d[:, 1:639] > 0).sum())
    if m: ruim += 1; print(f'SALA {n}: {m} pontos do miolo diferentes')
for c, Q in lados_pecas.QUEM.items():
    for i in Q:
        im, x, y = desenho(c, i); im = acerta(np.array(im), x); o, X, Y = lados_pecas.estende(c, i); p = np.zeros((480, 640, 4), int); q = p.copy()
        for z, dst, (u, v) in ((im, p, (x, y)), (o, q, (X, Y))): h, w = z.shape[:2]; x0, y0 = max(u, 0), max(v, 0); x1, y1 = min(u + w, 640), min(v + h, 480); dst[y0:y1, x0:x1] = z[y0 - v:y1 - v, x0 - u:x1 - u]
        d = (np.abs(p - q).max(-1) > 0) & ((p[..., 3] > 0) | (q[..., 3] > 0)); m = int(d[:, 1:639].sum()); fora = X < -107 or X + o.shape[1] > 747
        if m or fora: ruim += 1; print(f'PEÇA {c} #{i}: {m} pontos diferentes dentro do palco{", passa da cena larga" if fora else ""}')
print('conferido:', 'tudo igual a 1996' if not ruim else f'{ruim} para olhar'); sys.exit(bool(ruim))
