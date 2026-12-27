"""Extract drawings from the package as PNGs.
  recorta.py OUTPUT scene:index … | recorta.py OUTPUT --acaso N SEED | --video SCENE FILE SECTION TRACK"""
import json, random, sys, os
import numpy as np
from PIL import Image
RAIZ = os.environ.get('CC_PACOTE') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dados', 'pacote')
MIDIA = json.load(open(os.path.join(RAIZ, 'midia.json')))
_f = {}
def folha(cena, i):
    k = (cena, i)
    if k not in _f:
        c = MIDIA['cenas'][cena]
        if len(_f) > 6: _f.pop(next(iter(_f)))
        _f[k] = Image.open(os.path.join(RAIZ, 'cenas', c['pasta'], c['folhas'][i])).convert('RGBA')
    return _f[k]
def desenho(cena, i):
    f, sx, sy, w, h, x, y = MIDIA['cenas'][cena]['desenhos'][i][:7]
    return folha(cena, f).crop((sx, sy, sx + w, sy + h)), x, y
def acerta(im, x):
    """On some disc sprites, stage column 0 is slightly dark with red and blue swapped. Swap them back and
    match the adjacent pixel where both should have the same color."""
    if x > 0 or im.shape[1] < 3 - x: return im
    c = im[:, -x].astype(int); v = im[:, 1 - x].astype(int); m = (c[:, 3] > 60) & (v[:, 3] > 60) & (np.abs(v[:, 0] - v[:, 2]) > 20); d = c[:, [2, 1, 0, 3]]
    if m.sum() < 3 or np.abs(c[m][:, :3] - v[m][:, :3]).mean() < 1.25 * np.abs(d[m][:, :3] - v[m][:, :3]).mean() + 1: return im
    o = im.copy(); o[:, -x] = np.where((np.abs(d - v).max(1) < 40)[:, None], v, d); return o

if __name__ == '__main__':
    saida, *a = sys.argv[1:]
    os.makedirs(saida, exist_ok=True)
    lista = []
    if a[0] == '--acaso':
        todos = [(c, i) for c, m in MIDIA['cenas'].items() for i in range(len(m['desenhos']))]
        random.Random(int(a[2])).shuffle(todos)
        lista = sorted(todos[:int(a[1])])
    elif a[0] == '--video':
        fx = MIDIA['cenas'][a[1]]['videos'][a[2]][int(a[3])]['faixas'][int(a[4])]
        lista = [(a[1], d) for d, _ in fx if d >= 0]
    else:
        lista = [(s.rsplit(':', 1)[0], int(s.rsplit(':', 1)[1])) for s in a]
    idx = []
    for n, (c, i) in enumerate(lista):
        im, x, y = desenho(c, i)
        nome = f'{n:04d}.png'
        im.save(os.path.join(saida, nome))
        idx.append(dict(arquivo=nome, cena=c, desenho=i, x=x, y=y, w=im.width, h=im.height))
    json.dump(idx, open(os.path.join(saida, 'indice.json'), 'w'), indent=0)
    print(len(idx))
