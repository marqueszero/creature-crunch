// Click, key and cursor rules from the 1996 PIXRUN.EXE.
// Accept clicks with a visible cursor except the hollow cursor (0), which marks an empty target.
// PreClicked asks the actor, scene and adventure in order. Each can claim (0), block (1) or pass (2) the
// click. Then dispatch to the first matching handler and hide the cursor until the handler restores it.
import { atividade, livre } from './avisos.js'
import { copia } from './estado.js'
import { executar, saidaNova } from './interprete.js'
import { aplicar, midiaDaCena } from './ordens.js'
import { atorEm } from './video.js'

const FICA_COM_ELE = 0, PROIBE = 1
const VAZADO = 0, SETA = 1 // scenes default to the hollow cursor and actors to the arrow
const recusado = { aceito: false, ator: null, rotina: null }
const noPalco = (x, y) => x >= 0 && x < 640 && y >= 0 && y < 480

/** Override the scene's own cursor only when the actor's PreClicked claims the click. */
function cursorSobre(j, ator, x, y) {
  const m = midiaDaCena(j.e), { cena } = j.e
  if (!ator) return m.cursor
  const doAtor = m.cursores[ator] ?? SETA, dono = { cena, ator, aventura: false }
  if (m.cursor === VAZADO) return doAtor
  if (!j.roteiro.rotina(dono, 'PreClicked')) return m.cursor
  const ensaio = { ...j, e: copia(j.e), rastro: null } // a cursor query must leave the game unchanged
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

/** Accept keys even with the cursor hidden. */
export function tecla(j, codigo) {
  const dono = [false, true].map(aventura => ({ cena: j.e.cena, ator: null, aventura })).find(d => j.roteiro.rotina(d, 'KeyInputInform'))
  if (!dono) return
  const saida = saidaNova()
  executar(j, dono, 'KeyInputInform', { Key: codigo }, saida)
  aplicar(j, saida.ordens)
}

/** Return the cursor at this point or null if hidden. */
export function cursorEm(j, { x, y }) {
  const m = midiaDaCena(j.e)
  return m.cursorVisivel ? cursorSobre(j, noPalco(x, y) ? atorEm(j, m, j.e.cena, x, y) : null, x, y) : null
}
