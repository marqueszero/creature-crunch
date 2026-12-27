"""Resize 4× backgrounds to the new stage and restore the original colors.
  fundos4k.py OUTPUT [scene …]
Write OUTPUT/<folder>/fundo-g.webp (2880×2160), fundo-p.webp (1440×1080) and measurements in
OUTPUT/fundos.json. Skip existing outputs."""
import sys, os, json
import numpy as np
from scipy import ndimage as ndi
from PIL import Image
from multiprocessing import Pool
from recorta import RAIZ
AMP = os.environ.get('CC_FUNDOS', os.path.join(RAIZ, '..', 'ampliado', 'fundos-4x'))

canais = lambda f, a: np.stack([f(a[..., k]) for k in range(a.shape[-1])], -1)
def muda(a, W, H, m): return canais(lambda z: np.asarray(Image.fromarray(z.astype(np.float32), 'F').resize((W, H), m)), a)

def cor(novo, orig, sig=2.0):
    """Correct slight hue drift by adding back the heavily blurred difference measured at 1×. Preserve sharp
    strokes. Return the image and errors before and after correction."""
    H, W = novo.shape[:2]; h, w = orig.shape[:2]; d = orig - muda(novo, w, h, Image.BOX)
    r = np.clip(novo + muda(canais(lambda z: ndi.gaussian_filter(z, sig, mode='nearest'), d), W, H, Image.BICUBIC), 0, 255)
    return r, d, orig - muda(r, w, h, Image.BOX)

def um(a):
    n, sai = a; f = f'{AMP}/{n}--fundo.k4b-c0-x4.png'
    o = np.asarray(Image.open(f'{RAIZ}/cenas/{n}/fundo.webp').convert('RGB'), np.float32); k = Image.open(f).convert('RGB')
    r, d, e = cor(np.asarray(k.resize((2880, 2160), Image.LANCZOS), np.float32), o); im = Image.fromarray(r.round().astype(np.uint8)); os.makedirs(f'{sai}/{n}', exist_ok=True)
    im.save(f'{sai}/{n}/fundo-g.webp', quality=90, method=4); im.resize((1440, 1080), Image.LANCZOS).save(f'{sai}/{n}/fundo-p.webp', quality=90, method=4)
    m = np.abs(e).max(-1); L, q = ndi.label(ndi.uniform_filter(m, 5) > 22); C = [tuple(int(v) for v in c[::-1]) for c in ndi.center_of_mass(m, L, range(1, min(q, 12) + 1))]
    return n, dict(erro_antes=round(float(np.abs(d).mean()), 2), erro=round(float(np.abs(e).mean()), 2), longe=round(float((m > 40).mean()), 5), trocou=C)

if __name__ == '__main__':
    sai, *L = sys.argv[1:]; os.makedirs(sai, exist_ok=True); J = sai + '/fundos.json'; R = json.load(open(J)) if os.path.exists(J) else {}
    L = L or [n for n in sorted(os.listdir(RAIZ + '/cenas')) if n not in R and os.path.exists(f'{AMP}/{n}--fundo.k4b-c0-x4.png')]
    with Pool(int(os.environ.get('CC_JUNTOS', 3))) as p:
        for n, r in p.imap_unordered(um, [(n, sai) for n in L]): R[n] = r; print(n, r, flush=True)
    json.dump(R, open(J, 'w'), indent=0, sort_keys=True); print(len(R), 'cenários prontos')
