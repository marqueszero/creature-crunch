// A capa que o CD mostra ao entrar no computador (GAMETRUE.BMP, 354 × 354) vira pacote/capa.png.
// Uso: node conversor/capa.mjs
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { rodar } from './midia/saida.mjs'
import { DISCO, PACOTE } from './pastas.mjs'
mkdirSync(PACOTE, { recursive: true })
await rodar('ffmpeg', ['-v', 'error', '-y', '-i', join(DISCO, 'GAMETRUE.BMP'), '-bitexact', '-map_metadata', '-1', '-pix_fmt', 'rgb24', join(PACOTE, 'capa.png')])
console.log('capa.png')
