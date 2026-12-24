"""Caco claro: ponto do desenho novo mais claro do que tudo o que 1996 tem ali em volta e de um matiz que ali não existe (resto da cor da folha entre dois contornos). Lista e folha 1996 | novo, do maior para o menor.
Uso: [CC_JUNTOS=4] amplo_caco.py PACOTE SAIDA.jpg [quantos=60] CENA [CENA…]     MODO=branco: só o branco onde 1996 não tem nada claro a 2 pontos; MATIZ=.4: quanto o matiz tem de fugir"""
import sys, os, multiprocessing as mp
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from amplo_contato import abre
from pacote4k import peca
from recorta import MIDIA
K = 4.5; BRANCO = os.environ.get('MODO') == 'branco'
def pre(z): z = z.astype(np.float32); z[..., :3] *= z[..., 3:] / 255; return z

def um(t):
    pac, c, L = t; a = abre(pac, c); S = []
    for i in L:
        try: o, x, y = peca(c, i); r = a(i)
        except Exception as e: S.append((0, c, i, repr(e)[:80], None)); continue
        if r is None: continue
        g, X, Y = r; o, g = np.asarray(o), np.asarray(g); h, w = o.shape[:2]; P = 4; O = np.pad(pre(o)[..., :3], ((P, P), (P, P), (0, 0))); T = np.stack([ndi.maximum_filter(O[..., k], 3) for k in range(3)], -1)
        iy = np.clip(((np.arange(g.shape[0]) + .5 + Y) / K - y + P).astype(int), 0, h + 2 * P - 1); ix = np.clip(((np.arange(g.shape[1]) + .5 + X) / K - x + P).astype(int), 0, w + 2 * P - 1)
        d = pre(g)[..., :3] - T[iy][:, ix]; m = ndi.binary_opening((d.mean(-1) > 25) & (d.min(-1) > 4), np.ones((2, 2))); G, n = ndi.label(m, np.ones((3, 3)))
        if BRANCO: V5 = ndi.maximum_filter(O.min(-1), 5); z5 = pre(g)[..., :3].min(-1); m = ndi.binary_opening((z5 > 140) & (V5[iy][:, ix] < 80), np.ones((2, 2))); G, n = ndi.label(m, np.ones((3, 3)))
        if not n: continue
        cor = O / np.maximum(O.max(-1, keepdims=True), 1); tem = O.max(-1) > 45; u = pre(g)[..., :3]; yy, xx = np.nonzero(m); U = u[yy, xx]; U = U / np.maximum(U.max(-1, keepdims=True), 1); perto = np.full(len(yy), 9.)
        for a1 in range(-2, 3):
            for a2 in range(-2, 3): J1, J2 = np.clip(iy[yy] + a1, 0, O.shape[0] - 1), np.clip(ix[xx] + a2, 0, O.shape[1] - 1); perto = np.minimum(perto, np.where(tem[J1, J2], np.abs(cor[J1, J2] - U).max(-1), 9))
        m2 = np.zeros_like(m); m2[yy, xx] = BRANCO or perto > float(os.environ.get('MATIZ', .4)); m = ndi.binary_opening(m2, np.ones((2, 2))); G, n = ndi.label(m, np.ones((3, 3)))
        for k, b in enumerate(ndi.find_objects(G), 1):
            q = G[b] == k; s = int(q.sum())
            if s < 12: continue
            f = float(d[b][q].mean()); cy, cx = ((b[0].start + b[0].stop) / 2 + Y) / K - y, ((b[1].start + b[1].stop) / 2 + X) / K - x; R = 9; B = (cx - R, cy - R, cx + R, cy + R); F = (214, 90, 178); z = Image.new('RGB', (324, 172)); 
            v = Image.new('RGBA', (w, h), F + (255,)); v.alpha_composite(Image.fromarray(o)); z.paste(v.convert('RGB').transform((160, 160), Image.EXTENT, B, 0), (0, 12)); v = Image.new('RGBA', (g.shape[1], g.shape[0]), F + (255,)); v.alpha_composite(Image.fromarray(g)); z.paste(v.convert('RGB').transform((160, 160), Image.EXTENT, tuple((p + q0) * K - r0 for p, q0, r0 in zip(B, (x, y, x, y), (X, Y, X, Y))), 2), (163, 12))
            ImageDraw.Draw(z).text((2, 0), f"{MIDIA['cenas'][c]['pasta'][:14]} {i} ({cx:.0f},{cy:.0f}) {s} +{f:.0f}", fill=(255, 255, 0)); S.append((s * f, c, i, (round(cx, 1), round(cy, 1), s, round(f), hash(np.asarray(z)[12:, 163:].tobytes())), z))
    return S

if __name__ == '__main__':
    pac, sai, *C = sys.argv[1:]; q = int(C.pop(0)) if C[0].isdigit() else 60; J = int(os.environ.get('CC_JUNTOS', 4)); T = [(pac, c, list(range(k, len(MIDIA['cenas'][c]['desenhos']), 8))) for c in C for k in range(8)]
    with mp.get_context('spawn').Pool(J) as p: S = [s for l in p.imap_unordered(um, T, 1) for s in l]
    ruim = [s[1:4] for s in S if s[4] is None]; S = sorted((s for s in S if s[4]), key=lambda s: -s[0]); V = {}
    for s in S: V.setdefault(s[3][4], s)
    L = list(V.values()); print('cacos', len(S), 'diferentes', len(L), 'erros', len(ruim), ruim[:3]); [print(c, sum(s[1] == c for s in L)) for c in C]; [print(round(s[0]), s[1], s[2], s[3][:4]) for s in L[:q]]
    if L: k = 6; o = Image.new('RGB', (k * 328, -(-len(L[:q]) // k) * 176), (20, 20, 24)); [o.paste(s[4], (j % k * 328, j // k * 176)) for j, s in enumerate(L[:q])]; o.save(sai, quality=92)
