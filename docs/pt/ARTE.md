# A arte

[English](../ART.md) · [Voltar ao README](README.md)

A arte de 1996 foi desenhada e pintada por gente e depois guardada em 640 × 480. A ideia era mostrar os mesmos desenhos nas telas de hoje sem virar outra coisa: onde tem olho tem de ter olho, e as mãos ficam com o mesmo número de dedos.

![O laboratório em 1996 e hoje](../img/lab.webp)

## Como um desenho é refeito

1. **Folhas.** Os desenhos de uma animação vão juntos para folhas de fundo liso, numa cor que aquela cena não usa.
2. **Ampliação.** Um ampliador gratuito, o [Kandinsky ImageSR 2.0](https://huggingface.co/kandinskylab/Kandinsky-ImageSR-2.0), aumenta cada folha quatro vezes num computador local, no nível mais fiel (criatividade 0).
3. **Assinatura.** O nosso código leva o resultado a 4,5 vezes o tamanho original e devolve o que o ampliador muda: as cores chapadas de 1996, o contorno preto limpo, a transparência de vidro e sombra. O que ficava parado entre dois quadros em 1996 continua parado.
4. **Correção.** Alguém tem de olhar. Onde o desenho ampliado está errado, os traços são refeitos como curvas em código, nos arquivos de `desenho/`. Essas correções foram desenhadas pelo Claude Opus 5.6 e julgadas ao lado do desenho de 1996.
5. **Montagem.** O personagem é montado como no jogo (corpo, olhos, boca) e comparado de novo, agora com a sala em volta.

Os cenários pintados fizeram um caminho parecido. Dos 55 revistos, 35 estavam bons e 20 foram corrigidos à mão. Em alguns, o ampliador tinha transformado tinta macia e desfocada em manchas de borda dura, e a maciez de 1996 voltou. Os letreiros da abertura e dos créditos não passaram pelo ampliador. Foram compostos de novo com fontes iguais, nas posições medidas em 1996.

## O que o ampliador é, e o que não é

Seria fácil dizer que nenhuma inteligência artificial tocou nos desenhos, e seria mentira. O ampliador é um modelo de IA. Mesmo no nível mais fiel ele adivinha, e nos nossos testes trocou letras e inventou rostos pequenos. Por isso o que ele entrega é o começo do trabalho, não o fim. Nenhum gerador de imagem recebeu o pedido de desenhar um personagem, e ninguém digitou uma descrição do Wesley em lugar nenhum.

Outros dois métodos foram testados e abandonados. Esta imagem mostra todos nas coisas mais difíceis do laboratório:

![1996 e três métodos](../img/four-attempts.webp)

*Em cima: 1996. A: curvas desenhadas por código a partir dos pontos, que confundiram a cara do urso e quebraram as letras. B: Real-ESRGAN, um ampliador feito para desenho animado, que perdeu a textura da tinta. C: Kandinsky ImageSR 2.0, o escolhido.*

## Rostos pequenos

O mais difícil foi o menor. Longe da câmera, o olho do Wesley são três ou quatro pontos. Ninguém lê um desenho ali, nem uma máquina. Mas os animadores de 1996 tinham desenhado as mesmas poses e bocas em tamanho maior, em outras salas, e esses desenhos viraram o modelo. Os pontos de 1996 dizem onde cada coisa está, e o desenho maior diz o que ela é.

![Bocas pequenas](../img/small-mouths.webp)

*1996, depois A, como saiu do ampliador, depois B, corrigido.*

A correção é encolhida de volta ao tamanho de 1996 e comparada com o original, para que a pose, o tamanho e a expressão continuem os mesmos. Às vezes o traço corrigido é mais claro do que qualquer coisa que os pontos originais mostrem. Nesses casos desenhamos a intenção, e isso é interpretação.

## Antes e depois

![Wesley no laboratório](../img/lab-wesley.webp)

![Wesley no quarto vermelho](../img/wesley-face.webp)

![A cozinha](../img/kitchen.webp)

![A lavanderia](../img/laundry.webp)

![Os dinossauros da lavanderia](../img/laundry-dinosaurs.webp)

![A sala de jogos](../img/game-room.webp)

![A sala de troféus](../img/trophy-room.webp)

Em cada par, a esquerda é o desenho de 1996, só aumentado, e a direita é o que o jogo mostra hoje. No jogo, um botão troca entre os dois.

## O que ainda não está certo

- **Os menores rostos são palpites.** São palpites cuidadosos, mas a informação não está nos pontos.
- **O cérebro no vidro.** As dobras do cérebro do Brian têm um ponto de largura em 1996 e mudam um pouco de quadro a quadro. O traço limpo deixa isso mais visível.
- **O cabinho do cérebro na piscina** ficou um pouco mais rosado que o original e muda de tom entre alguns quadros.
- **Marcas pequenas.** Aqui e ali, um pontinho solto de 1996 ficou mais escuro, ou uma nuvem bem macia tem pinceladas no lugar do grão.
- **Nem tudo foi visto no olho.** Todos os rostos do Wesley foram conferidos. Dos outros personagens, corpos e cenários, a última passada mediu 6.538 lugares e olhou os 768 piores.

Se você achar algo errado, abra uma issue com o nome da sala e, se der, uma captura de tela. Ajuda muito comparar antes com a arte de 1996, porque algumas esquisitices já estavam lá.
