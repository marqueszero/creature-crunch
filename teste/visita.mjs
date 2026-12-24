// A visita como a pessoa a sente, com o navegador vazio: do endereço à capa, do botão ao primeiro quadro, de pular a abertura à sala, e cada engasgo e espera enquanto joga com os cliques da partida gravada.
// Uso: node teste/visita.mjs [endereço] [--motor webkit|chromium] [--segundos 30] [--tela 1728x1000@2] [--arte nova|1996]
// Só no Chrome: --cpu 6 (processador 6 vezes mais lento) --mbit 20 --ms 40 (internet) --celular (tela e toque de telefone)
import { parseArgs } from 'node:util'
import { json, PARTIDA_1996 } from './pacote.mjs'
import { playwright } from './playwright.mjs'
const T = { type: 'string' }, { values: op, positionals: [endereco = 'http://127.0.0.1:8899/'] } = parseArgs({ allowPositionals: true, options: { motor: { ...T, default: 'webkit' }, segundos: { ...T, default: '30' }, tela: { ...T, default: '1728x1000@2' }, arte: { ...T, default: 'nova' }, cpu: { ...T, default: '1' }, mbit: T, ms: { ...T, default: '40' }, celular: { type: 'boolean', default: false } } })
const [width, height, deviceScaleFactor] = op.tela.split(/[x@]/).map(Number), { semente } = json(import.meta.dirname, PARTIDA_1996)
const n = await playwright(op.motor), t0 = Date.now(), seg = d => ((Date.now() - d) / 1000).toFixed(1)
try {
  const p = await n.newPage({ viewport: { width, height }, deviceScaleFactor, ...op.celular && { isMobile: op.motor === 'chromium', hasTouch: true } }); let bytes = 0
  if (op.motor === 'chromium') { const c = await p.context().newCDPSession(p); if (op.cpu > 1) await c.send('Emulation.setCPUThrottlingRate', { rate: +op.cpu }); if (op.mbit) { await c.send('Network.enable'); await c.send('Network.emulateNetworkConditions', { offline: false, latency: +op.ms, downloadThroughput: op.mbit * 125e3, uploadThroughput: op.mbit * 125e3 }) } }
  p.on('response', async r => { bytes += +(r.headers()['content-length'] ?? 0) })
  await p.goto(`${endereco}?depurar&semente=${semente}&arte=${op.arte}`); await p.waitForFunction('!comecar.disabled', null, { polling: 30 }); console.log(`capa pronta em ${seg(t0)} s, ${(bytes / 1e6).toFixed(1)} MB`)
  const naTela = () => p.waitForFunction('window.jogo && window.pagina?.quadroNaTela()', null, { polling: 30 })
  let t = Date.now(); await p.click('#comecar'); await naTela(); console.log(`abertura na tela ${seg(t)} s depois do botão`)
  await new Promise(ok => setTimeout(ok, 1500)); t = Date.now(); await p.evaluate(() => document.querySelector('#pular').click())
  await p.waitForFunction('!/^(Intro|Titles)/.test(jogo.cenas().atual) && pagina.quadroNaTela()', null, { polling: 30 }); console.log(`sala na tela ${seg(t)} s depois de pular: ${await p.evaluate('jogo.cenas().atual')}`)
  const r = await p.evaluate(async s => {
    const saltos = [], dur = [], t0 = performance.now(); let a = t0, q = jogo.estado().quadros, q0 = q, perdidos = 0, clicou = 0, cenas = new Set(), sem = 0
    await new Promise(fim => { const f = t => {
      const d = t - a; a = t; dur.push(d); if (d > 34) saltos.push([Math.round((t - t0) / 100) / 10, Math.round(d)])
      const k = jogo.estado().quadros; if (k > q + 1) perdidos += k - q - 1; q = k; cenas.add(jogo.cenas().atual); if (!pagina.quadroNaTela()) sem += d
      if (t - t0 > 2500 * (clicou + 1)) { clicou++; const L = { x: 60 + (clicou * 137) % 520, y: 120 + (clicou * 89) % 300, botao: 'esquerdo' }; try { jogo.ponteiro(L) } catch {} } // passeia clicando
      t - t0 < s * 1000 ? requestAnimationFrame(f) : fim() }; requestAnimationFrame(f) })
    const o = dur.sort((x, y) => x - y), g = performance.now(), m = document.createElement('canvas'); m.width = 96; m.height = 72; m.getContext('2d').drawImage(document.querySelector('#palco'), 0, 0, 96, 72); m.toDataURL('image/jpeg', .7); const foto = performance.now() - g, h = performance.now(); JSON.stringify(jogo.salvar())
    return { quadrosDoJogo: q - q0, esperado: Math.round(s * 24), perdidos, telaMeio: +o[o.length >> 1].toFixed(1), p99: +o[Math.floor(o.length * .99)].toFixed(1), saltos: saltos.slice(0, 20), semQuadroMs: Math.round(sem), fotoDoSaveMs: +foto.toFixed(1), saveMs: +(performance.now() - h).toFixed(1), cenas: [...cenas] } }, +op.segundos)
  console.log(JSON.stringify(r)); console.log(`baixou ${(bytes / 1e6).toFixed(1)} MB ao todo`)
} finally { await n.close() }
