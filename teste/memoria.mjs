// Quem ocupa a memória: o que a página abriu (sons, imagens, arquivos) e o que o macOS conta em cada processo do navegador, por tipo.
// Uso: node teste/memoria.mjs [endereço] [--motor webkit|chromium] [--vezes 2] [--segundos 12] [--tela 1728x1000@2]
import { execFileSync } from 'node:child_process'
import { parseArgs } from 'node:util'
import { json, PARTIDA_1996 } from './pacote.mjs'
import { playwright } from './playwright.mjs'
const T = { type: 'string' }, { values: op, positionals: [endereco = 'http://127.0.0.1:8899/'] } = parseArgs({ allowPositionals: true, options: { motor: { ...T, default: 'webkit' }, vezes: { ...T, default: '2' }, segundos: { ...T, default: '12' }, tela: { ...T, default: '1728x1000@2' }, arte: { ...T, default: 'nova' } } })
const [width, height, deviceScaleFactor] = op.tela.split(/[x@]/).map(Number), dormir = ms => new Promise(ok => setTimeout(ok, ms))
const lista = () => new Map(execFileSync('ps', ['-axo', 'pid=,command='], { encoding: 'utf8', maxBuffer: 1e8 }).split('\n').filter(l => (op.motor === 'webkit' ? /webkit-\d+\// : /playwright_chromiumdev_profile/).test(l)).map(l => [+l.trim().split(' ')[0], l]))
const antes = lista(), n = await playwright(op.motor)
const processos = () => { for (const [pid, l] of lista()) if (!antes.has(pid)) try {
  const s = execFileSync('footprint', [`${pid}`], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }), m = s.match(/Footprint: ([\d.]+ \w+)/)?.[1]
  const partes = s.split('\n').map(x => x.match(/^\s*([\d.]+) (KB|MB|GB)\s+.*?\d+\s{2,}(\S.*)$/)).filter(Boolean).map(x => [x[1] * { KB: 1e-3, MB: 1, GB: 1e3 }[x[2]], x[3]]).filter(x => x[0] > 15 && x[1] !== 'TOTAL').sort((a, b) => b[0] - a[0]).slice(0, 6)
  if (m && !/^\d+(\.\d+)? KB/.test(m) && parseFloat(m) > 20 || /GB/.test(m)) console.log(`   ${(l.match(/(WebContent|GPU|Networking|--type=[\w-]+)/)?.[1] ?? 'navegador').padEnd(22)} ${m.padStart(8)} | ${partes.map(([mb, q]) => `${q.trim()} ${Math.round(mb)}`).join(' · ')}`)
} catch {} }
try {
  const p = await n.newPage({ viewport: { width, height }, deviceScaleFactor })
  await p.addInitScript(() => {
    const C = window.CONTA = { som: 0, sons: 0, imagens: 0, abertas: 0, bytes: 0 }, d = OfflineAudioContext.prototype.decodeAudioData, i = window.createImageBitmap, f = window.fetch
    BaseAudioContext.prototype.decodeAudioData = async function (...a) { const b = await d.apply(this, a); C.som += b.length * b.numberOfChannels * 4; C.sons++; return b }
    window.createImageBitmap = async (...a) => { const b = await i(...a), t = b.width * b.height * 4, x = b.close; C.imagens += t; C.abertas++; b.close = function () { C.imagens -= t; C.abertas--; return x.call(b) }; return b }
  })
  await p.goto(`${endereco}?depurar&semente=1&arte=${op.arte}`); await p.waitForFunction('!comecar.disabled')
  console.log('capa pronta'); processos(); await p.click('#comecar'); await p.waitForFunction('window.jogo && window.pagina')
  await dormir(2000); await p.evaluate(() => document.querySelector('#pular').click())
  for (let v = 0; v < +op.vezes; v++) {
    await dormir(op.segundos * 1000)
    const c = await p.evaluate(() => ({ ...CONTA, cena: jogo.cenas().atual, arte: pacote.redesenho?.medidas(), palco: palco.width }))
    console.log(`${c.cena}: sons abertos desde o começo ${c.sons} = ${Math.round(c.som / 1e6)} MB; imagens de 1996 ${c.abertas} = ${Math.round(c.imagens / 1e6)} MB; redesenhados ${JSON.stringify(c.arte)}; palco ${c.palco}`); processos()
  }
} finally { await n.close() }
