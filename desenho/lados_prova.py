"""Preview the finished wide room at 3840×2160 with objects as the browser will show them. Prefer extended
sprites in pronto/, then the upscaled package, then stretched originals.
Only extended sprites cross the stage edge. Clip the others at 0 and 640.
  lados_prova.py ROOT OUTPUT folder[:drawing,drawing] …
Write OUTPUT/largo-<folder>.png."""
import sys, os, io, json
import numpy as np
from PIL import Image
from multiprocessing import Pool
from lados_ver import NOME, estados
from recorta import desenho, acerta
AMPLO = os.environ.get('CC_AMPLO', '../dados/arte/parte-0'); FUNDOS = os.environ.get('CC_FUNDOS', '../dados/fundos'); X0 = 480; P0, P1 = X0, X0 + 2880
def le(d, bin_, r): f = open(f'{d}/{bin_}', 'rb'); f.seek(r[0]); return Image.open(io.BytesIO(f.read(r[1]))).convert('RGBA'), r[2], r[3]
def objeto(R, c, n, i):
    p = f'{R}/pronto/{n}'; r = json.load(open(p + '/pecas.json'))['g'].get(str(i)) if os.path.exists(p + '/pecas.json') else None
    if r: return (*le(p, 'pecas-g.bin', r), True)
    a = f'{AMPLO}/{n}/arte.json'
    if os.path.exists(a):
        r = json.load(open(a))['g'][i]
        if r: return (*le(f'{AMPLO}/{n}', 'g.bin', r), False)
    im, x, y = desenho(c, i); im = Image.fromarray(acerta(np.array(im), x)); return im.resize((round(im.width * 4.5), round(im.height * 4.5)), 3), round(x * 4.5), round(y * 4.5), False
def um(a):
    R, sai, s, E = a; n, _, m = s.partition(':'); m = [int(v) for v in m.split(',') if v]; c = NOME[n]; E = sorted(E, key=lambda e: -e[0]); cam = next((e[2] for e in E if all([c, q] in e[2] for q in m)), E[0][2])
    o = Image.open(f'{R}/pronto/{n}/largo-g.webp').convert('RGBA'); f = f'{FUNDOS}/{n}/fundo-g.webp'
    if os.path.exists(f): o.paste(Image.open(f).convert('RGBA'), (P0, 0))            # overlay the corrected game background on the wide image in the center
    for d, i in cam:
        im, x, y, livre = objeto(R, d, n, i) if d == c else (*[(z.resize((round(z.width * 4.5), round(z.height * 4.5)), 3), round(q * 4.5), round(w * 4.5)) for z, q, w in [desenho(d, i)]][0], False); x += X0; a, b = (0, 3840) if livre else (P0, P1)
        e, t = max(a - x, 0), max(-y, 0); im = im.crop((e, t, min(im.width, b - x), min(im.height, 2160 - y)))
        if im.width > 0 and im.height > 0: o.alpha_composite(im, (x + e, y + t))
    o.convert('RGB').save(f'{sai}/largo-{n}{"-" + "-".join(map(str, m)) if m else ""}.png', compress_level=4); return n
if __name__ == '__main__':
    R, sai, *L = sys.argv[1:]; os.makedirs(sai, exist_ok=True)
    with Pool(3) as p: print(p.map(um, [(R, sai, s, estados(f'{R}/estados.json', s.split(':')[0])) for s in L], 1))
