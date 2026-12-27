"""Inspect edge drawings in sequence with a ruler. Use e for left or d for right.
  lados_fita.py OUTPUT.png folder e|d zoom width y0 y1 i i i…"""
import sys
from PIL import Image, ImageDraw
from recorta import desenho
from lados_ver import NOME
sai, n, lado, z, w, y0, y1, *I = sys.argv[1:]; z, w, y0, y1 = map(int, (z, w, y0, y1)); I = [int(i) for i in I]; h = y1 - y0; W = max(1, 1960 // (w * z + 24)); o = Image.new('RGB', (min(len(I), W) * (w * z + 24), -(-len(I) // W) * (h * z + 14)), (60, 60, 60)); d = ImageDraw.Draw(o); x0 = 0 if lado == 'e' else 640 - w
for k, i in enumerate(I):
    f = Image.new('RGBA', (w, h), (120, 160, 200, 255)); im, x, y = desenho(NOME[n], i); X, Y = x - x0, y - y0
    if X < w and Y < h and X + im.width > 0 and Y + im.height > 0: f.alpha_composite(im.crop((max(-X, 0), max(-Y, 0), im.width, im.height)), (max(X, 0), max(Y, 0)))
    px, py = k % W * (w * z + 24) + 22, k // W * (h * z + 14) + 12; o.paste(f.convert('RGB').resize((w * z, h * z), 0), (px, py)); d.text((px, py - 12), f'{i} x{x} y{y} {im.width}x{im.height}', fill='yellow')
    for t in range(-(-y0 // 10) * 10, y1, 10): d.line((px - 5, py + (t - y0) * z, px - 1, py + (t - y0) * z), fill='white'); t % 20 or d.text((px - 22, py + (t - y0) * z - 5), str(t), fill='white')
    for t in range(0, w, 10): d.line((px + t * z, py, px + t * z, py + (4 if t % 50 else 9)), fill='white')
o.save(sai)
