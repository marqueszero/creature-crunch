// Conta ao roteiro o que aconteceu: vídeo parou ou acabou, som acabou, volume zerou, tempo venceu,
// o jogador ficou livre. Quem não tem a rotina do aviso, ou já saiu da memória, não é chamado.
import { carregada } from './estado.js'
import { midiaDaCena, rodar } from './ordens.js'
import { desligar } from './temporizadores.js'

const LIMITE = 128

/** Rotina da aventura enxerga sempre a cena da tela. */
function chamar(j, origem, nome, argumentos) {
  const dono = origem.aventura ? { cena: j.e.cena, ator: null, aventura: true } : origem
  if (!origem.aventura && !carregada(j.e, origem.cena)) return
  if (j.roteiro.rotina(dono, nome)) rodar(j, dono, nome, argumentos)
}

/** O jogador pode agir: basta o cursor à vista. O motor antigo exigia também que nada estivesse pendente. */
export function livre(j) {
  const { e } = j, m = midiaDaCena(e)
  if (!m.cursorVisivel || acabou(e)) return false
  return !j.gabarito || (!m.esperas.length && !m.avisos.length && !e.avisosSom.length)
}
export const acabou = e => e.pedidos.some(p => p.tipo === 'fim')

/** InputInform e IdleInform: a cena, ou então a aventura. */
export function atividade(j, nome) {
  if (acabou(j.e)) return
  const dono = [{ cena: j.e.cena, ator: null, aventura: false }, { cena: j.e.cena, ator: null, aventura: true }].find(d => j.roteiro.rotina(d, nome))
  if (dono) rodar(j, dono, nome)
}

/** Faz algo e avisa o roteiro se foi isso que devolveu o cursor ao jogador, depois de um clique ou de uma troca de cena. */
export function notandoLivre(j, faz) {
  const antes = livre(j), { cena } = j.e
  faz()
  const devolveu = j.gabarito ? !antes || cena !== j.e.cena : j.e.cursorDevido
  if (!devolveu || !livre(j)) return
  j.e.cursorDevido = false
  atividade(j, 'IdleInform')
}

/** Só se o aviso deste som é o próximo da fila; senão ele espera a vez dele no quadro. */
export function contarSom(j, canal) {
  if (j.e.avisosSom[0]?.canal !== canal) return
  const a = j.e.avisosSom.shift()
  chamar(j, a.origem, 'AudioDoneInform', { Audio: { som: a.som } })
}

export const contarFade = (j, origem) => chamar(j, origem, 'FadeDoneInform', { FadeType: 1 })

/** Vídeos primeiro, depois sons, até acabar ou a cena mudar. true se mudou. */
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
    if (!desligar(j.e, id)) continue // outro vencido do mesmo quadro o desligou
    chamar(j, dono, 'TimerExpiredInform', { TimerId: id })
    if (j.trocas !== trocas) return
  }
}
