// A prompt during a routine rolls back the key that triggered it. Replay the key from the start with the
// answer so saves never contain a half-executed routine.

export class Pergunta { constructor(texto) { this.texto = texto } }

/** True means yes. Only key actions can prompt the player. */
export function perguntar(j, texto) {
  if (!j.respostas) throw new Error(`pergunta fora de uma tecla: «${texto}»`)
  if (j.respostas.length) return j.respostas.shift() === 'sim'
  throw new Pergunta(texto)
}

export const perguntaDeSaida = () => ({ tipo: 'mensagem', texto: 'Do you wish to save this game?', botoes: 'simnao', saida: true })

export function pedidoAberto(e) {
  if (e.pergunta) return { tipo: 'mensagem', texto: e.pergunta.texto, botoes: 'simnao' }
  const p = e.pedidos[0]
  if (!p) return null
  return p.tipo === 'mensagem' ? { tipo: p.tipo, texto: p.texto, botoes: p.botoes } : { tipo: p.tipo }
}
