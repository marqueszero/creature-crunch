"""Folha bruta do ampliador ao lado da de 1996. Uso: amplo_olha.py SAIDA.png x0,y0,x1,y1 FATOR FOLHA_1X.png AMPLIADA.png …  (várias ampliadas empilham embaixo)"""
import sys
from PIL import Image
sai, cx, f, um, *A = sys.argv[1:]; b = list(map(int, cx.split(','))); f = int(f); t = ((b[2] - b[0]) * f, (b[3] - b[1]) * f)
L = [Image.open(um).convert('RGB').crop(b).resize(t, 0)] + [Image.open(a).convert('RGB').crop([v * 4 for v in b]).resize(t, 3) for a in A]
o = Image.new('RGB', (t[0], (t[1] + 6) * len(L)))
for k, i in enumerate(L): o.paste(i, (0, k * (t[1] + 6)))
o.save(sai); print(o.size)
