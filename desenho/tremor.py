"""Tremor: o que muda no desenho novo de um quadro para o outro e não muda no original.
Uso: tremor.py SAIDA.jsonl --acaso N SEMENTE | SAIDA.jsonl CENA ARQUIVO SECAO FAIXA PRIMEIRO N"""
import sys, os, json, random
import numpy as np
from scipy import ndimage as ndi
from multiprocessing import Pool
from recorta import MIDIA, desenho
import desenha, mede
E = 4

def pares(cena, seq, n):
    """Trechos de n desenhos seguidos e diferentes."""
    q = [i for k, i in enumerate(seq) if i >= 0 and (k == 0 or seq[k - 1] != i)]; return q[:n]

def um(a):
    cena, ids, nome = a; ims = []
    try:
        pal = desenha.paleta_cena(cena)
        for i in ids:
            im, x, y = desenho(cena, i); im = np.array(im); _, d = desenha.desenha(im, pal)
            ims.append((im, x, y, desenha.outra_escala(d, pal, *im.shape[:2], E)))
        x0 = min(z[1] for z in ims); y0 = min(z[2] for z in ims); w = max(z[1] + z[0].shape[1] for z in ims) - x0; h = max(z[2] + z[0].shape[0] for z in ims) - y0
        O, N = [], []
        for im, x, y, g in ims:
            o = np.zeros((h, w, 4)); o[y - y0:y - y0 + im.shape[0], x - x0:x - x0 + im.shape[1]] = mede.premul(im); O.append(o)
            q = np.zeros((h * E, w * E, 4)); q[(y - y0) * E:(y - y0) * E + g.shape[0], (x - x0) * E:(x - x0) * E + g.shape[1]] = mede.premul(g); N.append(q)
        r = []
        for k in range(1, len(O)):
            dO = np.abs(O[k] - O[k - 1]).max(-1); dN = np.abs(N[k] - N[k - 1]).max(-1); vis = np.maximum(O[k][..., 3], O[k - 1][..., 3]) > .02
            dR = np.abs((N[k] - N[k - 1]).reshape(h, E, w, E, 4).mean((1, 3))).max(-1)
            para = vis & (dO < 1 / 255); fundo = para & (ndi.maximum_filter(dO, 3) < 1 / 255); mexe = vis & ~para
            linha = fundo & ((ndi.maximum_filter(O[k], (3, 3, 1)) - ndi.minimum_filter(O[k], (3, 3, 1))).max(-1) > .3)
            G = lambda m: np.repeat(np.repeat(m, E, 0), E, 1)
            r.append(dict(vis=int(vis.sum()), para=int(para.sum()), para1=int((para & (dR > .1)).sum()), fundo=int(fundo.sum()), linha=int(linha.sum()), linha1=int((linha & (dR > .1)).sum()), linhaalta=float((dN[G(linha)] > .25).mean()) if linha.any() else 0., fundo1=int((fundo & (dR > .1)).sum()),
                          alta=float((dN[G(fundo)] > .25).mean()) if fundo.any() else 0., dO=float(dO[mexe].sum()), dR=float(dR[mexe].sum()), novo=int((mexe & (dR > dO + .3)).sum()), mexe=int(mexe.sum())))
        return dict(nome=nome, ids=ids, r=r)
    except Exception as e: return dict(nome=nome, erro=repr(e))

if __name__ == '__main__':
    a = sys.argv[2:]
    if a[0] == '--acaso':
        T = []
        for c, m in MIDIA['cenas'].items():
            for arq, secs in m['videos'].items():
                for s, sec in enumerate(secs):
                    for f, fx in enumerate(sec['faixas']):
                        q = pares(c, [z[0] for z in fx], 10 ** 6)
                        if len(set(q)) >= 6: T.append((c, arq, s, f, q))
        random.Random(int(a[2])).shuffle(T); L = []; R = random.Random(5)
        for c, arq, s, f, q in T[:int(a[1])]: k = R.randrange(len(q) - 5); L.append((c, q[k:k + 6], f'{c}/{arq}/{s}/{f}'))
        print('faixas com 6 ou mais desenhos:', len(T))
    else:
        c, arq, s, f, p, n = a; q = [z[0] for z in MIDIA['cenas'][c]['videos'][arq][int(s)]['faixas'][int(f)] if z[0] >= 0]
        L = [(c, pares(c, q[int(p):], int(n)), f'{c}/{arq}/{s}/{f}')]
    for c in sorted({l[0] for l in L}): desenha.paleta_cena(c)
    with Pool(int(os.environ.get('CC_JUNTOS', 4))) as p: R = list(p.imap_unordered(um, L, 1))
    with open(sys.argv[1], 'w') as g:
        for r in R: g.write(json.dumps(r) + '\n')
    X = [q for r in R for q in r.get('r', [])]; S = lambda k: sum(q[k] for q in X); print('erros', [r for r in R if 'erro' in r])
    print('trocas', len(X), 'pontos à vista', S('vis'), 'parados', S('para'), 'parados que mudaram no novo %.4f%%' % (100 * S('para1') / max(S('para'), 1)))
    print('parados longe do que mexe', S('fundo'), 'mudaram %.4f%%' % (100 * S('fundo1') / max(S('fundo'), 1)), 'em alta %.4f%%' % (100 * sum(q['alta'] * q['fundo'] for q in X) / max(S('fundo'), 1)))
    print('parados com contorno', S('linha'), 'mudaram', S('linha1'), 'em alta %.4f%%' % (100 * sum(q['linhaalta'] * q['linha'] for q in X) / max(S('linha'), 1)))
    print('onde mexe: novo/original = %.3f' % (S('dR') / S('dO')), 'pontos que mudaram bem mais que no original %.3f%%' % (100 * S('novo') / S('mexe')))
    for r in sorted((r for r in R if r.get('r')), key=lambda r: -sum(q['para1'] for q in r['r']) / max(sum(q['para'] for q in r['r']), 1))[:6]:
        print(r['nome'], r['ids'], round(100 * sum(q['para1'] for q in r['r']) / max(sum(q['para'] for q in r['r']), 1), 3), '%', sum(q['para'] for q in r['r']))
