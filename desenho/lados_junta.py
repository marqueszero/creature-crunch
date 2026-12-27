"""Add the side panels to a scene package.
  py.sh lados_junta.py READY PACKAGE folder …
PACKAGE/<folder>/ contains g.bin, p.bin and arte.json. Add largo-g.webp and largo-p.webp, append extended
sprites from pecas.json to the binary files and update their records.
On sides with foreground objects (lados_sobra.ATRAS), clip crossing sprites at the edge so the browser
cannot draw them over those objects.
Set the scene's largo (wide) flag separately in the index. lados.json stores the original state so reruns
cannot duplicate or trim twice. Remove that file first after rebuilding the scene with the upscaler."""
import sys, os, io, json, shutil
from PIL import Image
from lados_sobra import ATRAS
PALCO = dict(g=2880, p=1440)
def apara(b, r, q, lados):
    """Return (bytes, record without starting offset) for a sprite clipped to the edge,
    or None if it stays inside."""
    X, L = r[2], r[4]; a = max(-X, 0) if 'e' in lados else 0; z = min(PALCO[q] - X, L) if 'd' in lados else L
    if a == 0 and z == L: return None
    if z - a < 1: o = io.BytesIO(); Image.new('RGBA', (1, 1)).save(o, 'WEBP', lossless=True); return o.getvalue(), [0 if a else PALCO[q] - 1, r[3], 1, 1]
    im = Image.open(io.BytesIO(b[r[0]:r[0] + r[1]])).crop((a, 0, z, r[5])); o = io.BytesIO(); im.save(o, 'WEBP', quality=95, method=4, alpha_quality=100); return o.getvalue(), [X + a, r[3], z - a, r[5]]
def junta(pronto, pac, n):
    a, b = f'{pronto}/{n}', f'{pac}/{n}'; marca = b + '/lados.json'; J = json.load(open(b + '/arte.json')); P = json.load(open(a + '/pecas.json')) if os.path.exists(a + '/pecas.json') else dict(g={}, p={}); conta = [0, 0]
    v = json.load(open(marca)) if os.path.exists(marca) else dict(tamanho={q: os.path.getsize(f'{b}/{q}.bin') for q in 'gp'}, antes=dict(g={}, p={}))
    for q in 'gp':
        for i, r in v['antes'][q].items(): J[q][int(i)] = r
        d = open(f'{b}/{q}.bin', 'rb').read()[:v['tamanho'][q]]; fim = [d]; t = len(d); novo = {}; feito = {}
        if P[q]: x = open(f'{a}/pecas-{q}.bin', 'rb').read(); fim.append(x); novo = {int(i): [r[0] + t, *r[1:]] for i, r in P[q].items()}; t += len(x); conta[0] += len(novo)
        for i, r in enumerate(J[q]):
            if not r or i in novo or n not in ATRAS: continue
            k = tuple(r)
            if k not in feito:
                c = apara(d, r, q, ATRAS[n]); feito[k] = c and [t, len(c[0]), *c[1]]
                if c: fim.append(c[0]); t += len(c[0])
            if feito[k]: novo[i] = feito[k]; conta[1] += 1
        v['antes'][q] = {i: J[q][i] for i in novo}
        for i, r in novo.items(): J[q][i] = r
        open(f'{b}/{q}.bin.novo', 'wb').write(b''.join(fim))
    json.dump(J, open(b + '/arte.json.novo', 'w'), separators=(',', ':')); json.dump(v, open(marca + '.novo', 'w'))
    for f in ('lados.json', 'g.bin', 'p.bin', 'arte.json'): os.replace(f'{b}/{f}.novo', f'{b}/{f}')
    for f in ('largo-g.webp', 'largo-p.webp'): shutil.copyfile(f'{a}/{f}', f'{b}/{f}')
    return conta[0] // 2, conta[1] // 2
if __name__ == '__main__':
    for n in sys.argv[3:]: print(n, '%d continuados, %d aparados' % junta(sys.argv[1], sys.argv[2], n))
