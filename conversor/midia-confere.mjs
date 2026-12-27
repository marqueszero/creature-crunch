// Read the package back and compare it to the disc pixel by pixel and sample by sample.
//   node conversor/midia-confere.mjs [--manifesto <background checksums>] [--disco …] [--pacote …] [--amostras <directory>] [--processos 3]
import { pastaDaAventura, DISCO, PACOTE } from './pastas.mjs'
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { execFile } from 'node:child_process'
import { createHash } from 'node:crypto'
import { join } from 'node:path'
import { parseArgs } from 'node:util'
import { lerCena, nomesDasCenas, sonsDe } from './midia/disco.mjs'
import { alfaReto, pam } from './midia/folhas.mjs'
import { acertarBorda } from './midia/formatos.mjs'

const { values: op } = parseArgs({ options: {
  disco: { type: 'string', default: pastaDaAventura(DISCO) },
  manifesto: { type: 'string', default: join(import.meta.dirname, 'fundos-1996.sha256') },
  pacote: { type: 'string', default: PACOTE },
  amostras: { type: 'string' }, processos: { type: 'string', default: '3' },
  parte: { type: 'string', default: '1/1' }, // "2/3" checks just the second of three partitions so checks can run in parallel
} })
const [PARTE, PARTES] = op.parte.split('/').map(Number)
const AMOSTRAS = [ // scene and video for skin, highlights, edges and text coverage. An empty name selects the video with the most tracks
  ['Lab', 'WESLEY'], ['Lab', 'BRIAN'], ['Intro Sc.B'], ['Intro Sc.K'], ['Intro Drod Closeup'], ['Bathroom'], ['Foyer'],
  ['Game Room'], ['Kitchen'], ['Green House'], ['Pool'], ['Hall Closet', 'AIRPLANE'], ['Titles', 'TITLES'], ['Outro Sc.24'],
]
const abrir = (programa, args) => new Promise((ok, erro) => execFile(programa, args, { encoding: 'buffer', maxBuffer: 2 ** 28 },
  (e, saida, texto) => e ? erro(new Error(`${programa} ${args.join(' ')}: ${texto}`)) : ok(saida)))
async function abrirWebp(arquivo) {
  const b = await abrir('dwebp', ['-quiet', '-pam', arquivo, '-o', '-'])
  const fim = b.indexOf('ENDHDR\n') + 7, topo = b.toString('latin1', 0, fim)
  const v = k => Number(topo.match(new RegExp(`${k} (\\d+)`))[1])
  return { w: v('WIDTH'), h: v('HEIGHT'), canais: v('DEPTH'), pontos: b.subarray(fim) }
}
const erros = [], conta = { cenas: 0, fundos: 0, desenhos: 0, pecas: 0, clipes: 0, amostras: 0 }
const erra = t => { if (erros.push(t) <= 30) console.error('ERRO', t) }
const manifesto = new Map(readFileSync(op.manifesto, 'utf8').trim().split('\n').map(l => { const p = l.split('\t'); return [p[3].split('ADVENTURE[CRUNCH]/')[1], p[0]] }))
const pacote = JSON.parse(readFileSync(join(op.pacote, 'midia.json')))
if (op.amostras) mkdirSync(op.amostras, { recursive: true })

async function confereSom(base, sons, pcms) {
  const lista = Object.values(sons).flat()
  if (lista.length !== pcms.length) erra(`${base}: ${lista.length} clipes, disco ${pcms.length}`)
  for (const s of pcms) {
    const volta = await abrir('ffmpeg', ['-v', 'error', '-i', join(base, s.arquivo), '-f', 's16le', '-'])
    const ficha = lista.find(l => l.arquivo === s.arquivo)
    if (!volta.equals(s.pcm) || ficha?.taxa !== s.taxa || ficha.amostras * 2 !== s.pcm.length) erra(`som ${base}/${s.arquivo}`)
    conta.clipes++
  }
}

async function confereCena(nome) {
  const m = pacote.cenas[nome], d = lerCena(op.disco, nome), dir = join(op.pacote, 'cenas', m.pasta)
  // Omitting the 256-color files changes only empty keys in the package.
  const semVazias = v => JSON.stringify(Object.entries(v.videos).filter(e => e[1].length).sort())
  for (const k of ['pasta', 'largura', 'altura', 'folhas', 'desenhos', 'sons']) if (JSON.stringify(m[k]) !== JSON.stringify(d.midia[k])) erra(`${nome}: midia.json difere do disco em ${k}`)
  if (semVazias(m) !== semVazias(d.midia)) erra(`${nome}: midia.json difere do disco em videos`)
  const [fundo, ...folhas] = await Promise.all([m.fundo, ...m.folhas].map(a => abrirWebp(join(dir, a))))
  const rgb = Buffer.alloc(fundo.w * fundo.h * 3)
  for (let i = 0, o = 0; i < fundo.pontos.length; i += fundo.canais, o += 3) fundo.pontos.copy(rgb, o, i, i + 3)
  if (createHash('sha256').update(d.fundo.rgb).digest('hex') !== manifesto.get(d.fundo.arquivo)) erra(`${nome}: fundo difere do decodificador antigo`)
  if (!rgb.equals(acertarBorda(d.fundo))) erra(`${nome}: fundo do pacote difere do disco`)
  conta.fundos++
  const mascara = readFileSync(join(dir, 'mascara.bin'))
  const cru = d.pecas.map(p => Buffer.from(p.cru)), medida = {}
  d.pecas.forEach((p, n) => {
    alfaReto(p.cru, medida)
    const f = folhas[p.folha], passo = (p.w + 7) >> 3
    for (let y = 0; y < p.h; y++) {
      const o = ((p.sy + y) * f.w + p.sx) * 4
      if (f.canais !== 4 || f.pontos.compare(p.cru, y * p.w * 4, (y + 1) * p.w * 4, o, o + p.w * 4)) return erra(`${nome}: peça ${n} linha ${y}`)
      for (let x = 0; x < p.w; x++) if (!!(mascara[p.pos + y * passo + (x >> 3)] & 0x80 >> (x & 7)) !== cru[n][(y * p.w + x) * 4 + 3] > 0) return erra(`${nome}: máscara da peça ${n}`)
    }
  })
  conta.pecas += d.pecas.length; conta.desenhos += m.desenhos.length; conta.cenas++
  if (op.amostras) for (const [, qual] of AMOSTRAS.filter(a => a[0] === nome)) montar(nome, qual, m, rgb, folhas)
  await confereSom(dir, m.sons, d.pcms)
}

/** Composite the middle frame over the background using the browser's math and only the packaged data. */
function montar(nome, qual, m, rgb, folhas) {
  const secoes = v => m.videos[v].map((s, i) => [v, i, s])
  const candidatas = (qual ? secoes(qual) : Object.keys(m.videos).flatMap(secoes)).sort((a, b) => b[2].faixas.length - a[2].faixas.length || b[2].quadros - a[2].quadros)
  const [video, secao, s] = candidatas[0], quadro = s.quadros >> 1, tela = Buffer.from(rgb)
  for (const faixa of s.faixas.toReversed()) {
    let q = quadro, i = 0
    while (q >= faixa[i][1]) q -= faixa[i++][1]
    if (faixa[i][0] < 0) continue
    const [f, sx, sy, w, h, x, y] = m.desenhos[faixa[i][0]], folha = folhas[f]
    for (let j = Math.max(0, -y); j < Math.min(h, m.altura - y); j++) for (let k = Math.max(0, -x); k < Math.min(w, m.largura - x); k++) {
      const o = ((sy + j) * folha.w + sx + k) * 4, d = ((y + j) * m.largura + x + k) * 3, a = folha.pontos[o + 3] / 255
      for (let c = 0; c < 3; c++) tela[d + c] = Math.round(folha.pontos[o + c] * a + tela[d + c] * (1 - a))
    }
  }
  const arquivo = `${m.pasta}--${video.toLowerCase().replace(/[^a-z0-9]+/g, '-')}-s${secao}-q${quadro}.pam`
  writeFileSync(join(op.amostras, arquivo), pam(m.largura, m.altura, 3, tela)); conta.amostras++
}

const nomes = nomesDasCenas(op.disco)
const tarefas = nomes.filter((_, i) => i % PARTES === PARTE - 1).map(n => () => confereCena(n))
const sons = {}, pcms = []
sonsDe(readFileSync(join(op.disco, 'CRUNCH.AUDIO.AUTHOR')), 'CRUNCH', sons, pcms, new Set())
if (PARTE === 1) tarefas.push(() => confereSom(join(op.pacote, 'global'), pacote.global.sons, pcms))
if (Object.keys(pacote.cenas).length !== nomes.length) erra('número de cenas')
await Promise.all(Array.from({ length: Number(op.processos) }, async () => {
  for (let t; (t = tarefas.shift());) await t().catch(e => erra(e.message))
}))
console.log(JSON.stringify({ ...conta, erros: erros.length }))
process.exit(erros.length ? 1 : 0)
