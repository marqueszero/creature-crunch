// Alguns roteiros de 1996 devolvem o cursor antes de terminar. Clicar nessa hora podia deixar o jogo à espera de
// um laço que ninguém mais encerra, com o cursor escondido para sempre. Aqui a espera sem saída é reconhecida
// pela corrente de ordens, e depois de um prazo o motor encerra o laço que a prende ou, sem ordem presa,
// devolve o cursor. Temporizador de enfeite não conta como saída. Só vale para quem joga, não no gabarito.
import { fecharLaco } from './video.js'
import { midiaDaCena } from './ordens.js'

const PRAZO = 24 // um segundo; na partida inteira, com 38.947 quadros de cursor escondido, isso só dura 1 quadro

/** Cursor escondido e nada em cena que vá devolvê-lo. */
export function semSaida(j) {
  const { e } = j, m = midiaDaCena(e)
  if (m.cursorVisivel || m.avisos.length || e.avisosSom.length || e.som.fades.length) return false
  const devolvem = m.esperas.filter(o => o.faz === 'mostrarCursor' && o.sim)
  if (devolvem.length) return !contaAoRoteiro(e, m) && !devolvem.some(o => vai(e, m, o))
  return !m.videos.some(v => v.limite && !v.pausado)
    && !e.som.ondas.some(o => o.voltas && !e.som.fixas[o.fila])
    && !e.temporizadores.lista.some(t => t.dono.aventura || t.dono.cena === e.cena)
}

/** Algo que termina sozinho e avisa o roteiro: a rotina do aviso ainda pode devolver o cursor. A música (fila fixa) avisa sempre e não conta. */
const contaAoRoteiro = (e, m) => m.videos.some(v => v.informa && !v.pausado) || e.som.ondas.some(o => o.informa && o.voltas && !e.som.fixas[o.fila])
  || m.esperas.some(o => o.informa && !e.som.fixas[o.fila] && vai(e, m, o))

/** A ordem um dia é cumprida? Só se cada canal que ela espera acabar. `vistas` corta a espera em círculo. */
function vai(e, m, ordem, vistas = new Set()) {
  if (vistas.has(ordem)) return false
  vistas = new Set(vistas).add(ordem)
  return ordem.deps.every(fila => !(fila in e.fases) || acaba(e, m, fila, vistas))
}
function acaba(e, m, fila, vistas) {
  const socorre = m.esperas.filter(o => o.alvo === fila && vai(e, m, o, vistas))
  if (socorre.some(o => /^parar/.test(o.faz))) return true
  const solta = socorre.some(o => o.faz === 'seguirCanal'), fecha = socorre.some(o => /^fecharLaco/.test(o.faz))
  const noAr = [...m.videos, ...e.som.ondas].filter(v => v.fila === fila)
  const porVir = Object.values(e.midias).flatMap(x => x.esperas).filter(o => (o.faz === 'tocarVideo' || o.faz === 'tocarSom') && o.fila === fila)
  return [...noAr, ...porVir].length > 0 && noAr.every(v => (v.limite || v.voltas || fecha) && (!v.pausado || solta))
    && porVir.every(o => (o.voltas || fecha) && (!o.pausado || solta) && vai(e, m, o, vistas))
}

export function socorrer(j) {
  const { e } = j
  if (!semSaida(j)) { e.presoHa = 0; return }
  if (++e.presoHa < PRAZO) return
  e.presoHa = 0
  const m = midiaDaCena(e)
  for (const o of m.esperas) for (const dep of o.deps) {
    const v = m.videos.find(v => v.fila === dep)
    if (v) { v.pausado = false; fecharLaco(v); j.rastro?.('!', 'laço encerrado', v.canal, v.video.ator); return }
    if (e.som.ondas.some(s => s.fila === dep)) { o.deps = o.deps.filter(d => d !== dep); return }
  }
  m.cursorVisivel = true
}
