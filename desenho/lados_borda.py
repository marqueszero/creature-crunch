"""Inspect both edges up close with rulers, showing the background alone and with objects.
  lados_borda.py estados.json OUTPUT folder …"""
import sys, json, os
from PIL import Image, ImageDraw
from multiprocessing import Pool
from lados_ver import NOME, fundo, monta
Z, N = 3, 160
def um(a):
    n, E, sai = a; c = NOME[n]; f = fundo(c).convert('RGB'); m = monta(c, max(E, key=lambda e: e[0])[2]) if E else f
    o = Image.new('RGB', (4 * (N * Z + 26), 480 * Z), (30, 30, 30)); d = ImageDraw.Draw(o)
    for k, (im, x0) in enumerate(((f, 0), (m, 0), (f, 640 - N), (m, 640 - N))):
        X = k * (N * Z + 26) + 24; o.paste(im.crop((x0, 0, x0 + N, 480)).resize((N * Z, 480 * Z), 0), (X, 0))
        for y in range(0, 480, 10): d.line((X - (8 if y % 50 else 16), y * Z, X - 1, y * Z), fill='yellow'); (y % 20 == 0) and d.text((X - 24, y * Z + 1), str(y), fill='white')
        for x in range(0, N, 20): d.line((X + x * Z, 0, X + x * Z, 6), fill='yellow'); d.text((X + x * Z + 2, 4), str(x0 + x), fill='magenta')
    o.save(f'{sai}/b-{n}.png')
if __name__ == '__main__':
    est, sai, *L = sys.argv[1:]; E = json.load(open(est))
    with Pool(4) as p: p.map(um, [(n, E.get(NOME[n], []), sai) for n in L], 1)
