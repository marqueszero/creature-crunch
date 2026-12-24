"""Assinatura: o desenho que o ampliador viu (RGB 4×, sobre fundo liso) volta à cor de 1996 e ganha a transparência do original.
assina(o, K, B) → RGBA premultiplicado 4× (float 0–1). o = peça de 1996 com a folga (RGBA 1×); K = o mesmo lugar ampliado; B = cor da folha.
Cada ponto novo é lido como mistura de duas coisas que existem ali em 1996: tinta, uma cor chapada (vidro é cor meio transparente) ou o vazio."""
import numpy as np
from scipy import ndimage as ndi
from PIL import Image
E = 4
PESO = np.array([1, 1, .5], np.float32)                     # o olho quase não vê diferença de azul
TINTA = np.array([0, 0, 0], np.float32)

def cores(o, B, extra=None, minimo=5):
    """Cores chapadas deste desenho, meio transparentes inclusive: [RGBA]."""
    a = o.astype(np.int32); h, w = a.shape[:2]; liso = np.zeros((h, w), np.int32)
    for ax in (0, 1):
        for s in (1, -1): liso += np.abs(np.roll(a, s, ax) - a).max(-1) <= 4
    vis = (a[..., 3] > 12); m = vis & (liso >= 3) & (a[..., :3].max(-1) > 40); q = a[m]; P = []
    while len(q) and len(P) < 40:
        k = (q // 6).astype(np.int64) @ np.array([1, 64, 4096, 262144]); u, n = np.unique(k, return_counts=True); c = np.median(q[k == u[n.argmax()]], 0); d = np.abs(q - c).max(-1) <= 9
        if d.sum() < minimo and n.max() < minimo: break
        P.append(np.median(q[d], 0) if d.any() else c); q = q[~d] if d.any() else q[k != u[n.argmax()]]
    for p in (extra if extra is not None else ()):             # cor da cena que aqui é miúda demais para ter chão: basta um ponto dela
        if (not len(P) or min(np.abs(np.array(P) - p).max(-1)) > 20) and (vis & (np.abs(a - p).max(-1) <= 14)).any(): P.append(np.array(p))
    return np.array(P, np.float32).reshape(-1, 4)

G = lambda m: np.repeat(np.repeat(m, E, 0), E, 1)

def projeta(K, A, F):
    """Quanto de F há em K, se K = A·(1−t) + F·t; e o que sobra."""
    d = F - A; n = (d * d).sum(-1); t = np.clip(((K - A) * d).sum(-1) / np.maximum(n, 1), 0, 1); return t, np.sqrt((((A + d * t[..., None]) - K) ** 2).sum(-1)), n

def tom(o, K, B):
    """Desenho pintado, sem cor chapada: a diferença de tom, medida em 1× e borrada, volta para o ampliado."""
    a = o[..., 3:].astype(np.float32) / 255; c = o[..., :3] * a + np.array(B, np.float32) * (1 - a); h, w = c.shape[:2]
    f = lambda z, t, m: np.stack([np.asarray(Image.fromarray(z[..., k].astype(np.float32)).resize(t, m)) for k in range(3)], -1)
    d = c - f(K, (w, h), Image.BOX); return np.clip(K + f(np.stack([ndi.gaussian_filter(d[..., k], 1.5) for k in range(3)], -1), (w * E, h * E), Image.BICUBIC), 0, 255)

def assina(o, K, B, pintado=False, paleta=None, lado=72, folga=9):
    """Em pedaços: cada um só pesa as cores que existem ali. A folga é maior que tudo o que um ponto consulta em volta."""
    if pintado: K = tom(o, K.astype(np.float32), B)
    P = np.zeros((0, 4), np.float32) if pintado else cores(o, B, paleta)
    h, w = o.shape[:2]; out = np.zeros((h * E, w * E, 4), np.float32)
    for y in range(0, h, lado):
        for x in range(0, w, lado):
            a, b, c, d = max(y - folga, 0), min(y + lado + folga, h), max(x - folga, 0), min(x + lado + folga, w); q = o[a:b, c:d]
            if not q[..., 3].any(): continue
            y1, x1 = min(y + lado, h), min(x + lado, w); r = pedaco(q, K[a * E:b * E, c * E:d * E], B, P); out[y * E:y1 * E, x * E:x1 * E] = r[(y - a) * E:(y1 - a) * E, (x - c) * E:(x1 - c) * E]
    return chapado(o, salpico(o, furinho(o, cheio(o, sem_poeira(o, out if pintado else matiz(o, palido(o, sem_folha(o, na_faixa(o, out), B))))))))

def coluna(o, K, m, B):
    """No disco, a primeira ou a última coluna de alguns recortes veio com vermelho e azul misturados em dose que muda de linha para linha: amarelo vira ciano.
    A soma dos dois e o verde não mudam com isso; a diferença volta do ponto vizinho que tem a mesma proporção. Vale para 1996 e para a mesma faixa do ampliado. m = folga, B = cor da folha."""
    H, W = o.shape[:2]
    if W - 2 * m < 3: return o, K
    B = np.array(B, np.float32)
    def volta(x, P):
        """x = cores (n, 3); P = candidatas (n, k, 3) → cor certa e quanto a proporção difere."""
        S, g = x[:, 0] + x[:, 2], x[:, 1]; Sp, gp, dp = P[..., 0] + P[..., 2], P[..., 1], P[..., 0] - P[..., 2]; e = np.maximum((P ** 2).sum(-1), 1); f = (Sp * S[:, None] + gp * g[:, None]) / np.maximum(Sp ** 2 + gp ** 2, 1)
        er = np.hypot(Sp * f - S[:, None], gp * f - g[:, None]) + 1e3 * (e < 40 ** 2); j = er.argmin(1); n = np.arange(len(x)); d = np.clip(dp[n, j] * f[n, j], -S, S); return np.stack([(S + d) / 2, g, (S - d) / 2], -1), er[n, j]
    for a, b, faixa, q in ((m, m + 1, np.s_[:(m + 1) * E], (m + 1) * E), (W - m - 1, W - m - 2, np.s_[(W - m - 1) * E:], (W - m - 1) * E)):
        x, y = o[:, a].astype(np.float32), o[:, b].astype(np.float32); L = np.arange(H); viz = np.stack([np.where((y[k, 3] > 200)[:, None], y[k, :3], 0) for k in (L, (L - 1).clip(0), (L + 1).clip(0, H - 1), (L - 2).clip(0), (L + 2).clip(0, H - 1))], 1)
        c, er = volta(x[:, :3], viz); suja = (x[:, 3] > 200) & (er < 16) & (np.abs(c - x[:, :3]).max(1) > 24); suja[:m] = suja[-m:] = False
        if suja.sum() < 2: continue
        o, K = o.copy(), K.copy(); o[suja, a, :3] = c[suja].round(); fora = np.s_[:, :m] if a == m else np.s_[:, -m:]; o[fora] = np.where((suja[:, None] & (o[fora][..., 3] > 0))[..., None], o[:, a][:, None], o[fora])
        perto = np.repeat(ndi.binary_dilation(suja, iterations=1), E); z = K[perto][:, faixa].astype(np.float32); n = z.shape[1]; ref = np.repeat(np.where((o[:, a, 3] > 200)[:, None], o[:, a, :3], 0), E, 0).astype(np.float32); T = np.arange(H * E)
        P = np.stack([ref[(T + k).clip(0, H * E - 1)] for k in (0, -E, E)], 1)[perto]; k = z.reshape(-1, 3); v, er = volta(k, np.repeat(P, n, 0)); bom = (er < 40) & (np.abs(k - B).max(1) > 60) & (np.repeat(P, n, 0).max((1, 2)) > 0); z = np.where(bom[:, None], v, k).reshape(z.shape); t = K[perto]; t[:, faixa] = z.clip(0, 255).round()
        l, r = t[:, q - 3].astype(np.float32), t[:, q + 2].astype(np.float32)
        for k in range(-2, 2): t[:, q + k] = np.where((np.abs(l - r).max(1) < 40)[:, None], l + (r - l) * (k + 3) / 5, t[:, q + k]).round()      # a emenda, onde os dois lados são a mesma cor
        K[perto] = t
    return o, K

def matiz(o, out):
    """Nenhum ponto ganha um tom que 1996 não tem ali: a diferença entre os canais fica na faixa dos vizinhos (olho azulado, estilhaço cinza com miolo laranja). A luz do ponto não muda."""
    a = np.maximum(out[..., 3:], 1e-3); c = out[..., :3] / a; f = o[..., 3:].astype(np.float32) / 255; z = o[..., :3].astype(np.float32) / 255 * (f > .08); H, W = c.shape[:2]
    luz = c @ np.array([.3, .59, .11], np.float32); D = []; mexe = np.zeros((H, W), bool)
    for k, q in ((0, 1), (2, 1), (0, 2)):
        d = z[..., k] - z[..., q]; lo, hi = (np.asarray(Image.fromarray(g(d, 3)).resize((W, H), Image.BILINEAR)) for g in (ndi.minimum_filter, ndi.maximum_filter)); e = c[..., k] - c[..., q]; n = np.clip(e, np.minimum(lo, 0) - .06, np.maximum(hi, 0) + .06); D.append(n); mexe |= np.abs(n - e) > .02
    mexe &= out[..., 3] > .05
    if mexe.any():
        rg, bg = D[0], D[1]; e = rg - bg; n = np.clip(e, D[2] - .02, D[2] + .02); rg = rg + (n - e) / 2; bg = bg - (n - e) / 2; g = luz - .3 * rg - .11 * bg; v = np.clip(np.stack([g + rg, g, g + bg], -1), 0, 1); out[..., :3] = np.where(mexe[..., None], v * a, out[..., :3])
        # tom muito errado num vão, onde 1996 é quase vazio: é a folha que apareceu misturada (entre os canos da bicicleta); fica a transparência de 1996, em tinta
        k = mexe & (np.abs(v - c).max(-1) > .16) & (luz > .3) & (out[..., 3] > .5)
        if k.any():
            al = np.asarray(Image.fromarray(o[..., 3]).resize((W, H), Image.BICUBIC), np.float32) / 255; k &= (al < .8) & ~G((f[..., 0] > .12) & (o[..., :3].max(-1) > 90))      # risco claro meio transparente (o fio verde do laboratório) é cor, não folha
            if k.any(): L, n = ndi.label(k); t = np.bincount(L.ravel()); t[0] = 0; k = ndi.binary_dilation((t >= 4)[L], iterations=1) & (luz > .2) & (al < .85); out[k, :3] = 0; out[k, 3] = np.minimum(out[..., 3], al)[k]
    return out

def salpico(o, out):
    """Pontinhos escuros soltos num esfumado: em 1996 a área é lisa ou quase, sem tinta por perto. O ponto miúdo mais escuro que tudo em volta em 1996 sobe até esse tom; risco fino, que é comprido, fica."""
    c = o[..., :3].astype(np.float32) / 255; l = c.max(-1); zona = G((ndi.minimum_filter(l, 3) > .3) & (ndi.minimum_filter(o[..., 3], 3) > 250)); a = out[..., 3]; v = out[..., :3].max(-1)
    k = zona & (a > .9) & (v < G(ndi.minimum_filter(l, 3)) - .04)
    if not k.any(): return out
    L, n = ndi.label(k, np.ones((3, 3))); t = np.bincount(L.ravel()); S = ndi.find_objects(L); m = np.zeros(n + 1, bool)
    for i, b in enumerate(S, 1): m[i] = t[i] <= 24 and max(b[0].stop - b[0].start, b[1].stop - b[1].start) <= 7
    esc = v < .62 * ndi.maximum_filter(v, 9); viz = ndi.maximum_filter(L, 5); preso = np.unique(viz[esc & (L == 0)]); m[preso] = False       # ponta de risco: encosta em tinta de verdade
    if m.any():                                             # em 1996 há traço ali (o ponto destoa da mediana em volta): não é poeira
        r = np.abs(o[..., :3].astype(np.float32) - np.stack([ndi.median_filter(o[..., q], 5) for q in range(3)], -1)).max(-1); m &= np.bincount(L.ravel(), G(ndi.maximum_filter(r, 3)).ravel(), n + 1) / np.maximum(t, 1) < 16
    if m.any():                                             # risco fino que veio picotado: pontinhos em fila ficam
        F, q = ndi.label(ndi.binary_dilation(k, np.ones((3, 3)), iterations=3)); f = np.where(k, F, 0)
        for i, b in enumerate(ndi.find_objects(F), 1):
            y, x = np.nonzero(f[b] == i)
            if len(y) < 6: continue
            e = np.linalg.eigvalsh(np.cov(np.stack([y, x]).astype(float)))
            if e[1] > 16 and e[0] < max(1.6, .02 * e[1]): m[np.unique(L[b][f[b] == i])] = False
    k = ndi.binary_dilation(m[L], iterations=1) & zona
    if k.any(): ij = ndi.distance_transform_edt(k, return_distances=False, return_indices=True); out[k] = out[ij[0], ij[1]][k]
    return out

def teto(im, u, m):
    """Desenho esfumado (pintura.sobe, folga m): ali o ponto meio transparente pega a cor do cheio mais perto, e junto de um brilho nascia um laço claro. A luz não passa da maior que 1996 tem em volta."""
    l = np.pad(im[..., :3].max(-1) * (im[..., 3] / np.float32(255)), m, mode='edge').astype(np.float32); H, W = u.shape[:2]; c = np.asarray(Image.fromarray(ndi.maximum_filter(l, 3)).resize((W, H), Image.BILINEAR)) + 5
    u = u.copy(); v = u[..., :3].max(-1) * u[..., 3] / 255; u[..., :3] = u[..., :3] * np.minimum(1, c / np.maximum(v, 1))[..., None]; return u

def furinho(o, out):
    """Furo miúdo e fechado onde 1996 é cheio: entra por baixo a cor que 1996 tem naquele ponto (a do vizinho virava um pingo claro no contorno)."""
    L, n = ndi.label(out[..., 3] < .7)
    if n:
        t = np.bincount(L.ravel()); al = np.bincount(L.ravel(), G(o[..., 3].astype(np.float32) / 255).ravel()) / np.maximum(t, 1); k = (t < 48) & (al > .7); k[0] = False; m = ndi.binary_dilation(k[L], iterations=2) & (out[..., 3] < .97)
        if m.any():
            H, W = m.shape; f = o[..., 3:].astype(np.float32) / 255; r = lambda z: np.asarray(Image.fromarray(z.astype(np.float32)).resize((W, H), Image.BILINEAR)); b = r(f[..., 0])[m]; c = np.stack([r(o[..., q] / 255 * f[..., 0])[m] for q in range(3)], 1) / np.maximum(b, .05)[:, None]
            a = out[m]; g = 1 - a[:, 3:]; out[m] = np.column_stack([a[:, :3] + c.clip(0, 1) * g, np.ones(len(a), np.float32)])
    return out

def cheio(o, out):
    """Onde o ponto de 1996 e os vizinhos são opacos, o novo é opaco: a cor de 1996 entra por baixo do que ficou meio transparente."""
    a = o[..., 3]; bom = (a > 250) | ((a > 90) & (o[..., :3].max(-1) < 60)); m = G((a > 250) & ndi.minimum_filter(bom, 3)) & (out[..., 3] < .995)      # vizinho pode ser beira de contorno, não vidro
    if m.any():
        H, W = m.shape; c = np.asarray(Image.fromarray(o[..., :3]).resize((W, H), Image.BILINEAR), np.float32)[m] / 255; a = out[m]; f = 1 - a[:, 3:]; out[m] = np.column_stack([a[:, :3] + c * f, np.ones(len(a), np.float32)])
    return out

def sem_folha(o, out, B):
    """Resto da cor da folha misturado num vão fino: se em 1996 não há nada desse tom ali, é traço."""
    b = np.array(B, np.float32); b = b / b.max()
    if b.min() > .7: return out
    c = o[..., :3].astype(np.float32); m = c.max(-1); tem = (o[..., 3] > 20) & (m > 40) & (np.abs(c / np.maximum(m, 1)[..., None] - b).max(-1) < .42)
    beira = ndi.minimum_filter(o[..., 3], 5) < 230       # só junto do vazio: longe dele, o tom é do desenho (veia do pôster, cérebro)
    a = out[..., 3]; mx = out[..., :3].max(-1); k = (a > .5) & (mx > .42 * a) & (np.abs(out[..., :3] / np.maximum(mx, 1e-3)[..., None] - b).max(-1) < .34) & (1 - out[..., :3].min(-1) / np.maximum(mx, 1e-3) > .5 * (1 - b.min())) & G(beira & ~ndi.maximum_filter(tem, 3) & ~((o[..., 3] > 200) & (m > 90) & ~ndi.maximum_filter((o[..., 3] > 90) & (m < 90), 3)))      # cheio e sem tinta por perto é desenho claro (arabesco da capa); cinza puxado para a folha é pneu, não folha
    if k.any():                                             # mancha de verdade, não ponto de beira: fica com a transparência de 1996, em tinta
        L, n = ndi.label(k); t = np.bincount(L.ravel()); t[0] = 0; k = ndi.binary_dilation((t >= 10)[L], iterations=2) & (mx > .1); H, W = k.shape
        al = np.asarray(Image.fromarray(o[..., 3]).resize((W, H), Image.BICUBIC), np.float32) / 255; out[k, :3] = 0; out[k, 3] = np.minimum(out[..., 3], al)[k]
    return out

def na_faixa(o, out):
    """Onde não há tinta nem vazio por perto, a cor nova fica na faixa que 1996 tem em volta: o ampliador aviva veia e sombra fina."""
    c = o[..., :3].astype(np.float32) / 255; m = G((ndi.minimum_filter(c.max(-1), 3) > .32) & (ndi.minimum_filter(o[..., 3], 3) > 250))
    if m.any():
        croma = lambda z: (z.max(-1) - z.min(-1)) / np.maximum(z.max(-1), .05)
        m &= croma(out[..., :3]) > G(ndi.maximum_filter(croma(c), 3)) + .06
        for k in range(3): out[..., k] = np.where(m, np.clip(out[..., k], G(ndi.minimum_filter(c[..., k], 3)) - .04, G(ndi.maximum_filter(c[..., k], 3)) + .04), out[..., k])
    return out

def palido(o, out):
    """Olho miúdo: o ampliador clareia para branco o que em 1996 é cor pálida (amarelo do olho). Vale o tom do ponto de 1996 mais parecido ali em volta."""
    c = o[..., :3].astype(np.float32); m = c.max(-1); T = c / np.maximum(m, 1)[..., None]; serve = (o[..., 3] > 200) & (m > 105) & (T.min(-1) > .45); H, W = out.shape[:2]
    a = out[..., 3]; mx = out[..., :3].max(-1); y, x = np.nonzero((a > .6) & (mx > .4 * a) & (out[..., :3].min(-1) > .8 * mx))
    if not len(y): return out
    n = out[y, x, :3] / mx[y, x][:, None]; best = np.full(len(y), 9., np.float32); t = np.zeros_like(n); h, w = m.shape
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            yy, xx = np.clip(y // E + dy, 0, h - 1), np.clip(x // E + dx, 0, w - 1); d = np.abs(T[yy, xx] - n).max(-1); k = serve[yy, xx] & (d < best); best[k] = d[k]; t[k] = T[yy, xx][k]
    k = (best > .06) & (best < 1); out[y[k], x[k], :3] = t[k] * mx[y[k], x[k]][:, None]; return out

def chapado(o, out):
    """Onde 1996 é chapado em 5×5 pontos, vale a cor e a transparência de 1996. O erro (duas cores vizinhas juntadas numa só, vidro lido como cor da folha) é medido ali e corrigido até o contorno em volta, só nos pontos que têm a mesma cor errada."""
    a = o.astype(np.int32); df = np.zeros(a.shape[:2], np.int32)
    for c in range(4): df = np.maximum(df, ndi.maximum_filter(a[..., c], 3) - ndi.minimum_filter(a[..., c], 3))
    F = ndi.minimum_filter(df <= 8, 3) & (o[..., 3] > 64)      # abaixo disso é sujeira do disco, não vidro
    q = o.astype(np.float32) / 255; q[..., :3] *= q[..., 3:]; h, w = F.shape; tem = out.reshape(h, E, w, E, 4).mean((1, 3)); d = q - tem
    F |= (df <= 12) & (q[..., 3] > .25) & (np.abs(d[..., 3]) > .25)      # vidro furado num vão estreito: bastam 3×3
    if not F.any(): return out
    ruim = F & (np.abs(d).max(-1) > np.where(q[..., :3].max(-1) > .4, 3.5, 6.5) / 255)
    L, n = ndi.label(ruim, np.ones((3, 3)))
    if not n: return out
    t = np.bincount(L.ravel()); t[0] = 0; ruim = (t >= 6)[L]
    if not ruim.any(): return out
    dist, (iy, ix) = ndi.distance_transform_edt(~F, return_indices=True); vale = ruim[iy, ix] & (dist <= 5); al = q[..., 3]; vale &= (np.abs(d[iy, ix, 3]) < .06) | (np.abs(al - al[iy, ix]) < .2)
    v = G(vale); w0 = G(tem[iy, ix]); dd = G(d[iy, ix]); s = np.clip(1.25 - np.abs(out - w0).max(-1) / .2, 0, 1) * v
    r = out + dd * s[..., None]; r = np.clip(r, 0, 1); r[..., :3] = np.minimum(r[..., :3], r[..., 3:]); return r.astype(np.float32)

def sem_poeira(o, out):
    # poeira solta: mancha de tinta que não cobre nada que exista em 1996 naquele lugar
    al = G(o[..., 3].astype(np.float32) / 255); L, n = ndi.label(out[..., 3] > .02, np.ones((3, 3)))
    if n: t = np.maximum(np.bincount(L.ravel()), 1); some = np.bincount(L.ravel(), al.ravel()) < .25 * np.bincount(L.ravel(), out[..., 3].ravel()) + .02 * t; some[0] = True; out[some[L]] = 0
    return out

def pedaco(o, K, B, P):
    B = np.array(B, np.float32); K = K.astype(np.float32); H, W = K.shape[:2]; al = o[..., 3].astype(np.float32) / 255
    a = o.astype(np.int32); ali = [np.abs(a - p).max(-1) <= 14 for p in P]; usa = [k for k, m in enumerate(ali) if m.any()]; P = P[usa]; perto = [ndi.binary_dilation(ali[k], np.ones((3, 3))) for k in usa]
    S = P[:, :3] * P[:, 3:] / 255 + B * (1 - P[:, 3:] / 255); n = len(P)
    # chão liso do ampliado: pouca variação em volta
    g = np.zeros((H, W), np.float32)
    for k in range(3): g = np.maximum(g, ndi.maximum_filter(K[..., k], 3) - ndi.minimum_filter(K[..., k], 3))
    liso = g < 14
    vazio1 = ndi.binary_dilation(al < .3, np.ones((3, 3))); rot = np.full((H, W), -1, np.int16); best = np.full((H, W), 26., np.float32)   # 0 = vazio, k+1 = cor k
    cavo = ndi.minimum_filter(al, 3) < .9; cheio1 = G(al > .6); tem_tinta = ndi.minimum_filter(np.where(al > .2, o[..., :3].max(-1), 255), 5) < 90   # onde 1996 tem ponto escuro por perto
    for k in range(-1, n):
        d = np.sqrt((((K - (B if k < 0 else S[k])) * PESO) ** 2).sum(-1)); m = (liso | (d < (22 if k < 0 else 13))) & (~cheio1 | (d < 8) if k < 0 else True) & G(vazio1 if k < 0 else perto[k]) & (d < best); rot[m] = k + 1; best[m] = d[m]
    # poeira do ampliador: onde o original é liso em volta, a cor é a de 1996, seja o que for que ele viu ali
    df = np.zeros(al.shape, np.int32)
    for c in range(4): df = np.maximum(df, ndi.maximum_filter(a[..., c], 3) - ndi.minimum_filter(a[..., c], 3))
    chao = df <= 8; bem = ndi.minimum_filter(chao, 3) & (al > .02)
    if n:                                                   # duas cores parecidas: vale a que está mais perto deste ponto
        dp = np.stack([np.abs(a - p).max(-1) for p in P]); qual = dp.argmin(0); serve = dp.min(0) <= 10
        # num chão contínuo, a cor que mais aparece em volta: meio tom de ruído do disco não vira mancha
        votos = np.stack([ndi.uniform_filter((serve & (qual == k)).astype(np.float32), 9) for k in range(n)]); votos[dp > 14] = -1; qual = votos.argmax(0); serve &= votos.max(0) > 0
        q = G(qual); m = G(serve & chao); m = (m & (np.sqrt((((K - S[q]) * PESO) ** 2).sum(-1)) < 60)) | G(serve & bem); rot[m] = q[m] + 1
    rot[G(ndi.binary_erosion(al < .004, np.ones((5, 5)), border_value=1))] = 0
    # migalha não é chão
    for k in range(n + 1):
        L, q = ndi.label(rot == k)
        if q: t = np.bincount(L.ravel()); rot[(t[L] < 5) & (L > 0)] = -1
    if (rot < 0).all(): rot[0, 0] = 0
    # tom: cada mancha lisa anda até a cor exata de 1996, e leva junto a beira dela
    alvo = np.vstack([B[None], S]); lido = rot >= 0; ij = ndi.distance_transform_edt(~lido, return_distances=False, return_indices=True); R = rot[ij[0], ij[1]]
    desvio = np.zeros_like(K); m = ndi.binary_dilation(lido, iterations=1); desvio[lido] = alvo[rot[lido]] - K[lido]
    peso = lido.astype(np.float32); s = ndi.gaussian_filter(peso, 3); suave = np.stack([ndi.gaussian_filter(desvio[..., k], 3) for k in range(3)], -1) / np.maximum(s, .02)[..., None]
    claro = np.clip(K.max(-1) / 90, 0, 1)[..., None]; C = np.where(lido[..., None], alvo[R], np.clip(K + suave * claro, 0, 255))
    C = np.clip((C - 6) * 255 / 249, 0, 255) * (C.max(-1, keepdims=True) < 60) + C * (C.max(-1, keepdims=True) >= 60)
    out = np.dstack([C / 255, np.ones((H, W), np.float32)])
    # onde há vazio ou vidro por perto, a transparência
    Q = np.vstack([[0, 0, 0, 0], np.column_stack([P[:, :3] * P[:, 3:] / 255, P[:, 3:]])]).astype(np.float32) / 255   # premultiplicado
    transp = Q[:, 3] < .985; toca = ndi.binary_dilation(transp[R], iterations=7) | G(al < .985)
    y, x = np.nonzero(toca)
    if len(y):
        Kp = C[y, x]; r0 = R[y, x]; fig = [(r0, None)]; outros = np.unique(R[toca]); D = {}
        for k in outros: D[k] = ndi.distance_transform_edt(R != k)[y, x] if (R != k).any() else np.zeros(len(y))
        # segunda cor mais perto: para a beira sem contorno
        seg = np.full(len(y), 0); ds = np.full(len(y), 1e9)
        for k in outros: m = (k != r0) & (D[k] < ds); seg[m] = k; ds[m] = D[k][m]
        tem2 = ds < 9
        # cor própria de 1996 no ponto mais cheio ali perto: risco fino de cor, que não chega a ter chão
        am = ndi.maximum_filter(al, 3); idx = np.arange(al.size).reshape(al.shape); w = al * 1000 + 0; best1 = np.full(al.shape, -1.); de = np.zeros(al.shape, int)
        for dy in (0, -1, 1):
            for dx in (0, -1, 1): v = np.roll(w, (dy, dx), (0, 1)) - 60 * (abs(dx) + abs(dy)); m = v > best1; best1[m] = v[m]; de[m] = np.roll(idx, (dy, dx), (0, 1))[m]
        prop = o[..., :3].reshape(-1, 3)[de].astype(np.float32)[y // E, x // E]; cheio = am[y // E, x // E]
        z = np.zeros(4, np.float32); preto = np.array([0, 0, 0, 1], np.float32)
        res = np.full(len(y), 1e9, np.float32); sai = np.zeros((len(y), 4), np.float32)
        dentro = Q[r0, 3] > .985; risco = ndi.maximum_filter((C.max(-1) < 75).astype(np.uint8), 7)[y, x] > 0; vaz = np.min([D[k] for k in outros if Q[k, 3] <= .985] or [np.full(len(y), 99.)], 0); longe0 = dentro & (risco | (vaz > 4.5))   # do lado de dentro do contorno
        def tenta(A, qa, F, qf, vale, custo=0.):
            if (np.min(qa[..., 3]) < .985 or np.min(qf[..., 3]) < .985): vale = vale & ~(longe0 & ((qa[..., 3] < .985) | (qf[..., 3] < .985)))
            t, e, nn = projeta(Kp, A, F); e = e + custo; m = vale & (e < res) & (nn > 25 ** 2); res[m] = e[m]; t = t[:, None]; sai[m] = (qa * (1 - t) + qf * t)[m]
        tt = np.where(tem_tinta[y // E, x // E], 0., 60.).astype(np.float32)
        tenta(alvo[r0], Q[r0], TINTA, preto, np.ones(len(y), bool), tt)
        tenta(alvo[seg], Q[seg], TINTA, preto, tem2 & (ds < 6), 10. + tt)
        tenta(alvo[r0], Q[r0], alvo[seg], Q[seg], tem2, 3.)
        perto0 = D[0] < 9 if 0 in D else np.zeros(len(y), bool)
        tenta(np.broadcast_to(B, Kp.shape), z[None], prop, np.column_stack([prop / 255, np.ones(len(y), np.float32)]), perto0 & (cheio > .15), 14.)
        # buraco pequeno (vão entre mão e corpo): a cor da folha aparece ali; é vazio, por mais que esteja do lado de dentro do contorno
        t, e, _ = projeta(K[y, x], B, TINTA); e = e + 12 + 25 * (t > .75); m = (e < res) & (cavo[y // E, x // E]); res[m] = e[m]; t = np.where(t < .12, 0, t); sai[m] = (preto * t[:, None])[m]
        # nada explica: a cor do ampliado com a transparência de 1996 alisada
        ruim = (res > 48) & ~longe0; m = (res > 48) & longe0; sai[m] = np.column_stack([Kp / 255, np.ones(len(y), np.float32)])[m]
        if ruim.any():
            liso_a = np.asarray(Image.fromarray(al).resize((W, H), Image.BICUBIC))[y, x].clip(0, 1); a = np.clip((liso_a - .5) * 1.8 + .5, 0, 1); a = np.where(cheio > .97, a, liso_a)[:, None]
            cor = np.clip((Kp - B * (1 - a)) / np.maximum(a, .25), 0, 255) / 255; sai[ruim] = np.column_stack([cor * a, a])[ruim]
        opaco = (sai[:, 3] > .985); v = sai.copy(); v[opaco] = np.column_stack([Kp / 255, np.ones(len(y), np.float32)])[opaco]; out[y, x] = v
    # nada nasce longe do que existe em 1996
    longe = G(ndi.maximum_filter(al, 3) < .06); out[longe] = 0
    return out

def leva(u, h, w, m, e, fase=(0., 0.)):
    """4× com folga m → escala e, com o canto caindo `fase` (y, x) depois do começo do pixel. Devolve RGBA 8 bits.
    A cor se divide pelo alfa sem corte: a ampliação passa de 1 na beira, e dividir pelo cortado deixava ali um fio 3% mais claro (23/12)."""
    H, L = int(np.ceil(h * e + fase[0] - 1e-6)), int(np.ceil(w * e + fase[1] - 1e-6)); s = E / e; x0, y0 = m * E - fase[1] * s, m * E - fase[0] * s; cx = (x0, y0, x0 + L * s, y0 + H * s)
    r = np.stack([np.asarray(Image.fromarray(u[..., k].astype(np.float32)).resize((L, H), Image.LANCZOS if e >= 4 else Image.BICUBIC, box=cx)) for k in range(4)], -1)
    a = np.clip(r[..., 3:], 0, 1); a = np.where(a > .985, 1, np.where(a < .012, 0, a)); c = np.where(a > 0, np.clip(r[..., :3] / np.maximum(r[..., 3:], 1e-3), 0, 1), 0); return (np.dstack([c, a]) * 255).round().astype(np.uint8)

if __name__ == '__main__':                                  # prova numa folha: amplo_assina.py FOLHA(.png/.json) AMPLIADA.png SAIDA.png  → sobre xadrez de sala
    import sys, json, time
    f, amp, sai = sys.argv[1:4]; J = json.load(open(f[:-4] + '.json')); from amplo_folhas import moldura, M; import desenha; pal = desenha.paleta_cena(J['cena'])
    K = np.asarray(Image.open(amp).convert('RGB')); H, W = K.shape[:2]; h, w = H // 4, W // 4
    fundo = np.zeros((int(H * 1.125), int(W * 1.125), 4), np.uint8); fundo[:] = (190, 60, 30, 255); fundo[:, ::1][:, (np.arange(fundo.shape[1]) // 60) % 2 == 0] = (60, 60, 50, 255); o = Image.fromarray(fundo); t = time.time()
    for i, (X, Y, L, A) in J['pecas'].items():
        z = moldura(J['cena'], int(i))[0]; u = assina(z, K[Y * 4:(Y + A) * 4, X * 4:(X + L) * 4], J['cor'], paleta=pal); r = leva(u, A - 2 * M, L - 2 * M, M, 4.5, ((Y * 4.5) % 1, (X * 4.5) % 1)); o.alpha_composite(Image.fromarray(r), (int((X + M) * 4.5), int((Y + M) * 4.5)))
    o.convert('RGB').save(sai); print(len(J['pecas']), 'desenhos', round(time.time() - t, 1), 's')
