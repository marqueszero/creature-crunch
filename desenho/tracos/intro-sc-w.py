# Intro Sc.W sprites. See amplo_tracos.py and comum_b.py.
from tracos.comum_b import *
# 23 Dec. Restore the fragmented collar edge as a continuous line on the body and each neck, following the
# original body 79 in this scene.
COLA = liso((269.2, 239.7), (271.5, 240.5), (274.5, 240.7), (277.6, 239.7))
def gola(x0, x1, a, b):
    C = corta(COLA, x0, x1); q = corta(COLA, a, b); return fala([junta([(a + .3, 239.4), (b - .5, 239.2)], q[::-1])], limpa=[junta(C, [(x1, 242.4), (x0, 242.4)])], tr=[(C, .7)])
D = {
 78: fala(cheio=[([(273, 239), (276.4, 239), (277.6, 241.4), (277, 242.6), (273.2, 242.6)], AZUL), ([(282.2, 242.9), (286, 244.1), (286.4, 246), (285.6, 246)], AZUL)], limpa=[junta(COLA, [(277.4, 237), (269.4, 237)])], tr=[(COLA, .7)]),
 61: gola(269.8, 277, 270, 275.4), 62: gola(269.8, 277, 270, 275), 63: gola(269.8, 277, 270, 275), 65: gola(274, 277.6, 274.4, 276.8), 66: gola(273.2, 277.2, 273.6, 276), 67: gola(272.2, 277, 272.6, 274.9),
}
