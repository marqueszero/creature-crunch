"""A prova de amplo_some.py: apaga de propósito, na memória, 219 detalhes marcados à mão (LISTA) e pedaços de traço sorteados, e conta quantos ela acusa, por tipo e por tamanho. Nada do pacote muda.
Uso: PROG=amplo_some_prova.py amplo_some.sh PACOTE SAIDA [--trechos 600] [--limiar 14] [--g0 .6] [--emin 10]      grava SAIDA/prova.json. Rode de novo quando mudar o limiar ou o jeito de medir.
Modos: tudo (vira a cor em volta), metade (só um lado), borrado, desbotado (sobra 30% da força). Detalhe que ela já acusa antes de apagar sai da conta limpa."""
import sys, os, json, random, collections, multiprocessing as mp
import numpy as np
from scipy import ndimage as ndi
import amplo_some as S
from amplo_some import abre
from amplo_folhas import unicos
from pacote4k import peca
from recorta import MIDIA
K, P = S.K, S.P; MODOS = 'tudo', 'metade', 'borrado', 'desbotado'; TAM = 1, 2, 3, 4, 6, 9

def lista():
    """[(tipo, cena, desenho, caixa em pontos de 1996)], marcadas à mão olhando 1996 e o novo."""
    return [(t.split(":")[0], c, int(i), tuple(map(float, t.split(":")[1].split(",")))) for c, i, q in (l.split("|") for l in LISTA.strip().splitlines()) for t in q.split()]

LISTA = """
Lab|102|nariz:32.8,52.6,36.5,55.7 olho:28,49.8,33.6,52.6 boca:25,57.5,31,61.5
Lab|254|olho:9,50,14,53 olho:16.5,50,22,53.2 nariz:11.5,52.6,16.2,55.6 mancha:30.5,38.5,33.6,43
Lab|610|nariz:45.9,46.5,50.6,49 olho:44,44.3,49.5,46.6 boca:36,51.8,42.5,55.8
Hall 2|300|nariz:7.5,34.6,11.5,37.3 olho:9.6,31,17.3,34.1 boca:16,37.4,21,41.8
Hall 2|460|nariz:11.5,36.5,16.2,40 olho:16,33.8,22.5,36.9
Hall 3|237|boca:5.5,25.3,8.5,28.5 olho:4,21.3,7.8,24.5
Hall 3|456|olho:15.2,32.9,21.5,35.2 nariz:12.4,34.8,16.6,38 boca:18,38,23.6,43 mancha:26,28.2,28.9,31.3
Bedroom|317|boca:14.5,54.5,20.5,59 mancha:24.5,37.8,29.3,43.8
Hall 1|370|olho:11.8,44,18.5,48.3 nariz:7.5,48.5,12.5,51.2 mancha:26,38.5,30,42.8
Hall 1|428|olho:13.8,28.8,17.6,31.4 nariz:8.3,31.2,13.4,35.3
Bathroom|248|olho:40,57.6,50,64.2 olho:52.5,59,62,64.5 mancha:17.5,47.3,23.5,54.3
Library|397|nariz:43.6,55,49,60 olho:37.5,51,44,55.8 dente:40.5,61.2,43.6,64 boca:43,62.8,49,68
Lab Closet|71|nariz:45.5,74.5,53.5,79.3 olho:39.7,68.5,43.7,72.3 olho:50.5,67.3,62,73.5 boca:28.5,78.5,40.5,86 mancha:24,49.5,30.5,56
Hall Closet|613|nariz:25,83.5,32,88.3 olho:28.5,79.3,40.5,85 dedo:86,119,94,130 dedo:18,131,25,139
Bedroom 1 Closet|170|dedo:5.5,51,11,61.5 nariz:62.5,55.3,68.2,58.5 olho:65.5,50.5,72,54
Bedroom 1 Closet|353|nariz:33.3,58,38.5,61.6 olho:37,54.6,43.3,58.7 mancha:10.5,47.7,15.3,53.2
Bedroom 2|247|mancha:16,28,23,36.5
Bedroom 2 Closeup|17|botao:206,226.5,215,235.3 botao:191,223.5,205,230.5 nariz:133.5,194.5,153,205.5
Hall 1|305|dente:8,4,10.5,7
Bathroom|646|dente:15,14,19.5,18.5 dente:18,22.5,21.5,27
Bathroom|1097|dente:19.5,6.5,23.5,11 dente:9.5,15.5,13,19
Bedroom 2|467|olho:10,64,16,70.5 nariz:11,70.8,15.5,74.8 mancha:41,53,46.8,60
Hall 2|600|dente:5.5,3.2,10,5.8
Hall 1|217|dente:21.3,15.5,25,26 traco:41,37,49.5,64
Hall 2|261|olho:6.4,8.8,8.8,11.6 olho:11,5.8,15.7,13
Hall 1|419|olho:5.8,8.6,10.6,12.8
Hall Closet|514|olho:5.5,22.5,13,29.8 olho:7.6,24.4,9.8,27.6 olho:41.3,28,45.7,33.5 boca:42.5,36,48.5,45.5 botao:25.5,28,35.5,39.5
Hall Closet|569|olho:16.7,10.3,19.4,13.3 dente:20.7,17.8,25.2,22.3 mancha:5.5,10.5,8.5,13.3
Intro Sc.A|10|olho:13.3,14.3,18.2,21.5 nariz:17.5,19.2,20.7,22.5 boca:15.8,22,21.3,26
Intro Sc.A|14|olho:14,15.5,19,23.5 nariz:18,20.5,21.5,24
Intro Sc.A|20|olho:18,21,21,24.6 traco:16.2,13.5,20.7,18.7 nariz:20.3,24.4,24.3,27.6
Intro Sc.A|37|olho:40.5,36,44.8,41.6 nariz:42.5,42.2,48,46 boca:35.5,47.5,50,53.5 dedo:23,62.5,33.5,72
Intro Sc.B|28|olho:118,121,137,140 nariz:149,174,172,192 boca:131,200,173,234 traco:86,245,114,262
Intro Sc.B|16|dente:38.5,23.5,43.2,31.5 traco:44,37.5,60.5,50
Intro Sc.B|5|olho:24.5,26.5,36.5,33
Intro Sc.F|2|nariz:70,88,96,106 olho:15,73,33,92 boca:63,130,90,141
Intro Sc.F|14|dedo:104,93,123,124
Intro Sc.H|9|olho:14,27.5,22.5,36 olho:27,46.5,38.5,62.5
Intro Sc.H|18|olho:44,35.5,54,44
Intro Sc.I|20|olho:76,60,80.7,65 olho:86.5,58.2,90.8,63 nariz:81.5,69.5,90.5,74.5 boca:68,74.5,93.5,84 dedo:0,98,14,108 dedo:128,117,142,128
Intro Sc.I|30|olho:23,62.8,28.5,67 nariz:22,67,32.5,74 dente:35.5,72.5,40.5,78 traco:25,45.8,37,48.8
Intro Sc.I|40|olho:50,56,55,61.3 nariz:53.5,63,62,69 boca:41.5,67.8,66,78
Inventory|3|botao:44.5,29.5,53,37.5 botao:59.5,30,68,38
Inventory|8|letra:47.5,34,60,66
Inventory|14|letra:86.5,67,92.5,88 letra:111.5,71,123,92 mancha:112,53,120,58.5
Inventory|18|letra:52.5,32,63.5,50 letra:107,37.5,123,63
Library Closeup|0|letra:139,0,172,24 letra:122,36,139,56 olho:115,152,139,167 traco:220,152,246,182
Library Closeup|5|letra:39,53,57,79 letra:136,80,156,106 mancha:219,66,233,95
Credits|0|letra:0,0,8,16 letra:0,60,9,76 letra:180.5,30,190,46 letra:180,90,188.5,106
Titles|5|letra:0,0,13.5,25 letra:0,41,10.5,66 letra:129,0,143,25
Lab Closet|267|dedo:43.5,0,52.5,11 dedo:50,6,60,15.5 dedo:49,18,58.5,24.5
Lab Closet|503|dedo:136,139,157,152 mancha:192,99,214,126 nariz:71,48,83,60 mancha:75,154,90,165
Lab Closet|534|olho:13.5,19,19,27.5 nariz:14,27.5,19,33 dente:13,33.8,15.6,37.6 traco:14.5,12,28,17.5
Lab Closet|542|nariz:18.5,20,27.5,26 dente:22,28.5,25.5,36 dente:15,39.5,19.5,45 traco:32,5,46.5,18.5
Lab Closet|114|mancha:70.5,35,76.5,41 dedo:88,71,96.5,81.5 dedo:17,69,23.5,78
Intro Front Door|10|dedo:27,57,51,87 traco:26,14,37,24.5
Intro Front Door|61|olho:15,26.5,21,34.5 mancha:40.5,29.5,53.5,45
Intro Front Door|93|botao:60.5,141.5,69,153.5 dedo:75,84.5,88,92
Intro Drod Closeup|21|olho:105,282,118.5,295.5 olho:78.5,303,89,313 nariz:93,297,114,331 traco:192,262,212,312 traco:138,262,160,277
Intro Lab Wide|127|dedo:74.5,3.5,80.5,12 dedo:10.5,11.5,15.5,20.5
Intro Lab Wide|141|dedo:42.5,3,52.5,9 dedo:47.5,8.3,57,13
Intro Lab Wide|198|dedo:21,2,28,9.5 traco:19.5,12.5,25.5,18.5
Intro Sc.K|23|traco:28.5,5.5,40,20.5 boca:20.5,34,27,46.5 traco:19.3,12,22.7,19.5
Intro Sc.K|162|olho:143,171.5,151.5,182.5 olho:158.5,163.5,164.5,174 nariz:154.5,172.5,170,188.5 dente:157,204.5,163,214.5 dedo:177.5,306,188.5,319 traco:142,60,162,81.5 botao:149,282,161,298
Intro Sc.K|166|olho:123.5,109,130,119.5 nariz:132,112,146,127.5 dente:127,134.5,133,146 traco:70,131,84,145.5 dedo:16,152.5,33,165.5 botao:119,202.5,130,216
Lab|171|mancha:37.5,37.5,42.5,44.5 dedo:60.5,41,67.5,47 dedo:62.5,51,68,57
Intro Sc.M|20|olho:154,183,165,202.5 olho:185,174,202,229 nariz:181,247,199,265 dente:186,267.5,196,291 dente:176,294,183,314.5 traco:92,271,124,298
Intro Sc.M|22|dedo:538,0,560,22 dedo:508,78,533,104
Hall 2|209|olho:20.5,33.2,27.5,41 olho:14,32,21,39.3 traco:34.5,47.5,41,54.5
Hall 1|226|olho:71,57.5,83.5,67.3 nariz:79.5,64.5,88.5,69.8 dente:77.5,71.8,82,81 traco:94,90.5,103.5,109
Bathroom|1136|olho:35.5,30,43,42 traco:43.5,48.5,51.5,55
Bathroom|680|mancha:56.5,80.5,63,87.3 nariz:60.5,109,66.5,114.5 boca:43.5,108.5,58,117 traco:72,45,77,61
Intro Lab Wide|372|botao:46.5,46.5,56.5,63 botao:57.5,48,65.5,62 botao:45,231,52.5,240.5
Intro Lab Wide|80|botao:141.5,66,150.5,85.5 botao:86.5,92,93.5,101 botao:116,109.5,126.5,120
Bedroom 1 Closet|94|traco:16,19,24,22.2
"""

def apaga(g, X, Y, x, y, B, modo='tudo'):
    """Tira do desenho novo o que há na caixa B (pontos de 1996): vira vazio se em volta é vazio, senão a cor mais comum em volta, sem contar o contorno."""
    if modo == 'metade': B = (B[0], B[1], (B[0] + B[2]) / 2, B[3]) if B[2] - B[0] > B[3] - B[1] else (B[0], B[1], B[2], (B[1] + B[3]) / 2)
    g = g.copy(); H, W = g.shape[:2]; x0, y0, x1, y1 = [int(round((v + (x, y)[k % 2]) * K - (X, Y)[k % 2])) for k, v in enumerate(B)]; x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H); f = 5
    s = np.s_[max(y0 - f, 0):y1 + f, max(x0 - f, 0):x1 + f]; p = g[y0:y1, x0:x1]
    if modo == 'borrado':
        t = min(B[2] - B[0], B[3] - B[1]) * K * .3; z = g[s].astype(np.float32); z[..., :3] *= z[..., 3:] / 255; z = np.stack([ndi.gaussian_filter(z[..., k], t) for k in range(4)], -1); z[..., :3] /= np.maximum(z[..., 3:] / 255, .01); a, b = y0 - max(y0 - f, 0), x0 - max(x0 - f, 0); p[:] = z[a:a + y1 - y0, b:b + x1 - x0].clip(0, 255); return g
    m = np.ones((H, W), bool); m[y0:y1, x0:x1] = False; v = g[s][m[s]]
    if (v[:, 3] < 30).mean() > .45: p[..., 3] = p[..., 3] * (.3 if modo == 'desbotado' else 0); return g
    v = v[v[:, 3] > 200]; cl = v[v[:, :3].max(-1) > 75]; v = cl if len(cl) > .2 * len(v) else v; q, n = np.unique(v[:, :3] // 12, axis=0, return_counts=True); cor = v[(v[:, :3] // 12 == q[n.argmax()]).all(-1)][:, :3].mean(0)
    k = .3 if modo == 'desbotado' else 0; p[..., :3] = np.where(p[..., 3:] > 0, cor * (1 - k) + p[..., :3] * k, p[..., :3]).round(); return g

def perto(o, x, y, r, B, f=16):
    """1996 e novo só em volta de B, com folga f: mesma conta, muito mais rápida."""
    h, w = o.shape[:2]; x0, y0, x1, y1 = max(int(B[0]) - f, 0), max(int(B[1]) - f, 0), min(int(B[2]) + f, w), min(int(B[3]) + f, h); O, N = S.alinha(o, x, y, r); s = np.s_[y0:y1 + 2 * P, x0:x1 + 2 * P]
    V = S.mapa(O[s], N[2 * y0:2 * (y1 + 2 * P), 2 * x0:2 * (x1 + 2 * P)]); a, b = P - y0, P - x0; return float(V[max(int(B[1]) + a - 1, 0):int(np.ceil(B[3])) + a + 1, max(int(B[0]) + b - 1, 0):int(np.ceil(B[2])) + b + 1].max(initial=0))

def mao(a):
    pac, (t, c, i, B) = a; o, x, y = peca(c, i); r = abre(pac, c)(i); g = np.asarray(r[0]); return dict(tipo=t, cena=c, desenho=i, tam=max(B[2] - B[0], B[3] - B[1]), antes=perto(o, x, y, r, B), **{m: perto(o, x, y, (apaga(g, *r[1:], x, y, B, m), *r[1:]), B) for m in MODOS})

def trecho(a):
    """Um pedaço de traço ou de mancha clara, de tamanho t, sorteado e apagado do novo."""
    pac, c, i, sem = a; R = []; sor = np.random.default_rng(sem); o, x, y = peca(c, i); r = abre(pac, c)(i)
    if r is None or min(o.shape[:2]) < 10: return R
    O, _ = S.alinha(o, x, y, r); g = np.asarray(r[0]); h, w = o.shape[:2]; claro = sem % 3 == 0; D = (np.abs(O - (ndi.grey_opening if claro else ndi.grey_closing)(O, (7, 7, 1))).max(-1) > 60)[P:-P, P:-P]; yy, xx = np.nonzero(D)
    if len(yy) < 8: return R
    e = ndi.binary_dilation(D, np.ones((3, 3))); gy = (((np.arange(g.shape[0]) + .5 + r[2]) / K - y).clip(0, h - 1)).astype(int); gx = (((np.arange(g.shape[1]) + .5 + r[1]) / K - x).clip(0, w - 1)).astype(int); E = e[gy][:, gx]
    for t in TAM:
        k = sor.integers(len(yy)); cy, cx = yy[k] + .5, xx[k] + .5; q = np.hypot(((np.arange(g.shape[0]) + .5 + r[2]) / K - y - cy)[:, None], (np.arange(g.shape[1]) + .5 + r[1]) / K - x - cx); m = E & (q < t / 2 + .5); L = np.s_[max(int((cy + y - t - 6) * K - r[2]), 0):int((cy + y + t + 6) * K - r[2]), max(int((cx + x - t - 6) * K - r[1]), 0):int((cx + x + t + 6) * K - r[1])]
        if not m[L].any() or E[L].all(): continue
        d, (iy, ix) = ndi.distance_transform_edt(E[L], return_indices=True); n = g.copy(); z = n[L]; z[m[L]] = z[iy, ix][m[L]]
        if np.abs(z[m[L]].astype(int) - g[L][m[L]]).max(-1).mean() < 60: continue       # ali o novo já não tinha nada para apagar
        B = (cx - t / 2, cy - t / 2, cx + t / 2, cy + t / 2); R.append((t, c, i, round(cx), round(cy), perto(o, x, y, r, B), perto(o, x, y, (n, *r[1:]), B)))
    return R

if __name__ == '__main__':
    pac, sai, *a = sys.argv[1:]; op = {a[j][2:]: float(a[j + 1]) for j in range(0, len(a), 2)}; N = int(op.pop('trechos', 600)); T = op.get('limiar', S.AJ['limiar']); C = [c for c, m in MIDIA['cenas'].items() if os.path.exists(f"{pac}/{m['pasta']}/arte.json")]; r = random.Random(7); todos = [(pac, c, i) for c in C for i in sorted(set(unicos(c).values()))]; r.shuffle(todos)
    with mp.get_context('spawn').Pool(min(int(os.environ.get('CC_JUNTOS', 4)), 4), S.ajusta, (op,)) as p:
        A = p.map_async(trecho, [(*t, k) for k, t in enumerate(todos[:N])], 4); M = p.map(mao, [(pac, l) for l in lista() if l[1] in C], 2); A = [z for l in A.get() for z in l]
    json.dump(dict(mao=M, trechos=A), open(f'{sai}/prova.json', 'w'), default=float); print(len(M), 'à mão em', len({(m['cena'], m['desenho']) for m in M}), 'desenhos;', 'já acusava antes', sum(m['antes'] > T for m in M))
    for t in sorted({m['tipo'] for m in M}) + ['todos']: L = [m for m in M if t in ('todos', m['tipo'])]; print(f'{t:8}', len(L), *[f'{k} {sum(m[k] > T for m in L)}' for k in MODOS])
    for a0, b0 in ((0, 4), (4, 6), (6, 10), (10, 20), (20, 99)): L = [m for m in M if a0 <= m['tam'] < b0]; print(f'{a0}-{b0} pontos', len(L), *[f'{k} {sum(m[k] > T for m in L)}' for k in MODOS])
    for t in TAM: L = [z for z in A if z[0] == t and z[5] <= T]; print(f'trecho de {t}:', len(L), 'acusa', f'{sum(z[6] > T for z in L) / max(len(L), 1):.0%}')
