// Duas versões da página mostram a mesma imagem, ponto a ponto? As duas jogam a mesma partida, nos mesmos trechos de quadros seguidos de cada sala,
// trocando de arte e mudando a janela de tamanho no caminho, e cada quadro da tela é comparado inteiro; em cada parada, também a foto do navegador.
// Uso: node teste/igual.mjs --antes pasta [--depois .] [--motor chromium|webkit] [--quadros 5] [--parte 1/3] [--trechos arquivo] [--so "Foyer,Lab"] [--fotos nao] [--tela 1|2|3]     com pouca memória, uma tela por vez: cada página do jogo pede uns 500 MB
import { existsSync, writeFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { parseArgs } from 'node:util'
import { criarJogo } from '../motor/jogo.js'
import { abrirPacote, json, PARTIDA_1996 } from './pacote.mjs'
import { playwright } from './playwright.mjs'
import { servirRede } from './rede.mjs'

const T = { type: 'string' }, { values: op } = parseArgs({ options: { antes: T, depois: { ...T, default: '.' }, motor: { ...T, default: 'chromium' }, quadros: { ...T, default: '5' }, parte: { ...T, default: '1/1' }, trechos: T, so: T, tela: T, fotos: { ...T, default: 'sim' } } })
const { semente, fim, cliques } = json(import.meta.dirname, PARTIDA_1996), N = +op.quadros * 6

/** Para cada sala da partida, o trecho em que a tela mais muda. */
function trechos() {
  const jogo = criarJogo({ ...abrirPacote(), semente }), melhor = new Map(), atender = () => { for (let p; (p = jogo.pedido()) && p.tipo !== 'fim';) jogo.responder(p.tipo === 'salvar' ? true : p.botoes === 'ok' ? 'ok' : 'sim') }
  jogo.iniciar(); let t = null, antes = ''
  for (let q = 0, i = 0; q < fim; q = jogo.estado().quadros) {
    const cena = jogo.cenas().atual, chave = JSON.stringify(jogo.quadro())
    if (t && (q >= t.de + N || cena !== t.cena)) { if (!melhor.has(t.cena) || t.mudou > melhor.get(t.cena).mudou) melhor.set(t.cena, t); t = null }
    t ??= { cena, de: q, sv: JSON.stringify(jogo.salvar()), mudou: 0 }
    if (chave !== antes) { antes = chave; t.mudou++ }
    for (; cliques[i]?.quadro === q; i++) { jogo.ponteiro(cliques[i]); atender() }
    jogo.avancar(); atender()
  }
  return [...melhor.values()]
}
const TELAS = [[1470, 860, 2], [1280, 720, 1], [1021, 777, 1.5]].filter((t, i) => !op.tela || i === op.tela - 1)

const lista = op.trechos && existsSync(op.trechos) ? json(op.trechos) : trechos()
if (op.trechos && !existsSync(op.trechos)) writeFileSync(op.trechos, JSON.stringify(lista))
const [qual, de] = op.parte.split('/').map(Number), meus = lista.filter((t, i) => i % de === qual - 1 && (!op.so || op.so.split(',').includes(t.cena)))
const navegador = await playwright(op.motor), lados = []
const tempo = Date.now(); let quadros = 0, fotos = 0, mudaram = 0; const diferentes = []
try {
  for (const pasta of [op.antes, op.depois]) {
    const servidor = await servirRede({ pasta: resolve(pasta) })
    for (const [i, [width, height, deviceScaleFactor]] of TELAS.entries()) { // a densidade é da aba: uma aba por tela
      const p = await navegador.newPage({ viewport: { width, height }, deviceScaleFactor }); p.queixas = []; p.on('pageerror', e => p.queixas.push(e.message))
      await p.goto(`${servidor.url}?depurar&semente=${semente}`); await p.waitForFunction('!comecar.disabled', null, { timeout: 60000 }); await p.click('#comecar'); await p.waitForFunction('window.jogo && window.pagina', null, { timeout: 60000 })
      await p.evaluate(async () => {
        await som.ctx.suspend(); som.seguir = async () => {}
        const c = document.createElement('canvas'), x = c.getContext('2d', { willReadFrequently: true, alpha: false }), tela = () => new Promise(ok => setTimeout(ok, 4))
        const conta = () => { if (c.width !== palco.width || c.height !== palco.height) { c.width = palco.width; c.height = palco.height } x.drawImage(palco, 0, 0); const d = new Uint32Array(x.getImageData(0, 0, c.width, c.height).data.buffer); let a = 2166136261, b = 5381; for (let i = 0; i < d.length; i++) { a = Math.imul(a ^ d[i], 16777619); b = Math.imul(b, 33) + d[i] | 0 } return `${c.width}:${a}:${b}` }
        const atender = () => { for (let p; (p = jogo.pedido()) && p.tipo !== 'fim';) jogo.responder(p.tipo === 'salvar' ? true : p.botoes === 'ok' ? 'ok' : 'sim') }
        const pintar = async () => { for (let n = 0; n < 1500; n++) { pagina.desenhar(); if (pagina.quadroNaTela()) return; await tela() } throw new Error('o quadro não veio') }
        window.abrirTrecho = async sv => { jogo.restaurar(sv); await pagina.garantirCenas(); await pintar() }
        window.arte = async qual => { document.querySelector(`#barra [data-arte="${qual}"]`).click(); for (let n = 0; n < 1500 && (pacote.arte === '1996') !== (qual === '1996'); n++) await tela(); await pintar(); return pacote.arte }
        window.andar = async (quantos, lista) => { const r = []; for (let n = 0; n < quantos; n++) {
          while (lista[0] && lista[0].quadro <= jogo.estado().quadros) { jogo.ponteiro(lista.shift()); atender() }
          jogo.avancar(); atender(); if (!pacote.pronta(jogo.cenas().atual)) await pagina.garantirCenas()
          await pintar(); r.push(`${jogo.estado().quadros} ${conta()}`)
        } return r }
      })
      lados.push({ p, i, servidor })
    }
  }
  const dois = i => lados.filter(l => l.i === i).map(l => l.p), nosDois = (i, f, a) => Promise.all(dois(i).map(p => p.evaluate(f, a)))
  const conferir = async (onde, [a, b]) => { for (const [n, v] of a.entries()) { quadros++; if (v.split(' ')[1] !== a[n - 1]?.split(' ')[1]) mudaram++; if (v !== b[n]) diferentes.push(`${onde}: ${v} ≠ ${b[n]}`) } }
  // A página só sabe da janela nova quando o navegador avisa: espera o aviso chegar nas duas, e os 400 ms em que ela resolve o tamanho da arte
  // (até 23/12 um clique na arte bem nessa hora se perdia: quem prova que não se perde mais é o troca-na-hora).
  const janela = (i, width, height) => Promise.all(dois(i).map(async p => { await p.setViewportSize({ width, height }); await p.waitForFunction(([w, h]) => innerWidth === w && innerHeight === h, [width, height]); await p.evaluate(() => new Promise(ok => requestAnimationFrame(() => requestAnimationFrame(ok)))); await p.waitForTimeout(600) }))
  const foto = async (onde, i) => { if (op.fotos === 'nao') return; const [a, b] = await Promise.all(dois(i).map(async p => { await p.evaluate(() => new Promise(ok => requestAnimationFrame(() => requestAnimationFrame(ok)))); return p.screenshot({ timeout: 120000 }) })); fotos++; if (!a.equals(b)) diferentes.push(`${onde}: a foto do navegador`) }
  for (const t of meus) for (const i of TELAS.keys()) {
    let c = cliques.filter(c => c.quadro >= t.de), onde = `${t.cena} ${TELAS[i].join('x')}`, [w, h] = TELAS[i], feitos = 0
    const andar = async (nome, n = +op.quadros) => { await conferir(`${onde} ${nome}`, await nosDois(i, ([n, l]) => andar(n, l), [n, c.filter(x => x.quadro >= t.de + feitos)])); feitos += n }
    await nosDois(i, sv => abrirTrecho(sv), t.sv); await andar('nova'); await foto(`${onde} nova`, i)
    await nosDois(i, () => arte('1996')); await andar('1996'); await foto(`${onde} 1996`, i)
    await janela(i, w - 190, h - 70); await andar('1996 menor', 2)
    await nosDois(i, () => arte('nova')); await andar('nova menor', 2)
    await janela(i, w, h); await andar('nova de volta', 2); await foto(`${onde} de volta`, i)
  }
  for (const { p } of lados) if (p.queixas.length) diferentes.push(p.queixas[0])
} finally { await navegador.close(); for (const { servidor } of lados) servidor.fechar() }
console.log(`${op.motor} ${op.parte}: ${meus.length} salas, ${quadros} quadros comparados inteiros (${mudaram} com mudança), ${fotos} fotos do navegador; ${diferentes.length} diferentes; ${Math.round((Date.now() - tempo) / 1000)} s`)
if (diferentes.length) { console.log(diferentes.slice(0, 12).join('\n')); process.exitCode = 1 }
