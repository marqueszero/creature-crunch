"""Prova do verificador: corta de propósito uma linha no meio e vê se ele acusa. Uso: prova_corte.py N SEMENTE"""
import sys, os, random
import numpy as np
from multiprocessing import Pool
from recorta import MIDIA, desenho
import desenha, mede, eixo

def um(a):
    c, i = a; im = np.array(desenho(c, i)[0]); o, d = desenha.desenha(im, desenha.paleta_cena(c)); antes = mede.interrompidas(im, o, d); r = []
    nu = desenha.outra_escala({**d, 'curvas': []}, None, *im.shape[:2], 4.5)
    yy, xx = np.mgrid[:o.shape[0], :o.shape[1]]
    for q in sorted(eixo.linhas(np.clip(d['W'][..., 0], 0, 1), .4, .2, 5), key=lambda q: -len(q))[:4]:
        q = eixo.alisa(q); x, y = q[len(q) // 2, :2]; m = (xx / 4.5 - x) ** 2 + (yy / 4.5 - y) ** 2 < 1.3 ** 2; k = o.copy(); k[m] = nu[m]
        r.append(any(np.hypot(u - x, v - y) < 1.5 for _, u, v in mede.interrompidas(im, k, d)))
    return c, i, len(antes), r

if __name__ == '__main__':
    t = [(c, i) for c, m in MIDIA['cenas'].items() for i in range(len(m['desenhos']))]; random.Random(int(sys.argv[2])).shuffle(t); t = t[:int(sys.argv[1])]
    with Pool(int(os.environ.get('CC_JUNTOS', 4))) as p: p.map(desenha.paleta_cena, sorted({c for c, _ in t}), 1); R = p.map(um, t, 1)
    n = sum(len(r) for *_, r in R); print('cortes plantados', n, 'acusados', sum(map(sum, (r for *_, r in R))), '; linhas já interrompidas sem corte', sum(a for _, _, a, _ in R), 'em', len(R), 'desenhos')
    for c, i, _, r in R:
        if not all(r): print('não acusou', c, i, r)
