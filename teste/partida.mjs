// Refaz a partida de 150 entradas e compara com o motor antigo (gabarito), ação por ação: cena, ator,
// rotina, quadro, vídeos no ar com o quadro de cada um, sons e cursores. Para na primeira diferença.
//
//   node teste/partida.mjs              igual ao gabarito, com cada comando na ordem dele
//   node teste/partida.mjs --salva 60   salva e restaura num jogo novo depois da ação 60
//   node teste/partida.mjs --como-1996  o jogo como o jogador o tem, dos 152 cliques de partida-1996.json aos créditos
//
// O motor antigo se desvia de 1996 em alguns pontos (faixa curta que some antes da hora, por exemplo). Para comparar, o motor novo os
// repete com `gabarito: true`; sem isso, joga pelas regras do original.
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { parseArgs } from 'node:util'
import { criarJogo } from '../motor/jogo.js'
import { abrirPacote, GABARITO, json, PARTIDA_1996 } from './pacote.mjs'

const { values: op } = parseArgs({ options: {
  salva: { type: 'string', multiple: true, default: [] }, 'como-1996': { type: 'boolean' }, ate: { type: 'string', default: '150' }, semente: { type: 'string', default: '1' },
} })
const ESPERA = 14400
const pacote = abrirPacote(), acoes = json(GABARITO, 'entradas.json').actions.slice(0, +op.ate)
const retratos = json(GABARITO, 'retratos.json')

// ---------- rastro: cada rotina e comando executado ----------
const esperado = readFileSync(join(GABARITO, 'rastro.txt'), 'utf8').split('\n')
const nosso = []
let lido = 0, tique = 0, jogo
/** Próxima linha do gabarito que o motor também escreve: R rotina, C comando, W fim de som. */
function proxima() {
  while (lido < esperado.length) {
    const l = esperado[lido++]
    if (l.startsWith('T ')) tique = +l.slice(2)
    else if (/^[RCW] /.test(l)) return l
  }
}
function rastro(tipo, ...x) {
  let l
  if (tipo === 'R') l = `R ${x[0].aventura ? '<adventure>' : x[0].cena}/${x[0].ator ?? '-'}/${x[1]}`
  else if (tipo === 'C') l = `C ${x[0]} ${x[1]} ${x[2] === undefined ? '-' : x[2] ? 'sim' : 'nao'}`
  else if (tipo === 'W') l = `W ${x[0]} ${x[1]}`
  else return
  const quadros = jogo.estado().quadros, deles = proxima()
  if (l === deles && quadros === tique) return void (nosso.push(`T ${quadros} ${l}`), nosso.length > 400 && nosso.splice(0, 200))
  diferenca(`quadro ${quadros}: o motor fez «${l}», o gabarito «${deles}» no quadro ${tique}`)
}
function diferenca(texto) {
  console.error(`\nDIFERENÇA na ação ${acao}, cena ${jogo.quadro().cena}: ${texto}`)
  console.error(`até aqui, iguais:\n  ${nosso.slice(-14).join('\n  ')}\ngabarito daqui em diante (linha ${lido}):\n  ${esperado.slice(Math.max(0, lido - 1), lido + 9).join('\n  ')}`)
  process.exit(1)
}

// ---------- retrato: o que está em cena ----------
const retrato = e => {
  const m = e.midias[e.cena]
  return {
    tick: e.quadros, cena: e.cena, sorteio: e.sorteio, volume: e.som.volume, temporizadores: e.temporizadores.lista.length,
    cursor: m.cursorVisivel, cursorCena: m.cursor, cursores: Object.fromEntries(Object.entries(m.cursores).sort()),
    carregadas: Object.keys(e.variaveis.cenas).sort(),
    videos: [...m.videos].map(v => `${v.canal} ${v.video.ator}#${v.video.secao} q${v.quadro}${v.pausado ? ' parado' : ''} z${v.camada} volta ${v.ciclos}`).sort(),
    vozes: e.som.ondas.map(o => `${o.canal} ${o.som.arquivo}#${o.som.clipe} ${o.inicio + o.dura * o.feitas}–${o.fim} voltas ${o.voltas}`).sort(),
  }
}
const retratoDeles = g => ({
  tick: g.tick, cena: g.cena, sorteio: g.sorteio, volume: g.volume, temporizadores: g.temporizadores,
  cursor: g.cursor, cursorCena: g.cursorCena, cursores: Object.fromEntries(Object.entries(g.cursores).sort()), carregadas: [...g.carregadas].sort(),
  videos: g.videos.filter(v => !v.fim).map(v => `${v.canal} ${v.ator}#${v.secao} q${v.quadro}${v.pausado ? ' parado' : ''} z${v.z} volta ${v.ciclos}`).sort(),
  vozes: g.vozes.map(v => `${v.canal} ${v.arquivo.split('/').at(-1).replace('.AUDIO.AUTHOR', '')}#${v.clipe} ${v.inicio}–${v.fim} voltas ${v.voltas}`).sort(),
})
function confere(g, quando) {
  const a = retrato(jogo.estado()), b = retratoDeles(g)
  for (const campo of Object.keys(b)) {
    const x = JSON.stringify(a[campo], null, 1), y = JSON.stringify(b[campo], null, 1)
    if (x !== y) diferenca(`${quando}, ${campo}\n  motor:    ${x}\n  gabarito: ${y}`)
  }
}

// ---------- partida ----------
let acao = 0
const novo = () => criarJogo({ ...pacote, semente: +op.semente, rastro, gabarito: true })
function atender() {
  for (let p; (p = jogo.pedido()) && p.tipo !== 'fim';) jogo.responder(p.tipo === 'salvar' ? true : p.botoes === 'ok' ? 'ok' : 'sim')
}
function espera(ate) {
  const comeco = jogo.estado().quadros
  while (!ate() && !jogo.fim()) {
    if (jogo.estado().quadros - comeco > ESPERA) diferenca(`o jogo não devolveu o cursor em ${ESPERA} quadros`)
    jogo.avancar(); atender()
  }
}

const chamou = (r, cena) => `${r.dono === 'aventura' ? '<adventure>' : cena}/${r.dono === 'ator' ? r.ator : '-'}/${r.rotina}`

const relogio = performance.now()
if (op['como-1996']) {
  const { semente, fim, cliques } = json(import.meta.dirname, PARTIDA_1996)
  const erra = texto => { console.error(`clique ${acao}, cena ${jogo.quadro().cena}, quadro ${jogo.estado().quadros}: ${texto}`); process.exit(1) }
  jogo = criarJogo({ ...pacote, semente })
  jogo.iniciar(); atender()
  const vai = quadro => { while (jogo.estado().quadros < quadro && !jogo.fim()) { jogo.avancar(); atender() } }
  for (const c of cliques) {
    acao++
    vai(c.quadro)
    const cena = jogo.quadro().cena, fez = chamou(jogo.ponteiro(c), cena)
    if (fez !== c.quem) erra(`chamou ${fez}, devia chamar ${c.quem}`)
    atender()
    if (op.salva.includes(String(acao))) { const save = JSON.stringify(jogo.salvar()); jogo = criarJogo(pacote); jogo.restaurar(save) }
  }
  vai(fim + 1)
  if (!jogo.fim() || jogo.estado().quadros !== fim) erra(`devia acabar no quadro ${fim}`)
  console.log(`1996: ${acao} cliques, ${fim} quadros, cena ${jogo.quadro().cena}, fim de jogo, ${((performance.now() - relogio) / 1000).toFixed(1)} s`)
  process.exit()
}
jogo = novo()
jogo.iniciar(); atender()
espera(jogo.livre)
confere(retratos[0], 'depois da abertura')

for (const a of acoes) {
  acao++
  const quer = a.expect, quem = `${quer.dispatched.scenario}/${quer.dispatched.actor ?? '-'}/${quer.dispatched.handler}`
  if (jogo.estado().cena !== quer.scene) diferenca(`a cena é ${jogo.estado().cena}, devia ser ${quer.scene}`)
  espera(jogo.livre)
  const botao = a.button === 'right' ? 'direito' : 'esquerdo'
  const r = jogo.ponteiro({ ...a.point, botao })
  const fez = chamou(r, quer.scene)
  if (r.ator !== (quer.hitActor ?? null)) diferenca(`o clique em ${a.point.x},${a.point.y} pegou ${r.ator}, devia pegar ${quer.hitActor}`)
  if (fez !== quem) diferenca(`o clique chamou ${fez}, devia chamar ${quem}`)
  atender()
  confere(retratos[acao * 2 - 1], 'logo depois do clique')
  if (acao === 70) { jogo.avancar(); atender() } // o gabarito também anda um quadro aqui
  espera(jogo.livre)
  confere(retratos[acao * 2], 'com o jogador livre de novo')
  if (op.salva.includes(String(acao))) {
    const save = JSON.stringify(jogo.salvar())
    jogo = novo()
    jogo.restaurar(JSON.parse(save))
    if (op.salva.length < 5) console.log(`  salvou e restaurou depois da ação ${acao}: ${(save.length / 1024).toFixed(0)} KB`)
  }
}
if (acoes.length === 150 && proxima()) diferenca('o gabarito continuou')
const e = jogo.estado()
console.log(`${acao} ações iguais, ${e.quadros} quadros, cena ${e.cena}${jogo.fim() ? ', fim de jogo' : ''}, ${((performance.now() - relogio) / 1000).toFixed(1)} s`)
