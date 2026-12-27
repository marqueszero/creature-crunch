"""Fit a wide room upscaled from 854×480 to 3416×1920 to the new stage. Restore color and account for side
widths of 107 points at 1× versus 106.67 on stage.
  largo4k.py LARGO_1X.png UPSCALED.png SCENE_DIR
Write largo-g.webp (3840×2160) and largo-p.webp (1920×1080)."""
import sys, os
import numpy as np
from PIL import Image
import fundos4k
if __name__ == '__main__':
    um, amp, pasta = sys.argv[1:]; o = np.asarray(Image.open(um).convert('RGB'), np.float32); k = Image.open(amp).convert('RGB'); s = k.width / 854
    # full width at 4.5× is 3843×2160. The stage starts one third of an original point in.
    c = 107 - 480 / 4.5; r, d, e = fundos4k.cor(np.asarray(k, np.float32), o); caixa = (c * s, 0, (c + 3840 / 4.5) * s, k.height)
    im = Image.fromarray(r.round().astype(np.uint8)).resize((3840, 2160), Image.LANCZOS, box=caixa); os.makedirs(pasta, exist_ok=True)
    im.save(pasta + '/largo-g.webp', quality=90, method=4); im.resize((1920, 1080), Image.LANCZOS).save(pasta + '/largo-p.webp', quality=90, method=4)
    print('erro de cor', np.abs(d).mean().round(2), '→', np.abs(e).mean().round(2), im.size)
