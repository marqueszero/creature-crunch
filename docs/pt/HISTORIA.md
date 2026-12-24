# Como aconteceu

[English](../HISTORY.md) · [Voltar ao README](README.md)

Esta é a história do remake, com as datas, os números e o que deu errado. As datas vêm do histórico de commits do próprio projeto.

## O jogo

Creature Crunch saiu em 1996, feito pela Class6 Interactive e pela TechToons, com as vozes de Martin Short e Eugene Levy. Um menino chamado Wesley vai de bicicleta até a mansão errada, um cientista maluco o transforma em monstro, e ele precisa achar a saída com a ajuda do Brian, um cérebro dentro de um vidro. Você clica nas coisas. Quase tudo responde com uma piada.

No Brasil ele se chamou Criatura Crunch, dublado em português e vendido com uma revista. Foi com essa versão que Henrique Marques cresceu. Ele e os irmãos terminaram o jogo várias vezes. Trinta anos depois, quis jogar com a família no Natal, e o disco já não roda nos computadores que as pessoas têm.

Ele conta mais ou menos um ano entre a ideia e hoje. O código é mais novo que isso: o primeiro commit registrado é de 26 de agosto de 2026, e a versão que dá para jogar foi recomeçada do zero em 21 de dezembro de 2026.

## Primeira tentativa: um app de Mac que inchou (agosto a outubro)

A primeira versão era um app de Mac em Swift, escrito com agentes de programação por IA (Claude e o Codex, da OpenAI). O disco tem formatos de arquivo próprios, feitos para um motor chamado PixCel, e ninguém tinha deixado uma descrição deles. Os primeiros dias, de 26 a 29 de agosto, foram para ler esses arquivos byte a byte: cenários, animações, sons e, por fim, os roteiros que fazem o jogo andar.

Essa parte deu certo, e é por causa dela que o resto foi possível. O que não deu certo foi tudo o que se construiu em volta. Cada passo pequeno ganhava o seu documento, os seus testes e as suas conferências. Uma revisão em 7 de outubro disse com todas as letras: o projeto «não é lixo, mas está otimizado para provar fatias, não para jogar». Naquela data, quem jogasse normalmente ia da porta da frente ao laboratório e pouco mais.

No mesmo dia o trabalho mudou de rumo, e uma partida automática enfim foi da abertura aos créditos, com 150 ações de jogador. Em 9 de outubro, quando parou, o projeto tinha 180 commits, umas 68 mil linhas de Swift, 622 testes e 187 registros de decisão. O Henrique ainda não tinha jogado nele uma partida inteira.

## Do zero (21 de dezembro)

Na noite de 21 de dezembro ele pediu para começar de novo: primeiro rodar no navegador, depois a tela larga, depois toda a arte em alta resolução.

Começar do zero não era esquecer. Três coisas do projeto antigo ficaram: o conhecimento dos formatos, a partida automática de 150 ações e o próprio motor antigo, só como referência para comparar. A arquitetura e a cerimônia ficaram para trás.

| Hora, 21 de dezembro | O que existia |
|---|---|
| 20:06 | Primeiro commit: o pedido e o plano |
| 20:26 | O conversor lê todas as imagens e sons do disco |
| 20:37 | O motor novo faz as 150 ações igual ao antigo |
| 20:56 | O jogo completo, da abertura aos créditos, no navegador |
| 21:09 | O Henrique já jogou num celular e num Mac |
| 23:21 | Vozes em inglês, tiradas do disco americano |

Foi rápido assim porque a leitura difícil tinha sido feita em agosto.

O motor novo teve então de parar de imitar o antigo, que errava em alguns pontos. Em 226 trechos de animação, por exemplo, ele apagava desenhos cedo demais, e um trampolim e um relógio sumiam. Nesses casos foi lido diretamente o programa original de 1996, e é a ele que o motor novo obedece.

Jogar trouxe a primeira reclamação: no celular, o dedo «não ia na hora». Era verdade. Um toque demorava 131 ms para valer, e agora demora 1. Um toque meio torto, até 10 pontos fora, acertava 30% dos alvos, e agora acerta 81%.

## A arte, tentativa um: curvas por código

O Henrique tinha uma regra para os desenhos: «redesenhe você mesmo, sem gerador de imagem». Então o primeiro método foi só código. Ele olhava cada ponto de 1996, calculava quanto havia ali de tinta e de cor, e desenhava curvas limpas por cima. Numa amostra de 600 desenhos, 590 passaram na conferência automática sem perder nenhuma peça. O Wesley andando ficou ótimo, e ele aprovou naquela noite.

Duas horas depois, ele olhou o laboratório de perto: «o ursinho nem parece ursinho, e o Wesley está com a cara e os olhos derretidos». Tinha razão, e a conferência automática não tinha visto nada. O código seguia pontos sem saber o que eles eram. Num ursinho de 28 pontos de largura, juntou um olho com o focinho. No Wesley, juntou pálpebra, nariz e boca. Num bilhete, emendou as letras.

![Ursinho, Wesley e um bilhete, em 1996 e em três tentativas](../img/four-attempts.webp)

*Em cima: 1996. A: curvas por código, a tentativa que derreteu. B: um ampliador feito para desenho animado (Real-ESRGAN). C: o ampliador escolhido (Kandinsky ImageSR 2.0). São todos testes, antes de qualquer correção.*

## Tentativa dois: o ampliador vê, o desenho decide

A saída foi ideia dele: usar um ampliador que roda no próprio computador para enxergar mais detalhe, e desenhar a partir dali. A regra virou «o ampliador vê, a mão assina». O programa aumenta o desenho, e depois o nosso código devolve as cores de 1996, o contorno e a transparência. Onde o resultado está errado, o traço é refeito em código, desenho por desenho.

O laboratório entrou no ar assim às 2h04 da madrugada de 22 de dezembro. O resto do jogo virou umas 750 folhas de desenhos para o ampliador, perto de um minuto cada quando a máquina não fazia mais nada, e vários minutos quando era dividida. Rodou principalmente à noite. A última folha acabou em 23 de dezembro, às 9h56, e minutos depois as 56 cenas estavam no ar com a arte nova.

## Tela larga: começada, quase pronta, jogada fora

O plano original tinha tela larga. Foram desenhadas laterais para 47 cenas, além do laboratório: mais estante, mais parede, mais mato. Personagens que sumiam na beira da tela precisavam de algo atrás do que sumir, e assim apareceram colunas, cortinas e batentes. Na manhã de 22 de dezembro, 13 cenas estavam no ar em tela larga.

![O laboratório em tela larga, que foi abandonada](../img/abandoned-widescreen.webp)

*O laboratório em tela larga. As beiradas da esquerda e da direita nunca existiram em 1996.*

Perto do meio-dia o Henrique cortou: o formato original, com arte melhor, bastava. O jogo voltou ao 4:3 na mesma tarde. Olhando agora, foi a decisão certa. Cada parede inventada era algo que os autores não tinham desenhado, e o tempo foi para os rostos.

## Rostos pequenos

Quando o Wesley está longe, a cara dele em 1996 são uns poucos pontos, às vezes três ou quatro para um olho. O ampliador transforma isso num rabisco cheio de certeza. Foi o que tomou a maior parte de 23 de dezembro.

A primeira lição foi sobre conferir. As 56 cenas tinham sido aprovadas com alguns desses erros à vista, porque o jogo monta o personagem com peças separadas (corpo, olhos, boca) e cada peça tinha sido olhada sozinha. São 3.079 pecinhas dessas. Montadas, o Wesley ficava com os olhos borrados e um urso do corredor tinha duas bocas. O Henrique viu jogando. Desde então todo desenho é conferido montado, como o jogo mostra.

A segunda lição foi onde procurar a resposta. Os animadores de 1996 tinham desenhado as mesmas bocas e poses em tamanho maior, em outras salas. O Wesley pequeno passou a ser desenhado como o Wesley grande visto de longe: os pontos de 1996 dizem onde cada coisa está e qual é a pose, e o desenho maior diz o que cada traço significa. Veio daí o zigue-zague no canto da boca, que faltava nas nossas primeiras correções e que ele notou na hora.

![Bocas pequenas, antes e depois da correção](../img/small-mouths.webp)

*1996, depois A, como saiu do ampliador, depois B, corrigido.*

Só naquele dia, os olhos foram refeitos em 322 desenhos de 21 salas, além de centenas de bocas, dentes, narizes e queixos. Uma última passada olhou 4.351 recortes de rosto e achou mais 14 desenhos com defeito. Os 14 foram consertados.

## Todo mundo em dobro

Em algumas trocas de animação, um personagem aparecia duas vezes por alguns quadros, ou sumia por um. Pela leitura do programa original, em 1996 já era assim. Com os pontos borrados, as duas cópias quase coincidiam e ninguém notava. Com o contorno limpo, dava para ver.

Num teste de um milhão de quadros, 5.316 mostravam a mesma figura duas vezes no mesmo lugar. Depois do conserto não houve nenhum, em 2,9 milhões de quadros. O conserto só escolhe o que pintar. Tempo, cliques e sons ficaram como estavam.

## «O jogo não parece otimizado»

Na tarde de 23 de dezembro ele disse que o jogo não parecia leve. Uma parte era bobagem: a rede na frente do site mandava os navegadores guardarem o código velho por quatro horas, e ele ainda jogava a versão pesada da manhã. O resto era trabalho de verdade. A memória no Chrome caiu de uns 1.270 para 790 MB, e o que se baixa até poder jogar o laboratório caiu de 50 para 28 MB. Ele pôs uma condição, a imagem tinha de ficar idêntica, e por isso cada mudança foi comparada com a versão anterior: 2.400 quadros no Chrome e outros tantos no motor do Safari, zero pontos diferentes. O trabalho do processador por quadro não melhorou. No Chrome piorou cerca de 1 ms, que é o preço da memória.

## O último dia

Em 23 de dezembro vieram também o endereço público (10h44), a tela de capítulos, com 27 capítulos e 532 momentos para onde dá para pular (11h50), a língua escolhida pelo país, links que abrem numa língua, uma segunda cópia do site que responde se o servidor principal cair, e este repositório.

O projeto novo tem mais de 290 commits em três dias. Saber o que fazer nesses três dias levou bem mais do que isso.

## Quem fez o quê

Henrique Marques dirigiu. Escolheu o caminho, jogou, achou os defeitos e decidiu o que ficava e o que ia fora. O Claude Opus 5.6, trabalhando no Claude Code, escreveu o código e desenhou as correções, como curvas em código. Nenhum gerador de imagem redesenhou personagem. A ampliação foi feita por um ampliador gratuito que roda no próprio computador, e [a página sobre a arte](ARTE.md) conta o que ele errou.

Tudo o que dá gosto no jogo já estava no disco em 1996. Os nomes de quem pôs lá estão nos [créditos](CREDITOS.md).
