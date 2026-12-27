// Pack sprites onto sheets in rows by height and convert colors to straight alpha.

const LADO = 4096, FOLGA = 1

/** Assign each { w, h } sprite a sheet and offsets { folha, sx, sy }. Return each sheet's dimensions. */
export function arrumar(pecas) {
  const ordem = pecas.map((_, i) => i).sort((a, b) => pecas[b].h - pecas[a].h || pecas[b].w - pecas[a].w || a - b)
  const area = pecas.reduce((s, p) => s + (p.w + FOLGA) * (p.h + FOLGA), 0)
  const maisLarga = pecas.reduce((m, p) => Math.max(m, p.w), 0)
  if (maisLarga > LADO) throw new Error(`desenho de ${maisLarga} pontos não cabe na folha`)
  const largura = Math.min(LADO, Math.max(maisLarga, Math.ceil(Math.sqrt(area * 1.05))))
  const folhas = []
  let x = 0, y = 0, alto = 0, atual = null
  for (const i of ordem) {
    const p = pecas[i]
    if (atual && x + p.w > largura) { y += alto + FOLGA; x = 0; alto = 0 }
    if (!atual || y + p.h > LADO) { atual = { w: 0, h: 0 }; folhas.push(atual); x = y = alto = 0 }
    p.folha = folhas.length - 1; p.sx = x; p.sy = y
    x += p.w + FOLGA
    alto = Math.max(alto, p.h)
    atual.w = Math.max(atual.w, p.sx + p.w)
    atual.h = Math.max(atual.h, y + p.h)
  }
  return folhas
}

// The 1996 player uses (color*256 + background*(255-alpha) + 127) >> 8. Browsers use color +
// background*(1-alpha/255).
const medidos = new Map()
function desvio(cor, reta, alfa) {
  const chave = cor << 8 | alfa
  let v = medidos.get(chave)
  if (v === undefined) {
    const volta = Math.round(reta * alfa / 255)
    let tela = 0
    for (let fundo = 0; fundo < 256; fundo++) {
      const antes = (cor * 256 + fundo * (255 - alfa) + 127) >> 8
      if (antes < 256) tela = Math.max(tela, Math.abs(antes - Math.round(reta * alfa / 255 + fundo * (1 - alfa / 255))))
    }
    medidos.set(chave, v = { volta: Math.abs(volta - cor), tela })
  }
  return v
}

/**
 * Convert premultiplied RGBA to straight alpha in place. `medida` tracks the worst round-trip error and
 * on-screen deviation. Straight alpha cannot represent colors above alpha, so clamp and
 * count these pixels separately.
 */
export function alfaReto(rgba, medida) {
  for (let i = 0; i < rgba.length; i += 4) {
    const a = rgba[i + 3]
    if (a === 255) continue
    if (a === 0) { rgba[i] = rgba[i + 1] = rgba[i + 2] = 0; continue }
    medida.mistura++
    if (Math.max(rgba[i], rgba[i + 1], rgba[i + 2]) > a) medida.acimaDoAlfa++
    for (let c = i; c < i + 3; c++) {
      const cor = rgba[c], reta = Math.min(255, Math.round(cor * 255 / a))
      rgba[c] = reta
      if (cor > a) continue
      const e = desvio(cor, reta, a)
      if (e.volta > medida.erroVolta) medida.erroVolta = e.volta
      if (e.tela > medida.erroTela) medida.erroTela = e.tela
    }
  }
  return rgba
}

/** One coverage bit per pixel. Rows start on byte boundaries with the high bit on the left. */
export function bitsDaMascara(rgba, w, h) {
  const passo = (w + 7) >> 3, m = Buffer.alloc(passo * h)
  for (let y = 0, i = 3; y < h; y++) for (let x = 0; x < w; x++, i += 4) if (rgba[i]) m[y * passo + (x >> 3)] |= 0x80 >> (x & 7)
  return m
}

/** Copy the sprite onto the RGBA sheet. */
export function colar(folha, largura, rgba, p) {
  for (let y = 0; y < p.h; y++) rgba.copy(folha, ((p.sy + y) * largura + p.sx) * 4, y * p.w * 4, (y + 1) * p.w * 4)
}

export const pam = (w, h, canais, dados) => Buffer.concat([Buffer.from(
  `P7\nWIDTH ${w}\nHEIGHT ${h}\nDEPTH ${canais}\nMAXVAL 255\nTUPLTYPE ${canais === 4 ? 'RGB_ALPHA' : 'RGB'}\nENDHDR\n`), dados])
