// Scripts store and compare small, reusable video and audio channel numbers as in 1996. Give each queue a
// unique internal ID so a wait cannot attach to the next user of that number.
// A channel value is { canal: id, meio, numero } (queue ID, medium, number) or an integer (−1 for none).

/** Resolve a channel value to a live queue ID or null. */
export function resolver(e, valor, meio) {
  if (typeof valor === 'number') return valor < 0 ? null : e.canais[meio][valor] ?? null
  if (!valor?.canal) throw new Error(`${JSON.stringify(valor)} não é canal`)
  if (valor.meio !== meio) return e.canais[meio][valor.numero] ?? null
  return e.canais[meio].includes(valor.canal) ? valor.canal : null
}

/** Allocate a fresh ID. Without `fila` (queue), start a queue at the lowest free number. */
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

/** Release channel numbers for completed queues. */
export function recolher(e) {
  for (const meio of ['video', 'som']) e.canais[meio].forEach((id, i, t) => { if (id !== null && !(id in e.fases)) t[i] = null })
}
