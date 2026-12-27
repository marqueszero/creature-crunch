// Test keyboard prompts for skipping the intro, quitting with or without saving, canceling
// exit and saving with Ctrl+S.
import assert from 'node:assert/strict'
import { criarJogo } from '../motor/jogo.js'
import { abrirPacote, json, PARTIDA_1996 } from './pacote.mjs'

const pacote = abrirPacote(), ESC = 27, CTRL_S = 19
const novo = () => criarJogo({ ...pacote, semente: 7 })
const anda = (j, ate, max = 20000) => { for (let n = 0; !ate(); n++) { assert(n < max, `parado em ${j.quadro().cena}`); assert.equal(j.pedido(), null); j.avancar() } }
const estado = j => JSON.stringify(j.salvar())

// Esc during the intro prompts the player. No continues and Yes skips to the lab.
const j = novo()
j.iniciar()
for (let i = 0; i < 100; i++) j.avancar()
const antes = estado(j)
j.tecla(ESC)
assert.deepEqual(j.pedido(), { tipo: 'mensagem', texto: 'Exit Intro at the end of this scene', botoes: 'simnao' })
assert.equal(estado(j), antes, 'a pergunta não pode mudar o jogo')
const quadros = j.estado().quadros
j.avancar()
assert.equal(j.estado().quadros, quadros, 'com pergunta aberta o tempo não anda')
j.responder('nao')
assert.equal(j.pedido(), null)
j.avancar()
j.tecla(ESC); j.responder('sim')
anda(j, () => j.livre())
assert.equal(j.quadro().cena, 'Lab')
console.log(`abertura pulada: laboratório no quadro ${j.estado().quadros} (inteira, 4843)`)

// Ctrl+S
j.tecla(CTRL_S)
assert.deepEqual(j.pedido(), { tipo: 'salvar' })
j.responder(true)
assert.equal(j.pedido(), null)

// press Esc, confirm exit and answer the save prompt. Save the state before Esc.
const jogando = estado(j)
const sair = () => { const c = novo(); c.restaurar(jogando); c.tecla(ESC); assert.match(c.pedido().texto, /^Are you sure you want to exit/); return c }
let c = sair()
c.responder('nao')
assert.equal(c.pedido(), null); assert.equal(estado(c), jogando)
c = sair(); c.responder('sim')
assert.deepEqual(c.pedido(), { tipo: 'mensagem', texto: 'Do you wish to save this game?', botoes: 'simnao' })
c.responder('sim')
assert.deepEqual(c.pedido(), { tipo: 'salvar' })
assert.equal(estado(c), jogando)
c.responder(true)
assert.deepEqual(c.pedido(), { tipo: 'fim' })
c = sair(); c.responder('sim'); c.responder('nao')
assert.deepEqual(c.pedido(), { tipo: 'fim' })
c = sair(); c.responder('sim'); c.responder('sim'); c.responder(false) // canceled save
assert.equal(c.pedido(), null); assert.equal(estado(c), jogando)
const volta = novo(); volta.restaurar(JSON.parse(jogando)); volta.avancar()
assert.equal(volta.quadro().cena, 'Lab')

// identical seeds must reproduce the same game. Check image and sound references against actual media.
const { cliques, fim, semente } = json(import.meta.dirname, PARTIDA_1996)
const k = criarJogo({ ...pacote, semente })
k.iniciar()
let i = 0, camadas = 0, vozes = 0
const som = new Set(Object.values(pacote.midia.cenas).concat(pacote.midia.global).flatMap(m => Object.values(m.sons).flat().map(s => s.arquivo)))
while (!k.fim()) {
  while (cliques[i]?.quadro === k.estado().quadros) k.ponteiro(cliques[i++])
  if (k.pedido()?.tipo === 'mensagem') k.responder('ok')
  k.avancar()
  const q = k.quadro()
  for (const [cena, d] of q.camadas) { camadas++; assert(pacote.midia.cenas[cena].desenhos[d], `desenho ${d} de ${cena}`) }
  for (const v of k.vozes()) { vozes++; assert(som.has(v.arquivo)); assert(v.inicioMs >= 0 && v.volume >= 0 && v.volume <= 1 && Number.isInteger(v.voltas) && v.voltas >= 0) }
}
assert.equal(k.estado().quadros, fim)
console.log(`teclas, saída e save certos; ${camadas} camadas e ${vozes} vozes conferidas com a mídia`)
