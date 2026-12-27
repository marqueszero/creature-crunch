# Como funciona

[English](../HOW-IT-WORKS.md) · [Voltar ao README](README.md)

O disco de 1996 é convertido uma vez em arquivos comuns da web. Um motor pequeno, sem tela, executa o roteiro do jogo a 24 quadros por segundo. Uma página desenha a imagem, toca o som e repassa os cliques. É tudo JavaScript puro, em módulos, sem framework e sem etapa de montagem.

```
disco de 1996 ──► conversor/ ──► pacote (imagens, som, roteiro) ──► motor/ (regras) ──► web/ (tela, som, mouse)
                                                                       └─► teste/ (partidas automáticas)
```

Os comentários do código estão em inglês. Os nomes das pastas, funções e variáveis estão em português.

## O disco

O jogo foi feito com o PixCel, um sistema de animação e autoria escrito por Charles Scalfani e Stephen Poehlein. O disco traz:

- 56 cenas, da estrada da abertura aos créditos;
- 651 atores, ou seja, tudo o que se mexe ou responde a um clique, com 1.741 rotinas e 8.673 comandos ao todo;
- 1.225 clipes de som;
- 22.254 desenhos, ou 19.608 depois de tirar as cópias iguais.

Tudo mora num palco de 640 × 480. A maioria das animações vem em duas versões, uma em 256 cores, para os computadores da época, e outra em cores completas. O remake usa a de cores completas.

O PixCel tinha duas metades: o programa que toca o jogo, `PIXRUN.EXE`, e uma biblioteca com as regras, `INTERRUN.DLL`. Quando os dados deixavam dúvida sobre o que devia acontecer, a resposta veio da leitura desses dois programas. Nada do código deles está neste repositório.

## O conversor (`conversor/`)

Ele lê uma cópia do disco e grava um pacote que o navegador entende:

- `roteiro.json`: o roteiro, um comando por linha, por exemplo «toque este vídeo», «espere», «se o Wesley tem a chave»;
- `midia.json`: onde cada desenho fica no palco e quanto tempo dura;
- cenários e desenhos em WebP sem perda;
- uma máscara de um bit por desenho, para o clique acertar o desenho e não a caixa vazia em volta;
- um arquivo FLAC por clipe de som.

Depois da conversão, um segundo programa reabre tudo e compara com o disco, ponto a ponto. O resultado foi zero erros. Algumas esquisitices são do próprio disco: 30 cenários têm o vermelho e o azul trocados na última coluna de pontos, e o conversor acerta repetindo a coluna vizinha.

## O motor (`motor/`)

O motor não conhece navegador, relógio nem arquivo. Cada chamada anda o jogo exatamente um quadro, 1/24 de segundo. Os sorteios usam uma semente guardada no estado do jogo. Assim, os mesmos cliques nos mesmos quadros dão sempre o mesmo jogo, e é isso que permite testar.

Não há código para uma sala ou um personagem em especial. Se uma cena sai errada, o erro está em como um comando foi entendido, e consertar o comando conserta em todo lugar. Comando que o motor não conhece para com um erro que diz onde ele está.

Seguir o programa de 1996 trouxe à tona muitas regras miúdas. Algumas:

- os autores desligaram 40 comandos e os deixaram no disco, e o original pula todos;
- dá para clicar sempre que o cursor está à vista, mesmo no meio de uma animação;
- uma camada de animação que acaba antes segura o último desenho, em vez de sumir.

Em poucos lugares o motor se afasta de 1996 de propósito. O original podia travar para sempre se você clicasse na hora errada. Aqui o motor reconhece a espera que nada vai encerrar e a solta em um segundo. A música do laboratório não toca mais em dobro por cima dela mesma, e os personagens não aparecem mais repetidos na troca de animação.

## A comparação com 1996

A primeira referência foi o motor antigo em Swift, da [primeira tentativa](HISTORIA.md), que já ia da abertura aos créditos. O motor novo teve de bater com ele em 150 ações de jogador: mesma cena, mesmo personagem, mesma rotina, mesmo quadro, ao longo de 39.543 quadros. Hoje essa partida leva menos de um segundo.

Onde o motor antigo se mostrou errado, a referência passou a ser o programa original. Com as regras de clique de 1996, a partida inteira tem 152 cliques. Os testes também a repetem com mouse de verdade num navegador de verdade, nas duas línguas, e clicam ao acaso dezenas de milhares de vezes procurando um lugar onde o jogador fique preso.

Um limite, para ficar claro: as imagens vêm direto do disco e as regras foram lidas do programa original, mas o remake não foi comparado lado a lado com o original rodando num computador de 1996.

## A página (`web/`)

- **O som é o relógio.** O jogo segue o tempo da placa de som, por isso voz e boca andam juntas, e parar o som para tudo.
- **Ela sabe o que vem.** Como o jogo é exato, uma cópia muda do motor anda até 12 segundos na frente e diz à página quais desenhos, sons e salas vão fazer falta. Se você clica, a cópia recomeça dali. É por isso que a sala nova costuma estar pronta antes de a porta acabar de abrir.
- **Arte em dois tamanhos.** Os desenhos novos existem em 4,5 vezes o tamanho original (2880 × 2160) e em 2,25 vezes (1440 × 1080), para celular e janela pequena. O motor não sabe deles: só muda a pintura, e as máscaras de clique seguem as de 1996. Um botão troca entre a arte de 1996 e a nova no meio da cena.
- **Memória.** Só ficam abertos os desenhos que estão para aparecer. No Chrome as peças se juntam com WebGL. No Safari usam o desenho comum, porque lá o WebGL arredonda as cores de outro jeito.

## Duas línguas

Os discos brasileiro e americano foram comparados clipe a clipe. As imagens e as regras são do brasileiro, que é mais novo e traz consertos dos autores. O inglês acrescenta 636 clipes de voz e duas rotinas pequenas da abertura. Os clipes são casados pelo nome que os autores deram, então dá para trocar de língua no meio do jogo, e um jogo salvo abre nas duas.

Fora do Brasil o site abre em inglês, e no Brasil em português. Um link terminado em `/?en` ou `/?pt` vale mais que isso, e o botão dentro do jogo também.

## Saves e capítulos

O estado inteiro do jogo é um pequeno JSON. Salvar grava esse arquivo no seu próprio navegador, então no site público o seu jogo fica no seu aparelho.

A tela de capítulos usa a mesma ideia: 27 capítulos e 532 momentos, cada um um estado salvo mais o clique que começa a piada. Vinte e seis momentos da abertura e do final foram escolhidos à mão. Os outros vieram de um programa que clicou em tudo, em cada ponto de uma partida inteira. Passear por ali não mexe no seu jogo salvo.

Dá para fazer um link para um capítulo ou momento com o nome dele depois de um `#`, por exemplo [os dinossauros da lavanderia](https://creaturecrunch.x9kqz.uk/#lavanderia-rex).

## Converta o disco você mesmo

O repositório já traz o jogo convertido em `jogo/`, então isto é só para quem quer repetir o trabalho ou estudar os formatos. Você precisa do FFmpeg, das ferramentas WebP (`cwebp` e `dwebp`) e do conteúdo do [CD brasileiro](https://archive.org/details/creaturecrunchbr) (a pasta com `STARTUP.EXE` e `PIXCEL/`) em `dados/disco-pt`. Depois:

```sh
npm run converter           # cerca de 1 minuto, grava 247 MB em dados/pacote
npm run converter:confere   # compara cada desenho e cada som com o disco
npm run jogar               # depois abra http://127.0.0.1:8899/
```

Para as vozes em inglês, ponha o [CD americano](https://archive.org/details/creature-crunch-usa) em `dados/disco-en` e rode `npm run converter:ingles`. Os discos também podem ficar onde estão, com `DISCO=/caminho` e `DISCO_EN=/caminho`. O jogo convertido assim mostra a arte de 1996, porque a arte nova é uma camada à parte.

`npm run teste` joga a partida inteira sozinho, sem tela.

## Mais detalhe

O [DESIGN.md](../DESIGN.md), em inglês, é o contrato técnico entre as peças, com todos os formatos de arquivo.
