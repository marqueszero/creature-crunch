"""Rosto miúdo que muda de traço a cada quadro: o pedaço (nariz, boca) de um quadro que saiu bem é assentado nos vizinhos, com o lugar, o tamanho e a inclinação que mais se parecem com os pontos de 1996 daquele quadro.
O resultado fica em amplo_rostos.py, que o amplo_mao.retoca cola por cima; é preciso remontar a cena depois.
Uso: amplo_transplante.py FOLHAS AMPLIADAS CENA --regua SAIDA.png i …            1996 e o novo com régua, para escrever as caixas de PEDIDOS
     amplo_transplante.py FOLHAS AMPLIADAS CENA SAIDA.jpg [--grava]              faz os PEDIDOS da cena: 1996 | antes | agora"""
import sys, os, io, base64, pprint
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi, optimize
from amplo_folhas import M
import amplo_pacote, amplo_assina, amplo_mao, desenha
E = 4
AQUI = os.path.dirname(os.path.abspath(__file__))

# cena: [(alvos, {doador: [linha do corte, contorno do pedaço], em pontos de 1996 no canto do doador; abaixo do corte o contorno do alvo não muda})]
L248 = [51.3, (10.4, 51.6), (11, 48.4), (12.5, 47.8), (15.6, 48), (17, 50.6), (24.6, 51.2), (24.7, 54.9), (19, 55.3), (13, 55.2), (11, 53.8)]
L249 = [53.2, (10.3, 54), (11.3, 50.6), (13.2, 50.1), (17.6, 50.2), (18.5, 52.6), (25.6, 53.4), (25.8, 57.3), (20, 58), (13.5, 57.8), (11, 56.6)]
L252 = [52.4, (10.2, 53), (11.9, 49.4), (13.5, 48.9), (17.4, 49.2), (18.2, 51.8), (25.8, 52.4), (25.9, 55.9), (20, 56.5), (13.2, 56.4), (11, 55)]
A31 = [0, (13, 44.5), (13.6, 43.4), (19.3, 42.9), (19.6, 41.2), (24, 41.2), (24.3, 42.9), (29.6, 43.2), (28.6, 47.6), (22, 48.4), (14.6, 47.9)]
A38 = [68.4, (34.3, 68), (43.5, 67.4), (44.3, 64), (49.4, 63.2), (51.3, 64), (51.6, 67.5), (53.9, 69.2), (53.3, 71.8), (47, 72.4), (34.6, 72.3)]
A103 = [99, (6.8, 30.6), (15.4, 30.2), (15.6, 32.4), (14, 34.6), (17.7, 35.3), (17.6, 38), (11.5, 38.4), (8.4, 37.2), (6.8, 34.6)]
A367 = [51.2, (4.2, 51), (6.6, 49.9), (6.2, 47.2), (9.5, 46.4), (12.8, 46.6), (13.3, 48.9), (17, 50), (19.6, 51.5), (19.6, 56.2), (17, 55.4), (12, 53.6), (6.5, 54.4), (4.4, 53)]
B280 = [39.6, (34.4, 42.4), (34.6, 40.6), (37.5, 39.4), (40.4, 39.3), (40.6, 36.2), (44.6, 35.8), (45.4, 37.4), (45.2, 40), (46.4, 40.6), (45.6, 42), (39, 42.4)]
B126 = [99, (8, 30.4), (16.4, 30), (15.4, 32), (13.8, 33.4), (14.2, 34.6), (17.4, 35.6), (17.3, 38), (12, 37.6), (8.6, 37.4), (7.6, 34)]
B392 = [99, (23.5, 31.4), (28.5, 31), (28.8, 34.8), (29.2, 36), (24, 37), (20.2, 37.5), (20, 35.4), (24, 34.8)]
B550 = [99, (10.3, 64.6), (11.5, 63.9), (14.5, 64), (17.6, 65.2), (17.9, 67.6), (16, 68.6), (13, 68.6), (11.5, 67.2)]
F136 = [62.4, (15.8, 58.6), (19, 58), (22.2, 59), (22.2, 62), (20.5, 62.8), (23.8, 62.4), (28.6, 64), (28.6, 66), (24.6, 67.4), (19, 65.6), (14.6, 63.6), (14.4, 62), (17, 61.9)]
PERTO = {('Lab', 246): (.9, 0)}      # onde a procura larga se engana: (dx, dy) a partir do doador
PEDIDOS = {'Lab': [((240, 241, 242, 243, 244, 245, 250, 251, 253, 254), {252: L252}), ((246, 247), {248: L248})],
           'Hall 1': [((22, 23, 24, 25, 26, 27, 28, 29, 30), {31: A31}), ((33, 34, 35, 36, 37), {38: A38}), ((102, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113), {103: A103}), ((358, 360, 363, 364, 365, 366, 368, 370, 371), {367: A367})],
           'Hall 2': [((279, 281, 283, 284, 285, 286), {280: B280}), ((125, 127, 128, 129, 130, 131, 132, 133), {126: B126}), ((529, 531, 534, 535, 536, 537, 539, 541, 542), {538: A367}), ((391,), {392: B392}), ((549,), {550: B550})],
           'Hall 3': [(tuple(range(97, 107)), {('Hall 1', 31): A31}), ((108, 109, 110, 111, 112, 113), {('Hall 1', 38): A38}), ((219, 221, 222, 223, 224, 225, 226, 227), {('Hall 2', 126): B126}), ((166,), {('Hall 2', 392): B392})],
           'Bedroom': [((137, 141), {136: F136})]}


def pega(c, fol, amp, L, cru=False):
    """{desenho: (o, u)}: 1996 com folga e o novo 4× premultiplicado com folga, já com a mão (cru = sem o transplante)."""
    S = {}; velho = dict(amplo_mao.amplo_rostos.ROSTOS)
    if cru: amplo_mao.amplo_rostos.ROSTOS.clear()
    for _, i, o, K, cor, *_ in amplo_pacote.tarefas(c, fol, amp, {i: {} for i in range(9999)}, set(L)):
        im = o[M:-M, M:-M]; ch = desenha.chapado(im); u = amplo_assina.assina(o, K, cor, ch < .16 and (im[..., 3] > 250).sum() > 5000, desenha.paleta_cena(c)); S[i] = o, amplo_mao.retoca(c, i, u, o).astype(np.float32)
    amplo_mao.amplo_rostos.ROSTOS.update(velho); return S


def sobre(u, F=(150, 170, 150)):
    return ((u[..., :3] + (1 - u[..., 3:]) * np.array(F, np.float32) / 255) * 255).clip(0, 255).astype(np.uint8)


def premul(o):
    z = o.astype(np.float32) / 255; z[..., :3] *= z[..., 3:]; return z


def mascara(P, forma, macio=1.5):
    im = Image.new('L', forma[::-1]); ImageDraw.Draw(im).polygon([((x + M) * E, (y + M) * E) for x, y in P], 255); return ndi.gaussian_filter(np.asarray(im, np.float32) / 255, macio)


def leva(z, p, c0, forma, ordem=1, canto=(0, 0)):
    """z (4×) levado para o alvo: p = (dx, dy, tamanho, giro), em pontos de 1996, em volta de c0 (doador); canto = (y, x) da janela, em pontos com folga."""
    dx, dy, s, g = p; co, si = np.cos(g) / s, np.sin(g) / s; A = np.array([[co, -si], [si, co]]); c = np.array([(c0[1] + M) * E, (c0[0] + M) * E]) - .5; d = np.array([dy, dx]) * E; off = c - A @ (c + d) + A @ (np.array(canto) * E)
    return np.stack([ndi.affine_transform(z[..., k], A, off, forma, order=ordem, mode='constant') for k in range(z.shape[2])], -1) if z.ndim == 3 else ndi.affine_transform(z, A, off, forma, order=ordem, mode='constant')


def assenta(od, ud, P, oa, ua, perto=None):
    """(erro, p, pedaço 4× do alvo, máscara). Procura larga nos pontos de 1996, depois o ajuste fino com o novo."""
    P = np.array(P, float); c0 = (P.min(0) + P.max(0)) / 2; m4 = mascara(P, ud.shape[:2]); a = premul(oa); H, W = a.shape[:2]; d1 = premul(od)
    x0, y0 = np.floor(P.min(0)).astype(int) + M; x1, y1 = np.ceil(P.max(0)).astype(int) + M; q = d1[y0:y1, x0:x1]; mq = np.asarray(Image.fromarray(m4).resize(d1.shape[1::-1], Image.BOX))[y0:y1, x0:x1, None]; L = []
    for s in (.8, .87, .93, 1., 1.08, 1.16):
        z = ndi.zoom(q, (s, s, 1), order=1); mz = ndi.zoom(mq[..., 0], s, order=1)[..., None]; h, w = z.shape[:2]
        for y in range(0, H - h + 1):
            for x in range(0, W - w + 1):
                e = float((np.abs(a[y:y + h, x:x + w] - z) * mz).sum() / mz.sum()); L.append((e, x + w / 2 - M - c0[0], y + h / 2 - M - c0[1], s))
    if perto: L = [t for t in L if abs(t[1] - perto[0]) + abs(t[2] - perto[1]) < 3]
    L.sort(); usa = []
    for t in L:
        if all(abs(t[1] - v[1]) + abs(t[2] - v[2]) > 1.6 for v in usa): usa.append(t)
        if len(usa) >= 3: break
    meio = lambda z: z.reshape(z.shape[0] // E, E, z.shape[1] // E, E, -1).mean((1, 3)); raio = np.abs(P - c0).max() * 1.2 + 4
    def faz(t):
        cy, cx = c0[1] + M + t[2], c0[0] + M + t[1]; ya, xa = max(int(cy - raio), 0), max(int(cx - raio), 0); yb, xb = min(int(cy + raio) + 1, H), min(int(cx + raio) + 1, W); f = ((yb - ya) * E, (xb - xa) * E); k = a[ya:yb, xa:xb]
        def erro(p):
            if not .7 < p[2] < 1.35 or abs(p[3]) > .35 or abs(p[0] - t[1]) + abs(p[1] - t[2]) > 5: return 9.
            m = meio(leva(m4, p, c0, f, 1, (ya, xa))); z = meio(leva(ud, p, c0, f, 1, (ya, xa))); return float((np.abs(z - k) * m).sum() / max(m.sum(), 1)) + .02 * abs(p[3]) + .02 * abs(p[2] - 1)
        return erro
    R = min((optimize.minimize(faz(t), (t[1], t[2], t[3], 0.), method='Nelder-Mead', options=dict(maxfev=130, initial_simplex=[(t[1], t[2], t[3], 0), (t[1] + .6, t[2], t[3], 0), (t[1], t[2] + .6, t[3], 0), (t[1], t[2], t[3] * 1.05, 0), (t[1], t[2], t[3], .06)])) for t in usa), key=lambda r: r.fun)
    p = R.x; m = leva(m4, p, c0, (H * E, W * E)); z = leva(ud, p, c0, (H * E, W * E), 3); agora = float((np.abs(meio(ua) - a) * meio(m)).sum() / max(meio(m).sum(), 1)); return R.fun, p, np.clip(z, 0, 1), np.clip(m, 0, 1), agora


def cola(u, z, m): return u * (1 - m[..., None]) + z * m[..., None]


def escuro(u): return (u[..., 3] > .5) & (u[..., :3].max(-1) < .5 * u[..., 3])


def arremata(u, z, m, corte):
    """(pedaço, máscara): da linha `corte` para baixo o contorno do rosto do alvo fica inteiro; traço velho que sobraria solto em volta do pedaço vira pele."""
    fora = ndi.distance_transform_edt(np.pad(u[..., 3], 1) > .5)[1:-1, 1:-1]; Y = np.arange(u.shape[0])[:, None]; dele = ndi.distance_transform_edt(np.pad(z[..., 3], 1) > .5)[1:-1, 1:-1]; m = np.where(Y > corte, m * np.clip((np.minimum(fora - 5, dele - 8)) / 3, 0, 1), m)
    larga = (ndi.binary_dilation(m > .5, iterations=9) if corte <= 0 or corte > 90 * E else ndi.binary_dilation(m > .5, iterations=12) | ndi.binary_dilation(m > .5, iterations=16) & (Y > corte)) & (fora > 7); r, n = ndi.label(escuro(u) & (fora > 6), np.ones((3, 3))); resto = np.zeros(m.shape, bool); longe = ndi.binary_dilation(m > .5, iterations=28)
    for k, s in enumerate(ndi.find_objects(r), 1):
        q = r[s] == k
        if (q & (m[s] > .3)).any() | (q & larga[s]).all() and q[~larga[s]].sum() == 0: resto[s] |= q & (m[s] < .98)
        if 0 < corte < 90 * E and (q & (m[s] > .3) & (Y[s[0]] > corte)).any(): resto[s] |= q & (Y[s[0]] > corte) & longe[s] & (fora[s] > 16) & (m[s] < .98)      # boca velha comprida
    if resto.any():
        v = ndi.gaussian_filter(ndi.binary_dilation(resto, iterations=2).astype(np.float32), .8) * (1 - m); pele = np.array([1, 184 / 255, 0, 1], np.float32); t = np.clip(m + v, 0, 1); z = np.where(t[..., None] > 1e-3, (z * m[..., None] + pele * (t - m)[..., None]) / np.maximum(t, 1e-3)[..., None], z); m = t
    return z.astype(np.float32), m


def guarda(z, m):
    """(canto, webp em base64) do pedaço, com a máscara no lugar da transparência e a transparência do desenho num segundo quadro."""
    y, x = np.nonzero(m > .004); s = np.s_[y.min():y.max() + 1, x.min():x.max() + 1]; z, m = z[s], m[s]; a = np.dstack([z[..., :3], m]); b = np.dstack([np.repeat(z[..., 3:], 3, 2), np.ones(m.shape)]); f = io.BytesIO(); Image.fromarray((np.vstack([a, b]) * 255).round().astype(np.uint8), 'RGBA').save(f, 'WEBP', lossless=True, exact=True); return int(x.min()), int(y.min()), base64.b64encode(f.getvalue()).decode()


def _um(t):
    """D: {doador: [linha do corte, contorno…]}."""
    c, i, D, S = t; oa, ua = S[i]; r = min((assenta(*S[d], P[1:], oa, ua, PERTO.get((c, i))) + (d,) for d, P in D.items() if d != i), key=lambda r: r[0]); e, p, z, m, agora, d = r
    P = np.array(D[d][1:], float); y0 = (P[:, 1].min() + P[:, 1].max()) / 2; corte = 0 if D[d][0] == 0 else (y0 + p[1] + (D[d][0] - y0) * p[2] + M) * E; z, m = arremata(ua, z, m, corte); return i, (e, p, z, m, agora, d)


if __name__ == '__main__':
    fol, amp, c, sai, *R = sys.argv[1:]
    if sai == '--regua':
        sai, *L = R; L = [int(v) for v in L]; S = pega(c, fol, amp, L); P = []; f = 14
        for i in L:
            o, u = S[i]; pele = (np.abs(o[..., :3].astype(int) - (255, 184, 0)).max(-1) < 14) & (o[..., 3] > 200); y, x = np.nonzero(pele); y0, y1 = max(y.min() + 8, 0), min(y.min() + 64, o.shape[0]); x0, x1 = max(x.min() - 2, 0), min(x.max() + 3, o.shape[1]); t = ((x1 - x0) * f, (y1 - y0) * f)
            g = Image.new('RGB', (t[0] * 2 + 4, t[1] + 12)); g.paste(Image.fromarray(sobre(premul(o))[y0:y1, x0:x1]).resize(t, 0), (0, 12)); g.paste(Image.fromarray(sobre(u)[y0 * E:y1 * E, x0 * E:x1 * E]).resize(t, 3), (t[0] + 4, 12)); d = ImageDraw.Draw(g); d.text((2, 0), f'{i}', fill=(255, 255, 0))
            for j in range(2):
                for v in range(-(-(x0 - M) // 5) * 5, x1 - M, 5): X = (v + M - x0) * f + j * (t[0] + 4); d.line((X, 12, X, g.height), (0, 120, 255) if v % 10 else (255, 0, 120)); d.text((X + 1, 12), str(v), fill=(255, 255, 255))
                for v in range(-(-(y0 - M) // 5) * 5, y1 - M, 5): Y = (v + M - y0) * f + 12; d.line((j * (t[0] + 4), Y, j * (t[0] + 4) + t[0], Y), (0, 120, 255) if v % 10 else (255, 0, 120)); d.text((j * (t[0] + 4) + 1, Y), str(v), fill=(255, 255, 255))
            P.append(g)
        W = 2000; x = y = h = 0; pos = []
        for g in P:
            if x + g.width > W and x: x = 0; y += h + 4; h = 0
            pos.append((x, y)); x += g.width + 8; h = max(h, g.height)
        o = Image.new('RGB', (W, y + h), (20, 20, 24)); [o.paste(g, p) for g, p in zip(P, pos)]; o.save(sai); print(o.size); sys.exit()
    import multiprocessing as mp
    T = PEDIDOS[c]
    if 'SO' in os.environ: q = {int(v) for v in os.environ['SO'].split(',')}; T = [(tuple(i for i in A if i in q), D) for A, D in T]; T = [t for t in T if t[0]]
    S = pega(c, fol, amp, {i for A, D in T for i in [*A, *D] if not isinstance(i, tuple)}, cru=True)
    for c2 in {d[0] for _, D in T for d in D if isinstance(d, tuple)}: S.update({(c2, i): v for i, v in pega(c2, fol, amp, {d[1] for _, D in T for d in D if isinstance(d, tuple) and d[0] == c2}, cru=True).items()})      # doador de outra cena
    tar = [(c, i, D, {k: S[k] for k in (i, *D)}) for A, D in T for i in A if i in S]
    with mp.get_context('fork').Pool(int(os.environ.get('CC_JUNTOS', 4))) as p: res = p.map(_um, tar, 1)
    G = []; novos = {}; f = int(os.environ.get('FATOR', 6))
    for i, (e, p, z, m, agora, d) in res:
        o, u = S[i]; v = cola(u, z, m); novos[c, i] = guarda(z, m); y, x = np.nonzero(m > .1); y0, y1 = max(y.min() // E - 7, 0), min(y.max() // E + 7, o.shape[0]); x0, x1 = max(x.min() // E - 5, 0), min(x.max() // E + 8, o.shape[1]); t = ((x1 - x0) * f, (y1 - y0) * f); print(i, 'de', d, 'erro', round(e, 4), 'antes', round(agora, 4), np.round(p, 2))
        g = Image.new('RGB', (t[0], 3 * t[1] + 18)); g.paste(Image.fromarray(sobre(premul(o))[y0:y1, x0:x1]).resize(t, 0), (0, 12)); [g.paste(Image.fromarray(sobre(w)[y0 * E:y1 * E, x0 * E:x1 * E]).resize(t, 3), (0, 15 + k * (t[1] + 3))) for k, w in ((1, u), (2, v))]; ImageDraw.Draw(g).text((1, 0), f'{i}<{d} {e * 100:.1f}/{agora * 100:.1f}', fill=(255, 255, 0)); G.append(g)
    W = 2000; x = y = h = 0; pos = []
    for g in G:
        if x + g.width > W and x: x = 0; y += h + 4; h = 0
        pos.append((x, y)); x += g.width + 6; h = max(h, g.height)
    o = Image.new('RGB', (W, y + h), (20, 20, 24)); [o.paste(g, p) for g, p in zip(G, pos)]; o.save(sai, quality=92); print(o.size)
    if R == ['--grava']:
        import fcntl, runpy
        arq = f'{AQUI}/amplo_rostos.py'; trava = open(f'{AQUI}/.amplo-rostos.trava', 'w'); fcntl.flock(trava, fcntl.LOCK_EX); so = 'SO' in os.environ
        T = {**{k: v for k, v in runpy.run_path(arq)['ROSTOS'].items() if k[0] != c or so}, **novos}
        with open(arq + '.novo', 'w') as f: f.write('# Feito por amplo_transplante.py; não editar à mão. {(cena, desenho): (x, y, pedaço)}, em pixels 4× com a folga.\nROSTOS = {\n' + ''.join(f'{k!r}: {T[k]!r},\n' for k in sorted(T)) + '}\n')
        os.replace(arq + '.novo', arq); print('gravados', len(novos), 'de', len(T))
