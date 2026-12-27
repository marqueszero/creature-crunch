"""The original animator's mouth chart (23 Dec 2026).
Wesley's small mouths also appear as close-ups in Lab Closet, Bedroom 2 Closeup and Game Room. Scale a
cleaned close-up down to the small mouth and match the face's line weight.
cartela.py extracts tracos/carta/<name>.png from the package at 4.5 pixels per 1996 point
with 2 points of padding.
carta(nome, (a, b, c, d, e, f), …) maps (x, y) in the large drawing to stage point (a·x + b·y + c, d·x + e·y
+ f). The origin is the drawing's corner in 1996."""
import functools, os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tracos', 'carta'); Z, FOLGA = 4.5, 2

@functools.cache
def grande(nome, engorda=0., dentro=None):
    """Premultiplied RGBA for the large drawing. engorda widens each side of the outline in source points.
    dentro does the same for inner strokes (teeth, folds, tongue)."""
    a = np.asarray(Image.open(f'{PASTA}/{nome}.png').convert('RGBA'), np.float32) / 255; a = np.dstack([a[..., :3] * a[..., 3:], a[..., 3]]); dentro = engorda if dentro is None else dentro
    if engorda <= 0 and dentro <= 0: return a
    t = np.clip(1 - a[..., :3].max(-1) / np.maximum(a[..., 3], 1e-3) / .45, 0, 1) * a[..., 3]; L, n = ndi.label(a[..., 3] < .5); vazio = np.isin(L, [q for q in range(1, n + 1) if (L == q).sum() > 40]); beira = ndi.distance_transform_edt(~vazio) < 2.6 * Z; k = t
    for m, e in ((t > .5, dentro), ((t > .5) & beira, engorda)):
        if e > 0 and m.any(): k = np.maximum(k, np.clip(e * Z - ndi.distance_transform_edt(~m) + 1, 0, 1))
    k = k[..., None]; return a * (1 - k) + np.array([0, 0, 0, 1], np.float32) * k

def leva(nome, A, forma, canto, passo, engorda=0., amostras=3, dentro=None):
    """Sample the large drawing on the sprite grid. forma gives rows and columns, canto the grid origin on
    stage and passo the cell size in points."""
    g = grande(nome, round(float(engorda), 2), None if dentro is None else round(float(dentro), 2)); a, b, c, d, e, f = A; I = np.linalg.inv(np.array([[a, b], [d, e]], float)); n = amostras; r = max(1, int(passo / n * np.sqrt(abs(np.linalg.det(I))) * Z / 1.5))
    if r > 1: h, w = g.shape[0] // r * r, g.shape[1] // r * r; g = g[:h, :w].reshape(h // r, r, w // r, r, 4).mean((1, 3))
    y, x = np.mgrid[:forma[0] * n, :forma[1] * n]; X = canto[0] + (x + .5) / n * passo - c; Y = canto[1] + (y + .5) / n * passo - f
    u = ((I[0, 0] * X + I[0, 1] * Y + FOLGA) * Z) / r - .5; v = ((I[1, 0] * X + I[1, 1] * Y + FOLGA) * Z) / r - .5; g = np.pad(g, ((1, 1), (1, 1), (0, 0))); H, W = g.shape[:2]; u = np.clip(u + 1, 0, W - 1.001); v = np.clip(v + 1, 0, H - 1.001)
    i, j = v.astype(int), u.astype(int); p, q = (v - i)[..., None], (u - j)[..., None]; s = (g[i, j] * (1 - q) + g[i, j + 1] * q) * (1 - p) + (g[i + 1, j] * (1 - q) + g[i + 1, j + 1] * q) * p
    return s.reshape(forma[0], n, forma[1], n, 4).mean((1, 3)).astype(np.float32)

def aumenta(A, k, x, y, gira=0):
    """Scale the same chart entry by k and rotate by gira degrees around stage point (x, y)."""
    c, s = k * np.cos(np.radians(gira)), k * np.sin(np.radians(gira)); a, b, u, d, e, v = A; u -= x; v -= y; return (c * a - s * d, c * b - s * e, x + c * u - s * v, s * a + c * d, s * b + c * e, y + s * u + c * v)

def carta(nome, A, linha=.76, dentro=.5, corta=(), por_baixo=(), por_cima=(), tr=(), mantem=False):
    """Replace the whole sprite with the large drawing. linha and dentro set final outer and inner stroke
    widths in stage points (about 1.45 in the source). corta masks out shapes such as the line touching the
    nose. por_baixo and por_cima list (shape, color) pairs below and above. tr lists (curve, width) pairs.
    All use stage coordinates. mantem preserves the existing sprite underneath."""
    def f(u, canto):
        from amplo_mao import E, M, Tela
        from amplo_tracos import pinta, forma, risca
        esc = np.sqrt(abs(A[0] * A[4] - A[1] * A[3])); eng, den = (max(0, (v / esc - 1.45) / 2) for v in (linha, dentro)); t = Tela(u if mantem else np.zeros_like(u), canto)
        for P, c in por_baixo: pinta(t, forma(t, P), c)
        g = leva(nome, A, u.shape[:2], (canto[0] - M, canto[1] - M), 1 / E, eng, dentro=den)
        for P in corta: g = g * (1 - forma(t, P))
        t.u = t.u * (1 - g[..., 3:]) + g
        for P, c in por_cima: pinta(t, forma(t, P), c)
        for P, q in tr: risca(t, P, q)
        return t.u.astype(np.float32)
    return f
