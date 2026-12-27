// Switch voices in the live page during play. Pause, choose English, resume and switch back. Verify that the
// device remembers the choice.
//   node teste/troca-voz.mjs [URL] [screenshot directory]
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { abrir, dormir } from './navegador.mjs'

const endereco = process.argv[2] ?? 'http://127.0.0.1:8899/', fotos = process.argv[3]
if (fotos) mkdirSync(fotos, { recursive: true })
const exige = (certo, oque) => { if (!certo) throw new Error(oque) }
const n = await abrir(`${endereco}?depurar&semente=1`)
const onde = () => n.js(`({ cena: jogo.cenas().atual, quadro: jogo.estado().quadros, no: jogo.vozes().map(v => v.arquivo), tocando: [...som.tocando.values()].filter(v => !v.acabou).length })`)
const pausar = () => n.js(`document.querySelector('[data-acao=pausar]').click()`)
async function trocar(para) {
  await pausar(); await dormir(150)
  const antes = await onde()
  await n.apertar(`#barra [data-voz=${para}]`)
  await n.ate(`pacote.lingua === '${para}' && document.querySelector('#barra [data-voz=${para}]').getAttribute('aria-pressed') === 'true'`)
  await dormir(150)
  const parado = await onde()
  exige(parado.cena === antes.cena && parado.quadro === antes.quadro, `a troca andou de ${JSON.stringify(antes)} para ${JSON.stringify(parado)}`)
  if (fotos) await n.foto(join(fotos, `troca-${para}.png`))
  await pausar(); await dormir(1200)
  const depois = await onde()
  exige(depois.quadro > antes.quadro + 15, `não continuou: ${JSON.stringify(depois)}`)
  return { antes, depois }
}
try {
  await n.jogar('pt')
  await n.apertar('#pular'); await n.ate(`jogo.cenas().atual === 'Lab' && jogo.livre()`, 20000)
  const q0 = (await onde()).quadro; await n.ate(`jogo.estado().quadros > ${q0 + 6}`) // the engine can accept input before the scene finishes loading on screen
  await n.js(`(() => { window.ouvidos = new Set(); setInterval(() => jogo.vozes().forEach(v => ouvidos.add(pacote.lingua + ' ' + v.arquivo)), 30) })()`)
  const falas = []
  for (const para of ['en', 'pt']) {
    // Use Wesley's lines for the note and poster to switch voices mid-sentence.
    await n.ate('jogo.livre()', 20000); await n.noPalco(104, 392); await dormir(700)
    const { antes, depois } = await trocar(para)
    falas.push(`${para}: quadro ${antes.quadro} → ${depois.quadro}, na hora da troca ${antes.no.join(', ') || 'nada'}`)
    await n.ate('jogo.livre()', 20000); await n.js('ouvidos.clear()'); await n.noPalco(312, 248); await dormir(1500)
    const ouvidos = await n.js('[...ouvidos]'), ingles = ouvidos.filter(o => o.includes('/en/'))
    exige(para === 'en' ? ingles.length : !ingles.length, `em ${para} tocou ${ouvidos.join(', ')}`)
    falas.push(`  depois: ${ouvidos.join(', ')}`)
  }
  await n.apertar('#barra [data-voz=en]').catch(() => {}); await n.js(`document.querySelector('#barra [data-voz=en]').click()`); await n.ate(`pacote.lingua === 'en'`)
  await n.cdp('Page.reload'); await dormir(300); await n.ate('!!window.comecar && !comecar.disabled')
  exige(await n.js(`document.querySelector('#capa [data-voz=en]').getAttribute('aria-pressed') === 'true'`), 'a escolha não ficou')
  const queixas = n.console.filter(l => /^(error|exceção|warning)/.test(l)); exige(!queixas.length, queixas.slice(0, 4).join(' | '))
  console.log(`troca no meio da fala, ida e volta, e a escolha fica:\n${falas.join('\n')}`)
} catch (erro) { console.error(erro.message); console.error(n.console.slice(-5).join('\n')); process.exitCode = 1 } finally { await n.fechar() }
