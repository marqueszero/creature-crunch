"""Muitos desenhos de uma vez, com medidas. Uso: lote.py PASTA --acaso N SEMENTE | --lista ARQUIVO | cena:indice …  → PASTA/<n>.png, par em PASTA/par, relatorio.jsonl"""
import sys, os, json, random, time
import numpy as np
from PIL import Image
from multiprocessing import Pool
from recorta import MIDIA, desenho
import desenha, mede

def um(a):
    n, c, i, pasta = a
    try:
        im = np.array(desenho(c, i)[0]); pal = desenha.paleta_cena(c); t = time.process_time()
        o, d = desenha.desenha(im, pal); t = time.process_time() - t
        m = mede.fidelidade(im, o); m.pop('d')
        Image.fromarray(o).save(f'{pasta}/{n:05d}.png', compress_level=3); Image.fromarray(im).save(f'{pasta}/{n:05d}-o.png')
        return dict(n=n, cena=c, desenho=i, w=im.shape[1], h=im.shape[0], cpu=round(t, 2), cores=len(d['pal']), emendas=d['emendas'],
                    chapado=round(desenha.chapado(im), 3), media=round(m['media'], 4), muito=round(m['muito'], 4), linhas=len(d['linhas']), errados=mede.errados(im, o)[:12], buracos=mede.interrompidas(im, o, d)[:12], **mede.pecas(im, o, d))
    except Exception as e:
        import traceback
        return dict(n=n, cena=c, desenho=i, erro=traceback.format_exc()[-400:])

if __name__ == '__main__':
    pasta, *a = sys.argv[1:]; os.makedirs(pasta, exist_ok=True)
    if a[0] == '--acaso':
        t = [(c, i) for c, m in MIDIA['cenas'].items() for i in range(len(m['desenhos']))]; random.Random(int(a[2])).shuffle(t); L = sorted(t[:int(a[1])])
    else:
        if a[0] == '--lista': a = open(a[1]).read().split('\n')
        a = [s for s in a if s]; L = [(s.rsplit(':', 1)[0], int(s.rsplit(':', 1)[1])) for s in a]
    j = int(os.environ.get('CC_JUNTOS', 4)); t0 = time.time()
    with Pool(j) as p:
        p.map(desenha.paleta_cena, sorted({c for c, _ in L}), 1); t1 = time.time()
        with open(pasta + '/relatorio.jsonl', 'w') as f:
            for r in p.imap_unordered(um, [(n, c, i, pasta) for n, (c, i) in enumerate(L)], 1): f.write(json.dumps(r) + '\n'); f.flush()
    print('paletas', round(t1 - t0, 1), 's; desenhos', len(L), 'em', round(time.time() - t1, 1), 's, juntos', j)
