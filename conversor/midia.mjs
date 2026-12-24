// Converte a mídia do disco de 1996 no pacote do navegador (contrato em docs/pt/DESENHO.md).
//
//   node conversor/midia.mjs [--disco <ADVENTURE[CRUNCH]>] [--pacote <pasta>] [--temp <pasta>]
//        [--cenas "Lab,Titles"] [--so dados|imagens|fundos|som] [--processos 3]
//
// midia.json sai sempre com todas as cenas; --cenas e --so limitam os outros arquivos.
// Precisa de cwebp e ffmpeg no PATH.
import { pastaDaAventura, DISCO, PACOTE } from './pastas.mjs'
import { mkdirSync, readFileSync, renameSync, rmSync, statSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { parseArgs } from 'node:util'
import { lerCena, nomesDasCenas, sonsDe } from './midia/disco.mjs'
import { alfaReto, colar, pam } from './midia/folhas.mjs'
import { acertarBorda } from './midia/formatos.mjs'
import { criarFila, flac, gravar, rodar } from './midia/saida.mjs'

const { values: op } = parseArgs({ options: {
  disco: { type: 'string', default: pastaDaAventura(DISCO) },
  pacote: { type: 'string', default: PACOTE },
  temp: { type: 'string', default: join(tmpdir(), 'creature-crunch-midia') },
  cenas: { type: 'string' }, so: { type: 'string' }, processos: { type: 'string', default: '3' },
} })
if (op.so && !['dados', 'imagens', 'fundos', 'som'].includes(op.so)) throw new Error(`--so ${op.so}?`)
const quer = parte => !op.so || op.so === parte
const inicio = Date.now()

const { fila, todas } = criarFila(Math.max(1, Number(op.processos)))

let nTemp = 0
const webp = (destino, w, h, canais, dados) => fila(async () => {
  const cru = join(op.temp, `${process.pid}-${nTemp++}.pam`)
  writeFileSync(cru, pam(w, h, canais, dados))
  try {
    await rodar('cwebp', ['-quiet', '-lossless', '-exact', '-z', '7', cru, '-o', destino + '.tmp'])
    renameSync(destino + '.tmp', destino)
  } finally { rmSync(cru, { force: true }) }
})

statSync(op.disco)
mkdirSync(op.temp, { recursive: true })
mkdirSync(join(op.pacote, 'cenas'), { recursive: true })
const nomes = nomesDasCenas(op.disco)
const escolhidas = new Set(op.cenas ? op.cenas.split(',').map(s => s.trim()) : nomes)
for (const n of escolhidas) if (!nomes.includes(n)) throw new Error(`cena desconhecida: ${n}`)

const cenas = {}, soma = {}, avisos = [], medida = { mistura: 0, acimaDoAlfa: 0, erroVolta: 0, erroTela: 0 }
const pastas = new Set()

// Primeiro o que os outros esperam: midia.json inteiro e as máscaras.
for (const nome of nomes) {
  const c = lerCena(op.disco, nome)
  if (pastas.has(c.midia.pasta)) throw new Error(`pasta repetida: ${c.midia.pasta}`)
  pastas.add(c.midia.pasta)
  cenas[nome] = c.midia
  for (const [k, v] of Object.entries(c.conta)) soma[k] = (soma[k] ?? 0) + v
  avisos.push(...c.avisos.map(a => `${nome}: ${a}`))
  if (!escolhidas.has(nome)) continue
  const dir = join(op.pacote, 'cenas', c.midia.pasta)
  mkdirSync(join(dir, 'som'), { recursive: true })
  if (quer('dados')) gravar(join(dir, 'mascara.bin'), c.mascara)
}
const sonsGlobais = {}, pcmsGlobais = []
sonsDe(readFileSync(join(op.disco, 'CRUNCH.AUDIO.AUTHOR')), 'CRUNCH', sonsGlobais, pcmsGlobais, new Set())
soma.clipesGlobais = pcmsGlobais.length
if (quer('dados')) gravar(join(op.pacote, 'midia.json'), '{"cenas":{\n' +
  nomes.map(n => `${JSON.stringify(n)}:${JSON.stringify(cenas[n])}`).join(',\n') +
  `\n},\n"global":${JSON.stringify({ sons: sonsGlobais })}}\n`)
console.log(`dados: ${((Date.now() - inicio) / 1000).toFixed(1)} s`)

if (quer('imagens') || quer('fundos') || quer('som')) for (const nome of nomes) {
  if (!escolhidas.has(nome)) continue
  const { midia, pecas, folhas, pcms, fundo } = lerCena(op.disco, nome)
  const dir = join(op.pacote, 'cenas', midia.pasta)
  if (quer('imagens') || quer('fundos')) await webp(join(dir, 'fundo.webp'), fundo.largura, fundo.altura, 3, acertarBorda(fundo))
  if (quer('imagens')) {
    for (const p of pecas) alfaReto(p.cru, medida)
    for (const [i, f] of folhas.entries()) {
      const pontos = Buffer.alloc(f.w * f.h * 4)
      for (const p of pecas) if (p.folha === i) colar(pontos, f.w, p.cru, p)
      await webp(join(dir, midia.folhas[i]), f.w, f.h, 4, pontos)
    }
  }
  if (quer('som')) for (const s of pcms) await fila(() => flac(join(dir, s.arquivo), s))
  console.log(`${nome}: ${((Date.now() - inicio) / 1000).toFixed(0)} s`)
}
if (quer('som') && !op.cenas) {
  mkdirSync(join(op.pacote, 'global/som'), { recursive: true })
  for (const s of pcmsGlobais) await fila(() => flac(join(op.pacote, 'global', s.arquivo), s))
}
await Promise.all(todas)
console.log(JSON.stringify({ cenas: nomes.length, ...soma, medida, avisos, segundos: Math.round((Date.now() - inicio) / 1000) }, null, 1))
