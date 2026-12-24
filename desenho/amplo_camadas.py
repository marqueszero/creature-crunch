"""Camadas MONTADAS como no jogo, 1996 × novo: o que aparece no novo montado e não existe no 1996 montado (risco de baixo que escapa pela borda da peça de cima, contorno em dobro, vão, emenda que se vê).
Uso: [CC_JUNTOS=8] amplo_camadas.py PACOTE SAIDA [--limiar .2] [--quantas 60] [--antes PACOTE_ANTERIOR] [--continua] [Cena …]
SAIDA/<pasta>.json = as combinações acusadas, a pior primeiro (peso = tamanho do que se vê × raiz dos quadros na tela); SAIDA/<pasta>.jpg = 1996 | novo em volta de cada uma. As 17.512 combinações (14.752 de dentro de um vídeo, o resto do amplo_combos.py) levam de 2 a 4 min com 10 processos.
sobras = [(força, camada, x, y, w, h, tipo)]. Tipos: 1 escape · 2 risco repetido · 3 dois contornos correndo juntos · 4 costura entre duas peças da mesma cor. Quem conserta é o amplo_fecha.py (4) e o amplo_encaixe.py (à mão).

Provado em 23/12/2026 (amplo_camadas_prova.py), em 49 cenas, só contando defeito plantado que muda 4 pontos quadrados ou mais: beira de cima encolhida 231 de 270, peça 2 pontos fora do lugar 237 de 291, fio atravessando a peça 109 de 111. O urso do Hall 2 acusa nas 6 combinações ruins e cala nas 2 limpas (234+229, 251+229).
Onde é cego: defeito de menos de 4 pontos quadrados (4 de 23 nos dois primeiros tipos); fio de menos de meio ponto ao longo de um risco (de propósito, não se vê); linha nova que 1996 não tem em peça nenhuma (43 de 143: isso é redesenho, quem acha é o amplo_some.py e o olho); fresta de mais de 1,3 ponto entre dois riscos.
Alarme falso: 1 e 4 são quase sempre reais, mas miúdos. 2 e 3 são lista para olhar, não veredito: dos 622 lugares mais fortes, olhados um a um em 23/12, menos de 15 eram defeito que se vê; o resto é o encontro natural de dois contornos."""
import sys, os, json, time, multiprocessing as mp
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from numba import njit
import amplo_combos
from amplo_some import abre
from amplo_folhas import unicos
from pacote4k import peca
from recorta import MIDIA
F = (127, 158, 190)
AJ = dict(limiar=.2)

def combos(c):
    """{(desenhos de trás para a frente): quadros na tela}, de dentro de um vídeo e, de amplo_combos.py, as vistas entre vídeos diferentes."""
    S = {}
    for L in MIDIA['cenas'][c]['videos'].values():
        for sec in L:
            f = [np.repeat([d for d, _ in fx], [n for _, n in fx]) for fx in sec['faixas']][::-1]
            for q in range(sec['quadros']):
                k = tuple(int(x[q]) for x in f if q < len(x) and x[q] >= 0)
                if len(k) > 1: S[k] = S.get(k, 0) + 1
    for k, n in amplo_combos.ENTRE.get(c, ()): S.setdefault(tuple(k), n)
    return S

@njit(cache=True)
def entre(C, f, y, x):
    """Costura é linha fina: a até 1,8 ponto, dos dois lados dela, está a cor chapada f. De um lado só é o contorno que andou um pouco, redesenho."""
    h, w = C.shape[:2]
    for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
        n = 0
        for s in (-1, 1):
            for t in range(1, 9):
                u, v = y + dy * t * s, x + dx * t * s
                if u < 0 or v < 0 or u >= h or v >= w: break
                if max(abs(C[u, v, 0] - f[0]), abs(C[u, v, 1] - f[1]), abs(C[u, v, 2] - f[2])) < 10: n += 1; break
        if n == 2: return True
    return False

@njit(cache=True, fastmath=True)
def compara(P1, C1, P2, C2, H, W, n, sc, Y0, X0, T0):
    """P1: camadas de 1996 (n, H, W, 4); P2: as novas (n, h, w, 4) no palco 4,5×; C1, C2: montadas. Devolve por ponto novo a força do defeito, a camada que o mostra (0 = nada, o fundo) e o tipo.
    1 ESCAPE: a camada mostra ali uma tinta que em 1996, a até meio ponto, ela só tem debaixo de outra; ou se vê o fundo por um vão cercado.
    2 DOBRO: por dentro da figura, fresta clara de até 1,3 ponto entre o risco de uma camada e o de outra, onde 1996 é escuro. Vira 2 ou 3 em `fresta`.
    4 COSTURA: onde 1996 é chapado num raio de 1 ponto, a emenda de duas peças deixa ver uma linha de outra cor (a beira de cada peça tem franja ou é meio transparente).
    O que a camada sozinha já não explica é redesenho dela (amplo_some.py e o olho), não montagem: fica de fora."""
    h, w = P2.shape[1:3]; V = np.zeros((n + 1, H, W), np.float32); N = np.zeros((H, W), np.int32)
    for y in range(H):
        for x in range(W):
            r = 1.
            for j in range(n - 1, -1, -1): a = P1[j, y, x, 3] / 255.; V[j + 1, y, x] = r * a; r *= 1 - a
            V[0, y, x] = r
    for j in range(n):                                                         # quantas camadas há a até 1 ponto dali: com uma só não há montagem
        for y in range(H):
            for x in range(W):
                if P1[j, y, x, 3] < 8: continue
                for i in range(max(y - 1, 0), min(y + 2, H)):
                    for k in range(max(x - 1, 0), min(x + 2, W)):
                        if N[i, k] >> 4 != j + 1: N[i, k] = ((N[i, k] & 15) + 1) | ((j + 1) << 4)
    L = np.zeros((H, W), np.uint8)                                              # 1996 chapado em volta
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            d = 0.
            for i in range(y - 1, y + 2):
                for k in range(x - 1, x + 2):
                    for z in range(3): d = max(d, abs(C1[i, k, z] - C1[y, x, z]))
            L[y, x] = d < 20 and V[0, y - 1:y + 2, x - 1:x + 2].max() < .02
    S = np.zeros((h, w), np.float32); Q = np.zeros((h, w), np.int8); Z = np.zeros((h, w), np.int8); I = np.zeros((h, w), np.int8); G = np.zeros((h, w), np.float32)
    for y in range(h):
        cy = (y + Y0 + .5) / sc
        for x in range(w):
            r = 1.; m = -1.; q = 0
            for j in range(n - 1, -1, -1):
                a = r * P2[j, y, x, 3] / 255.; r -= a
                if a > m: m = a; q = j + 1
            if r > m: m = r; q = 0
            Q[y, x] = q
            if q and max(C2[y, x, 0], C2[y, x, 1], C2[y, x, 2]) < 110: I[y, x] = q
            cx = (x + X0 + .5) / sc; i0, k0 = min(max(int(cy), 0), H - 1), min(max(int(cx), 0), W - 1)
            if (N[i0, k0] & 15) < 2: continue
            if not q and (i0 < 1 or k0 < 1 or i0 > H - 2 or k0 > W - 2 or V[0, i0 - 1:i0 + 2, k0 - 1:k0 + 2].max() >= .15): continue
            if L[i0, k0]:
                d = 0.
                for z in range(3): d = max(d, abs(C2[y, x, z] - C1[i0, k0, z]))
                if d > (20. if T0 > 30 else 10.) and entre(C2, C1[i0, k0], y, x):
                    tinta = q > 0 and P2[q - 1, y, x, 3] > 249 and max(C2[y, x, 0], C2[y, x, 1], C2[y, x, 2]) < 110
                    for j in range(max(q - 1, 0), n):                           # só na beira da peça que aparece ali, ou da que passa por cima; longe da beira, e risco preto cheio, é desenho
                        if tinta or j != q - 1 and P2[j, y, x, 3] < 8: continue
                        lo = 255; hi = 0
                        for u in range(max(y - 3, 0), min(y + 4, h)):
                            for v in range(max(x - 3, 0), min(x + 4, w)): lo = min(lo, P2[j, u, v, 3]); hi = max(hi, P2[j, u, v, 3])
                        if lo < 60 and hi > 200: Z[y, x] = 4; S[y, x] = min(1., d / 60.); break
                    if Z[y, x]: continue
            so = 1e9; vis = 1e9; tela = 1e9
            for i in range(max(int(cy - .5), 0), min(int(cy + .5), H - 1) + 1):
                for k in range(max(int(cx - .5), 0), min(int(cx + .5), W - 1) + 1):
                    d = 0.; e = 0.
                    for z in range(3):
                        d = max(d, abs(C2[y, x, z] - C1[i, k, z]))
                        if q: e = max(e, abs(C2[y, x, z] - P1[q - 1, i, k, z]))
                    if q and P1[q - 1, i, k, 3] < 40: e = 1e9
                    tela = min(tela, d); so = min(so, e)
                    if V[q, i, k] >= .15: vis = min(vis, e)
            f = min(vis, tela) - max(so, T0)
            if f > 0 and so < 90: S[y, x] = min(1., f / (150. - T0)); Z[y, x] = 1
    for y in range(h):
        for x in range(w):
            if I[y, x] or Z[y, x] or not Q[y, x]: continue
            i, k = int((y + Y0 + .5) / sc), int((x + X0 + .5) / sc)
            if i < 0 or k < 0 or i >= H or k >= W: continue
            f = max(C2[y, x, 0] - C1[i, k, 0], C2[y, x, 1] - C1[i, k, 1], C2[y, x, 2] - C1[i, k, 2]) - T0
            if f <= 0 or max(C1[i, k, 0], C1[i, k, 1], C1[i, k, 2]) > 150: continue
            g = 9.
            for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
                a = 0; b = 0; da = 9; db = 9
                for t in range(1, 6):
                    u, v = y + dy * t, x + dx * t
                    if not a and 0 <= u < h and 0 <= v < w and I[u, v]: a = I[u, v]; da = t
                    u, v = y - dy * t, x - dx * t
                    if not b and 0 <= u < h and 0 <= v < w and I[u, v]: b = I[u, v]; db = t
                if a and b and a != b and da + db <= 7: S[y, x] = min(1., f / (150. - T0)); Z[y, x] = 2; Q[y, x] = min(a, b); g = min(g, (da + db - 1) * (1.414 if dy and dx else 1.)); G[y, x] = g
    return S, Q, Z, G

@njit(cache=True, fastmath=True)
def poe(P, C, im, x, y):
    """Cola um desenho na sua camada P e por cima do montado C."""
    H, W = P.shape[:2]; h, w = im.shape[:2]
    for i in range(max(y, 0), min(y + h, H)):
        for j in range(max(x, 0), min(x + w, W)):
            a = im[i - y, j - x, 3]
            if not a: continue
            P[i, j, 3] = a; f = a / 255.
            for z in range(3): P[i, j, z] = im[i - y, j - x, z]; C[i, j, z] = C[i, j, z] * (1 - f) + P[i, j, z] * f

def monta1(L, x0, y0, x1, y1):
    C = np.empty((y1 - y0, x1 - x0, 3), np.float32); C[:] = F; P = np.zeros((len(L), y1 - y0, x1 - x0, 4), np.uint8)
    for n, (im, x, y) in enumerate(L): poe(P[n], C, im, x - x0, y - y0)
    return P, C

class Cena:
    def __init__(s, pac, c): s.c = c; s.um = abre(pac, c); s.u = unicos(c); s.v = {}; s.n = {}
    def velha(s, i):
        if i not in s.v:
            if len(s.v) > 400: s.v.clear()
            s.v[i] = peca(s.c, i)
        return s.v[i]
    def nova(s, i):
        if i not in s.n:
            if len(s.n) > 60: s.n.clear()
            z = s.um(i); s.n[i] = None if z is None else (np.asarray(z[0]), z[1], z[2])
        return s.n[i]

def caixa(z, k):
    """Só interessa onde uma camada encosta em outra: união das interseções, com folga de 2 pontos."""
    B = []
    for a in range(len(k)):
        for b in range(a):
            (p, x, y), (q, X, Y) = z.velha(k[a]), z.velha(k[b]); r = (max(x, X) - 2, max(y, Y) - 2, min(x + p.shape[1], X + q.shape[1]) + 2, min(y + p.shape[0], Y + q.shape[0]) + 2)
            if r[2] - r[0] > 0 and r[3] - r[1] > 0: B.append(r)
    if not B: return None
    B = np.array(B); return max(int(B[:, 0].min()), 0), max(int(B[:, 1].min()), 0), min(int(B[:, 2].max()), 640), min(int(B[:, 3].max()), 480)

NADA = np.zeros((1, 1, 4), np.uint8), 0, 0
def analisa(z, k, nova=None, T0=45.):
    r = caixa(z, k)
    if r is None or r[2] - r[0] < 1 or r[3] - r[1] < 1: return None
    x0, y0, x1, y1 = r; P1, C1 = monta1([z.velha(i) for i in k], *r); X0, Y0, X1, Y1 = int(x0 * 4.5), int(y0 * 4.5), int(x1 * 4.5), int(y1 * 4.5)
    P2, C2 = monta1([(nova or z.nova)(i) or NADA for i in k], X0, Y0, X1, Y1)
    return (*compara(P1, C1, P2, C2, y1 - y0, x1 - x0, len(k), 4.5, Y0 - y0 * 4.5, X0 - x0 * 4.5, T0), X0, Y0, P1, C1, P2, C2, r)

@njit(cache=True)
def solto(m, l, y, x):
    """Fração dos pontos da fresta em que, do outro lado de um dos dois riscos, está a mesma área de cor da própria fresta: é risco solto no meio da pele (boca, nariz, ruga), e não o contorno entre duas coisas."""
    h, w = m.shape; n = 0
    for p in range(len(y)):
        eu = l[y[p], x[p]]; ok = False
        for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1), (0, -1), (-1, 0), (-1, -1), (-1, 1)):
            tinta = False
            for t in range(1, 15):
                u, v = y[p] + dy * t, x[p] + dx * t
                if u < 0 or v < 0 or u >= h or v >= w or t > 5 and not tinta: break
                if m[u, v]: tinta = True
                elif tinta: ok = l[u, v] == eu; break
            if ok: break
        n += ok
    return n / len(y)

def lasca(g):
    """Fio de menos de meio ponto ao longo de um risco: é o risco 0,2 ponto para o lado, não se vê, e tapar deixaria um degrau."""
    return g.sum() / np.hypot(*g.shape) < 1.7

def fresta(g, G, C2, s):
    """2 = repetição de verdade: riscos soltos lado a lado por 1,8 ponto ou mais. 3 = dois contornos correndo juntos, por igual, por 2,6 ou mais: quase sempre natural do desenho, o olho decide. 0 = o canto de dois contornos que se encontram."""
    L = np.hypot(*g.shape)
    if L < 8: return 0
    y0, x0 = max(s[0].start - 24, 0), max(s[1].start - 24, 0); m = C2[y0:s[0].stop + 24, x0:s[1].stop + 24].max(-1) < 110; l, _ = ndi.label(~m); y, x = np.nonzero(g)
    if solto(m, l, y + s[0].start - y0, x + s[1].start - x0) >= .5: return 2
    a, b, c = np.percentile(G[s][g], (15, 50, 85)); return 3 if L >= 12 and b <= 4.3 and c - a <= 2 and g.sum() / L <= 3.5 else 0

def mede(z, k, nova=None):
    """[(força, camada que aparece, x, y, w, h, tipo)] de cada sobra, a pior primeiro; força = pontos de 1996 de tinta que não devia estar ali."""
    r = analisa(z, k, nova)
    if r is None: return []
    S, Q, Z, G, X0, Y0 = r[:6]; C2 = r[9]
    b = [np.flatnonzero(Z.any(e)) for e in (1, 0)]                            # só o pedaço que tem alguma coisa: rotular o palco todo custa mais que comparar
    if not len(b[0]): return []
    e = np.s_[b[0][0]:b[0][-1] + 1, b[1][0]:b[1][-1] + 1]; S, Q, Z, G, C2, X0, Y0 = S[e], Q[e], Z[e], G[e], C2[e], X0 + int(b[1][0]), Y0 + int(b[0][0])
    R = []
    for t in (1, 2, 4):
        m = Z == t
        if not m.any(): continue
        l, n = ndi.label(m if t < 4 else ndi.binary_dilation(m, np.ones((3, 3)), iterations=3), np.ones((3, 3))); l = l * m      # a costura sai pontilhada: os pedaços vizinhos são um defeito só
        if not n: continue
        f = ndi.sum(S, l, range(1, n + 1)) / 20.25
        for j, s in enumerate(ndi.find_objects(l)):
            g = l[s] == j + 1; H, W = g.shape
            if f[j] < AJ['limiar'] * (1 if t < 4 else .5): continue
            if t == 1 and lasca(g): continue
            tp = t if t != 2 else fresta(g, G, C2, s)
            if not tp: continue
            R.append((round(float(f[j]), 2), int(np.bincount(Q[s][g]).argmax()) - 1, round((X0 + s[1].start) / 4.5, 1), round((Y0 + s[0].start) / 4.5, 1), round(W / 4.5, 1), round(H / 4.5, 1), tp))
    return sorted(R, reverse=True)

_z = {}
def CENA(pac, c):
    k = pac, c, os.path.getmtime(f"{pac}/{MIDIA['cenas'][c]['pasta']}/arte.json")      # cena regravada no meio do caminho é outra
    if k not in _z: _z.clear(); _z[k] = Cena(pac, c)
    return _z[k]

def lote(a):
    pac, c, L = a; z = CENA(pac, c); R = []
    for k, n in L:
        m = mede(z, k)
        if m: R.append(dict(cena=c, camadas=k, quadros=n, sobras=m, peso=round(sum(q[0] for q in m) * min(n, 48) ** .5, 2)))
    return c, R

def quadro(z, k, b, L, novo=True):
    x0, y0, x1, y1 = b; P, C = monta1([z.velha(i) for i in k], x0, y0, x1, y1); A = Image.fromarray(C.clip(0, 255).astype(np.uint8)).resize((L, L), 0)
    X0, Y0, X1, Y1 = [int(v * 4.5) for v in b]; P, C = monta1([q for q in (z.nova(i) for i in k) if q is not None], X0, Y0, X1, Y1); return A, Image.fromarray(C.clip(0, 255).astype(np.uint8)).resize((L, L), Image.LANCZOS)

def folha(pacs, R, sai, L=300, col=3):
    """Um defeito por célula, em volta do pior ponto: 1996 | cada pacote."""
    Z = {}; n = len(pacs) + 1; o = Image.new('RGB', (col * (n * (L + 2) + 8), ((len(R) + col - 1) // col) * (L + 14)), (20, 20, 24)); d = ImageDraw.Draw(o)
    for j, r in enumerate(R):
        c, k = r['cena'], r['camadas']; s = r['sobras'][0]; m = max(9, max(s[4], s[5]) * .5 + 6); mx, my = s[2] + s[4] / 2, s[3] + s[5] / 2; b = (round(mx - m), round(my - m), round(mx - m) + round(2 * m), round(my - m) + round(2 * m)); x, y = j % col * (n * (L + 2) + 8), j // col * (L + 14)
        d.text((x, y), f"{c} {'+'.join(map(str, k))}  {r['peso']}  {r['quadros']}q  {s}"[:int(n * L / 6)], (255, 255, 0))
        for i, p in enumerate(pacs):
            q = quadro(Z.setdefault((p, c), Cena(p, c)), k, b, L)
            if not i: o.paste(q[0], (x, y + 13))
            o.paste(q[1], (x + (i + 1) * (L + 2), y + 13))
    o.save(sai, quality=88)

if __name__ == '__main__':
    pac, sai, *a = sys.argv[1:]; k = {}
    for q in ('limiar', 'quantas', 'antes'):
        if '--' + q in a: j = a.index('--' + q); k[q] = a[j + 1]; del a[j:j + 2]
    if '--continua' in a: a.remove('--continua'); k['continua'] = 1      # pula a cena que já tem lista em SAIDA
    AJ['limiar'] = float(k.get('limiar', AJ['limiar'])); os.makedirs(sai, exist_ok=True); T = [0, 0, 0]
    L = a or [c for c in MIDIA['cenas'] if os.path.exists(f"{pac}/{MIDIA['cenas'][c]['pasta']}/arte.json")]; L = [c for c in L if not ('continua' in k and os.path.exists(f"{sai}/{MIDIA['cenas'][c]['pasta']}.json"))]; L.sort(key=lambda c: -len(MIDIA['cenas'][c]['desenhos']))
    with mp.Pool(int(os.environ.get('CC_JUNTOS', 4))) as p:
        S = {c: sorted(combos(c).items()) for c in L}; V = {c: [] for c in L}; falta = {c: -(-len(S[c]) // 40) for c in L}      # de 40 em 40: a sala grande não prende o fim
        for c, R in p.imap_unordered(lote, [(pac, c, S[c][i:i + 40]) for c in L for i in range(0, len(S[c]), 40)], 1):
            V[c] += R; falta[c] -= 1
            if falta[c]: continue
            R = sorted(V[c], key=lambda r: -r['peso']); q = MIDIA['cenas'][c]['pasta']; json.dump(R, open(f'{sai}/{q}.json', 'w')); T[0] += len(S[c]); T[1] += len(R); T[2] += sum(r['peso'] for r in R); print(f"{c}: {len(S[c])} combinações, {len(R)} acusadas, peso {sum(r['peso'] for r in R):.0f}", flush=True)
            if R and int(k.get('quantas', 30)): folha(([k['antes']] if 'antes' in k else []) + [pac], R[:int(k.get('quantas', 30))], f'{sai}/{q}.jpg')
    print('tudo:', *T)
