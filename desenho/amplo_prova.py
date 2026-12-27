"""Compare 1996, packaged art and current code for selected drawings without rebuilding the scene. Separate
drawing arguments with spaces.
  amplo_prova.py SHEETS UPSCALED PACKAGE SCENE OUTPUT.png i[:x0,y0,x1,y1] … [ZOOM=8]"""
import sys, os
import numpy as np
from PIL import Image, ImageDraw
from pacote4k import peca
from amplo_novo import lados, F
from amplo_contato import abre
from amplo_folhas import M
import amplo_pacote, amplo_assina, amplo_mao, desenha

def novo(c, i, o, K, cor):
    im = o[M:-M, M:-M]; ch = desenha.chapado(im); u = amplo_assina.assina(o, K, cor, ch < .16 and (im[..., 3] > 250).sum() > 5000, desenha.paleta_cena(c)); u = amplo_mao.retoca(c, i, u, o)
    return Image.fromarray(amplo_assina.leva(u, im.shape[0], im.shape[1], M, 6))

if __name__ == '__main__':
    fol, amp, pac, c, sai, *L = sys.argv[1:]; fat = float(os.environ.get('FATOR', 8)); C = {}
    for t in L: i, _, b = t.partition(':'); C.setdefault(int(i), []).append([int(v) for v in b.split(',')] if b else None)
    um = abre(pac, c); q = {i: 1 for i in C}; P = []
    pede = {i: {} for i in range(9999)}
    for _, i, o, K, cor, *_ in amplo_pacote.tarefas(c, fol, amp, pede, set(C)):
        _, x, y, A, B = lados(c, i, um(i)); n = novo(c, i, o, K, cor); N = Image.new('RGBA', n.size, F + (255,)); N.alpha_composite(n)
        for b in C[i]:
            b = b or [0, 0, *A.size]; t = (round((b[2] - b[0]) * fat), round((b[3] - b[1]) * fat)); z = Image.new('RGB', (t[0] * 3 + 8, t[1] + 12)); z.paste(A.crop(b).resize(t, 0), (0, 12)); z.paste(B.crop([v * 6 for v in b]).resize(t, 3), (t[0] + 4, 12)); z.paste(N.convert('RGB').crop([v * 6 for v in b]).resize(t, 3), (2 * t[0] + 8, 12)); ImageDraw.Draw(z).text((2, 0), str(i), fill=(255, 255, 0)); P.append(z)
    W = 2000; x = y = h = 0; pos = []
    for z in P:
        if x + z.width > W and x: x = 0; y += h + 4; h = 0
        pos.append((x, y)); x += z.width + 8; h = max(h, z.height)
    o = Image.new('RGB', (W, y + h), (20, 20, 24)); [o.paste(z, p) for z, p in zip(P, pos)]; o.save(sai); print(o.size)
