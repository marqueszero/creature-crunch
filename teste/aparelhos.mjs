// Um jogo começado num aparelho abre no outro: dois Chromium de perfis separados, um deles dizendo ser iPhone.
// Precisa do servidor de saves atrás do mesmo endereço (web/Caddyfile.exemplo). Uso: node teste/aparelhos.mjs [endereço] [pasta das fotos]     apaga no fim os saves que criou
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { abrir, dormir } from './navegador.mjs'

const endereco = process.argv[2] ?? 'http://127.0.0.1:8080/', fotos = process.argv[3]
if (fotos) mkdirSync(fotos, { recursive: true })
const foto = (n, nome) => fotos ? n.foto(join(fotos, `${nome}.png`)) : null
const exige = (certo, oque) => { if (!certo) throw new Error(oque) }
const id = n => n.js(`localStorage.getItem('creature-crunch:aparelho')`)
const estado = n => n.js(`({ cena: jogo.cenas().atual, quadro: jogo.estado().quadros })`)
const mac = await abrir(`${endereco}?depurar&saves&semente=1`), iphone = await abrir('about:blank', { largura: 844, altura: 390 }), ids = []
try {
  await mac.ate('!comecar.disabled'); ids.push(await id(mac))
  await mac.apertar('#comecar'); await mac.ate('window.jogo'); await mac.apertar('#pular'); await mac.ate(`jogo.cenas().atual === 'Lab'`, 20000)
  await dormir(1500)
  await mac.js(`document.querySelector('[data-acao=salvar]').click()`); await mac.ate('caixa.open')
  await mac.js(`caixa.querySelector('button[value="2"]').click()`); await dormir(600)
  const la = await estado(mac)
  await mac.js(`dispatchEvent(new Event('pagehide'))`); await dormir(400)

  await iphone.cdp('Emulation.setUserAgentOverride', { userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 27_0 like Mac OS X) AppleWebKit/605.1.15 Safari/604.1' })
  await iphone.cdp('Page.navigate', { url: `${endereco}?depurar&saves` })
  await iphone.ate(`!!window.comecar && !comecar.disabled && !trazer.hidden`); ids.push(await id(iphone))
  const oferta = await iphone.js('trazer.textContent'); await foto(iphone, 'capa-no-iphone')
  exige(/^Continuar do (Mac|computador) · /.test(oferta), `a capa ofereceu «${oferta}»`)
  await iphone.apertar('#trazer'); await iphone.ate('window.jogo'); await dormir(400)
  const aqui = await estado(iphone)
  exige(aqui.cena === la.cena && aqui.quadro >= la.quadro && aqui.quadro < la.quadro + 120, `parou em ${JSON.stringify(la)}, abriu em ${JSON.stringify(aqui)}`)
  await iphone.js(`document.querySelector('[data-acao=carregar]').click()`); await iphone.ate('caixa.open'); await foto(iphone, 'carregar-no-iphone')
  const lista = await iphone.js(`[...caixa.querySelectorAll('button[value^=fora]')].map(b => b.innerText.replace(/\\n/g, ' '))`)
  exige(lista.some(l => /vaga 2/.test(l)), `lista: ${lista}`)
  await iphone.js(`[...caixa.querySelectorAll('button[value^=fora]')].find(b => /vaga 2/.test(b.innerText)).click()`); await dormir(800)
  exige((await estado(iphone)).cena === 'Lab', 'a vaga 2 do outro aparelho não abriu')
  await iphone.js(`dispatchEvent(new Event('pagehide'))`); await dormir(400)
  await mac.cdp('Page.reload'); await mac.ate(`!!window.comecar && !comecar.disabled && !trazer.hidden`)
  exige(/^Continuar do iPhone/.test(await mac.js('trazer.textContent')) && !(await mac.js('continuar.hidden')), 'a volta ao Mac não ofereceu o do iPhone junto com o daqui')
  await foto(mac, 'capa-de-volta')
  // Seguir do iPhone, ou começar de novo, não pode apagar o jogo que estava neste Mac.
  const daqui = await mac.js(`JSON.parse(localStorage.getItem('creature-crunch:auto')).estado.quadros`)
  await mac.apertar('#trazer'); await mac.ate('window.jogo'); await dormir(300)
  await mac.js(`document.querySelector('[data-acao=carregar]').click()`); await mac.ate('caixa.open'); await foto(mac, 'deixados-para-tras')
  await mac.js(`caixa.querySelector('button[value="antes0"]').click()`); await dormir(600)
  const voltou = (await estado(mac)).quadro
  exige(voltou >= daqui && voltou < daqui + 60, `o jogo deste Mac estava no quadro ${daqui} e voltou no ${voltou}`)
  await mac.js(`dispatchEvent(new Event('pagehide'))`); await mac.cdp('Page.reload'); await mac.ate(`!!window.comecar && !comecar.disabled && !continuar.hidden`)
  await mac.apertar('#comecar'); await mac.ate('window.jogo'); await dormir(300)
  exige((await mac.js(`JSON.parse(localStorage.getItem('creature-crunch:antes'))[0].estado.quadros`)) >= voltou, '«Do começo» apagou o jogo que havia')
  const queixas = [...mac.console, ...iphone.console].filter(l => /^(error|exceção|warning)/.test(l)); exige(!queixas.length, queixas.join(' | '))
  console.log(`do Mac ao iPhone e de volta: ${la.cena} quadro ${la.quadro} → ${aqui.quadro}; lista: ${lista.join(' / ')}`)
} catch (erro) { console.error(erro.message); process.exitCode = 1 } finally {
  for (const n of [mac, iphone]) await n.fechar()
  for (const i of ids) for (const v of ['auto', 1, 2, 3]) await fetch(new URL(`/saves/${i}/${v}`, endereco), { method: 'DELETE' })
}
