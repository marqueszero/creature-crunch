// Quantos desenhos aparecem sem ter sido pedidos antes, na partida de partida-1996.json. Uso: node teste/adiante.mjs [quadros] [detalhes de tal cena]
import { criarJogo } from '../motor/jogo.js'
import { adiante } from '../web/arte.js'
import { abrirPacote, json, PARTIDA_1996 } from './pacote.mjs'
const pacote = abrirPacote(), { semente, fim, cliques } = json(import.meta.dirname, PARTIDA_1996), jogo = criarJogo({ ...pacote, semente }), quantos = +(process.argv[2] ?? 12), ver = process.argv[3]
const atender = () => { for (let p; (p = jogo.pedido()) && p.tipo !== 'fim';) jogo.responder(p.tipo === 'salvar' ? true : p.botoes === 'ok' ? 'ok' : 'sim') }
let quando = new Map(), n = 0, novas = 0, trocas = 0, cena, antes = '', vazou = new Map()
jogo.iniciar()
for (let i = 0; jogo.estado().quadros < fim;) {
  const q = jogo.estado().quadros
  for (; cliques[i]?.quadro === q; i++) { jogo.ponteiro(cliques[i]); atender() }
  jogo.avancar(); atender()
  const c = jogo.quadro().camadas.map(x => x.join('/')), chave = c.join()
  if (chave === antes) continue
  antes = chave; trocas++; n++
  if (cena !== jogo.cenas().atual) { cena = jogo.cenas().atual; quando = new Map() }
  const faltam = c.filter(k => !quando.has(k)); if (faltam.length) { novas++; vazou.set(cena, (vazou.get(cena) ?? 0) + 1); if (cena === ver) console.log(q, faltam.join(' '), JSON.stringify(jogo.estado().midias[cena].videos.map(v => [v.video.arquivo, v.video.secao, v.quadro, v.limite, v.ciclos, v.fila]))) }
  for (const k of c) quando.set(k, q)
  for (const [a, d] of adiante(jogo.estado(), pacote.midia, quantos)) quando.set(`${a}/${d}`, q)
}
console.log(`${trocas} quadros diferentes, ${novas} com desenho que ninguém pediu antes (${(100 * novas / trocas).toFixed(1)}%)`, [...vazou].sort((a, b) => b[1] - a[1]).slice(0, 8).map(x => x.join(' ')).join(', '))
