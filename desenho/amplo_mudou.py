"""O que mudou de um pacote para outro da mesma cena: 1996 | antes | agora, em volta de cada mancha que mudou, da maior para a menor, sem repetir. Uso: [CC_JUNTOS=3] amplo_mudou.py ANTES DEPOIS CENA SAIDA.jpg [quantas=60]"""
import sys, os, json, multiprocessing as mp
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from amplo_novo import lados
from amplo_contato import abre
from pacote4k import peca
from recorta import MIDIA
_, ANT, DEP, C, SAI, *R = [*sys.argv, *[''] * 5][:6]
def iguais():
    """Desenhos com os mesmos bytes e o mesmo lugar nos dois pacotes: não há o que comparar."""
    r = []
    for p in (ANT, DEP): d = p if os.path.exists(p + '/arte.json') else f"{p}/{MIDIA['cenas'][C]['pasta']}"; r.append((json.load(open(d + '/arte.json'))['g'], open(d + '/g.bin', 'rb').read()))
    (G, g), (H, h) = r; return {i for i, (a, b) in enumerate(zip(G, H)) if a is None and b is None or a and b and a[1:] == b[1:] and g[a[0]:a[0] + a[1]] == h[b[0]:b[0] + b[1]]}
def um(L):
    a, d = abre(ANT, C), abre(DEP, C); S = []
    for i in L:
        try: _, x, y, o, u = lados(C, i, a(i)); _, _, _, _, v = lados(C, i, d(i))
        except Exception as e: S.append((0, i, repr(e)[:60], None)); continue
        p, q = np.asarray(u, np.int16), np.asarray(v, np.int16); m = np.asarray(Image.fromarray((np.abs(p - q).max(-1) > int(os.environ.get("LIM", 60))).astype(np.uint8) * 255).resize(o.size, Image.BOX)) > 60
        if not m.any(): continue
        G, n = ndi.label(ndi.binary_dilation(m, iterations=4))
        for k, b in enumerate(ndi.find_objects(G), 1):
            t = int((m & (G == k)).sum()); cy, cx = (b[0].start + b[0].stop) // 2, (b[1].start + b[1].stop) // 2; r = 13; x0, y0 = min(max(cx - r, 0), max(o.width - 2 * r, 0)), min(max(cy - r, 0), max(o.height - 2 * r, 0)); B = (x0, y0, x0 + 2 * r, y0 + 2 * r)
            z = Image.new('RGB', (3 * 160 + 6, 172), (0, 0, 0)); z.paste(o.crop(B).resize((160, 160), 0), (0, 12)); f = u.width / o.width
            for j, w in enumerate((u, v)): z.paste(w.crop([int(c * f) for c in B]).resize((160, 160), 3), (163 * (j + 1), 12))
            ImageDraw.Draw(z).text((2, 0), f'{i} ({x0},{y0}) {t}', fill=(255, 255, 0)); S.append((t, i, (x0, y0, hash(np.asarray(o.crop(B)).tobytes())), z))
    return S
if __name__ == '__main__':
    n = len(MIDIA['cenas'][C]['desenhos']); I = iguais(); N = [i for i in range(n) if i not in I]; J = int(os.environ.get('CC_JUNTOS', 3))
    with mp.get_context('spawn').Pool(J) as p: S = [s for l in p.map(um, [N[k::J * 4] for k in range(J * 4)], 1) for s in l]
    ruim = [s for s in S if s[3] is None]; S = sorted((s for s in S if s[3]), key=lambda s: -s[0]); visto = {}; [visto.setdefault((s[2][2], s[0]), s) for s in S]; L = list(visto.values()); q = int(R[0] or 60) if R else 60
    print(C, n, 'desenhos;', len(N), 'com bytes diferentes;', len({s[1] for s in S}), 'mudaram;', len(S), 'manchas,', len(L), 'diferentes;', 'erros', [r[1:3] for r in ruim[:3]]); L = L[:q]
    if L:
        k = 4; o = Image.new('RGB', (k * 492, -(-len(L) // k) * 176), (20, 20, 24)); [o.paste(s[3], (j % k * 492, j // k * 176)) for j, s in enumerate(L)]; o.save(SAI, quality=92)
