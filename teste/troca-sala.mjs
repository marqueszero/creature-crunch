// Trocar de sala como quem joga: do clique da porta à sala nova desenhada e com som, em rede de casa boa e ruim, com o cache vazio e cheio.
// «Esperou» é o que passou além da animação: o jogo parado, com a imagem congelada e o som mudo, mais o atraso da primeira imagem.
// A rede só fica lenta do clique em diante; montar o caso vai sem limite.
// Uso: node teste/troca-sala.mjs [--salas "Hall Closet,Hall 3"] [--cache vazio,cheio] [--motor webkit|chromium] [--arte p|g|1996] [--redes 200,30] [--pasta .]
//   --pasta: de onde vêm web/ e motor/ (uma versão antiga, para comparar)
import { parseArgs } from 'node:util'
import { criarJogo } from '../motor/jogo.js'
import { playwright } from './playwright.mjs'
import { abrirPacote, json, PARTIDA_1996 } from './pacote.mjs'
import { servirRede } from './rede.mjs'

export const REDES = { 200: { mbit: 200, ms: 4 }, 30: { mbit: 30, ms: 15 } }
const { semente, fim, cliques } = json(import.meta.dirname, PARTIDA_1996)

/** Para cada sala, a primeira vez que a partida entra nela depois de um clique: o save no quadro desse clique e os cliques dali. */
export function entradas(salas) {
  const jogo = criarJogo({ ...abrirPacote(), semente }), saida = new Map()
  const atender = () => { for (let p; (p = jogo.pedido()) && p.tipo !== 'fim';) jogo.responder(p.tipo === 'salvar' ? true : p.botoes === 'ok' ? 'ok' : 'sim') }
  jogo.iniciar()
  let cena = jogo.cenas().atual, sv = null, de = 0, entrou = 0
  const marcar = q => { sv = JSON.stringify(jogo.salvar()); de = q }
  marcar(0)
  for (let i = 0; jogo.estado().quadros < fim;) {
    const q = jogo.estado().quadros
    if (cliques[i]?.quadro === q || (q - de > 480 && q % 24 === 0)) marcar(q) // sem clique por perto (abertura), 20 s antes bastam
    for (; cliques[i]?.quadro === q; i++) { jogo.ponteiro(cliques[i]); atender() }
    jogo.avancar(); atender()
    const { atual } = jogo.cenas()
    if (atual === cena) continue
    if (salas.includes(atual) && !saida.has(atual)) saida.set(atual, { de: cena, para: atual, quadro: de, chega: q, sv, cliques: cliques.filter(c => c.quadro >= de && c.quadro <= q + 72) })
    cena = atual; entrou = q
  }
  return salas.map(s => saida.get(s)).filter(Boolean)
}

/** Roda dentro da página: joga da porta até 3 s depois de entrar e conta o que atrasou. */
export async function naPagina({ sv, para, lista, rede }) {
  await som.ctx.suspend(); jogo.restaurar(sv); await pagina.garantirCenas(); await som.ctx.suspend()
  const g = jogo, avancar = g.avancar.bind(g), atender = () => { for (let p; (p = g.pedido()) && p.tipo !== 'fim';) g.responder(p.tipo === 'salvar' ? true : p.botoes === 'ok' ? 'ok' : 'sim') }
  // Quem espera já está na sala há um tempo: o que ela mesma e os sons gerais precisam já chegou.
  for (let t = performance.now(); performance.now() - t < 90000 && !Object.values(pacote.midia.global.sons).flat().every(s => !s.arquivo || pacote.somPronto(null, s.arquivo));) await new Promise(ok => setTimeout(ok, 50))
  if (rede) await fetch(`/rede?mbit=${rede.mbit}&ms=${rede.ms}`)
  const inicio = g.estado().quadros, t0 = performance.now(), M = { andou: 0, parado: 0, entrou: null, viu: null, depois: 0, mudo: 0, sustos: 0 }
  g.avancar = () => { while (lista[0]?.quadro === g.estado().quadros) { g.ponteiro(lista.shift()); atender() } avancar(); atender() }
  som.acertar(g.tempoMs()); await som.ctx.resume()
  return new Promise((ok, erro) => {
    let antes = performance.now(), q = inicio, mudou = antes, nova = null
    const olhar = () => {
      const t = performance.now(), dt = t - antes, n = g.estado().quadros, { atual } = g.cenas(), certo = pacote.pronta(atual) && pagina.quadroNaTela()
      antes = t
      if (n !== q) { q = n; mudou = t }
      if (atual === para && M.entrou === null) { M.entrou = t; M.quadroEntrou = n }
      if (M.entrou !== null && M.viu === null && certo) M.viu = t
      if (M.viu !== null) { if (!certo) M.depois += dt; for (const v of g.vozes()) if (!som.tocando.has(v.id)) { M.mudo += dt; break } }
      if (dt > 60) M.sustos = Math.max(M.sustos, dt)
      if (M.viu !== null && t - M.viu > 3000) {
        const jogou = (M.quadroEntrou - inicio) * 1000 / 24
        return ok({ animacao: Math.round(jogou), esperou: Math.max(0, Math.round(M.viu - t0 - jogou)), depois: Math.round(M.depois), mudo: Math.round(M.mudo), susto: Math.round(M.sustos), arte: pacote.arte, medidas: pacote.redesenho?.medidas() })
      }
      if (t - t0 > 120000) return erro(new Error(`não chegou: ${atual}, quadro ${n}`))
      requestAnimationFrame(olhar)
    }
    requestAnimationFrame(olhar)
  })
}

if (process.argv[1] === import.meta.filename) {
  const { values: op } = parseArgs({ options: { salas: { type: 'string', default: 'Lab Closet,Hall 1,Hall 2,Hall Closet,Bedroom,Hall 3,Bedroom 1 Closet,Library Closeup' }, motor: { type: 'string', default: 'webkit' }, arte: { type: 'string', default: 'p' }, redes: { type: 'string', default: '200,30' }, pasta: { type: 'string' }, cache: { type: 'string', default: 'vazio,cheio' } } })
  const navegador = await playwright(op.motor), tela = op.arte === 'g' ? { viewport: { width: 1470, height: 860 }, deviceScaleFactor: 2 } : { viewport: { width: 956, height: 440 }, deviceScaleFactor: 3 }
  const lista = entradas(op.salas.split(','))
  try {
    for (const nome of op.redes.split(',')) {
      const r = await servirRede({ ...op.pasta && { pasta: op.pasta } })
      for (const t of lista) {
        const contexto = await navegador.newContext(tela), linha = []
        for (const cache of op.cache.split(',')) {
          Object.assign(r, { mbit: 0, ms: 0 })
          const p = await contexto.newPage(), queixas = []
          p.on('pageerror', e => queixas.push(e.message)); p.on('console', m => m.type() === 'error' && !/404/.test(m.text()) && queixas.push(m.text()))
          await p.goto(`${r.url}?depurar&semente=${semente}&arte=${op.arte}`)
          await p.waitForFunction('!comecar.disabled', null, { timeout: 90000 }); await p.click('#comecar'); await p.waitForFunction('window.jogo && window.pagina', null, { timeout: 90000 })
          const m = await p.evaluate(naPagina, { sv: t.sv, para: t.para, lista: t.cliques, rede: REDES[nome] })
          linha.push(`cache ${cache}: esperou ${m.esperou} ms, imagem atrasada nos 3 s seguintes ${m.depois}, som ${m.mudo}, pior engasgo ${m.susto}${queixas.length ? ' ' + queixas[0] : ''}`)
          if (!linha[1]) linha.unshift(`animação ${(m.animacao / 1000).toFixed(1)} s`)
          await p.close()
        }
        console.log(`${nome} Mbit/s ${op.motor} ${op.arte} | ${t.de} → ${t.para} | ${linha.join(' | ')}`)
        await contexto.close()
      }
      r.fechar()
    }
  } finally { await navegador.close() }
}
