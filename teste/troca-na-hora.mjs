// A arte troca na hora? Mede do clique até o quadro inteiro da outra arte na tela, nos dois sentidos, com o jogo andando e com a tela parada, e procura tela preta no caminho.
// Uso: node teste/troca-na-hora.mjs [endereço]     CENA="Foyer"   LIMITE=80 (ms)
import { criarJogo } from '../motor/jogo.js'
import { abrir, dormir } from './navegador.mjs'
import { abrirPacote, json, PARTIDA_1996 } from './pacote.mjs'
const endereco = process.argv[2] ?? 'http://127.0.0.1:8899/', CENA = process.env.CENA ?? 'Foyer', LIMITE = +(process.env.LIMITE ?? 80)
const { semente, fim, cliques } = json(import.meta.dirname, PARTIDA_1996), jogo = criarJogo({ ...abrirPacote(), semente })
const atender = () => { for (let p; (p = jogo.pedido()) && p.tipo !== 'fim';) jogo.responder(p.tipo === 'salvar' ? true : p.botoes === 'ok' ? 'ok' : 'sim') }
jogo.iniciar()
for (let i = 0, n = 0; jogo.estado().quadros < fim && n < 40; n += jogo.cenas().atual === CENA) { for (; cliques[i]?.quadro === jogo.estado().quadros; i++) { jogo.ponteiro(cliques[i]); atender() } jogo.avancar(); atender() }
const n = await abrir(`${endereco}?depurar&semente=${semente}`, { largura: 1470, altura: 860, escala: 2 })
try {
  await n.cdp('Emulation.setDeviceMetricsOverride', { width: 1470, height: 860, deviceScaleFactor: 2, mobile: false })
  await n.jogar()
  await n.js(`(async () => { jogo.restaurar(${JSON.stringify(JSON.stringify(jogo.salvar()))}); await pagina.garantirCenas(); som.acertar(jogo.tempoMs()) })()`)
  await n.ate(`pacote.arte === 'g' && pagina.quadroNaTela()`); await dormir(2500)
  const troca = qual => n.js(`(async () => {
    const t = performance.now(), quer = '${qual}' === '1996' ? '1996' : 'g', c = document.createElement('canvas'); c.width = c.height = 8; const p = c.getContext('2d', { willReadFrequently: true })
    let preta = 0; document.querySelector('#barra [data-arte="${qual}"]').click()
    for (;;) { await new Promise(requestAnimationFrame); p.drawImage(palco, 0, 0, 8, 8); if (!p.getImageData(0, 0, 8, 8).data.some((v, i) => i % 4 < 3 && v > 12)) preta++; if (pacote.arte === quer && pagina.quadroNaTela()) break; if (performance.now() - t > 5000) break }
    return { ms: Math.round(performance.now() - t), preta }
  })()`)
  const r = []
  for (const parado of [false, true]) {
    if (parado) await n.js(`document.querySelector('[data-acao=pausar]').click()`)
    for (const qual of ['1996', 'nova', '1996', 'nova']) {
      // Como uma pessoa: o mouse sai do palco, os comandos aparecem, e meio segundo depois ele chega ao botão. É nesse meio tempo que as folhas de 1996 se abrem.
      const [x, y] = await n.js(`(() => { const r = document.querySelector('#barra [data-arte="${qual}"]').getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2] })()`)
      await n.mover(x, 3); await dormir(500); await n.mover(x, y)
      r.push({ qual, parado, ...await troca(qual) }); await dormir(700)
    }
  }
  // A janela acabou de mudar e a arte pedida ainda vem a caminho: o acerto de tamanho, 400 ms depois, não pode desfazer o clique.
  const janela = await n.js(`(async () => {
    const t = pacote.trazer, dormir = ms => new Promise(ok => setTimeout(ok, ms)), veio = []
    pacote.trazer = async (...a) => { await t(...a); if (!a[2]) await dormir(300) }
    for (const qual of ['1996', 'nova']) { dispatchEvent(new Event('resize')); await dormir(250); document.querySelector('#barra [data-arte="' + qual + '"]').click(); await dormir(1500); veio.push(pacote.arte) }
    pacote.trazer = t; return veio.join()
  })()`)
  if (janela !== '1996,g') { console.error(`janela mudou perto do clique: veio ${janela}`); process.exitCode = 1 }
  console.log(CENA, r.map(x => `${x.parado ? 'parado' : 'andando'} → ${x.qual} ${x.ms} ms${x.preta ? ` (${x.preta} quadros pretos)` : ''}`).join(' · '))
  const ruins = r.filter(x => x.ms > LIMITE || x.preta); if (ruins.length) { console.error(`${ruins.length} trocas acima de ${LIMITE} ms ou com tela preta`); process.exitCode = 1 }
  const queixas = n.console.filter(l => /^(error|exceção|warning)/.test(l)); if (queixas.length) { console.error(queixas.join(' | ')); process.exitCode = 1 }
} catch (erro) { console.error(erro.message, n.console.slice(0, 6).join(' | ')); process.exitCode = 1 } finally { await n.fechar() }
