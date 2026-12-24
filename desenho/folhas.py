"""Folhas de contato do pacote inteiro: cada desenho acusado, no lugar do defeito, e uma amostra dos aprovados. Original à esquerda, novo à direita.
Uso: folhas.py PACOTE tom.json uso.json SAIDA [--amostra 160] [cena …]   Sai acusados-NN.jpg, aprovados-NN.jpg e acusados.json (cena, desenho, vídeos em que aparece, motivos)."""
import sys, os, json, random
import numpy as np
from PIL import Image
from multiprocessing import Pool
from scipy import ndimage as ndi
import encosto, folha, pacote4k
J = (76, 57)                                                # janela em pontos de 1996
def motivos(r, t):
    """[(peso, motivo, x, y)], do pior ao menor. Os limites deixam passar o que não se vê no jogo a 24 quadros por segundo."""
    m = []; b = r.get('buracos') or []
    if b and (b[0][0] >= 1 or sum(x[0] for x in b) >= 2): m.append((sum(x[0] for x in b), f'linha interrompida {b[0][0]}', b[0][1], b[0][2]))
    for k in ('sumiu', 'nasceu'): m += [(x[1], f'{k} {x[0]} {x[1]}', x[2], x[3]) for x in (r.get(k) or [])[:1] if x[1] >= 1]
    e = r.get('errados') or []
    if e and e[0][0] >= 20: m.append((e[0][0] / 8, f'cor trocada em {e[0][0]} pontos', e[0][1], e[0][2]))
    elif r.get('muito', 0) > .02 and r['w'] * r['h'] > 150: m.append((r['muito'] * 100, f'difere {r["muito"] * 100:.1f}%', *(e[0][1:] if e else (r['w'] // 2, r['h'] // 2))))
    m += [(v[0] / 20, f'{k} {v[0]}', v[1], v[2]) for k, v in t.items() if k in ('tom', 'furo', 'sobra')]
    return sorted(m, reverse=True)
def quadro(a):
    L, c, i, x, y, nome = a; encosto.ONDE or encosto.pasta(L); im = pacote4k.peca(c, i)[0]; z = encosto.nova(c, i, 'g')
    if z is None: return None
    h, w = im.shape[:2]; o = Image.fromarray(im); n = Image.fromarray(z[0])
    if x < 0:                                               # aprovado: a janela com mais detalhe
        f = im.astype(float); f[f[..., 3] < 9] = 0; g = np.abs(np.diff(f, axis=1, prepend=0)).max(-1) + np.abs(np.diff(f, axis=0, prepend=0)).max(-1); g = ndi.uniform_filter(g, (min(J[1], h), min(J[0], w)), mode='constant'); y, x = np.unravel_index(g.argmax(), g.shape)
    if w > J[0] * 1.3 or h > J[1] * 1.5: x0, y0 = max(0, min(x - J[0] // 2, w - J[0])), max(0, min(y - J[1] // 2, h - J[1])); b = (x0, y0, min(w, x0 + J[0]), min(h, y0 + J[1])); o = o.crop(b); n = n.crop([int(v * 4.5) for v in b])
    return folha.par(o, n, 228, 304), nome
if __name__ == '__main__':
    a = sys.argv[1:]; N = 160
    if '--amostra' in a: k = a.index('--amostra'); N = int(a[k + 1]); del a[k:k + 2]
    P, tj, uj, S, *so = a; os.makedirs(S, exist_ok=True); encosto.pasta(P); U = json.load(open(uj)); T = {(c, i): r for c, i, r in json.load(open(tj))}; A, B = [], []
    for c, m in encosto.M.items():
        if m['pasta'] not in encosto.ONDE or (so and c not in so): continue
        onde = {}
        for ator, L in m['videos'].items():
            for s, v in enumerate(L):
                q = {}
                for f in v['faixas']:
                    n = 0
                    for d, dura in f: q.setdefault(d, n); n += dura
                for d, n in q.items(): onde.setdefault(d, []).append(f'{ator}/{s} quadro {n}')
        for l in open(encosto.ONDE[m['pasta']] + '/relatorio.jsonl'):
            r = json.loads(l); i = r['desenho']; u = U.get(c, {}).get(str(i), 0); v = r['w'] * r['h'] * (u + 1)
            if r['caminho'] == 'vazio': continue
            q = [(99, 'ERRO', 0, 0)] if 'erro' in r else motivos(r, T.get((c, i), {}))
            (A if q else B).append(dict(cena=c, desenho=i, videos=onde.get(i, [])[:4], na_tela=u, visto=v, motivos=q, w=r['w'], h=r['h'], caminho=r['caminho']))
    A.sort(key=lambda r: -(r['motivos'][0][0] * (1 + r['na_tela']) ** .5)); random.seed(5); B.sort(key=lambda r: -r['visto']); am = B[:N // 2] + random.sample(B[N // 2:], min(len(B) - N // 2, N - N // 2)) if len(B) > N else B
    json.dump(A, open(S + '/acusados.json', 'w'), ensure_ascii=False, indent=0); print(len(A), 'acusados de', len(A) + len(B), '; na partida:', sum(r['na_tela'] > 0 for r in A))
    with Pool(int(os.environ.get('CC_JUNTOS', 4))) as p:
        for nome, L in (('acusados', [(P, r['cena'], r['desenho'], int(r['motivos'][0][2]), int(r['motivos'][0][3]), f"{r['cena']}:{r['desenho']} {r['motivos'][0][1]}") for r in A]), ('aprovados', [(P, r['cena'], r['desenho'], -1, -1, f"{r['cena']}:{r['desenho']} {r['na_tela']} q") for r in am])):
            Q = [q for q in p.map(quadro, L, 4) if q]
            for k in range(0, len(Q), 30): folha.monta(Q[k:k + 30], f'{S}/{nome}-{k // 30 + 1:02d}.jpg', W=1900)
