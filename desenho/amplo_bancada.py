"""Bancada do conserto à mão: tira de um lote de folhas só os desenhos pedidos, no ponto exato em que o amplo_mao.py os recebe, para riscar e ver em segundos sem remontar a cena.
Guardar (PASTA tem f/ e q/):  amplo_bancada.py guarda PASTA SAIDA "Cena=1,2,3" …      → SAIDA/<pasta>-<n>.npz (o = 1996 com a folga, u = ampliado e assinado, antes da mão)
Ver:  amplo_bancada.py ve SAIDA FOLHA.png "Cena=1,2,3" x0,y0,x1,y1|- [fator 22]      → 1996 com régua em pontos do desenho | ampliado | com a mão de agora. A caixa é em pontos de 1996; «-» = o desenho todo."""
import sys, os
import numpy as np
from PIL import Image, ImageDraw
F = (127, 158, 190); M = E = 4

def uma(a):
    import amplo_assina, amplo_mao, desenha
    from amplo_pacote import tarefas
    from collections import defaultdict
    from recorta import MIDIA
    ent, sai, a = a; c, n = a.split('='); so = {int(v) for v in n.split(',')}
    for c, i, o, K, cor, _, w, h in tarefas(c, f'{ent}/f', f'{ent}/q', defaultdict(dict), so):
        im = o[M:-M, M:-M]; ch = desenha.chapado(im); mac = (im[..., 3] > 0).sum() > 250 and desenha.macio(im) >= .12
        u = amplo_assina.assina(o, K, cor, ch < .16 and (im[..., 3] > 250).sum() > 5000, desenha.paleta_cena(c)); l = amplo_mao.amplo_letras.letreiro(c, i, o)
        np.savez_compressed(f"{sai}/{MIDIA['cenas'][c]['pasta']}-{i}.npz", o=o, u=u if l is None else l, K=K); print(c, i, w, h, 'macio' if mac else '', flush=True)

def guarda(ent, sai, *L):
    from multiprocessing import Pool
    with Pool(int(os.environ.get('CC_JUNTOS', 4))) as p: p.map(uma, [(ent, sai, a) for a in L], 1)

def abre(p, c, i):
    from recorta import MIDIA
    z = np.load(f"{p}/{MIDIA['cenas'][c]['pasta']}-{i}.npz"); return z['o'], z['u']

def sobre(u, s, cx):
    x0, y0, x1, y1 = cx; u8 = (np.clip(np.dstack([u[..., :3] / np.maximum(u[..., 3:], 1e-6), u[..., 3]]), 0, 1) * 255).round().astype(np.uint8); n = Image.fromarray(u8, 'RGBA'); b = Image.new('RGBA', n.size, F + (255,)); b.alpha_composite(n)
    return b.convert('RGB').resize((round((x1 - x0) * s), round((y1 - y0) * s)), Image.BICUBIC, box=((x0 + M) * E, (y0 + M) * E, (x1 + M) * E, (y1 + M) * E))

def tira(p, c, i, cx, s, regua=True):
    import amplo_mao
    o, u = abre(p, c, i); h, w = o.shape[0] - 2 * M, o.shape[1] - 2 * M; cx = cx or (0, 0, w, h); x0, y0, x1, y1 = cx = (max(cx[0], -M), max(cx[1], -M), min(cx[2], w + M), min(cx[3], h + M))
    a = Image.new('RGBA', (x1 - x0, y1 - y0), F + (255,)); a.alpha_composite(Image.fromarray(o).crop((x0 + M, y0 + M, x1 + M, y1 + M))); a = a.convert('RGB').resize((round((x1 - x0) * s), round((y1 - y0) * s)), 0); P = [a, sobre(u, s, cx), sobre(amplo_mao.retoca(c, i, u.copy(), o), s, cx)]
    if regua:
        for q in P[::2]:
            d = ImageDraw.Draw(q)
            for x in range(x0, x1): d.line([((x - x0) * s, 0), ((x - x0) * s, 5 if x % 5 else q.height)], (255, 255, 255) if x % 5 else (90, 130, 200) if x % 10 else (0, 60, 255)); x % 5 or d.text(((x - x0) * s + 2, 0), str(x), (255, 0, 0))
            for y in range(y0, y1): d.line([(0, (y - y0) * s), (5 if y % 5 else q.width, (y - y0) * s)], (255, 255, 255) if y % 5 else (90, 130, 200) if y % 10 else (0, 60, 255)); y % 5 or d.text((2, (y - y0) * s + 1), str(y), (255, 0, 0))
    r = Image.new('RGB', (sum(q.width + 4 for q in P), P[0].height + 13), (20, 20, 24)); ImageDraw.Draw(r).text((2, 0), f'{c} {i}', (255, 255, 0)); x = 0
    for q in P: r.paste(q, (x, 13)); x += q.width + 4
    return r

if __name__ == '__main__':
    q, *a = sys.argv[1:]
    if q == 'guarda': guarda(*a)
    else:
        p, sai, L, cx, *s = a; c, n = L.split('='); cx = None if cx == '-' else tuple(int(v) for v in cx.split(',')); T = [tira(p, c, int(i), cx, float(s[0]) if s else 22, 'lisa' not in s) for i in n.split(',')]
        o = Image.new('RGB', (max(t.width for t in T), sum(t.height for t in T)), (20, 20, 24)); y = 0
        for t in T: o.paste(t, (0, y)); y += t.height
        o.save(sai); print(o.size)
