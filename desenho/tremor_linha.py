"""Tremor da linha: pedaço de 12×12 com contorno que o original repete no quadro seguinte (parado ou deslocado até 6 pontos).
O novo tem de repetir também, em alta. Régua: o mesmo pedaço na ampliação simples (bicúbica).
Uso: tremor_linha.py SAIDA.jsonl --acaso N SEMENTE | SAIDA.jsonl CENA ARQUIVO SECAO FAIXA PRIMEIRO N"""
import sys, os, json, random
import numpy as np
from scipy import ndimage as ndi
from PIL import Image
from multiprocessing import Pool
from recorta import MIDIA, desenho
import desenha, mede
from tremor import pares, E
B = 12; D = 6

def bic(p):
    return np.stack([np.asarray(Image.fromarray(p[..., k].astype(np.float32)).resize((p.shape[1] * E, p.shape[0] * E), 3)) for k in range(4)], -1).clip(0, 1)

def um(a):
    cena, ids, nome = a; pal = desenha.paleta_cena(cena); ims = []
    for i in ids:
        im, x, y = desenho(cena, i); im = np.array(im); _, d = desenha.desenha(im, pal); ims.append((im, x, y, desenha.outra_escala(d, pal, *im.shape[:2], E)))
    x0 = min(z[1] for z in ims) - D; y0 = min(z[2] for z in ims) - D; w = max(z[1] + z[0].shape[1] for z in ims) - x0 + D; h = max(z[2] + z[0].shape[0] for z in ims) - y0 + D
    O, N, S = [], [], []
    for im, x, y, g in ims:
        o = np.zeros((h, w, 4), np.float32); p = mede.premul(im); o[y - y0:y - y0 + im.shape[0], x - x0:x - x0 + im.shape[1]] = p
        q = np.zeros((h * E, w * E, 4), np.float32); q[(y - y0) * E:(y - y0) * E + g.shape[0], (x - x0) * E:(x - x0) * E + g.shape[1]] = mede.premul(g)
        O.append(o); N.append(q); S.append(bic(o))
    r = []
    for k in range(1, len(O)):
        a, b = O[k], O[k - 1]; ink = (a[..., 3] > .8) & (a[..., :3].max(-1) < .2)
        H, W = h // B, w // B; bl = lambda z: z[:H * B, :W * B].reshape(H, B, W, B)
        tem = bl(ink).sum((1, 3)); vis = bl(a[..., 3] > .02).mean((1, 3)); best = np.full((H, W), 9.); arg = np.zeros((H, W, 2), int)
        for dy in range(-D, D + 1):
            for dx in range(-D, D + 1):
                m = bl(np.abs(a - np.roll(b, (dy, dx), (0, 1))).max(-1)).mean((1, 3)); q = m < best - 1e-6; best[q] = m[q]; arg[q] = dy, dx
        for i, j in zip(*np.nonzero((tem >= 6) & (vis > .5))):
            y, x = i * B, j * B; dy, dx = arg[i, j]; yy, xx = y - dy, x - dx
            if yy < 0 or xx < 0 or yy + B > h or xx + B > w: continue
            f = lambda Z: np.abs(Z[k][y * E:(y + B) * E, x * E:(x + B) * E] - Z[k - 1][yy * E:(yy + B) * E, xx * E:(xx + B) * E]).max(-1)
            n = f(N); s = f(S); r.append([ids[k], int(x), int(y), int(dy), int(dx), round(float(best[i, j]), 4), round(float(n.mean()), 4), round(float(s.mean()), 4), round(float((n > .5).mean()), 4), round(float((s > .5).mean()), 4)])
    return dict(nome=nome, r=r)

if __name__ == '__main__':
    a = sys.argv[2:]
    if a[0] == '--acaso':
        T = [(c, q, f'{c}/{arq}/{s}/{f}') for c, m in MIDIA['cenas'].items() for arq, secs in m['videos'].items() for s, sec in enumerate(secs) for f, fx in enumerate(sec['faixas'])
             for q in [pares(c, [z[0] for z in fx], 10 ** 6)] if len(set(q)) >= 6]
        random.Random(int(a[2])).shuffle(T); R = random.Random(5); L = []
        for c, q, n in T[:int(a[1])]: k = R.randrange(len(q) - 5); L.append((c, q[k:k + 6], n))
    else:
        c, arq, s, f, p, n = a; q = [z[0] for z in MIDIA['cenas'][c]['videos'][arq][int(s)]['faixas'][int(f)] if z[0] >= 0]; L = [(c, pares(c, q[int(p):], int(n)), f'{c}/{arq}/{s}/{f}')]
    for c in sorted({l[0] for l in L}): desenha.paleta_cena(c)
    with Pool(int(os.environ.get('CC_JUNTOS', 4))) as p: R = list(p.imap_unordered(um, L, 1))
    open(sys.argv[1], 'w').write('\n'.join(json.dumps(r) for r in R))
    X = np.array([q[5:] for r in R for q in r['r']]); print('pedaços com contorno', len(X))
    for lo, hi, n in ((-1, .004, 'idêntico'), (.004, .03, 'quase igual'), (.03, .08, 'pouco mudado'), (.08, 9, 'redesenhado')):
        m = (X[:, 0] > lo) & (X[:, 0] <= hi)
        if m.any(): print(f'{n}: {m.sum()} pedaços; original {X[m,0].mean():.4f}; novo {X[m,1].mean():.4f}, ampliação simples {X[m,2].mean():.4f}; em alta pontos trocados: novo {100*X[m,3].mean():.2f}%, simples {100*X[m,4].mean():.2f}%')
    P = sorted(([r['nome']] + q for r in R for q in r['r'] if q[5] <= .03), key=lambda q: -(q[7] - q[8]))[:6]
    for q in P: print(q)
