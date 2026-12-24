// Passear pelos capítulos no celular: quanto as miniaturas demoram depois que o dedo para, quanto se baixa no caminho, e se /#capitulo e /#momento abrem no lugar certo.
// Uso: node teste/passeio.mjs [--pasta ".,/tmp/antes"] [--mbit 20] [--ms 40] [--motor webkit] [--ate 21] [--pausa 500]
import { resolve } from 'node:path'
import { parseArgs } from 'node:util'
import { playwright } from './playwright.mjs'
import { servirRede } from './rede.mjs'
const T = d => ({ type: 'string', default: d }), { values: op } = parseArgs({ options: { pasta: T('.'), mbit: T('20'), ms: T('40'), motor: T('webkit'), ate: T('21'), pausa: T('500') } }), dormir = ms => new Promise(ok => setTimeout(ok, ms)), falhas = []
const n = await playwright(op.motor), tela = { viewport: { width: 430, height: 775 }, deviceScaleFactor: 3, hasTouch: true, isMobile: true, ignoreHTTPSErrors: true }
for (const pasta of op.pasta.split(',')) {
  const s = await servirRede({ pasta: resolve(pasta), mbit: +op.mbit, ms: +op.ms, h2: true }), c = await n.newContext(tela), p = await c.newPage(); p.on('pageerror', e => falhas.push(e.message))
  await p.goto(`${s.url}?depurar`); await p.waitForFunction('!comecar.disabled', null, { timeout: 60000 })
  await p.click('#ver-capitulos'); await p.waitForSelector('#capitulos .cap.meio')
  const vazias = () => p.evaluate(() => [document.querySelector('.cap.meio'), ...document.querySelector('.momentos').children].filter(e => e.getBoundingClientRect().top < innerHeight).filter(e => !e.querySelector('img').complete).length)
  const antes = s.bytes, esperas = []
  for (let k = 1; k <= +op.ate; k++) {
    // O dedo encosta no cartão, arrasta e solta: o toque começa em cima dele.
    await p.evaluate(k => { const t = document.querySelector('.trilho'), b = t.children[k]; document.querySelector('.cap.meio').dispatchEvent(new PointerEvent('pointerdown', { bubbles: true })); t.scrollTo({ left: b.offsetLeft + b.offsetWidth / 2 - t.clientWidth / 2, behavior: 'instant' }) }, k)
    const t = Date.now(); await dormir(60); while (await vazias() && Date.now() - t < 15000) await dormir(30)
    esperas.push(Date.now() - t); await dormir(Math.max(0, +op.pausa - (Date.now() - t)))
  }
  const o = [...esperas].sort((a, b) => a - b); console.log(`${pasta.slice(-24)}: miniaturas em ${o[o.length >> 1]} ms no meio dos casos, pior ${o.at(-1)} ms; baixou ${((s.bytes - antes) / 1e6).toFixed(1)} MB em ${+op.ate} capítulos`)
  if (pasta === op.pasta.split(',')[0]) for (const [h, capitulo, momento] of [['lavanderia', 'Lavanderia'], ['lavanderia-rex', 'Lavanderia', 'Tiranossauro']]) {
    const q = await c.newPage(); await q.goto(`${s.url}?depurar#${h}`); await q.waitForSelector('#capitulos .cap.meio', { timeout: 60000 }); await dormir(700)
    const r = await q.evaluate(() => { const f = document.activeElement, m = document.querySelector('.momentos').contains(f); return { cap: document.querySelector('.cap.meio').textContent, foco: m ? f.textContent : null, vendo: !m || f.getBoundingClientRect().bottom <= innerHeight } })
    if (r.cap !== capitulo || momento && (r.foco !== momento || !r.vendo)) falhas.push(`#${h}: ${JSON.stringify(r)}`)
    if (momento) { await q.tap('.momentos button:focus'); await q.waitForFunction('window.jogo && !capitulos.open', null, { timeout: 60000 }); console.log(`#${h}: abriu ${await q.evaluate('jogo.cenas().atual')}`) }
    await q.close()
  }
  await c.close(); s.fechar()
}
await n.close(); for (const f of falhas) console.log('FALHA', f); process.exit(falhas.length ? 1 : 0)
