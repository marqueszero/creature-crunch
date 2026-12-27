// Find a path to the credits under the 1996 rules and save it in teste/partida-1996.json
// for partida.mjs to replay.
// Follow all 150 reference actions. If a click fails, wait, find another point with the same effect or clear
// an obstacle first (such as clothes hiding a passage).
//   node teste/caminho.mjs [--semente 1]
import { writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { parseArgs } from 'node:util'
import { criarJogo } from '../motor/jogo.js'
import { abrirPacote, GABARITO, json, PARTIDA_1996 } from './pacote.mjs'

const PRAZO = 14400
let pacote

const chamou = (r, cena) => `${r.dono === 'aventura' ? '<adventure>' : cena}/${r.dono === 'ator' ? r.ator : '-'}/${r.rotina}`
function atender(j) {
  for (let p; (p = j.pedido()) && p.tipo !== 'fim';) j.responder(p.tipo === 'salvar' ? true : p.botoes === 'ok' ? 'ok' : 'sim')
}
const anda = j => { j.avancar(); atender(j) }
const quieto = j => { const e = j.estado(), m = e.midias[e.cena]; return j.livre() && !m.esperas.length && !m.avisos.length && !e.avisosSom.length }
/** Wait until events settle. If something runs forever, wait only for the cursor. */
function assentar(j) {
  for (let n = 0; n < PRAZO && !quieto(j) && !j.fim(); n++) { if (n > 900 && j.livre()) return true; anda(j) }
  return j.livre() || j.fim()
}
const copia = j => { const c = criarJogo(pacote); c.restaurar(j.salvar()); return c }

/** Find one accepted click point per actor or background under the original rules. */
function alvos(j) {
  const vistos = new Map()
  for (let y = 4; y < 480; y += 8) for (let x = 4; x < 640; x += 8) {
    const ator = j.toca({ x, y })
    if (!vistos.has(ator)) vistos.set(ator, j.mover({ x, y }) ? { x, y } : null)
  }
  return [...vistos.values()].filter(Boolean)
}
const efeito = (j, p, botao) => { const cena = j.quadro().cena; return chamou(copia(j).ponteiro({ ...p, botao }), cena) }
function direto(j, a, botao, quem) {
  if (j.mover(a.point) && efeito(j, a.point, botao) === quem) return a.point
  return alvos(j).find(p => efeito(j, p, botao) === quem)
}

/** Find a sequence ending in the requested action with up to `fundo` (depth) setup clicks. */
function procurar(j, a, botao, quem, fundo) {
  const p = direto(j, a, botao, quem)
  if (p) return [{ ...p, botao, quem }]
  if (!fundo) return null
  const cena = j.quadro().cena, ramos = []
  for (const q of alvos(j)) {
    const c = copia(j), r = c.ponteiro({ ...q, botao: 'esquerdo' })
    if (!r.rotina) continue
    const passo = { ...q, botao: 'esquerdo', quem: chamou(r, cena) }
    atender(c)
    if (!assentar(c) || c.quadro().cena !== cena) continue
    const fim = direto(c, a, botao, quem)
    if (fim) return [passo, { ...fim, botao, quem }]
    ramos.push([passo, c])
  }
  if (fundo > 1) for (const [passo, c] of ramos) { const resto = procurar(c, a, botao, quem, fundo - 1); if (resto) return [passo, ...resto] }
  return null
}

/**
 * Follow reference actions from `desde` (start) to the credits. Call `depoisDe(i, jogo, passo)` twice per
 * action, just after the click and once settled. Return { cliques, jogo, fim, acao, cena, motivo } (clicks,
 * game, end, action, scene, reason).
 */
export function seguir({ pacote: p, acoes, semente = 1, jogo, desde = 0, depoisDe, conta }) {
  pacote = p
  const cliques = []
  if (!jogo) { jogo = criarJogo({ ...pacote, semente }); jogo.iniciar(); atender(jogo) }
  const volta = (acao, motivo) => ({ cliques, jogo, acao, motivo, cena: jogo.quadro().cena, fim: jogo.fim() })
  for (let i = desde; i < acoes.length; i++) {
    const a = acoes[i], d = a.expect.dispatched, quem = `${d.scenario}/${d.actor ?? '-'}/${d.handler}`, botao = a.button === 'right' ? 'direito' : 'esquerdo'
    assentar(jogo)
    if (i > desde) depoisDe?.(i - 1, jogo, 'assentado')
    const cena = jogo.quadro().cena
    const passos = cena === a.expect.scene ? procurar(jogo, a, botao, quem, 2) : null
    if (!passos) return volta(i + 1, `não achei como fazer ${quem}`)
    if (passos.length > 1) conta?.(`ação ${i + 1}, antes de ${quem}: ${passos.slice(0, -1).map(p => p.quem).join(', ')}`)
    for (const p of passos) {
      assentar(jogo)
      cliques.push({ quadro: jogo.estado().quadros, x: p.x, y: p.y, botao: p.botao, quem: p.quem })
      jogo.ponteiro(p); atender(jogo)
    }
    if (depoisDe) { for (let n = 0; n < 30 && !jogo.fim(); n++) anda(jogo); depoisDe(i, jogo, 'no meio') }
  }
  while (!jogo.fim() && jogo.estado().quadros < 2e5) anda(jogo)
  return volta(acoes.length, 'não acabou')
}

if (process.argv[1] === import.meta.filename) {
  const semente = +parseArgs({ options: { semente: { type: 'string', default: '1' } } }).values.semente
  const r = seguir({ pacote: abrirPacote(), acoes: json(GABARITO, 'entradas.json').actions, semente, conta: console.log })
  console.log(`${r.cliques.length} cliques, cena ${r.cena}, quadro ${r.jogo.estado().quadros}${r.fim ? ', fim de jogo' : `, parou na ação ${r.acao}: ${r.motivo}`}`)
  if (r.fim) writeFileSync(join(import.meta.dirname, PARTIDA_1996),
    `{ "semente": ${semente}, "fim": ${r.jogo.estado().quadros}, "cliques": [\n${r.cliques.map(c => JSON.stringify(c)).join(',\n')}\n] }\n`)
}
