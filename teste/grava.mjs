// Grava um trecho da partida com o relógio parado: imagem 2880 × 2160 sem perda e o som em faixas separadas. Nada toca, nada é capturado da tela.
//
//   node teste/grava.mjs --de PONTO --ate PONTO --arte 1996|nova|ambas --sai PASTA
//   node teste/grava.mjs --lista [texto]          cenas, cliques e falas da partida, com o quadro de cada um
//
// PONTO: q4843 (quadro) · c12 (clique 12 da partida) · cena:Lab (primeira entrada) · cena:Lab#2 (segunda) · em qualquer um, +3.5s, -1s ou +12q.
//        Em --ate vale também +5s (contado do --de).
// Clique fora da partida: --clique "PONTO:x,y[,direito]" ou --clique "PONTO:Nome do ator[,direito]"; dali em diante os cliques gravados não valem.
// --partida arq.json usa outra lista de cliques; LINGUA=en grava as vozes americanas; --prova confere a mistura com o web/som.js do jogo.
//
// Sai: 1996.mkv e nova.mkv (H.264 sem perda, RGB, 24 q/s, mesmos quadros), vozes.wav, musica-efeitos.wav e mistura.wav (48 kHz, float, mono), trecho.json.
// O motor anda uma vez só; as duas artes saem do mesmo plano. Quem desenha e mistura é teste/grava-tela.js. Quais clipes são fala: teste/falas.json.
import { spawn } from 'node:child_process'
import { createReadStream, existsSync, mkdirSync, readFileSync, renameSync, statSync, writeFileSync } from 'node:fs'
import { createServer } from 'node:http'
import { extname, join, normalize, resolve } from 'node:path'
import { parseArgs } from 'node:util'
import { criarJogo } from '../motor/jogo.js'
import { msDoQuadro } from '../motor/tempo.js'
import { abrir } from './navegador.mjs'
import { abrirPacote, ARTE, json, LINGUA, PARTIDA_1996, PASTA } from './pacote.mjs'

const RAIZ = resolve(import.meta.dirname, '..'), L = 2880, A = 2160, QPS = 24, TAXA = 48000
const { values: op, positionals } = parseArgs({ allowPositionals: true, options: {
  de: { type: 'string' }, ate: { type: 'string' }, arte: { type: 'string', default: 'ambas' }, sai: { type: 'string' }, lista: { type: 'boolean' },
  clique: { type: 'string', multiple: true, default: [] }, partida: { type: 'string' }, prova: { type: 'boolean' }, 'so-som': { type: 'boolean' } } })
const morre = texto => { console.error(texto); process.exit(2) }
const { semente = 1, fim, cliques } = op.partida ? JSON.parse(readFileSync(op.partida, 'utf8')) : json(import.meta.dirname, PARTIDA_1996)
const pacote = abrirPacote(), falas = new Map(existsSync(join(import.meta.dirname, 'falas.json')) ? json(import.meta.dirname, 'falas.json').map(f => [f.caminho, f]) : [])
if (!falas.size) morre('falta teste/falas.json: sem ele não se separa a voz do resto')
// O clipe americano mora em som/en/, com o mesmo nome do daqui.
const caminhoDo = (cena, arquivo) => (cena === null ? 'global/' : `cenas/${pacote.midia.cenas[cena].pasta}/`) + arquivo
const falaDo = caminho => falas.get(caminho.replace('/som/en/', '/som/'))
const ehVoz = caminho => caminho.includes('/som/en/') || !!falaDo(caminho)

// ---------- a partida, andada uma vez ----------
/** Anda do começo a `ate`, com os cliques dados, e chama `ver(jogo, q)` em cada quadro, antes do clique dele. */
function andar(lista, ate, ver) {
  const jogo = criarJogo({ ...pacote, semente }), fila = [...lista]
  const atender = () => { for (let p; (p = jogo.pedido()) && p.tipo !== 'fim';) jogo.responder(p.tipo === 'salvar' ? true : p.botoes === 'ok' ? 'ok' : 'sim') }
  jogo.iniciar(); atender()
  for (let q = 0; ; q++) {
    ver?.(jogo, q)
    for (; fila[0]?.quadro === q; atender()) {
      const c = fila.shift(), p = c.ator ? pontoDe(jogo, c) : c, cena = jogo.quadro().cena, r = jogo.ponteiro({ x: p.x, y: p.y, botao: c.botao ?? 'esquerdo' })
      if (c.meu) { if (!r.aceito) morre(`o clique ${p.x},${p.y} no quadro ${q} (${cena}) não foi aceito: ali não há o que clicar, ou o cursor está escondido`); console.log(`clique em ${cena}, quadro ${q}: ${r.ator ?? '-'} / ${r.rotina}`) }
    }
    if (q >= ate || jogo.fim()) return jogo
    jogo.avancar(); atender()
  }
}
function pontoDe(jogo, { ator, quadro }) {
  const vistos = new Set(), pontos = []
  for (let y = 4; y < 480; y += 6) for (let x = 4; x < 640; x += 6) { const t = jogo.toca({ x, y }), nome = t?.nome ?? t?.ator ?? t; if (nome) vistos.add(String(nome)); if (nome === ator) pontos.push({ x, y }) }
  if (!pontos.length) morre(`«${ator}» não está ao alcance no quadro ${quadro}. Estão: ${[...vistos].join(', ')}`)
  return pontos[pontos.length >> 1]
}
const entradas = [] // [quadro, cena] a cada troca de cena da partida gravada
let entradasDe = null
function cenasDaPartida() {
  if (entradasDe) return entradas
  entradasDe = true
  let antes; andar(cliques, fim ?? 1e6, (j, q) => { const { cena } = j.quadro(); if (cena !== antes) entradas.push([q, antes = cena]) })
  return entradas
}
function ponto(texto, base) {
  const m = texto.match(/^(q\d+|c\d+|cena:.+?|)((?:[+-][\d.]+[sq])*)$/); if (!m) morre(`não entendi o ponto «${texto}»`)
  let q = base
  if (/^q\d/.test(m[1])) q = +m[1].slice(1)
  else if (/^c\d/.test(m[1])) q = cliques[+m[1].slice(1) - 1]?.quadro ?? morre(`a partida tem ${cliques.length} cliques`)
  else if (m[1]) { const [, nome, n] = m[1].match(/^cena:(.+?)(?:#(\d+))?$/); q = cenasDaPartida().filter(e => e[1] === nome)[(n ?? 1) - 1]?.[0] ?? morre(`a partida não passa ${n ?? 1} vez(es) por «${nome}»`) }
  else if (base === undefined) morre(`«${texto}» precisa de um ponto de partida`)
  for (const [, v, u] of m[2].matchAll(/([+-][\d.]+)([sq])/g)) q += Math.round(u === 's' ? v * QPS : +v)
  return q
}

/** Os sons do trecho: começo, voltas, corte e curva de volume, em segundos do jogo. */
function criarOuvido() {
  const vivos = new Map(), todos = []
  const nivel = (v, t) => { const f = v.fade; if (!f) return v.volume; const a = f.inicioMs / 1000, b = f.fimMs / 1000; return f.de + (f.para - f.de) * (b > a ? Math.min(1, Math.max(0, (t - a) / (b - a))) : 1) }
  /** Fecha o pedaço de curva que valia até `t`. */
  function curva(s, t) {
    const { v, desde } = s
    if (t <= desde) return
    s.ganho.push(['fixa', desde, nivel(v, desde)])
    if (v.fade) for (const x of [v.fade.inicioMs / 1000, v.fade.fimMs / 1000].filter(x => x > desde && x < t)) s.ganho.push(['rampa', x, nivel(v, x)])
    s.ganho.push(['rampa', t, nivel(v, t)])
  }
  const chave = v => JSON.stringify([v.volume, v.fade])
  return {
    todos,
    ver(jogo, q) {
      const t = msDoQuadro(q) / 1000, agora = new Set()
      for (const v of jogo.vozes()) {
        const k = `${v.id}|${v.inicioMs}|${v.arquivo}|${v.cena}`; agora.add(k)
        let s = vivos.get(k)
        if (!s) { s = { caminho: caminhoDo(v.cena, v.arquivo), cena: v.cena, inicio: v.inicioMs / 1000, v, desde: Math.min(t, v.inicioMs / 1000), ganho: [], corte: null }; vivos.set(k, s); todos.push(s) }
        if (chave(s.v) !== chave(v)) { curva(s, t); s.desde = t }
        s.v = v
      }
      for (const [k, s] of vivos) if (!agora.has(k)) { curva(s, t + 1); s.visto = t; vivos.delete(k) }
    },
    fechar(q) { for (const s of vivos.values()) { curva(s, msDoQuadro(q) / 1000 + 1); s.visto = null } vivos.clear() },
  }
}
const duracoes = new Map()
for (const [cena, m] of [[null, pacote.midia.global], ...Object.entries(pacote.midia.cenas)]) for (const c of Object.values(m.sons).flat()) if (c.arquivo) duracoes.set(caminhoDo(cena, c.arquivo), c.amostras / c.taxa)
/** Quando o som acaba: na última volta, ou no quadro em que o roteiro o cortou. */
function acaba(s) {
  const natural = s.v.voltas ? s.inicio + duracoes.get(s.caminho) * s.v.voltas : Infinity
  return s.visto !== null && s.visto < natural - .001 ? s.visto : natural
}

// ---------- --lista ----------
if (op.lista) {
  const ouvido = criarOuvido(), linhas = [], busca = positionals.join(' ').toLowerCase()
  let antes
  andar(cliques, fim ?? 1e6, (j, q) => { const { cena } = j.quadro(); if (cena !== antes) linhas.push([q, `── ${antes = cena}`]); ouvido.ver(j, q) })
  cliques.forEach((c, i) => linhas.push([c.quadro, `   c${i + 1} ${c.quem}`]))
  for (const s of ouvido.todos) { const f = falaDo(s.caminho); if (f) linhas.push([Math.floor(s.inicio * QPS), `      ${f.quem ?? '?'} (${duracoes.get(s.caminho).toFixed(1)} s): ${f.texto || '…'}   [${s.caminho}]`]) }
  console.log(linhas.sort((a, b) => a[0] - b[0]).filter(l => !busca || l[1].toLowerCase().includes(busca)).map(([q, t]) => `q${String(q).padEnd(6)}${t}`).join('\n'))
  process.exit()
}

// ---------- o plano ----------
if (!op.de || !op.ate || !op.sai) morre('uso: node teste/grava.mjs --de PONTO --ate PONTO --arte 1996|nova|ambas --sai PASTA   (ou --lista)')
const artes = op.arte === 'ambas' ? ['1996', 'nova'] : ['1996', 'nova'].includes(op.arte) ? [op.arte] : morre('--arte é 1996, nova ou ambas')
const de = ponto(op.de), ate = ponto(op.ate, de)
if (de < 0 || ate <= de) morre(`trecho vazio: do quadro ${de} ao ${ate}`)
const meus = op.clique.map(texto => {
  const [, onde, alvo, direito] = texto.match(/^((?:cena:)?[^:]+):(.+?)(,direito)?$/) ?? morre(`não entendi o clique «${texto}»`), p = alvo.match(/^(\d+),(\d+)$/)
  return { quadro: ponto(onde, de), meu: true, botao: direito ? 'direito' : 'esquerdo', ...p ? { x: +p[1], y: +p[2] } : { ator: alvo } }
}).sort((a, b) => a.quadro - b.quadro)
const jogada = meus.length ? [...cliques.filter(c => c.quadro < meus[0].quadro), ...meus] : cliques
const quadros = [], cenas = [], ouvido = criarOuvido()
const sobra = QPS * 60 // anda mais um minuto só para saber como acaba o que ainda soa no fim do trecho
andar(jogada, ate + sobra, (j, q) => {
  ouvido.ver(j, q)
  if (q < de || q >= ate) return
  const { cena, fundo, camadas } = j.quadro(); quadros.push([fundo, camadas]); if (cenas.at(-1)?.cena !== cena) cenas.push({ cena, quadro: q - de })
})
ouvido.fechar(ate + sobra)
if (quadros.length !== ate - de) morre(`a partida acaba no quadro ${de + quadros.length}: o trecho pedido vai até ${ate}`)
const t0 = de / QPS, t1 = ate / QPS, sons = ouvido.todos.map(s => ({ caminho: s.caminho, voz: ehVoz(s.caminho), inicio: s.inicio, fim: acaba(s), voltas: s.v.voltas, ganho: s.ganho })).filter(s => s.fim > Math.max(0, t0 - 3) && s.inicio < t1 && s.fim > s.inicio)
for (const s of sons) if (s.fim === Infinity) s.fim = null
const naFaixa = sons.filter(s => (s.fim ?? 1e9) > t0), relato = naFaixa.map(s => ({ ...s.voz && { quem: falaDo(s.caminho)?.quem, texto: falaDo(s.caminho)?.texto }, faixa: s.voz ? 'vozes' : 'musica-efeitos', caminho: s.caminho, entra: +(s.inicio - t0).toFixed(3), sai: s.fim === null ? null : +(s.fim - t0).toFixed(3) })).sort((a, b) => a.entra - b.entra)
for (const r of relato) if (r.quem !== undefined || r.faixa === 'vozes') {
  if (r.entra < -.01) console.log(`AVISO: a fala «${r.texto}» começou ${(-r.entra).toFixed(2)} s antes do trecho; comece em q${Math.floor(de + r.entra * QPS)}`)
  if (r.sai !== null && r.sai > t1 - t0 + .01) console.log(`AVISO: a fala «${r.texto}» é cortada no fim; termine em q${Math.ceil(de + r.sai * QPS) + 1}`)
}

// ---------- página de desenho e mistura ----------
const sai = resolve(op.sai); mkdirSync(sai, { recursive: true })
const TIPO = { '.js': 'text/javascript', '.json': 'application/json', '.webp': 'image/webp' }
const plano = { L, A, QPS, TAXA, t0, t1, quadros, sons, midia: Object.fromEntries([...new Set(quadros.flatMap(([f, c]) => [f, ...c.map(x => x[0])]))].filter(Boolean).map(n => [n, { ...pacote.midia.cenas[n], sons: undefined, videos: undefined }])) }
const vozesNoQuadro = op.prova ? (() => { const v = []; andar(jogada, ate, (j, q) => { if (q >= de - 2 * QPS) v.push([msDoQuadro(q), j.vozes().map(x => ({ ...x, caminho: caminhoDo(x.cena, x.arquivo) }))]) }); return v })() : null
let receber = null
const servidor = createServer(async (q, r) => {
  const c = normalize(decodeURIComponent(new URL(q.url, 'http://x').pathname))
  if (q.method === 'POST') { const b = []; for await (const p of q) b.push(p); try { await receber(c, Buffer.concat(b)); r.writeHead(204).end() } catch (e) { r.writeHead(500).end(String(e)) } return }
  const texto = c === '/' ? '<!doctype html><meta charset=utf-8><script type=module src=/teste/grava-tela.js></script>' : c === '/plano' ? JSON.stringify(plano) : c === '/prova' ? JSON.stringify(vozesNoQuadro) : null
  if (texto !== null) return void r.writeHead(200, { 'content-type': c === '/' ? 'text/html' : 'application/json' }).end(texto)
  const f = c.startsWith('/pacote-4k/') ? join(ARTE, c.slice(11)) : c.startsWith('/pacote/') ? join(PASTA, c.slice(8)) : ['/teste/grava-tela.js', '/web/som.js'].includes(c) ? join(RAIZ, c) : null
  let s; try { s = f && statSync(f) } catch {}
  if (!s?.isFile()) return void r.writeHead(404).end()
  r.writeHead(200, { 'content-type': TIPO[extname(f)] ?? 'application/octet-stream', 'content-length': s.size }); createReadStream(f).pipe(r)
})
await new Promise(ok => servidor.listen(0, '127.0.0.1', ok))

function gravarWav(arquivo, x) {
  const c = Buffer.alloc(58), n = x.length * 4
  c.write('RIFF', 0); c.writeUInt32LE(50 + n, 4); c.write('WAVEfmt ', 8); c.writeUInt32LE(18, 16); c.writeUInt16LE(3, 20); c.writeUInt16LE(1, 22); c.writeUInt32LE(TAXA, 24); c.writeUInt32LE(TAXA * 4, 28); c.writeUInt16LE(4, 32); c.writeUInt16LE(32, 34)
  c.write('fact', 38); c.writeUInt32LE(4, 42); c.writeUInt32LE(x.length, 46); c.write('data', 50); c.writeUInt32LE(n, 54)
  writeFileSync(arquivo, Buffer.concat([c, Buffer.from(x.buffer, x.byteOffset, n)]))
}
const lerWav = arquivo => { const b = readFileSync(arquivo); return new Float32Array(b.buffer.slice(b.byteOffset + 58, b.byteOffset + b.length)) }
const dB = x => x ? +(20 * Math.log10(x)).toFixed(1) : -Infinity, pico = x => { let m = 0; for (const v of x) m = Math.max(m, Math.abs(v)); return m }

const medidas = {}, comeco = Date.now(), n = await abrir(`http://127.0.0.1:${servidor.address().port}/`)
let codificador = null
try {
  await n.ate('window.pronto', 20000)
  // Som: vozes, música e efeitos, mistura; e a curva do limitador.
  const faixas = {}
  receber = async (c, b) => { faixas[c.slice(5)] = new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)) }
  Object.assign(medidas, await n.js('misturar()'))
  for (const f of ['vozes', 'musica-efeitos', 'mistura']) gravarWav(join(sai, `${f}.wav`), faixas[f])
  const [v, m, t] = ['vozes', 'musica-efeitos', 'mistura'].map(f => lerWav(join(sai, `${f}.wav`))), resto = t.map((x, i) => x - v[i] - m[i])
  Object.assign(medidas, { amostras: t.length, picoMisturaDb: dB(pico(t)), picoVozesDb: dB(pico(v)), restoSomaDb: dB(pico(resto)) })
  if (!(pico(resto) < 1e-5)) throw new Error(`a soma das faixas não bate com a mistura: resto de ${medidas.restoSomaDb} dB`)
  if (op.prova) Object.assign(medidas, await n.js('provar()'))
  console.log(`som: ${(t.length / TAXA).toFixed(3)} s, ${JSON.stringify(medidas)}`)
  // Imagem, uma arte por vez.
  if (!op['so-som']) for (const arte of artes) {
    const alvo = join(sai, `${arte}.mkv`), meio = join(sai, `${arte}.parte.mkv`), desde = Date.now()
    codificador = spawn('ffmpeg', ['-nostdin', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', `${L}x${A}`, '-r', String(QPS), '-i', 'pipe:0', '-an', '-c:v', 'libx264rgb', '-qp', '0', '-preset', 'ultrafast', '-g', String(QPS), '-threads', '4', '-pix_fmt', 'rgb24', meio], { stdio: ['pipe', 'inherit', 'inherit'] })
    const acabou = new Promise((ok, erro) => codificador.on('exit', c => c ? erro(new Error(`ffmpeg saiu com ${c}`)) : ok())); acabou.catch(() => {}); codificador.stdin.on('error', () => {})
    let ultimo = null, feitos = 0
    const por = async b => { if (!codificador.stdin.write(b)) await Promise.race([new Promise(ok => codificador.stdin.once('drain', ok)), acabou.then(() => { throw new Error('ffmpeg fechou antes da hora') })]); feitos++ }
    // /quadro/N: a imagem vale N vezes seguidas (desenho segurado não se transporta de novo)
    receber = async (c, b) => { if (b.length !== L * A * 4) throw new Error('quadro do tamanho errado'); ultimo = b; for (let k = +c.split('/')[2]; k > 0; k--) await por(ultimo) }
    await n.js(`filmar('${arte}')`)
    codificador.stdin.end(); await acabou; codificador = null
    if (feitos !== quadros.length) throw new Error(`${arte}: saíram ${feitos} quadros de ${quadros.length}`)
    renameSync(meio, alvo)
    console.log(`${arte}: ${feitos} quadros, ${(statSync(alvo).size / 1e6).toFixed(0)} MB, ${((Date.now() - desde) / 1000).toFixed(0)} s`)
  }
  writeFileSync(join(sai, 'trecho.json'), JSON.stringify({ de, ate, quadros: quadros.length, segundos: t1 - t0, lingua: LINGUA, artes, cenas, cliques: jogada.filter(c => c.quadro >= de && c.quadro < ate).map(c => ({ ...c, quadro: c.quadro - de })), codec: 'H.264 sem perda (libx264rgb, qp 0, RGB)', medidas, sons: relato }, null, 1))
  console.log(`pronto em ${sai}, ${((Date.now() - comeco) / 1000).toFixed(0)} s`)
} catch (erro) { console.error(erro.message); for (const l of n.console.slice(-5)) console.error(l); process.exitCode = 1; codificador?.kill() } finally { await n.fechar(); servidor.close(); servidor.closeAllConnections() }
