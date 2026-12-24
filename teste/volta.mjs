// O iPhone devolve o áudio de quem saiu do jogo «running» com o relógio parado, ou «interrupted» (visto no aparelho em 22/12). Aqui o
// Chromium finge as duas coisas: o jogo tem de voltar sozinho, do mesmo quadro e com os mesmos sons, e a pausa de quem joga tem de continuar pausa.
// Uso: node teste/volta.mjs [endereço]
import { abrir, dormir } from './navegador.mjs'
const n = await abrir(`${process.argv[2] ?? 'http://127.0.0.1:8899/'}?depurar&semente=1`), exige = (certo, oque) => { if (!certo) throw new Error(oque) }
const quadro = () => n.js('jogo.estado().quadros'), sons = () => n.js('[...som.tocando.values()].filter(v => !v.acabou).length')
try {
  await n.jogar(); await n.ate('jogo.estado().quadros > 30')
  for (const estado of ['running', 'interrupted']) {
    // Congela o que a página enxerga da placa até alguém suspender e retomar.
    await n.js(`(() => { const c = som.ctx, P = AudioContext.prototype, hora = c.currentTime, resume = P.resume; let suspendeu = false
      Object.defineProperty(c, 'currentTime', { configurable: true, get: () => hora }); Object.defineProperty(c, 'state', { configurable: true, get: () => ${JSON.stringify(estado)} })
      const parar = P.suspend.call(c)
      c.suspend = async () => { suspendeu = true; await parar }
      c.resume = async () => { if (!suspendeu) return; delete c.currentTime; delete c.state; delete c.suspend; delete c.resume; await resume.call(c) } })()`)
    const parou = await quadro(), antes = await sons(); await dormir(200); exige(await quadro() - parou <= 1, 'o teste não congelou')
    const t = Date.now(); await n.ate(`jogo.estado().quadros > ${parou + 12}`, 5000)
    const agora = await quadro(); exige(agora - parou < 60, `pulou de ${parou} para ${agora}`); exige(await sons() >= Math.min(1, antes), 'voltou mudo')
    console.log(`«${estado}» parado no quadro ${parou}: voltou sozinho, ${Date.now() - t} ms até 12 quadros adiante`)
  }
  await n.js(`document.querySelector('[data-acao=pausar]').click()`); await dormir(200); const p = await quadro(); await dormir(1200); exige(await quadro() === p && await n.js('som.ctx.state') === 'suspended', 'a pausa não segurou')
  await n.js(`document.querySelector('[data-acao=pausar]').click()`); await n.ate(`jogo.estado().quadros > ${p + 5}`)
  console.log('pausa segura, e continuar continua')
} catch (erro) { console.error(erro.message, n.console.slice(-4).join(' | ')); process.exitCode = 1 } finally { await n.fechar() }
