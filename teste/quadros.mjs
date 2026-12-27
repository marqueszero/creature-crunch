// Sample up to N frames spread across each scene of partida-1996.json to inspect compositing.
//   node teste/quadros.mjs N > quadros.json
// Each row gives [scene, frame, background, [[scene, drawing], …]].
import { criarJogo } from '../motor/jogo.js'
import { abrirPacote, json, PARTIDA_1996 } from './pacote.mjs'
const { semente, fim, cliques } = json(import.meta.dirname, PARTIDA_1996), jogo = criarJogo({ ...abrirPacote(), semente }), N = +(process.argv[2] ?? 12), porCena = new Map()
const atender = () => { for (let p; (p = jogo.pedido()) && p.tipo !== 'fim';) jogo.responder(p.tipo === 'salvar' ? true : p.botoes === 'ok' ? 'ok' : 'sim') }
jogo.iniciar()
let antes = ''
for (let i = 0; jogo.estado().quadros < fim;) {
  const q = jogo.estado().quadros
  for (; cliques[i]?.quadro === q; i++) { jogo.ponteiro(cliques[i]); atender() }
  jogo.avancar(); atender()
  const { fundo, camadas } = jogo.quadro(), chave = JSON.stringify(camadas); if (chave === antes) continue
  antes = chave; if (!porCena.has(fundo)) porCena.set(fundo, []); porCena.get(fundo).push([fundo, q, fundo, camadas])
}
console.log(JSON.stringify([...porCena.values()].flatMap(l => l.length <= N ? l : Array.from({ length: N }, (_, k) => l[Math.floor(k * l.length / N)]))))
