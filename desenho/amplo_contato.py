"""Folhas de contato: 1996 e o novo lado a lado, lidos do pacote pronto. Uso: amplo_contato.py PACOTE CENA PASTA_SAIDA [--so i,j,…] [--fator 6] [--fundo r,g,b] [--larg 2000 --alto 1700]"""
import sys, os, io, json
import numpy as np
from PIL import Image, ImageDraw
from recorta import MIDIA
from pacote4k import peca
from amplo_folhas import unicos

def abre(pac, c):
    d = f"{pac}/{MIDIA['cenas'][c]['pasta']}"; A = json.load(open(d + '/arte.json'))['g']; f = open(d + '/g.bin', 'rb')
    def um(i):
        if A[i] is None: return None
        n, b, X, Y, _, _ = A[i]; f.seek(n); return Image.open(io.BytesIO(f.read(b))).convert('RGBA'), X, Y
    return um

def par(c, i, novo, s, F):
    o, x, y = peca(c, i); h, w = o.shape[:2]; g, X, Y = novo; t = (max(1, round(w * s)), max(1, round(h * s))); q = Image.new('RGBA', (t[0] * 2 + 4, t[1]), F + (255,)); q.alpha_composite(Image.fromarray(o).resize(t, 0))
    b = Image.new('RGBA', g.size, F + (255,)); b.alpha_composite(g); fx, fy = x * 4.5 - X, y * 4.5 - Y; q.paste(b.resize(t, 1 if s < 4.5 else 3, box=(fx, fy, min(fx + w * 4.5, g.width), min(fy + h * 4.5, g.height))), (t[0] + 4, 0)); return q.convert('RGB')

if __name__ == '__main__':
    pac, c, sai, *a = sys.argv[1:]; k = {a[j][2:]: a[j + 1] for j in range(0, len(a), 2)}; W, H, s0 = int(k.get('larg', 2000)), int(k.get('alto', 1700)), float(k.get('fator', 6)); F = tuple(map(int, k.get('fundo', '127,158,190').split(',')))
    um = abre(pac, c); L = [int(i) for i in k['so'].split(',')] if 'so' in k else sorted(set(unicos(c).values())); os.makedirs(sai, exist_ok=True); D = MIDIA['cenas'][c]['desenhos']; P = []
    for i in L:
        z = um(i)
        if z is None: continue
        o = peca(c, i)[0]; h0, w0 = o.shape[:2]; m = max(w0, h0); s = s0 * (1.5 if m < 45 else 1 if m < 90 else .75 if m < 200 else .6); s = min(s, (W - 4) / 2 / w0, (H - 14) / h0); P.append((round(h0 * s), i, z, s))
    P.sort(key=lambda t: (-(t[0] // 24), t[1])); n = 0; x = y = h = 0; nova = lambda: Image.new('RGB', (W, H), (20, 20, 24)); o = nova(); d = ImageDraw.Draw(o); quem = []
    for _, i, z, s in P:
        q = par(c, i, z, s, F)
        if x + q.width > W: x = 0; y += h + 4; h = 0
        if y + q.height + 12 > H: o.crop((0, 0, W, min(H, y + h))).save(f'{sai}/{n:02d}.jpg', quality=90); n += 1; o = nova(); d = ImageDraw.Draw(o); x = y = h = 0
        o.paste(q, (x, y + 12)); d.text((x + 2, y), str(i), fill=(255, 255, 0)); x += q.width + 8; h = max(h, q.height + 12)
    o.crop((0, 0, W, y + h)).save(f'{sai}/{n:02d}.jpg', quality=90); print(n + 1, 'folhas', len(P), 'desenhos')
