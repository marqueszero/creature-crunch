"""Process the centers of several backgrounds the same way.
  cenarios.py DIR --acaso N SEED | scene-folder …"""
import sys, os, glob, random, time
import numpy as np
from PIL import Image
from multiprocessing import Pool
from recorta import RAIZ
import cenario

def um(a):
    n, sai = a; im = np.array(Image.open(f'{RAIZ}/cenas/{n}/fundo.webp').convert('RGB')); t = time.process_time()
    o = cenario.final(cenario.sobe(im)); t = time.process_time() - t; h, w = im.shape[:2]
    b = np.asarray(Image.fromarray(o.round().clip(0, 255).astype(np.uint8)).resize((w, h), Image.BOX)).astype(float); d = np.abs(b - im).max(-1) / 255
    Image.fromarray(o.round().clip(0, 255).astype(np.uint8)).save(f'{sai}/{n}.png', compress_level=2)
    return n, (w, h), round(t, 1), round(float(d.mean()), 4), round(float((d > .3).mean()), 5)

if __name__ == '__main__':
    sai, *a = sys.argv[1:]; os.makedirs(sai, exist_ok=True); L = sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(RAIZ + '/cenas/*/fundo.webp'))
    if a[0] == '--acaso': L = random.Random(int(a[2])).sample(L, int(a[1]))
    else: L = a
    with Pool(int(os.environ.get('CC_JUNTOS', 4))) as p:
        for r in p.imap_unordered(um, [(n, sai) for n in L]): print(*r, flush=True)
