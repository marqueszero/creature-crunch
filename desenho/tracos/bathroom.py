# Bathroom sprites. See amplo_tracos.py and comum_b.py.
from tracos.comum_b import *
NARIZ = fala([elipse(117.1, 385.2, 2.4, 1.15)])
D = {217: NARIZ, 254: NARIZ, 279: NARIZ}
# 23 Dec. Redraw the bored eyes in speech and blinks from larger drawings 452 and 454 to
# remove lines across the pupils.
BOLSA = liso((108.1, 380.4), (109.1, 381.9), (111, 382.9))
D |= {
 216: olhar([(109.5, 378.6, 115.2, 379.3, 2.9, .76, 1.35, .5), (117, 379.8, 122.8, 380.4, 2.5, .74, 1.35, .5)], limpa=[[(107.6, 379.4), (109.4, 379.3), (115.4, 379.9), (117, 380.2), (122.6, 380.9), (122.6, 384), (107.6, 384)]], tr=[(BOLSA, .5), ([(109.6, 378.8), (115.2, 379.45), (117.2, 379.9), (122.6, 380.4)], .8)]),
 1087: olhar([(109.2, 379, 115, 379.1, 3.2, .76, 1.35, .5), (116.7, 379.3, 122.8, 379.4, 3, .76, 1.4, .5)], limpa=[[(107.4, 379.6), (123.1, 379.9), (123.4, 384.4), (107.4, 384.4)]], tr=[(liso((107.9, 381), (109, 382.7), (111.2, 383.6)), .5), ([(109, 379), (123, 379.2)], .8)]),
 1088: olhar([(108, 378.6, 114.6, 378.6, 3.7, None, 0, .5, PELE, .72), (116.1, 378.6, 122, 378.6, 3.7, None, 0, .55, PELE, .72)], limpa=[[(107, 379.3), (108, 379), (122.4, 379), (122.4, 385), (107, 385)]], tr=[([(107.6, 378.4), (122.4, 378.4)], .9)]),
 1089: olhar([(108.1, 378.3, 115.2, 378.3, 3.4, .5, 1.3, .5), (116.5, 378.3, 123.5, 378.3, 3.4, .5, 1.3, .5)], limpa=[[(107, 379.1), (108, 378.6), (123.6, 378.6), (124.4, 379.2), (124.4, 383.5), (107, 383.5)]], tr=[([(107.8, 378), (123.8, 378)], .9)]),
}
# 23 Dec, 14:08. Both chins lacked lower and rear outlines even in 1996. Trace the skin edge at the stroke
# width of 1111 and 1096.
def queixo(dx, dy, **k): return fala(tr=[(liso(*[(x + dx, y + dy) for x, y in ((95.7, 396.2), (95.9, 399.6), (97.4, 402.8), (100, 405.6), (103.2, 407.8), (106, 409.4), (108.2, 409.9))]), .85)], **k)
D |= {1112: queixo(0, 0), 1115: queixo(-1, 1, pele=[elipse(112.9, 386, 1.9, .9)])}
# 14:08. Restore the neck front seen on 241, 273, 304, 326 and 1116. Like the chin on 1112, it was missing in
# 1996. Follow the skin from collar corner to where the mouth covers it.
def pescoco(ate=97, g=.85):
    def f(u, canto):
        a = u[..., 3] > .5; X = (np.arange(a.shape[1]) + .5) / 4 - 4 + canto[0]; Y = (np.arange(a.shape[0]) + .5) / 4 - 4 + canto[1]
        P = [(X[c], Y[np.flatnonzero(a[:, c])[-1]]) for c in np.flatnonzero((X > 84.5) & (X < ate)) if a[:, c].any()]; k = max(range(len(P)), key=lambda i: P[i][1] - (P[i][0] > 90) * 99)
        return fala(tr=[(liso(*[(x - .1, y - .3) for x, y in (P[k:][::8] if len(P) - k > 9 else P[k:])]), g)])(u, canto)
    return f
D |= {i: pescoco() for i in (242, 243, 244, 245, 248, 274, 275, 276, 277, 305, 306, 307, 308, 327, 328, 329, 1117, 1120)}
D[429] = fecha_embaixo(455.6, 471.3)      # restore the cheek line under the far eye as in 427, 428 and 430
from tracos.comum_a import depois
D[428] = fecha_embaixo(455.6, 466.5)
D[245] = depois(D[245], por_cima(tr=[(liso((115.7, 373.8), (114.9, 375.6), (113.7, 377.6), (113, 379.2)), .7)]))      # profile between the far eye and nose
D[173] = fala([elipse(94, 386.3, 1.2, 1)])      # 23 Dec. Stray dot below the mouth zigzag.
D[1069] = fala(tr=[(liso((92.8, 388), (92, 389.6), (91.7, 391.4), (92.3, 392.5), (93.9, 392.5), (95.2, 392.1)), .5)])      # restore the dotted hook at the mouth corner using 1070
