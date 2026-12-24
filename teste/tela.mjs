// Desenha no Node o que a página desenharia, para olhar o jogo sem navegador.
//   const t = criarTela(); t.pintar(jogo) → RGB 640 × 480; gravarPng(arquivo, rgb, w, h); t.prancha(arquivo, [{ rgb }], colunas)
import { execFileSync } from 'node:child_process'
import { writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { crc32, deflateSync } from 'node:zlib'
import { json, PASTA } from './pacote.mjs'

const W = 640, H = 480

function abrirWebp(arquivo) {
  const b = execFileSync('dwebp', ['-quiet', '-pam', arquivo, '-o', '-'], { maxBuffer: 1 << 28 })
  const fim = b.indexOf('ENDHDR\n') + 7, campo = n => +b.toString('latin1', 0, fim).match(new RegExp(`${n} (\\d+)`))[1]
  return { w: campo('WIDTH'), h: campo('HEIGHT'), n: campo('DEPTH'), px: b.subarray(fim) }
}

export function gravarPng(arquivo, rgb, w, h) {
  const cru = Buffer.alloc((w * 3 + 1) * h)
  for (let y = 0; y < h; y++) cru.set(rgb.subarray(y * w * 3, (y + 1) * w * 3), y * (w * 3 + 1) + 1)
  const bloco = (tipo, dados) => {
    const b = Buffer.alloc(12 + dados.length)
    b.writeUInt32BE(dados.length); b.write(tipo, 4, 'latin1'); b.set(dados, 8); b.writeUInt32BE(crc32(b.subarray(4, 8 + dados.length)), 8 + dados.length)
    return b
  }
  const cabeca = Buffer.alloc(13); cabeca.writeUInt32BE(w); cabeca.writeUInt32BE(h, 4); cabeca.set([8, 2, 0, 0, 0], 8)
  writeFileSync(arquivo, Buffer.concat([Buffer.from('89504e470d0a1a0a', 'hex'), bloco('IHDR', cabeca), bloco('IDAT', deflateSync(cru, { level: 3 })), bloco('IEND', Buffer.alloc(0))]))
}

export function criarTela(pasta = PASTA, midia = json(pasta, 'midia.json')) {
  const imagens = new Map()
  const imagem = nome => {
    if (!imagens.has(nome)) { if (imagens.size > 24) imagens.delete(imagens.keys().next().value); imagens.set(nome, abrirWebp(join(pasta, 'cenas', nome))) }
    return imagens.get(nome)
  }
  function pintar(jogo) {
    const q = jogo.quadro(), rgb = Buffer.alloc(W * H * 3), c = midia.cenas[q.fundo]
    if (c?.fundo) { const f = imagem(`${c.pasta}/${c.fundo}`); for (let i = 0, o = 0; o < rgb.length; i += f.n, o += 3) { rgb[o] = f.px[i]; rgb[o + 1] = f.px[i + 1]; rgb[o + 2] = f.px[i + 2] } }
    for (const [cena, d] of q.camadas) {
      const m = midia.cenas[cena], [folha, sx, sy, w, h, x, y] = m.desenhos[d], f = imagem(`${m.pasta}/${m.folhas[folha]}`)
      for (let l = Math.max(0, -y); l < h && y + l < H; l++) for (let k = Math.max(0, -x); k < w && x + k < W; k++) {
        const i = ((sy + l) * f.w + sx + k) * f.n, o = ((y + l) * W + x + k) * 3
        if (f.n === 4 && f.px[i + 3] < 128) continue
        rgb[o] = f.px[i]; rgb[o + 1] = f.px[i + 1]; rgb[o + 2] = f.px[i + 2]
      }
    }
    return rgb
  }
  /** Junta telas pela metade do tamanho, com uma cruz onde foi o clique. */
  function prancha(arquivo, telas, colunas = 5) {
    const w = W / 2, h = H / 2, linhas = Math.ceil(telas.length / colunas), L = w * colunas, saida = Buffer.alloc(L * h * linhas * 3)
    telas.forEach(({ rgb, x, y }, n) => {
      const ox = n % colunas * w, oy = Math.floor(n / colunas) * h
      const ponto = (px, py, cor) => { if (px >= 0 && py >= 0 && px < w && py < h) saida.set(cor, ((oy + py) * L + ox + px) * 3) }
      for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
        const a = (j * 2 * W + i * 2) * 3, b = a + W * 3
        ponto(i, j, [0, 1, 2].map(k => (rgb[a + k] + rgb[a + 3 + k] + rgb[b + k] + rgb[b + 3 + k]) >> 2))
      }
      if (x !== undefined) for (let k = -7; k <= 7; k++) { ponto((x >> 1) + k, y >> 1, [255, 0, 255]); ponto(x >> 1, (y >> 1) + k, [255, 0, 255]) }
      for (let j = 0; j < h; j++) ponto(0, j, [255, 255, 0])
      for (let i = 0; i < w; i++) ponto(i, 0, [255, 255, 0])
    })
    gravarPng(arquivo, saida, L, h * linhas)
  }
  return { pintar, prancha, midia }
}
