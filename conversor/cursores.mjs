// Extract the 10 original cursors from PIXRUN.EXE as data only. Write embedded PNGs to pacote/cursores.json.
//   node conversor/cursores.mjs [ISO-Extracted directory] [package directory]
import { DISCO as PASTA_DO_DISCO, PACOTE as PASTA_DO_PACOTE } from './pastas.mjs'
import { readFileSync, writeFileSync } from 'node:fs'
import { deflateSync, crc32 } from 'node:zlib'

const DISCO = process.argv[2] ?? PASTA_DO_DISCO
const PACOTE = process.argv[3] ?? PASTA_DO_PACOTE
const GRUPOS = [132, 131, 136, 137, 135, 140, 139, 141, 142, 138] // in system constant order

const exe = readFileSync(`${DISCO}/PIXCEL/PIXRUN.EXE`)
const u16 = p => exe.readUInt16LE(p), u32 = p => exe.readUInt32LE(p)
const pe = u32(0x3c), secoes = u16(pe + 6), opcional = u16(pe + 20)

function lugar(rva) {
  for (let i = 0; i < secoes; i++) {
    const s = pe + 24 + opcional + i * 40
    if (rva >= u32(s + 12) && rva < u32(s + 12) + u32(s + 16)) return u32(s + 20) + rva - u32(s + 12)
  }
  throw new Error(`endereço ${rva} fora do executável`)
}
const base = lugar(u32(pe + 24 + 112))
function entrada(dir, id) {
  const n = u16(dir + 12) + u16(dir + 14)
  for (let i = 0; i < n; i++) {
    const p = dir + 16 + i * 8
    if (id === undefined || u32(p) === id) return base + (u32(p + 4) & 0x7fffffff)
  }
  throw new Error(`recurso ${id} não existe`)
}
function recurso(tipo, id) {
  const folha = entrada(entrada(entrada(base, tipo), id))
  const inicio = lugar(u32(folha))
  return exe.subarray(inicio, inicio + u32(folha + 4))
}
function png(w, h, rgba) {
  const bloco = (nome, dados) => {
    const corpo = Buffer.concat([Buffer.from(nome), dados]), saida = Buffer.alloc(corpo.length + 8)
    saida.writeUInt32BE(dados.length, 0); corpo.copy(saida, 4); saida.writeUInt32BE(crc32(corpo), corpo.length + 4)
    return saida
  }
  const cab = Buffer.alloc(13); cab.writeUInt32BE(w, 0); cab.writeUInt32BE(h, 4); cab[8] = 8; cab[9] = 6
  const linhas = Buffer.alloc((w * 4 + 1) * h)
  for (let y = 0; y < h; y++) rgba.copy(linhas, y * (w * 4 + 1) + 1, y * w * 4, (y + 1) * w * 4)
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), bloco('IHDR', cab), bloco('IDAT', deflateSync(linhas)), bloco('IEND', Buffer.alloc(0))])
}
const cursores = GRUPOS.map(id => {
  const r = recurso(1, recurso(12, id).readUInt16LE(18))
  const w = r.readUInt32LE(8), h = r.readUInt32LE(12) / 2, passo = ((w + 31) >> 5) * 4
  const rgba = Buffer.alloc(w * h * 4)
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const p = (h - 1 - y) * passo + (x >> 3), bit = 0x80 >> (x & 7)
    const cor = r[52 + p] & bit ? 48 : 44, vazio = r[52 + passo * h + p] & bit
    rgba.set([r[cor + 2], r[cor + 1], r[cor], vazio ? 0 : 255], (y * w + x) * 4)
  }
  return { w, h, x: r.readUInt16LE(0), y: r.readUInt16LE(2), png: 'data:image/png;base64,' + png(w, h, rgba).toString('base64') }
})
writeFileSync(`${PACOTE}/cursores.json`, JSON.stringify(cursores))
console.log(`${cursores.length} cursores`)
