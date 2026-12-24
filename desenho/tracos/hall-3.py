# Peças do Hall 3: o Wesley é o mesmo do Hall 2, ponto a ponto. Ver amplo_tracos.py.
from amplo_tracos import *
IGUAIS = {163: 388, 463: 594, 464: 611, 465: 604, 466: 599, 467: 601, 468: 614, 469: 613, 470: 598, 471: 597, 472: 595, 473: 609, 474: 618, 475: 635, 476: 612, 477: 602, 478: 605, 479: 606, 480: 615, 481: 600, 482: 622, 483: 623, 484: 624, 505: 648, 506: 647, 507: 646, 514: 621, 523: 607, 525: 596, 529: 610}      # desenho daqui: o do Hall 2
D = {i: igual('Hall 2', j) for i, j in IGUAIS.items()}
# A andada de costas pela porta (219 a 242) é a mesma do Hall 1 (102 a 125)
D.update({i: igual('Hall 1', j) for i, j in {220: 103, 221: 104, 222: 105, 223: 106, 224: 107, 225: 108, 226: 109, 227: 110, 228: 111, 229: 112, 230: 113, 235: 118, 236: 119, 237: 120, 238: 121, 239: 122}.items()})
# Virando de costas
D.update({165: igual('Hall 2', 390), 166: igual('Hall 2', 391), 167: igual('Hall 2', 392), 168: igual('Hall 2', 393), 169: igual('Hall 2', 394)})
