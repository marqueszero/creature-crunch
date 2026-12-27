"""One sheet per background with the original pixel grid on the left and the new art on the right.
  folha_cenarios.py BACKGROUND_DIR OUTPUT [scene …]"""
import sys, os
from PIL import Image
from multiprocessing import Pool
from recorta import RAIZ
def um(a):
    F, s, n = a; q = Image.new('RGB', (2568, 960), (255, 0, 255))
    q.paste(Image.open(f'{RAIZ}/cenas/{n}/fundo.webp').convert('RGB').resize((1280, 960), 0), (0, 0)); q.paste(Image.open(f'{F}/{n}/fundo-g.webp').convert('RGB').resize((1280, 960), Image.LANCZOS), (1288, 0)); q.save(f'{s}/{n}.jpg', quality=82, optimize=True)
if __name__ == '__main__':
    F, s, *L = sys.argv[1:]; os.makedirs(s, exist_ok=True); L = L or [n for n in sorted(os.listdir(F)) if n != 'lab' and os.path.exists(f'{F}/{n}/fundo-g.webp')]
    with Pool(4) as p: p.map(um, [(F, s, n) for n in L])
    print(len(L), 'folhas')
