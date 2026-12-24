"""Desenhos cuja cor se confunde com a da folha (língua rosa em folha rosa): amplo_confere.py FOLHAS  → por cena, quais. Com --refaz: monta folhas 90 em diante só deles, na cor clara mais longe deles; amplo_pacote.py prefere a de número maior."""
import sys, json, glob, re
import numpy as np
from collections import defaultdict
from multiprocessing import Pool
from amplo_folhas import moldura
def um(a):
    c, i, B = a; o = moldura(c, i)[0].astype(np.float32); m = o[..., 3] > 150; return c, i, B, int((m & (np.sqrt((((o[..., :3] - B) * [1, 1, .7]) ** 2).sum(-1)) < 60)).sum()), int(m.sum())
if __name__ == '__main__':
    L = {}
    for f in sorted(glob.glob(sys.argv[1] + '/*.json')):
        J = json.load(open(f))
        for i in J['pecas']: L[J['cena'], int(i)] = (J['cena'], int(i), tuple(J['cor']))
    R = defaultdict(list)
    with Pool(5) as p:
        for c, i, B, n, t in p.imap_unordered(um, L.values(), 16):
            if n >= 5: R[c, B].append((i, n))
    if '--refaz' in sys.argv:
        import tempfile, os, shutil; from amplo_folhas import cena, sobre
        g = np.arange(70, 251, 15); C = np.array([(r, v, b) for r in g for v in g for b in g if .3 * r + .59 * v + .11 * b > 135 and max(r, v, b) - min(r, v, b) < 130], np.float32)
        for (c, B), v in sorted(R.items()):
            q = np.concatenate([(lambda o: o[o[..., 3] > 150][:, :3])(moldura(c, i)[0]) for i, _ in v]) // 8; k, n = np.unique(q, axis=0, return_counts=True); k = k[n >= 3] * 8. + 4
            cor = tuple(int(z) for z in C[np.sqrt((((C[:, None] - k[None]) * [1, 1, .7]) ** 2).sum(-1)).min(1).argmax()]); t = tempfile.mkdtemp(); cena(c, t, 640, 480, cor, [i for i, _ in v])
            for n, f in enumerate(sorted(glob.glob(t + '/*.json'))):
                b = f'{sys.argv[1]}/{os.path.basename(f)[:-8]}-{90 + n}'; assert not os.path.exists(b + '.json')
                for x in ('.png', '.json'): shutil.copy(f[:-5] + x, b + x)
            print(c, 'refeita em', cor, n + 1, 'folhas')
    for (c, B), v in sorted(R.items()): print(c, B, len(v), 'desenhos:', sorted(v, key=lambda t: -t[1])[:14])
