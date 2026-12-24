"""O que a borda ainda corta à vista: desenho que encosta em 0 ou 640, sem peça continuada e sem nada pintado na frente. Uso: lados_sobra.py estados.json [MONTAGEM.png]"""
import sys, json
import numpy as np
from PIL import Image, ImageDraw
from recorta import desenho, MIDIA
from lados_ver import NOME
import lados_pecas
ATRAS = {'foyer': 'ed', 'hall-1': 'e', 'hall-2': 'e', 'bedroom': 'e', 'lab-closet': 'ed', 'hall-closet': 'ed', 'bedroom-1-closet': 'ed', 'bedroom-2-closet': 'ed', 'bedroom-2': 'd', 'ante-room': 'd', 'dining-room': 'e', 'kitchen': 'd', 'library': 'd', 'intro-front-door': 'e', 'intro-sc-a': 'd', 'intro-sc-c': 'e', 'outro-sc-24': 'ed'}
if __name__ == '__main__':
    import lados_cenas
    E = json.load(open(sys.argv[1])); R = []
    for n, c in NOME.items():
        if n == 'lab' or n in lados_cenas.SEM or c not in E: continue
        tot = sum(e[0] for e in E[c]); q = {}
        for e in E[c]:
            for a, i in e[2]:
                if a == c: q[i] = q.get(i, 0) + e[0]
        for i, k in sorted(q.items()):
            if i in lados_pecas.QUEM.get(c, {}): continue
            im, x, y = desenho(c, i); a = np.asarray(im)[..., 3] > 128
            for l, col, toca in (('e', max(-x, 0), x <= 0), ('d', min(639 - x, a.shape[1] - 1), x + a.shape[1] >= 640)):
                m = int(a[:, col].sum()) if toca and 0 <= col < a.shape[1] else 0
                if m >= 4 and l not in ATRAS.get(n, ''): R.append((n, i, l, m, k)); print(f'{n} #{i} {l} {m} px, {k} de {tot} quadros ({100 * k / tot:.2f}%)')
    if len(sys.argv) > 2:
        J = {}
        for r in R:
            z = J.get((r[0], r[2])); J[(r[0], r[2])] = r if not z or r[3] > z[3] else z
        o = Image.new('RGB', (7 * 280, 260 * -(-len(J) // 7)), (90, 130, 180))
        for k, ((n, l), r) in enumerate(J.items()):
            im, x, y = desenho(NOME[n], r[1]); t = Image.new('RGBA', (640, 480), (122, 160, 202, 255)); t.alpha_composite(im.crop((max(-x, 0), max(-y, 0), im.width, im.height)), (max(x, 0), max(y, 0))); t = t.crop(((0, 0, 540, 480) if l == 'e' else (100, 0, 640, 480))).resize((270, 240)); X, Y = k % 7 * 280, k // 7 * 260; o.paste(t.convert('RGB'), (X, Y + 14)); ImageDraw.Draw(o).text((X + 2, Y + 1), f'{n} #{r[1]} {l} {r[3]}px', fill='white')
        o.save(sys.argv[2])
