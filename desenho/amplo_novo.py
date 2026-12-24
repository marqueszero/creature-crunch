"""Folhas de contato só com o que ainda não se viu: de cada desenho, os pedaços cujo ponto de 1996 (com a vizinhança 5×5, no mesmo lugar do palco) não apareceu em desenho anterior com o mesmo novo. 1996 à esquerda, novo à direita.
Uso: amplo_novo.py PACOTE CENA PASTA_SAIDA [--fator 6] [--larg 2000 --alto 2000] [--so i,j]"""
import sys, os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from recorta import MIDIA
from pacote4k import peca
from amplo_contato import abre
from amplo_folhas import unicos
from amplo_pacote import vizinhos
F = (214, 92, 180)                                           # rosa que nenhuma cena usa: olho vazado e furo saltam à vista

def chaves(o, x, y):
    p = np.pad(np.where(o[..., 3:] > 0, o, 0), ((2, 2), (2, 2), (0, 0))).astype(np.uint64); v = p[..., 0] | p[..., 1] << 8 | p[..., 2] << 16 | p[..., 3] << 24
    k = np.zeros(o.shape[:2], np.uint64); h, w = k.shape
    with np.errstate(over='ignore'):
        for dy in range(5):
            for dx in range(5): k = (k ^ v[dy:dy + h, dx:dx + w]) * np.uint64(0x9E3779B97F4A7C15); k ^= k >> np.uint64(29)
        Y, X = np.mgrid[y:y + h, x:x + w]; k = (k ^ ((Y + 2000) * 8192 + X + 2000).astype(np.uint64)) * np.uint64(0x9E3779B97F4A7C15)
    return k

def lados(c, i, z):
    """1996 e novo sobre a cor de fundo, o novo já reamostrado para 4,5× exatos do canto da peça."""
    o, x, y = peca(c, i); g, X, Y = z; h, w = o.shape[:2]; a = Image.new('RGBA', (w, h), F + (255,)); a.alpha_composite(Image.fromarray(o)); b = Image.new('RGBA', g.size, F + (255,)); b.alpha_composite(g)
    fx, fy = x * 4.5 - X, y * 4.5 - Y; b = b.convert('RGB').transform((w * 6, h * 6), Image.AFFINE, (.75, 0, fx, 0, .75, fy), Image.BICUBIC); return o, x, y, a.convert('RGB'), b

def le(a):
    """A parte cara de um desenho, para rodar em vários processos."""
    pac, c, i = a; z = abre(pac, c)(i)
    if z is None: return i, None
    o, x, y, A, B = lados(c, i, z); return i, (o, x, y, A, B, chaves(o, x, y).ravel(), np.asarray(B.resize(A.size, Image.BOX), np.int16).reshape(-1, 3))

if __name__ == '__main__':
    from multiprocessing import Pool
    pac, c, sai, *a = sys.argv[1:]; k = {a[j][2:]: a[j + 1] for j in range(0, len(a), 2)}; W, H, s0 = int(k.get('larg', 2000)), int(k.get('alto', 2000)), float(k.get('fator', 6)); os.makedirs(sai, exist_ok=True); [os.remove(f'{sai}/{f}') for f in os.listdir(sai) if f.endswith('.jpg')]
    so = set(map(int, k['so'].split(','))) if 'so' in k else None; visto = np.zeros(0, np.uint64); cor = np.zeros((0, 3), np.int16); P = []; tot = nov = 0
    for i, z in Pool(int(os.environ.get('CC_JUNTOS', 4))).imap(le, [(pac, c, i) for i in vizinhos(c, unicos(c))[1] if not so or i in so]):
        if z is None: continue
        o, x, y, A, B, K, N = z; vis = ndi.maximum_filter(o[..., 3], 3).ravel() > 8; j = np.searchsorted(visto, K); j[j >= len(visto)] = 0
        ja = (visto[j] == K) & (np.abs(cor[j] - N).max(-1) < 40) if len(visto) else np.zeros(len(K), bool); m = (vis & ~ja).reshape(o.shape[:2]); tot += vis.sum(); nov += m.sum()
        if m.any():
            u, q = np.unique(K[~ja], return_index=True); t = np.searchsorted(visto, u); n = np.ones(len(u), bool) if not len(visto) else visto[np.minimum(t, len(visto) - 1)] != u; u, q = u[n], q[n]; t = np.searchsorted(visto, u); visto = np.insert(visto, t, u); cor = np.insert(cor, t, N[~ja][q], 0)
            m = ndi.binary_opening(m, np.ones((2, 2)))          # ponto solto de ruído do disco não vale uma olhada
            g = ndi.binary_dilation(m, iterations=7); L, n = ndi.label(g); C = [[s[1].start, s[0].start, s[1].stop, s[0].stop] for s in ndi.find_objects(L)]
            junto = True
            while junto:                                      # caixas que se tocam viram uma
                junto = False
                for p in range(len(C)):
                    for r in range(p + 1, len(C)):
                        if C[p][0] < C[r][2] and C[r][0] < C[p][2] and C[p][1] < C[r][3] and C[r][1] < C[p][3]: r = C.pop(r); C[p] = [min(C[p][0], r[0]), min(C[p][1], r[1]), max(C[p][2], r[2]), max(C[p][3], r[3])]; junto = True; break
                    if junto: break
            for b in C:
                w, h = b[2] - b[0], b[3] - b[1]; mx = max(w, h); s = s0 * (1.33 if mx < 45 else 1 if mx < 80 else .8 if mx < 140 else .6 if mx < 220 else .45); s = min(s, (W - 4) / 2 / w, (H - 14) / h); t = (round(w * s), round(h * s)); q = Image.new('RGB', (t[0] * 2 + 3, t[1]), (0, 0, 0)); q.paste(A.crop(b).resize(t, 0), (0, 0)); q.paste(B.crop([v * 6 for v in b]).resize(t, 3), (t[0] + 3, 0)); P.append((i, b, q))
    n = 0; nova = lambda: Image.new('RGB', (W, H), (20, 20, 24)); o = nova(); d = ImageDraw.Draw(o); P = [(*t[:2], t[2]) for t in sorted(P, key=lambda t: -(t[2].height // 25))]; x = y = h = 0; falta = P
    while falta:                                              # prateleiras de colunas: embaixo de cada peça, as que couberem na sobra
        h = falta[0][2].height + 12; L = []; x = 0
        for t in list(falta):
            if t not in falta or x + t[2].width > W or t[2].height + 12 > h: continue
            falta.remove(t); L.append((x, 0, t)); w = t[2].width; yy = t[2].height + 15
            for v in list(falta):
                if v[2].width <= w and yy + v[2].height + 12 <= h: falta.remove(v); L.append((x, yy, v)); yy += v[2].height + 15
            x += w + 8
            if x > W - 60: break
        if y + h > H: o.crop((0, 0, W, y)).save(f'{sai}/{n:02d}.jpg', quality=90); n += 1; o = nova(); d = ImageDraw.Draw(o); y = 0
        for x, yy, (i, b, q) in L: o.paste(q, (x, y + yy + 12)); d.text((x + 2, y + yy), f'{i} ({b[0]},{b[1]})', fill=(255, 255, 0))
        y += h + 3
    o.crop((0, 0, W, max(y, 1))).save(f'{sai}/{n:02d}.jpg', quality=90); print(c, n + 1, 'folhas; pontos', tot, 'novos', nov)
