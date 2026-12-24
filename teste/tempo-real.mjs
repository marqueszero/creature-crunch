// A partida de partida-1996.json na página, no relógio de verdade e com som, em trechos de 60 s ao mesmo tempo.
// Mede o passo da imagem e compara o som que sai da página com a soma dos sons que o motor pediu.
// Uso: node teste/tempo-real.mjs [endereço] [--juntos 6] [--segundos 60] [--so 3,27] [--fotos pasta]
// CHROMIUM=caminho do chrome-headless-shell, se não for o do Playwright. A partida toda leva ~5 min.
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { parseArgs } from 'node:util'
import { criarJogo } from '../motor/jogo.js'
import { abrir, dormir } from './navegador.mjs'
import { abrirPacote, json, PARTIDA_1996 } from './pacote.mjs'

const { values: op, positionals: [endereco = 'http://127.0.0.1:8899/'] } = parseArgs({ allowPositionals: true, options: {
  juntos: { type: 'string', default: '6' }, so: { type: 'string' }, mudo: { type: 'boolean' }, segundos: { type: 'string', default: '60' }, fala: { type: 'boolean' }, fotos: { type: 'string' } } })
const TRECHO = 24 * op.segundos, { semente, fim, cliques } = json(import.meta.dirname, PARTIDA_1996)
if (op.fotos) mkdirSync(op.fotos, { recursive: true })

// O estado no começo de cada trecho sai do motor sem tela.
const jogo = criarJogo({ ...abrirPacote(), semente }), trechos = []
const atender = j => { for (let p; (p = j.pedido()) && p.tipo !== 'fim';) j.responder(p.tipo === 'salvar' ? true : p.botoes === 'ok' ? 'ok' : 'sim') }
jogo.iniciar()
for (let q = 0, i = 0; q < fim; q = jogo.estado().quadros) {
  if (q % TRECHO === 0) trechos.push({ n: trechos.length, de: q, ate: Math.min(q + TRECHO, fim), sv: JSON.stringify(jogo.salvar()), cliques: cliques.filter(c => c.quadro >= q && c.quadro < q + TRECHO) })
  for (; cliques[i]?.quadro === q; i++) { jogo.ponteiro(cliques[i]); atender(jogo) }
  jogo.avancar(); atender(jogo)
}

// ---------- dentro da página ----------
async function preparar({ sv, cliques, ate, mudo }) {
  const g = window.jogo, { ctx, geral } = som, M = window.medida = { vozes: new Map(), blocos: [], epocas: [], saltos: 0, pior: 0, atraso: 0, passos: 0, tarde: [], fim: false }
  await ctx.suspend()
  g.restaurar(sv); await pagina.garantirCenas(); await ctx.suspend()
  const atender = () => { for (let p; (p = g.pedido()) && p.tipo !== 'fim';) g.responder(p.tipo === 'salvar' ? true : p.botoes === 'ok' ? 'ok' : 'sim') }
  const avancar = g.avancar.bind(g), fila = [...cliques]
  const anotar = () => {
    const ms = g.tempoMs()
    for (const v of g.vozes()) {
      const k = `${v.id}|${v.inicioMs}`
      let r = M.vozes.get(k); if (!r) M.vozes.set(k, r = { id: v.id, cena: v.cena, arquivo: v.arquivo, inicioMs: v.inicioMs, visto: ms, ganhos: [] })
      const f = v.fade, x = f && f.fimMs > f.inicioMs ? Math.min(1, Math.max(0, (ms - f.inicioMs) / (f.fimMs - f.inicioMs))) : 1
      r.voltas = v.voltas; r.ultimo = ms; r.ganhos.push([ms, f ? f.de + (f.para - f.de) * x : v.volume, !!f])
    }
  }
  g.avancar = () => {
    if (M.fim) return void avancar() // segue andando: parar aqui prenderia o laço da página
    while (fila[0]?.quadro === g.estado().quadros) { g.ponteiro(fila.shift()); atender() }
    const a = performance.now(); avancar(); M.motor = (M.motor ?? 0) + performance.now() - a; atender(); anotar()
    if (g.estado().quadros >= ate || g.fim()) { M.fim = true; M.fimMs = g.tempoMs(); ctx.suspend() }
  }
  // Captura: esquerda, direita e o relógio da placa no terceiro canal, para saber a hora exata de cada amostra.
  const sp = ctx.createScriptProcessor(8192, 3, 1), junta = ctx.createChannelMerger(3), separa = ctx.createChannelSplitter(2), hora = ctx.createConstantSource()
  if (!mudo) { geral.channelCount = 2; geral.channelCountMode = 'explicit'; geral.connect(separa)
  separa.connect(junta, 0, 0); separa.connect(junta, 1, 1); hora.connect(junta, 0, 2); junta.connect(sp); sp.connect(ctx.destination) }
  const t = ctx.currentTime; hora.offset.setValueAtTime(t / 1000, t); hora.offset.linearRampToValueAtTime((t + 300) / 1000, t + 300); hora.start()
  sp.onaudioprocess = e => { if (!M.fim) M.blocos.push([0, 1, 2].map(c => e.inputBuffer.getChannelData(c).slice())) }
  M.no = sp
  som.acertar(g.tempoMs()); anotar()
  let q = g.estado().quadros, antes = performance.now(), parado = q
  const olhar = () => {
    if (M.fim) return
    const agora = performance.now(), placa = ctx.currentTime * 1000
    if (M.rafs) { M.rafPior = Math.max(M.rafPior ?? 0, agora - M.rafAntes); M.placaPior = Math.max(M.placaPior ?? 0, placa - M.placaAntes); M.placas = (M.placas ?? 0) + (placa !== M.placaAntes) }
    M.rafs = (M.rafs ?? 0) + 1; M.rafAntes = agora; M.placaAntes = placa
    const novo = g.estado().quadros, epoca = ctx.currentTime - som.agoraMs() / 1000
    if (M.epocas.length === 0 || Math.abs(M.epocas.at(-1).epoca - epoca) > 1e-3) M.epocas.push({ epoca, q: novo })
    if (novo !== q) { if (novo - q > 1) M.saltos += novo - q - 1; if (q !== parado) M.pior = Math.max(M.pior, agora - antes); antes = agora; q = novo; M.passos++ }
    requestAnimationFrame(olhar)
  }
  M.comeco = performance.now()
  await ctx.resume(); requestAnimationFrame(olhar)
}

async function comparar() {
  const M = window.medida, { ctx } = som, taxa = ctx.sampleRate
  await ctx.suspend(); M.no.disconnect()
  const B = M.blocos.filter(b => b[2][0] > 0), t0 = B[0]?.[2][0] * 1000, tam = 8192
  const passo = { rafs: M.rafs, rafPior: Math.round(M.rafPior), placaPior: Math.round(M.placaPior), placas: M.placas, saltos: M.saltos, passos: M.passos, pior: Math.round(M.pior) }
  if (!B.length) return passo
  let buracos = 0; for (let i = 1; i < B.length; i++) if (Math.abs((B[i][2][0] - B[i - 1][2][0]) * 1000 - tam / taxa) > 2 / taxa * 4) buracos++
  const onde = B.map(b => Math.round((b[2][0] * 1000 - t0) * taxa)), N = onde.at(-1) + tam, off = new OfflineAudioContext(2, N, taxa), { epoca } = M.epocas[0], placa = ms => epoca + ms / 1000 + 0.04 - t0
  let faltou = 0
  for (const v of M.vozes.values()) {
    const buf = pacote.somPronto(v.cena, v.arquivo) ?? await pacote.som(v.cena, v.arquivo).catch(() => null)
    if (!buf) { faltou++; continue }
    const s = off.createBufferSource(), g = off.createGain(); s.buffer = buf; s.connect(g).connect(off.destination)
    const ini = placa(v.inicioMs), natural = v.voltas ? ini + buf.duration * v.voltas : Infinity
    const sumiu = v.ultimo < M.fimMs - 1 ? placa(v.ultimo) + 1 / 24 - 0.04 : Infinity
    s.loop = v.voltas !== 1
    if (natural <= 0) continue
    s.start(Math.max(0, ini), ini < 0 ? -ini % buf.duration : 0)
    const para = natural - sumiu > 0.1 ? sumiu : natural; if (para < Infinity) s.stop(Math.max(0, para))
    let velho; for (const [ms, x, f] of v.ganhos) { if (x === velho) continue; const t = Math.max(0, placa(ms)); if (velho === undefined || !f) g.gain.setValueAtTime(x, t); else { g.gain.setValueAtTime(velho, Math.max(0, t - 1 / 24)); g.gain.linearRampToValueAtTime(x, t) } velho = x }
  }
  const e = await off.startRendering(), J = Math.round(taxa * 0.05), ruins = []
  let somaE = 0, somaD = 0, pico = 0
  // Só os graves (média de 24 amostras): começar a meia amostra de distância muda os agudos e não se ouve.
  const cheio = [0, 1].map(c => { const y = new Float32Array(N); B.forEach((b, i) => y.set(b[c], onde[i])); return y })
  for (const y of cheio) for (const v of y) if (Math.abs(v) > pico) pico = Math.abs(v)
  const grave = x => { const y = new Float32Array(N); let s = 0; for (let i = 0; i < N; i++) { s += x[i] - (i >= 24 ? x[i - 24] : 0); y[i] = s / 24 } return y }
  const saiu = cheio.map(grave), devia = [0, 1].map(c => grave(e.getChannelData(Math.min(c, e.numberOfChannels - 1))))
  for (let j = 0; j + J <= N; j += J) {
    let E = 0, D = 0
    for (let c = 0; c < 2; c++) { const x = devia[c], y = saiu[c]; for (let i = j; i < j + J; i++) { const d = y[i] - x[i]; E += x[i] * x[i]; D += d * d } }
    somaE += E; somaD += D
    if (D / J > 1e-5 && D > E * 0.02) ruins.push([+((j / taxa + t0 - epoca) * 24).toFixed(0), +(10 * Math.log10(D / Math.max(E, 1e-9))).toFixed(0)])
  }
  const ids = new Map(); let repetidos = 0; for (const v of M.vozes.values()) { if (ids.has(v.id)) repetidos++; ids.set(v.id, 1) }
  let desenho = null; if (window.jogo.tempoMs && !document.getElementById('comecar').offsetParent) { const ver = document.createElement('canvas').getContext('2d'), a = performance.now(); for (let i = 0; i < 10; i++) { pagina.desenhar(); ver.drawImage(palco, 0, 0, 1, 1); ver.getImageData(0, 0, 1, 1) } desenho = +((performance.now() - a) / 10).toFixed(1) }
  return { ...passo, motorMs: +(M.motor / (M.passos + M.saltos)).toFixed(2), desenhoMs: desenho, janela: [innerWidth, innerHeight, palco.width], travou: caixa.open && caixa.textContent.trim().slice(0, 80), quadros: M.passos + M.saltos, segundos: +((performance.now() - M.comeco) / 1000).toFixed(1), saltos: M.saltos, pior: Math.round(M.pior), relogio: M.epocas.slice(1).map(x => x.q), vozes: M.vozes.size, faltou, repetidos, buracos, gravado: +(N / taxa).toFixed(1), volume: +(10 * Math.log10(somaE / N / 2 + 1e-12)).toFixed(1), erro: +(10 * Math.log10(somaD / somaE + 1e-12)).toFixed(1), pico: +pico.toFixed(2), ruins }
}

async function medir(t) {
  const t0 = Date.now(), diz = f => op.fala && console.log(`  ${t.n} ${((Date.now() - t0) / 1000).toFixed(1)} s ${f}`)
  const n = await abrir(`${endereco}?depurar&semente=${semente}`, { largura: 640, altura: 480 }) // janela pequena: sem placa de vídeo, a grande não passa de 20 quadros/s
  try {
    await n.jogar()
    diz('página aberta'); await n.js(`(${preparar})(${JSON.stringify({ ...t, mudo: op.mudo })})`); diz('começou')
    const prazo = Date.now() + (t.ate - t.de) / 24 * 1000 + 30000
    while (!await n.js('medida.fim')) { if (Date.now() > prazo) throw new Error(`parou no quadro ${await n.js('jogo.estado().quadros')}`); diz(`quadro ${await n.js('jogo?.estado().quadros')}`); await dormir(op.fala ? 2000 : 500) }
    const fimMedida = Date.now(); diz('tocou')
    if (op.fotos) await n.foto(join(op.fotos, `tempo-real-${String(t.n).padStart(2, '0')}.png`))
    const r = await n.js(`(${comparar})()`), cena = await n.js('jogo.cenas().atual')
    if (op.mudo) return console.log(t.n, JSON.stringify(r))
    // Um corte de som cai até 2 janelas fora da conta; mais que isso em seguida é som errado.
    let seguidas = 0, pior = 0, ultimo = -9; for (const [q] of r.ruins) { seguidas = q - ultimo <= 2 ? seguidas + 1 : 1; ultimo = q; pior = Math.max(pior, seguidas) }
    const queixas = n.console.filter(l => /^(error|exceção|warning)/.test(l))
    const certo = !queixas.length && !r.travou && !r.relogio.length && !r.faltou && !r.buracos && pior <= 3 && r.pior < 100
    if (!certo) process.exitCode = 1
    console.log(`${certo ? 'ok ' : 'VER'} ${String(t.n).padStart(2)} quadros ${t.de}–${t.ate} até ${cena}: pior passo ${r.pior} ms, ${r.saltos} saltados; ${r.vozes} sons, volume ${r.volume} dB, erro ${r.erro} dB, pico ${r.pico}, motor ${r.motorMs} e desenho ${r.desenhoMs} ms, ${r.gravado} s, conta ${((Date.now() - fimMedida) / 1000).toFixed(0)} s` + (certo ? '' : `\n     ${JSON.stringify({ ...r, ruins: r.ruins.slice(0, 40) })}`) + (queixas.length ? `\n     ${queixas.slice(0, 3).join(' | ')}` : ''))
  } catch (erro) { process.exitCode = 1; console.log(`ERRO ${t.n}: ${erro.message}`) } finally { await n.fechar() }
}
const fila = trechos.filter(t => !op.so || op.so.split(',').includes(String(t.n)))
await Promise.all(Array.from({ length: +op.juntos }, async (_, i) => { await dormir(i * 700); for (let t; (t = fila.shift());) await medir(t) }))
