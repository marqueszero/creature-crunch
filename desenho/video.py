"""Prova em movimento: original à esquerda, novo à direita, com os tempos do jogo.
Uso: video.py SAIDA.mp4 CENA ARQUIVO SECAO FAIXA PRIMEIRO N [ESCALA] [SEGUNDOS]"""
import sys, os, json, subprocess, time
import numpy as np
from PIL import Image
from multiprocessing import Pool
from recorta import MIDIA, desenho
import desenha, mede, regua
FUNDO = (127, 158, 190)

def um(a):
    cena, i, pal, e = a
    im = np.array(desenho(cena, i)[0]); t = time.process_time()
    o, d = desenha.desenha(im, pal)
    t = time.process_time() - t
    g = desenha.outra_escala(d, pal, *im.shape[:2], e)
    f = mede.fidelidade(im, o); f.pop('d')
    return i, o, g, dict(cpu=round(t, 1), **{k: round(v, 4) for k, v in f.items()}, emendas=d['emendas'], **mede.pecas(im, o, d))

if __name__ == '__main__':
    saida, cena, arq, sec, fx, pri, n = sys.argv[1:8]
    e = int(sys.argv[8]) if len(sys.argv) > 8 else 0; seg = float(sys.argv[9]) if len(sys.argv) > 9 else 6
    seq = [f for f in MIDIA['cenas'][cena]['videos'][arq][int(sec)]['faixas'][int(fx)] if f[0] >= 0][int(pri):int(pri) + int(n)]
    D = MIDIA['cenas'][cena]['desenhos']; ids = sorted({f[0] for f in seq})
    x0 = min(D[i][5] for i in ids) - 6; y0 = min(D[i][6] for i in ids) - 4
    x1 = max(D[i][5] + D[i][3] for i in ids) + 6; y1 = max(D[i][6] + D[i][4] for i in ids) + 4
    e = e or max(1, int(min(960 / (x1 - x0), 1080 / (y1 - y0))))
    w, h = (x1 - x0) * e, (y1 - y0) * e; w += w % 2; h += h % 2
    pal = desenha.paleta_cena(cena)
    um((cena, ids[0], pal, e))                              # aquece a compilação uma vez só
    with Pool(int(os.environ.get('CC_JUNTOS', 4))) as p: R = {r[0]: r[1:] for r in p.imap_unordered(um, [(cena, i, pal, e) for i in ids])}
    pasta = os.path.join(os.environ.get('CC_TMP', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dados', 'tmp')) + '/quadros', os.path.basename(saida)[:-4]); os.makedirs(pasta, exist_ok=True)
    Q = {}
    for i in ids:
        q = Image.new('RGB', (w * 2 + 8, h), FUNDO); q.paste((20, 20, 24), (w, 0, w + 8, h))
        im, x, y = desenho(cena, i); p = ((x - x0) * e, (y - y0) * e)
        a = im.resize((im.width * e, im.height * e), 0); q.paste(a, p, a)
        b = Image.fromarray(R[i][1]); q.paste(b, (p[0] + w + 8, p[1]), b); Q[i] = np.array(q)
        Image.fromarray(R[i][0]).save(os.path.join(pasta, f'{i}.png')); q.save(os.path.join(pasta, f'par-{i}.png'))
        print(i, json.dumps(R[i][2]))
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w*2+8}x{h}', '-r', '24', '-i', '-',
                           '-c:v', 'libx264', '-crf', '12', '-preset', 'fast', '-threads', '4', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', saida], stdin=subprocess.PIPE)
    k = 0
    while k < seg * 24:
        for i, d in seq:
            for _ in range(d): ff.stdin.write(Q[i].tobytes()); k += 1
    ff.stdin.close(); ff.wait(); print(saida, w * 2 + 8, h, 'escala', e, 'quadros', k)
