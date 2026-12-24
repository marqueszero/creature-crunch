"""O que se mexe e acaba em corte reto na emenda da tela larga. Mede cada desenho de vídeo como a página o mostra: aparado na borda onde a sala tem algo pintado na frente
(lados_sobra.ATRAS), inteiro nos outros lados. Peça já continuada (lados_pecas.QUEM) é medida depois de continuada. Uso: lados_movimento.py estados.json SAIDA.json [pasta …]
SAIDA: [{ cena, pasta, lado, video, secao, desenhos: [[desenho, pontos do corte, quadros no vídeo, quadros vistos]], px, quadros, visto, total, atras, larga }]"""
import sys, json, os
import numpy as np
from multiprocessing import Pool
from recorta import desenho, MIDIA
from lados_ver import NOME, estados
from lados_sobra import ATRAS
import lados_pecas, lados_cenas
AQUI = os.path.dirname(os.path.abspath(__file__))

def corte(c, n, i, lado):
    """Pontos da coluna em que o desenho acaba, se ela cai na borda do palco ou fora dele; 0 se ele acaba sozinho antes. A última coluna do disco às vezes é quase
    transparente e o corte está na de dentro: valem as três da ponta, descontado o que é só curva fechando."""
    e = lados_pecas.estende(c, i) if i in lados_pecas.QUEM.get(c, {}) else None
    if e: a, x, _ = e; w = a.shape[1]; atras = False
    else: d = MIDIA['cenas'][c]['desenhos'][i]; x, w = d[5], d[3]; atras = lado in ATRAS.get(n, '')
    if lado == 'e':
        if x > 0 or x + w <= 0 or (x <= -107 and not atras): return 0
        k = -x if atras else 0; s = 1
    else:
        if x + w < 640 or x >= 640 or (x + w >= 747 and not atras): return 0
        k = 639 - x if atras else w - 1; s = -1
    if not e: a = np.asarray(desenho(c, i)[0])
    q = [int((a[:, k + s * j, 3] > 120).sum()) for j in range(3) if 0 <= k + s * j < w]
    return q[0] if atras or q[0] >= 5 or len(q) < 3 else (q[1] if q[1] >= 7 and q[2] < q[1] * 1.6 else 0)
def cena(c, n, est):
    E = estados(est, n) if n else []; total = sum(e[0] for e in E); visto = {}
    for q, _, cam in E:
        for a, i in {tuple(z) for z in cam}:
            if a == c: visto[i] = visto.get(i, 0) + q
    R = []; memo = {}
    for arq, secs in MIDIA['cenas'][c]['videos'].items():
        for s, v in enumerate(secs):
            for lado in 'ed':
                D = {}
                for fx in v['faixas']:
                    for d, dura in fx:
                        if d < 0: continue
                        if (d, lado) not in memo: memo[d, lado] = corte(c, n, d, lado)
                        if memo[d, lado] >= 5: D[d] = D.get(d, 0) + dura
                if D: R.append(dict(cena=c, pasta=n, lado=lado, video=arq, secao=s, desenhos=[[d, memo[d, lado], k, visto.get(d, 0)] for d, k in D.items()], px=max(memo[d, lado] for d in D), quadros=sum(D.values()), dura=v['quadros'], visto=sum(visto.get(d, 0) for d in D), total=total, atras=lado in ATRAS.get(n, '')))
    return R
if __name__ == '__main__':
    est, sai, *so = sys.argv[1:]; I = json.load(open(AQUI + '/../dados/pacote-4k/indice.json'))['cenas']; R = []
    with Pool(4) as p:
        for L in p.starmap(cena, [(c, n, est) for n, c in NOME.items() if n != 'lab' and n not in lados_cenas.SEM and (not so or n in so)], 1):
            for r in L: r['larga'] = I.get(r['cena'], {}).get('largo', False); r['nojogo'] = r['cena'] in I; R.append(r)
    json.dump(R, open(sai, 'w'), ensure_ascii=False, indent=0); print(len(R), 'casos', len({r['pasta'] for r in R}), 'cenas')
