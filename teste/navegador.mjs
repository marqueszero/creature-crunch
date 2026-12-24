// Abre a página num Chromium de verdade, sem janela e com perfil temporário, e a dirige com mouse e teclado reais.
// Uso em outro script: const n = await abrir('http://…'); await n.js('…'); await n.clicar(x, y); await n.foto('a.png'); await n.fechar()
import { spawn } from 'node:child_process'
import { globSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { homedir, tmpdir } from 'node:os'

/** Onde o Playwright guarda os navegadores: a pasta mandada, ou a do macOS, do Linux e do Windows. */
const NAVEGADORES = process.env.PLAYWRIGHT_BROWSERS_PATH ? [process.env.PLAYWRIGHT_BROWSERS_PATH] : ['Library/Caches', '.cache', 'AppData/Local'].map(p => `${homedir()}/${p}/ms-playwright`)
export const dormir = ms => new Promise(ok => setTimeout(ok, ms))
export async function abrir(url, { largura = 1280, altura = 800 } = {}) {
  const exe = process.env.CHROMIUM ?? globSync(NAVEGADORES.map(p => `${p}/chromium_headless_shell-*/*/*headless*shell*`)).filter(f => /shell(\.exe)?$/.test(f)).sort().pop()
  if (!exe) throw new Error('Chromium de teste não encontrado: npm run navegador, ou CHROMIUM=caminho do programa')
  const perfil = mkdtempSync(`${tmpdir()}/crunch-`)
  const proc = spawn(exe, ['--remote-debugging-port=0', `--user-data-dir=${perfil}`, `--window-size=${largura},${altura}`, '--mute-audio', '--autoplay-policy=document-user-activation-required', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] })
  const porta = await new Promise((ok, erro) => { let s = ''; proc.stderr.on('data', d => { s += d; const m = s.match(/ws:\/\/[^:]+:(\d+)/); if (m) ok(m[1]) }); proc.on('exit', () => erro(new Error('Chromium saiu: ' + s))) })
  const aba = (await (await fetch(`http://127.0.0.1:${porta}/json/list`)).json()).find(a => a.type === 'page')
  const ws = new WebSocket(aba.webSocketDebuggerUrl); await new Promise(ok => ws.onopen = ok)
  let n = 0; const espera = new Map(), console_ = []
  ws.onmessage = ({ data }) => {
    const m = JSON.parse(data)
    if (m.id) { const e = espera.get(m.id); espera.delete(m.id); return m.error ? e.erro(new Error(m.error.message)) : e.ok(m.result) }
    if (m.method === 'Runtime.consoleAPICalled') console_.push(`${m.params.type}: ${m.params.args.map(a => a.value ?? a.description).join(' ')}`)
    if (m.method === 'Runtime.exceptionThrown') console_.push('exceção: ' + (m.params.exceptionDetails.exception?.description ?? m.params.exceptionDetails.text))
  }
  const cdp = (method, params = {}) => new Promise((ok, erro) => { espera.set(++n, { ok, erro }); ws.send(JSON.stringify({ id: n, method, params })) })
  await Promise.all([cdp('Page.enable'), cdp('Runtime.enable'), cdp('Emulation.setDeviceMetricsOverride', { width: largura, height: altura, deviceScaleFactor: 1, mobile: false })])
  if (process.env.COOKIE) { const [name, value] = process.env.COOKIE.split('='); await cdp('Network.setCookie', { name, value, url }) } // COOKIE=nome=valor entra antes da página
  await cdp('Page.navigate', { url })
  const js = async expression => {
    const r = await cdp('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true, userGesture: false })
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? r.exceptionDetails.text)
    return r.result.value
  }
  const rato = (type, x, y, button = 'none') => cdp('Input.dispatchMouseEvent', { type, x, y, button, clickCount: type === 'mouseMoved' ? 0 : 1 })
  return {
    js, cdp, console: console_,
    async ate(expressao, ms = 10000) { const t = Date.now(); while (Date.now() - t < ms) { if (await js(expressao).catch(() => false)) return true; await dormir(60) } throw new Error('não aconteceu: ' + expressao) },
    async clicar(x, y, botao = 'left') { await rato('mouseMoved', x, y); await rato('mousePressed', x, y, botao); await rato('mouseReleased', x, y, botao) },
    mover: (x, y) => rato('mouseMoved', x, y),
    async apertar(seletor) { // mede até a posição parar de mudar: a letra pode chegar depois da caixa
      const onde = () => js(`(()=>{const r=document.querySelector(${JSON.stringify(seletor)}).getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()`)
      let p = await onde()
      for (let q; ; p = q) { await dormir(50); q = await onde(); if (q[0] === p[0] && q[1] === p[1]) break }
      await this.clicar(...p)
    },
    // Da capa ao jogo aberto (página com ?depurar), nas vozes de LINGUA.
    async jogar(lingua = process.env.LINGUA ?? 'pt') {
      await this.ate('!comecar.disabled')
      if (lingua !== 'pt') await this.apertar(`#capa [data-voz=${lingua}]`)
      await this.apertar('#comecar')
      await this.ate(`window.jogo && window.pagina`, 20000)
      if (await js('pacote.lingua') !== lingua) throw new Error(`o jogo abriu sem as vozes de «${lingua}»`)
    },
    // Clica num ponto 640 × 480 do jogo.
    async noPalco(x, y, botao) { const r = await js(`(()=>{const r=palco.getBoundingClientRect();return [r.x,r.y,r.width]})()`); await this.clicar(r[0] + (x + .5) * r[2] / 640, r[1] + (y + .5) * r[2] / 640, botao) },
    async foto(arquivo) { writeFileSync(arquivo, Buffer.from((await cdp('Page.captureScreenshot', { format: 'png' })).data, 'base64')) },
    async fechar() {
      const saiu = new Promise(ok => proc.exitCode !== null || proc.signalCode ? ok() : proc.once('exit', ok))
      ws.close(); proc.kill()
      const forca = setTimeout(() => proc.kill('SIGKILL'), 2000) // às vezes ele ignora o pedido educado
      await saiu; clearTimeout(forca)
      proc.stderr.destroy(); proc.unref() // um filho dele pode segurar o cano aberto e o teste não acabaria
      rmSync(perfil, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 })
    },
  }
}
