// Quantos quadros cada desenho fica na tela na partida de partida-1996.json. Uso: node teste/uso.mjs > uso.json   ({cena: {desenho: quadros}})
import { criarJogo } from '../motor/jogo.js'
import { abrirPacote, json, PARTIDA_1996 } from './pacote.mjs'
const { semente, fim, cliques } = json(import.meta.dirname, PARTIDA_1996), jogo = criarJogo({ ...abrirPacote(), semente }), uso = {}
const atender = () => { for (let p; (p = jogo.pedido()) && p.tipo !== 'fim';) jogo.responder(p.tipo === 'salvar' ? true : p.botoes === 'ok' ? 'ok' : 'sim') }
jogo.iniciar()
for (let i = 0; jogo.estado().quadros < fim;) {
  for (; cliques[i]?.quadro === jogo.estado().quadros; i++) { jogo.ponteiro(cliques[i]); atender() }
  jogo.avancar(); atender()
  for (const [c, d] of jogo.quadro().camadas) (uso[c] ??= {})[d] = (uso[c][d] ?? 0) + 1
}
console.log(JSON.stringify(uso))
