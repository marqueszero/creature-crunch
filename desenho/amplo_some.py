"""O que SUMIU: traço, olho, nariz, boca, dente, dedo, letra ou mancha que 1996 tem e o desenho novo não. Por cena, lista do pior para o melhor (SAIDA/<pasta>.json) e folha 1996 | novo em volta de cada falta (SAIDA/<pasta>.jpg).
Uso: [CC_JUNTOS=4] amplo_some.py PACOTE SAIDA [--antes PACOTE_ANTERIOR] [--quantas 60] [--limiar 14] [Cena …]      sem cena: todas as do pacote.
--antes: só o que a versão anterior tinha e esta perdeu, 1996 | antes | agora. É o que se roda depois de remontar uma cena. Aceita um pacote ou a pasta de uma cena só (pacote-antes/lab-game-221855)

Como mede: tira de 1996 o que é fino ou pequeno (de 3, 5 e 9 pontos, escuro e claro, em RGB, vermelho−verde e amarelo−azul) e procura esse mesmo desenho no novo, até 1,5 ponto para o lado. A nota é a força do detalhe × quanto dele falta; cor mais forte ou traço mais grosso não conta como falta. A mesma falta em quadros seguidos aparece uma vez («+3»).

Provado em 23/12/2026 (amplo_some_prova.py), com o limiar daqui, em 219 detalhes marcados à mão em 75 desenhos (olho, nariz, boca, dente, dedo, letra, botão, mancha, traço):
  apagado por inteiro 219 de 219 · desbotado a 30% 217 · só metade apagada 205 · borrado 189 (nos de menos de 4 pontos, 2 de 16)
  pedaço de traço sorteado em 600 desenhos: 1 ponto 50%, 2 pontos 89%, 3 pontos 95%, 4 ou mais 99%
  alarmes nas 33 cenas: 287, média 9 por cena, a pior com 32 (Hall 2); por tamanho: até 3 pontos 180, 4 a 5 64, 6 a 9 20, 10 a 19 16, 20 ou mais 7
  Lab 550: pico 81 sem o nariz; com o nariz refeito à mão ainda dá 56 e 43 (alarme falso, ver abaixo)
ONDE É CEGA, e quem decide é o olho:
- FORMA do rosto pequeno (Wesley de corpo inteiro com até uns 135 pontos de altura, rosto da sobrancelha ao queixo com uns 25). Ela diz se a tinta de 1996 continua lá, não se o traço ficou certo: dos 30 desenhos da Bedroom 2 que o olho reprovou em 23/12 (rosto derretido, olho em pedaços, boca partida, pupila em fenda) ela só acusa 1. Reduzidos ao tamanho de 1996 eles são iguais ao original. Para isso, só olhando de perto, e amplo_pisca.py entre quadros seguidos;
- detalhe de 1 ponto, ou quase da cor do que está em volta; coluna da beira do palco (a cor já veio trocada do disco);
- o que SOBRA no novo e não existia em 1996.
Alarme falso que se repete: cisco solto que a limpeza tirou de propósito, hastes do cérebro no vidro, sombra esfumada, nariz e boca de amplo_nariz.py."""
import sys, os, io, json, multiprocessing as mp
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from numba import njit
from amplo_folhas import unicos
from pacote4k import peca
from recorta import MIDIA
K = 4.5; P = 6; F = (127, 158, 190); RC = 7                      # P = folga em volta; F = cor por trás; RC = meio lado do recorte de 1996 que diz se duas faltas são a mesma
AJ = dict(limiar=14., g0=.6, emin=10.)                           # g0 = fração do detalhe que basta para não faltar nada; emin = detalhe mais fraco do que isso não conta
def ajusta(a): AJ.update(a)
JAN = np.exp(-(np.arange(-3, 4) ** 2) / (2 * 1.3 ** 2)).astype(np.float32); JAN = np.outer(JAN, JAN); JAN /= JAN.sum()
PASSOS = np.array(sorted([(a, b) for a in range(-3, 4) for b in range(-3, 4) if a * a + b * b <= 10], key=lambda t: t[0] ** 2 + t[1] ** 2), np.int64)

def abre(pac, c):
    """Como o de amplo_contato.py, e também a pasta de uma cena só."""
    d = pac if os.path.exists(pac + '/arte.json') else f"{pac}/{MIDIA['cenas'][c]['pasta']}"; A = json.load(open(d + '/arte.json'))['g']; f = open(d + '/g.bin', 'rb')
    def um(i):
        if i >= len(A) or A[i] is None: return None
        n, b, X, Y, _, _ = A[i]; f.seek(n); return Image.open(io.BytesIO(f.read(b))).convert('RGBA'), X, Y
    return um

@njit(cache=True, fastmath=True)
def area(g, H, W, y0, x0, p):
    """RGBA → RGBA premultiplicado (0 a 255) em quadrados de lado p a partir de (y0, x0), pela área exata; fora do desenho é vazio."""
    h, w = g.shape[:2]; T = np.zeros((H, w, 4), np.float32); S = np.zeros((H, W, 4), np.float32)
    for i in range(H):
        a, b = max(y0 + i * p, 0.), min(y0 + (i + 1) * p, float(h))
        for y in range(int(max(a, 0)), min(int(np.ceil(b)), h)):
            f = (min(b, y + 1.) - max(a, float(y))) / p
            if f <= 0: continue
            for x in range(w):
                al = g[y, x, 3] * f; T[i, x, 3] += al; al /= 255.
                for k in range(3): T[i, x, k] += g[y, x, k] * al
    for j in range(W):
        a, b = max(x0 + j * p, 0.), min(x0 + (j + 1) * p, float(w))
        for x in range(int(max(a, 0)), min(int(np.ceil(b)), w)):
            f = (min(b, x + 1.) - max(a, float(x))) / p
            if f <= 0: continue
            for i in range(H):
                for k in range(4): S[i, j, k] += T[i, x, k] * f
    return S

def alinha(o, x, y, r):
    """1996 e o novo sobre a cor F, com folga P; o novo em meio ponto de passo, cada amostra do tamanho de um ponto de 1996: B[2i + a, 2j + b] é o ponto (i, j) andado (a, b)/2."""
    g, X, Y = r; h, w = o.shape[:2]; f = np.array(F, np.float32); a = np.pad(o.astype(np.float32), ((P, P), (P, P), (0, 0))); q = a[..., 3:] / 255; O = a[..., :3] * q + f * (1 - q)
    N = area(np.ascontiguousarray(g), 2 * (h + 2 * P) + 1, 2 * (w + 2 * P) + 1, (y - P) * K - Y, (x - P) * K - X, K / 2); N = N[..., :3] + f * (1 - N[..., 3:] / 255); B = (N[:-1, :-1] + N[1:, :-1] + N[:-1, 1:] + N[1:, 1:]) / 4
    for m in (np.arange(O.shape[1]) - P + x <= 0, np.arange(O.shape[1]) - P + x >= 639): O[:, m] = B[::2, ::2][:O.shape[0], :O.shape[1]][:, m]      # fora do palco não se vê, e a coluna da beira veio do disco com a cor trocada: ali não há o que cobrar
    return O, B

def canais(z):
    """RGB e, à parte, vermelho−verde e amarelo−azul: olho claro e nariz rosa na pele quase só aparecem neles."""
    r, g, b = z[..., 0], z[..., 1], z[..., 2]; return z, ((r - g) * .9)[..., None], (((r + g) / 2 - b) * .7)[..., None]

@njit(cache=True, fastmath=True)
def some(D, BG, B, J, passos, emin, g0, V):
    """Em cada ponto em que 1996 tem detalhe (D = o que ele tem além do fundo BG), quanto desse mesmo desenho o novo tem ali. V guarda o pior."""
    h, w, nc = D.shape; R = 3
    for y in range(R, h - R):
        for x in range(R, w - R):
            e = 0.
            for a in range(-R, R + 1):
                for b in range(-R, R + 1):
                    for c in range(nc): d = D[y + a, x + b, c]; e += J[a + R, b + R] * d * d
            if e < emin * emin: continue
            m = -9.
            for s in range(len(passos)):
                dy, dx = passos[s]; n = 0.
                for a in range(-R, R + 1):
                    yy = min(max(2 * (y + a) + dy, 0), B.shape[0] - 1)
                    for b in range(-R, R + 1):
                        xx = min(max(2 * (x + b) + dx, 0), B.shape[1] - 1)
                        for c in range(nc): n += J[a + R, b + R] * D[y + a, x + b, c] * (B[yy, xx, c] - BG[y + a, x + b, c])
                m = max(m, n / (e + 60.) - .02 * (dy * dy + dx * dx))
                if m >= g0: break
            v = np.sqrt(e) * min(1 - m / g0, 1.3)
            if v > V[y, x]: V[y, x] = v

def mapa(O, B, ks=(3, 5, 9)):
    V = np.zeros(O.shape[:2], np.float32)
    for a, b in zip(canais(O), canais(B)):
        a, b = np.ascontiguousarray(a), np.ascontiguousarray(b)
        for k in ks:
            for op in (ndi.grey_closing, ndi.grey_opening): bg = op(a, (k, k, 1)); some(a - bg, bg, b, JAN, PASSOS, AJ['emin'], AJ['g0'], V)
    return V

def faltas(V, V0=None):
    """[(nota, x, y, tamanho, pico, pontos)] em pontos do desenho, do pior para o melhor. V0 = o mapa da versão anterior: fica só o que ela tinha."""
    T = AJ['limiar']; L, n = ndi.label(ndi.binary_dilation(V > T, np.ones((3, 3)))); R = []
    for k, s in enumerate(ndi.find_objects(L), 1):
        v = np.where(L[s] == k, V[s], 0); m = v > T; yy, xx = np.nonzero(m); p = v[m]
        if V0 is not None and V0[s][m].max() > max(T, .6 * p.max()): continue
        R.append((float(p.max() * m.sum() ** .25), float((xx * p).sum() / p.sum()) + s[1].start - P, float((yy * p).sum() / p.sum()) + s[0].start - P, int(max(np.ptp(yy), np.ptp(xx)) + 1), float(p.max()), int(m.sum())))
    return sorted(R, reverse=True)

def um(t):
    pac, antes, c, L = t; a = abre(pac, c); b = antes and abre(antes, c); S = []
    for i in L:
        try:
            r = a(i); o, x, y = peca(c, i)
            if r is None: continue
            O, B = alinha(o, x, y, (np.asarray(r[0]), *r[1:])); V = mapa(O, B); V0 = None
            if b and V.max() > AJ['limiar']:
                r0 = b(i)
                if r0 is not None: V0 = mapa(*alinha(o, x, y, (np.asarray(r0[0]), *r0[1:])))
            q = np.pad(O, ((RC + 2,) * 2, (RC + 2,) * 2, (0, 0)), mode='edge')
            for f in faltas(V, V0): cy, cx = int(round(f[2])) + P, int(round(f[1])) + P; S.append((c, i, *f, q[cy:cy + 2 * RC + 5, cx:cx + 2 * RC + 5].astype(np.int16)))
        except Exception as e: S.append((c, i, -1., repr(e)[:120]))
    return S

def junta(S):
    """A mesma falta em quadros seguidos conta uma vez: [(pior, [desenhos])]. Mesma = o recorte de 1996 em volta é o mesmo, a menos de 2 pontos de passo."""
    G = []; C = []
    for f in sorted(S, key=lambda f: -f[2]):
        q = f[-1]; m = q[2:-2, 2:-2]; achou = -1
        if C:
            Z = np.stack(C); d = np.full(len(C), 1e9)
            for a in range(5):
                for b in range(5): d = np.minimum(d, np.abs(Z[:, a:a + m.shape[0], b:b + m.shape[1]] - m).max(-1).mean((1, 2)))
            j = int(d.argmin()); achou = j if d[j] < 24 else -1
        if achou < 0: G.append((f, [f[1]])); C.append(q)
        else: G[achou][1].append(f[1])
    return G

def recorte(c, i, R, cx, cy, m, lado=170):
    """1996 e cada versão em R, em volta de (cx, cy), com m pontos para cada lado."""
    o, x, y = peca(c, i); q = Image.new('RGB', ((lado + 4) * (len(R) + 1) - 4, lado + 12), (20, 20, 24)); B = (cx - m, cy - m, cx + m, cy + m); L = [(Image.fromarray(o), 0, B)]
    for r in R: L.append((r[0], 2, tuple((v + (x, y)[j % 2]) * K - r[1 + j % 2] for j, v in enumerate(B))) if r else (Image.new('RGBA', (1, 1)), 0, B))
    for k, (im, e, C) in enumerate(L): v = Image.new('RGBA', im.size, F + (255,)); v.alpha_composite(im); q.paste(v.convert('RGB').transform((lado, lado), Image.EXTENT, C, e, fillcolor=F), (k * (lado + 4), 12))
    return q

def folha(c, pacs, G, sai, col=5):
    U = [abre(p, c) for p in pacs]; Z = []
    for n, (f, L) in enumerate(G, 1): _, i, v, x, y, t = f[:6]; k = len(set(L)) - 1; z = recorte(c, i, [u(i) for u in U], x + .5, y + .5, max(11, t * .5 + 7)); ImageDraw.Draw(z).text((2, 0), f"{n}: {MIDIA['cenas'][c]['pasta'][:18]} {i} ({x:.0f},{y:.0f}) {v:.0f}" + f' +{k}' * (k > 0), fill=(255, 255, 0)); Z.append(z)
    if Z: w, h = Z[0].size; o = Image.new('RGB', (col * (w + 6), -(-len(Z) // col) * (h + 4)), (20, 20, 24)); [o.paste(z, (j % col * (w + 6), j // col * (h + 4))) for j, z in enumerate(Z)]; o.save(sai, quality=92)

def fecha_cena(pac, antes, sai, c, R, quantas):
    E = [s for s in R if s[2] < 0]; R = [s for s in R if s[2] >= 0]; G = junta(R); past = MIDIA['cenas'][c]['pasta']
    json.dump([dict(nota=round(f[2], 1), pico=round(f[6], 1), desenho=f[1], x=round(f[3], 1), y=round(f[4], 1), tam=f[5], pts=f[7], iguais=sorted(set(L))) for f, L in G], open(f'{sai}/{past}.json', 'w')); folha(c, [antes, pac] if antes else [pac], G[:quantas], f'{sai}/{past}.jpg')
    return f'{c}: {len(G)} faltas diferentes, {len(R)} ao todo, em {len({s[1] for s in R})} desenhos; notas {[round(f[2]) for f, _ in G[:10]]}' + (f' ERROS {len(E)} {E[:2]}' if E else '')

if __name__ == '__main__':
    a = sys.argv[1:]; op = {}
    for k in ('antes', 'quantas', 'limiar', 'g0', 'emin'):
        if '--' + k in a: j = a.index('--' + k); op[k] = a[j + 1] if k == 'antes' else float(a[j + 1]); del a[j:j + 2]
    antes = op.pop('antes', None); quantas = int(op.pop('quantas', 60)); pac, sai, *C = a; os.makedirs(sai, exist_ok=True); so = lambda d, m: os.path.exists(f"{d}/arte.json") or os.path.exists(f"{d}/{m['pasta']}/arte.json")
    C = C or [c for c, m in MIDIA['cenas'].items() if so(pac, m) and (not antes or so(antes, m))]; T = {}
    for c in C: D = MIDIA['cenas'][c]['desenhos']; u = sorted(set(unicos(c).values()), key=lambda i: -D[i][3] * D[i][4]); n = max(1, len(u) // 20); T[c] = [(pac, antes, c, u[k::n]) for k in range(n)]
    with mp.get_context('spawn').Pool(min(int(os.environ.get('CC_JUNTOS', 4)), 4), ajusta, (op,)) as p:
        S = {c: p.map_async(um, t, 1) for c, t in T.items()}
        for c in C: print(fecha_cena(pac, antes, sai, c, [s for l in S[c].get() for s in l], quantas), flush=True)
