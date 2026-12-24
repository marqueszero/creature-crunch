"""As duas beiras da sala larga em 1× bem de perto, com os objetos. Uso: lados_perto.py estados.json PASTA_1X SAIDA.png pasta[:desenho,desenho] …   (3 vezes, de -107 a 45 e de 595 a 747)"""
import sys, json
from PIL import Image
from multiprocessing import Pool
from lados_ver import NOME, estados
from lados_monta import quadro
def um(a):
    s, E, p = a; n, _, m = s.partition(':'); m = [int(v) for v in m.split(',') if v]; E = sorted(E, key=lambda e: -e[0]); cam = E[0][2]
    if m: cam = next((e[2] for e in E if all([NOME[n], q] in e[2] for q in m)), [*cam, *[[NOME[n], q] for q in m]])
    q = quadro(n, f'{p}/{n}.png', cam); o = Image.new('RGB', (152 * 6 + 8, 1440)); o.paste(q.crop((0, 0, 152, 480)).resize((456, 1440), 0), (0, 0)); o.paste(q.crop((702, 0, 854, 480)).resize((456, 1440), 0), (464, 0)); return o
if __name__ == '__main__':
    est, p, sai, *L = sys.argv[1:]
    with Pool(4) as k: R = k.map(um, [(s, estados(est, s.split(':')[0]), p) for s in L], 1)
    o = Image.new('RGB', (928 * len(R), 1440)); [o.paste(r, (928 * i, 0)) for i, r in enumerate(R)]; o.save(sai)
