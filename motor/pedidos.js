// Conversa com quem joga. Uma pergunta no meio de uma rotina desfaz a tecla que a causou; com a resposta,
// a tecla é refeita desde o começo. Assim o estado salvo nunca tem uma rotina pela metade.

export class Pergunta { constructor(texto) { this.texto = texto } }

/** true = sim. Só há pergunta em resposta a uma tecla. */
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
