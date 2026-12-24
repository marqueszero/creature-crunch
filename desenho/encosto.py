"""Peças que se encostam: monta quadros da partida com o pacote novo e com o de 1996 e procura fresta que não havia.
Fresta: ponto coberto por inteiro em 1996, com os vizinhos também, onde a pilha de peças nova deixa ver o fundo. Só conta perto de onde duas peças se encontram.
Uso: encosto.py PASTAS(lote ou pacote) quadros.json SAIDA.json [cena …]"""
import sys, os, io, json, glob
import numpy as np
from scipy import ndimage as ndi
from PIL import Image
from multiprocessing import Pool
from recorta import RAIZ, acerta
M = json.load(open(RAIZ + '/midia.json'))['cenas']; PLANTA = int(os.environ.get('CC_PLANTA', 0)); ONDE = {};   # CC_PLANTA=2 empurra metade das peças, para provar que ele acusa
ARTE = {}; FOLHA = {}
def pasta(L):
    for d in glob.glob(L + '/parte-*/*') + glob.glob(L + '/cenas/*'):
        if os.path.exists(d + '/arte.json'): ONDE[os.path.basename(d)] = d
def nova(c, d, t):
    n = M[c]['pasta']; A = ARTE.get(n) or ARTE.setdefault(n, json.load(open(ONDE[n] + '/arte.json'))); a = A[t][d]
    if not a: return None
    with open(f'{ONDE[n]}/{t}.bin', 'rb') as f: f.seek(a[0]); b = f.read(a[1])
    return np.asarray(Image.open(io.BytesIO(b)).convert('RGBA')), a[2] + (PLANTA if d % 2 else 0), a[3]
def velha(c, d):
    f, sx, sy, w, h, x, y, _ = M[c]['desenhos'][d]; k = f'{RAIZ}/cenas/{M[c]["pasta"]}/{M[c]["folhas"][f]}'
    if k not in FOLHA:
        if len(FOLHA) > 6: FOLHA.pop(next(iter(FOLHA)))
        FOLHA[k] = np.asarray(Image.open(k).convert('RGBA'))
    return acerta(FOLHA[k][sy:sy + h, sx:sx + w].copy(), x), x, y
def pilha(P, W, H):
    """Quanto a pilha cobre, quantas peças passam no ponto (alfa > 0) e a cor sobre cinza."""
    cob = np.zeros((H, W), np.float32); n = np.zeros((H, W), np.uint8); cor = np.full((H, W, 3), 128, np.float32); soma = np.zeros((H, W), np.float32)
    for p in P:
        if p is None: continue
        z, x, y = p; h, w = z.shape[:2]; x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
        if x1 <= x0 or y1 <= y0: continue
        z = z[y0 - y:y1 - y, x0 - x:x1 - x]; a = z[..., 3].astype(np.float32) / 255; s = np.s_[y0:y1, x0:x1]
        cob[s] = 1 - (1 - cob[s]) * (1 - a); n[s] += a > 0; soma[s] = np.maximum(soma[s], a); cor[s] = cor[s] * (1 - a[..., None]) + z[..., :3] * a[..., None]
    return cob, n, soma, cor
def um(a):
    cena, q, fundo, cam, t, e, L = a; pasta(L) if not ONDE else 0
    if any(M[c]['pasta'] not in ONDE for c, _ in cam): return None
    W, H = int(640 * e), int(480 * e); c0, n0, _, r0 = pilha([velha(*x) for x in cam], 640, 480); c1, n1, s1, r1 = pilha([nova(*x, t) for x in cam], W, H)
    cheio = ndi.minimum_filter(c0, 3) > .99; junta = ndi.maximum_filter(n0, 3) > 1
    yy, xx = (np.arange(H) / e).astype(int), (np.arange(W) / e).astype(int); dentro = (cheio & junta)[yy][:, xx]
    f = dentro & (c1 < .97); L_, k = ndi.label(f, np.ones((3, 3))); A = []
    if k:
        o = ndi.find_objects(L_); m = ndi.sum(1 - c1, L_, range(1, k + 1))
        for i in np.argsort(-m)[:6]: A.append((round(float(m[i]), 1), int(o[i][1].start / e), int(o[i][0].start / e), o[i][1].stop - o[i][1].start, o[i][0].stop - o[i][0].start))
    # a cor montada, reduzida, contra a de 1996: na junta tem de errar o mesmo que dentro das peças
    im = np.asarray(Image.fromarray(r1.round().astype(np.uint8)).resize((640, 480), Image.BOX), np.float32); d = np.abs(im - r0).mean(-1); D = ndi.minimum_filter(c0, 3) > .99
    j = D & (ndi.maximum_filter(n0, 3) != ndi.minimum_filter(n0, 3)); i = D & ~j
    return dict(cena=cena, quadro=q, pontos=int(dentro.sum()), frestas=int(f.sum()), vaza=round(float((1 - c1)[f].sum()), 1), pior=A, junta=round(float(d[j].mean()) if j.any() else 0, 2), dentro=round(float(d[i].mean()) if i.any() else 0, 2))
if __name__ == '__main__':
    L, qs, sai, *so = sys.argv[1:]; pasta(L); Q = [x for x in json.load(open(qs)) if not so or x[0] in so]
    with Pool(int(os.environ.get('CC_JUNTOS', 4))) as p: R = [r for r in p.imap_unordered(um, [(*x, t, e, L) for x in Q for t, e in (('g', 4.5),)], 4) if r]
    json.dump(R, open(sai, 'w')); R.sort(key=lambda r: -r['vaza']); n = sum(r['pontos'] for r in R)
    print(f'{len(R)} quadros, {n / 1e6:.0f} M pontos perto de encontro de peças, {sum(r["frestas"] for r in R)} com fresta ({1e6 * sum(r["frestas"] for r in R) / max(n, 1):.0f} por milhão); erro de cor na junta {np.mean([r["junta"] for r in R]):.2f}, dentro {np.mean([r["dentro"] for r in R]):.2f}')
    for r in R[:12]: print(r)
