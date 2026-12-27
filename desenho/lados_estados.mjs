// Record all visible combinations to find which sprites reach each edge together. Run the 1996 playthrough
// and branch into random play from every step.
//   node desenho/lados_estados.mjs SECONDS > estados.json
// Map each background to entries [frame count, in playthrough?, [[scene, drawing], …]].
import { criarJogo } from '../motor/jogo.js'
import { abrirPacote, json, PARTIDA_1996 } from '../teste/pacote.mjs'
import { join } from 'node:path'
const pacote = abrirPacote(), { semente, fim, cliques } = json(join(import.meta.dirname, '../teste'), PARTIDA_1996), mapa = new Map(), prazo = +(process.argv[2] ?? 30) * 1000
const atende = j => { for (let p; (p = j.pedido()) && p.tipo !== 'fim';) j.responder(p.tipo === 'salvar' ? true : p.botoes === 'ok' ? 'ok' : 'sim') }
const guarda = (j, partida) => { const { fundo, camadas } = j.quadro(), k = JSON.stringify(camadas); if (!mapa.has(fundo)) mapa.set(fundo, new Map()); const m = mapa.get(fundo), a = m.get(k); a ? a[0]++ : m.set(k, [1, partida]) }
const anda = (j, partida = 0) => { j.avancar(); atende(j); guarda(j, partida) }
const j0 = criarJogo({ ...pacote, semente }), pontos = []; j0.iniciar()
for (let i = 0; j0.estado().quadros < fim;) { const q = j0.estado().quadros; for (; cliques[i]?.quadro === q; i++) { pontos.push(JSON.stringify(j0.salvar())); j0.ponteiro(cliques[i]); atende(j0) } anda(j0, 1) }
let acaso = 1996; const sorteia = n => { acaso = (Math.imul(acaso, 1103515245) + 12345) & 0x7fffffff; return Math.floor(acaso / 0x80000000 * n) }, t0 = performance.now()
for (let n = 0; performance.now() - t0 < prazo; n++) {
  const j = criarJogo(pacote); j.restaurar(pontos[n % pontos.length])
  try { for (let c = 0; c < 6 && !j.fim(); c++) {
    for (let q = 0; !j.livre() && !j.fim() && q < 3000; q++) anda(j)
    let p; for (let t = 0; t < 60 && !(p && j.mover(p)); t++) p = { x: sorteia(640), y: sorteia(480) }
    j.ponteiro({ ...p, botao: 'esquerdo' }); atende(j); for (let q = 0; q < 200; q++) anda(j)
  } } catch {}
}
console.log(JSON.stringify(Object.fromEntries([...mapa].map(([f, m]) => [f, [...m].map(([k, [n, p]]) => [n, p, JSON.parse(k)])]))))
