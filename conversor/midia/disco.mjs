// Read scene media into memory (see docs/DESIGN.md), including the extra data needed to write the files.
import { readFileSync, readdirSync } from 'node:fs'
import { join } from 'node:path'
import { createHash } from 'node:crypto'
import { lerAudio, lerC6, lerCabecalhoDaCena, lerNomesDasCenas, lerPontos, lerVideo } from './formatos.mjs'
import { arrumar, bitsDaMascara } from './folhas.mjs'

const slug = s => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')
const chave = s => s.normalize('NFC').toUpperCase()

export const nomesDasCenas = disco => lerNomesDasCenas(readFileSync(join(disco, 'CRUNCH.ADVENTURE.AUTHOR')))

/** Clips from one AUDIO.AUTHOR file. Keep `pcm` separate so it stays out of the JSON. */
export function sonsDe(dados, nome, sons, pcms, usados) {
  let base = slug(nome)
  while (usados.has(base)) base += 'x'
  usados.add(base)
  sons[chave(nome)] = lerAudio(dados).map(({ taxa, amostras, pcm }, i) => {
    const arquivo = `som/${base}-${i}.flac`
    pcms.push({ arquivo, taxa, pcm })
    return { arquivo, taxa, amostras }
  })
}

/**
 * Read a whole scene. Return { midia, mascara, pecas, folhas, pcms, fundo, avisos, conta } (media, mask,
 * sprites, sheets, audio, background, warnings and counts).
 */
export function lerCena(disco, nome) {
  const dir = join(disco, `SCENARIO[${nome.toUpperCase()}]`)
  const arquivos = readdirSync(dir).filter(a => !a.startsWith('.')).sort()
  const ler = a => readFileSync(join(dir, a))
  const cabecalho = lerCabecalhoDaCena(ler(arquivos.find(a => a.endsWith('.SCENARIO.AUTHOR'))))
  if (cabecalho.nome !== nome) throw new Error(`${nome}: o arquivo diz «${cabecalho.nome}»`)
  const arquivoFundo = arquivos.find(a => chave(a) === chave(cabecalho.fundo) + '.RGB.C6')
  const fundo = { ...lerC6(ler(arquivoFundo)), arquivo: `SCENARIO[${nome.toUpperCase()}]/${arquivoFundo}` }

  const avisos = [], videos = {}, sons = {}, pcms = [], usados = new Set()
  const conta = { videos: 0, videosVazios: 0, secoes: 0, desenhosNoDisco: 0, clipes: 0, sons: 0, faixasEstendidas: 0 }
  const pecas = [], porPonto = new Map()          // store identical pixels once
  const desenhos = [], porLugar = new Map()       // same pixels at another position mean a different drawing that shares the sprite

  for (const a of arquivos) {
    if (a === arquivoFundo || /\.256\.|\.SCENARIO\./.test(a)) continue
    if (a.endsWith('.RGB.C6')) { avisos.push(`fundo sem uso no roteiro: ${a}`); continue }
    if (a.endsWith('.AUDIO.AUTHOR')) {
      const base = a.slice(0, -'.AUDIO.AUTHOR'.length)
      sonsDe(ler(a), base, sons, pcms, usados)
      conta.sons++; conta.clipes += sons[chave(base)].length
      continue
    }
    if (!a.endsWith('.VIDEO.RGB.AUTHOR')) { avisos.push(`arquivo desconhecido: ${a}`); continue }
    const base = a.slice(0, -'.VIDEO.RGB.AUTHOR'.length), b = ler(a)
    conta.videos++
    if (b.length === 0 || (b.length <= 5 && b.readUInt32LE(0) === 0)) { videos[chave(base)] = []; conta.videosVazios++; continue }
    const secoes = lerVideo(b)
    conta.secoes += secoes.length
    videos[chave(base)] = secoes.map(({ quadros, bandeiras, faixas }) => ({
      quadros, bandeiras,
      faixas: faixas.map(f => {
        const peca = f.desenhos.map(d => {
          const cru = lerPontos(b, d)
          const id = `${d.w}x${d.h}:` + createHash('sha1').update(cru).digest('hex')
          if (!porPonto.has(id)) { porPonto.set(id, pecas.length); pecas.push({ w: d.w, h: d.h, cru }) }
          conta.desenhosNoDisco++
          return porPonto.get(id)
        })
        const linha = []
        const poe = (n, duracao) => { const u = linha.at(-1); if (u && u[0] === n) u[1] += duracao; else linha.push([n, duracao]) }
        for (const i of f.itens) {
          if (i.desenho < 0) { poe(-1, i.duracao); continue }
          const lugar = `${peca[i.desenho]},${i.x},${i.y}`
          if (!porLugar.has(lugar)) { porLugar.set(lugar, desenhos.length); desenhos.push({ peca: peca[i.desenho], x: i.x, y: i.y }) }
          poe(porLugar.get(lugar), i.duracao)
        }
        // A track that ends before its section holds its last drawing. The per-frame rectangles on disc
        // confirm this in 13,301 frames with no exceptions.
        if (f.soma < quadros) { linha.at(-1)[1] += quadros - f.soma; conta.faixasEstendidas++ }
        return linha
      })
    }))
  }
  for (const a of arquivos) {
    const m = a.match(/^(.*)\.VIDEO\.256\.AUTHOR$/)
    if (m && !(chave(m[1]) in videos)) { videos[chave(m[1])] = []; avisos.push(`vídeo só em 256 cores, chave vazia: ${a}`) }
  }

  const folhas = arrumar(pecas)
  const mascaras = []
  let pos = 0
  for (const p of pecas) { const m = bitsDaMascara(p.cru, p.w, p.h); p.pos = pos; pos += m.length; mascaras.push(m) }
  const midia = {
    pasta: slug(nome), largura: fundo.largura, altura: fundo.altura, fundo: 'fundo.webp',
    folhas: folhas.map((_, i) => `a${i}.webp`),
    desenhos: desenhos.map(({ peca, x, y }) => { const p = pecas[peca]; return [p.folha, p.sx, p.sy, p.w, p.h, x, y, p.pos] }),
    videos, sons,
  }
  return { midia, mascara: Buffer.concat(mascaras), pecas, folhas, pcms, fundo, avisos, conta: { ...conta, pecas: pecas.length, desenhos: desenhos.length } }
}
