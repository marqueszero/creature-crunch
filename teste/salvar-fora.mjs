// No site público, salvar fica no navegador da pessoa: joga, salva sozinho, recarrega, «Continuar» volta ao mesmo ponto, e nada é pedido em /saves.
// Uso: node teste/salvar-fora.mjs [endereço]
import { abrir, dormir } from './navegador.mjs'
const endereco = process.argv[2] ?? 'https://creaturecrunch.x9kqz.uk/', exige = (certo, oque) => { if (!certo) throw new Error(oque) }
const n = await abrir(`${endereco}?depurar&saves&semente=7`, { largura: 1280, altura: 720 })
try {
  await n.jogar(); await n.ate('jogo.estado().quadros > 60')
  await n.js(`document.querySelector('[data-acao=pausar]').click()`); await dormir(300)
  const antes = await n.js('({ cena: jogo.cenas().atual, quadro: jogo.estado().quadros })')
  await n.js(`dispatchEvent(new Event('pagehide'))`); await dormir(200)
  const guardado = await n.js(`(JSON.parse(localStorage.getItem('creature-crunch:auto')) ?? {}).cena ?? null`)
  await n.cdp('Page.reload'); await dormir(800); await n.ate('!comecar.disabled')
  exige(await n.js('!document.getElementById("continuar").hidden'), `sem «Continuar» depois de recarregar (guardado: ${guardado})`)
  await n.apertar('#continuar'); await n.ate('window.jogo && window.pagina && jogo.estado().quadros > 0', 20000)
  const depois = await n.js('({ cena: jogo.cenas().atual, quadro: jogo.estado().quadros })')
  exige(depois.cena === antes.cena && Math.abs(depois.quadro - antes.quadro) < 90, `voltou noutro ponto: ${JSON.stringify([antes, depois])}`)
  const pedidos = await n.js(`performance.getEntriesByType('resource').map(r => r.name).filter(u => new URL(u).pathname.startsWith('/saves'))`)
  exige(!pedidos.length, `pediu ${pedidos.join()}`)
  const queixas = n.console.filter(l => /^(error|exceção|warning)/.test(l)); exige(!queixas.length, queixas.join(' | '))
  console.log(`salvar: parou em ${antes.cena} ${antes.quadro}, continuou em ${depois.cena} ${depois.quadro}; nada pedido em /saves`)
} catch (erro) { console.error(erro.message, n.console.slice(0, 6).join(' | ')); process.exitCode = 1 } finally { await n.fechar() }
