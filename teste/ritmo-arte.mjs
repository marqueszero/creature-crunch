// A arte redesenhada no relógio de verdade: quanto o quadro espera pelas imagens, quanto a tela engasga e quanta memória o navegador usa.
// Anda a partida de partida-1996.json até entrar na cena, e dali joga `--segundos` com os cliques dela, no Chrome e no Safari (WebKit).
// Uso: PLAYWRIGHT=pasta do playwright-core node teste/ritmo-arte.mjs [endereço] [--cenas "Foyer,Lab"] [--motor webkit|chromium] [--arte nova|1996] [--tela 1470x860@2] [--segundos 20]
import { execFileSync } from 'node:child_process'
import { parseArgs } from 'node:util'
import { criarJogo } from '../motor/jogo.js'
import { abrirPacote, json, PARTIDA_1996 } from './pacote.mjs'
import { NOSSOS, playwright } from './playwright.mjs'

const { values: op, positionals: [endereco = 'http://127.0.0.1:8899/'] } = parseArgs({ allowPositionals: true, options: {
  cenas: { type: 'string', default: 'Foyer' }, motor: { type: 'string', default: 'webkit' }, arte: { type: 'string', default: 'nova' }, tela: { type: 'string', default: '1470x860@2' }, segundos: { type: 'string', default: '20' }, foto: { type: 'string' } } })
const [width, height, dpr] = op.tela.split(/[x@]/).map(Number), { semente, fim, cliques } = json(import.meta.dirname, PARTIDA_1996)
const dormir = ms => new Promise(ok => setTimeout(ok, ms))
const atender = j => { for (let p; (p = j.pedido()) && p.tipo !== 'fim';) j.responder(p.tipo === 'salvar' ? true : p.botoes === 'ok' ? 'ok' : 'sim') }

// Para cada cena, o trecho da partida em que mais pontos passam pela tela.
const jogo = criarJogo({ ...abrirPacote(), semente }), querem = op.cenas.split(','), N = 24 * op.segundos, janelas = new Map(), midia = abrirPacote().midia
jogo.iniciar()
let trecho = null
for (let q = 0, i = 0; q < fim; q = jogo.estado().quadros) {
  const cena = jogo.cenas().atual
  if (q % 120 === 0) { // um candidato a cada 5 s; guarda o mais pesado de cada cena
    trecho = querem.includes(cena) ? { cena, de: q, sv: JSON.stringify(jogo.salvar()), vistos: new Set(), pontos: 0 } : null
    if (trecho) janelas.set(cena, [...janelas.get(cena) ?? [], trecho])
  }
  for (const t of (janelas.get(cena) ?? []).slice(-Math.ceil(N / 120))) if (q < t.de + N) for (const [c, d] of jogo.quadro().camadas) { const k = `${c}/${d}`; if (!t.vistos.has(k)) { t.vistos.add(k); const [, , , w, h] = midia.cenas[c].desenhos[d]; t.pontos += w * h } }
  for (; cliques[i]?.quadro === q; i++) { jogo.ponteiro(cliques[i]); atender(jogo) }
  jogo.avancar(); atender(jogo)
}

const nosso = NOSSOS[op.motor]
const processos = () => new Map(execFileSync('ps', ['-axo', 'pid=,command='], { encoding: 'utf8', maxBuffer: 1e8 }).split('\n').filter(l => nosso.test(l)).map(l => [+l.trim().split(' ')[0], l]))
const antes = processos()
// A conta do macOS (phys_footprint), a mesma do Monitor de Atividade, somada nos processos que esta medida abriu.
const memoria = () => { let mb = 0; for (const pid of processos().keys()) if (!antes.has(pid)) try { const m = execFileSync('footprint', [`${pid}`], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).match(/Footprint: ([\d.]+) (KB|MB|GB)/); mb += m[1] * { KB: 1e-3, MB: 1, GB: 1e3 }[m[2]] } catch {} return Math.round(mb) }

const navegador = await playwright(op.motor)
try {
  for (const cena of querem) {
    const t = (janelas.get(cena) ?? []).sort((a, b) => b.pontos - a.pontos)[0]; if (!t) { console.log(cena, 'não está na partida'); continue }
    const p = await navegador.newPage({ viewport: { width, height }, deviceScaleFactor: dpr }), queixas = []
    p.on('console', m => /error|warning/.test(m.type()) && !/404/.test(m.text()) && queixas.push(m.text())); p.on('pageerror', e => queixas.push(e.message))
    await p.goto(`${endereco}?depurar&semente=${semente}&arte=${op.arte}`)
    await p.waitForFunction('!comecar.disabled'); await p.click('#comecar'); await p.waitForFunction('window.jogo && window.pagina')
    await p.evaluate(async ({ sv, lista }) => {
      await som.ctx.suspend(); jogo.restaurar(sv); await pagina.garantirCenas(); await som.ctx.suspend()
      const g = jogo, avancar = g.avancar.bind(g), atender = () => { for (let p; (p = g.pedido()) && p.tipo !== 'fim';) g.responder(p.tipo === 'salvar' ? true : p.botoes === 'ok' ? 'ok' : 'sim') }
      g.avancar = () => { while (lista[0]?.quadro === g.estado().quadros) { g.ponteiro(lista.shift()); atender() } avancar(); atender() }
      const M = window.M = { quadros: g.estado().quadros, trocas: 0, esperas: [], pior: 0, rafs: 0, longos: 0, saltos: 0 }
      som.acertar(g.tempoMs()); await som.ctx.resume()
      let antes = performance.now(), desde = null, q = g.estado().quadros
      const olhar = () => {
        const t = performance.now(), n = g.estado().quadros, ok = pagina.quadroNaTela(); M.rafs++
        if (M.rafs > 5) { M.pior = Math.max(M.pior, t - antes); if (t - antes > 50) M.longos++ }
        antes = t; if (n !== q) { M.saltos += Math.max(0, n - q - 1); q = n; M.trocas++ }
        if (!ok) desde ??= t; else if (desde !== null) { M.esperas.push(t - desde); desde = null }
        requestAnimationFrame(olhar)
      }
      requestAnimationFrame(olhar)
    }, { sv: t.sv, lista: cliques.filter(c => c.quadro >= t.de) })
    let maior = 0; for (let f = Date.now() + op.segundos * 1000; Date.now() < f;) { await dormir(1500); maior = Math.max(maior, memoria()) }
    const r = await p.evaluate(() => { const e = M.esperas.sort((a, b) => a - b); return { quadros: jogo.estado().quadros - M.quadros, rafs: M.rafs, saltos: M.saltos, pior: Math.round(M.pior), longos: M.longos, esperas: e.length, meio: Math.round(e[e.length >> 1] ?? 0), p95: Math.round(e[Math.floor(e.length * .95)] ?? 0), maxEspera: Math.round(e.at(-1) ?? 0), arte: pacote.arte, tela: palco.width, arteMem: pacote.redesenho?.medidas(), cena: jogo.cenas().atual } })
    if (op.foto) await p.screenshot({ path: `${op.foto}-${op.motor}-${cena.replaceAll(' ', '-')}.png` })
    console.log(`${op.motor} ${cena} (arte ${r.arte}, palco ${r.tela}): ${r.quadros} quadros em ${op.segundos} s, ${r.saltos} saltados; engasgos > 50 ms: ${r.longos}, pior ${r.pior} ms; esperou imagem ${r.esperas} vezes, meio ${r.meio}, p95 ${r.p95}, máx ${r.maxEspera} ms; navegador ${maior} MB, imagens abertas ${r.arteMem?.maiorMb ?? '-'} de ${r.arteMem?.tetoMb ?? '-'} MB; pedidas sem aviso ${r.arteMem?.surpresas ?? 0}, com aviso curto ${r.arteMem?.atrasadas ?? 0}; acabou em ${r.cena}${queixas.length ? '\n  ' + [...new Set(queixas)].slice(0, 5).join('\n  ') : ''}`)
    await p.close()
  }
} finally { await navegador.close() }
