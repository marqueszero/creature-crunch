"""A emenda em números: em cada faixa de 40 pontos de altura, a cor média dos 20 pontos de cada lado da beira do palco e a força do grão. Uso: lados_degrau.py PASTA_1X [pasta …]
Mostra só o que passa do que o próprio miolo varia ali. É pista de onde olhar, não prova."""
import sys, glob, os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
p, *L = sys.argv[1:]; L = L or sorted(os.path.basename(f)[:-4] for f in glob.glob(p + '/*.png')); n = 20
for s in L:
    a = np.asarray(Image.open(f'{p}/{s}.png').convert('RGB')).astype(np.float32); g = a.mean(-1); alto = g - ndi.gaussian_filter(g, 1.5); R = []
    for lado, X, sg in (('esq', 107, -1), ('dir', 747, 1)):
        col = lambda k, z=a: z[:, X + k * n:X + (k + 1) * n] if sg > 0 else z[:, X - (k + 1) * n:X - k * n]
        for y in range(0, 480, 40):
            m = lambda k: np.median(col(k)[y:y + 40].reshape(-1, 3), 0); d = float(np.abs(m(0) - m(-1)).max()); v = float(np.abs(m(-1) - m(-2)).max()); q = lambda k: float(col(k, alto)[y:y + 40].std()); r = q(0) / max(q(-1), .3)
            if d > 6 + v or (max(q(0), q(-1)) > 2.5 and not .6 < r < 1.6): R.append(f'{lado} {y}: tom {d:.0f} (miolo {v:.0f}) grão ×{r:.2f}')
    print(s, '·', '; '.join(R) or 'nada')
