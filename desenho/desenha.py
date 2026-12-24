"""Original pequeno → desenho novo a 4,5 vezes, RGBA."""
import numpy as np
from scipy import ndimage as ndi
from PIL import Image
import regua, traco, contorno, pena

PRETO = np.array([8, 5, 4], np.float32)

ESCALA = 4.5

def compoe(tin, campos, pal, h, w, e=ESCALA, manchas=(), tinta=PRETO, linhas=(), opaco=None, fase=(0., 0.), folga=0):
    """Curvas da tinta + distâncias das cores → RGBA. As cores são lidas em 3×3 por pixel.
    fase = (y, x) em pixels novos: quanto o canto do desenho cai depois do começo do pixel (4,5 não é inteiro).
    folga = pontos que `campos` e `opaco` têm a mais de cada lado."""
    H, L = int(np.ceil(h * e + fase[0] - 1e-6)), int(np.ceil(w * e + fase[1] - 1e-6)); n = 3; f = traco.F; d = np.array([fase[1], fase[0]]) / e
    pinta = lambda cs: contorno.pinta([c + d for c in cs], H, L, e)[..., None]
    t = pinta(tin)
    yy = (((np.arange(H * n) + .5) / n - fase[0]) / e + folga) * f - .5; xx = (((np.arange(L * n) + .5) / n - fase[1]) / e + folga) * f - .5
    h, w = campos.shape[0] // f, campos.shape[1] // f
    # cor que encosta em outra sem linha no meio é mancha: pintada por cima, com curva própria
    fora = {k for k, _ in manchas}
    if campos.shape[-1] == 1: rot = np.zeros((H * n, L * n), np.uint8)
    else:
        best = None
        for k in range(campos.shape[-1]):
            if k in fora: continue
            z = _bil(campos[..., k], yy, xx)
            if best is None: best = z; rot = np.full(z.shape, k, np.uint8)
            else:
                m = z > best; rot[m] = k; best[m] = z[m]
        if opaco is not None:                               # onde o original é opaco não pode sobrar vazio: entra a cor mais perto, mesmo que seja mancha
            j, i = np.nonzero((rot == 0) & opaco[np.clip(((yy + .5) / f).astype(int), 0, h - 1)][:, np.clip(((xx + .5) / f).astype(int), 0, w - 1)])
            if len(j): rot[j, i] = 1 + campos[np.clip((yy[j] + .5).astype(int), 0, h * f - 1), np.clip((xx[i] + .5).astype(int), 0, w * f - 1), 1:].argmax(-1)
    cor = np.vstack([[0, 0, 0, 0], pal]).astype(np.float32); cor[:, 3] /= 255; cor[:, :3] *= cor[:, 3:]   # premultiplicado
    P = cor[rot].reshape(H, n, L, n, 4).mean((1, 3))
    for k, cs in manchas:
        m = pinta(cs); P = P * (1 - m) + cor[k] * m
    A = t + (1 - t) * P[..., 3:]; C = tinta * t + P[..., :3] * (1 - t)
    for c, cs in linhas:                                     # traço de cor, solto: mesmo pincel, outra tinta
        m = pinta(cs); A = m + (1 - m) * A; C = np.asarray(c, np.float32) * m + C * (1 - m)
    rgb = np.where(A > 0, C / np.maximum(A, 1e-4), 0)
    return np.dstack([rgb, A * 255]).round().clip(0, 255).astype(np.uint8)

def _bil(z, yy, xx):
    H, W = z.shape
    y0 = np.clip(np.floor(yy).astype(int), 0, H - 2); x0 = np.clip(np.floor(xx).astype(int), 0, W - 2)
    ty = np.clip(yy - y0, 0, 1)[:, None].astype(np.float32); tx = np.clip(xx - x0, 0, 1)[None].astype(np.float32)
    a = z[y0] * (1 - ty) + z[y0 + 1] * ty
    return a[:, x0] * (1 - tx) + a[:, x0 + 1] * tx

M = 4                                                       # folga em volta, para a curva não bater na borda

def emoldura(im, m=M):
    """Folga em volta. Onde o desenho foi cortado reto na borda (cor cheia encostada nela), ele continua folga adentro:
    assim a curva não arredonda o corte e a peça vizinha encosta sem fresta. Silhueta, que sempre tem tinta na beira, não continua."""
    o = np.pad(im, ((m, m), (m, m), (0, 0)))
    for lado in range(4):
        v = np.rot90(o, lado); b = v[m, m:-m].astype(int)      # uma beira de cada vez, deitada em cima
        cor = (b[:, 3] >= 250) & (b[:, :3].max(1) > 70); cor = ndi.binary_opening(cor, np.ones(2))
        if not cor.any(): continue
        fica = ndi.binary_dilation(cor, iterations=3) & (b[:, 3] > 0); v[:m, m:-m][:, fica] = v[m, m:-m][fica]
    return o

def desenha(im, pal, polir=None, firme=None, voltas=16, fase=(0., 0.), **kw):
    h, w = im.shape[:2]
    im = emoldura(im)
    soltos, im = regua.linhas_de_cor(im)
    lin = []
    for c, I in soltos:
        phi, _ = pena.desenha(I, traco.curva(traco.fio(I), voltas, **kw)); lin.append((c, [z - M for z in contorno.curvas(phi, traco.F, **(firme or {}))]))
    pal = regua.junta_paletas(pal, regua.paleta([im], minimo=5))
    W, res, P, pal = regua.separa(im, pal)
    tinta = np.maximum(P[0, :3] * 255, PRETO).astype(np.float32)
    pal = pal.copy()                                        # a paleta diz qual cor é; o tom exato é o deste desenho
    for k in range(2, W.shape[2]):
        m = (W[..., k] > .97) & (im[..., 3] > 250)
        if m.sum() >= 8 and pal[k - 2, 3] >= 250: pal[k - 2, :3] = np.median(im[m][:, :3], 0)
    # duas cores que ninguém distingue (até 8 em 255) viram uma, a que ocupa mais: senão a área lisa sai manchada
    soma = W.sum((0, 1)); W = W.copy()
    for k in sorted(range(2, W.shape[2]), key=lambda k: soma[k]):
        perto = [j for j in range(2, W.shape[2]) if j != k and (soma[j], j) > (soma[k], k) and np.abs(pal[j - 2] - pal[k - 2]).max() <= 8]
        if soma[k] and perto: j = max(perto, key=lambda j: soma[j]); W[..., j] += W[..., k]; W[..., k] = 0; soma[j] += soma[k]; soma[k] = 0
    # só as cores que este desenho usa seguem adiante
    usa = [k for k in range(W.shape[2]) if k < 2 or W[..., k].sum() > .25]; cheia, W = W, W[..., usa]; pal_ = pal
    pal = pal[[k - 2 for k in usa[2:]]]
    fios, W = pena.tubos(W, im)
    W0 = cheia; W, emendas = regua.emenda(W)
    I = W[..., 0]
    I = traco.fio(I)
    phi = traco.curva(I, voltas, **kw)
    phi = traco.pule(phi, I, **(polir or {}))
    phi, eixos = pena.desenha(np.clip(W[..., 0], 0, 1), phi, fora=W[..., 1] > .3, vazio=W[..., 1])
    if fios:
        phi = np.maximum(phi, pena.campo([b for _, b, _ in fios], *I.shape, traco.F))
        for k in sorted({k for k, _, _ in fios}): lin.append((k, [z - M for z in contorno.curvas(pena.campo([z for j, _, z in fios if j == k], *I.shape, traco.F), traco.F, menor=0)]))
    campos, soltas = traco.cores2(W)
    c0 = contorno.curvas(phi, traco.F, **(firme or {}))
    c = [z - M for z in c0]; f = traco.F
    man = [(k, [z - M for z in contorno.curvas(q, f, sig=1.7, tol=.16, solta=.5)]) for k, q in soltas]
    opaco = ((im[..., 3] >= 254) & ndi.binary_erosion(im[..., 3] >= 120, np.ones((3, 3))))
    out = compoe(c, campos, pal, h, w, manchas=man, tinta=tinta, linhas=lin, opaco=opaco, fase=fase, folga=M)
    return out, dict(opaco=opaco, linhas=lin, manchas=man, tinta=tinta, emendas=emendas, W=W0[M:-M, M:-M], res=res[M:-M, M:-M], phi=phi, curvas=c, campos=campos, pal=pal, cheia=pal_, eixos=[c - [M, M, 0] for c in eixos])

def paleta_cena(cena, n=400):
    """Cores chapadas da cena inteira, guardadas em disco: olho e dente de 3 pontos têm a cor dita por outro desenho."""
    import json, os, random
    from recorta import MIDIA, desenho
    onde = os.path.join(os.environ.get('CC_TMP', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dados', 'tmp')) + '/paletas', MIDIA['cenas'][cena]['pasta'] + '-v3.json')
    if os.path.exists(onde): return np.array(json.load(open(onde)), float).reshape(-1, 4)
    N = len(MIDIA['cenas'][cena]['desenhos']); q = random.Random(1).sample(range(N), min(n, N))
    p = regua.paleta([np.array(desenho(cena, i)[0]) for i in sorted(q)], minimo=40)
    os.makedirs(os.path.dirname(onde), exist_ok=True); json.dump(p.tolist(), open(onde, 'w')); return p

def outra_escala(d, pal, h, w, e, fase=(0., 0.)):
    """Repinta as mesmas curvas em outro tamanho, sem recalcular."""
    return compoe(d['curvas'], d['campos'], d['pal'], h, w, e, manchas=d['manchas'], tinta=d['tinta'], linhas=d['linhas'], opaco=d['opaco'], fase=fase, folga=M)

def lugar(x, y, e):
    """Canto do desenho no palco novo, em pixel inteiro, e a fase que sobra."""
    X, Y = np.floor(x * e + 1e-6), np.floor(y * e + 1e-6); return int(X), int(Y), (y * e - Y, x * e - X)

def chapado(im):
    """Parte dos pontos opacos que é cor chapada (vizinho igual). Baixo = pintura com textura, que pede outro caminho."""
    a = im.astype(int); op = a[..., 3] > 250; n = 0; t = 0
    for ax in (0, 1):
        b = np.roll(a, -1, ax); k = op & np.roll(op, -1, ax); t += k.sum(); n += (k & (np.abs(a - b).max(-1) <= 1)).sum()
    return float(n / max(t, 1))

def macio(im):
    """Quanto do desenho é mancha esfumada (de 0 a 1): meio transparente, com vizinhos quase iguais mas não iguais. Linha fina salta de um ponto ao outro; sombra chapada não muda."""
    a = im[..., 3].astype(int); m = (a > 20) & (a < 235); g = np.zeros(a.shape); n = np.zeros(a.shape)
    for ax in (0, 1):
        for s in (1, -1):
            d = np.abs(np.roll(a, s, ax) - a); g += d; n += d <= 2
    return float((m & (g / 4 < 38) & (n < 3)).sum() / max((a > 20).sum(), 1))
