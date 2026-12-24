// O toque no celular: quanto tempo do dedo encostar até o jogo receber o clique, o toque dado no meio de uma
// animação, e quantos toques com o dedo torto (até 10 px) acertam o alvo dos cliques da partida.
//   node teste/dedo.mjs [pasta com web/ e motor/]     sem pasta, os arquivos daqui
import { createReadStream, existsSync, statSync } from 'node:fs'
import { createServer } from 'node:http'
import { join, resolve } from 'node:path'
import { abrir, dormir } from './navegador.mjs'
import { json, PASTA } from './pacote.mjs'

const casa = resolve(import.meta.dirname, '..'), pasta = resolve(casa, process.argv[2] ?? '.')
const tipos = { js: 'text/javascript', css: 'text/css', html: 'text/html', json: 'application/json', webp: 'image/webp', png: 'image/png', flac: 'audio/flac' }
const servidor = createServer((q, r) => {
  const u = decodeURIComponent(new URL(q.url, 'http://x').pathname), a = u.startsWith('/pacote/') ? join(PASTA, u.slice(8)) : join(pasta, u === '/' ? '/web/index.html' : u)
  if (!existsSync(a) || !statSync(a).isFile()) return r.writeHead(404).end()
  r.writeHead(200, { 'content-type': tipos[a.split('.').pop()] ?? 'application/octet-stream' }); createReadStream(a).pipe(r)
})
await new Promise(ok => servidor.listen(0, '127.0.0.1', ok))
const { semente, cliques } = json(import.meta.dirname, 'partida-1996.json')
const n = await abrir(`http://127.0.0.1:${servidor.address().port}/?depurar&semente=${semente}`, { largura: 844, altura: 390 })
const toque = (type, ...touchPoints) => n.cdp('Input.dispatchTouchEvent', { type, touchPoints })
async function dedo(x, y, ms) {
  const r = await n.js('(()=>{const r=palco.getBoundingClientRect();return [r.x,r.y,r.width]})()'), k = r[2] / 640
  await toque('touchStart', { x: r[0] + (x + .5) * k, y: r[1] + (y + .5) * k }); await dormir(ms); await toque('touchEnd')
}
const correr = `for (let q = 0; !jogo.livre() && q < 9000; q++) { jogo.avancar(); if (!pacote.pronta(jogo.cenas().atual)) await pagina.garantirCenas() } await pagina.garantirCenas(); som.acertar(jogo.tempoMs())`
try {
  await n.cdp('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 })
  await n.ate('!comecar.disabled'); await n.apertar('#comecar'); await n.ate('window.pagina && jogo.tempoMs() > 0')
  await n.js(`(async()=>{ ${correr}; window.inicio = jogo.salvar(); window.chegou = []; addEventListener('pointerdown', () => { window.encostou = performance.now() }, true)
    const p = jogo.ponteiro; jogo.ponteiro = c => { const r = p(c); chegou.push([Math.round(performance.now() - encostou), r.rotina, c.botao]); return r } })()`)
  await dedo(cliques[0].x, cliques[0].y, 120); await dormir(150)
  console.log('do encostar ao clique, dedo de 120 ms:', await n.js('JSON.stringify(chegou)')); await n.js('chegou.length = 0')
  // no meio de uma animação, 300 ms antes de o cursor voltar
  await n.js(`(async()=>{ await som.parar(); for (let q = 0; !jogo.livre() && q < 9000; q++) { window.antes = jogo.salvar(); (window.fila ??= []).push(antes); if (fila.length > 7) fila.shift(); jogo.avancar() } jogo.restaurar(fila[0]); som.acertar(jogo.tempoMs()); await som.seguir() })()`)
  await dedo(cliques[1].x, cliques[1].y, 60); await dormir(900)
  console.log('toque 300 ms antes do fim da animação:', await n.js('JSON.stringify(chegou)'))
  console.log('dedo torto:', await n.js(`(async()=>{ await som.parar(); som.seguir = async () => {}; const cliques = ${JSON.stringify(cliques)}
    const escala = 640 / palco.getBoundingClientRect().width; let s = 7; const sorte = () => (s = s * 48271 % 2147483647) / 2147483647
    jogo.restaurar(inicio); let exato = 0, comDedo = 0, outro = 0, n = 0
    for (const c of cliques) { while (jogo.estado().quadros < c.quadro) { jogo.avancar(); for (let p; (p = jogo.pedido()) && p.tipo !== 'fim';) jogo.responder(p.tipo === 'salvar' ? true : p.botoes === 'ok' ? 'ok' : 'sim'); if (!pacote.pronta(jogo.cenas().atual)) await pagina.garantirCenas() }
      await pagina.garantirCenas(); const quer = jogo.toca(c)
      if (quer) for (let i = 0; i < 6; i++) { const a = sorte() * 2 * Math.PI, d = Math.sqrt(sorte()) * 10 * escala, p = { x: Math.max(0, Math.min(639, Math.round(c.x + Math.cos(a) * d))), y: Math.max(0, Math.min(479, Math.round(c.y + Math.sin(a) * d))) }
        n++; if (jogo.toca(p) === quer) exato++; const q = pagina.alvoDoDedo?.(p) ?? p, foi = jogo.toca(q); if (foi === quer) comDedo++; else if (foi && jogo.mover(q) !== 0) outro++ }
      jogo.ponteiro({ x: c.x, y: c.y, botao: c.botao }) }
    return JSON.stringify({ toques: n, acertamPeloContorno: exato, acertamComODedo: comDedo, pegamOutro: outro }) })()`))
} catch (e) { console.error(e.message); process.exitCode = 1 } finally { console.log(n.console.filter(l => /^(error|exceção)/.test(l)).slice(0, 3).join('\n')); await n.fechar(); servidor.close(); servidor.closeAllConnections() }
