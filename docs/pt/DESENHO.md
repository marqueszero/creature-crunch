# Desenho

O disco de 1996 vira um pacote de arquivos comuns. Um motor pequeno, sem tela, executa o roteiro a 24 quadros por segundo. Uma página desenha, toca e recebe o mouse. JavaScript puro em módulos, sem dependência e sem etapa de montagem: o mesmo motor roda no navegador e no Node, onde é comparado com o gabarito.

```
disco 1996 ──► conversor/ ──► pacote/ (mídia + roteiro.json) ──► motor/ (regras) ──► web/ (tela, som, mouse)
                                                                   └─► teste/ (compara com o motor antigo)
```

## Regras que não mudam

- Coordenada do jogo é sempre 640 × 480. A página é que amplia. A arte em 4K troca desenho e `escala`, nunca regra.
- Nenhuma regra com nome de cena ou de personagem no motor. Se uma cena sai errada, o erro está num comando.
- O motor não conhece navegador, relógio nem arquivo. Tempo entra por `avancar()`, um quadro por chamada. Sorteio usa semente guardada no estado.
- Comando que o motor não conhece para com erro que diz cena, rotina e índice. Nada passa calado.
- O estado inteiro é um JSON (`salvar`/`restaurar`).

## Pacote (contrato entre as peças)

Mora em `dados/pacote/`, fora do git (`npm run converter`).

```
roteiro.json                 { inicial: "<cena>", … } cenas, atores, variáveis, rotinas e comandos (só o que o motor usa)
midia.json                   todas as cenas, sem pixel: { cenas: { "<Nome da cena>": Midia }, global: { sons } }
cenas/<pasta>/fundo.webp     cenário RGB, sem perda
cenas/<pasta>/a0.webp …      folhas de desenhos, sem perda, até 4096 × 4096, com transparência
cenas/<pasta>/mascara.bin    1 bit por ponto de cada desenho, para o clique
cenas/<pasta>/som/*.flac     um arquivo por clipe
global/som/*.flac            os 113 clipes da aventura
cursores.json, capa.png      os 10 cursores e a capa originais
```

`Midia`:

```
{ pasta, largura, altura, fundo, folhas: ["a0.webp"],
  desenhos: [[folha, sx, sy, w, h, x, y, posMascara]],      // x, y = lugar no palco 640 × 480
  videos: { "<ARQUIVO EM MAIÚSCULAS>": [ { quadros, bandeiras: [[quadro, valor]], faixas: [ [[desenho | -1, duracao], …] ] } ] },
  sons:   { "<ARQUIVO EM MAIÚSCULAS>": [ { arquivo, taxa, amostras } ] } }
```

A chave de `videos` e `sons` é o nome do arquivo original sem a extensão; o índice da lista é a seção ou o clipe, na ordem do disco. `faixas` vem na ordem do disco: a primeira é a da frente, então se desenha da última para a primeira e o clique consulta da primeira para a última. A soma das durações de cada faixa é sempre `quadros`; faixa mais curta no disco segura o último desenho (o motor antigo apagava, e estava errado em 226 seções). `x` e `y` podem passar da borda: o desenho vem inteiro. `arquivo` já inclui `som/`. `mascara.bin`: linhas alinhadas a byte, bit mais alto à esquerda, começando em `posMascara`.

`roteiro.json` (feito por `conversor/roteiro.mjs`, um comando por linha):

```
{ nome, inicial, aventura: { variaveis, rotinas },
  cenas: { "<Nome>": { fundo, variaveis, rotinas, toques, atores: [{ nome, z, retangulo | null, variaveis, rotinas }] } } }
variável   { nome, tipo, valor, guarda?: true }              // guarda = atravessa a descarga da cena
rotina     { parametros: [{ nome, tipo }], locais: [variável], comandos }
comando    { c: "PlayVideo", para?, args?, desligado?: true }   // desligado pelos autores: o original pula
chamada    { chama: "<Rotina>", ator: "<Ator>" | de: "cena" | "aventura", para?, args? }
referência { de: "rotina" | "cena" | "aventura" | "ator", ator?, nome }
valor      número, lógico, texto, { ponto }, { ator }, { cena }, { video: { cena, ator, arquivo, secao } }, { som: { cena | null, arquivo, clipe } }
toques     { "<ARQUIVO>": { "<seção>": [[quadroInicial, quadros, [esq, topo, dir, base] | null], …] } }   // área de clique quando não é a do desenho
```

### Outra língua

`npm run converter:ingles`, com o disco americano em `dados/disco-en`, compara as duas edições e grava só o que muda: `idiomas/en.json` e 636 clipes em `som/en/`, ao lado dos daqui. `--confere` prova cada clipe contra o disco, sem gravar.

```
idiomas/en.json   { lingua, global: { "<ARQUIVO>": [clipes] }, cenas: { "<Cena>": { "<ARQUIVO>": [clipes] } },
                    rotinas: { "<Cena>": [{ ator | null, nome, rotina }] } }
```

- `web/lingua.js` veste isso por cima do pacote daqui; a página e os testes usam o mesmo. O motor não sabe que há línguas.
- Imagens e regras são as do disco daqui, que é o mais novo e traz consertos dos autores (cursor, memória, a pausa que faltava num vídeo dos cachorros). Do americano vêm só as rotinas que tocam som de outro jeito: duas, na abertura (`Intro Sc.K` e `Intro Sc.S`).
- Os clipes ficam na ordem daqui, casados pelo nome que os autores deram: em `Intro Lab Wide` e `Intro Sc.K` a ordem mudou entre as edições. Por isso o save serve às duas línguas e não diz em qual foi feito. A escolha é do aparelho (`creature-crunch:voz`).
- Trocar no meio do jogo é salvar, vestir a outra e restaurar no mesmo quadro. A fala que está no ar segue com a duração da língua antiga, só daquela vez.
- As falas têm durações diferentes, então cada língua tem a sua partida: `teste/partida-1996.en.json`. `LINGUA=en` na frente de qualquer teste joga em inglês; o gabarito é sempre o daqui.

## Motor (contrato com a página)

```
import { criarJogo } from './motor/jogo.js'
const jogo = criarJogo({ roteiro, midia, cobre, semente })   // cobre(cena, desenho, x, y) → o desenho tem ponto ali?
jogo.iniciar()
jogo.avancar()                       // um quadro
jogo.ponteiro({ x, y, botao })       // 'esquerdo' | 'direito'; devolve { aceito, ator, rotina }
jogo.mover({ x, y })                 // devolve o cursor que vale ali
jogo.tecla(codigo)                   // ASCII, como o WM_CHAR do original: Esc 27, Enter 13, Ctrl+S 19
jogo.quadro()                        // { cena, fundo: cena, camadas: [[cena, desenho], …] de trás para a frente, cursor, cursorVisivel }
jogo.vozes()                         // [{ id, cena | null, arquivo, inicioMs, voltas (0 = sem fim), volume, fade }]
                                     // volume 0–1; fade: null | { de, para, inicioMs, fimMs }
jogo.cenas()                         // { atual, preparar: [nomes] }  o que a página precisa ter carregado
jogo.pedido()                        // null | { tipo: 'salvar' } | { tipo: 'mensagem', texto, botoes: 'ok' | 'simnao' } | { tipo: 'fim' }
jogo.responder(valor)                // salvar: true | false; mensagem: 'ok' | 'sim' | 'nao'. Com pedido aberto, avancar() não anda
jogo.salvar() / jogo.restaurar(json)
jogo.tempoMs()
```

`vozes()` descreve o que está soando, não o que mudou. A página compara com o que já toca, liga o que falta e corta o que sumiu; assim um save restaurado volta com o som no lugar.

Um som sem fim soa uma vez só (`unir`, em `motor/som.js`; 23/12/2026). O roteiro de 1996 pede de novo a música do Lab a quem viu a abertura inteira, e as duas soavam desencontradas. Agora o segundo pedido ganha canal próprio, que o roteiro guarda, espera e para como sempre, mas acompanha calado a onda que já toca (`com`): `vozes()` traz uma só, nada recomeça, e parar ou encerrar um dos canais vale para todos. Save antigo com os dois canais se acerta ao abrir. Música com número certo de voltas fica de fora, porque o aviso do fim dela puxa a seguinte. No gabarito nada muda. Prova: `node teste/musica.mjs`.

O clique segue o original: vale com o cursor à vista e diferente de 0 (o vazado, «aqui não há o que clicar»), mesmo com animação em curso. Se `mover()` dá 0 ou `null`, `ponteiro()` devolve `aceito: false`.

Canais de vídeo, como no `INTERRUN.DLL`: cada cena tem um vetor de canais, e `PlayVideo` dá ao vídeo o menor lugar vago **na hora do comando**, mesmo que ele vá esperar. Quem recebe uma ordem é achado nessa hora, por camada e depois por lugar: `StopVideo` e `RestartVideo` contam os que esperam; `EndVideoLoop` só olha o que está no ar, e se o primeiro não é laço sem fim não faz nada.

O que se pinta passa por `aVista`, em `motor/video.js`, que só escolhe desenhos. Relógio, clique, sons, sorteio e estado seguem iguais. O roteiro de 1996 começa a animação nova e solta a pose parada, que ainda fica um quadro ou mais na tela. Outras vezes tira a pose um quadro antes de a nova mostrar o personagem. `aVista` esconde a figura repetida e adianta em um quadro a que faltava.

Um clique durante a entrada pode mandar encerrar uma pose que ainda espera para começar. Se o roteiro perdeu o canal, a pose continua à vista até outro vídeo assumir o personagem. Uma rotina sem desvios que encerra laços e toca um único vídeo indica quais atores aparecem juntos nele. Na saída, a pose antiga continua oculta se a nova já acabou e o fim da música vai trocar a cena. A pintura deduz isso do quadro atual, inclusive ao abrir um jogo salvo.

Vale nas duas artes. `criarJogo({ emDobro: true })` desliga. A prova em `node teste/dobro.mjs` inclui cliques fixos na entrada, na porta e na caixa de areia. Com `--desligado`, o teste exige que os defeitos reapareçam. Se mudar uma miniatura, `node ferramentas/capitulos.mjs` refaz só as imagens que mudaram.

`motor/socorro.js` devolve o cursor quando nenhuma ordem pendente vai devolvê-lo: segue a corrente (vídeo → aviso → rotina) e ignora música e temporizador de enfeite, que nunca acabam.

Além do contrato: `livre()` diz se o jogador pode agir, `fim()` se acabou, `estado()` é o estado por dentro (teste e diagnóstico), `criarJogo({ gabarito: true })` imita os desvios do motor antigo e só serve para comparar. `mover()` devolve `null` com o cursor escondido.

A página pula a abertura pelo `Esc` do próprio jogo e traduz as quatro caixas que a edição brasileira deixou em inglês (`web/principal.js`).

## Arte redesenhada (`pacote-4k/`)

Pacote à parte, em `dados/pacote-4k/`, com as mesmas cenas e os mesmos números de desenho. O motor, o clique e as máscaras não sabem dele: só a pintura da tela muda. Cena que falta nele aparece com a arte de 1996, e sem ele o jogo é todo o de 1996. Quem só converte o disco tem a de 1996; como se faz a nova: `desenho/LEIA.md`.

```
indice.json               { versao: 1, cenas: { "<Nome>": { pasta, fundo, vazios, g, p } } }   // g, p = bytes
cenas/<pasta>/g.bin       os desenhos em 4,5× (palco 2880 × 2160), um WebP depois do outro
cenas/<pasta>/p.bin       os mesmos em 2,25× (1440 × 1080), para celular e janela pequena
cenas/<pasta>/arte.json   { g: [[inicio, bytes, X, Y, L, A] | null, …], p: […] }   // na ordem de midia.desenhos; X, Y no palco grande; null = vazio também em 1996
cenas/<pasta>/fundo-g.webp, fundo-p.webp
```

4,5 não é inteiro: cada desenho é pintado já na fração de ponto em que cai no palco, e desenhos iguais em lugares de fração diferente são imagens diferentes. Por isso X e Y são inteiros e as peças que se encostam não abrem fresta.

A página baixa a cena comprimida e só abre o desenho perto da hora de aparecer (`web/arte.js`), com teto de memória: 192 MB em `g`, 48 MB em `p`. Uma vez por segundo fecha o que não vai aparecer até onde a previsão alcança nem apareceu há 5 s, e guarda no máximo 96 MB (24 em `p`) do que não é para já. No Chrome as peças se juntam em WebGL, fora da tela (`web/pincel.js`), porque o desenho comum dele segura na placa as imagens fechadas; no Safari o WebGL arredonda diferente, e fica o comum. Os sons gerais vêm e se abrem quando a previsão diz que vão tocar; as folhas de 1996 se abrem quando o mouse chega aos comandos, salvo em aparelho que demora mais de 250 ms para abri-las. O quadro só vai à tela com todas as peças prontas; até lá fica o anterior, então nada pisca. `?arte=1996|nova|g|p` força a escolha.

Tela larga: começada e deixada de lado em 22/12/2026, para o jogo ficar na proporção de 1996. O código que desenhava as laterais está em `desenho/lados_*` e em `desenho/lab_*`; o `indice.json` segue trazendo `largo: false`, que a página não lê.

## O que vem (`web/previsao.js`)

O jogo é exato: sem clique, os próximos quadros já estão decididos, sorteio incluído. Uma cópia do motor, sem tela nem som, anda até 12 s na frente e diz à página quais desenhos, sons e cenas vêm. Assim a sala nova chega e é aberta antes de a porta fechar. Clique, tecla, resposta ou save aberto recomeçam a cópia. `node teste/previsao.mjs` prova quadro a quadro. A cena da tela baixa primeiro, depois as previstas; os 20 MB de sons gerais vêm nos intervalos.

`node teste/troca-sala.mjs` e `teste/abertura.mjs` medem a espera em rede de casa boa e ruim (`teste/rede.mjs`). `teste/recorte.mjs` confere câmera e barra de baixo, e `teste/volta.mjs`, a volta do segundo plano.

Fazer e conferir (tudo em `desenho/`): `pacote4k.py PASTA --refaz lista.json` repinta só alguns; `fundos4k.py` acerta a cor dos cenários do ampliador; `junta.py LOTE FUNDOS DESTINO` monta e grava o índice. Depois `tom.py` (tom, furo, sobra), `encosto.py` (fresta entre peças), `montado.py` (quadros inteiros contra 1996) e `folhas.py` (folhas de contato). Outro lote no mesmo formato entra pelo mesmo `junta.py`.

Teste do botão: `node teste/servir.mjs` e `node teste/arte.mjs`. Ritmo e memória: `node teste/ritmo-arte.mjs --cenas Foyer --motor webkit`. Custo por fase (processador, memória, rede), que vale com a máquina cheia: `node teste/esforco.mjs --trechos arquivo --sala Foyer`; num Mac sem Chrome, `CHROME=` aponta o chrome-headless-shell, e `PLACA=nao` faz de conta que não há placa de vídeo.

## Capítulos e momentos (`capitulos/`)

A tela é `web/capitulos.js`. Os dados ficam em `dados/capitulos/`: `lista.json` (ao abrir a tela), `m/<id>.webp` (a imagem, quando aparece) e `e/<id>.json` (o estado do motor, igual a um save, só no toque). Quem escreve tudo é `ferramentas/capitulos.mjs`, a partir de `ferramentas/capitulos.json`: nome, ordem, foto e receita de cada momento. Receita é um ponto da partida de 1996 (`i`), o sorteio se importar (`s`) e os cliques até ali (`h`); a página abre meio segundo antes do último e o dá sozinha.

O estado serve às duas línguas. Mexeu no motor: `node ferramentas/capitulos.mjs --confere` diz se ficou velho. Trocou desenho: `--fotos`. O passeio grava na vaga `creature-crunch:passeio`, nunca na da pessoa. Teste: `teste/capitulos.mjs` (`--so motor|pagina|saves`, `--parte 1/4`).

## Conferência

O gabarito é um motor anterior, escrito em Swift para o macOS: o rastro dele está em `teste/gabarito/`. `teste/partida.mjs` refaz no Node a partida de 150 entradas de `teste/gabarito/entradas.json` e compara, ação por ação, cena, ator, rotina e quadro. Na primeira diferença, para e mostra. A imagem se confere por amostra contra quadros do gabarito.

Na página: `node teste/pagina.mjs [endereço]` refaz a partida de 1996 com mouse de verdade, até os créditos.

No Node, sem navegador: `teste/acaso.mjs N PASSOS SEGUNDOS` joga ao acaso a partir de pontos da partida e acusa erro ou jogador preso; `teste/tela.mjs` desenha qualquer quadro em PNG. No Chromium: `teste/tempo-real.mjs` anda no relógio de verdade, grava o que sai e compara com a soma dos sons que o motor pediu; `teste/dedo.mjs` mede o toque. Das vozes: `teste/voz.mjs` leva saves de uma língua até os créditos na outra, e `teste/troca-voz.mjs` troca no meio da fala, na página.

`teste/grava.mjs` grava qualquer trecho da partida em vídeo sem perda, nas duas artes com os mesmos quadros, e o som em faixas (vozes, música e efeitos, mistura), com o relógio parado; a metade que desenha e soma é `teste/grava-tela.js`. Para separar a voz do resto ele lê `teste/falas.json` (quais clipes são fala, de quem e o texto transcrito). O uso está no topo do arquivo.
