"""Desenho pintado (textura de guache, sem cor chapada): cor pelo caminho do cenário, beira pela área coberta."""
import numpy as np
from scipy import ndimage as ndi
from PIL import Image
import cenario
M = 3                                                       # folga em volta: a beira cortada reto continua, para a vizinha encostar sem fresta

def sobe(im, macio=False):
    a = np.pad(im, ((M, M), (M, M), (0, 0)), mode='edge').astype(np.float32); m = a[..., 3] / 255; corte = min(.9, .8 * m.max()) if macio else .25     # risco solto meio transparente tem a cor dele, não a da peça ao lado
    perto = ndi.distance_transform_edt(m < corte, return_distances=False, return_indices=True) if (m >= corte).any() else np.indices(m.shape)
    cor = a[..., :3][perto[0], perto[1]]; al = cenario.sobe(np.repeat(m[..., None], 3, 2) * 255, grao=0)[..., 0]
    return np.dstack([cenario.sobe(cor), al if macio else np.clip((al - 127.5) * 2.2 + 127.5, 0, 255)])

def no_lugar(u, h, w, e, fase=(0., 0.), f=cenario.F):
    """Recorta e reduz para a escala `e`, com o canto do desenho caindo `fase` (y, x) depois do começo do pixel."""
    H, L = int(np.ceil(h * e + fase[0] - 1e-6)), int(np.ceil(w * e + fase[1] - 1e-6)); s = f / e
    x0, y0 = M * f - fase[1] * s, M * f - fase[0] * s; caixa = (x0, y0, x0 + L * s, y0 + H * s); a = u[..., 3:] / 255
    r = lambda z: np.asarray(Image.fromarray(z.astype(np.float32), 'F').resize((L, H), Image.BOX, box=caixa))
    A = r(a[..., 0]); C = np.stack([r(u[..., k] * a[..., 0]) for k in range(3)], -1) / np.maximum(A, 1e-3)[..., None]
    return np.dstack([C, A * 255]).round().clip(0, 255).astype(np.uint8)
