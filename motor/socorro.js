// Some 1996 scripts restore the cursor early. Clicking then can leave it hidden forever while the game waits
// for a loop nobody will end. Trace order dependencies to detect this state. After a timeout, end the
// blocking loop or restore the cursor if no order is stuck. Ignore cosmetic timers. Disable recovery for
// reference comparisons.
import { fecharLaco } from './video.js'
import { midiaDaCena } from './ordens.js'

const PRAZO = 24 // one second. Across 38,947 hidden-cursor frames in the full playthrough, this condition lasted just 1 frame.

/** The cursor is hidden and nothing in the scene can restore it. */
export function semSaida(j) {
  const { e } = j, m = midiaDaCena(e)
  if (m.cursorVisivel || m.avisos.length || e.avisosSom.length || e.som.fades.length) return false
  const devolvem = m.esperas.filter(o => o.faz === 'mostrarCursor' && o.sim)
  if (devolvem.length) return !contaAoRoteiro(e, m) && !devolvem.some(o => vai(e, m, o))
  return !m.videos.some(v => v.limite && !v.pausado)
    && !e.som.ondas.some(o => o.voltas && !e.som.fixas[o.fila])
    && !e.temporizadores.lista.some(t => t.dono.aventura || t.dono.cena === e.cena)
}

/**
 * A pending completion handler might restore the cursor. Ignore the fixed music queue, which
 * always sends notifications.
 */
const contaAoRoteiro = (e, m) => m.videos.some(v => v.informa && !v.pausado) || e.som.ondas.some(o => o.informa && o.voltas && !e.som.fixas[o.fila])
  || m.esperas.some(o => o.informa && !e.som.fixas[o.fila] && vai(e, m, o))

/** An order can run only if every channel it awaits can finish. `vistas` (visited) detects circular waits. */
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
