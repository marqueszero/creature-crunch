"""Measure each drawing to choose curves for flat fills, painting for texture or the background itself.
  rotas.py DIR
DIR/rotas.json maps each scene to rows of flatness, area, background match fraction, opacity fraction,
straight-cut edge fraction and softness."""
import sys, os, json, time
import numpy as np
from multiprocessing import Pool
from PIL import Image
from recorta import MIDIA, RAIZ, desenho
import desenha

def um(c):
    m = MIDIA['cenas'][c]; o = []; ja = {}; f = None
    if m.get('fundo'): f = np.array(Image.open(f"{RAIZ}/cenas/{m['pasta']}/{m['fundo']}").convert('RGB')).astype(int)
    for i, d in enumerate(m['desenhos']):
        im, x, y = desenho(c, i); im = np.array(im); k = tuple(d[:5]); h, w = im.shape[:2]; a = im[..., 3]
        if k not in ja:
            b = np.r_[a[0], a[-1], a[:, 0], a[:, -1]]; ja[k] = round(desenha.chapado(im), 3), int((a > 0).sum()), round(float((a > 250).sum() / max((a > 0).sum(), 1)), 3), round(float((b > 250).mean()), 3), round(desenha.macio(im), 3)
        ig = 0.
        if f is not None:
            y0, x0, y1, x1 = max(y, 0), max(x, 0), min(y + h, f.shape[0]), min(x + w, f.shape[1])
            if y1 > y0 and x1 > x0:
                q = im[y0 - y:y1 - y, x0 - x:x1 - x]; op = q[..., 3] > 250
                if op.any(): ig = float((np.abs(q[..., :3].astype(int) - f[y0:y1, x0:x1]).max(-1)[op] <= 3).mean())
        ch, ar, opc, bei, mac = ja[k]; o.append([ch, ar, round(ig, 3), opc, bei, mac])
    return c, o

if __name__ == '__main__':
    t = time.time(); L = sorted(MIDIA['cenas'], key=lambda c: -len(MIDIA['cenas'][c]['desenhos']))
    with Pool(int(os.environ.get('CC_JUNTOS', 4))) as p: R = dict(p.imap_unordered(um, L, 1))
    json.dump(R, open(sys.argv[1] + '/rotas.json', 'w')); print('rotas', sum(map(len, R.values())), round(time.time() - t, 1), 's')
