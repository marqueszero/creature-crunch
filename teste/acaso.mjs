// Joga ao acaso, com cliques rápidos e fora de ordem, a partir de cada ponto da partida de 1996, e lista o que sair errado:
// erro, cursor que não volta, Wesley ou Brian em dobro ou ausente, e cada vez que motor/socorro.js precisou agir.
//   for i in 0 1 2 3; do node teste/acaso.mjs $i 4 15 & done; wait     parte, partes, segundos
// Sai com 1 se houver erro ou jogador preso; cada achado traz os cliques que o repetem.
import { parseArgs } from 'node:util'
import { criarJogo } from '../motor/jogo.js'
import { abrirPacote, json, PARTIDA_1996 } from './pacote.mjs'

const { positionals } = parseArgs({ allowPositionals: true }), [parte = 0, partes = 1, segundos = 15] = positionals.map(Number)
const pacote = abrirPacote(), { semente, cliques } = json(import.meta.dirname, PARTIDA_1996)
const PRESO = 8000, FORA = /Closeup|Inventory|Intro|Outro|Titles|Credits|Final|Lab Game/
let acaso = parte * 7919 + 17
const sorteia = n => { acaso = (Math.imul(acaso, 1103515245) + 12345) & 0x7fffffff; return Math.floor(acaso / 0x80000000 * n) }
const anda = j => { j.avancar(); for (let p; (p = j.pedido()) && p.tipo !== 'fim';) j.responder(p.tipo === 'salvar' ? true : p.botoes === 'ok' ? 'ok' : 'sim') }

const pontos = []
{
  const j = criarJogo({ ...pacote, semente })
  j.iniciar()
  for (const [i, c] of cliques.entries()) {
    while (j.estado().quadros < c.quadro) anda(j)
    if (i % partes === parte) pontos.push([i, JSON.stringify(j.salvar())])
    j.ponteiro(c)
  }
}

const achados = new Map(), prazo = performance.now() + segundos * 1000
let jogos = 0, feitos = 0
while (performance.now() < prazo) {
  const [ponto, save] = pontos[sorteia(pontos.length)], historia = []
  const anota = (tipo, detalhe = '') => {
    const chave = `${tipo} em ${j.quadro().cena} ${detalhe}`, a = achados.get(chave)
    a ? a.vezes++ : achados.set(chave, { vezes: 1, ponto, historia: historia.slice(-3) })
  }
  const j = criarJogo({ ...pacote, rastro: (tipo, o, _, ator) => tipo === '!' && anota('socorro', ator) })
  j.restaurar(save); jogos++
  try {
    for (let c = 0; c < 40 && !j.fim(); c++) {
      for (let q = sorteia(3) ? sorteia(40) : 600; q--;) anda(j)
      let q = 0
      for (; !j.livre() && !j.fim() && q < PRESO; q++) anda(j)
      if (q === PRESO) { anota('PRESO'); break }
      let p
      for (let t = 0; t < 30 && !(p && j.mover(p)); t++) p = { x: sorteia(640), y: sorteia(480) }
      const botao = sorteia(7) ? 'esquerdo' : 'direito', quadro = j.estado().quadros, cena = j.quadro().cena, r = j.ponteiro({ ...p, botao })
      if (r.aceito) { feitos++; historia.push(`${quadro} ${p.x},${p.y} ${botao} ${cena}/${r.ator}/${r.rotina}`) }
    }
    for (let q = 0; q < 2500 && !j.fim(); q++) anda(j)
    const { cena } = j.quadro()
    if (j.livre() && !FORA.test(cena)) for (const nome of ['wesley', 'brian']) {
      const n = j.estado().midias[cena].videos.filter(v => v.video.ator.toLowerCase().includes(nome) && pacote.midia.cenas[v.video.cena].videos[v.video.arquivo][v.video.secao]
        .faixas.some(f => { let k = v.quadro; const item = f.find(([, dura]) => (k -= dura) < 0); return item && item[0] >= 0 })).length
      if (n !== 1) anota(`${nome} × ${n}`)
    }
  } catch (erro) { anota('ERRO', erro.message) }
}
console.log(`${parte}: ${jogos} jogos, ${feitos} cliques`)
for (const [chave, a] of [...achados].sort((a, b) => b[1].vezes - a[1].vezes)) console.log(`  ${a.vezes} × ${chave} | ponto ${a.ponto}: ${a.historia.join(' > ')}`)
if ([...achados.keys()].some(c => /^(PRESO|ERRO)/.test(c))) process.exitCode = 1
