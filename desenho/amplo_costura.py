"""Laboratório largo: a lateral continuada (lab_frente.py) encontra o desenho de 1996 linha por linha. Cada contorno que cruza a borda antiga é medido dos dois lados;
a diferença de altura entorta só a lateral, e some em uns 12 pontos. costura(im, x) → im."""
import numpy as np
from scipy import ndimage as ndi

def tinta(im): a = im.astype(np.float32); return np.clip((95 - a[..., :3].max(-1)) / 80, 0, 1) * a[..., 3] / 255

def riscos(t, cols):
    """Linhas que passam pelas colunas dadas (a primeira é a da borda): [(altura na borda, inclinação por coluna, grossura)]."""
    def runs(c):
        v = t[:, c]; L, n = ndi.label(v > .3); return [(float((v[L == k] * np.nonzero(L == k)[0]).sum() / v[L == k].sum()), float(v[L == k].sum())) for k in range(1, n + 1)]
    R = [runs(c) for c in cols]; S = []
    for y, g in R[0]:
        ys = [y]; gs = [g]; v = 0.
        for r in R[1:]:
            q = [z for z in r if abs(z[0] - ys[-1] - v) < 2.2 and z[1] < 3 * g + 2]
            if not q: break
            z = min(q, key=lambda z: abs(z[0] - ys[-1] - v)); v = z[0] - ys[-1]; ys.append(z[0]); gs.append(z[1])
        if len(ys) >= 3 and max(gs) < 9: p = np.polyfit(np.arange(len(ys)) + .5, ys, 1); S.append((p[1], p[0], float(np.mean(gs))))
    return S

def premul(a): a = a.astype(np.float32); return np.dstack([a[..., :3] * a[..., 3:] / 255, a[..., 3]])
def desfaz(a): return np.dstack([np.where(a[..., 3:] > 0, a[..., :3] * 255 / np.maximum(a[..., 3:], 1e-3), 0), a[..., 3]]).round().clip(0, 255).astype(np.uint8)

def lado(im, b, estragada, nome=''):
    """b = coluna onde o palco começa, com a lateral à esquerda dela (0 < b)."""
    t = tinta(im); D = riscos(t, range(b + 1, b + 6)); F = riscos(t, range(b - 1, b - 6, -1)); P = []
    for y, s, g in D:
        y -= s                                              # as duas medidas valem para x = b: a de dentro começa em b+1
        c = [z for z in F if abs(z[0] - y) < 2.4 and abs(z[1] + s) < 1.3]
        if c: z = min(c, key=lambda z: abs(z[0] - y)); P.append((z[0], y - z[0], z[2], g))
    P = [p for p in P if min(P, key=lambda z: (z[0] != p[0], abs(z[1]))) == p]      # uma linha só encontra uma
    if not P: P = [(0., 0., 0., 0.)]
    P.sort(); Y = np.arange(im.shape[0]); dy = np.interp(Y, [p[0] for p in P], [p[1] for p in P]); perto = np.min([np.abs(Y - p[0]) for p in P], 0); dy *= np.clip(1.6 - perto / 25, 0, 1)
    x = np.arange(b); k = np.exp(-((b - 1 - x) / 11.) ** 1.5); yy, xx = np.meshgrid(Y, x, indexing='ij'); o = premul(im)
    z = np.stack([ndi.map_coordinates(o[:, :b, c], [yy - dy[:, None] * k[None], xx], order=1, mode='nearest') for c in range(4)], -1); m = (np.abs(dy[:, None] * k[None]) > .04)[..., None]
    o[:, :b] = np.where(m, z, o[:, :b])
    if estragada: o[:, b] = (o[:, b - 1] + o[:, b + 1]) / 2          # a coluna 0 do palco saiu estragada do disco
    if nome: print(nome, [tuple(round(v, 2) for v in p) for p in P])
    return desfaz(o)

def barra(im, x, y):
    """510: a base do mostrador grande, refeita na reta das duas linhas que o palco traz (medidas nas colunas 626 a 639)."""
    from lab_frente import Folha, MESA, ARO
    f = Folha(640, x + im.shape[1], y + im.shape[0]); f.a[y:, :] = premul(im[:, 640 - x:]) / 255
    f.cor([(639, 445), (639, 457), (646.6, 467), (651, 464), (651, 460)], MESA, True); d = [(639.5, 441.5), (650.2, 460.2)]; e = [(639.5, 447.4), (647.6, 461.8), (650.2, 460.2)]
    f.cor([*d, e[1], e[0]], ARO, True); f.traco(d, 1.9, reto=True); f.traco(e, 1.9, reto=True); o = im.copy(); o[:, 640 - x:] = f.final()[y:]; return o

def costura(im, x, nome=''):
    if x < 0 < x + im.shape[1]: im = lado(im, -x, True, nome and nome + ' esquerda')
    if x < 640 < x + im.shape[1]: b = 639 - x; im = lado(im[:, ::-1], im.shape[1] - 1 - b, False, nome and nome + ' direita')[:, ::-1]
    return im.copy()

if __name__ == '__main__':
    import sys; from PIL import Image; from pacote4k import peca
    o = Image.new('RGB', (1800, 1400), (150, 165, 180)); n = 0
    for i, c in ((509, (-20, 155)), (509, (-20, 440)), (511, (620, 70)), (511, (620, 240)), (510, (620, 350)), (510, (620, 440)), (439, (620, 335)), (487, (-20, 30))):
        im, x, y = peca('Lab', i); z = costura(im, x); z = barra(z, x, y) if i == 510 else z
        for q in (im, z): b = Image.new('RGBA', (40, 40), (150, 165, 180, 255)); t = Image.new('RGBA', (40, 40)); t.paste(Image.fromarray(q), (x - c[0], y - c[1])); b.alpha_composite(t); o.paste(b.convert('RGB').resize((440, 440), 0), (n % 4 * 450, n // 4 * 450)); n += 1
    o.save(sys.argv[1])
