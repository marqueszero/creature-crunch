"""Sala larga do ampliador (854×480 → 3416×1920) → palco novo, com a cor de volta e o lugar certo: a lateral tem 107 pontos em 1× e 106,67 no palco.
Uso: largo4k.py LARGO_1X.png AMPLIADO.png PASTA_DA_CENA  → largo-g.webp (3840×2160) e largo-p.webp (1920×1080)"""
import sys, os
import numpy as np
from PIL import Image
import fundos4k
if __name__ == '__main__':
    um, amp, pasta = sys.argv[1:]; o = np.asarray(Image.open(um).convert('RGB'), np.float32); k = Image.open(amp).convert('RGB'); s = k.width / 854
    # 3843×2160 é o largo inteiro a 4,5; o palco começa no ponto 1/3 dele
    c = 107 - 480 / 4.5; r, d, e = fundos4k.cor(np.asarray(k, np.float32), o); caixa = (c * s, 0, (c + 3840 / 4.5) * s, k.height)
    im = Image.fromarray(r.round().astype(np.uint8)).resize((3840, 2160), Image.LANCZOS, box=caixa); os.makedirs(pasta, exist_ok=True)
    im.save(pasta + '/largo-g.webp', quality=90, method=4); im.resize((1920, 1080), Image.LANCZOS).save(pasta + '/largo-p.webp', quality=90, method=4)
    print('erro de cor', np.abs(d).mean().round(2), '→', np.abs(e).mean().round(2), im.size)
