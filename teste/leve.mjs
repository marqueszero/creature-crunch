// Quanto o jogo pesa: placa de vídeo, pontos pintados, memória, desenhos reabertos e fio da página, no trecho mais cheio de cada sala da partida.
// O tempo de placa é o que o macOS conta por processo (AGXDeviceUserClient, sem senha), somado nos processos do navegador que esta medida abriu.
// --rato N: o mouse passeando, N telas a mais por quadro do jogo.
// Compara versões: --pasta recebe uma ou mais pastas com web/ e motor/ e cada sala roda em todas, uma logo depois da outra.
// Uso: node teste/leve.mjs [--pasta ".,/tmp/antes"] [--cenas "Foyer,Lab"] [--motor chromium|webkit] [--arte g|p|1996] [--tela 1470x860@2] [--segundos 20] [--cpu 4] [--ocupa] [--relogio] [--rato 3] [--rastro] [--json arquivo] [--trechos arquivo]     --trechos guarda e reaproveita os saves de cada sala
import { execFileSync } from 'node:child_process'
import { appendFileSync, existsSync, writeFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { parseArgs } from 'node:util'
import { criarJogo } from '../motor/jogo.js'
import { abrirPacote, json, PARTIDA_1996 } from './pacote.mjs'
import { NOSSOS, playwright } from './playwright.mjs'
import { servirRede } from './rede.mjs'

const T = { type: 'string' }, { values: op } = parseArgs({ options: { pasta: { ...T, default: '.' }, cenas: { ...T, default: 'Foyer,Lab,Game Room,Pool,Laundry' }, motor: { ...T, default: 'chromium' }, arte: { ...T, default: 'g' }, tela: { ...T, default: '1470x860@2' }, segundos: { ...T, default: '20' }, cpu: { ...T, default: '1' }, json: T, trechos: T, rato: { ...T, default: '0' }, relogio: { type: 'boolean' }, ocupa: { type: 'boolean' }, rastro: { type: 'boolean' } } })
const [width, height, dpr] = op.tela.split(/[x@]/).map(Number), { semente, fim, cliques } = json(import.meta.dirname, PARTIDA_1996), dormir = ms => new Promise(ok => setTimeout(ok, ms))

/** Para cada sala, o trecho em que mais pontos diferentes passam pela tela (a mesma conta do ritmo-arte.mjs). */
export function trechos(querem, segundos) {
  const pacote = abrirPacote(), jogo = criarJogo({ ...pacote, semente }), N = 24 * segundos, janelas = new Map()
  const atender = () => { for (let p; (p = jogo.pedido()) && p.tipo !== 'fim';) jogo.responder(p.tipo === 'salvar' ? true : p.botoes === 'ok' ? 'ok' : 'sim') }
  jogo.iniciar()
  for (let q = 0, i = 0; q < fim; q = jogo.estado().quadros) {
    const cena = jogo.cenas().atual
    if (q % 120 === 0 && querem.includes(cena)) janelas.set(cena, [...janelas.get(cena) ?? [], { cena, de: q, sv: JSON.stringify(jogo.salvar()), vistos: new Set(), pontos: 0 }])
    for (const t of (janelas.get(cena) ?? []).slice(-Math.ceil(N / 120))) if (q < t.de + N) for (const [c, d] of jogo.quadro().camadas) { const k = `${c}/${d}`; if (!t.vistos.has(k)) { t.vistos.add(k); const [, , , w, h] = pacote.midia.cenas[c].desenhos[d]; t.pontos += w * h } }
    for (; cliques[i]?.quadro === q; i++) { jogo.ponteiro(cliques[i]); atender() }
    jogo.avancar(); atender()
  }
  return querem.map(c => (janelas.get(c) ?? []).sort((a, b) => b.pontos - a.pontos)[0]).filter(Boolean)
}

const nosso = NOSSOS[op.motor]
// Do Chrome, só os filhos desta medida; os ajudantes do WebKit nascem do launchd, então valem os que apareceram depois do começo.
const processos = () => {
  const l = execFileSync('ps', ['-axo', 'pid=,ppid=,command='], { encoding: 'utf8', maxBuffer: 1e8 }).split('\n').map(l => l.trim().match(/^(\d+)\s+(\d+)\s+(.*)/)).filter(Boolean)
  if (op.motor === 'webkit') return l.filter(m => nosso.test(m[3])).map(m => +m[1])
  const meus = new Set([process.pid]); for (let n = 0; n !== meus.size;) { n = meus.size; for (const m of l) if (meus.has(+m[2])) meus.add(+m[1]) }
  return l.filter(m => meus.has(+m[1]) && nosso.test(m[3])).map(m => +m[1])
}
/** Segundos de processador gastos até agora por estes processos, pela conta do macOS: não depende da carga da máquina. */
const processador = pids => execFileSync('ps', ['-o', 'time=', '-p', pids.join(',')], { encoding: 'utf8' }).trim().split('\n').reduce((n, l) => n + l.trim().split(':').reduce((a, b) => a * 60 + +b, 0), 0)
function placa() {
  const m = new Map()
  for (const b of execFileSync('ioreg', ['-r', '-c', 'AGXDeviceUserClient', '-d1', '-w0'], { encoding: 'utf8', maxBuffer: 1e8 }).split('+-o ')) {
    const pid = +b.match(/"pid (\d+),/)?.[1]; for (const [, t] of b.matchAll(/"accumulatedGPUTime"=(\d+)/g)) m.set(pid, (m.get(pid) ?? 0) + t / 1e6)
  }
  return m
}
const memoria = pids => { let mb = 0, gpu = 0; for (const pid of pids) try { const s = execFileSync('footprint', [`${pid}`], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }), n = (v, u) => v * { KB: 1e-3, MB: 1, GB: 1e3 }[u], t = s.match(/Footprint: ([\d.]+) (KB|MB|GB)/); mb += n(t[1], t[2]); for (const [, v, u] of s.matchAll(/^\s*([\d.]+) (KB|MB|GB).*(?:IOAccelerator|IOSurface)/gm)) gpu += n(v, u) } catch {} return [Math.round(mb), Math.round(gpu)] }

// Conta, dentro da página, os pontos que cada comando pinta (já com o recorte) e os desenhos abertos mais de uma vez.
function contador() {
  const C = window.CONTA = { pontos: 0, comandos: 0, quadros: 0, abertos: 0, reabertos: 0 }, P = CanvasRenderingContext2D.prototype, corte = new WeakMap(), vistos = new Set()
  const area = (c, x, y, w, h) => { const m = c.getTransform(), r = corte.get(c), X = x * m.a + m.e, Y = y * m.d + m.f, W = w * m.a, H = h * m.d, l = r ?? [[0, 0, c.canvas.width, c.canvas.height]]; let n = 0; for (const [a, b, v, k] of l) n += Math.max(0, Math.min(X + W, a + v) - Math.max(X, a)) * Math.max(0, Math.min(Y + H, b + k) - Math.max(Y, b)); C.pontos += n; C.comandos++ }
  const { drawImage, fillRect, rect, clip, save, restore, beginPath } = P, caminho = new WeakMap(), pilha = new WeakMap()
  P.drawImage = function (i, ...a) { a.length === 2 ? area(this, a[0], a[1], i.width, i.height) : a.length === 4 ? area(this, ...a) : area(this, ...a.slice(4)); return drawImage.call(this, i, ...a) }
  P.fillRect = function (...a) { area(this, ...a); return fillRect.apply(this, a) }
  P.beginPath = function () { caminho.set(this, []); return beginPath.call(this) }
  P.rect = function (...a) { const m = this.getTransform(); caminho.get(this)?.push([a[0] * m.a + m.e, a[1] * m.d + m.f, a[2] * m.a, a[3] * m.d]); return rect.apply(this, a) }
  P.clip = function (...a) { corte.set(this, caminho.get(this) ?? null); return clip.apply(this, a) }
  P.save = function () { pilha.set(this, [...pilha.get(this) ?? [], corte.get(this)]); return save.call(this) }
  P.restore = function () { const p = pilha.get(this); if (p?.length) corte.set(this, p.pop()); return restore.call(this) }
  const { postMessage } = Worker.prototype
  Worker.prototype.postMessage = function (m, ...r) { const b = m?.[1]; if (b instanceof ArrayBuffer) { const v = new Uint8Array(b); let h = b.byteLength; for (let i = 0; i < v.length; i += 1 + (v.length >> 8)) h = Math.imul(h, 31) + v[i] | 0; const k = `${b.byteLength}/${h}`; C.abertos++; if (vistos.has(k)) C.reabertos++; vistos.add(k) } return postMessage.call(this, m, ...r) }
}

async function medir(p, t, servidor, cdp) {
  await p.addInitScript(contador)
  if (op.cpu !== '1') await cdp?.send('Emulation.setCPUThrottlingRate', { rate: +op.cpu })
  await p.goto(`${servidor.url}?depurar&semente=${semente}&arte=${op.arte}`)
  await p.waitForFunction('!comecar.disabled', null, { timeout: 90000 }); await p.click('#comecar'); await p.waitForFunction('window.jogo && window.pagina', null, { timeout: 90000 })
  // Quadro a quadro, sem relógio: cada quadro do jogo vai à tela uma vez, e o número não depende da carga da máquina. --relogio joga no tempo de verdade.
  await p.evaluate(async ({ sv, lista, relogio }) => {
    await som.ctx.suspend(); jogo.restaurar(sv); await pagina.garantirCenas(); await som.ctx.suspend(); if (!relogio) som.seguir = async () => {}
    const g = jogo, avancar = g.avancar.bind(g), atender = () => { for (let p; (p = g.pedido()) && p.tipo !== 'fim';) g.responder(p.tipo === 'salvar' ? true : p.botoes === 'ok' ? 'ok' : 'sim') }
    g.avancar = () => { while (lista[0]?.quadro === g.estado().quadros) { g.ponteiro(lista.shift()); atender() } avancar(); atender() }
    const tela = () => new Promise(requestAnimationFrame), M = window.M = { de: 0, saltos: 0, longos: 0, pior: 0, rafs: 0, desenhar: 0 }
    window.zerar = () => { for (const k in CONTA) CONTA[k] = 0; M.de = g.estado().quadros; M.desenhar = 0 }
    window.andar = async (quantos, rato) => { for (let n = 0; n < quantos; n++) {
      g.avancar(); if (!pacote.pronta(g.cenas().atual)) await pagina.garantirCenas(); else pagina.garantirCenas()
      for (let k = 0; ; k++) { const t = performance.now(); pagina.desenhar(); M.desenhar += performance.now() - t; await tela(); if (pagina.quadroNaTela() && k >= rato) break }
    } }
    for (let n = 0; n < 200 && !pagina.quadroNaTela(); n++) { pagina.desenhar(); await tela() }
    await andar(12, 0); await new Promise(ok => setTimeout(ok, 700))
    if (relogio) {
      som.acertar(g.tempoMs()); await som.ctx.resume()
      let antes = performance.now(), q = g.estado().quadros
      const olhar = () => { const a = performance.now(), n = g.estado().quadros; if (++M.rafs > 5) { M.pior = Math.max(M.pior, a - antes); if (a - antes > 50) M.longos++ } antes = a; M.saltos += Math.max(0, n - q - 1); q = n; requestAnimationFrame(olhar) }
      requestAnimationFrame(olhar)
    }
    zerar()
  }, { sv: t.sv, lista: cliques.filter(c => c.quadro >= t.de), relogio: !!op.relogio })
  const meus = processos().filter(n => !antesDe.has(n)), g0 = placa(), c0 = processador(meus), t0 = performance.now()
  const metricas = async () => cdp ? Object.fromEntries((await cdp.send('Performance.getMetrics')).metrics.map(m => [m.name, m.value])) : {}
  await cdp?.send('Performance.enable'); const m0 = await metricas()
  let rastro = []
  if (op.rastro && cdp) { cdp.on('Tracing.dataCollected', e => { for (const v of e.value) rastro.push(v) }); await cdp.send('Tracing.start', { transferMode: 'ReportEvents', traceConfig: { includedCategories: ['toplevel', 'viz', 'gpu', 'cc', '__metadata'], excludedCategories: ['*'] } }) }
  let mem = [0, 0]
  if (op.relogio) await dormir(op.segundos * 1000); else await p.evaluate(([n, r]) => andar(n, r), [op.segundos * 24, +op.rato])
  const c1 = processador(meus), g1 = placa(), s = (performance.now() - t0) / 1000, m1 = await metricas()
  const r = await p.evaluate(() => ({ ...CONTA, saltos: M.saltos, longos: M.longos, pior: Math.round(M.pior), rafs: M.rafs, desenhar: M.desenhar, andou: jogo.estado().quadros - M.de, arte: pacote.arte, ...pacote.redesenho?.medidas() }))
  mem = memoria(meus) // só no fim: o footprint para o processo enquanto conta, e o jogo engasgaria por causa da medida
  if (op.rastro && cdp) { const fimDoRastro = new Promise(ok => cdp.once('Tracing.tracingComplete', ok)); await cdp.send('Tracing.end'); await fimDoRastro }
  const nomes = new Map(rastro.filter(e => e.name === 'thread_name').map(e => [`${e.pid}/${e.tid}`, e.args.name])), somas = {}
  for (const e of rastro) if (e.ph === 'X' && /RunTask|GpuTask|DrawFrame|DrawAndSwap|SwapBuffers/.test(e.name)) { const k = `${nomes.get(`${e.pid}/${e.tid}`)}:${e.name.split('::').pop()}`; somas[k] ??= [0, 0]; somas[k][0]++; somas[k][1] += (e.tdur ?? e.dur ?? 0) / 1000 }
  const gpu = meus.reduce((a, n) => a + (g1.get(n) ?? 0) - (g0.get(n) ?? 0), 0)
  const f = r.andou, por = (v, d = 2) => +(v / f).toFixed(d)
  return { cena: t.cena, quadros: f, s: +s.toFixed(1), gpuMs: por(gpu), cpuMs: por((c1 - c0) * 1000), mpontos: por(r.pontos / 1e6), comandos: por(r.comandos, 1), desenharMs: por(r.desenhar), fioMs: cdp ? por((m1.TaskDuration - m0.TaskDuration) * 1000) : null, memMb: mem[0], memPlacaMb: mem[1], abertos: r.abertos, reabertos: r.reabertos, surpresas: r.surpresas, atrasadas: r.atrasadas, maiorMb: r.maiorMb, arte: r.arte, ...op.relogio && { saltos: r.saltos, longos: r.longos, pior: r.pior, rafs: r.rafs },
    ...op.rastro && { rastro: Object.fromEntries(Object.entries(somas).filter(([, v]) => v[1] > 5).sort((a, b) => b[1][1] - a[1][1]).slice(0, 12).map(([k, [n, ms]]) => [k, `${n}× ${(ms / f).toFixed(2)} ms`])) } }
}

const pastas = op.pasta.split(',').map(p => resolve(p)), querem = op.cenas.split(','), prontos = op.trechos && existsSync(op.trechos) ? json(op.trechos) : trechos(querem, 20), lista = prontos.filter(t => querem.includes(t.cena)), antesDe = new Set(processos())
if (op.trechos && !existsSync(op.trechos)) writeFileSync(op.trechos, JSON.stringify(prontos))
if (!+op.segundos) process.exit()
let ocupa = null
if (op.ocupa) { // outra coisa usando a placa: um desenho pesado em WebGL, noutro navegador
  ocupa = await (await playwright('chromium')).newPage({ viewport: { width: 1280, height: 720 } })
  await ocupa.evaluate(() => {
    const c = document.body.appendChild(Object.assign(document.createElement('canvas'), { width: 1280, height: 720 })), g = c.getContext('webgl2'), p = g.createProgram()
    const s = (t, f) => { const x = g.createShader(t); g.shaderSource(x, f); g.compileShader(x); g.attachShader(p, x) }
    s(g.VERTEX_SHADER, '#version 300 es\nvoid main(){vec2 p=vec2(gl_VertexID&1,gl_VertexID>>1)*4.-1.;gl_Position=vec4(p,0,1);}')
    s(g.FRAGMENT_SHADER, '#version 300 es\nprecision highp float;uniform float t;out vec4 o;void main(){vec2 z=gl_FragCoord.xy/500.;float a=t;for(int i=0;i<1400;i++){z=vec2(z.x*z.x-z.y*z.y,2.*z.x*z.y)*.5+vec2(sin(a),cos(a));a+=.01;}o=vec4(z,0,1);}')
    g.linkProgram(p); g.useProgram(p); const u = g.getUniformLocation(p, 't'); let n = 0
    const anda = () => { g.uniform1f(u, n++ * .01); g.drawArrays(g.TRIANGLES, 0, 3); requestAnimationFrame(anda) }; anda()
  })
  for (const n of processos()) antesDe.add(n)
}
try {
  for (const t of lista) for (const pasta of pastas) {
    const servidor = await servirRede({ pasta }), navegador = await playwright(op.motor)
    try {
      const p = await navegador.newPage({ viewport: { width, height }, deviceScaleFactor: dpr }), cdp = op.motor === 'chromium' ? await p.context().newCDPSession(p) : null
      const queixas = []; p.on('pageerror', e => queixas.push(e.message))
      const r = { versao: pasta.split('/').pop(), motor: op.motor, tela: op.tela, cpu: +op.cpu, ocupa: !!op.ocupa, ...await medir(p, t, servidor, cdp), ...queixas.length && { queixas } }
      console.log(JSON.stringify(r)); if (op.json) appendFileSync(op.json, JSON.stringify(r) + '\n')
    } finally { await navegador.close(); servidor.fechar() }
  }
} finally { await ocupa?.context().browser().close() }
