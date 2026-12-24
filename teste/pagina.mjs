// A partida de partida-1996.json dentro da página, com mouse de verdade num Chromium de verdade: rotina, imagem e memória.
// O relógio fica parado e o teste anda os quadros, então são ~40 s em vez de 27 min.
// Uso: node teste/pagina.mjs [endereço] [pasta das fotos]
import { mkdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { abrir } from './navegador.mjs'
import { json, LINGUA, PARTIDA_1996 } from './pacote.mjs'

const endereco = process.argv[2] ?? 'http://127.0.0.1:8899/', fotos = process.argv[3]
const { semente, fim, cliques } = json(import.meta.dirname, PARTIDA_1996)
if (fotos) mkdirSync(fotos, { recursive: true })
const n = await abrir(`${endereco}?depurar&${LINGUA}&semente=${semente}`), comeco = Date.now()
let acao = 0
try {
  await n.jogar()
  await n.js(`(async()=>{ await som.parar(); som.seguir = async () => {}
    window.ultimo = null; const p = jogo.ponteiro; jogo.ponteiro = c => window.ultimo = p(c)
    window.ate = async quadro => { while (jogo.estado().quadros < quadro && !jogo.fim()) {
      jogo.avancar(); for (let p; (p = jogo.pedido()) && p.tipo !== 'fim';) jogo.responder(p.tipo === 'salvar' ? true : p.botoes === 'ok' ? 'ok' : 'sim')
      if (!pacote.pronta(jogo.cenas().atual)) await pagina.garantirCenas() }
      await pagina.garantirCenas(); pagina.desenhar(); return jogo.cenas().atual }
    window.mini = () => { const c = document.createElement('canvas'); c.width = 320; c.height = 240; c.getContext('2d').drawImage(palco, 0, 0, 320, 240); return c.toDataURL('image/jpeg', .8).split(',')[1] } })()`)
  for (const c of cliques) {
    acao++
    const cena = await n.js(`ate(${c.quadro})`)
    if (fotos) writeFileSync(join(fotos, `${String(acao).padStart(3, '0')}.jpg`), Buffer.from(await n.js('mini()'), 'base64'))
    await n.noPalco(c.x, c.y, c.botao === 'direito' ? 'right' : 'left')
    const r = await n.js('(() => { const r = ultimo; ultimo = null; return r })()')
    const quem = r && `${r.dono === 'aventura' ? '<adventure>' : cena}/${r.dono === 'ator' ? r.ator : '-'}/${r.rotina}`
    if (quem !== c.quem) throw new Error(`clique em ${cena} ${c.x},${c.y}: ${quem}, devia ser ${c.quem}`)
  }
  const ultima = await n.js(`ate(${fim + 24})`)
  await n.cdp('HeapProfiler.collectGarbage')
  if (ultima !== 'Final' || !(await n.js('jogo.fim()'))) throw new Error('não chegou aos créditos')
  const cheias = await n.js('Object.keys(pacote.midia.cenas).filter(pacote.pronta).length')
  const { metrics } = await (await n.cdp('Performance.enable'), n.cdp('Performance.getMetrics'))
  console.log(`${acao} cliques certos na página, terminou em ${ultima}, ${await n.js('jogo.fim()') ? 'fim de jogo' : 'sem fim'}, ${((Date.now() - comeco) / 1000).toFixed(0)} s; cenas na memória ${cheias}; JS ${(metrics.find(m => m.name === 'JSHeapUsedSize').value / 1e6).toFixed(0)} MB`)
} catch (erro) { console.error(`ação ${acao}: ${erro.message}`); process.exitCode = 1 } finally {
  const falhas = n.console.filter(l => /^(error|exceção|warning)/.test(l)); if (falhas.length) console.log([...new Set(falhas)].slice(0, 10).join('\n'))
  await n.fechar()
}
