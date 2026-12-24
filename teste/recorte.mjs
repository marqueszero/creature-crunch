// O jogo como app na tela de início do iPhone 15 Pro Max, onde a página ocupa a tela inteira: a câmera, os cantos e a barra de baixo
// tapam algo que se clica? Usa o Chrome com os recortes desse aparelho e confere a capa, os comandos e o palco, em pé e deitado.
// Uso: node teste/recorte.mjs [endereço] [pasta das fotos]
import { join } from 'node:path'
import { playwright } from './playwright.mjs'
const [endereco = 'http://127.0.0.1:8899/', fotos] = process.argv.slice(2), navegador = await playwright('chromium')
const CASOS = { 'em pé': [430, 932, { top: 59, right: 0, bottom: 34, left: 0 }], 'deitado': [932, 430, { top: 0, right: 59, bottom: 21, left: 59 }] }
try {
  for (const [nome, [width, height, insets]] of Object.entries(CASOS)) {
    const c = await navegador.newContext({ viewport: { width, height }, deviceScaleFactor: 3, isMobile: true, hasTouch: true }), p = await c.newPage(), cdp = await c.newCDPSession(p)
    await cdp.send('Emulation.setSafeAreaInsetsOverride', { insets })
    await p.goto(`${endereco}?depurar&semente=1`); await p.waitForFunction('!comecar.disabled')
    // Botão sob a câmera, ou a menos de 4 pontos da borda da área livre.
    const tapados = seletor => p.evaluate(({ seletor, i }) => [...document.querySelectorAll(seletor)].filter(b => b.offsetParent || getComputedStyle(b).position === 'fixed').filter(b => { const r = b.getBoundingClientRect(); return r.width && (r.top < i.top || r.left < i.left || r.right > innerWidth - i.right || r.bottom > innerHeight - i.bottom) }).map(b => `${b.textContent.trim() || b.id} ${JSON.stringify(b.getBoundingClientRect())}`), { seletor, i: insets })
    const foto = async n => fotos && p.screenshot({ path: join(fotos, `recorte-${nome.replace(' ', '-')}-${n}.png`), scale: 'css' })
    const capa = await tapados('#capa button'); await foto('capa')
    await p.tap('#comecar'); await p.waitForFunction('window.jogo && window.pagina && pagina.quadroNaTela()')
    const abertura = await tapados('#pular')
    await p.touchscreen.tap(...nome === 'em pé' ? [200, 150] : [70, 300]); await p.waitForFunction('document.body.classList.contains("comando")', null, { timeout: 2000 }); await p.waitForTimeout(350)
    const barra = await tapados('#barra button, #barra input'); await foto('comandos')
    const palco = await p.evaluate(i => { const r = document.getElementById('palco').getBoundingClientRect(); return { palco: [r.left, r.top, r.width, r.height].map(Math.round), tapado: r.top < i.top || r.left < i.left || r.right > innerWidth - i.right, sobBarraDeBaixo: Math.max(0, Math.round((r.bottom - innerHeight + i.bottom) * 480 / r.height)) } }, insets)
    await p.touchscreen.tap(...nome === 'em pé' ? [200, 150] : [70, 300]); const guardou = await p.evaluate('!document.body.classList.contains("comando")')
    const ruim = [...capa, ...abertura, ...barra]; if (ruim.length || palco.tapado || !guardou) process.exitCode = 1
    console.log(`${nome}: palco ${palco.palco.join(',')}${palco.tapado ? ' TAPADO' : ' livre da câmera'}, ${palco.sobBarraDeBaixo} pontos de 480 atrás da barra de baixo; botões tapados: ${ruim.join(' | ') || 'nenhum'}; toque fora do palco ${guardou ? 'abre e guarda os comandos' : 'NÃO guarda os comandos'}`)
    await c.close()
  }
} finally { await navegador.close() }
