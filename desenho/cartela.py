"""A cartela de bocas do animador, tirada da arte já ampliada: as bocas que 1996 desenhou grandes, para amplo_carta.py encolher no lugar das pequenas.
Uso: ./py.sh cartela.py PACOTE   → tracos/carta/<pasta>-<desenho>.png     PACOTE = saída do amplo_pacote.py, com Lab Closet, Bedroom 2 Closeup e Game Room prontos."""
import os, sys
from PIL import Image, ImageChops, ImageDraw
from recorta import MIDIA
from amplo_contato import abre
import amplo_carta
CARTAS = {'Lab Closet': [332, *range(550, 556), *range(557, 562), *range(592, 597), *range(616, 623)], 'Bedroom 2 Closeup': [27, 28, 29], 'Game Room': [*range(932, 944)]}
# Só a boca de uma cabeça inteira: o contorno do recorte, em pontos do desenho. Sai com «b» no fim do nome.
RECORTES = {('Lab Closet', 597): [(39, 92), (46, 84), (52, 79), (62, 77.8), (67, 79.5), (75, 79.5), (75, 98), (60, 103), (47, 103), (43, 98.5)],
            ('Lab Closet', 598): [(37, 93), (44, 84), (52, 79), (60, 77.8), (66, 78.5), (74, 78.5), (74, 98), (60, 104), (46, 104), (40.5, 98.5)]}

def folha(um, c, i):
    """O desenho com 2 pontos de folga em volta, 4,5 px por ponto."""
    im, X, Y = um(i); w, h, x, y = MIDIA['cenas'][c]['desenhos'][i][3:7]
    o = Image.new('RGBA', (round((w + 4) * 4.5), round((h + 4) * 4.5))); o.paste(im, (round(X - (x - 2) * 4.5), round(Y - (y - 2) * 4.5))); return o

if __name__ == '__main__':
    pac = sys.argv[1]; os.makedirs(amplo_carta.PASTA, exist_ok=True); n = 0
    for c, L in CARTAS.items():
        um = abre(pac, c); p = MIDIA['cenas'][c]['pasta']
        for i in L: folha(um, c, i).save(f'{amplo_carta.PASTA}/{p}-{i}.png', optimize=True); n += 1
    for (c, i), Q in RECORTES.items():
        o = folha(abre(pac, c), c, i); m = Image.new('L', o.size); ImageDraw.Draw(m).polygon([((a + 2) * 4.5, (b + 2) * 4.5) for a, b in Q], 255); o.putalpha(ImageChops.multiply(o.getchannel('A'), m))
        a, b = int(min(q[0] for q in Q)) - 2, int(min(q[1] for q in Q)) - 2; e, f = int(max(q[0] for q in Q)) + 3, int(max(q[1] for q in Q)) + 3
        o.crop((round((a + 2) * 4.5) - 9, round((b + 2) * 4.5) - 9, round((e + 2) * 4.5) + 9, round((f + 2) * 4.5) + 9)).save(f"{amplo_carta.PASTA}/{MIDIA['cenas'][c]['pasta']}-{i}b.png", optimize=True); n += 1
    print(n, 'cartas em', amplo_carta.PASTA)
