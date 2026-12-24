// Quanto se espera numa internet comum, com o navegador vazio: do endereço à capa pronta, do botão à abertura na tela, e de escolher uma sala até ela aparecer e andar.
// Uso: node teste/chegada.mjs [--pasta ".,/tmp/antes"] [--cenas "Foyer,Lab"] [--mbit 20] [--ms 30] [--motor chromium] [--tela 1470x860@2] [--trechos arquivo do leve.mjs]
import { resolve } from 'node:path'
import { parseArgs } from 'node:util'
import { json } from './pacote.mjs'
import { playwright } from './playwright.mjs'
import { servirRede } from './rede.mjs'
const T = { type: 'string' }, { values: op } = parseArgs({ options: { pasta: { ...T, default: '.' }, cenas: { ...T, default: 'Foyer,Lab,Game Room,Pool,Laundry' }, mbit: { ...T, default: '20' }, ms: { ...T, default: '30' }, motor: { ...T, default: 'chromium' }, tela: { ...T, default: '1470x860@2' }, arte: { ...T, default: 'nova' }, trechos: T } })
const [width, height, deviceScaleFactor] = op.tela.split(/[x@]/).map(Number), mb = b => +(b / 1e6).toFixed(1), dormir = ms => new Promise(ok => setTimeout(ok, ms))
async function uma(pasta, t) {
  const s = await servirRede({ pasta: resolve(pasta), mbit: +op.mbit, ms: +op.ms, h2: true }), n = await playwright(op.motor), queixas = []
  try {
    const p = await n.newPage({ viewport: { width, height }, deviceScaleFactor, ignoreHTTPSErrors: true }); p.on('pageerror', e => queixas.push(e.message)); p.on('console', m => m.type() === 'warning' && queixas.push(m.text()))
    let a = performance.now(); await p.goto(`${s.url}?depurar&semente=1&arte=${op.arte}`); await p.waitForFunction('!comecar.disabled', null, { timeout: 120000 })
    const capa = performance.now() - a, capaMb = mb(s.bytes); a = performance.now(); await p.click('#comecar'); await p.waitForFunction('window.pagina?.quadroNaTela() && jogo.estado().quadros > 1', null, { timeout: 120000 })
    const abertura = performance.now() - a, aberturaMb = mb(s.bytes); await dormir(300); const de = s.bytes
    const r = await p.evaluate(async sv => {
      const a = performance.now(), tela = () => new Promise(requestAnimationFrame); jogo.restaurar(sv); await pagina.garantirCenas(); som.acertar(jogo.tempoMs()); const q = jogo.estado().quadros; pagina.desenhar()
      while (!pagina.quadroNaTela()) await tela()
      const apareceu = performance.now() - a; let parado = 0, antes = performance.now(), ultimo = jogo.estado().quadros
      while (performance.now() - a < apareceu + 6000) { await tela(); const t = performance.now(), n = jogo.estado().quadros; if (n !== ultimo) { if (t - antes > 250) parado += t - antes; antes = t; ultimo = n } }
      return { apareceu, andou: jogo.estado().quadros - q, parado: Math.round(parado) }
    }, t.sv)
    const salaMb = mb(s.bytes - de)
    console.log(`${pasta.split('/').pop()} ${op.motor} ${op.mbit} Mbit/s ${t.cena}: capa ${(capa / 1000).toFixed(1)} s (${capaMb} MB), abertura +${(abertura / 1000).toFixed(1)} s (${aberturaMb} MB), sala em ${(r.apareceu / 1000).toFixed(1)} s; nos 6 s seguintes andou ${r.andou} quadros, parou ${r.parado} ms, baixou ${salaMb} MB desde a escolha${queixas.length ? ' · ' + [...new Set(queixas)].slice(0, 2).join(' | ') : ''}`)
  } finally { await n.close(); s.fechar() }
}
for (const t of json(op.trechos).filter(t => op.cenas.split(',').includes(t.cena))) await Promise.all(op.pasta.split(',').map(p => uma(p, t)))
process.exit() // o HTTP/2 deixa conversas abertas
