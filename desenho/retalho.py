"""Synthesize paint from neighboring patches of the same frame, cutting seams along the least visible path."""
import numpy as np

def _corte(e):
    """Find the minimum-error path from top to bottom. Return a mask set to 1 before the cut on
    the already painted side."""
    h, w = e.shape; c = e.copy()
    for y in range(1, h):
        a = c[y - 1]; c[y] += np.minimum(np.minimum(np.r_[np.inf, a[:-1]], a), np.r_[a[1:], np.inf])
    j = int(c[-1].argmin()); m = np.zeros((h, w), np.float32)
    for y in range(h - 1, -1, -1):
        m[y, :j] = 1; m[y, j] = .5
        if y: k = max(j - 1, 0); j = k + int(c[y - 1, k:j + 2].argmin())
    return m

def tece(fonte, valido, largura, P=66, O=22, alcance_y=130, alcance_x=None, semente=1, borda=True, tenta=500, anota=None):
    """Extend fonte (source) rightward by largura pixels at the same height. valido marks
    allowed sample locations."""
    r = np.random.default_rng(semente); H, W = fonte.shape[:2]; f = fonte.astype(np.float32)
    S = P - O; ny = int(np.ceil((H - O) / S)); nx = int(np.ceil(largura / S)) + 1
    HH = ny * S + O; tela = np.zeros((HH, O + nx * S + O, 3), np.float32); tem = np.zeros(tela.shape[:2], bool)
    if borda: tela[:H, :O] = f[:, W - O:]; tem[:H, :O] = valido[:, W - O:]
    # patch origins with fully valid interiors
    I = np.pad(np.cumsum(np.cumsum(valido.astype(np.int64), 0), 1), ((1, 0), (1, 0)))
    ok = (I[P:, P:] - I[:-P, P:] - I[P:, :-P] + I[:-P, :-P]) >= P * P * .999
    Y, X = np.nonzero(ok)
    if alcance_x: k = X >= W - alcance_x; Y, X = Y[k], X[k]
    if not len(Y): raise ValueError('sem retalho válido')
    usados = []
    for i in range(nx):
        for j in range(ny):
            y, x = j * S, i * S; d = np.abs(Y - y); k = np.nonzero(d <= max(alcance_y, d.min() + 40))[0]; k = r.choice(k, min(tenta, len(k)), False)
            alvo = tela[y:y + P, x:x + P]; t = tem[y:y + P, x:x + P][..., None]; n = t.sum()
            gasto = np.zeros(len(k))                         # avoid visible repetition by penalizing patches used nearby
            if usados: u = np.array(usados[-160:]); gasto = 900. * ((np.abs(Y[k][:, None] - u[:, 0]) < P * .6) & (np.abs(X[k][:, None] - u[:, 1]) < P * .6)).sum(1)
            if n: e = gasto + np.array([(((f[Y[q]:Y[q] + P, X[q]:X[q] + P] - alvo) ** 2) * t).sum() for q in k]) / n + (d[k] / 12.) ** 2; q = r.choice(k[e <= e.min() * 1.12 + 1])
            else: q = r.choice(k)
            usados.append((Y[q], X[q]))
            if anota is not None: anota.append((j, i, int(Y[q]), int(X[q])))
            g = f[Y[q]:Y[q] + P, X[q]:X[q] + P]; dif = ((g - alvo) ** 2).sum(-1); velho = np.zeros((P, P), np.float32)
            if t[:, :O].all(): velho[:, :O] = _corte(dif[:, :O])
            elif t[:, :O].any(): velho[:, :O] = np.where(t[:, :O, 0], np.linspace(1, 0, O), 0)
            if j: velho[:O] = np.maximum(velho[:O], _corte(dif[:O].T).T)
            m = (velho * t[..., 0])[..., None]; alvo[:] = alvo * m + g * (1 - m); tem[y:y + P, x:x + P] = True
    return tela[:H, O:O + largura]
