// Capítulos e momentos (ferramentas/capitulos.mjs, web/capitulos.js):
//   1. os dados gravados são os que o motor de hoje faria (acusa capítulo velho);
//   2. no motor, em português e em inglês: cada um abre, anda e o clique dele chama a rotina certa;
//   3. na página, com Chromium de verdade: cada um abre na cena certa e o quadro aparece, nas duas vozes;
//   4. o jogo salvo da pessoa continua igual depois de passear, gravar sozinho, chegar ao fim e recarregar.
//   node teste/capitulos.mjs [--so motor|pagina|saves] [--juntos 6] [--parte 1/1]      o servidor de teste sobe sozinho
import { spawn } from 'node:child_process'
import { join } from 'node:path'
import { parseArgs } from 'node:util'
import { criarJogo } from '../motor/jogo.js'
import { anda, atender, chamou } from '../ferramentas/momentos-acha.mjs'
import { conferir, montar } from '../ferramentas/capitulos.mjs'
import { abrir, dormir } from './navegador.mjs'
import { abrirPacote, json, PASTA } from './pacote.mjs'

const { values: op } = parseArgs({ options: { so: { type: 'string' }, juntos: { type: 'string', default: '6' }, parte: { type: 'string', default: '1/1' } } })
const [parte, partes] = op.parte.split('/').map(Number), falhas = [], comeco = Date.now(), vale = q => !op.so || op.so === q
const tudo = montar(), itens = tudo.lista.capitulos.flatMap(c => [c, ...c.momentos.map(m => ({ ...m, em: c.id }))]).filter((_, n) => n % partes === parte - 1)
const receitas = new Map(json(import.meta.dirname, '../ferramentas/capitulos.json').momentos.map(m => [m.id, m]))
/** As cenas do momento até o quadro em que a página já estava quando se olhou (o clique pode sair 1 quadro depois de abrir). */
function passaPor(i, lingua, ate) {
  const j = criarJogo(abrirPacote(PASTA, lingua)), cenas = new Set(); j.restaurar(tudo.estados.get(i.id))
  while (j.estado().quadros <= ate && !j.fim()) {
    if (i.clique && j.estado().quadros === i.clique[0]) { j.ponteiro({ x: i.clique[1], y: i.clique[2], botao: i.clique[3] === 'd' ? 'direito' : 'esquerdo' }); atender(j) }
    cenas.add(j.quadro().cena); anda(j)
  }
  return cenas.add(j.quadro().cena)
}
const diz = texto => console.log(`${texto} · ${((Date.now() - comeco) / 1000).toFixed(0)} s`)

if (vale('motor')) {
  falhas.push(...conferir(undefined, tudo))
  for (const lingua of ['pt', 'en']) {
    const pacote = abrirPacote(PASTA, lingua)
    for (const i of itens) {
      const j = criarJogo(pacote), erra = t => falhas.push(`${i.id} (${lingua}): ${t}`)
      try {
        j.restaurar(tudo.estados.get(i.id))
        if (j.quadro().cena !== i.cena) erra(`abre em ${j.quadro().cena}, devia ser ${i.cena}`)
        for (let q = 0; q < 72 && !j.fim(); q++) {
          if (i.clique && j.estado().quadros === i.clique[0]) {
            const [, x, y, b] = i.clique, cena = j.quadro().cena, fez = chamou(j.ponteiro({ x, y, botao: b === 'd' ? 'direito' : 'esquerdo' }), cena), quem = receitas.get(i.id).r.h.at(-1)[4]
            atender(j); if (fez !== quem) erra(`o clique chamou ${fez}, devia chamar ${quem}`)
          }
          anda(j)
        }
      } catch (erro) { erra(erro.message) }
    }
  }
  diz(`motor: ${itens.length} pontos nas duas línguas, ${falhas.length} falhas`)
}

if (vale('pagina') || vale('saves')) {
  const servidor = spawn(process.execPath, [join(import.meta.dirname, 'servir.mjs'), '0'], { stdio: ['ignore', 'pipe', 'inherit'] })
  const url = await new Promise(ok => servidor.stdout.once('data', d => ok(String(d).trim())))
  const pagina = async lingua => {
    const n = await abrir(`${url}?depurar&arte=p`, { largura: 1000, altura: 600 })
    await n.jogar(lingua); await n.js('pagina.capitulos.lista().then(() => 1)')
    return n
  }
  try {
    if (vale('pagina')) {
      const fila = ['pt', 'en'].flatMap(lingua => itens.map(i => [lingua, i])), antes = falhas.length; let feitos = 0
      await Promise.all(Array.from({ length: +op.juntos }, async (_, k) => {
        let lingua = k % 2 ? 'en' : 'pt', n = await pagina(lingua)
        try {
          for (let t; (t = fila.splice(Math.max(0, fila.findIndex(f => f[0] === lingua)), 1)[0]);) {
            const [l, i] = t
            if (l !== lingua) { await n.fechar(); lingua = l; n = await pagina(lingua) }
            const esperar = !(feitos % 8) // o motor já provou todos os cliques; aqui, de 8 em 8 se espera o clique sair sozinho na página
            const r = await n.js(`(async () => {
              const item = pagina.capitulos.doId(${JSON.stringify(i.id)}); if (!item) return { falta: 'não está na lista' }
              if (!(await pagina.capitulos.abrir(item))) return { falta: 'não abriu' }
              for (const ate = performance.now() + 10000; !pagina.quadroNaTela() && performance.now() < ate;) await new Promise(ok => setTimeout(ok, 50)) // com a máquina cheia, a primeira arte demora
              const cena = jogo.cenas().atual, quadros = jogo.estado().quadros, pintou = pagina.quadroNaTela() || !!item.clique
              for (const ate = performance.now() + 5000; ${esperar} && pagina.vezDoClique() && performance.now() < ate;) await new Promise(ok => setTimeout(ok, 15))
              const c = document.createElement('canvas'); c.width = c.height = 24; const p = c.getContext('2d'); p.drawImage(palco, 0, 0, 24, 24)
              const luz = p.getImageData(0, 0, 24, 24).data.reduce((a, v, k) => k % 4 === 3 ? a : a + v, 0) / 1728
              return { cena, quadros, pintou, esperando: !!pagina.vezDoClique(), luz, aqui: pagina.capitulos.passeio()?.id, voz: pacote.lingua } })()`).catch(e => ({ falta: e.message }))
            const erra = x => falhas.push(`${i.id} (${lingua}, página): ${x}`)
            if (r.falta) erra(r.falta)
            else {
              if (r.cena !== i.cena && !passaPor(i, lingua, r.quadros).has(r.cena)) erra(`abriu em ${r.cena}, devia ser ${i.cena}`)
              if (!r.pintou) erra('o quadro não apareceu'); if (esperar && r.esperando) erra('o clique não saiu'); if (r.aqui !== i.id) erra(`está em ${r.aqui}`); if (r.voz !== lingua) erra(`voz ${r.voz}`)
              if (r.luz < 1 && !/^(Titles|Intro)/.test(i.cena)) erra('tela preta')
            }
            feitos++
          }
        } finally { falhas.push(...n.console.filter(l => /^exceção/.test(l))); await n.fechar() }
      }))
      diz(`página: ${feitos} aberturas, ${falhas.length - antes} falhas`)
    }
    if (vale('saves')) {
      const n = await pagina('pt'), antes = falhas.length, confere = (sim, oque) => sim || falhas.push(`saves: ${oque}`), auto = () => n.js(`localStorage.getItem('creature-crunch:auto')`)
      const item = id => `pagina.capitulos.doId('${id}')`, ir = id => n.js(`pagina.capitulos.abrir(${item(id)})`), esconder = () => n.js(`dispatchEvent(new Event('pagehide'))`)
      try {
        // O jogo da pessoa: uma partida que já saiu da abertura.
        await n.js(`jogo.restaurar(${JSON.stringify(tudo.estados.get('biblioteca'))}); pagina.garantirCenas().then(() => 1)`); await esconder()
        const cena = () => auto().then(a => JSON.parse(a).cena)
        confere(await cena() === 'Library', 'o jogo da pessoa não foi guardado')
        await ir('cozinha'); const meu = await auto()
        confere(JSON.parse(meu).cena === 'Library', 'entrar num capítulo trocou o jogo da pessoa')
        await esconder(); confere(await auto() === meu, 'o passeio gravou por cima do jogo da pessoa')
        confere(JSON.parse(await n.js(`localStorage.getItem('creature-crunch:passeio')`)).lugar === 'cozinha', 'o passeio não ficou na vaga dele')
        // Seta do teclado: próximo e anterior; as letras continuam do jogo.
        const tecla = async key => { for (const type of ['keyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key, code: key }) }, em = id => n.ate(`pagina.capitulos.passeio()?.id === '${id}'`)
        await tecla('ArrowRight'); await em('fornalha'); await tecla('ArrowLeft'); await em('cozinha'); await n.apertar('#passeio .depois'); await em('fornalha')
        // Até o fim do jogo: acaba o passeio, e não o jogo guardado.
        await ir('creditos'); await n.js(`(() => { while (!jogo.fim()) { jogo.avancar(); if (jogo.pedido() && jogo.pedido().tipo !== 'fim') jogo.responder('sim') } })()`)
        await n.ate(`!document.body.classList.contains('jogando') || !!jogo.fim()`); await dormir(400)
        confere(await auto() === meu, 'chegar aos créditos no passeio apagou o jogo da pessoa')
        await n.cdp('Page.reload'); await n.ate('!!document.querySelector("#comecar") && !comecar.disabled', 20000)
        confere(await n.js('!document.querySelector("#continuar").hidden'), 'a capa perdeu o Continuar')
        await n.apertar('#continuar'); await n.ate('window.jogo && window.pagina', 20000)
        confere(await n.js('jogo.cenas().atual') === 'Library', 'Continuar não voltou ao jogo da pessoa'); confere(await n.js('!pagina.capitulos.passeio()'), 'Continuar abriu como passeio')
        // Do passeio de volta ao jogo da pessoa, pela tela.
        await n.js('pagina.capitulos.lista().then(() => 1)'); await ir('piscina'); await n.js('pagina.capitulos.mostrar()'); await n.apertar('#capitulos .meu')
        await n.ate(`!pagina.capitulos.aberta() && jogo.cenas().atual === 'Library'`); confere(await n.js('!pagina.capitulos.passeio() && document.querySelector("#passeio").hidden'), 'voltar ao jogo deixou o passeio ligado')
        // Quem salva e abre uma vaga no meio do passeio também não perde o dele: vai para «Jogo anterior».
        await ir('estufa'); await n.js(`document.querySelector('[data-acao=salvar]').click()`); await n.ate('caixa.open'); await n.apertar('#caixa [value="1"]'); await n.ate('!caixa.open'); await dormir(200) // o fechamento da caixa é contado depois
        await n.js(`document.querySelector('[data-acao=carregar]').click()`); await n.ate('caixa.open'); await n.apertar('#caixa [value="1"]'); await n.ate('!pagina.capitulos.passeio()')
        confere(JSON.parse(await n.js(`localStorage.getItem('creature-crunch:antes')`))?.some(s => s.cena === 'Library'), 'abrir uma vaga no passeio perdeu o jogo da pessoa')
      } catch (erro) { falhas.push(`saves: ${erro.message}`) } finally { falhas.push(...n.console.filter(l => /^exceção/.test(l))); await n.fechar() }
      diz(`saves: ${falhas.length - antes} falhas`)
    }
  } finally { servidor.kill() }
}
console.log(falhas.length ? `${falhas.slice(0, 40).join('\n')}\n${falhas.length} falhas` : `tudo certo: ${tudo.lista.capitulos.length} capítulos, ${receitas.size} momentos`)
process.exit(falhas.length ? 1 : 0)
