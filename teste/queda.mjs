// A rede cai três vezes enquanto a sala ainda vem: ela abre, os desenhos continuam de onde pararam e o jogo segue, na arte redesenhada e sem travar.
// Uso: node teste/queda.mjs [--trechos arquivo do leve.mjs]
import { parseArgs } from 'node:util'
import { json } from './pacote.mjs'
import { playwright } from './playwright.mjs'
import { servirRede } from './rede.mjs'
const { values: op } = parseArgs({ options: { trechos: { type: 'string' } } }), t = json(op.trechos).find(t => t.cena === 'Lab')
const s = await servirRede({ mbit: 60, ms: 10 }), n = await playwright('chromium'), exige = (certo, oque) => { if (!certo) throw new Error(oque) }
try {
  const p = await n.newPage({ viewport: { width: 1470, height: 860 }, deviceScaleFactor: 2 }), erros = []; p.on('pageerror', e => erros.push(e.message))
  await p.goto(`${s.url}?depurar&semente=1&arte=nova`); await p.waitForFunction('!comecar.disabled'); await p.click('#comecar'); await p.waitForFunction('window.pagina?.quadroNaTela()')
  const abriu = p.evaluate(async sv => { jogo.restaurar(sv); await pagina.garantirCenas(); som.acertar(jogo.tempoMs()); window.de = jogo.estado().quadros }, t.sv)
  for (const ms of [500, 900, 1200]) { await p.waitForTimeout(ms); s.cair() }
  await abriu; exige(await p.evaluate('jogo.cenas().atual') === 'Lab' && await p.evaluate(`pacote.vista('Lab').arte`) === 'g', 'a sala não abriu na redesenhada')
  await p.waitForFunction(`jogo.estado().quadros > de + 48 && pagina.quadroNaTela()`, null, { timeout: 20000 })
  await p.waitForFunction(`(() => { const { lista, arquivo } = pacote.vista('Lab').nova; return lista.every(d => !d || arquivo.tem(d[0], d[1])) })()`, null, { timeout: 30000 })
  // O que chegou em pedaços é, byte a byte, o arquivo do servidor.
  exige(await p.evaluate(`(async () => { const { lista, arquivo } = pacote.vista('Lab').nova, { v, pasta } = (await (await fetch('/pacote-4k/indice.json')).json()).cenas.Lab, certo = new Uint8Array(await (await fetch('/pacote-4k/cenas/' + pasta + '/g.bin?v=' + v)).arrayBuffer()); return lista.every(d => !d || new Uint8Array(arquivo.ler(d[0], d[1])).every((b, i) => b === certo[d[0] + i])) })()`), 'os bytes não batem')
  // Mudar de ideia: outra sala antes de a primeira chegar. A abandonada sai da rede e o jogo não acusa erro.
  s.mbit = 8
  for (const cena of ['Laundry', 'Pool', 'Laundry', 'Game Room']) { await p.evaluate(sv => { jogo.restaurar(sv); pagina.garantirCenas().then(ok => { if (ok) { som.acertar(jogo.tempoMs()); pagina.desenhar() } }) }, json(op.trechos).find(t => t.cena === cena).sv); await p.waitForTimeout(350) }
  s.mbit = 200; await p.waitForFunction(`caixa.open || (jogo.cenas().atual === 'Game Room' && pagina.quadroNaTela())`, null, { timeout: 30000 }); exige(!await p.evaluate('caixa.open'), 'mudar de sala no meio da carga abriu a caixa de erro'); await p.evaluate('window.de = jogo.estado().quadros')
  await p.waitForFunction('jogo.estado().quadros > de + 24', null, { timeout: 20000 }); exige(!await p.evaluate('caixa.open'), 'apareceu a caixa de erro')
  exige(!erros.length, erros.join(' | ')); console.log(`queda: a rede caiu 3 vezes e o Lab abriu, seguiu e chegou inteiro, byte a byte; quatro mudanças de sala no meio da carga, sem erro`)
} catch (erro) { console.error(erro.message); process.exitCode = 1 } finally { await n.close(); s.fechar() }
