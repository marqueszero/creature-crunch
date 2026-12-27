# Manual repairs to Wesley's upward-facing dialogue in Trophy Room sections 0 and 9. See amplo_tracos.py.
from amplo_tracos import *
# A gap between nose and upper lip showed the wall, and the nose lost its lower outline. n traces the lower
# nose curve on each head.
VAO = [(129.4, 358.9), (130.8, 358.7), (131.4, 359.4), (133.2, 360.5), (135.6, 360.7), (139.4, 361), (139.9, 363.1), (137, 362.8), (134.6, 362.3), (131.6, 361.2), (129.8, 360.1)]
N363 = liso((131, 358), (131.6, 359.2), (133.2, 360.2), (135.2, 360.7), (136.4, 360.2)); N366 = liso((134.7, 354), (135.4, 355.4), (137.2, 356.8), (139.2, 357.5), (140.3, 356.7))
def sob363(*tr, cheio=()): return por_cima(cheio=[(VAO, PELE), *cheio], tr=[(N363, .66), *tr])
FRESTA = [([(129.9, 360), (134.6, 362), (137, 362.6), (139.6, 363), (139.4, 364), (136.6, 363.4), (134.4, 362.7), (131.7, 361.7), (129.9, 360.7)], PELE)]      # a thin gray line showed through the upper mouth seam
LABIO = (liso((129.5, 359.1), (130.3, 358.6), (131.1, 358.3)), .68)
CIANO = ([(144.7, 361), (146.9, 361), (146.9, 373), (144.7, 373)], PELE)      # original background remnant at the sprite edge
D = {
 349: por_cima(cheio=[([(131, 359.2), (132.4, 360.2), (135.4, 361), (136.8, 362.4), (133.4, 361.8), (131.2, 360.6)], PELE)], tr=[(N363, .66)]),
 350: sob363(LABIO), 505: sob363(LABIO), 351: sob363(LABIO, cheio=FRESTA), 506: sob363(LABIO, cheio=FRESTA),
 510: por_cima(tr=[(N363, .66)]),
 504: por_cima(cheio=[([(125.9, 364.4), (127.4, 363.2), (130, 361.9), (133.6, 362.4), (134.6, 365), (131.2, 367.4), (128.4, 368.2), (126, 367.8)], PELE), (elipse(130.1, 364.3, 3.9, 2.35, 4), LINGUA)],       # tongue between teeth ("th")
               tr=[(liso((129.6, 360.4), (131.8, 361.5), (134.6, 363.2), (136.4, 364.2)), .7), (elipse(130.1, 364.3, 3.9, 2.35, 4), .7), (liso((128.6, 363.9), (130.6, 363.8), (132.4, 364.3)), .42)]),
 354: por_cima(tr=[(N366, .64)]), 514: por_cima(tr=[(N366, .64)]), 355: por_cima(cheio=[([(132.6, 354.4), (134.4, 353.6), (135.4, 355.2), (134, 355.6)], PELE)], tr=[(N366, .64)]),
 345: nova([(liso((144.8, 352.4), (147.2, 354.2), (149, 356), (147.4, 356.9), (145.6, 356), (144.9, 354.2)), PELE)], [(reta((144, 351.6), (149.2, 356.6)), 1.05), (liso((145.1, 353), (145.1, 354.9), (146.2, 356.5), (148, 357)), .6)]),      # eye already closed
 512: por_cima(cheio=[CIANO]), 515: por_cima(cheio=[CIANO]), 516: por_cima(cheio=[CIANO]),
 353: por_cima(cheio=[([(131, 356.8), (132.6, 355.8), (133.6, 357), (135, 358.3), (132.6, 358)], PELE)], tr=[(liso((132.8, 363.6), (134.4, 364.5), (136, 365.4)), .6)]), 513: por_cima(cheio=[([(131.4, 354.6), (134.2, 353.6), (135.2, 355.2), (136, 356.6), (133, 356)], PELE)], tr=[(N366, .64), (liso((132.2, 361.6), (133.6, 362.7), (135, 363.8)), .6)]),
}
from tracos.comum_a import clareia_em, dentes, depois
# 506. The upper row had chipped teeth and loose fragments.
D[506] = depois(D[506], dentes([(126.8, 363.3), (128.7, 362.3), (131.3, 362.7), (133.9, 363.8), (136.5, 364.6), (138.8, 365.9), (140.2, 368.8), (141.2, 371.6), (140.6, 373.2), (137.5, 370.6), (134.2, 368.2), (130.2, 365.7)],
    [(129.2, 364), (132, 364.9), (134.6, 366.3), (137.4, 368), (140.6, 370.4)], [[(130.3, 362.5), (129.9, 365.4)], [(132.7, 363.2), (132.1, 366.9)], [(135.1, 364.2), (134.4, 368.2)], [(137.3, 365.1), (136.6, 369.9)], [(139.4, 367.1), (138.7, 371.5)]]))
# Whiten gray teeth without changing their shape, as in the other rooms.
clareia_em(D, 350, 351, 352, 353, 354, 356, 357, 433, 434, 436, 437, 440, 443, 444, 446, 453, 454, 455, 457, 505, 506, 511, 512, 514)
# 23 Dec. The outline is missing on disc too, but the gap shows at larger sizes.
D[507] = sob363(LABIO, cheio=FRESTA)      # same pose as 351 and 506
