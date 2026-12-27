// Load and release assets by scene. The engine queries the mask for pixel coverage.
import { vestirLingua } from '/web/lingua.js'
import { abrirArte } from '/web/arte.js'
const BASE = '/pacote/'
const json = nome => buscar(nome, r => r.json()), bruto = r => r.arrayBuffer()

// Versioned URLs allow caching on devices and intermediaries. Change the URL when the package changes.
let versao = ''
/** `ler` reads the required response data. Retry if the connection drops midway. */
async function buscar(nome, ler) {
  for (let vez = 0; ; vez++) {
    try {
      const r = await fetch(BASE + nome.split('/').map(encodeURIComponent).join('/') + versao)
      if (r.ok) return await ler(r)
      throw Object.assign(new Error(`${nome}: ${r.status}`), { final: r.status === 404 })
    } catch (erro) {
      if (erro.final || vez === 3) throw erro
      await new Promise(ok => setTimeout(ok, 400 * 2 ** vez))
    }
  }
}

export async function abrirPacote() {
  const [roteiroDaqui, midiaDaqui, cursores, redesenho] = await Promise.all([json('roteiro.json'), json('midia.json'), json('cursores.json'), abrirArte()])
  versao = await fetch(`${BASE}versao.json`).then(r => r.ok ? r.json() : null).then(v => v ? `?v=${v}` : '', () => '')
  let roteiro = roteiroDaqui, midia = midiaDaqui, lingua = 'pt', arte = '1996'
  // Decode at the original rate to halve memory use. The audio device resamples during playback.
  const decodificador = new OfflineAudioContext(1, 1, 22050)
  const cenas = new Map() // name → { pronta, mascara, vista, outra } (ready, mask, current view, alternate view)
  const sons = new Map()  // path → Promise<AudioBuffer>

  const caminhoSom = (cena, arquivo) => (cena === null ? 'global/' : `cenas/${midia.cenas[cena].pasta}/`) + arquivo
  const emBlob = nome => buscar(nome, r => r.blob()), abrirImagem = blob => redesenho ? redesenho.folha(blob) : createImageBitmap(blob, { premultiplyAlpha: 'premultiply', colorSpaceConversion: 'none' })

  // Decoding all shared sounds takes over 70 MB, yet the game uses about 3 at once. Fetch and decode when
  // playback is predicted, up to 12 s ahead. After playback retain only the compressed
  // file, a tenth of the size.
  const comprimidos = new Map() // path → Promise<ArrayBuffer> for shared sounds only
  function guardarComprimido(caminho, geral) { const p = buscar(caminho, bruto); if (geral) comprimidos.set(caminho, p); return p }
  /** Release shared sounds outside this [scene, file] set. The audio device keeps its own copy during playback. */
  function fecharSons(servem) {
    const ficam = new Set(servem.filter(([cena]) => cena === null).map(([, arquivo]) => caminhoSom(null, arquivo)))
    for (const [caminho, p] of sons) if (caminho.startsWith('global/') && p.pronto && !ficam.has(caminho)) sons.delete(caminho)
  }

  function som(cena, arquivo) {
    const caminho = caminhoSom(cena, arquivo)
    if (!sons.has(caminho)) {
      const p = (comprimidos.get(caminho) ?? guardarComprimido(caminho, cena === null)).then(b => decodificador.decodeAudioData(cena === null ? b.slice(0) : b)) // decoding consumes the bytes
      p.then(b => { p.pronto = b }, () => { if (sons.get(caminho) === p) sons.delete(caminho); comprimidos.delete(caminho) })
      sons.set(caminho, p)
    }
    return sons.get(caminho)
  }

  const sonsDaCena = nome => Object.values(midia.cenas[nome].sons).flat().filter(s => s.arquivo)
  const sonsGerais = () => Object.values(midia.global.sons).flat().filter(s => s.arquivo)
  // Change dialogue language. Reuse images and masks, fetching only audio again for loaded scenes.
  async function falar(qual) {
    if (qual === lingua) return
    const outra = qual === 'pt' ? null : await json(`idiomas/${qual}.json`)
    ;({ roteiro, midia } = outra ? vestirLingua({ roteiro: roteiroDaqui, midia: midiaDaqui }, outra) : { roteiro: roteiroDaqui, midia: midiaDaqui })
    lingua = qual
    const abertas = [...cenas.keys()], servem = new Set(sonsGerais().map(s => caminhoSom(null, s.arquivo)))
    for (const nome of abertas) for (const s of sonsDaCena(nome)) servem.add(caminhoSom(nome, s.arquivo))
    for (const mapa of [sons, comprimidos]) for (const caminho of mapa.keys()) if (!servem.has(caminho)) mapa.delete(caminho)
    await Promise.allSettled(abertas.flatMap(nome => sonsDaCena(nome).map(s => som(nome, s.arquivo)))) // retry missing sounds at playback
  }

  let oQueVem = () => [[], [], null] // the page predicts initial drawings, groups of later drawings and expected sounds per scene. Null means unknown, so fetch all.
  // A scene view holds original { arte, folhas, fundo } (art, sheets, background) or compressed
  // redrawn { arte, nova } art.
  // Keep the alternate original view `fechada` (files only) when needed. A decoded room can exceed 70 MB.
  async function vista(nome, qual, fechada) {
    const m = midia.cenas[nome], raiz = `cenas/${m.pasta}/`
    if (qual !== '1996' && redesenho?.tem(nome)) {
      try { return { arte: qual, nova: await redesenho.preparar(nome, qual, oQueVem(nome)) } } catch (erro) { if (erro.largada) throw erro; console.warn(`${nome} segue com a arte de 1996:`, erro) }
    }
    const v = { nome, arte: qual, fundo: null, folhas: null, arquivos: await Promise.all([m.fundo, ...m.folhas].map(f => f && emBlob(raiz + f))) }
    if (!fechada) await abrirFolhas(v)
    return v
  }
  let ritmo = Infinity // milliseconds per million sheet pixels on this device, unknown until the first decode
  /** estimate each room's sheet megapixels from the farthest drawing on each sheet */
  function pontosDas(nome) {
    const fim = midia.cenas[nome].folhas.map(() => [0, 0])
    for (const d of midia.cenas[nome].desenhos) if (d) { const f = fim[d[0]]; if (f) { f[0] = Math.max(f[0], d[1] + d[3]); f[1] = Math.max(f[1], d[2] + d[4]) } }
    return fim.reduce((n, [w, h]) => n + w * h, 0) / 1e6
  }
  const RAPIDO = 250 // milliseconds, less than the time it takes to reach the button
  const abreRapido = nome => pontosDas(nome) * ritmo < RAPIDO
  function abrirFolhas(v) {
    if (v.nova || v.folhas) return null
    return v.abrindo ??= (async () => {
      const t = performance.now(), [fundo, ...folhas] = await Promise.all(v.arquivos.map(b => b && abrirImagem(b)))
      v.abrindo = null
      if (v.largada) { fundo?.close(); for (const f of folhas) f.close(); return }
      Object.assign(v, { fundo, folhas }); ritmo = (performance.now() - t) / Math.max(.3, pontosDas(v.nome))
    })().catch(erro => { v.abrindo = null; throw erro })
  }
  const fecharFolhas = v => { v.fundo?.close(); v.folhas?.forEach(f => f.close()); v.fundo = v.folhas = null }
  function fechar(v) { if (v.nova) redesenho.soltar(v.nova); else { v.largada = true; fecharFolhas(v) } }
  /** Decode visible rooms' original sheets as the pointer approaches the art button so the switch is immediate. */
  const folhear = nomes => { for (const nome of nomes) { const v = cenas.get(nome)?.outra; if (v) abrirFolhas(v)?.catch(erro => console.warn(nome, erro)) } }
  /** Away from the button, release unused sheets back to compressed files unless this device decodes slowly. */
  function guardarFolhas() { for (const { outra: v } of cenas.values()) if (v?.folhas && abreRapido(v.nome)) fecharFolhas(v) }

  function preparar(nome) {
    let c = cenas.get(nome)
    if (c) return c.pronta && c.vista.arte !== arte ? vestir(nome, c) : c.carga
    const m = midia.cenas[nome]
    if (!m) return Promise.reject(new Error(`cena sem mídia: ${nome}`))
    c = { pronta: false }
    const qual = arte
    // Prioritize predicted sounds at room entry. Fetch click-dependent sounds immediately afterward.
    const logo = oQueVem(nome)[2], sonsDela = sonsDaCena(nome), outros = logo ? sonsDela.filter(s => !logo.has(s.arquivo)) : []
    c.carga = Promise.all([
      vista(nome, qual),
      buscar(`cenas/${m.pasta}/mascara.bin`, bruto),
      Promise.all(sonsDela.filter(s => !outros.includes(s)).map(s => som(nome, s.arquivo))),
    ]).then(async ([v, mascara]) => {
      Object.assign(c, { vista: v, mascara: new Uint8Array(mascara) })
      c.pronta = true; c.seguindo = v.nova?.seguir()
      if (v.arte !== arte) await vestir(nome, c) // art changed during the scene download
    }).catch(erro => { cenas.delete(nome); throw erro })
    const falta = [...outros], sonsAtras = async () => { for (let s; (s = falta.shift());) if (cenas.get(nome) === c) await som(nome, s.arquivo).catch(e => console.warn(e)) }
    c.carga.then(() => c.seguindo).then(() => { for (let k = 0; k < 4; k++) sonsAtras() }, () => {})
    cenas.set(nome, c)
    return c.carga
  }
  /**
   * Keep the alternate art alongside the current view for same-frame switching. `semPressa` (low priority)
   * waits for the active art to finish downloading.
   */
  async function trazer(nome, qual, semPressa) {
    const c = cenas.get(nome)
    if (!c || (semPressa && redesenho?.baixando(c.vista?.nova))) return
    if (!c.pronta) { await c.carga; if (!c.pronta) return }
    if (c.vista.arte === qual) return
    if (c.outra?.arte === qual) return void (semPressa || await abrirFolhas(c.outra))
    if (c.vindo?.qual !== qual) {
      const vindo = c.vindo = { qual }
      vindo.p = vista(nome, qual, semPressa && abreRapido(nome)).then(v => {
        if (cenas.get(nome) !== c || c.vindo !== vindo) return fechar(v)
        v.nova?.seguir()
        c.vindo = null; if (c.outra) fechar(c.outra); c.outra = v
      }, erro => { if (c.vindo === vindo) c.vindo = null; if (!erro.largada || cenas.get(nome) === c) throw erro }) // scene left during the download
    }
    await c.vindo.p
    if (!semPressa && c.outra?.arte === qual) await abrirFolhas(c.outra) // still compressed
  }
  const virar = c => { [c.vista, c.outra] = [c.outra, c.vista] }
  /** Switch to the selected art while keeping the current view visible until its replacement arrives. */
  async function vestir(nome, c) {
    while (cenas.get(nome) === c && c.vista.arte !== arte) {
      const qual = arte
      await trazer(nome, qual)
      if (arte === qual && c.outra?.arte === qual) virar(c)
    }
  }
  /** Switch ready scenes immediately and update the rest in the background. */
  function trocarArte(qual) {
    if (qual === arte) return
    arte = qual
    for (const [nome, c] of cenas) if (c.pronta && c.vista.arte !== qual) c.outra?.arte === qual && (c.outra.nova || c.outra.folhas) ? virar(c) : vestir(nome, c).catch(erro => console.warn(nome, erro))
  }

  return {
    get roteiro() { return roteiro }, get midia() { return midia }, get lingua() { return lingua }, get arte() { return arte },
    cursores, preparar, som, falar, fecharSons, folhear, guardarFolhas, redesenho, trazer, trocarArte,
    vista: nome => cenas.get(nome)?.vista,
    outra: nome => cenas.get(nome)?.outra,
    set oQueVem(f) { oQueVem = f },
    pronta: nome => { const c = cenas.get(nome); return c?.pronta === true && c.vista.arte === arte },
    somPronto: (cena, arquivo) => sons.get(caminhoSom(cena, arquivo))?.pronto,
    cobre(nome, desenho, x, y) {
      const [, , , w, h, dx, dy, pos] = midia.cenas[nome].desenhos[desenho]
      const cx = x - dx, cy = y - dy
      if (cx < 0 || cy < 0 || cx >= w || cy >= h) return false
      const mascara = cenas.get(nome)?.mascara
      return !!mascara && (mascara[pos + cy * ((w + 7) >> 3) + (cx >> 3)] & (0x80 >> (cx & 7))) !== 0
    },
    // Keep only requested scenes, visible one first, so memory stays bounded throughout the game.
    soltar(manter) {
      redesenho?.esperadas(manter)
      for (const [nome, c] of cenas) {
        if (manter.has(nome) || !c.pronta) continue
        fechar(c.vista); if (c.outra) fechar(c.outra)
        for (const s of sonsDaCena(nome)) sons.delete(caminhoSom(nome, s.arquivo))
        cenas.delete(nome)
      }
    },
  }
}
