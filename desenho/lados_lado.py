"""1996 ao lado do novo nas duas beiras. Uso: lados_lado.py RAIZ PASTA_PROVAS SAIDA.png pasta   (em cima 1× esticado como nasceu, embaixo o novo; esquerda e direita da cena)"""
import sys, json
from PIL import Image
from lados_ver import NOME, estados
from lados_monta import quadro
R, P, sai, n = sys.argv[1:]; E = estados(f'{R}/estados.json', n); cam = max(E, key=lambda e: e[0])[2]
v = quadro(n, f'{R}/1x/{n}.png', cam).resize((3843, 2160), 0); g = Image.open(f'{P}/largo-{n}.png'); o = Image.new('RGB', (4 * 950 + 24, 2160))
for k, (im, x) in enumerate(((v, 0), (g, 0), (g, 2890), (v, 2890))): o.paste(im.crop((x, 0, x + 950, 2160)), (k * 958, 0))
o.resize((o.width * 1440 // 2160, 1440), 1).save(sai)
