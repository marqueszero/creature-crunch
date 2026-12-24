// O pacote lido do disco, para rodar o motor no Node. LINGUA=en joga com as vozes da edição americana, em qualquer teste.
import { PACOTE_LIDO } from '../conversor/pastas.mjs'
import { readFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { vestirLingua } from '../web/lingua.js'

export const PASTA = PACOTE_LIDO
export { ARTE, CAPITULOS, DADOS } from '../conversor/pastas.mjs'
export const GABARITO = process.env.GABARITO ?? resolve(import.meta.dirname, 'gabarito')
export const LINGUA = process.env.LINGUA ?? 'pt'
export const json = (...partes) => JSON.parse(readFileSync(join(...partes), 'utf8'))

/** Os cliques até os créditos: os quadros mudam com a duração das falas, então cada língua tem os seus. */
export const PARTIDA_1996 = LINGUA === 'pt' ? 'partida-1996.json' : `partida-1996.${LINGUA}.json`

export function abrirPacote(pasta = PASTA, lingua = LINGUA) {
  const daqui = { roteiro: json(pasta, 'roteiro.json'), midia: json(pasta, 'midia.json') }
  const { roteiro, midia } = lingua === 'pt' ? daqui : vestirLingua(daqui, json(pasta, 'idiomas', `${lingua}.json`)), mascaras = new Map()
  const mascara = cena => {
    if (!mascaras.has(cena)) mascaras.set(cena, readFileSync(join(pasta, 'cenas', midia.cenas[cena].pasta, 'mascara.bin')))
    return mascaras.get(cena)
  }
  return {
    roteiro, midia,
    cobre(cena, desenho, x, y) {
      const [, , , w, h, dx, dy, pos] = midia.cenas[cena].desenhos[desenho], cx = x - dx, cy = y - dy
      if (cx < 0 || cy < 0 || cx >= w || cy >= h) return false
      return (mascara(cena)[pos + cy * ((w + 7) >> 3) + (cx >> 3)] & (0x80 >> (cx & 7))) !== 0
    },
  }
}
