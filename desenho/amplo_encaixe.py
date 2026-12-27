"""Hand-drawn corrections fit sprites to the bodies behind them where automatic seam repair falls short.
amplo_fecha.py applies these to finished drawings before its automatic pass.
Use 1996 stage coordinates (640 × 480) at the drawing's actual position. ENCAIXE[(scene, drawing)] lists
steps in execution order.
  ('sob', shape, color)       Fill underneath to hide a body line without touching the sprite's own lines.
  ('cor', shape, color)       Fill on top.
  ('risco', curve, g)         Draw a black stroke of width g with round caps.
  ('sobrisco', curve, g)      Draw the same stroke underneath.
  ('alisa', shape, color)     Snap near matches to the fill to remove a patch's light fringe.
  ('fora', shape)             Clear to transparent.
Shapes and curves interpolate smoothly. Use ('reta', points) for sharp corners. Outlying strokes expand the
sprite. Hit testing still uses the 1996 mask."""
import numpy as np
from PIL import Image, ImageDraw
S = 4                                                            # samples per output pixel along each axis

def curva(P, fecha=False, n=12):
    if isinstance(P[0], str): return np.array(P[1], float)
    P = np.array(P, float)
    if len(P) < 3: return P
    Q = np.vstack([P[-1], P, P[0], P[1]]) if fecha else np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); t = np.linspace(0, 1, n, endpoint=False)[:, None]; R = []
    for a, b, c, d in zip(Q, Q[1:], Q[2:], Q[3:]): R.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(R + ([] if fecha else [P[-1:]]))

def caixa(L):
    q = np.vstack([curva(p[1], 'risco' not in p[0]) for p in L if p[0] != 'fora'] or [np.zeros((0, 2))]); g = max([p[2] for p in L if 'risco' in p[0]] or [0]) / 2
    return (*(q.min(0) - g), *(q.max(0) + g)) if len(q) else None

def veste(b, X, Y, e, L):
    """Apply steps L to finished RGBA sprite b at (X, Y) on the stage scaled by e. Return (b, X, Y)."""
    c = caixa(L); h, w = b.shape[:2]
    if c:
        a = [max(int(np.ceil(v)), 0) for v in (X - c[0] * e, Y - c[1] * e, c[2] * e - X - w, c[3] * e - Y - h)]; b = np.pad(b, ((a[1], a[3]), (a[0], a[2]), (0, 0))); X -= a[0]; Y -= a[1]; h, w = b.shape[:2]
    p = b.astype(np.float32) / 255; p[..., :3] *= p[..., 3:]; leva = lambda P: [tuple(v) for v in ((np.asarray(P) * e - (X, Y)) * S).tolist()]
    for q in L:
        m = Image.new('L', (w * S, h * S)); d = ImageDraw.Draw(m)
        if 'risco' in q[0]:
            P = curva(q[1]); P = np.vstack([np.linspace(P[i], P[i + 1], max(2, int(np.abs(P[i + 1] - P[i]).max() * e * 2))) for i in range(len(P) - 1)]); r = q[2] * e * S / 2
            for x, y in leva(P): d.ellipse((x - r, y - r, x + r, y + r), 255)
        else: d.polygon(leva(curva(q[1], True)), 255)
        m = np.asarray(m.reduce(S), np.float32)[..., None] / 255; cor = np.array([*(v / 255 for v in (q[2] if q[0] in ('sob', 'cor') else (0, 0, 0))), 1], np.float32) * m
        if q[0] == 'alisa': c = np.array(q[2], np.float32) / 255; m = m * (np.abs(p[..., :3] - c * p[..., 3:]).max(-1, keepdims=True) < .13); p[..., :3] += (c * p[..., 3:] - p[..., :3]) * m; continue
        p = p + cor * (1 - p[..., 3:]) if q[0] in ('sob', 'sobrisco') else p * (1 - m) if q[0] == 'fora' else cor + p * (1 - m)
    a = p[..., 3:]; return (np.dstack([np.where(a > 0, p[..., :3] / np.maximum(a, 1e-4), 0), a]).clip(0, 1) * 255).round().astype(np.uint8), X, Y

URSO = (209, 204, 185); PELE = (255, 186, 0)
# Talking bear in Hall 2. Speech sprites 229 and 245 overlay mouths already on 244 and 248. Sprite 245 covers
# the lower mouth with skin (tracos/hall-2.py). For 229, combine the two as in 1996. Keep the burgundy opening
# tapering to the right on the body and align both strokes of 229 with its outline.
BOCA = [(465, 407.1), (467.4, 406), (470, 405.7), (472.6, 406.2), (475.6, 407.3), (473, 408.2), (470, 408.9), (467.4, 408.9), (465.8, 408.2)]
FRESTA = [('cor', ('reta', [(461.5, 404.3), (476.6, 404.3), (476.6, 409), (472, 411.9), (465, 411.9), (463.9, 409.7), (462.6, 408.2), (461.5, 407.2)]), URSO), ('cor', BOCA, (100, 60, 68)), ('risco', BOCA + BOCA[:1], .75), ('risco', [(463.4, 404.9), (462.9, 405.9), (463.6, 406.7), (465.2, 407)], .7), ('risco', [(466.4, 411), (468, 411.4), (469.8, 411.4)], .5)]
NARIZ = [(224.3, 374.7), (225.6, 373), (227.7, 372.55), (229.7, 373.2), (230.6, 374.6), (229.7, 375.9), (227.6, 376.4), (225.4, 376)]
ENCAIXE = {('Hall 2', 244): FRESTA, ('Hall 2', 248): FRESTA, ('Hall 2', 245): [('alisa', ('reta', [(459, 402), (479, 402), (479, 416), (459, 416)]), (210, 204, 186))],
    # On 246 and 247 the protruding snout turned peach and the head outline crossed it. Redraw all of 246 and
    # only the snout on 247.
    ('Hall 2', 246): [('fora', ('reta', [(450, 400), (480, 400), (480, 416), (450, 416)])), ('cor', [(457.9, 406.2), (459.6, 406.2), (461.9, 408.2), (461, 409), (459, 409.7), (457.4, 409.5), (456.9, 408.4), (457.2, 407.2)], URSO),
        ('risco', [(458.1, 406.5), (457.1, 407.7), (457.2, 409.2), (458.5, 409.8), (461.2, 408.9), (465.5, 406.9), (469.3, 405.9), (472, 405.9), (474.8, 407.3)], .75), ('risco', [(470, 405.1), (472, 405.3), (473.4, 406.3)], .7), ('risco', [(461.4, 409.2), (462.6, 410.6), (465.6, 411.2)], .7)],
    ('Hall 2', 247): [('cor', [(459.3, 406.5), (461, 406.7), (463.2, 407.4), (461.4, 408.4), (459.6, 409.1), (458.2, 408.8), (457.9, 407.6)], URSO), ('risco', [(459.2, 405.9), (458, 406.8), (457.5, 408.2), (458.2, 409.4), (459.6, 409.5), (461.4, 408.8)], .75)],
    # Furnace. Restore nose 72 to its original size so it covers the larger nose on face 35 underneath.
    ('Furnace', 72): [('cor', NARIZ, PELE), ('risco', NARIZ + NARIZ[:1], .75)],
    # Kitchen. Green smudge between eye and nose.
    ('Kitchen', 714): [('cor', [(487.3, 352.7), (488.2, 352.4), (489.6, 353), (489.4, 353.8), (488.2, 354), (487.1, 353.6)], PELE)]}
# Trophy Room. The fine line on the tree came out dotted.
ENCAIXE['Trophy Room', 193] = [('risco', [(625.7, 215), (625.35, 218.5), (625, 222.5)], .6)]
# Foyer. A sliver of background showed between the purple outfit and its orange outline.
ENCAIXE['Foyer', 214] = [('sobrisco', [(134.2, 259.5), (133.9, 261.6), (132.4, 264.6), (130.2, 268), (127.9, 271.4)], 1.4)]
