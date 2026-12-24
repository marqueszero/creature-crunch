// A língua de quem chega (web/textos.js): fora do Brasil, tela e vozes em inglês; no Brasil, em português; e a escolha da pessoa vale mais que o país.
//   node teste/pais.mjs [FOTO.png]                 a regra, caso a caso, e a página de verdade com PAIS=US e PAIS=BR
//   node teste/pais.mjs --endereco URL             só a página, num endereço no ar (confere com o que `/pais` disser)
import { readFileSync } from 'node:fs'
import { spawn } from 'node:child_process'
import { join } from 'node:path'
import vm from 'node:vm'
import { abrir, dormir } from './navegador.mjs'
const exige = (certo, oque) => { if (!certo) throw new Error(oque) }, fonte = readFileSync(join(import.meta.dirname, '../web/textos.js'), 'utf8')
const regra = ({ pais, porta = '', navegador = 'en-US', guardada = null, link = '' }) => {
  const c = { PAIS: pais, location: { port: porta, search: link }, navigator: { language: navegador }, localStorage: { getItem: () => guardada }, document: { documentElement: {}, querySelectorAll: () => [] } }
  c.self = c; vm.runInNewContext(fonte, c); return c.textos
}
const T = (({ t: en }) => ({ en, pt: regra({ pais: 'BR' }).t }))(regra({ pais: 'US' }))
/** A página inteira na língua pedida: nenhum texto da outra, e as vozes dela. */
async function pagina(u, lingua, foto, trocaPara, link = '') {
  const n = await abrir(`${u}?depurar${link}&semente=3`, { largura: 1280, altura: 720 }), outra = lingua === 'pt' ? 'en' : 'pt'
  const alheios = async l => { const o = l === 'pt' ? 'en' : 'pt', so = Object.keys(T.pt).filter(k => typeof T.pt[k] === 'string' && T.pt[k] !== T.en[k]).map(k => T[o][k]), t = await n.js(`[...document.querySelectorAll('button:not([data-voz]),span,p,h2,h3,small')].filter(e => !e.children.length && !e.closest('dialog:not([open])')).map(e => e.textContent.trim())`); return t.filter(x => so.includes(x) && !Object.values(T[l]).includes(x)) }
  try {
    await n.ate('!comecar.disabled && !document.querySelector("#ver-capitulos").hidden', 30000)
    exige(await n.js('document.documentElement.lang') === (lingua === 'pt' ? 'pt-BR' : 'en'), 'a página está na outra língua'); exige(await n.js('comecar.textContent') === T[lingua].jogar, `«${await n.js('comecar.textContent')}» na capa`)
    exige(!(await alheios(lingua)).length, `na capa, da outra língua: ${await alheios(lingua)}`); if (foto) await n.foto(foto)
    await n.apertar('#comecar'); await n.ate('window.jogo && window.pagina && jogo.estado().quadros > 5', 30000)
    exige(await n.js('pacote.lingua') === lingua, `vozes em ${await n.js('pacote.lingua')}`)
    for (const [acao, titulo] of [['salvar', 'qualVaga'], ['carregar', 'carregar']]) {
      await n.js(`document.querySelector('[data-acao=${acao}]').click()`); await n.ate('caixa.open'); exige(await n.js('caixa.querySelector("h2").textContent') === T[lingua][titulo], `caixa de ${acao}`); exige(!(await alheios(lingua)).length, `em ${acao}, da outra língua: ${await alheios(lingua)}`)
      await n.js('caixa.close()'); await dormir(150)
    }
    if (trocaPara) { // a escolha à mão muda tudo e continua depois de recarregar, contra o país
      await n.js(`document.querySelector('#barra [data-voz=${outra}]').click()`); await n.ate(`pacote.lingua === '${outra}' && comecar.textContent !== ''`, 30000); await dormir(200)
      exige(!(await alheios(outra)).length, `depois de trocar, sobrou: ${await alheios(outra)}`)
      await n.cdp('Page.reload'); await dormir(800); await n.ate('!comecar.disabled', 30000); exige(await n.js('textos.lingua') === outra, 'a escolha da pessoa não ficou'); if (link) exige(await n.js('location.search') === '?depurar&semente=3', `sobrou no endereço: ${await n.js('location.search')}`)
    }
    const queixas = n.console.filter(l => /^(error|exceção|warning)/.test(l)); exige(!queixas.length, queixas.join(' | '))
    return `${lingua} certo na capa, no jogo e nas caixas${trocaPara ? `; trocou para ${outra} e ficou` : ''}`
  } finally { await n.fechar() }
}
const i = process.argv.indexOf('--endereco')
if (i > 0) {
  const u = process.argv[i + 1], pais = /"(.*)"/.exec(await (await fetch(`${u}pais`)).text())?.[1]; exige(pais, 'o endereço não diz o país')
  console.log(`${pais}: ${await pagina(u, pais === 'BR' ? 'pt' : 'en')}`)
} else {
  const casos = [[{ pais: 'BR' }, 'pt'], [{ pais: 'BR', navegador: 'en-US' }, 'pt'], [{ pais: 'US', navegador: 'pt-BR' }, 'en'], [{ pais: 'PT', navegador: 'pt-PT' }, 'en'], [{ pais: 'JP', navegador: 'ja' }, 'en'], [{ pais: 'T1' }, 'en'], [{ pais: 'XX', navegador: 'pt-BR' }, 'pt'], [{ pais: '' }, 'en'], [{ pais: undefined, navegador: 'pt-BR' }, 'pt'],
    [{ pais: '', porta: '8899' }, 'en'], [{ pais: '', porta: '8899', navegador: 'pt-BR' }, 'pt'], [{ pais: 'US', guardada: 'pt' }, 'pt'], [{ pais: 'BR', guardada: 'en' }, 'en'], [{ pais: 'US', guardada: 'lixo' }, 'en'],
    [{ pais: 'BR', link: '?en' }, 'en'], [{ pais: 'US', link: '?pt' }, 'pt'], [{ pais: 'BR', link: '?en', guardada: 'pt' }, 'en'], [{ pais: 'BR', link: '?depurar&en' }, 'en'], [{ pais: 'BR', link: '?semente=3&env' }, 'pt']]
  for (const [c, quer] of casos) exige(regra(c).lingua === quer, `${JSON.stringify(c)} deu ${regra(c).lingua}, devia dar ${quer}`)
  const faltam = Object.keys(T.pt).filter(k => !(k in T.en)).concat(Object.keys(T.en).filter(k => !(k in T.pt))); exige(!faltam.length, `sem par: ${faltam}`)
  const visita = async (pais, lingua, foto, link) => {
    const p = spawn(process.execPath, [join(import.meta.dirname, 'servir.mjs'), '0'], { env: { ...process.env, PAIS: pais } })
    try { return `${pais}: ${await pagina(String(await new Promise(ok => p.stdout.once('data', ok))).trim(), lingua, foto, true, link)}` } finally { p.kill() }
  }
  console.log(`${casos.length} casos da regra; ${(await Promise.all([visita('US', 'en', process.argv[2]), visita('BR', 'pt'), visita('BR', 'en', null, '&en'), visita('US', 'pt', null, '&pt')])).join(' · ')}`)
}
