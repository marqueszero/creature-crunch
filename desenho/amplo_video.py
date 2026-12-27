"""Compare original and new animation side by side at 24 fps and measure jitter.
  amplo_video.py PACKAGE SCENE FILE SECTION OUTPUT.mp4 [BACKGROUND.webp] [loops]
Count points whose original neighborhoods stay unchanged between frames while the new pixel
changes by more than 10%."""
import sys, subprocess
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from recorta import MIDIA, RAIZ
from pacote4k import peca
from amplo_contato import abre
E = 4.5
def expande(fx): return [d for d, n in fx for _ in range(n)]
def quadros(c, arq, s, um, caixa, chapa=None):
    """Yield an original and new pair per frame, premultiplied over the given color or background
    and cropped to stage bounds."""
    sec = MIDIA['cenas'][c]['videos'][arq][s]; F = [expande(f) for f in sec['faixas']]; x0, y0, x1, y1 = caixa; W, H = int((x1 - x0) * E), int((y1 - y0) * E); ant = None
    for q in range(sec['quadros']):
        ids = [f[min(q, len(f) - 1)] for f in F][::-1]
        if ids != ant:
            a = Image.new('RGBA', (x1 - x0, y1 - y0), (127, 158, 190, 255)); b = Image.new('RGBA', (W, H), (127, 158, 190, 255))
            if chapa: a.paste(chapa[0].crop(caixa)); b.paste(chapa[1].crop([int(v * E) for v in caixa]))
            for i in ids:
                if i < 0: continue
                o, x, y = peca(c, i); t = Image.new('RGBA', a.size); t.paste(Image.fromarray(o), (x - x0, y - y0)); a.alpha_composite(t); g, X, Y = um(i); t = Image.new('RGBA', b.size); t.paste(g, (X - int(x0 * E), Y - int(y0 * E))); b.alpha_composite(t)
            ant = ids
        yield np.asarray(a.convert('RGB')), np.asarray(b.convert('RGB'))
def caixa_de(c, arq, s, f=6):
    ds = {d for fx in MIDIA['cenas'][c]['videos'][arq][s]['faixas'] for d, _ in fx if d >= 0}; B = [MIDIA['cenas'][c]['desenhos'][d][3:7] for d in ds]
    x0, y0, x1, y1 = min(b[2] for b in B) - f, min(b[3] for b in B) - f, max(b[2] + b[0] for b in B) + f, max(b[3] + b[1] for b in B) + f; x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, 640), min(y1, 480); return x0 // 2 * 2, y0 // 2 * 2, x0 // 2 * 2 + (x1 - x0 // 2 * 2) // 2 * 2, y0 // 2 * 2 + (y1 - y0 // 2 * 2) // 2 * 2
def tremor(L):
    p = m = n = 0
    for (a, b), (c, d) in zip(L, L[1:]):
        if a is c or (a == c).all(): continue
        ig = ndi.binary_erosion((a == c).all(-1), np.ones((3, 3)), border_value=1); nada = (np.abs(a.astype(int) - (127, 158, 190)).max(-1) < 2); ig &= ~nada
        w = np.abs(d.astype(np.int16) - b).max(-1).astype(np.float32); r = np.asarray(Image.fromarray(w).resize((a.shape[1], a.shape[0]), Image.BOX)); n += 1; p += ig.sum(); m += (ig & (r > 25)).sum()
    return n, int(p), int(m)
if __name__ == '__main__':
    pac, c, arq, s, sai, *r = sys.argv[1:]; s = int(s); um = abre(pac, c); cx = caixa_de(c, arq, s); ch = None
    if r and r[0]: ch = Image.open(f"{RAIZ}/cenas/{MIDIA['cenas'][c]['pasta']}/fundo.webp").convert('RGB'), Image.open(r[0]).convert('RGB')
    L = list(quadros(c, arq, s, um, cx)); print('tremor: trocas %d, pontos parados %d, mudaram %d' % tremor(L))
    if ch: L = list(quadros(c, arq, s, um, cx, ch))
    h, w = L[0][1].shape[:2]; k = min(1, 960 / w, 1080 / h); w, h = int(w * k) // 2 * 2, int(h * k) // 2 * 2
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w * 2}x{h}', '-r', '24', '-i', '-', '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', sai], stdin=subprocess.PIPE)
    for _ in range(int(r[1]) if len(r) > 1 else 2):
        for a, b in L: p.stdin.write(np.hstack([np.asarray(Image.fromarray(a).resize((w, h), 0)), np.asarray(Image.fromarray(b).resize((w, h), 3))]).tobytes())
    p.stdin.close(); p.wait(); print(sai, (w * 2, h), len(L), 'quadros')
