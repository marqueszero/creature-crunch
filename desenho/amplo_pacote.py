"""Convert upscaled sheets to the pacote4k.py format (g.bin, p.bin and arte.json per scene).
  amplo_pacote.py SHEETS UPSCALED OUTPUT scene …
Read SHEETS/<folder>-NN.{png,json} and UPSCALED/<folder>-NN.k4b-c0-x4.png.
Prevent jitter by reusing upscaled pixels wherever adjacent drawings match at the
same original stage position."""
import sys, os, json, time, glob
import numpy as np
from scipy import ndimage as ndi
from PIL import Image
from multiprocessing import Pool
from recorta import MIDIA
from pacote4k import ESC, fecha, peca
from amplo_folhas import unicos, moldura, M
import amplo_assina, amplo_mao, desenha, pintura, fundos4k, mede
import amplo_fecha
E = 4

def vizinhos(c, u):
    """Map each drawing to up to 4 immediate predecessors on the same tracks and return the processing order."""
    antes = {}; ordem = []
    for arq in MIDIA['cenas'][c]['videos'].values():
        for sec in arq:
            for fx in sec['faixas']:
                q = []
                for d, _ in fx:
                    if d < 0 or (q and q[-1] == u[d]): continue
                    d = u[d]; q.append(d)
                    if d not in antes: antes[d] = []; ordem.append(d)
                    for j in q[-5:-1]:
                        if j != d and ordem.index(j) < ordem.index(d) and j not in antes[d]: antes[d].append(j)
    for d in sorted(set(u.values())):
        if d not in antes: antes[d] = []; ordem.append(d)
    return antes, ordem

def trava(o, x, y, K, refs):
    """Copy upscaled pixels from finished drawings wherever originals match exactly. Blend the seam. refs lists
    (o, x, y, K) tuples."""
    h, w = o.shape[:2]; feito = np.zeros((h, w), bool); S = K.astype(np.float32)
    for o2, x2, y2, K2 in refs:
        x0, y0, x1, y1 = max(x, x2), max(y, y2), min(x + w, x2 + o2.shape[1]), min(y + h, y2 + o2.shape[0])
        if x1 - x0 < 8 or y1 - y0 < 8: continue
        a = o[y0 - y:y1 - y, x0 - x:x1 - x]; b = o2[y0 - y2:y1 - y2, x0 - x2:x1 - x2]; ig = (np.abs(a.astype(int) - b).max(-1) <= 1) | ((a[..., 3] == 0) & (b[..., 3] == 0))
        if (ig & (a[..., 3] > 0)).sum() < 30: continue
        d = ndi.distance_transform_edt(np.pad(ig, 1))[1:-1, 1:-1]; p = np.clip((d - 1.5) / 2, 0, 1); p = p * ~feito[y0 - y:y1 - y, x0 - x:x1 - x]
        g = np.asarray(Image.fromarray(p.astype(np.float32)).resize(((x1 - x0) * E, (y1 - y0) * E), Image.BILINEAR))[..., None]; s = np.s_[(y0 - y) * E:(y1 - y) * E, (x0 - x) * E:(x1 - x) * E]
        S[s] = S[s] * (1 - g) + K2[(y0 - y2) * E:(y1 - y2) * E, (x0 - x2) * E:(x1 - x2) * E] * g; feito[y0 - y:y1 - y, x0 - x:x1 - x] |= p > .98
        if feito.mean() > .98: break
    return S

def um(a):
    c, i, o, K, cor, lugares, w, h = a; r = dict(cena=c, desenho=i, w=w, h=h); t = time.process_time(); saem = []
    try:
        im = o[M:-M, M:-M]; b = amplo_mao.amplo_tracos.borda(c, i); mac = not b and (im[..., 3] > 0).sum() > 250 and desenha.macio(im) >= .12 and i not in amplo_mao.amplo_letras.TEXTO.get(c, {}); ch = desenha.chapado(im); r.update(macio=bool(mac), chapado=round(ch, 3))
        if mac: base = amplo_assina.teto(im, pintura.sobe(im, True), pintura.M); faz = lambda e, f: pintura.no_lugar(base, h, w, e, f)
        else:
            u = amplo_assina.assina(o, K, cor, ch < .16 and (im[..., 3] > 250).sum() > 5000, desenha.paleta_cena(c)); u = amplo_mao.retoca(c, i, u, o); faz = lambda e, f: amplo_assina.leva(u, h, w, M, e, f)
        z = faz(4.5, (0., 0.)); m = mede.fidelidade(im, z); r.update(media=round(m['media'], 4), muito=round(m['muito'], 4), errados=mede.errados(im, z)[:8])
        for q, X, Y in lugares: saem.append(((q, i, X, Y), fecha(faz(ESC[q], (Y, X)) if not b else amplo_assina.leva(u, h + 2 * b, w + 2 * b, M - b, ESC[q], (Y, X)), True)))
    except Exception:
        import traceback; r['erro'] = traceback.format_exc()[-700:]
    r['cpu'] = round(time.process_time() - t, 2); return r, saem

def tarefas(c, folhas, amp, pede, so=None):
    """Yield the frame, stabilized upscale and requested positions for each drawing in animation order."""
    past = MIDIA['cenas'][c]['pasta']; onde = {}; aberta = {}
    for f in sorted(glob.glob(f'{folhas}/{past}-[0-9][0-9].json')):
        J = json.load(open(f))
        for i, p in J['pecas'].items(): onde[int(i)] = (f, p, J['cor'])
    def amplia(i):
        f, (X, Y, L, A), cor = onde[i]
        if f not in aberta: aberta[f] = np.asarray(Image.open(f"{amp}/{os.path.basename(f)[:-5]}.k4b-c0-x4.png").convert('RGB'))
        return aberta[f][Y * 4:(Y + A) * 4, X * 4:(X + L) * 4], cor
    u = unicos(c); antes, ordem = vizinhos(c, u); ult = {}; resta = {}
    for d in ordem:
        for j in antes[d]: resta[j] = resta.get(j, 0) + 1
    for d in ordem:
        if d not in onde: continue
        o, x, y = moldura(c, d); K, cor = amplia(d); o, K = amplo_assina.coluna(o, K, M, cor); K = np.where(np.repeat(np.repeat(ndi.maximum_filter(o[..., 3], 5) == 0, E, 0), E, 1)[..., None], np.uint8(cor), K); refs = [ult[j] for j in reversed(antes[d]) if j in ult]; S = trava(o, x, y, K, refs)
        if resta.get(d): ult[d] = (o, x, y, S)
        for j in antes[d]:
            resta[j] -= 1
            if not resta[j]: ult.pop(j, None)
        if so is None or d in so: yield c, d, o, S.round().astype(np.uint8), cor, list(pede[d]), o.shape[1] - 2 * M, o.shape[0] - 2 * M

def cena(c, folhas, amp, sai, p):
    m = MIDIA['cenas'][c]; D = m['desenhos']; pasta = f"{sai}/{m['pasta']}"; os.makedirs(pasta, exist_ok=True); u = unicos(c); tam = {}; pede = {}; onde = []
    for i, d in enumerate(D):
        k = u[i]; x, y, w, h = d[5], d[6], d[3], d[4]; v = []
        if c == 'Lab' and (i in (487, 509, 510, 511) or 439 <= i <= 443): z, x, y = peca(c, i); h, w = z.shape[:2]
        b = amplo_mao.amplo_tracos.borda(c, k); x, y, w, h = x - b, y - b, w + 2 * b, h + 2 * b        # a redrawn sprite may extend past its 1996 bounds
        tam[k] = w, h
        for q, e in ESC.items(): X, Y, (fy, fx) = desenha.lugar(x, y, e); pede.setdefault(k, {})[q, fx, fy] = 1; v.append((q, (q, k, fx, fy), X, Y))
        onde.append(v)
    desenha.paleta_cena(c); feitos = {}; R = []
    for r, s in p.imap_unordered(um, tarefas(c, folhas, amp, pede), 1): R.append(r); feitos.update(s)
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
    json.dump(arte, open(f'{pasta}/arte.json', 'w'), separators=(',', ':'))
    print(c, 'camadas fechadas:', amplo_fecha.cena(sai, c, p), flush=True)      # finish with sprites composited as in the game
    return len(R), [r for r in R if 'erro' in r], sum(r['cpu'] for r in R), {q: round(os.path.getsize(f'{pasta}/{q}.bin') / 1e6, 1) for q in ESC}

if __name__ == '__main__':
    folhas, amp, sai, *L = sys.argv[1:]
    with Pool(int(os.environ.get('CC_JUNTOS', 4))) as p:
        for c in L:
            t = time.time(); n, e, cpu, mb = cena(c, folhas, amp, sai, p); print(c, n, 'desenhos', len(e), 'erros', round(cpu), 's cpu', round(time.time() - t), 's', mb, flush=True)
            for r in e[:3]: print(r['desenho'], r['erro'])
