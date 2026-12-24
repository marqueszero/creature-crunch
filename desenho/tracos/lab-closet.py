# Peças do Lab Closet desenhadas à mão. Ver amplo_tracos.py e comum_c.py.
from tracos.comum_c import *
# WESLEY - HOME seção 2: entre o queixo e a cabeça abria uma fatia de fundo na bochecha
FATIA = lambda x, y: camadas(cor([(150.2 + x, 344 + y), (151.6 + x, 344.6 + y), (153.6 + x, 350.6 + y), (155 + x, 353.4 + y), (153 + x, 353.2 + y), (150.8 + x, 350.4 + y)]), tr([(152 + x, 351.4 + y), (153.6 + x, 353.6 + y), (155.6 + x, 355.4 + y)], .85))
D = {576: FATIA(0, 0), 577: FATIA(0, 0), 578: FATIA(0, 0)}
