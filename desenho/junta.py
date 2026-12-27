"""Combine the drawing batch, backgrounds and wide rooms into the game package and check against midia.json.
  junta.py BATCH BACKGROUNDS DEST [--parcial]
DEST/indice.json contains {versao, cenas: {name: {pasta, fundo, largo, g, p}}} for version and scenes with
folder, background, wide flag and download byte counts g and p."""
import sys, os, json, glob, shutil
from recorta import RAIZ
if __name__ == '__main__':
    lote, fundos, sai = [a for a in sys.argv[1:] if a[0] != '-']; parcial = '--parcial' in sys.argv; M = json.load(open(RAIZ + '/midia.json'))['cenas']
    onde = {os.path.basename(d): d for p in sorted(glob.glob(lote + '/parte-*/')) for d in glob.glob(p + '*') if os.path.exists(d + '/arte.json')}; I, falta = {}, []
    for nome, c in M.items():
        n = c['pasta']; d = onde.get(n); f = f'{fundos}/{n}'; de = f'{sai}/cenas/{n}'
        if not d or (c.get('fundo') and not os.path.exists(f + '/fundo-g.webp')): falta.append((nome, 'desenhos' if not d else 'fundo')); continue
        A = json.load(open(d + '/arte.json')); D = c['desenhos']; os.makedirs(de, exist_ok=True)
        for t, e in (('g', 4.5), ('p', 2.25)):
            z = os.path.getsize(f'{d}/{t}.bin'); assert len(A[t]) == len(D), nome
            for a, q in zip(A[t], D):
                if a: assert a[0] + a[1] <= z and a[2] <= q[5] * e + 1 and a[3] <= q[6] * e + 1, (nome, a, q)
        L = [(d, x) for x in ('g.bin', 'p.bin', 'arte.json')] + [(f, x) for x in sorted(os.listdir(f)) if x in ('fundo-g.webp', 'fundo-p.webp', 'largo-g.webp', 'largo-p.webp')] if os.path.isdir(f) else [(d, x) for x in ('g.bin', 'p.bin', 'arte.json')]
        for a, x in L:
            u, v = f'{a}/{x}', f'{de}/{x}'
            if not os.path.exists(v) or os.path.getsize(v) != os.path.getsize(u) or os.path.getmtime(v) < os.path.getmtime(u): shutil.copy2(u, v)
        t = lambda k: sum(os.path.getsize(f'{de}/{x}') for x in os.listdir(de) if x in (f'{k}.bin', f'fundo-{k}.webp', f'largo-{k}.webp'))
        I[nome] = dict(pasta=n, fundo=bool(c.get('fundo')), largo=os.path.exists(de + '/largo-g.webp'), vazios=sum(a is None for a in A['g']), g=t('g'), p=t('p'))
    if falta and not parcial: sys.exit(f'faltam {len(falta)}: {falta}')
    json.dump(dict(versao=1, cenas=I), open(sai + '/indice.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    print(f'{len(I)} de {len(M)} cenas, g {sum(c["g"] for c in I.values()) / 1e6:.0f} MB, p {sum(c["p"] for c in I.values()) / 1e6:.0f} MB, {sum(c["vazios"] for c in I.values())} desenhos vazios; faltam {falta}')
