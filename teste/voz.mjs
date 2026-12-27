// Save every N actions in one language, then resume each save in the other and play to the credits.
//   node teste/voz.mjs [--cada 10] [--parte 1/2]
// Dialogue lengths change frame timing, so rediscover clicks as in caminho.mjs.
import { parseArgs } from 'node:util'
import { criarJogo } from '../motor/jogo.js'
import { abrirPacote, GABARITO, json, PASTA } from './pacote.mjs'
import { seguir } from './caminho.mjs'

const { values: op } = parseArgs({ options: { cada: { type: 'string', default: '10' }, parte: { type: 'string', default: '1/1' } } })
const [parte, partes] = op.parte.split('/').map(Number), acoes = json(GABARITO, 'entradas.json').actions
const pacotes = { pt: abrirPacote(PASTA, 'pt'), en: abrirPacote(PASTA, 'en') }
let feitos = 0, comSomNoAr = 0
const falhas = []
for (const [de, para] of [['pt', 'en'], ['en', 'pt']]) {
  const saves = []
  // Also save immediately after a click while dialogue is still playing.
  seguir({ pacote: pacotes[de], acoes, depoisDe(i, jogo, passo) { if ((i + 1) % +op.cada === 0) saves.push({ i, passo, estado: JSON.stringify(jogo.salvar()), sons: jogo.vozes().length }) } })
  for (const [n, s] of saves.entries()) {
    if (n % partes !== parte - 1) continue
    const jogo = criarJogo(pacotes[para])
    jogo.restaurar(s.estado)
    if (s.sons) comSomNoAr++
    const r = seguir({ pacote: pacotes[para], acoes, jogo, desde: s.i + 1 })
    feitos++
    if (!r.fim) falhas.push(`${de}→${para}, save na ação ${s.i + 1} (${s.passo}): parou na ação ${r.acao}, ${r.cena}: ${r.motivo}`)
  }
}
console.log(`${feitos - falhas.length} de ${feitos} saves chegam aos créditos na outra língua (${comSomNoAr} com som no ar)`)
if (falhas.length) { console.error(falhas.join('\n')); process.exitCode = 1 }
