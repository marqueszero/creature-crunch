// A cópia que anda na frente (web/previsao.js) acerta? Refaz a partida até os créditos e compara cada quadro previsto com o que aconteceu.
// Conta também os quadros com desenho que ninguém pediu antes, os segundos entre saber de uma cena e entrar nela, e o tempo gasto.
// Uso: node teste/previsao.mjs [quadros à frente 12]
import { criarJogo } from '../motor/jogo.js'
import { criarPrevisao } from '../web/previsao.js'
import { abrirPacote, json, PARTIDA_1996 } from './pacote.mjs'
const pacote = abrirPacote(), { semente, fim, cliques } = json(import.meta.dirname, PARTIDA_1996), perto = +(process.argv[2] ?? 12)
const novo = () => criarJogo({ ...pacote, semente }), jogo = novo(), previsao = criarPrevisao(novo)
const atender = () => { for (let p; (p = jogo.pedido()) && p.tipo !== 'fim';) { jogo.responder(p.tipo === 'salvar' ? true : p.botoes === 'ok' ? 'ok' : 'sim'); previsao.mudou() } }
jogo.iniciar()
let previsto = new Map(), errados = 0, conferidos = 0, novas = 0, trocas = 0, quando = new Map(), antes = '', cena = null, gasto = 0, pior = 0, gastos = []
const avisos = [], sabia = new Map()
for (let i = 0; jogo.estado().quadros < fim;) {
  const q = jogo.estado().quadros
  for (; cliques[i]?.quadro === q; i++) { jogo.ponteiro(cliques[i]); atender(); previsao.mudou(); previsto = new Map() }
  jogo.avancar(); atender()
  const { quadros } = jogo.estado(), real = jogo.quadro(), chave = JSON.stringify([real.cena, real.camadas])
  if (previsto.has(quadros)) { conferidos++; if (previsto.get(quadros) !== chave) errados++ }
  if (cena !== real.cena) { if (cena) avisos.push([cena, real.cena, (quadros - (sabia.get(real.cena) ?? quadros)) / 24]); cena = real.cena; quando = new Map() }
  const c = real.camadas.map(x => x.join('/'))
  if (chave !== antes) { antes = chave; trocas++; if (c.some(k => !quando.has(k))) novas++ }
  for (const k of c) quando.set(k, 1)
  const t = performance.now(), frente = previsao.olhar(jogo, perto), dt = performance.now() - t
  gasto += dt; gastos.push(dt); pior = Math.max(pior, dt)
  for (const f of frente) { previsto.set(f.quadro, f.chave); for (const [a, d] of f.camadas) quando.set(`${a}/${d}`, 1) }
  previsto.delete(quadros)
  const vem = new Set(previsao.cenas()); for (const n of vem) if (!sabia.has(n)) sabia.set(n, quadros)
  for (const n of sabia.keys()) if (!vem.has(n) && n !== real.cena) sabia.delete(n)
}
gastos.sort((a, b) => a - b)
if (errados) process.exitCode = 1
console.log(`${conferidos} quadros conferidos, ${errados} diferentes do previsto; ${novas} de ${trocas} quadros com desenho que ninguém pediu antes; ${(gasto / gastos.length).toFixed(2)} ms por quadro, p99 ${gastos[Math.floor(gastos.length * .99)].toFixed(1)}, pior ${pior.toFixed(1)} ms`)
console.log('menos aviso antes de entrar:', avisos.sort((a, b) => a[2] - b[2]).slice(0, 8).map(([a, b, s]) => `${a} → ${b} ${s.toFixed(1)} s`).join(', '))
