// Notify the script when video pauses or ends, sound finishes, volume reaches zero, a timer expires or the
// player regains control. Skip missing handlers and unloaded scenes.
import { carregada } from './estado.js'
import { midiaDaCena, rodar } from './ordens.js'
import { desligar } from './temporizadores.js'

const LIMITE = 128

/** Adventure routines always see the scene on screen. */
function chamar(j, origem, nome, argumentos) {
  const dono = origem.aventura ? { cena: j.e.cena, ator: null, aventura: true } : origem
  if (!origem.aventura && !carregada(j.e, origem.cena)) return
  if (j.roteiro.rotina(dono, nome)) rodar(j, dono, nome, argumentos)
}

/** A visible cursor lets the player act. The reference engine also required empty queues. */
export function livre(j) {
  const { e } = j, m = midiaDaCena(e)
  if (!m.cursorVisivel || acabou(e)) return false
  return !j.gabarito || (!m.esperas.length && !m.avisos.length && !e.avisosSom.length)
}
export const acabou = e => e.pedidos.some(p => p.tipo === 'fim')

/** Send InputInform and IdleInform to the scene, falling back to the adventure. */
export function atividade(j, nome) {
  if (acabou(j.e)) return
  const dono = [{ cena: j.e.cena, ator: null, aventura: false }, { cena: j.e.cena, ator: null, aventura: true }].find(d => j.roteiro.rotina(d, nome))
  if (dono) rodar(j, dono, nome)
}

/** Run an action and notify the script if it restores the cursor after a click or scene change. */
export function notandoLivre(j, faz) {
  const antes = livre(j), { cena } = j.e
  faz()
  const devolveu = j.gabarito ? !antes || cena !== j.e.cena : j.e.cursorDevido
  if (!devolveu || !livre(j)) return
  j.e.cursorDevido = false
  atividade(j, 'IdleInform')
}

/** Dispatch this sound notification only at the head of the queue. Otherwise wait its turn in the frame. */
export function contarSom(j, canal) {
  if (j.e.avisosSom[0]?.canal !== canal) return
  const a = j.e.avisosSom.shift()
  chamar(j, a.origem, 'AudioDoneInform', { Audio: { som: a.som } })
}

export const contarFade = (j, origem) => chamar(j, origem, 'FadeDoneInform', { FadeType: 1 })

/** Process videos before sounds until done or the scene changes. Return true on a scene change. */
export function contarTudo(j) {
  const { trocas } = j
  for (let n = 0; ; n++) {
    if (n > LIMITE) throw new Error(`${j.e.cena}: avisos sem fim`)
    const m = midiaDaCena(j.e)
    if (m.avisos.length) {
      const a = m.avisos.shift()
      chamar(j, a.origem, a.tipo === 'pausa' ? 'VideoPauseInform' : 'VideoDoneInform', { Video: { video: a.video } })
    } else if (j.e.avisosSom.length) contarSom(j, j.e.avisosSom[0].canal)
    else return false
    if (j.trocas !== trocas) return true
  }
}

export function contarVencidos(j, vencidos) {
  const { trocas } = j
  for (const { id, dono } of vencidos) {
    if (!desligar(j.e, id)) continue // another timer expiring this frame disabled it
    chamar(j, dono, 'TimerExpiredInform', { TimerId: id })
    if (j.trocas !== trocas) return
  }
}
