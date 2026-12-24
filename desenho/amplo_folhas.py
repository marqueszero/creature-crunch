"""Folhas para o ampliador: os desenhos de uma cena encaixados pela silhueta em fundo liso, vizinhos de animação na mesma folha.
Uso: amplo_folhas.py SAIDA [--w 640 --h 480 --cor r,g,b --so i,j,k --nome sufixo] cena …
Sai: SAIDA/<pasta>[sufixo]-NN.png e .json { cena, cor, pecas: { desenho: [X, Y, L, A] } }  X, Y = canto da peça (com a folga M em volta) na folha.
Desenho repetido no disco (mesmo recorte e mesmo lugar) entra uma vez só: quem usa pergunta por `unicos`."""
import sys, os, json
import numpy as np
from scipy import ndimage as ndi
from numba import njit
from PIL import Image
from recorta import MIDIA
from pacote4k import peca
import desenha
from amplo_costura import costura, barra
M = 4; COR = (150, 165, 180); BORDA = 8; G = 4               # G = passo da grade de encaixe

def unicos(c):
    """{desenho: desenho que o representa}, com a regra do pacote4k: borda do palco e laterais do laboratório não são a mesma peça em outro lugar."""
    p = {}; o = {}
    for i, d in enumerate(MIDIA['cenas'][c]['desenhos']): o[i] = p.setdefault((*d[:5], d[5] if d[5] <= 0 else 1), i)
    return o

def moldura(c, i):
    """A peça com folga M em volta; o corte reto na beira do palco (ou de cor cheia) continua folga adentro, para o ampliador não inventar um fim."""
    im, x, y = peca(c, i); im = costura(im, x) if c == 'Lab' and (x < 0 or x + im.shape[1] > 640) else im; im = barra(im, x, y) if (c, i) == ('Lab', 510) else im; o = desenha.emoldura(im, M); h, w = im.shape[:2]; e = np.pad(im, ((M, M), (M, M), (0, 0)), mode='edge')
    E, D = (-107, 747) if c == 'Lab' else (0, 640)
    if x <= E or x == 0: o[:, :M] = e[:, :M]
    if x + w >= D or x + w == 640: o[:, -M:] = e[:, -M:]
    if y <= 0: o[:M] = e[:M]
    if y + h >= 480: o[-M:] = e[-M:]
    return o, x, y

def cor_da_folha(c):
    """A cor clara mais longe de tudo o que a cena usa (o vazio não pode parecer cinza de metal nem azul de camisa). Pesa a área de cada cor; clara, porque o contorno é preto."""
    from recorta import desenho
    u = sorted(set(unicos(c).values())); u = u[::max(1, len(u) // 150)]; q = []
    for i in u: a = np.array(desenho(c, i)[0]); q.append(a[a[..., 3] > 200][:, :3])
    q = np.concatenate(q) // 8; k, n = np.unique(q, axis=0, return_counts=True); n = n / n.sum(); m = n > 4e-5; k = k[m] * 8. + 4; n = n[m]
    g = np.arange(70, 251, 15); L = np.array([(r, v, b) for r in g for v in g for b in g if .3 * r + .59 * v + .11 * b > 135 and max(r, v, b) - min(r, v, b) < 130], float)
    d = np.sqrt((((L[:, None] - k[None]) * [1, 1, .7]) ** 2).sum(-1)); nota = (np.minimum(d, 90) ** 1 - 90) @ (n ** .35) + 1.5 * d.min(1); return tuple(int(v) for v in L[nota.argmax()])

def sobre(o, cor):
    a = o[..., 3:].astype(np.float32) / 255; return (o[..., :3] * a + np.array(cor, np.float32) * (1 - a)).round().astype(np.uint8)

@njit(cache=True)
def lugar_livre(oc, py, px, mh, mw, b):
    """Primeiro canto livre, de cima para baixo e da esquerda para a direita. Os pontos da silhueta vêm embaralhados: quase sempre o primeiro já diz não."""
    H, W = oc.shape
    for Y in range(b, H - b - mh + 1):
        for X in range(b, W - b - mw + 1):
            ok = True
            for k in range(len(py)):
                if oc[Y + py[k], X + px[k]]: ok = False; break
            if ok: return Y, X
    return -1, -1

def encaixa(L, W, H):
    """L = [(i, RGBA)] na ordem da animação → folhas [(w, h, {i: (X, Y)})]. Cada folha recebe o maior que falta entre os próximos da fila e o que mais couber."""
    pol = lambda m: m[:m.shape[0] // G * G, :m.shape[1] // G * G].reshape(m.shape[0] // G, G, -1, G).any((1, 3))
    masc = {}
    for i, o in L:
        m = np.pad(o[..., 3] > 0, ((2, 2 + G), (2, 2 + G))); masc[i] = pol(ndi.binary_dilation(m, iterations=2))
    sorteio = np.random.default_rng(1); pts = {i: tuple(z[sorteio.permutation(len(z))].T.copy()) for i, z in ((i, np.argwhere(m)) for i, m in masc.items())}
    falta = [i for i, _ in L]; dim = {i: o.shape[:2] for i, o in L}; F = []
    while falta:
        jan = falta[:80]; w = max(W, dim[falta[0]][1] + 2 * BORDA); h = max(H, dim[falta[0]][0] + 2 * BORDA); oc = np.zeros((h // G, w // G), bool); b = 1; pos = {}
        ordem = [falta[0]] + sorted(jan[1:], key=lambda i: -dim[i][0] * dim[i][1]) + falta[80:200]
        erros = 0
        for i in ordem:
            if erros > 40: break
            Y, X = lugar_livre(oc, *pts[i], *masc[i].shape, b)
            if Y < 0: erros += 1; continue
            mh, mw = masc[i].shape; oc[Y:Y + mh, X:X + mw] |= masc[i]; pos[i] = (X * G + 2, Y * G + 2)
        falta = [i for i in falta if i not in pos]; F.append((w, h, pos))
    return F

def cena(c, sai, W=640, H=480, cor=None, so=None, nome=''):
    cor = cor or cor_da_folha(c); u = unicos(c); L = [(i, moldura(c, i)[0]) for i in sorted(set(u.values())) if so is None or i in so]; L = [(i, o) for i, o in L if (o[..., 3] > 0).any()]; D = dict(L); F = encaixa(L, W, H); pasta = MIDIA['cenas'][c]['pasta']
    for n, (w, h, pos) in enumerate(F):
        if n == len(F) - 1:                                  # a última encolhe para o que tem
            h = -(-(max(Y + D[i].shape[0] for i, (X, Y) in pos.items()) + BORDA) // 16) * 16; w = -(-(max(X + D[i].shape[1] for i, (X, Y) in pos.items()) + BORDA) // 16) * 16
        o = np.empty((h, w, 3), np.uint8); o[:] = cor
        for i, (X, Y) in pos.items():
            z = D[i]; v = o[Y:Y + z.shape[0], X:X + z.shape[1]]; m = z[..., 3] > 0; v[m] = sobre(z, cor)[m]
        Image.fromarray(o).save(f'{sai}/{pasta}{nome}-{n:02d}.png'); json.dump(dict(cena=c, cor=cor, pecas={i: [*p, D[i].shape[1], D[i].shape[0]] for i, p in pos.items()}), open(f'{sai}/{pasta}{nome}-{n:02d}.json', 'w'))
    return len(F), len(L), sum(w * h for w, h, _ in F) / 307200

if __name__ == '__main__':
    sai, *a = sys.argv[1:]; os.makedirs(sai, exist_ok=True); k = {}
    for op, f in (('--w', int), ('--h', int), ('--cor', lambda s: tuple(map(int, s.split(',')))), ('--so', lambda s: set(map(int, s.split(',')))), ('--nome', str)):
        if op in a: j = a.index(op); k[dict(w='W', h='H').get(op[2:], op[2:])] = f(a[j + 1]); del a[j:j + 2]
    for c in a: n, q, t = cena(c, sai, **k); print(c, q, 'desenhos,', n, 'folhas,', round(t, 2), 'telas de 640×480', flush=True)
