"""Cenário novo contra o de 1996: a sala inteira e um corte de perto (o lugar que mais mudou, ou o x,y dado). Uso: folha_fundos.py PASTA_DOS_FUNDOS SAIDA.jpg cena[:x,y] …"""
import sys, json
from PIL import Image
from recorta import RAIZ
import folha
if __name__ == '__main__':
    P, s, *L = sys.argv[1:]; J = json.load(open(P + '/fundos.json')); it = []
    for c in L:
        n, _, z = c.partition(':'); o = Image.open(f'{RAIZ}/cenas/{n}/fundo.webp').convert('RGB'); k = Image.open(f'{P}/{n}/fundo-g.webp').convert('RGB')
        x, y = map(int, z.split(',')) if z else (J[n]['trocou'] or [(320, 240)])[0]; x0, y0 = min(max(x - 64, 0), 512), min(max(y - 48, 0), 384)
        q = Image.new('RGB', (4 * 470, 352)); b = (x0, y0, x0 + 128, y0 + 96)
        for i, im in enumerate((o.resize((466, 350), 3), k.resize((466, 350), 3), o.crop(b).resize((466, 350), 0), k.crop([int(v * 4.5) for v in b]).resize((466, 350), 3))): q.paste(im, (i * 470, 0))
        it.append((q, f'{n} em {x},{y}  erro {J[n]["erro"]}  trocou {J[n]["trocou"][:4]}'))
    folha.monta(it, s, W=1890)
