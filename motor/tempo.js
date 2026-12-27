// Track 24 fps in whole milliseconds (41, 42, 42) as in 1996 and in audio samples. Measure sound in samples,
// timers in milliseconds and video in frames.
export const TAXA = 22050
export const passoMs = n => (n % 3 === 0 ? 41 : 42)
export const msDoQuadro = quadros => Math.floor(quadros / 3) * 125 + [0, 41, 83][quadros % 3]
export const amostrasDe = ms => Math.floor(ms * TAXA / 1000)
export const msDe = amostras => amostras * 1000 / TAXA
