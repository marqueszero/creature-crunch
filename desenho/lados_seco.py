"""Quão seca é a borda e quanto grão há, no miolo e nas laterais (só pista; a prova é olhar em 4K). Uso: lados_seco.py PASTA_1X [pasta …]
seco = mediana, nas bordas fortes, de quanto do degrau cabe em 1 ponto (1 é seca). grão = desvio miúdo onde não há borda."""
import sys, glob, os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
def mede(a):
    g = a @ np.array([.3, .59, .11]); R = []; G = []
    for z in (g, g.T):
        d = np.abs(np.diff(z, axis=1)); m = d == ndi.maximum_filter1d(d, 7, axis=1); m &= d > 14; r = np.abs(np.roll(z, -4, 1)[:, :-1] - np.roll(z, 3, 1)[:, :-1]); m[:, :4] = m[:, -4:] = False; k = m & (r > 30); R.append(np.clip(d[k] / r[k], 0, 1.3))
    f = ndi.maximum_filter(ndi.gaussian_gradient_magnitude(g, 1.5), 5); q = f <= np.percentile(f, 40); h = g - ndi.gaussian_filter(g, 1.2); dx, dy = np.diff(h, axis=1)[:-1][q[:-1, :-1]].std(), np.diff(h, axis=0)[:, :-1][q[:-1, :-1]].std(); R = np.concatenate(R)
    return (float(np.median(R)) if len(R) > 40 else np.nan), float(h[q].std()), float(dx / max(dy, .1))
if __name__ == '__main__':
    p, *L = sys.argv[1:]
    for n in L or sorted(os.path.basename(f)[:-4] for f in glob.glob(p + '/*.png')):
        a = np.asarray(Image.open(f'{p}/{n}.png').convert('RGB'), float); print(f'{n:20s}', *(f'{q} seco {s:.2f} grão {g:.2f} h/v {r:.2f} ·' for q, (s, g, r) in zip(('esq', 'miolo', 'dir'), map(mede, (a[:, :107], a[:, 107:747], a[:, 747:])))))
