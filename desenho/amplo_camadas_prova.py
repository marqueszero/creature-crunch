"""Prova do amplo_camadas.py: planta defeito de montagem em cenas boas e conta quantos ele acusa, e confere o urso do Hall 2, que é defeito de verdade.
Uso: [CC_JUNTOS=8] amplo_camadas_prova.py PACOTE SAIDA.json [por cena, 6]     (PACOTE = o de antes do conserto, para o urso; as plantadas comparam a mesma combinação sem e com o defeito)
encolhe = a peça de cima perde 1,2 ponto em toda a beira e o que estava debaixo dela aparece; anda = a peça sai 2 pontos do lugar; racha = fio de 0,45 ponto transparente atravessa a peça de cima; risco = o corpo ganha uma linha solta a 1,5 ponto de uma linha da peça.
Só conta o que se vê: o plantado tem de mudar 1 ponto quadrado de 1996 ou mais, em cor, onde duas peças se encontram."""
import sys, os, json, random, zlib, multiprocessing as mp
import numpy as np
from scipy import ndimage as ndi
from recorta import MIDIA
from amplo_camadas import CENA, combos, mede, analisa, monta1, caixa
TIPOS = 'encolhe', 'anda', 'racha', 'risco'

def planta(z, k, tipo, R):
    """→ (função nova, caixa do defeito no palco) ou None."""
    n = len(k); j = R.randrange(1, n); i = k[j]; q = z.nova(i)
    if q is None: return None
    b, X, Y = q; h, w = b.shape[:2]
    if min(h, w) < 27: return None
    o = b.copy(); alvo = i; X2, Y2 = X, Y
    if tipo == 'encolhe': a = o[..., 3] > 127; d = ndi.distance_transform_edt(np.pad(a, 1))[1:-1, 1:-1]; o[..., 3] = np.where(d < 5.4, 0, o[..., 3])
    elif tipo == 'anda': X2, Y2 = (X + R.choice((-9, 9)), Y) if R.random() < .5 else (X, Y + R.choice((-9, 9)))
    elif tipo == 'racha':
        if h > w: o[h // 2:h // 2 + 2, :, 3] = 0
        else: o[:, w // 2:w // 2 + 2, 3] = 0
    else:
        t = k[R.randrange(j)]; q = z.nova(t)
        if q is None: return None
        c, x, y = q; c = c.copy(); m = np.zeros(c.shape[:2], bool); tinta = (b[..., 3] > 200) & (b[..., :3].max(-1) < 90); u, v = np.nonzero(tinta); e = v < w // 2; u, v = u[e] + Y - y, v[e] + X - x - 7; e = (u >= 0) & (v >= 0) & (u < m.shape[0]) & (v < m.shape[1])
        m[u[e], v[e]] = True; m &= c[..., 3] > 250; c[m, :3] = 0; o, alvo, X2, Y2 = c, t, x, y
    return lambda f: (o, X2, Y2) if f == alvo else z.nova(f)

def uma(a):
    pac, c, k, tipo, s = a; z = CENA(pac, c); R = random.Random(s); f = planta(z, k, tipo, R)
    if f is None: return None
    p, q = analisa(z, k), analisa(z, k, f)
    if p is None or q is None: return None
    C, D = p[9], q[9]; d = np.abs(C - D).max(-1) > 60; X0, Y0, r = q[4], q[5], q[10]; P1 = q[6]; duas = (P1[..., 3] > 60).sum(0) >= 2; duas = ndi.binary_dilation(duas, iterations=1)      # onde há duas peças
    y, x = np.nonzero(d); i = np.clip(((y + Y0 + .5) / 4.5 - r[1]).astype(int), 0, duas.shape[0] - 1), np.clip(((x + X0 + .5) / 4.5 - r[0]).astype(int), 0, duas.shape[1] - 1); e = duas[i]
    if e.sum() < 20: return None
    A, B = mede(z, k), mede(z, k, f); novo = [s for s in B if not any(s[6] == t[6] and abs(s[2] - t[2]) < 1.5 and abs(s[3] - t[3]) < 1.5 and s[0] < t[0] * 1.3 for t in A)]
    return dict(cena=c, camadas=k, tipo=tipo, ve=round(e.sum() / 20.25, 1), acusou=[s[6] for s in novo], forca=max([s[0] for s in novo] or [0]))

if __name__ == '__main__':
    pac, sai, *a = sys.argv[1:]; n = int(a[0]) if a else 6; T = []
    for c in MIDIA['cenas']:
        if not os.path.exists(f"{pac}/{MIDIA['cenas'][c]['pasta']}/arte.json"): continue
        S = sorted(combos(c)); R = random.Random(zlib.crc32(c.encode()))
        if S: T += [(pac, c, R.choice(S), t, R.randrange(1 << 30)) for t in TIPOS for _ in range(n * 3)]
    with mp.Pool(int(os.environ.get('CC_JUNTOS', 4))) as p: L = [r for r in p.imap_unordered(uma, T, 12) if r]
    conta = {}; F = []
    for r in L:
        q = r['cena'], r['tipo']
        if conta.get(q, 0) < n: conta[q] = conta.get(q, 0) + 1; F.append(r)
    json.dump(F, open(sai, 'w'))
    for t in TIPOS:
        for nome, v0, v1 in (('1 a 4 pontos', 0, 4), ('4 ou mais', 4, 1e9)): V = [r for r in F if r['tipo'] == t and v0 <= r['ve'] < v1]; print(f"{t}, {nome}: {sum(bool(r['acusou']) for r in V)} de {len(V)}")
    print('cenas com defeito plantado:', len({r['cena'] for r in F}), '| ao todo', sum(bool(r['acusou']) for r in F), 'de', len(F))
    z = CENA(pac, 'Hall 2')
    for k in ((248, 229), (248, 245), (244, 229), (248, 246), (248, 247), (256, 250, 246), (256, 250, 247), (234, 229), (251, 229)): print('urso', *k, '→', [(s[6], s[0]) for s in mede(z, k)][:4])
