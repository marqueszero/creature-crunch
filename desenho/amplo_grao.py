"""Granulado: pontinho que o desenho novo tem onde 1996 é cor chapada (some e volta de um quadro para o outro). Lista e folha 1996 | novo, do pior para o melhor, no lugar mais cheio de cada desenho.
Uso: [CC_JUNTOS=4] amplo_grao.py PACOTE SAIDA.jpg [quantos=60] CENA [CENA…]     `chapado()` do amplo_mao.py conserta"""
import sys, os, multiprocessing as mp
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from amplo_contato import abre
from pacote4k import peca
from recorta import MIDIA
K = 4.5; F = (214, 90, 178); LIM = 14

def pre(z): z = z.astype(np.float32); z[..., :3] *= z[..., 3:] / 255; return z

def um(t):
    pac, c, L = t; a = abre(pac, c); S = []
    for i in L:
        try: o, x, y = peca(c, i); r = a(i)
        except Exception as e: S.append((-1, c, i, repr(e)[:80], None)); continue
        if r is None: continue
        g, X, Y = r; o, g = np.asarray(o), np.asarray(g); h, w = o.shape[:2]; O = pre(o)
        if min(h, w) < 12 or h * w > 250000: continue                      # fundo de tela inteira é textura, tem conferência própria
        d = (ndi.maximum_filter(O, (3, 3, 1)) - ndi.minimum_filter(O, (3, 3, 1))).max(-1); m = (d < LIM) & (ndi.minimum_filter(o[..., 3], 3) > 250)
        if m.sum() < 60: continue
        iy = ((np.arange(g.shape[0]) + .5 + Y) / K - y).astype(int); ix = ((np.arange(g.shape[1]) + .5 + X) / K - x).astype(int); vy = (iy >= 0) & (iy < h); vx = (ix >= 0) & (ix < w); iy, ix = iy.clip(0, h - 1), ix.clip(0, w - 1)
        D, (ay, ax) = ndi.distance_transform_edt(~m, return_indices=True); s = np.stack([ndi.uniform_filter(O[..., k], 3) for k in range(3)], -1)[ay, ax]; G = pre(g)[..., :3]; p = (D <= 4)[iy][:, ix] & vy[:, None] & vx & (g[..., 3] > 250)
        e = np.abs(G - s[iy][:, ix]).max(-1); L, n = ndi.label((e > 12) | ~p, np.ones((3, 3))); t = np.bincount(L.ravel()); t[0] = 0; b = (t[L] > 1) & (t[L] < 60) & p; n = int(b.sum())      # pontinho solto, longe de traço
        if n < 40: continue
        z = ndi.uniform_filter(b[::3, ::3].astype(np.float32), 27); cy, cx = np.unravel_index(z.argmax(), z.shape); pico = float(z.max()); cy, cx = (cy * 3 + Y) / K - y, (cx * 3 + X) / K - x; R = 16; B = (cx - R, cy - R, cx + R, cy + R)
        q = Image.new('RGB', (324, 172)); v = Image.new('RGBA', (w, h), F + (255,)); v.alpha_composite(Image.fromarray(o)); q.paste(v.convert('RGB').transform((160, 160), Image.EXTENT, B, 0), (0, 12))
        v = Image.new('RGBA', (g.shape[1], g.shape[0]), F + (255,)); v.alpha_composite(Image.fromarray(g)); q.paste(v.convert('RGB').transform((160, 160), Image.EXTENT, tuple((t + (x, y)[k % 2]) * K - (X, Y)[k % 2] for k, t in enumerate(B)), 2), (164, 12))
        ImageDraw.Draw(q).text((2, 0), f"{MIDIA['cenas'][c]['pasta'][:16]} {i} ({cx:.0f},{cy:.0f}) {pico:.2f} {n}", fill=(255, 255, 0)); S.append((pico, c, i, (n, round(cx), round(cy)), q))
    return S

if __name__ == '__main__':
    pac, sai, *C = sys.argv[1:]; q = int(C.pop(0)) if C[0].isdigit() else 60; J = int(os.environ.get('CC_JUNTOS', 4)); T = [(pac, c, list(range(k, len(MIDIA['cenas'][c]['desenhos']), 8))) for c in C for k in range(8)]
    with mp.get_context('spawn').Pool(J) as p: S = [s for l in p.imap_unordered(um, T, 1) for s in l]
    ruim = [s[1:4] for s in S if s[0] < 0]; S = sorted((s for s in S if s[0] >= 0), key=lambda s: -s[0]); print('com grão', len(S), 'erros', len(ruim), ruim[:3]); [print(f'{s[0]:.2f}', s[1], s[2], *s[3]) for s in S[:q]]
    if S: k = 6; o = Image.new('RGB', (k * 328, -(-len(S[:q]) // k) * 176), (20, 20, 24)); [o.paste(s[4], (j % k * 328, j // k * 176)) for j, s in enumerate(S[:q])]; o.save(sai, quality=92)
