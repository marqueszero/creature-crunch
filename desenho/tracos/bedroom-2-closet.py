# Peças do Bedroom 2 Closet. Ver amplo_tracos.py e comum_b.py.
from tracos.comum_b import *
D = {467: fala(cheio=[(liso((394.7, 250.1), (396.8, 251.3), (399.2, 253), (396.8, 252.6), (394.9, 252.4)), VINHO), (elipse(395, 249.6, .5, .5), VINHO)])}
# Segunda volta (23/12): a boca da 468 sem o borrão na língua e o «M» no canto da 481.
D |= {
 468: fala(dentro=liso((387, 252.4), (390.4, 253.7), (394, 256.4), (396.9, 259.8), (395.6, 260.2), (391.6, 258.2), (388.2, 256.6), (386.9, 255)), lingua=liso((387, 256.6), (389.6, 255.4), (393.6, 257.4), (397, 260.4), (394, 260.6), (388, 257.6))),
 481: canto((397.6, 260.1), (394.9, 258.9), L=7, h=2.2, d=1.9, limpa=[[(397, 256.6), (401, 256.6), (405.6, 259.4), (405.8, 262.4), (403.6, 262.6), (400, 261)]]),
}
N547 = elipse(199.4, 269.7, 1.7, .95, 12)
D[547] = fala([[(197.6, 268.6), (199.6, 268.9), (203.4, 269.9), (203.6, 271.2), (199, 271.4), (196.8, 270.9)]], cheio=[(N547, PELE)], tr=[(liso((196.8, 267.6), (197, 269), (196.5, 270.2), (195.6, 271)), .62), (junta(N547, N547[:1]), .5), (liso((202, 271), (203.4, 271.2), (205, 270.7)), .45)])      # o nariz era um borrão colado nos olhos
# O queixo cortado reto e sem linha, porque o desenho de 1996 acaba no pé do quadro dele.
def queixo(*P):      # limpa = tudo abaixo do queixo: a caixa de 1996 acaba nele, e a folga repetia a última linha da folha como uma faixa borrada (581, vista na montagem geral)
 C = liso(*P); (a, b), (c, d) = P[0], P[-1]; return fala([junta(C, [(c, d - 2), (a, b - 2)])], limpa=[junta(C, [(c + .6, d + .3), (c + 9, d + .6), (c + 9, d + 9), (a - 9, d + 9), (a - 9, b + 1.8), (a - .6, b + .4)])], tr=[(C, .72)])
D |= {587: queixo((393.6, 256.4), (397.6, 258), (402.6, 258.6), (407.6, 258)), 581: queixo((389, 266.4), (391.8, 267.9), (395.6, 268.3), (399.6, 267.5))}
D[478] = narina(406.9, 252.3, 2.1, 1.1, 4, folga=0, limpa=[elipse(406.7, 251.2, 1.5, .6)], g=.56)      # o nariz em pedaços marrons, sem contorno
