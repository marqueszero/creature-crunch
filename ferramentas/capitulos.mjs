// Build chapter data from the package, the 1996 playthrough and capitulos.json (hand-picked
// names, order and thumbnails).
//   node ferramentas/capitulos.mjs             Rebuild states and changed thumbnails.
//   node ferramentas/capitulos.mjs --confere   Check stored data against the current engine without writing.
//   node ferramentas/capitulos.mjs --fotos     Also regenerate every thumbnail.
// CAPITULOS sets the output directory outside Git. Use redrawn art when available, otherwise 1996 art.
//   lista.json     { motor, capitulos: [{ id, pt, en, cena, luz, momentos: [{ id, pt, en, cena, clique?, vem? }] }] }
//   e/<id>.json    Engine state in save format.
//   m/<id>.webp    Thumbnail (800×600 for chapters, 320×240 for moments).
import { spawn } from 'node:child_process'
import { createHash } from 'node:crypto'
import { existsSync, mkdirSync, readdirSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { parseArgs } from 'node:util'
import { criarJogo } from '../motor/jogo.js'
import { VERSAO } from '../motor/estado.js'
import { abrirPacote, DADOS, json, PASTA } from '../teste/pacote.mjs'
import { abrir } from '../teste/navegador.mjs'
import { anda, atender, pontosDaPartida, refazer } from './momentos-acha.mjs'

export const SAIDA = process.env.CAPITULOS ?? join(DADOS, 'capitulos')
const ANTES = 12 // half a second in the room before the click that triggers the moment
const resumo = t => createHash('sha1').update(t).digest('hex').slice(0, 10)

/**
 * Everything except images. Return lista (index), estados (ID to state text) and fotos (ID to { estado, chave,
 * w, h } for state, key and dimensions).
 */
export function montar(pacote = abrirPacote(PASTA, 'pt')) {
  const escrito = json(import.meta.dirname, 'capitulos.json'), estados = new Map(), fotos = new Map()
  const fotografar = (id, jogo, w, corte = [0, 0, 640, 480]) => { const estado = JSON.stringify(jogo.salvar()); fotos.set(id, { estado, w, h: w * .75, corte, chave: resumo(JSON.stringify([jogo.quadro().fundo, jogo.quadro().camadas, w, corte])) }) }

  // Build all chapters in one pass through the playthrough.
  const { semente, cliques } = json(import.meta.dirname, '../teste/partida-1996.json'), j = criarJogo({ ...pacote, semente })
  const naPartida = [...escrito.capitulos, ...escrito.momentos.filter(m => m.r.q !== undefined).map(m => ({ ...m, quadro: m.r.q }))], cenaDe = new Map()
  const entra = Map.groupBy(naPartida, c => c.quadro), foto = Map.groupBy(naPartida, c => c.quadro + c.foto)
  j.iniciar(); atender(j)
  for (let c = 0; !j.fim(); anda(j)) {
    const { quadros, cena } = j.estado()
    for (const cap of entra.get(quadros) ?? []) {
      if (cap.cena && cap.cena !== cena) throw new Error(`capítulo ${cap.id}: no quadro ${quadros} a cena é ${cena}, devia ser ${cap.cena}`)
      estados.set(cap.id, JSON.stringify(j.salvar())); cenaDe.set(cap.id, cena)
    }
    for (const f of foto.get(quadros) ?? []) fotografar(f.id, j, f.r ? 320 : 800, f.corte)
    while (cliques[c]?.quadro === quadros) { j.ponteiro(cliques[c++]); atender(j) }
  }

  const pontos = pontosDaPartida(pacote), momentos = new Map(escrito.capitulos.map(c => [c.id, []]))
  for (const m of escrito.momentos) {
    if (m.r.q !== undefined) { momentos.get(m.em).push({ id: m.id, pt: m.pt, en: m.en, cena: cenaDe.get(m.id) }); continue } // intro and ending entries each use one point in the playthrough
    // `de` sets the start frame, defaulting to half a second before the click. `foto` offsets the thumbnail
    // in frames from that start.
    const ultimo = m.r.h.at(-1), jogo = refazer(pacote, pontos, m.r, m.de ?? Math.max(pontos[m.r.i].quadro, m.r.h.at(-2)?.[0] ?? 0, ultimo[0] - ANTES)), comeco = jogo.estado().quadros
    const clique = ultimo && ultimo[0] >= comeco ? ultimo.slice(0, 4) : null, cena = jogo.quadro().cena, vem = new Set()
    estados.set(m.id, JSON.stringify(jogo.salvar()))
    for (let q = 0; q <= m.foto; q++) {
      if (clique?.[0] === jogo.estado().quadros) { jogo.ponteiro({ x: clique[1], y: clique[2], botao: clique[3] === 'd' ? 'direito' : 'esquerdo' }); atender(jogo) }
      if (jogo.quadro().cena !== cena) vem.add(jogo.quadro().cena)
      if (q === m.foto) fotografar(m.id, jogo, 320, m.corte); else anda(jogo)
    }
    momentos.get(m.em).push({ id: m.id, pt: m.pt, en: m.en, cena, ...clique && { clique }, ...vem.size && { vem: [...vem] } })
  }
  const lista = { motor: VERSAO, capitulos: escrito.capitulos.map(({ id, pt, en, cena }) => ({ id, pt, en, cena, momentos: momentos.get(id) })) }
  return { lista, estados, fotos }
}

const gravar = (f, dados) => { writeFileSync(f + '.novo', dados); renameSync(f + '.novo', f) }

/** Describe stale files in the directory. An empty result means everything is current. */
export function conferir(pasta = SAIDA, { lista, estados, fotos } = montar()) {
  const saida = [], ler = f => existsSync(join(pasta, f)) ? readFileSync(join(pasta, f), 'utf8') : null, gravada = JSON.parse(ler('lista.json') ?? 'null')
  if (!gravada) return ['não há lista.json']
  const semLuz = l => JSON.stringify({ ...l, capitulos: l.capitulos.map(({ luz, ...c }) => c) })
  if (semLuz(gravada) !== semLuz(lista)) saida.push(gravada.motor === lista.motor ? 'lista.json não é a de hoje' : `feitos com o motor ${gravada.motor}; o de hoje é o ${lista.motor}`)
  for (const [id, e] of estados) if (ler(`e/${id}.json`) !== e) saida.push(`estado velho: ${id}`)
  const chaves = JSON.parse(ler('.fotos.json') ?? '{}')
  for (const [id, f] of fotos) if (chaves[id] !== f.chave || !existsSync(join(pasta, `m/${id}.webp`))) saida.push(`imagem velha: ${id}`)
  return saida
}

async function fotografarTudo(fotos, pasta, juntos = 5) {
  const servidor = spawn(process.execPath, [join(import.meta.dirname, '../teste/servir.mjs'), '0'], { stdio: ['ignore', 'pipe', 'inherit'] })
  const url = await new Promise(ok => servidor.stdout.once('data', d => ok(String(d).trim()))), fila = [...fotos]
  const luzes = {}
  try {
    await Promise.all(Array.from({ length: Math.min(juntos, fila.length) }, async () => {
      const n = await abrir(`${url}?depurar&arte=p`)
      try {
        await n.jogar()
        await n.js('som.parar().then(() => { som.seguir = async () => {} })')
        for (let t; (t = fila.shift());) {
          const [id, { estado, w, h, corte }] = t
          const [foto, luz] = await n.js(`(async () => {
            jogo.restaurar(${JSON.stringify(estado)}); await pagina.garantirCenas()
            for (let t = 0; ; t++) { pagina.desenhar(); if (pagina.quadroNaTela()) break; if (t > 1500) throw new Error('a imagem não veio: ${id}'); await new Promise(ok => setTimeout(ok, 10)) }
            const c = document.createElement('canvas'), p = c.getContext('2d'); p.imageSmoothingQuality = 'high'
            const tirar = (w, h, q) => { c.width = w; c.height = h; p.imageSmoothingQuality = 'high'; const e = palco.width / 640, [x, y, l, a] = ${JSON.stringify(corte)}; p.drawImage(palco, x * e, y * e, l * e, a * e, 0, 0, w, h); return c.toDataURL('image/webp', q) }
            return [tirar(${w}, ${h}, .82), tirar(16, 12, .6)] })()`)
          gravar(join(pasta, `m/${id}.webp`), Buffer.from(foto.split(',')[1], 'base64')); luzes[id] = luz
        }
      } finally { await n.fechar() }
    }))
  } finally { servidor.kill() }
  return luzes
}

if (process.argv[1] === import.meta.filename) {
  const { values: op } = parseArgs({ options: { confere: { type: 'boolean' }, fotos: { type: 'boolean' } } })
  const comeco = Date.now(), tudo = montar(), { lista, estados, fotos } = tudo
  const conta = `${lista.capitulos.length} capítulos, ${lista.capitulos.reduce((n, c) => n + c.momentos.length, 0)} momentos`
  if (op.confere) {
    const velho = conferir(SAIDA, tudo)
    console.log(velho.length ? velho.slice(0, 20).join('\n') + `\n${velho.length} velhos: node ferramentas/capitulos.mjs` : `em dia: ${conta}`)
    process.exit(velho.length ? 1 : 0)
  }
  for (const d of ['e', 'm']) mkdirSync(join(SAIDA, d), { recursive: true })
  const ler = f => { try { return json(SAIDA, f) } catch { return null } }
  const antes = ler('.fotos.json') ?? {}, luzes = Object.fromEntries((ler('lista.json')?.capitulos ?? []).map(c => [c.id, c.luz]))
  const faltam = new Map([...fotos].filter(([id, f]) => op.fotos || antes[id] !== f.chave || !existsSync(join(SAIDA, `m/${id}.webp`))))
  Object.assign(luzes, faltam.size ? await fotografarTudo(faltam, SAIDA) : {})
  for (const [id, e] of estados) gravar(join(SAIDA, `e/${id}.json`), e)
  for (const c of lista.capitulos) c.luz = luzes[c.id]
  gravar(join(SAIDA, 'lista.json'), JSON.stringify(lista))
  gravar(join(SAIDA, '.fotos.json'), JSON.stringify(Object.fromEntries([...fotos].map(([id, f]) => [id, f.chave]))))
  for (const [d, fim] of [['e', '.json'], ['m', '.webp']]) for (const f of readdirSync(join(SAIDA, d))) if (!estados.has(f.replace(fim, ''))) rmSync(join(SAIDA, d, f)) // moment removed from the list
  console.log(`${conta}, ${faltam.size} imagens novas, ${((Date.now() - comeco) / 1000).toFixed(0)} s em ${SAIDA}`)
}
