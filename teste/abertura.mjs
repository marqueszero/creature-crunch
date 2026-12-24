// Abrir o jogo com o cache vazio, em rede de casa: até a capa aceitar o toque, do «Continuar» à sala desenhada e com som, e do «Pular abertura» ao laboratório.
// Uso: node teste/abertura.mjs [--redes 200,30] [--sala Kitchen] [--arte p|g|1996] [--pasta .] [--motor webkit]
import { parseArgs } from 'node:util'
import { json, PARTIDA_1996 } from './pacote.mjs'
import { playwright } from './playwright.mjs'
import { servirRede } from './rede.mjs'
import { entradas, REDES } from './troca-sala.mjs'

const { values: op } = parseArgs({ options: { redes: { type: 'string', default: '200,30' }, sala: { type: 'string', default: 'Hall Closet' }, arte: { type: 'string', default: 'p' }, pasta: { type: 'string' }, motor: { type: 'string', default: 'webkit' } } })
const { semente } = json(import.meta.dirname, PARTIDA_1996), [e] = entradas([op.sala]), navegador = await playwright(op.motor), OLHOU_A_CAPA = 1500
// O save de quem acabou de entrar na sala: anda do clique até dois segundos depois da porta.
const { criarJogo } = await import('../motor/jogo.js'), { abrirPacote } = await import('./pacote.mjs'), j = criarJogo({ ...abrirPacote(), semente })
j.restaurar(e.sv); for (let i = 0; j.estado().quadros < e.chega + 48;) { for (; e.cliques[i]?.quadro === j.estado().quadros; i++) j.ponteiro(e.cliques[i]); j.avancar() }
const save = JSON.stringify({ quando: 1, desde: 1, cena: j.cenas().atual, mini: '', estado: j.salvar() })
const pronta = 'window.jogo && window.pagina && pacote.pronta(jogo.cenas().atual) && pagina.quadroNaTela() && som.andando()'
// Nos 4 s seguintes, por quanto tempo um som que o jogo já pediu ainda não toca.
const mudo = p => p.evaluate(() => new Promise(ok => { const t0 = performance.now(); let antes = t0, falta = 0; const olhar = () => { const t = performance.now(); if (som.andando() && jogo.vozes().some(v => !som.tocando.has(v.id))) falta += t - antes; antes = t; t - t0 > 4000 ? ok(Math.round(falta)) : requestAnimationFrame(olhar) }; olhar() }))
try {
  for (const nome of op.redes.split(',')) {
    const r = await servirRede({ ...REDES[nome], ...op.pasta && { pasta: op.pasta } }), linha = []
    for (const caso of ['continuar', 'pular']) {
      const contexto = await navegador.newContext({ viewport: { width: 956, height: 440 }, deviceScaleFactor: 3, storageState: { cookies: [], origins: caso === 'continuar' ? [{ origin: r.url.slice(0, -1), localStorage: [{ name: 'creature-crunch:auto', value: save }] }] : [] } })
      const p = await contexto.newPage(), t = Date.now(); await p.goto(`${r.url}?depurar&semente=${semente}&arte=${op.arte}`)
      await p.waitForFunction('!comecar.disabled', null, { timeout: 90000, polling: 20 }); if (caso === 'continuar') linha.push(`capa em ${Date.now() - t} ms`)
      await p.waitForTimeout(OLHOU_A_CAPA)
      let t1 = Date.now()
      if (caso === 'continuar') { await p.click('#continuar'); await p.waitForFunction(pronta, null, { timeout: 90000, polling: 20 }) }
      else {
        await p.click('#comecar'); await p.waitForFunction(pronta, null, { timeout: 90000, polling: 20 }); linha.push(`«Jogar» → abertura ${Date.now() - t1} ms, som mudo ${await mudo(p)}`); t1 = Date.now(); await p.click('#pular'); await p.waitForFunction(`jogo.cenas().atual === 'Lab' && ${pronta}`, null, { timeout: 90000, polling: 20 })
      }
      linha.push(`${caso === 'continuar' ? `«Continuar» → ${op.sala}` : '«Pular abertura» → Lab'} ${Date.now() - t1} ms, som mudo ${await mudo(p)}`)
      await contexto.close()
    }
    console.log(`${nome} Mbit/s ${op.motor} ${op.arte}: ${linha.join('; ')}`); r.fechar()
  }
} finally { await navegador.close() }
