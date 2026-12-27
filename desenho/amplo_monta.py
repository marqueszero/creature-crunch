"""Assemble the full lab from the finished package using the layers in lab-quadro.json.
  amplo_monta.py PACKAGE WIDE_BACKGROUND.webp OUTPUT.png"""
import sys, os, json
from PIL import Image
from amplo_contato import abre
if __name__ == '__main__':
    pac, fundo, sai = sys.argv[1:4]; o = Image.open(fundo).convert('RGBA'); q = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lab-quadro.json'))); A = {}
    for c, i in q['camadas']:
        z = A.setdefault(c, abre(pac, c))(i)
        if z: g, X, Y = z; X += 480; o.alpha_composite(g.crop((max(-X, 0), max(-Y, 0), g.width, g.height)), (max(X, 0), max(Y, 0)))
    o.convert('RGB').save(sai, compress_level=3); print(o.size)
