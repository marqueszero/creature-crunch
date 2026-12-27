"""Composite a lab frame with its wide background and sprites in position.
  lab_montado.py LAYERS(scene:drawing,…) WIDE.png OUTPUT.png ORIGINAL.png"""
import sys, os
import numpy as np
from PIL import Image
from multiprocessing import Pool
from recorta import RAIZ, desenho
import desenha, cenario

def um(a):
    c, i = a; im = np.array(desenho(c, i)[0]); ch = desenha.chapado(im)
    if ch < .35 and (im[..., 3] > 0).sum() > 12000: return i, ch, pintado(im)
    return i, ch, desenha.desenha(im, desenha.paleta_cena(c))[0]

def pintado(im):
    """For a textured cutout, process color like a background and derive edges from coverage."""
    a = im.astype(np.float32); m = a[..., 3:] / 255
    from scipy import ndimage as ndi
    perto = ndi.distance_transform_edt(m[..., 0] < .9, return_distances=False, return_indices=True); cor = a[..., :3][perto[0], perto[1]]
    u = cenario.final(cenario.sobe(cor)); al = cenario.final(cenario.sobe(np.repeat(m, 3, 2) * 255, grao=0))[..., :1]
    al = np.clip((al - 127.5) * 2.2 + 127.5, 0, 255); return np.dstack([u[:al.shape[0], :al.shape[1]], al]).round().clip(0, 255).astype(np.uint8)

if __name__ == '__main__':
    cam = [(s.rsplit(':', 1)[0], int(s.rsplit(':', 1)[1])) for s in sys.argv[1].split(',')]
    novo = Image.open(sys.argv[2]).convert('RGBA'); orig = Image.open(RAIZ + '/cenas/lab/fundo.webp').convert('RGBA')
    desenha.paleta_cena('Lab')
    with Pool(int(os.environ.get('CC_JUNTOS', 4))) as p: R = {i: (ch, o) for i, ch, o in p.imap_unordered(um, sorted(set(cam)), 1)}
    for c, i in cam:
        im, x, y = desenho(c, i); orig.alpha_composite(im.crop((max(-x, 0), max(-y, 0), im.width, im.height)), (max(x, 0), max(y, 0)))
        o = Image.fromarray(R[i][1]); X, Y = round(x * 4.5) + 480, round(y * 4.5)
        novo.alpha_composite(o.crop((0, max(-Y, 0), o.width, o.height)), (X, max(Y, 0))); print(i, im.size, (x, y), round(R[i][0], 2))
    novo.convert('RGB').save(sys.argv[3], compress_level=2); orig.convert('RGB').save(sys.argv[4])
