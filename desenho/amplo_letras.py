"""Letreiros: letra de fonte não se amplia, se compõe. O texto lido em 1996, na mesma fonte (Times New Roman; Helvetica estreitada nos créditos),
linha por linha no lugar, tamanho e inclinação medidos no original. letreiro(cena, desenho, o) → RGBA premultiplicado 4× com a folga, ou None.
Prova: amplo_letras.py SAIDA.png"""
import numpy as np
from functools import lru_cache
from scipy import ndimage as ndi, optimize
from PIL import Image, ImageDraw, ImageFilter, ImageFont
E = 4; M = 4
import os
TIMES = (os.environ.get('CC_TIMES', '/System/Library/Fonts/Supplemental/Times New Roman.ttf'), 0)
HELV = (os.environ.get('CC_HELV', '/System/Library/Fonts/Helvetica.ttc'), 0)
TEXTO = {
 'Titles': {1: 'An Allied Superproduction', 2: 'Class6 Interactive/TechToons|presents', 3: 'Written by|Ken Segall', 4: 'Directed by|Ted Mathot', 5: 'Produced by|John Mathot', 6: 'Art direction|Ted Mathot',
            7: 'Eugene Levy', 8: 'Martin Short', 9: 'Executive producer|Ruben Frias', 10: 'Music|Bill Ungerman', 11: 'Sound|Glenn Lacey', 12: 'Software development|Charles Scalfani|Stephen Poehlein'},
 'Intro Sc.D': {3: 'Directed by|Ted Mathot'},
 'Credits': {
  0: '''Stars/Performers:~Martin Short & Eugene Levy|Executive Producer:~Ruben Frias|Producer/Director:~Allied SuperProductions, John Mathot -|~Ted Mathot|Game Design:~John Mathot - Charles Scalfani - Ruben Frias -|~Stephen Poehlein - Drew Jacobsen -|~John Bevilacqua - Ted Mathot - Ken Segall|Writer:~Ken Segall|PixCel Animation~|System:~Charles Scalfani - Stephen Poehlein|PixCel Authoring:~Stephen Poehlein - Tom Reed - Charles Scalfani|~Kirk Rader|In-Between Animation:~Toon-Us-In Los Angeles, CA''',
  1: '''Production Manager:~Drew Jacobsen|Technical Directors:~Laura Bullard - Catherine Hohlfeld|Painters:~Barbara Newby - Melvin Allen - Doug Tiano|~Patrick Turner  - Kris Stiff - Hamilton Camp Jr|Audio Design &~|Sound Effects:~Glenn Lacey - Don O’Brien|Music:~Bill Ungerman|Voice Talent:~Dan O’Day - Glen Wuthrich - Tom Winkler|VO/Video Coordinator:~Michael  Brogan|Casting:~Traci Nevins|Production Support:~Tom Reed|Package Design:~Fourway Communications, Los Angeles, CA -|~Ted Mathot''',
  2: '''Package Photography:~Blank Photography|Package Clean-up~|Drawings:~Shane Glines|Special Thanks:~Michael Nock, Chairman, Class6 Entertainment, Inc.|~Shawn Sites, TechToons Ltd.|~Gayle Divine|Recording Studios:~3rd Street Sound - Moonlight Studio|Publicity:~The Lippin Group, Dan Harary - Karen Hart Marketing|Marketing Coordinator:~Dee Rippy|Storyboard:~John Mathot|Character Design:~Ted Mathot|Background Design:~Ted Mathot - Edgar Duncan''',
  3: '''Color Design:~Ted Mathot|Background Painting:~Caesar Martinez, Kathryn Yelsa|Track Reader:~Brad Carow|Lip Assignment:~Kent Holaday|Character Layout:~Steve Loter, Tommy Tejeda, Dave Wasson,|~Noah Miller, Ted Mathot, Chris Clements,|~Sherm Cohen, Tuck Tucker, Ron Hughart,|~Carey Yost, Chris Miller, Charlie Bean,|~John Mathot, Joe Orrontia, Marc Perry|~Chris Savino, Chris Mitchell|Timing Directors:~Don Judge, Tom Yasumi, Gary McCarver|~Bob Anderson, Michael Lyman|Production Accounting:~Martha Neally, Controller'''}}
COLUNA = 170                                                # nos créditos, a coluna da direita começa depois disto

@lru_cache(64)
def chapa(texto, fonte):
    f = ImageFont.truetype(fonte[0], 160, index=fonte[1]); g = 1 if fonte is TIMES else 0; x0, y0, x1, y1 = f.getbbox(texto, stroke_width=g); im = Image.new('L', (x1 - x0 + 40, y1 - y0 + 40)); ImageDraw.Draw(im).text((20 - x0, 20 - y0), texto, 255, font=f, stroke_width=g); return im

def pinta(im, p, w, h, e, n):
    """p = (x, y, escala x, escala y, inclinação): onde cai o canto da letra, em pontos de 1996. e = pixels por ponto; n = amostras por pixel."""
    x, y, sx, sy, k = p; s = 1. / (e * n); a = (s / sx, 0, -x / sx + 20, -k * s / sy, s / sy, (-y + k * x) / sy + 20)
    if e * n * sy < .7: im = im.filter(ImageFilter.BoxBlur(float(max(.5 / (e * n * sy) - .5, 0))))
    return np.asarray(im.transform((w * e * n, h * e * n), Image.AFFINE, a, Image.BILINEAR).reduce(n), np.float32) / 255

def linhas(t, n):
    """Separa a tinta em n linhas de texto: faixas de altura mais bem separadas por vazio."""
    s = t.sum(1); L, q = ndi.label(s > .6); F = [[int(np.nonzero(L == k)[0][0]), int(np.nonzero(L == k)[0][-1]) + 1] for k in range(1, q + 1)]; F = [f for f in F if s[f[0]:f[1]].sum() > 3]
    while len(F) > n: k = int(np.argmin([b[0] - a[1] for a, b in zip(F, F[1:])])); F[k][1] = F.pop(k + 1)[1]
    return F

def encaixa(t, texto, fonte):
    """Ajusta uma linha à tinta t (0–1, 1×). Devolve p e o erro."""
    im = chapa(texto, fonte); ys, xs = np.nonzero(t > .25); x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1; h, w = t.shape
    p = np.array([x0, y0, (x1 - x0) / (im.width - 40), (y1 - y0) / (im.height - 40), 0.]); esc = np.array([.6, .6, .004 * p[2] * 6, .04 * p[3], .004])
    def erro(q): z = pinta(im, p + q * esc, w, h, 1, 3); return float(((z - t) ** 2).sum() / (t ** 2).sum())
    r = optimize.minimize(erro, np.zeros(5), method='Powell', options=dict(maxiter=6, xtol=.02, ftol=1e-4)); return p + r.x * esc, r.fun

def letreiro(c, i, o, erros=None):
    if i not in TEXTO.get(c, {}): return None
    a = o.astype(np.float32); cred = c == 'Credits'; h, w = a.shape[:2]
    t = a[..., 3] / 255; cor = np.median(a[a[..., 3] > 250][:, :3], 0) / 255
    T = TEXTO[c][i].split('|'); cob = np.zeros((h * E, w * E), np.float32); F = linhas(t, len(T)) if not cred else None
    for n, linha in enumerate(T):
        for col, texto in enumerate(linha.split('~')):
            if not texto: continue
            if cred: z = t[:, COLUNA:] if col else t[:, :COLUNA]; F = linhas(z, sum(bool(l.split('~')[col]) for l in T)); k = sum(bool(l.split('~')[col]) for l in T[:n]); dx = COLUNA * col
            else: z = t; k = n; dx = 0
            a0, b0 = max(F[k][0] - 2, 0), min(F[k][1] + 2, h); p, e = encaixa(z[a0:b0], texto, HELV if cred else TIMES); p[0] += dx; p[1] += a0 - p[4] * dx
            if erros is not None: erros.append((texto, round(e, 3), [round(float(v), 4) for v in p]))
            cob = np.maximum(cob, pinta(chapa(texto, HELV if cred else TIMES), p, w, h, E, 3))
    return np.dstack([cor * cob[..., None], cob]).astype(np.float32)

if __name__ == '__main__':
    import sys, time; from multiprocessing import Pool; from recorta import desenho
    sai, *q = sys.argv[1:]; L = [(c, i) for c in TEXTO for i in TEXTO[c]] if not q else [(s.rsplit(':', 1)[0], int(s.rsplit(':', 1)[1])) for s in q]
    Y = []; t0 = time.time()
    for c, i in L:
        im = np.pad(np.array(desenho(c, i)[0]), ((M, M), (M, M), (0, 0))); er = []; u = letreiro(c, i, im, er); print(c, i, [(e[0][:14], e[1]) for e in er], flush=True)
        F = np.array([90, 90, 130]) / 255; b = (u[..., :3] + F * (1 - u[..., 3:])) * 255; a = im[..., 3:] / 255; v = (im[..., :3] * a + F * 255 * (1 - a)).astype(np.uint8); H, W = b.shape[:2]
        z = Image.new('RGB', (W, H * 2)); z.paste(Image.fromarray(v).resize((W, H), 0)); z.paste(Image.fromarray(b.clip(0, 255).astype(np.uint8)), (0, H)); Y.append(z)
    o = Image.new('RGB', (max(z.width for z in Y), sum(z.height for z in Y))); y = 0
    for z in Y: o.paste(z, (0, y)); y += z.height
    o.save(sai); print(round(time.time() - t0, 1), 's')
