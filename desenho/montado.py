"""Sheet of composited frames showing 1996, new art and close-ups of the two largest differences. Use the
original background until a new one exists.
  montado.py DIR quadros.json OUTPUT.jpg scene:n [scene:n …]
n selects a saved frame from that scene."""
import sys, os, json
import numpy as np
from scipy import ndimage as ndi
from PIL import Image
from multiprocessing import Pool
import encosto, folha
from encosto import M, RAIZ, velha, nova, pasta
def sobre(base, P):
    b = base.copy()
    for p in P:
        if p is not None: b.alpha_composite(Image.fromarray(p[0]).crop((max(-p[1], 0), max(-p[2], 0), p[0].shape[1], p[0].shape[0])), (max(p[1], 0), max(p[2], 0))) if p[1] < b.width and p[2] < b.height and p[1] + p[0].shape[1] > 0 and p[2] + p[0].shape[0] > 0 else None
    return b
def um(a):
    L, FU, (cena, q, fundo, cam) = a; pasta(L); n = M[cena]['pasta']; f0 = Image.open(f'{RAIZ}/cenas/{n}/fundo.webp').convert('RGBA'); g = next((x for x in (f'{FU}/{n}/fundo-g.webp', f'{L}/cenas/{n}/fundo-g.webp') if os.path.exists(x)), None)
    f1 = Image.open(g).convert('RGBA') if g else f0.resize((2880, 2160), 3)
    v = sobre(f0, [velha(*x) for x in cam]).convert('RGB'); z = sobre(f1, [nova(*x, 'g') for x in cam]).convert('RGB')
    m = np.asarray(z.resize((640, 480), Image.BOX), np.float32); d = np.abs(m - np.asarray(v, np.float32)).mean(-1)
    if not g or True: d = d * (encosto.pilha([velha(*x) for x in cam], 640, 480)[0] > .5)   # compare only sprites. Backgrounds have their own sheet.
    b = ndi.uniform_filter(d, (36, 48)); o = Image.new('RGB', (4 * 470, 352)); o.paste(v.resize((466, 350), 3), (0, 0)); o.paste(z.resize((466, 350), 3), (470, 0)); onde = []
    for k in (0,):
        y, x = np.unravel_index(b.argmax(), b.shape); x0, y0 = min(max(x - 48, 0), 544), min(max(y - 36, 0), 408); onde.append((int(x), int(y), round(float(b.max()), 1))); c = (x0, y0, x0 + 96, y0 + 72)
        o.paste(v.crop(c).resize((466, 350), 0), (940, 0)); o.paste(z.crop([int(t * 4.5) for t in c]).resize((466, 350), 3), (1410, 0))
    return o, f'{cena} quadro {q}  pior em {onde}  diferenca media {d.mean():.2f}'
if __name__ == '__main__':
    L, FU, qs, sai, *so = sys.argv[1:]; Q = json.load(open(qs)); A = []
    for s in so: c, _, n = s.partition(':'); A.append([x for x in Q if x[0] == c][int(n or 0)])
    with Pool(int(os.environ.get('CC_JUNTOS', 4))) as p: folha.monta(p.map(um, [(L, FU, a) for a in A], 1), sai, W=1890)
