"""O quadro como a página o mostra em tela larga, em 1×, para olhar o corte. Uso: lados_movimento_ve.py RAIZ SAIDA.png pasta:lado:desenho … (RAIZ = lados/, com 1x/ e estados.json)
Um retângulo por caso: a emenda no meio, 107 pontos de lateral e 150 de palco, 2×. `quadro` serve também à prova."""
import sys
import numpy as np
from PIL import Image, ImageDraw
from recorta import desenho, acerta
from lados_ver import NOME, estados
from lados_sobra import ATRAS
import lados_pecas
def poe(o, c, i, n, dx=107):
    e = lados_pecas.estende(c, i) if c == NOME[n] else None
    if e: im, x = Image.fromarray(e[0]), e[1]; y = e[2]
    else: im, x, y = desenho(c, i); im = Image.fromarray(acerta(np.array(im), x))
    if not e:
        a, z = (max(-x, 0) if 'e' in ATRAS.get(n, '') else 0), (min(640 - x, im.width) if 'd' in ATRAS.get(n, '') else im.width)
        if z <= a: return
        im = im.crop((a, 0, z, im.height)); x += a
    X = x + dx
    if X < o.width and X + im.width > 0 and y < 480 and y + im.height > 0: o.alpha_composite(im.crop((max(-X, 0), max(-y, 0), im.width, im.height)), (max(X, 0), max(y, 0)))
def estado(R, n, i):
    c = NOME[n]; E = [e for e in estados(R + '/estados.json', n) if [c, i] in e[2]]; return max(E, key=lambda e: e[0])[2] if E else None
def quadro(R, n, cam, base=None):
    o = Image.open(base or f'{R}/1x/{n}.png').convert('RGBA')
    for c, i in cam: poe(o, c, i, n)
    return o.convert('RGB')
if __name__ == '__main__':
    R, sai, *L = sys.argv[1:]; T = []
    for s in L:
        n, l, i = s.split(':'); i = int(i); cam = estado(R, n, i); nada = cam is None
        if nada: cam = max(estados(R + '/estados.json', n), key=lambda e: e[0])[2] + [[NOME[n], i]]
        o = quadro(R, n, cam); x0 = 0 if l == 'e' else 854 - 257; t = o.crop((x0, 0, x0 + 257, 480)).resize((385, 720), 3); d = ImageDraw.Draw(t); b = (107 if l == 'e' else 150) * 1.5
        for y in (0, 712): d.line((b, y, b, y + 8), fill='yellow', width=2)
        d.rectangle((0, 0, 210, 11), fill='black'); d.text((2, 0), f'{n} {l} {i}{" (sem estado)" if nada else ""}', fill='yellow'); T.append(t)
    k = min(5, len(T)); o = Image.new('RGB', (k * 391, -(-len(T) // k) * 726), (40, 40, 40))
    for j, t in enumerate(T): o.paste(t, (j % k * 391, j // k * 726))
    o.save(sai)
