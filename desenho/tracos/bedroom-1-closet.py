# Bedroom 1 Closet sprites. See amplo_tracos.py and comum_b.py.
from tracos.comum_b import *
D = {287: fala([[(310.2, 252.2), (317.6, 250.6), (317.4, 252.5), (314, 253.9), (310.2, 254.6)]], tr=[(liso((311, 253.4), (313.6, 252.8), (316.8, 251.4)), .6)])}      # join the three dots into one forehead crease
# 23 Dec. Restore the scribbled mouth corner in 333 using the zigzag from 337 at the original coordinates.
D[333] = fala([[(347.7, 276.6), (351, 275.3), (354, 274.2), (363, 274.2), (363, 281), (348.6, 281)]], tr=[risco((346.8, 276.9), (348.6, 278), (350.8, 278.6), (353.3, 278.9), quina=[(353.5, 276), (357.1, 279), (357.2, 275.7), (361.5, 278.8)], g=.74)])
D[352] = fala([[(218.4, 265.9), (220.2, 264.2), (222.6, 264.2), (224, 268), (223.6, 270.6), (221.4, 270.2)]], tr=[risco((228, 265.6), (226, 267.6), (224.6, 269.5), quina=[(222.3, 265.4), (221.5, 268.8), (219.6, 266.3)], g=.72), (liso((215.9, 265.5), (218.6, 268.1), (221.4, 270.4), (224.6, 272.7)), .78)])      # 23 Dec. Replace the loop at the mouth corner with points.
