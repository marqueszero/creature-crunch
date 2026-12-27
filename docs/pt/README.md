# Creature Crunch Remastered

[English](../../README.md)

Este é um remake de fã, gratuito e para o navegador, do Criatura Crunch: O Monstro, o jogo de PC de 1996 (Creature Crunch no original, Monster Mix na Holanda). É o jogo inteiro, com as vozes originais e a arte remasterizada em HD, e dá para jogar online.

**Jogue agora: [creaturecrunch.x9kqz.uk/?pt](https://creaturecrunch.x9kqz.uk/?pt)** (sem instalar nada). Há também [uma página sobre o jogo](https://creaturecrunch.x9kqz.uk/sobre).

Creature Crunch é um desenho animado de apontar e clicar. Wesley, um menino de bicicleta, para na mansão errada, é transformado em monstro por um cientista maluco e precisa achar a saída com um cérebro dentro de um vidro. As vozes originais são de Martin Short e Eugene Levy. O disco já não roda nos computadores de hoje. Esta versão roda no computador ou no celular.

![Wesley no laboratório, 1996 à esquerda e hoje à direita](../img/lab-wesley.webp)

*Esquerda: 1996, aumentado. Direita: hoje. Um botão no jogo troca entre os dois.*

## Obrigado

Isto existe por causa das pessoas que fizeram o jogo há trinta anos. Obrigado a **Ted Mathot** e **John Mathot**, que dirigiram e produziram; a **Ken Segall**, que escreveu; a **Charles Scalfani** e **Stephen Poehlein**, que fizeram o programa que deu vida a ele; a **Bill Ungerman** e **Glenn Lacey**, pela música e pelo som; a **Martin Short** e **Eugene Levy**, pelas vozes; e a cada artista, animador e pintor dos créditos.

No Brasil jogamos em português, e para nós o Wesley vai sempre ter a voz de **Marcelo Campos**. Obrigado a ele e a todo o elenco brasileiro.

Obrigado também a quem guardou os discos, o manual e a música no [Internet Archive](https://archive.org), para o jogo não se perder: **denzquix**, **discpreserver**, **Games&Cigarettes**, **cyberzon**, **VLC's Archive**, **Villermen** e **Nightsy**. [O que cada um guardou](CREDITOS.md#quem-guardou-os-discos) está nos créditos.

O nome de todo mundo está nos **[créditos](CREDITOS.md)**. Se você trabalhou no jogo e algo ali está errado ou faltando, abra uma issue, por favor.

Eu cresci com esse jogo. Eu e meus irmãos terminamos várias vezes, e quis dividir isso com a minha família neste Natal.

*Henrique Marques*

## O que tem

- O jogo completo, da abertura aos créditos, seguindo as regras do original de 1996.
- As 56 cenas em resolução maior, até 2880 × 2160, no formato de tela original.
- Vozes em português do Brasil e em inglês. Dá para trocar no meio de uma frase.
- 27 capítulos e 532 momentos para onde pular, como [os dinossauros da lavanderia](https://creaturecrunch.x9kqz.uk/?pt#lavanderia-rex).
- Jogos salvos, guardados no seu próprio navegador.

Ainda não foi testado num computador Windows nem num telefone Android de verdade. A página [como está](STATUS.md) lista o que se sabe que está errado.

## Leia mais

- **[Como aconteceu](HISTORIA.md)**: a história, com as tentativas que falharam.
- **[Como funciona](COMO-FUNCIONA.md)**: o disco de 1996, o conversor, o motor, a página.
- **[Desenho técnico](../DESIGN.md)** (em inglês): o contrato entre as peças, com todos os formatos de arquivo.
- **[A arte](ARTE.md)**: como cada desenho foi ampliado e corrigido, com antes e depois.
- **[Créditos](CREDITOS.md)** e **[como está](STATUS.md)**.

## O jogo inteiro está aqui

Até onde sabemos, ninguém mais vende nem cuida do Creature Crunch, e pouca gente ainda tem o disco. Um repositório que só funcionasse com um disco de 1996 não manteria o jogo vivo. Por isso este tem tudo: a arte de 1996, a arte nova, as vozes em português e em inglês, a música e o roteiro do jogo, pronto para rodar.

Você precisa do [Node.js](https://nodejs.org) 24 ou mais novo e de uns 2 GB livres. Mais nada, nem internet depois de baixar.

```sh
git clone https://github.com/marqueszero/creature-crunch
cd creature-crunch
npm start                   # depois abra http://127.0.0.1:8899/
```

Faça cópias, por favor. Faça um fork, baixe, guarde num disco em algum lugar.

Os discos originais estão guardados no Internet Archive: o [brasileiro](https://archive.org/details/creaturecrunchbr) e o [americano](https://archive.org/details/creature-crunch-usa), e também a [trilha sonora](https://archive.org/details/criatura-crunch-trilha-sonora-oficial). Se quiser repetir a conversão a partir do disco, os passos estão em [Como funciona](COMO-FUNCIONA.md#converta-o-disco-você-mesmo).

## As pastas

| Pasta | O que tem |
|---|---|
| `motor/` | o motor: as regras do jogo, sem tela |
| `web/` | a página: imagem, som, mouse e toque |
| `conversor/` | o conversor do disco |
| `desenho/` | as ferramentas da arte |
| `servidor/` | um servidor pequeno e opcional, para passar jogos salvos entre os seus aparelhos |
| `teste/` | os testes, com partidas automáticas |
| `ferramentas/` | outras ferramentas, como a que faz os capítulos |
| `jogo/` | os dados do jogo: arte, vozes, música e roteiro |
| `docs/` | os textos em inglês, com estes em `docs/pt/` |

Os comentários do código estão em inglês. Os nomes das pastas, funções e variáveis estão em português.

## Como foi feito

Henrique Marques dirigiu, jogou, achou os defeitos e fez as escolhas. O Claude Opus 5.6, no Claude Code, escreveu o código e desenhou as correções, como curvas em código. Um ampliador gratuito, que roda no próprio computador, fez a primeira passada da arte. Nenhum gerador de imagem redesenhou personagem.

Pedro Lisboa fez em 2026 o port dele para navegador, independente deste, e também vale a visita: [phlisboa/creature-crunch-web](https://github.com/phlisboa/creature-crunch-web).

## Licença

O código e os textos estão sob a [licença MIT](../../LICENSE): use para o que quiser. Os personagens, a arte, as vozes e a música vêm do jogo de 1996 e foram feitos pelas pessoas dos [créditos](CREDITOS.md). Estão aqui para o jogo não se perder, e a licença MIT não vale para eles, porque não são nossos para licenciar. Se você fez este jogo e quer mudar alguma coisa aqui, abra uma issue.
