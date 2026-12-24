// Clique, tecla e cursor. Regras lidas no PIXRUN.EXE de 1996:
// - o clique vale com o cursor à vista, menos quando ele é o vazado (0), que quer dizer «nada aqui»;
// - antes, PreClicked pergunta ao ator, à cena e à aventura; cada um fica com o clique (0), proíbe (1) ou
//   deixa seguir (2). Depois o clique vai ao primeiro que tem a rotina, e o cursor some até ela o devolver.
import { atividade, livre } from './avisos.js'
import { copia } from './estado.js'
import { executar, saidaNova } from './interprete.js'
import { aplicar, midiaDaCena } from './ordens.js'
import { atorEm } from './video.js'

const FICA_COM_ELE = 0, PROIBE = 1
const VAZADO = 0, SETA = 1 // a cena nasce com o vazado; o ator, com a seta
const recusado = { aceito: false, ator: null, rotina: null }
const noPalco = (x, y) => x >= 0 && x < 640 && y >= 0 && y < 480

/** Com cursor próprio, a cena só cede ao do ator se o PreClicked dele disser que o clique é dele. */
function cursorSobre(j, ator, x, y) {
  const m = midiaDaCena(j.e), { cena } = j.e
  if (!ator) return m.cursor
  const doAtor = m.cursores[ator] ?? SETA, dono = { cena, ator, aventura: false }
  if (m.cursor === VAZADO) return doAtor
  if (!j.roteiro.rotina(dono, 'PreClicked')) return m.cursor
  const ensaio = { ...j, e: copia(j.e), rastro: null } // só perguntar não pode mudar o jogo
  return executar(ensaio, dono, 'PreClicked', { ClickPt: { ponto: [x, y] } }) === FICA_COM_ELE ? doAtor : m.cursor
}

export function ponteiro(j, { x, y, botao }) {
  const { e } = j
  if (!livre(j) || !noPalco(x, y)) return recusado
  const ator = atorEm(j, midiaDaCena(e), e.cena, x, y)
  if (!j.gabarito && cursorSobre(j, ator, x, y) === VAZADO) return recusado
  atividade(j, 'InputInform')

  const direito = botao === 'direito', nome = direito ? 'RightClicked' : 'Clicked'
  const argumentos = { [direito ? 'RightClickPt' : 'ClickPt']: { ponto: [x, y] } }
  let donos = [...(ator ? [{ cena: e.cena, ator, aventura: false }] : []), { cena: e.cena, ator: null, aventura: false }, { cena: e.cena, ator: null, aventura: true }]
  const saida = saidaNova()
  for (const dono of donos) {
    if (!j.roteiro.rotina(dono, 'Pre' + nome)) continue
    const resposta = executar(j, dono, 'Pre' + nome, argumentos, saida)
    if (resposta === FICA_COM_ELE) donos = [dono]
    else if (resposta === PROIBE) donos = []
    else continue
    break
  }
  const quem = donos.find(d => j.roteiro.rotina(d, nome))
  if (quem) executar(j, quem, nome, argumentos, saida)
  if (j.gabarito ? saida.fecha : quem) midiaDaCena(e).cursorVisivel = false
  j.e.cursorDevido = true
  aplicar(j, saida.ordens)
  if (livre(j)) {
    j.e.cursorDevido = false
    atividade(j, 'IdleInform')
  }
  return { aceito: true, ator, rotina: quem ? nome : null, dono: quem ? (quem.aventura ? 'aventura' : quem.ator ? 'ator' : 'cena') : null }
}

/** A tecla vale mesmo com o cursor escondido. */
export function tecla(j, codigo) {
  const dono = [false, true].map(aventura => ({ cena: j.e.cena, ator: null, aventura })).find(d => j.roteiro.rotina(d, 'KeyInputInform'))
  if (!dono) return
  const saida = saidaNova()
  executar(j, dono, 'KeyInputInform', { Key: codigo }, saida)
  aplicar(j, saida.ordens)
}

/** O cursor que vale no ponto, ou null com ele escondido. */
export function cursorEm(j, { x, y }) {
  const m = midiaDaCena(j.e)
  return m.cursorVisivel ? cursorSobre(j, noPalco(x, y) ? atorEm(j, m, j.e.cena, x, y) : null, x, y) : null
}
