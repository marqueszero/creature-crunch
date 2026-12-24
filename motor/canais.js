// Canais de vídeo e de som. O roteiro guarda e compara números pequenos, reaproveitados, como no original;
// por dentro cada fila tem um id que nunca se repete, para uma espera nunca pegar o ocupante seguinte.
// Um valor de canal no roteiro é { canal: id, meio, numero } ou um inteiro solto (-1 = nenhum).

/** Id da fila viva a que o valor se refere, ou null. */
export function resolver(e, valor, meio) {
  if (typeof valor === 'number') return valor < 0 ? null : e.canais[meio][valor] ?? null
  if (!valor?.canal) throw new Error(`${JSON.stringify(valor)} não é canal`)
  if (valor.meio !== meio) return e.canais[meio][valor.numero] ?? null
  return e.canais[meio].includes(valor.canal) ? valor.canal : null
}

/** Um id novo. Sem `fila`, abre fila própria no menor número livre. */
export function ocupar(e, meio, fila = null) {
  const canal = ++e.proximoCanal, tabela = e.canais[meio]
  if (fila !== null) return { canal, fila, valor: { canal: fila, meio, numero: tabela.indexOf(fila) } }
  let numero = 0
  while (tabela[numero] != null) numero++
  tabela[numero] = canal
  e.fases[canal] = 'espera'
  return { canal, fila: canal, valor: { canal, meio, numero } }
}

export function liberar(e, meio, canal) {
  const i = e.canais[meio].indexOf(canal)
  if (i >= 0) e.canais[meio][i] = null
}

/** Devolve os números das filas que acabaram. */
export function recolher(e) {
  for (const meio of ['video', 'som']) e.canais[meio].forEach((id, i, t) => { if (id !== null && !(id in e.fases)) t[i] = null })
}
