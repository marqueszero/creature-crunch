// O relógio do jogo: 24 quadros por segundo contados em milissegundos inteiros (41, 42, 42), como o
// original, e em amostras de som. Som e temporizador são medidos em amostras e ms; vídeo, em quadros.
export const TAXA = 22050
export const passoMs = n => (n % 3 === 0 ? 41 : 42)
export const msDoQuadro = quadros => Math.floor(quadros / 3) * 125 + [0, 41, 83][quadros % 3]
export const amostrasDe = ms => Math.floor(ms * TAXA / 1000)
export const msDe = amostras => amostras * 1000 / TAXA
