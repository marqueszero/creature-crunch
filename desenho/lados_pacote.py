"""Salas largas e peças continuadas, do ampliado ao formato do pacote-4k.
Uso: lados_pacote.py RAIZ pasta …   lê RAIZ/{1x,folhas,quatro}; grava RAIZ/pronto/<pasta>/: largo-g.webp, largo-p.webp e, se há peça continuada, pecas-g.bin, pecas-p.bin e pecas.json
pecas.json = { g: { "<desenho>": [inicio, bytes, X, Y, L, A] }, p: {…} }, com os mesmos campos do arte.json; vale para todo desenho igual a esse (mesmo recorte e lugar)."""
import sys, os, json, glob
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from multiprocessing import Pool
from recorta import MIDIA
from pacote4k import ESC, fecha
from amplo_folhas import M, unicos
from lados_folhas import moldura
import amplo_assina, desenha, fundos4k
NOME = {c['pasta']: n for n, c in MIDIA['cenas'].items()}
MACIAS = {'lab-game', 'bedroom-2-closeup', 'library-closeup', 'lab-closet-closeup',
          'final', 'credits', 'intro-sc-b', 'intro-sc-f', 'intro-sc-h', 'intro-sc-s', 'intro-sc-u', 'intro-drod-closeup', 'laundry-room-closeup', 'dining-room-closeup'}   # fundo desfocado: o ampliador dá borda dura à mancha macia; aqui a ampliação é lisa (a lista igual está no lados_lote.sh)
def macia(R, n):
    g = Image.open(f'{R}/../arte/fundos/{n}/fundo-g.webp').convert('RGB'); o = Image.open(f'{R}/1x/{n}.png').convert('RGB'); o.paste(g.resize((640, 480), Image.BOX), (107, 0)); g = np.asarray(g, np.float32)   # o miolo que conta é o do pacote, já consertado
    c = 107 - 480 / 4.5; a = np.asarray(o.resize((3840, 2160), Image.BICUBIC, box=(c, 0, c + 3840 / 4.5, 480)), np.float32).copy(); q = np.linspace(1, 0, 90); q = q * q * (3 - 2 * q); lisa = lambda z: ndi.gaussian_filter1d(z.mean(1), 10, axis=0)[:, None]
    a[:, 390:480] += lisa(g[:, :4] - a[:, 476:480]) * q[::-1, None]; a[:, 3360:3450] += lisa(g[:, -4:] - a[:, 3360:3364]) * q[:, None]   # o degrau de tom que sobra na emenda se desfaz em 20 px
    return a.clip(0, 255).round().astype(np.uint8)
def largo(R, n, sai):
    if n in MACIAS: im = Image.fromarray(macia(R, n)); im.save(sai + '/largo-g.webp', quality=92, method=4); im.resize((1920, 1080), Image.LANCZOS).save(sai + '/largo-p.webp', quality=92, method=4); return 0.
    o = np.asarray(Image.open(f'{R}/1x/{n}.png').convert('RGB'), np.float32); k = Image.open(f'{R}/quatro/{n}.k4b-c0-x4.png').convert('RGB'); s = k.width / 854; c = 107 - 480 / 4.5
    r, d, e = fundos4k.cor(np.asarray(k, np.float32), o); im = Image.fromarray(r.round().astype(np.uint8)).resize((3840, 2160), Image.LANCZOS, box=(c * s, 0, (c + 3840 / 4.5) * s, k.height))
    im.save(sai + '/largo-g.webp', quality=90, method=4); im.resize((1920, 1080), Image.LANCZOS).save(sai + '/largo-p.webp', quality=90, method=4); return round(float(np.abs(e).mean()), 2)
def pecas(R, n, sai):
    c = NOME[n]; J = {}; B = dict(g=b'', p=b''); A = dict(g={}, p={}); u = unicos(c)
    for f in sorted(glob.glob(f'{R}/folhas/{n}-pecas-[0-9][0-9].json')):
        z = json.load(open(f)); K = np.asarray(Image.open(f"{R}/quatro/{os.path.basename(f)[:-5]}.k4b-c0-x4.png").convert('RGB'))
        for i, (X, Y, L, H) in z['pecas'].items(): J[int(i)] = K[Y * 4:(Y + H) * 4, X * 4:(X + L) * 4], z['cor']
    if not J: return 0
    pal = desenha.paleta_cena(c)
    for i, (K, cor) in J.items():
        o, x, y = moldura(c, i); h, w = o.shape[0] - 2 * M, o.shape[1] - 2 * M; K = np.where(np.repeat(np.repeat(ndi.maximum_filter(o[..., 3], 5) == 0, 4, 0), 4, 1)[..., None], np.uint8(cor), K); z = amplo_assina.assina(o, K, cor, False, pal)
        for q, e in ESC.items():
            X, Y, (fy, fx) = desenha.lugar(x, y, e); b = fecha(amplo_assina.leva(z, h, w, M, e, (fy, fx)), True); r = [len(B[q]), len(b), X, Y, int(np.ceil(w * e + fx - 1e-6)), int(np.ceil(h * e + fy - 1e-6))]; B[q] += b
            for j, k in u.items():
                if k == u[i]: A[q][j] = r
    for q in ESC: open(f'{sai}/pecas-{q}.bin', 'wb').write(B[q])
    json.dump(A, open(f'{sai}/pecas.json', 'w'), separators=(',', ':')); return len(J)
def um(a): R, n = a; sai = f'{R}/pronto/{n}'; os.makedirs(sai, exist_ok=True); return n, largo(R, n, sai), pecas(R, n, sai)
if __name__ == '__main__':
    R, *L = sys.argv[1:]
    with Pool(int(os.environ.get('CC_JUNTOS', 3))) as p:
        for r in p.imap_unordered(um, [(R, n) for n in L], 1): print(*r, flush=True)
