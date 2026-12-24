"""Monta a arte nova de cenas inteiras, na mesma ordem de desenhos do midia.json.
Uso: pacote4k.py SAIDA [--parte K/N] [--so N_DESENHOS] [cena …]
Sai, por cena:  SAIDA/<pasta>/g.bin e p.bin   desenhos em WebP, um atrás do outro (g = 4,5 vezes, p = 2,25 vezes)
                SAIDA/<pasta>/arte.json       { g: [[início, bytes, X, Y, L, A] | null, …], p: […] }  X, Y = canto no palco novo, em pixel inteiro
                SAIDA/<pasta>/relatorio.jsonl um desenho por linha: caminho usado e o que o verificador viu
4,5 não é inteiro: a sobra do lugar (fase) entra na pintura, e por isso o mesmo desenho em casa par e ímpar são dois arquivos."""
import sys, os, json, time, io
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from multiprocessing import Pool
from recorta import MIDIA, desenho, acerta
import desenha, mede, pintura, lab_frente

ESC = dict(g=4.5, p=2.25)

def peca(c, i):
    """O desenho do disco com a borda acertada e, no laboratório, continuado pela lateral: (im, x, y). Clique e máscara seguem os de 1996."""
    im, x, y = desenho(c, i); im = np.array(im)
    return (lab_frente.estende(i, im, x, y) if c == 'Lab' else None) or (acerta(im, x), x, y)

def fecha(o, pintado):
    b = io.BytesIO(); im = Image.fromarray(o)
    if o[..., 3].min() == 255: im = im.convert('RGB')
    if pintado: im.save(b, 'WEBP', quality=90, method=4, alpha_quality=100)
    else: im.save(b, 'WEBP', lossless=True, quality=40, method=3)
    return b.getvalue()

# Escolhido no olho, por trecho inteiro para o estilo não mudar no meio da animação: redemoinho do Wesley, e o Brian de longe, que em curva fecha a cara.
PINTADOS = {'Laundry': range(1072, 1100), 'Pool': range(1150, 1155), 'Intro Sc.A': range(6, 36)}

def caminho(cena, i, im):
    """curva: quase tudo (19.980 de 20 mil). macio: mancha esfumada (nuvem, rastro). pintura: riscos embolados demais para traço (redemoinho)."""
    if (im[..., 3] > 0).sum() > 250 and desenha.macio(im) >= .12: return 'macio'
    return 'pintura' if i in PINTADOS.get(cena, ()) or (im[..., 3] > 250).sum() > 5000 and desenha.chapado(im) < .16 else 'curva'

def devolve(im, m, f, faz):
    """Risco quase da cor do fundo (galho no arbusto) não dá curva: ali, e só ali, entra a pintura de 1996 suavizada."""
    h, w = m.shape; M = ndi.gaussian_filter(((f <= 45) & ndi.binary_dilation(m, np.ones((3, 3)), iterations=3)).astype(np.float32), .7)
    yy, xx = np.nonzero(M > .01); y0, y1, x0, x1 = max(yy.min() - 1, 0), min(yy.max() + 2, h), max(xx.min() - 1, 0), min(xx.max() + 2, w); C = [ndi.spline_filter(im[..., k].astype(np.float32), 3) for k in range(3)]
    def novo(e, fase):
        o = faz(e, fase); s = np.s_[int(y0 * e):int(y1 * e), int(x0 * e):int(x1 * e)]; q = o[s].astype(np.float32); H, W = q.shape[:2]
        em = np.meshgrid((s[0].start + np.arange(H) + .5 - fase[0]) / e - .5, (s[1].start + np.arange(W) + .5 - fase[1]) / e - .5, indexing='ij')
        k = ndi.map_coordinates(M, em, order=1, mode='nearest')[..., None] * (q[..., 3:] >= 254)
        q[..., :3] = q[..., :3] * (1 - k) + np.stack([ndi.map_coordinates(c, em, order=3, mode='nearest', prefilter=False) for c in C], -1) * k; o = o.copy(); o[s] = q.round().clip(0, 255); return o
    return novo

def um(a):
    c, i, lugares = a; im = peca(c, i)[0]; h, w = im.shape[:2]; r = dict(cena=c, desenho=i, w=w, h=h); t = time.process_time(); saem = []
    try:
        if not (im[..., 3] > 0).any(): return r | dict(caminho='vazio'), []
        r['caminho'] = k = caminho(c, i, im)
        if k == 'curva':
            pal = desenha.paleta_cena(c); o, d = desenha.desenha(im, pal); faz = lambda e, f: desenha.outra_escala(d, pal, h, w, e, f)
            m, f = mede.fraco(im, o)
            if m.sum() >= 40: faz = devolve(im, m, f, faz); o = faz(4.5, (0., 0.)); r['fraco'] = int(m.sum())
            r.update(buracos=mede.interrompidas(im, o, d)[:12], **mede.pecas(im, o, d))
        else: base = pintura.sobe(im, k == 'macio'); faz = lambda e, f: pintura.no_lugar(base, h, w, e, f); o = faz(4.5, (0., 0.))
        m = mede.fidelidade(im, o); r.update(media=round(m['media'], 4), muito=round(m['muito'], 4), errados=mede.errados(im, o)[:8], chapado=round(desenha.chapado(im), 3))
        for q, X, Y in lugares:                             # q = escala; X, Y = um lugar com essa fase
            saem.append(((q, i, X, Y), fecha(faz(ESC[q], (Y, X)), k != 'curva')))
    except Exception:
        import traceback; r['erro'] = traceback.format_exc()[-600:]
    r['cpu'] = round(time.process_time() - t, 2); return r, saem

def cena(c, sai, p, so=0, refaz=None):
    """refaz: números de desenho a pintar de novo; os outros saem do pacote que já está em `sai`."""
    m = MIDIA['cenas'][c]; D = m['desenhos'][:so or None]; pasta = f"{sai}/{m['pasta']}"; os.makedirs(pasta, exist_ok=True)
    primeiro = {}; tam = {}; pede = {}; onde = []
    for i, d in enumerate(D):
        x, y, w, h = d[5], d[6], d[3], d[4]                 # borda do palco e laboratório: o mesmo desenho em outro lugar não é a mesma peça
        if c == 'Lab' and (i in (487, 509, 510, 511) or 439 <= i <= 443): z, x, y = peca(c, i); h, w = z.shape[:2]
        k = primeiro.setdefault((*d[:5], x if x <= 0 else 1), i); v = []; tam[k] = w, h
        for q, e in ESC.items():
            X, Y, (fy, fx) = desenha.lugar(x, y, e); pede.setdefault(k, {})[q, fx, fy] = 1; v.append((q, (q, k, fx, fy), X, Y))
        onde.append(v)
    desenha.paleta_cena(c); feitos = {}; R = []; todos = pede
    if refaz is not None:
        velha = json.load(open(f'{pasta}/arte.json')); bins = {q: open(f'{pasta}/{q}.bin', 'rb').read() for q in ESC}; pede = {k: v for k, v in todos.items() if k in {primeiro[(*D[i][:5], D[i][5] if D[i][5] <= 0 else 1)] for i in refaz}}
        for i, v in enumerate(onde):
            for q, k, X, Y in v:
                a = velha[q][i]
                if a and k[1] not in pede and k not in feitos: feitos[k] = bins[q][a[0]:a[0] + a[1]]
        R = [r for r in map(json.loads, open(f'{pasta}/relatorio.jsonl')) if r['desenho'] not in pede]
    L = sorted(pede, key=lambda i: -D[i][3] * D[i][4])
    for r, saem in p.imap_unordered(um, [(c, i, list(pede[i])) for i in L], 1): R.append(r); feitos.update(saem)
    arte = dict(g=[], p=[])
    for q in ESC:
        lugar = {}; n = 0
        with open(f'{pasta}/{q}.bin.novo', 'wb') as f:
            for v in onde:
                _, k, X, Y = next(x for x in v if x[0] == q)
                if k not in feitos: arte[q].append(None); continue
                if k not in lugar: b = feitos[k]; f.write(b); lugar[k] = (n, len(b)); n += len(b)
                w, h = tam[k[1]]; e = ESC[q]; arte[q].append([*lugar[k], X, Y, int(np.ceil(w * e + k[2] - 1e-6)), int(np.ceil(h * e + k[3] - 1e-6))])
        os.replace(f'{pasta}/{q}.bin.novo', f'{pasta}/{q}.bin')
    with open(f'{pasta}/relatorio.jsonl', 'w') as f:
        for r in sorted(R, key=lambda r: r['desenho']): f.write(json.dumps(r) + '\n')
    json.dump(arte, open(f'{pasta}/arte.json', 'w'), separators=(',', ':'))  # por último: cena com arte.json está inteira
    return len(L), sum('erro' in r for r in R), sum(r.get('cpu', 0) for r in R), {q: os.path.getsize(f'{pasta}/{q}.bin') for q in ESC}

if __name__ == '__main__':
    sai, *a = sys.argv[1:]; so = 0; parte = (0, 1)
    if '--refaz' in a:                                      # {cena: [desenhos]}, no pacote que já está em SAIDA
        k = a.index('--refaz'); Q = json.load(open(a[k + 1]))
        with Pool(int(os.environ.get('CC_JUNTOS', 6))) as p:
            for c, L in Q.items():
                if os.path.exists(f"{sai}/{MIDIA['cenas'][c]['pasta']}/arte.json"): print(c, cena(c, sai, p, refaz=L), flush=True)
        sys.exit()
    if '--so' in a: k = a.index('--so'); so = int(a[k + 1]); del a[k:k + 2]
    if '--parte' in a: k = a.index('--parte'); parte = tuple(int(z) for z in a[k + 1].split('/')); del a[k:k + 2]
    peso = lambda c: sum(d[3] * d[4] for d in MIDIA['cenas'][c]['desenhos'])
    L = a or sorted(MIDIA['cenas'], key=peso, reverse=True)
    if not a:                                               # reparte por peso: cada cena vai à parte mais leve
        q = [0] * parte[1]; minhas = []
        for c in L:
            j = q.index(min(q)); q[j] += peso(c)
            if j == parte[0]: minhas.append(c)
        L = minhas
    t0 = time.time()
    with Pool(int(os.environ.get('CC_JUNTOS', 4))) as p:
        for c in L:
            if os.path.exists(f"{sai}/{MIDIA['cenas'][c]['pasta']}/arte.json"): continue
            t = time.time(); n, e, cpu, b = cena(c, sai, p, so); print(c, n, 'desenhos', e, 'erros', round(cpu), 's cpu', round(time.time() - t), 's', {k: f'{v / 1e6:.1f} MB' for k, v in b.items()}, flush=True)
    print('tudo', round(time.time() - t0), 's')
