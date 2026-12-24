# Como se faz a arte redesenhada

Os desenhos de 1996 vão a um ampliador em folhas, voltam quatro vezes maiores, e os scripts daqui devolvem a cor, o contorno e o lugar exato de cada um, com os consertos traçados em código (`amplo_consertos.py`, `amplo_olhos.py`, `tracos/`). A história e o porquê estão em `docs/`; o formato do resultado, em `docs/pt/DESENHO.md`.

Precisa de Python 3.11 ou mais novo com `pip install -r requirements.txt`, e do disco já convertido (`npm run converter`). Tudo daqui de dentro:

```sh
cd desenho
A=../dados/ampliado

# 1. Os desenhos de uma cena em folhas de 640 × 480, vizinhos de animação juntos
./py.sh amplo_folhas.py $A/folhas "Hall 1"

# 2. Cada folha $A/folhas/hall-1-NN.png ampliada 4 vezes, em $A/quatro/hall-1-NN.k4b-c0-x4.png
#    e o cenário ../dados/pacote/cenas/hall-1/fundo.webp, em $A/fundos-4x/hall-1--fundo.k4b-c0-x4.png
#    O ampliador não está aqui. Usamos o Kandinsky ImageSR 2.0 (4B); qualquer outro serve, com esses nomes de arquivo.

# 3. As folhas ampliadas viram desenhos do jogo; os cenários voltam à cor de 1996
CC_JUNTOS=6 ./py.sh amplo_pacote.py $A/folhas $A/quatro ../dados/arte/parte-0 "Hall 1"
./py.sh fundos4k.py ../dados/fundos hall-1

# 4. Tudo no pacote que a página lê
./py.sh junta.py ../dados/arte ../dados/fundos ../dados/pacote-4k --parcial
```

`npm run jogar` já mostra as cenas que existirem; as outras seguem com a arte de 1996.

- Para recompor os letreiros fora do macOS, aponte `CC_TIMES` e `CC_HELV` para os arquivos de Times New Roman e Helvetica.
- **A cartela de bocas:** várias salas usam as bocas grandes do próprio animador, encolhidas (`amplo_carta.py`). Ela vem em `tracos/carta/`; para tirar outra, monte antes Lab Closet, Bedroom 2 Closeup e Game Room e rode `./py.sh cartela.py ../dados/arte/parte-0`.
- **Os consertos à mão valem para o ampliador que usamos.** Estão em pontos de 1996, então caem no lugar certo com qualquer outro, mas podem sobrar ou faltar.
- **Conferir:** `amplo_novo.py` (folhas de 1996 e do novo lado a lado), `amplo_some.py` (detalhe que sumiu), `amplo_cor.py`, `amplo_furo.py`, `amplo_vazio.py`, `amplo_camadas.py` (emendas entre peças), `amplo_mexe.py` e `tremor.py` (de um quadro para o outro). O uso está no topo de cada um.
- **`lados_*` e `lab_*`** são a tela larga, que ficou pelo caminho. **`desenha.py`, `traco.py`, `pena.py`, `pintura.py`, `pacote4k.py`** são a primeira tentativa, que redesenha pelo contorno sem ampliador nenhum: `./py.sh pacote4k.py ../dados/arte/parte-0 "Hall 1"` faz o lugar dos passos 1 a 3 para os desenhos.
