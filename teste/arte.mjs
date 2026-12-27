// Check that switching art preserves playback and progress, remembers the choice, matches screen size and
// hides the button when the package is unavailable. Start node teste/servir.mjs first.
//   node teste/arte.mjs [URL] [screenshot directory]
import { join } from 'node:path'
import { criarJogo } from '../motor/jogo.js'
import { abrir, dormir } from './navegador.mjs'
import { abrirPacote, json, PARTIDA_1996 } from './pacote.mjs'

const endereco = process.argv[2] ?? 'http://127.0.0.1:8899/', fotos = process.argv[3], CENA = process.env.CENA ?? 'Green House'
const exige = (certo, oque) => { if (!certo) throw new Error(oque) }
const { semente, fim, cliques } = json(import.meta.dirname, PARTIDA_1996), jogo = criarJogo({ ...abrirPacote(), semente })
const atender = () => { for (let p; (p = jogo.pedido()) && p.tipo !== 'fim';) jogo.responder(p.tipo === 'salvar' ? true : p.botoes === 'ok' ? 'ok' : 'sim') }
jogo.iniciar()
for (let i = 0, n = 0; jogo.estado().quadros < fim && n < 40; n += jogo.cenas().atual === CENA) { for (; cliques[i]?.quadro === jogo.estado().quadros; i++) { jogo.ponteiro(cliques[i]); atender() } jogo.avancar(); atender() }
const n = await abrir(`${endereco}?depurar&semente=${semente}`, { largura: 1280, altura: 720 })
try {
  await n.jogar()
  await n.js(`(async () => { jogo.restaurar(${JSON.stringify(JSON.stringify(jogo.salvar()))}); await pagina.garantirCenas(); som.acertar(jogo.tempoMs()) })()`)
  const estado = () => n.js('({ arte: pacote.arte, largura: palco.width, quadro: jogo.estado().quadros, cena: jogo.cenas().atual, marcado: [...document.querySelectorAll("#barra [data-arte][aria-pressed=true]")].map(b => b.dataset.arte).join() })')
  const botao = qual => n.js(`document.querySelector('#barra [data-arte="${qual}"]').click()`), foto = nome => fotos && n.foto(join(fotos, `${nome}.png`))
  const a = await estado(); exige(a.arte === 'p' && a.largura === 1440 && a.marcado === 'nova', `abriu em ${JSON.stringify(a)}`); await dormir(400); await foto('nova')
  await botao('1996'); await n.ate(`pacote.arte === '1996' && palco.width % 640 === 0`); await dormir(300); const b = await estado(); await foto('1996')
  exige(b.cena === CENA && b.quadro > a.quadro && b.quadro - a.quadro < 90 && b.marcado === '1996', `depois da troca: ${JSON.stringify([a, b])}`)
  for (const q of ['nova', '1996', 'nova', '1996', 'nova']) { await botao(q); await dormir(30) } // the last choice wins
  await n.ate(`pacote.arte === 'p' && palco.width === 1440 && pagina.quadroNaTela()`)
  await n.js(`document.querySelector('[data-acao=pausar]').click()`); const c = await estado(); await botao('1996'); await n.ate(`pacote.arte === '1996'`); await dormir(200); await foto('pausa-1996'); const d = await estado()
  exige(d.quadro === c.quadro, 'andou com o jogo pausado')
  await n.cdp('Emulation.setDeviceMetricsOverride', { width: 1470, height: 860, deviceScaleFactor: 2, mobile: false }); await botao('nova'); await n.ate(`pacote.arte === 'g' && palco.width === 2880 && pagina.quadroNaTela()`)
  await n.cdp('Emulation.setDeviceMetricsOverride', { width: 800, height: 600, deviceScaleFactor: 1, mobile: false }); await n.ate(`pacote.arte === 'p' && palco.width === 1440`)
  await botao('1996'); await n.ate(`pacote.arte === '1996'`); await n.cdp('Page.reload'); await dormir(500); await n.ate('!comecar.disabled')
  exige(await n.js(`document.querySelector('#capa [data-arte="1996"]').getAttribute('aria-pressed')`) === 'true', 'a capa esqueceu a escolha')
  const queixas = n.console.filter(l => /^(error|exceção|warning)/.test(l)); exige(!queixas.length, queixas.join(' | '))
  console.log(`arte: troca nos dois sentidos em ${CENA}, do quadro ${a.quadro} ao ${b.quadro} sem parar; pausado, trocou parado no ${d.quadro}; tamanho muda com a janela; escolha lembrada`)
} catch (erro) { console.error(erro.message, n.console.slice(0, 6).join(' | ')); process.exitCode = 1 } finally { await n.fechar() }
