"""Régua para riscar rosto: 1996 | com a mão de agora, os dois com a grade em pontos do desenho; vários por folha. Lê o que o amplo_bancada.py guardou.
Uso: amplo_riscos.py BANCADA SAIDA.png FATOR "Cena|desenho|caixa" …   caixa = x0,y0,x1,y1; «r12» = 12 pontos em volta dos olhos do Wesley; «-» = o desenho todo"""
import sys, os
sys.path.insert(0, os.getcwd())
import numpy as np
from PIL import Image, ImageDraw
from amplo_bancada import abre, sobre, F, M, E
import amplo_mao
p, sai, s, *L = sys.argv[1:]; s = float(s); T = []
def caixa(o, R):
    r, g, b, a = (o[..., k].astype(int) for k in range(4)); pele = (a > 200) & (r > 240) & (abs(g - 184) < 12) & (b < 30); m = (a > 200) & (r > 170) & (g > 185) & (b > 100) & (b < 225) & (g - b > 20)
    e = (a > 200) & (g > 60) & (abs(r - g) < 20) & (g - b > 4) & (g - b < 90)
    for m in (m, e):
        q = np.array([v for v in np.argwhere(m) if pele[max(v[0] - 6, 0):v[0] + 7, max(v[1] - 6, 0):v[1] + 7].mean() > .25])
        if len(q) > 1: break
    if len(q) < 2: return 0, 0, 30, 30
    cy, cx = np.median(q, 0).astype(int) - M; return cx - R, cy + 3 - R, cx + R, cy + 3 + R
for t in L:
    c, i, b = t.split('|'); i = int(i); o, u = abre(p, c, i); h, w = o.shape[0] - 2 * M, o.shape[1] - 2 * M; cx = caixa(o, int(b[1:])) if b[0] == 'r' else (0, 0, w, h) if b == '-' else tuple(int(v) for v in b.split(','))
    x0, y0, x1, y1 = cx = (max(cx[0], -M), max(cx[1], -M), min(cx[2], w + M), min(cx[3], h + M))
    a = Image.new('RGBA', (x1 - x0, y1 - y0), F + (255,)); a.alpha_composite(Image.fromarray(o).crop((x0 + M, y0 + M, x1 + M, y1 + M))); a = a.convert('RGB').resize((round((x1 - x0) * s), round((y1 - y0) * s)), 0); P = [a, sobre(amplo_mao.retoca(c, i, u.copy(), o), s, cx)]
    for q in P:
        d = ImageDraw.Draw(q)
        for x in range(x0, x1):
            X = (x - x0) * s
            if x % 5 == 0: d.line([(X, 0), (X, q.height)], (0, 60, 255) if x % 10 == 0 else (90, 130, 200)); d.text((X + 2, 0), str(x), (255, 0, 0))
            else: d.line([(X, 0), (X, 5)], (255, 255, 255))
        for y in range(y0, y1):
            Y = (y - y0) * s
            if y % 5 == 0: d.line([(0, Y), (q.width, Y)], (0, 60, 255) if y % 10 == 0 else (90, 130, 200)); d.text((2, Y + 1), str(y), (255, 0, 0))
            else: d.line([(0, Y), (5, Y)], (255, 255, 255))
    r = Image.new('RGB', (sum(q.width + 3 for q in P), P[0].height + 13)); ImageDraw.Draw(r).text((2, 0), f'{c} {i}', (255, 255, 0)); x = 0
    for q in P: r.paste(q, (x, 13)); x += q.width + 3
    T.append(r)
W = 1960; x = y = h = 0; pos = []
for z in T:
    if x and x + z.width > W: x = 0; y += h + 3; h = 0
    pos.append((x, y)); x += z.width + 6; h = max(h, z.height)
o = Image.new('RGB', (W, y + h), (20, 20, 24)); [o.paste(z, q) for z, q in zip(T, pos)]; o.save(sai); print(o.size)
