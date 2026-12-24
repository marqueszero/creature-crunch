// Quanto a visita custa ao aparelho, por fase: tempo de processador, memória de cada processo do navegador (agora e no pico), rede, e o que o jogo pediu sem aviso.
// O tempo de processador é o que o macOS conta por processo, então vale com a máquina cheia, quando telas por segundo e milissegundos de espera mentem.
// Fases: capa pronta; capa parada 8 s; abertura 3 s; a sala, no trecho mais cheio dela, com os cliques da partida, `--segundos`.
// Uso: node teste/esforco.mjs [--pasta .] [--sala Foyer] [--motor chromium|webkit] [--tela 1470x860@2] [--arte nova|1996|p|g] [--segundos 12] [--mbit 400] [--trechos arquivo do leve.mjs] [--json arquivo] [--partes]     PLACA=nao: Chrome sem placa
import { execFile, execFileSync } from 'node:child_process'
import { appendFileSync } from 'node:fs'
import { loadavg } from 'node:os'
import { resolve } from 'node:path'
import { parseArgs, promisify } from 'node:util'
import { json, PARTIDA_1996 } from './pacote.mjs'
import { NOSSOS, playwright } from './playwright.mjs'
import { servirRede } from './rede.mjs'
const T = { type: 'string' }, { values: op } = parseArgs({ options: { pasta: { ...T, default: '.' }, sala: { ...T, default: 'Foyer' }, motor: { ...T, default: 'chromium' }, tela: { ...T, default: '1470x860@2' }, arte: { ...T, default: 'nova' }, segundos: { ...T, default: '12' }, mbit: { ...T, default: '400' }, trechos: T, json: T, partes: { type: 'boolean' } } })
const [width, height, deviceScaleFactor] = op.tela.split(/[x@]/).map(Number), { semente, cliques } = json(import.meta.dirname, PARTIDA_1996), dormir = ms => new Promise(ok => setTimeout(ok, ms))
const t = json(op.trechos).find(t => t.cena === op.sala), UN = { KB: 1e-3, MB: 1, GB: 1e3 }
const lista = () => execFileSync('ps', ['-axo', 'pid=,ppid=,time=,command='], { encoding: 'utf8', maxBuffer: 1e8 }).split('\n').map(l => l.trim().match(/^(\d+)\s+(\d+)\s+([\d:.]+)\s+(.*)/)).filter(m => m && NOSSOS[op.motor].test(m[4]))
const velhos = new Set(lista().map(m => m[1])), n = await playwright(op.motor), s = await servirRede({ pasta: resolve(op.pasta), mbit: +op.mbit, h2: true })
/** Do Chrome, os processos deste navegador; os do WebKit nascem do launchd, então valem os que apareceram depois: não rodar dois WebKit ao mesmo tempo. */
const meus = () => {
  const l = lista().filter(m => !velhos.has(m[1])); if (op.motor === 'webkit') return l
  const nossos = new Set([`${process.pid}`]); for (let k = 0; k !== nossos.size;) { k = nossos.size; for (const m of l) if (nossos.has(m[2])) nossos.add(m[1]) }
  return l.filter(m => nossos.has(m[1]))
}
const tipo = l => l.match(/WebKit\.(WebContent|GPU|Networking)/)?.[1] ?? l.match(/--type=([\w-]+)/)?.[1]?.replace('renderer', 'pagina').replace('gpu-process', 'placa') ?? 'navegador'
const cpu = () => Object.fromEntries(meus().map(m => [`${tipo(m[4])}/${m[1]}`, m[3].split(':').reduce((a, b) => a * 60 + +b, 0)]))
/** Sem parar este processo: é ele que serve o jogo, e o jogo pararia à espera da rede. */
const rodar = promisify(execFile)
async function memoria() {
  const r = {}
  for (const m of meus()) try {
    const { stdout: s } = await rodar('footprint', [m[1]]), [, v, u] = s.match(/Footprint: ([\d.]+) (KB|MB|GB)/), k = s.match(/phys_footprint_peak: ([\d.]+) (KB|MB|GB)/), q = r[tipo(m[4])] ??= { mb: 0, pico: 0 }
    q.mb += Math.round(v * UN[u]); q.pico += Math.round(k ? k[1] * UN[k[2]] : 0)
    if (op.partes) q.partes = s.split('\n').map(x => x.match(/^\s*([\d.]+) (KB|MB|GB)\s+.*?\d+\s{2,}(\S.*)$/)).filter(Boolean).map(x => [x[1] * UN[x[2]], x[3].trim()]).filter(x => x[0] > 8 && x[1] !== 'TOTAL').sort((a, b) => b[0] - a[0]).slice(0, 7).map(([mb, q]) => `${q} ${Math.round(mb)}`).join(' · ')
  } catch {}
  return r
}
const soma = m => Object.values(m).reduce((a, b) => a + b.mb, 0); let amostras = []
let c0 = {}, b0 = 0, p; const fases = {}
async function fase(nome) {
  const cAntes = cpu(), abertas = await p.evaluate(() => ({ novasMb: window.pacote?.redesenho?.medidas().mb, velhasMb: Math.round(CONTA.imagens), somMb: Math.round(CONTA.vivos) }))
  const c = cAntes, por = {}; for (const [k, v] of Object.entries(c)) { const g = k.split('/')[0]; por[g] = +((por[g] ?? 0) + v - (c0[k] ?? 0)).toFixed(2) }
  const m = amostras.length ? amostras.sort((a, b) => soma(a) - soma(b))[amostras.length >> 1] : await memoria(); amostras = []; c0 = cpu() // a própria conta não entra
  fases[nome] = { cpuS: +Object.values(por).reduce((a, b) => a + b, 0).toFixed(2), por, memMb: Object.values(m).reduce((a, b) => a + b.mb, 0), picoMb: Object.values(m).reduce((a, b) => a + b.pico, 0), mem: Object.fromEntries(Object.entries(m).filter(([, v]) => v.mb > 25).map(([k, v]) => [k, op.partes ? v : v.mb])), baixouMb: +((s.bytes - b0) / 1e6).toFixed(1), abertas }; b0 = s.bytes
}
try {
  p = await n.newPage({ viewport: { width, height }, deviceScaleFactor, ignoreHTTPSErrors: true }); const queixas = []; p.on('pageerror', e => queixas.push(e.message)); p.on('console', m => m.type() === 'warning' && queixas.push(m.text()))
  await p.addInitScript(() => {
    const C = window.CONTA = { sons: 0, somMb: 0, vivos: 0, imagens: 0 }, d = BaseAudioContext.prototype.decodeAudioData, f = new FinalizationRegistry(b => { C.vivos -= b })
    BaseAudioContext.prototype.decodeAudioData = async function (...a) { const b = await d.apply(this, a), mb = b.length * b.numberOfChannels * 4 / 1e6; C.sons++; C.somMb += mb; C.vivos += mb; f.register(b, mb); return b }
    const abre = window.createImageBitmap; window.createImageBitmap = async (...a) => { const b = await abre(...a), mb = b.width * b.height * 4 / 1e6, fecha = b.close; C.imagens += mb; b.close = function () { C.imagens -= mb; return fecha.call(b) }; return b }
  })
  await p.goto(`${s.url}?depurar&semente=${semente}&arte=${op.arte}`); await p.waitForFunction('!comecar.disabled', null, { timeout: 60000 }); await fase('capa')
  await dormir(8000); await fase('capa parada')
  await p.click('#comecar'); await p.waitForFunction('window.pagina?.quadroNaTela() && jogo.estado().quadros > 1', null, { timeout: 60000 }); await dormir(3000); await fase('abertura')
  await p.evaluate(async ({ sv, lista }) => {
    jogo.restaurar(sv); await pagina.garantirCenas()
    const g = jogo, avancar = g.avancar.bind(g), atender = () => { for (let p; (p = g.pedido()) && p.tipo !== 'fim';) g.responder(p.tipo === 'salvar' ? true : p.botoes === 'ok' ? 'ok' : 'sim') }
    g.avancar = () => { while (lista[0] && lista[0].quadro <= g.estado().quadros) { g.ponteiro(lista.shift()); atender() } avancar(); atender() }
    som.acertar(g.tempoMs()); const M = window.M = { de: g.estado().quadros, esperou: 0, parou: 0 }
    let antes = performance.now(); const olhar = () => { const t = performance.now(); if (!pagina.quadroNaTela()) M.esperou += t - antes; if (som.ctx.state !== 'running') M.parou += t - antes; antes = t; requestAnimationFrame(olhar) }; requestAnimationFrame(olhar)
  }, { sv: t.sv, lista: cliques.filter(c => c.quadro >= t.de) })
  // A memória oscila com o que o navegador ainda não devolveu: vale a do meio de cinco amostras, na segunda metade.
  await dormir(op.segundos * 500); for (let k = 0; k < 5; k++) { await dormir(op.segundos * 100); amostras.push(await memoria()) }
  await fase('sala')
  const r = await p.evaluate(() => ({ webgl: pagina.pincel?.gl ?? false, andou: jogo.estado().quadros - M.de, semQuadroMs: Math.round(M.esperou), paradoMs: Math.round(M.parou), cena: jogo.cenas().atual, arte: pacote.arte, ...pacote.redesenho?.medidas(), sons: CONTA.sons, somAbertoMb: Math.round(CONTA.somMb), somVivoMb: Math.round(CONTA.vivos) }))
  const saida = { versao: op.pasta.split('/').pop(), motor: op.motor, placa: process.env.PLACA !== 'nao', tela: op.tela, sala: op.sala, carga: Math.round(loadavg()[0]), fases, ...r, ...queixas.length && { queixas: [...new Set(queixas)].slice(0, 3) } }
  if (op.json) appendFileSync(op.json, JSON.stringify(saida) + '\n')
  console.log(`${saida.versao} ${op.motor}${saida.placa ? '' : ' sem placa'} ${op.tela} ${op.sala}, carga ${saida.carga}`)
  for (const [k, v] of Object.entries(fases)) console.log(`  ${k.padEnd(12)} cpu ${String(v.cpuS).padStart(5)} s ${JSON.stringify(v.por)} · mem ${v.memMb} (pico ${v.picoMb}) ${JSON.stringify(v.mem)} · baixou ${v.baixouMb} MB · abertas ${JSON.stringify(v.abertas)}`)
  console.log('  ', JSON.stringify(r), queixas.length ? [...new Set(queixas)].slice(0, 3) : '')
} finally { await n.close(); s.fechar(); setTimeout(() => process.exit(), 50) }
