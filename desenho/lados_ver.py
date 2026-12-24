"""Quem encosta na borda, cena por cena, visto no lugar. Uma folha por cena: a sala com o que está sempre nela e, abaixo, a borda em cada animação cortada.
Uso: lados_ver.py estados.json SAIDA [pasta …]   → SAIDA/<pasta>.jpg e SAIDA/<pasta>.txt"""
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw
from multiprocessing import Pool
from recorta import MIDIA, RAIZ, desenho
C = MIDIA['cenas']; NOME = {c['pasta']: n for n, c in C.items()}

def estados(est, n):
    """Os estados de uma cena, do mais visto ao menos. Guarda um arquivo por cena ao lado do estados.json, que tem 48 MB."""
    p = os.path.join(os.path.splitext(est)[0], n + '.json')
    if os.path.exists(p) and os.path.getmtime(p) >= os.path.getmtime(est): return json.load(open(p))[NOME[n]]
    E = sorted(json.load(open(est)).get(NOME[n], []), key=lambda e: -e[0]); os.makedirs(os.path.dirname(p), exist_ok=True); json.dump({NOME[n]: E}, open(p, 'w')); return E
def fundo(c):
    f = C[c]['fundo']; return Image.open(f"{RAIZ}/cenas/{C[c]['pasta']}/{f}").convert('RGBA') if f else Image.new('RGBA', (640, 480), (0, 0, 0, 255))
def poe(o, c, i, dx=0):
    im, x, y = desenho(c, i); x += dx
    if x < o.width and y < o.height and x + im.width > 0 and y + im.height > 0: o.alpha_composite(im.crop((max(-x, 0), max(-y, 0), im.width, im.height)), (max(x, 0), max(y, 0)))
def monta(c, cam):
    o = fundo(c)
    for a, i in cam: poe(o, a, i)
    return o.convert('RGB')
def cortes(c, i):
    """(pontos opacos na coluna 0, na coluna 639)"""
    x, w = C[c]['desenhos'][i][5], C[c]['desenhos'][i][3]
    if x > 0 and x + w < 640: return 0, 0
    a = np.asarray(desenho(c, i)[0])[..., 3] > 60
    return int(a[:, -x].sum()) if x <= 0 < x + w else 0, int(a[:, 639 - x].sum()) if x <= 639 < x + w else 0

def um(a):
    n, E, sai = a; c = NOME[n]; total = sum(e[0] for e in E); L = []; t = []
    quando = {}                                             # desenho → quantos quadros e o estado mais comum em que aparece
    for q, p, cam in E:
        for d in {tuple(x) for x in cam}:
            z = quando.setdefault(d, [0, 0, None]); z[0] += q
            if q > z[1]: z[1] = q; z[2] = cam
    for arq, secs in C[c]['videos'].items():
        for s, v in enumerate(secs):
            for fx in v['faixas']:
                ds = [d for d, _ in fx if d >= 0]; k = [(d, *cortes(c, d)) for d in dict.fromkeys(ds)]; k = [z for z in k if max(z[1:]) > 2]
                if not k: continue
                for lado in (1, 2):
                    z = [w for w in k if w[lado] > 2]
                    if not z: continue
                    vis = [w for w in z if (c, w[0]) in quando]; pior = max(vis or z, key=lambda w: w[lado]); u = quando.get((c, pior[0]), [0, 0, None]); g = C[c]['desenhos'][pior[0]]
                    t.append(f"{'esq' if lado == 1 else 'dir'} {arq}#{s} cortados {len(z)}/{len(set(ds))} (visto {len(vis)}) pior {pior[0]} {pior[lado]}px x{g[5]} y{g[6]} {g[3]}x{g[4]}  presente {100 * sum(quando.get((c, w[0]), [0])[0] for w in z) / max(total, 1):.1f}%  {[w[0] for w in z][:14]}")
                    L.append((lado, arq, s, pior[0], u[2]))
    comum = max(E, key=lambda e: e[0])[2] if E else []
    fixos = [d for d, z in quando.items() if z[0] > .9 * total]; t.insert(0, f"{c}: {total} quadros; fixos {[(x[1] if x[0] == c else x, C[x[0]]['desenhos'][x[1]][5:7] + C[x[0]]['desenhos'][x[1]][3:5]) for x in fixos]}; comum {comum}")
    W, w, h = 1900, 230, 480; cols = W // (w + 6); lin = -(-len(L) // cols); o = Image.new('RGB', (W, 500 + lin * (h + 22)), (40, 40, 40)); d = ImageDraw.Draw(o)
    o.paste(fundo(c).convert('RGB'), (0, 0)); o.paste(monta(c, comum), (650, 0))
    for k, (lado, arq, s, i, cam) in enumerate(L):
        x, y = k % cols * (w + 6), 500 + k // cols * (h + 22); im = monta(c, cam if cam else [*comum, [c, i]]); d.text((x, y), f'{arq[:24]}#{s} d{i}{"" if cam else " ?"}', fill='yellow'); o.paste(im.crop((0, 0, w, 480) if lado == 1 else (640 - w, 0, 640, 480)), (x, y + 12))
    o.save(f'{sai}/{n}.jpg', quality=88); open(f'{sai}/{n}.txt', 'w').write('\n'.join(t) + '\n'); return n, len(L)
if __name__ == '__main__':
    est, sai, *L = sys.argv[1:]; os.makedirs(sai, exist_ok=True); E = json.load(open(est)); L = L or [v['pasta'] for v in C.values()]
    with Pool(int(os.environ.get('CC_JUNTOS', 4))) as p:
        for r in p.imap_unordered(um, [(n, E.get(NOME[n], []), sai) for n in L], 1): print(*r, flush=True)
