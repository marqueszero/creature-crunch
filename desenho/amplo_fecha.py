"""Fecha as camadas no fim da montagem da cena: aplica as peças riscadas à mão (amplo_encaixe.py) e pinta a costura entre duas peças da mesma cor com a cor chapada que 1996 mostra ali.
Provado em 23/12/2026 e deixado de fora, porque piora: encher de tinta a fresta entre dois riscos (salpica) e cobrir por regra o risco que escapa (quase todo tem menos de meio ponto e não se vê; a cobertura deixa degrau na linha). O que se vê vai à mão.
Quem chama é o fim do `cena` do amplo_pacote.py; vale em toda remontagem. À parte, num pacote pronto: [CC_JUNTOS=8] amplo_fecha.py PACOTE [Cena …]   (regrava g.bin, p.bin e arte.json da cena; o que não mudou sai igual, byte a byte)
Quem acha é a mesma conta do amplo_camadas.py. A tinta entra na peça que 1996 mostra naquele ponto. Peça que serve a vários corpos: ponto que ficaria errado em algum deles não entra."""
import sys, os, io, json, time
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from amplo_camadas import CENA, analisa, combos, monta1, caixa, NADA
import amplo_encaixe
from amplo_folhas import unicos
from recorta import MIDIA
from pacote4k import ESC, peca
T0 = 18.; K = 9                                       # K = pontos finos por ponto de 1996: cabe inteiro nas duas escalas e em todas as frações

def acha(a):
    """Uma combinação → [(desenho, y9, x9, cores)] em pontos finos contados do canto do desenho."""
    c, pac, k = a; z = CENA(pac, c); r = analisa(z, k, T0=T0)
    if r is None: return []
    S, Q, Z, _, X0, Y0, P1, C1, P2, C2, (x0, y0, _, _) = r; sai = []
    if not (Z == 4).any(): return []
    n = len(k); R = np.ones(P1.shape[1:3], np.float32); V = np.zeros((n, *R.shape), np.float32)
    for j in range(n - 1, -1, -1): f = P1[j, ..., 3] / 255.; V[j] = R * f; R = R * (1 - f)
    dono = V.argmax(0); H, W = R.shape
    chapa = (ndi.maximum_filter(C1, (3, 3, 1)) - ndi.minimum_filter(C1, (3, 3, 1))).max(-1) < 24; chapa &= ndi.minimum_filter(1 - R, 3) > .98; media = ndi.uniform_filter(C1, (3, 3, 1))
    g4 = np.ix_(*[np.clip(((np.arange(S.shape[a]) + (Y0, X0)[a] + .5) / 4.5 - (y0, x0)[a]).astype(int), 0, (H, W)[a] - 1) for a in (0, 1)]); larga = ndi.binary_dilation(Z == 4, iterations=2) & chapa[g4]      # a tinta passa um pouco da linha, dentro do chão chapado
    C2 = r[9]; y, x = np.nonzero(larga); i, j = [np.clip(((v + o + .5) / 4.5 - z0).astype(int), 0, n0 - 1) for v, o, z0, n0 in ((y, Y0, y0, H), (x, X0, x0, W))]; d = dono[i, j]; cor = media[i, j]; e = cor.max(-1) > 70; y, x, d, cor = y[e], x[e], d[e], cor[e]; e = (Z[y, x] == 4) | (np.abs(C2[y, x] - cor).max(-1) < 60); y, x, d, cor = y[e], x[e], d[e], cor[e]      # em volta, só o que já é quase daquela cor: o resto é desenho; e nunca no preto, que engordaria a linha
    for p in range(n): d = np.where(P2[p][y, x, 3] > 8, np.maximum(d, p), d)      # quem pinta é a de cima das que chegam ali, senão a franja dela ficaria por cima da tinta
    for p in np.unique(d): e = d == p; _, px, py = z.velha(k[p]); sai.append((k[p], (y[e] + Y0) * 2 - py * K, (x[e] + X0) * 2 - px * K, cor[e].round().astype(np.uint8)))
    return sai

def errado(a):
    """Nesta combinação, os pontos postos à força que 1996 não mostra assim: [(desenho único, y9, x9)]."""
    c, pac, k, T = a; z = CENA(pac, c); sai = []; r = (0, 0, 640, 480); P1 = C1 = None
    for n, i in enumerate(k):
        if z.u[i] not in T: continue
        if C1 is None: P1, C1 = monta1([z.velha(j) for j in k], *r)
        _, px, py = z.velha(i); y, x, cor = T[z.u[i]]; Y = (y + py * K + 1) / K; X = (x + px * K + 1) / K; ok = np.zeros(len(y), bool); fora = (Y < 0) | (X < 0) | (Y >= 480) | (X >= 640)
        for a_, b_ in ((-.5, -.5), (-.5, .5), (.5, -.5), (.5, .5)):
            u, v = np.clip((Y + a_).astype(int), 0, 479), np.clip((X + b_).astype(int), 0, 639); ok |= np.abs(C1[u, v] - cor).max(-1) < 30
            for m in range(n + 1, len(k)): ok |= P1[m, u, v, 3] > 127        # tapado por outra camada: não se vê
        f = ~ok & ~fora
        if f.any(): sai.append((z.u[i], y[f], x[f]))
    return sai

def pinta(b, esc, fy, fx, L):
    """Tinta em pontos finos L = (y9, x9, cores), cada um valendo um quadrado de 2 × 2, por cima do desenho pronto (RGBA 8 bits)."""
    H, W = b.shape[:2]; p = b.astype(np.float32) / 255; p[..., :3] *= p[..., 3:]; q = int(K / esc); dy, dx = round(fy * q), round(fx * q); A = np.zeros((H * q, W * q, 4), np.float32); y, x, cor = L
    for a in (0, 1):
        for e in (0, 1): u, v = y + a + dy, x + e + dx; m = (u >= 0) & (v >= 0) & (u < H * q) & (v < W * q); A[u[m], v[m], :3] = cor[m] / 255.; A[u[m], v[m], 3] = 1
    A = A.reshape(H, q, W, q, 4).mean((1, 3)); p = A + p * (1 - A[..., 3:])
    a = p[..., 3:]; return (np.dstack([np.where(a > 0, p[..., :3] / np.maximum(a, 1e-4), 0), a]).clip(0, 1) * 255).round().astype(np.uint8)

def codifica(o, q=92):
    """O WebP do pacote, com menos perda por ser a segunda vez. Até 6 pontos para fora da beira o transparente leva a cor do vizinho (outra cor ali vaza para a tinta nova na compressão); mais longe fica chapado, que não pesa."""
    b = io.BytesIO(); a = o[..., 3]
    if a.min() == 255: o = o[..., :3]
    elif a.max() > 7:
        d, (y, x) = ndi.distance_transform_edt(a < 8, return_indices=True); o = o.copy(); o[..., :3] = o[y, x, :3]; H, W = a.shape; h, w = -(-H // 16), -(-W // 16)
        longe = np.pad(d > 6, ((0, h * 16 - H), (0, w * 16 - W)), constant_values=True).reshape(h, 16, w, 16).all((1, 3)); o[np.repeat(np.repeat(longe, 16, 0), 16, 1)[:H, :W], :3] = 128
    Image.fromarray(o).save(b, 'WEBP', quality=q, method=4, alpha_quality=100, exact=True); return b.getvalue()

def grava(pasta, c, muda):
    """Pacote regravado. muda(i, desenho pronto, X, Y, escala) → (desenho, X, Y), ou None se aquele não muda."""
    A = json.load(open(pasta + '/arte.json'))
    for q, e in ESC.items():
        velho = open(f'{pasta}/{q}.bin', 'rb').read(); pos = {}; n = 0; novo = []
        with open(f'{pasta}/{q}.bin.novo', 'wb') as f:
            for i, a in enumerate(A[q]):
                if a is None: novo.append(None); continue
                b = velho[a[0]:a[0] + a[1]]; k = a[0]; onde = a[2:]; m = muda(i, lambda: np.asarray(Image.open(io.BytesIO(b)).convert('RGBA')), a[2], a[3], e)
                if m: o, X, Y = m; b = codifica(o); k = b; onde = [X, Y, o.shape[1], o.shape[0]]
                if k not in pos: f.write(b); pos[k] = n, len(b); n += len(b)
                novo.append([*pos[k], *onde])
        A[q] = novo
    for q in ESC: os.replace(f'{pasta}/{q}.bin.novo', f'{pasta}/{q}.bin')
    json.dump(A, open(pasta + '/arte.json.novo', 'w'), separators=(',', ':')); os.replace(pasta + '/arte.json.novo', pasta + '/arte.json')

def volta(pac, c, p, S):
    """Uma passada da regra em todas as combinações S → ({desenho único: (y9, x9, cores)}, pontos postos, pontos recusados)."""
    u = unicos(c); V = {}; T = {}; ruim = {}; fora = 0; fim = {}; pts = 0
    for r in p.imap_unordered(acha, [(c, pac, k) for k in S], 8):
        for i, y, x, cor in r: V.setdefault(u[i], []).append((y, x, cor))
    for i, L in V.items(): y, x, cor = (np.concatenate(v) for v in zip(*L)); _, w = np.unique(np.stack([y // 2, x // 2]), axis=1, return_index=True); T[i] = y[w], x[w], cor[w]
    for r in p.imap_unordered(errado, [(c, pac, k, {u[i]: T[u[i]] for i in k if u[i] in T}) for k in S if any(u[i] in T for i in k)], 8):
        for i, y, x in r: ruim.setdefault(i, []).append(np.stack([y, x], 1))
    for i, (y, x, cor) in T.items():
        if i in ruim: R = {tuple(v) for v in np.unique(np.concatenate(ruim[i]), axis=0).tolist()}; m = np.array([v not in R for v in zip(y.tolist(), x.tolist())]); fora += int((~m).sum()); y, x, cor = y[m], x[m], cor[m]
        if len(y): pts += len(y); fim[i] = y, x, cor
    return fim, pts, fora

def cena(pac, c, p, voltas=2):
    """Fecha a cena `c` do pacote `pac` usando o Pool p: primeiro as peças à mão, depois a regra, duas vezes (o que a primeira cobre às vezes descobre o resto da costura). Devolve (desenhos mudados, pontos de 1996 postos, pontos recusados)."""
    pasta = f"{pac}/{MIDIA['cenas'][c]['pasta']}"; D = MIDIA['cenas'][c]['desenhos']; u = unicos(c); mao = {i: L for (q, i), L in amplo_encaixe.ENCAIXE.items() if q == c}; mudou = set(mao); pts = fora = 0; S = [] if c == 'Titles' else sorted(combos(c))      # letra sobre letra apagando: a tinta punha dente nelas
    if mao: grava(pasta, c, lambda i, b, X, Y, e: amplo_encaixe.veste(b(), X, Y, e, mao[i]) if i in mao else None)
    for _ in range(voltas if S else 0):
        fim, a, b = volta(pac, c, p, S); pts += a; fora += b; mudou |= set(fim)
        def tapa(i, b, X, Y, e):
            if u[i] not in fim: return None
            x, y = peca(c, i)[1:] if c == 'Lab' else D[i][5:7]; return pinta(b(), e, y * e - Y, x * e - X, fim[u[i]]), X, Y
        if not fim: break
        grava(pasta, c, tapa)
    return len(mudou), round(pts / 20.25, 1), round(fora / 20.25, 1)

if __name__ == '__main__':
    from multiprocessing import Pool
    pac, *L = sys.argv[1:]
    for c in L or [c for c in MIDIA['cenas'] if os.path.exists(f"{pac}/{MIDIA['cenas'][c]['pasta']}/arte.json")]:
        with Pool(int(os.environ.get('CC_JUNTOS', 4))) as p: t = time.time(); print(c, *cena(pac, c, p), f'{time.time() - t:.0f} s', flush=True)
