"""Preview the 1× wide room with objects in place, using extended sprites from lados_pecas where available.
  lados_monta.py estados.json PASTA_1X OUTPUT [--sem] [--com drawing,drawing] folder …"""
import sys, json
from PIL import Image
from multiprocessing import Pool
from lados_ver import NOME, estados
import numpy as np
from recorta import desenho, acerta
try: import lados_pecas
except ImportError: lados_pecas = None
def cola(o, c, i, solo=True):
    e = lados_pecas.estende(c, i) if lados_pecas else None
    if e: im, x, y = Image.fromarray(e[0]), e[1], e[2]
    else: im, x, y = desenho(c, i); im = Image.fromarray(acerta(np.array(im), x)); x0 = -x if -3 < x < 0 else 0; im = im.crop((x0, 0, im.width, im.height)); x += x0
    X = x + 107
    if X < o.width and y < o.height: o.alpha_composite(im.crop((max(-X, 0), max(-y, 0), im.width, im.height)), (max(X, 0), max(y, 0)))
def quadro(n, base, cam):
    o = Image.open(base).convert('RGBA')
    for a, i in cam: cola(o, a, i)
    return o.convert('RGB')
def um(a):
    n, E, p, sai, mais, sem = a; cam = [] if sem else max(E, key=lambda e: e[0])[2]
    if mais: cam = next((e[2] for e in sorted(E, key=lambda e: -e[0]) if all([NOME[n], m] in e[2] for m in mais)), [*cam, *[[NOME[n], m] for m in mais]])
    quadro(n, f'{p}/{n}.png', cam).resize((1708, 960), 3).save(f'{sai}/m-{n}.png')
if __name__ == '__main__':
    est, p, sai, *L = sys.argv[1:]; sem = '--sem' in L; mais = []
    if sem: L.remove('--sem')
    if '--com' in L: k = L.index('--com'); mais = [int(v) for v in L[k + 1].split(',')]; del L[k:k + 2]
    with Pool(4) as q: q.map(um, [(n, estados(est, n), p, sai, mais, sem) for n in L], 1)
