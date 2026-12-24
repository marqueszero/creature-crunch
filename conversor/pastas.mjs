// Onde fica cada coisa. O que se converte vai para dados/, fora do git: DADOS=pasta muda tudo de lugar; DISCO=, DISCO_EN=, PACOTE=, ARTE= e CAPITULOS= mudam um só.
import { existsSync } from 'node:fs'
import { join, resolve } from 'node:path'
const { env } = process, RAIZ = join(import.meta.dirname, '..')
export const DADOS = resolve(env.DADOS ?? join(RAIZ, 'dados'))
/** O CD aberto numa pasta: a que tem STARTUP.EXE e PIXCEL/. A edição brasileira é a base; a americana só acrescenta as vozes em inglês. */
export const DISCO = resolve(env.DISCO ?? join(DADOS, 'disco-pt')), DISCO_EN = resolve(env.DISCO_EN ?? join(DADOS, 'disco-en'))
export const pastaDaAventura = disco => join(disco, 'PIXCEL/AUTHOR/ADVENTURE[CRUNCH]')
/** Onde os conversores gravam. */
export const PACOTE = resolve(env.PACOTE ?? join(DADOS, 'pacote'))

// O servidor e os testes leem o jogo completo, que vem em jogo/. Se você converteu o seu disco, leem o seu, em dados/.
export const JOGO = resolve(env.JOGO ?? (existsSync(join(DADOS, 'pacote/roteiro.json')) ? DADOS : join(RAIZ, 'jogo')))
export const PACOTE_LIDO = resolve(env.PACOTE ?? join(JOGO, 'pacote')), ARTE = resolve(env.ARTE ?? join(JOGO, 'pacote-4k')), CAPITULOS = resolve(env.CAPITULOS ?? join(JOGO, 'capitulos'))
