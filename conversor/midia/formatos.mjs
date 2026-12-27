// Read the three media formats on the 1996 disc. C6 holds backgrounds, VIDEO.AUTHOR animation and
// AUDIO.AUTHOR sound.
// Report the offset of any format violation and let the caller decide how to handle it.

const FORA = 0x7fffffff // empty rectangle on disc with left and top at their maximum and right and bottom at zero

function exige(certo, texto) { if (!certo) throw new Error(texto) }

/** Read a true-color C6 background. Return width, height and RGB as { largura, altura, rgb }. */
export function lerC6(b) {
  exige(b[0] === 1 && b[1] === 1 && b[2] === 8, `C6: cabeçalho ${b[0]}/${b[1]}/${b[2]} não é o RGB`)
  const largura = b.readUInt32LE(3), altura = b.readUInt32LE(7), tabela = 34
  const rgb = Buffer.alloc(largura * altura * 3)
  for (let y = 0; y < altura; y++) {
    let p = b.readUInt32LE(tabela + y * 4)
    const fim = y + 1 < altura ? b.readUInt32LE(tabela + y * 4 + 4) : b.length
    exige(p >= tabela + altura * 4 && p <= fim && fim <= b.length, `C6: linha ${y} fora do arquivo`)
    let d = y * largura * 3
    const dFim = d + largura * 3
    while (p < fim && d < dFim) {
      const controle = b[p++]
      let n = controle & 0x3f
      if (controle & 0x40) n = (n << 8) | b[p++]
      n++
      exige(d + n * 3 <= dFim, `C6: linha ${y} passa da largura`)
      const repete = controle & 0x80
      exige(p + (repete ? 3 : n * 3) <= fim, `C6: linha ${y} truncada`)
      for (let i = 0; i < n; i++, d += 3) {
        rgb[d] = b[p + 2]; rgb[d + 1] = b[p + 1]; rgb[d + 2] = b[p] // stored as BGR
        if (!repete) p += 3
      }
      if (repete) p += 3
    }
    exige(d === dFim, `C6: linha ${y} incompleta`)
  }
  return { largura, altura, rgb }
}

/**
 * VIDEO.RGB.AUTHOR → [{ quadros, bandeiras, faixas: [{ nome, itens, desenhos }] }]. Frames, flags and tracks
 * in front-to-back order. Each track has a name, entries and drawings.
 */
export function lerVideo(b) {
  let p = 0
  const u8 = () => b[p++]
  const u16 = () => { const v = b.readUInt16LE(p); p += 2; return v }
  const u32 = () => { const v = b.readUInt32LE(p); p += 4; return v }
  const i32 = () => { const v = b.readInt32LE(p); p += 4; return v }
  const texto = () => { const n = u16(); const s = b.toString('latin1', p, p + n); p += n; return s }
  const retangulo = () => [i32(), i32(), i32(), i32()]
  const vazio = r => r[0] === FORA && r[1] === FORA && r[2] === 0 && r[3] === 0

  const total = u32()
  exige(total > 0 && total <= 4096, `VIDEO: ${total} seções`)
  exige(u8() === 1, 'VIDEO: versão do arquivo')
  const inicioDeclarado = u32()
  const inicios = Array.from({ length: total - 1 }, u32)
  exige(inicioDeclarado === p, 'VIDEO: tamanho do cabeçalho')
  inicios.unshift(p)

  return inicios.map((inicio, s) => {
    const fimSecao = s + 1 < total ? inicios[s + 1] : b.length
    exige(inicio < fimSecao && fimSecao <= b.length, `VIDEO: seção ${s} fora de ordem`)
    p = inicio
    exige(u8() === 1 && u32() === 0, `VIDEO: seção ${s}, versão`)
    const nFaixas = u32()
    exige(nFaixas > 0 && nFaixas <= 4096, `VIDEO: seção ${s}, ${nFaixas} faixas`)
    exige(u8() === 1 && u32() === 0, `VIDEO: seção ${s}, versão da geometria`)
    const quadros = u32()
    exige(quadros > 0 && quadros <= 1e6, `VIDEO: seção ${s}, ${quadros} quadros`)
    p += quadros * 20
    exige(u32() === quadros, `VIDEO: seção ${s}, 2ª geometria`)
    p += quadros * 20
    exige(u32() === quadros, `VIDEO: seção ${s}, bandeiras`)
    const bandeiras = []
    for (let q = 0; q < quadros; q++) { const v = u32(); if (v) bandeiras.push([q, v]) }
    const pos = Array.from({ length: nFaixas }, u32)
    exige(pos[0] === p, `VIDEO: seção ${s}, início das faixas`)

    const faixas = pos.map((ini, f) => {
      const fim = f + 1 < nFaixas ? pos[f + 1] : fimSecao
      const onde = `VIDEO: seção ${s} faixa ${f}`
      exige(ini < fim && fim <= fimSecao, `${onde} fora de ordem`)
      p = ini
      const nDesenhos = u32()
      exige(nDesenhos > 0 && u8() === 1, `${onde}, cabeçalho`)
      texto(); texto() // authoring application and scene
      const nome = texto()
      const nItens = u32()
      exige(nItens > 0 && u8() === 1, `${onde}, linha do tempo`)
      const itens = []
      let soma = 0
      for (let i = 0; i < nItens; i++) {
        exige(u8() === 1, `${onde} item ${i}, versão`)
        const r = retangulo(), desenho = u16(), duracao = u16()
        exige(duracao > 0 && (soma += duracao) <= quadros, `${onde} item ${i}, duração`)
        if (desenho === 0xffff) {
          exige(vazio(r), `${onde} item ${i}, vazio com lugar`)
          itens.push({ desenho: -1, x: 0, y: 0, duracao })
        } else {
          exige(desenho < nDesenhos, `${onde} item ${i}, desenho ${desenho}`)
          itens.push({ desenho, x: r[0], y: r[1], w: r[2] - r[0] + 1, h: r[3] - r[1] + 1, duracao })
        }
      }
      const nRotulos = u32()
      exige(nRotulos === 0 || nRotulos === nDesenhos, `${onde}, ${nRotulos} rótulos`)
      for (let i = 0; i < nRotulos; i++) texto()
      const desenhos = []
      for (let i = 0; i < nDesenhos; i++) {
        exige(p + 38 <= fim && b[p] === 1 && b[p + 1] === 5 && b[p + 2] === 8 && b[p + 29] === 1, `${onde} desenho ${i}, cabeçalho`)
        const [x0, y0, x1, y1] = [13, 17, 21, 25].map(k => b.readInt32LE(p + k))
        const tamanho = b.readUInt32LE(p + 34), dados = p + 38
        exige(x0 <= x1 && y0 <= y1 && dados + tamanho <= fim, `${onde} desenho ${i}, limites`)
        desenhos.push({ w: x1 - x0 + 1, h: y1 - y0 + 1, palcoL: b.readUInt32LE(p + 3), palcoA: b.readUInt32LE(p + 7), dados, tamanho })
        p = dados + tamanho
      }
      exige(p === fim, `${onde}, sobram ${fim - p} bytes`)
      for (const i of itens) if (i.desenho >= 0) {
        const d = desenhos[i.desenho]
        exige(d.w === i.w && d.h === i.h, `${onde}, item ${i.w}x${i.h} com desenho ${d.w}x${d.h}`)
      }
      return { nome, itens, desenhos, soma }
    })
    return { quadros, bandeiras, faixas }
  })
}

/**
 * Each drawing has an opaque BGR plane and a blending plane with [alpha, B, G, R] premultiplied by alpha.
 * Return both as premultiplied RGBA in `cru` (raw), preserving the disc values.
 */
export function lerPontos(b, { w, h, dados, tamanho }) {
  const cru = Buffer.alloc(w * h * 4), fim = dados + tamanho
  let p = dados
  for (const plano of [0, 1]) {
    const passo = plano ? 4 : 3
    const linhas = []
    for (let y = 0; y < h; y++, p += 2) linhas.push(b.readUInt16LE(p))
    for (let y = 0; y < h; y++) {
      const fimLinha = p + linhas[y]
      exige(fimLinha <= fim, `desenho: plano ${plano} linha ${y} fora do arquivo`)
      let x = 0
      while (p < fimLinha) {
        const pula = b[p++]
        let n = b[p++], repete = false
        if (!plano && n === 1) { n = b.readUInt16LE(p); p += 2; repete = true }
        exige(pula % passo === 0 && n % passo === 0, `desenho: plano ${plano} linha ${y} desalinhada`)
        x += pula / passo
        n /= passo
        exige(x + n <= w && p + (repete ? 3 : n * passo) <= fimLinha, `desenho: plano ${plano} linha ${y} passa do fim`)
        for (let i = 0, d = (y * w + x) * 4; i < n; i++, d += 4) {
          exige(cru.readUInt32LE(d) === 0, `desenho: planos sobrepostos na linha ${y}`)
          if (plano) { cru[d] = b[p + 3]; cru[d + 1] = b[p + 2]; cru[d + 2] = b[p + 1]; cru[d + 3] = b[p] }
          else { cru[d] = b[p + 2]; cru[d + 1] = b[p + 1]; cru[d + 2] = b[p]; cru[d + 3] = 255 }
          if (!repete) p += passo
        }
        if (repete) p += 3
        x += n
      }
    }
  }
  exige(p === fim, `desenho: sobram ${fim - p} bytes`)
  return cru
}

/**
 * AUDIO.AUTHOR → [{ taxa, amostras, pcm }] (rate, sample count and PCM). A zero-byte
 * placeholder gives an empty list.
 */
export function lerAudio(b) {
  if (!b.length) return []
  const total = b.readUInt32LE(0)
  exige(b[4] === 1, 'AUDIO: versão')
  const pos = Array.from({ length: total }, (_, i) => b.readUInt32LE(5 + i * 4))
  exige(total ? pos[0] === 5 + total * 4 : b.length === 5, 'AUDIO: tabela')
  return pos.map((o, i) => {
    const fim = i + 1 < total ? pos[i + 1] : b.length
    exige(b[o] === 1 && b.readUInt16LE(o + 1) === 1, `AUDIO: clipe ${i} não é PCM`)
    const canais = b.readUInt16LE(o + 3), taxa = b.readUInt32LE(o + 5), bits = b.readUInt16LE(o + 15)
    exige(canais === 1 && bits === 16, `AUDIO: clipe ${i} com ${canais} canais e ${bits} bits`)
    const n = b.readUInt32LE(o + 19)
    exige(n % 2 === 0 && o + 23 + n === fim, `AUDIO: clipe ${i}, tamanho`)
    return { taxa, amostras: n / 2, pcm: b.subarray(o + 23, fim) }
  })
}

/** CRUNCH.ADVENTURE.AUTHOR gives the scene names exactly as the script spells them. */
export function lerNomesDasCenas(b) {
  let p = 1
  const texto = () => { const n = b[p++]; const s = b.toString('latin1', p, p + n); p += n; return s }
  texto(); p += 20; texto(); p += 8
  const n = b.readUInt16LE(p); p += 2
  return Array.from({ length: n }, texto)
}

/** Read the scene and background names from *.SCENARIO.AUTHOR. */
export function lerCabecalhoDaCena(b) {
  let p = 1
  const texto = () => { const n = b[p++]; const s = b.toString('latin1', p, p + n); p += n; return s }
  exige(b[0] === 1, 'SCENARIO: versão')
  const nome = texto(); texto(); p++
  return { nome, fundo: texto() }
}

/**
 * About 30 backgrounds have red and blue swapped in the first or last column, leaving a one-pixel stripe. Copy
 * the adjacent column if swapping back makes the colors a closer match.
 */
export function acertarBorda({ largura, altura, rgb }) {
  const certo = Buffer.from(rgb)
  for (const [x, vizinha] of [[0, 1], [largura - 1, largura - 2]]) {
    let direto = 0, trocado = 0
    for (let y = 0; y < altura; y++) {
      const a = (y * largura + x) * 3, b = (y * largura + vizinha) * 3
      direto += Math.abs(rgb[a] - rgb[b]) + Math.abs(rgb[a + 2] - rgb[b + 2])
      trocado += Math.abs(rgb[a + 2] - rgb[b]) + Math.abs(rgb[a] - rgb[b + 2])
    }
    if (trocado < direto * 0.75) for (let y = 0; y < altura; y++) certo.copy(certo, (y * largura + x) * 3, (y * largura + vizinha) * 3, (y * largura + vizinha) * 3 + 3)
  }
  return certo
}
