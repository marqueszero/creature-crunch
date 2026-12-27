"""Contact sheet of original and new drawings labeled with scene:drawing and reason.
  folha.py BATCH_DIR OUTPUT.jpg CRITERION N [START]
Choose buracos (gaps), sumiu (lost detail), nasceu (new detail), muito (large differences), errados (wrong
colors), acaso (random) or grandes (largest)."""
import sys, json, random
from PIL import Image, ImageDraw
F = (127, 158, 190)

def par(o, b, alto, largo):
    """Show original o and redraw b (any scale) at the same size."""
    s = min(alto / o.height, largo / o.width, 12); t = (max(1, round(o.width * s)), max(1, round(o.height * s)))
    q = Image.new('RGBA', (t[0] * 2 + 4, t[1]), F + (255,)); q.alpha_composite(o.resize(t, 0)); q.alpha_composite(b.resize(t, 3), (t[0] + 4, 0)); return q.convert('RGB')

def monta(itens, saida, W=2000, alto=300, largo=420):
    x = y = h = 0; P = []
    for q, nome in itens:
        if x + q.width > W: x = 0; y += h + 4; h = 0
        P.append((q, nome, x, y)); x += q.width + 10; h = max(h, q.height + 12)
    o = Image.new('RGB', (W, y + h), (20, 20, 24)); d = ImageDraw.Draw(o)
    for q, nome, x, y in P: o.paste(q, (x, y + 12)); d.text((x + 2, y), nome[:max(12, q.width // 6)], fill=(255, 255, 0))
    o.save(saida, quality=92); print(saida, o.size)

def peso(r, c):
    if c == 'buracos': return sum(b[0] for b in r.get('buracos', []))
    if c in ('sumiu', 'nasceu'): return sum(x[1] for x in r[c])
    if c == 'errados': return sum(x[0] for x in r['errados'])
    if c == 'muito': return r['muito']
    if c == 'grandes': return r['w'] * r['h']
    return random.random()

if __name__ == '__main__':
    pasta, sai, crit, n = sys.argv[1:5]; de = int(sys.argv[5]) if len(sys.argv) > 5 else 0; random.seed(3)
    R = [json.loads(l) for l in open(pasta + '/relatorio.jsonl')]; print('erros', [r for r in R if 'erro' in r][:3]); R = [r for r in R if 'erro' not in r]
    L = sorted([(peso(r, crit), r['n'], r) for r in R], key=lambda t: (-t[0], t[1])); L = [t for t in L if t[0] > 0][de:de + int(n)]
    monta([(par(Image.open(f"{pasta}/{r['n']:05d}-o.png").convert('RGBA'), Image.open(f"{pasta}/{r['n']:05d}.png").convert('RGBA'), 300, 420), f"{r['cena']}:{r['desenho']} {p:.3g}") for p, _, r in L], sai)
