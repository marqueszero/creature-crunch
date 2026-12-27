// Store converted files under dados/, outside Git. Set DADOS to move the whole tree or override individual
// paths with DISCO, DISCO_EN, PACOTE, ARTE and CAPITULOS.
import { existsSync } from 'node:fs'
import { join, resolve } from 'node:path'
const { env } = process, RAIZ = join(import.meta.dirname, '..')
export const DADOS = resolve(env.DADOS ?? join(RAIZ, 'dados'))
/**
 * Use the extracted CD folder containing STARTUP.EXE and PIXCEL/. The Brazilian edition supplies the base
 * game. The US edition adds English voices.
 */
export const DISCO = resolve(env.DISCO ?? join(DADOS, 'disco-pt')), DISCO_EN = resolve(env.DISCO_EN ?? join(DADOS, 'disco-en'))
export const pastaDaAventura = disco => join(disco, 'PIXCEL/AUTHOR/ADVENTURE[CRUNCH]')
/** Converter output directories. */
export const PACOTE = resolve(env.PACOTE ?? join(DADOS, 'pacote'))

// The server and tests use the bundled game in jogo/ unless you converted your own disc into dados/.
export const JOGO = resolve(env.JOGO ?? (existsSync(join(DADOS, 'pacote/roteiro.json')) ? DADOS : join(RAIZ, 'jogo')))
export const PACOTE_LIDO = resolve(env.PACOTE ?? join(JOGO, 'pacote')), ARTE = resolve(env.ARTE ?? join(JOGO, 'pacote-4k')), CAPITULOS = resolve(env.CAPITULOS ?? join(JOGO, 'capitulos'))
