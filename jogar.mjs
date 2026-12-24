// npm start [-- porta]: abre o jogo completo, que vem em jogo/ (ou o que você converteu do seu disco, em dados/).
import { existsSync } from 'node:fs'
import { join } from 'node:path'
import { PACOTE_LIDO } from './conversor/pastas.mjs'
if (!existsSync(join(PACOTE_LIDO, 'roteiro.json'))) {
  console.error('The folder jogo/ is missing. Download the whole repository again, or convert a disc: see docs/HOW-IT-WORKS.md.')
  process.exit(1)
}
await import('./teste/servir.mjs')
