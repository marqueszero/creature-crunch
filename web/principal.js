import { criarJogo } from '/motor/jogo.js'
import { abrirPacote } from '/web/pacote.js'
import { criarSom } from '/web/som.js'
import { criarSaves } from '/web/saves.js'
import { criarPincel } from '/web/pincel.js'
import { ondeMudou, tamanhoDaTela, TAMANHOS } from '/web/arte.js'
import { criarPrevisao } from '/web/previsao.js'
import { criarCapitulos } from '/web/capitulos.js'

const $ = id => document.getElementById(id)
const palco = $('palco'), pincel = criarPincel(palco, () => { pacote?.redesenho?.esvaziar(); pintarTudo() }), corpo = document.body, caixa = $('caixa')
const opcoes = new URLSearchParams(location.search)
const QUADRO_MS = 1000 / 24
// Os jogos salvos só se copiam entre aparelhos pelo endereço da casa, que tem porta; no site público, cada um fica no seu navegador.
const saves = criarSaves(location.port !== '' && (!opcoes.has('depurar') || opcoes.has('saves'))), { ler } = saves
let pacote, som, jogo, previsao, escala = 1, fator = 1, pausado = false, carregando = false, sujo = true, ponto = null, ultimoSalvo = 0
let desde = 0 // quando este jogo foi aberto neste aparelho
let clique = null // no passeio pelos capítulos: [quadro, x, y, 'e' | 'd'], o clique que faz o momento acontecer

// ---------- tela ----------
function medir() {
  const arte = pacote?.arte ?? '1996', nova = arte !== '1996'
  let cabe = Math.min(innerWidth / 640, innerHeight / 480), faixa = 0
  // «Anterior» e «próximo» ficam fora do palco; sem sobra em volta dele, o palco cede uma faixa embaixo.
  const lado = (innerWidth - 640 * cabe) / 2, emVolta = (innerHeight - 480 * cabe) / 2, noPasseio = !!capitulos.passeio()
  if (noPasseio && lado < 62 && emVolta < 62) cabe = Math.min(innerWidth / 640, (innerHeight - (faixa = 64)) / 480)
  palco.style.bottom = `${faixa}px`; corpo.classList.toggle('passeio-embaixo', noPasseio && lado < 62)
  // A redesenhada ocupa um número par de pontos da tela na largura: em janela par, o palco centrado cai em ponto inteiro.
  if (nova) cabe = Math.floor(640 * cabe * devicePixelRatio / 2) * 2 / devicePixelRatio / 640
  escala = cabe
  // 1996 amplia por número inteiro, sem borrar; a redesenhada é montada no tamanho dela. O navegador reduz ao tamanho certo.
  fator = nova ? TAMANHOS[arte].escala : Math.max(1, Math.min(6, Math.ceil(cabe * devicePixelRatio)))
  palco.width = 640 * fator; palco.height = 480 * fator
  palco.style.width = `${640 * cabe}px`; palco.style.height = `${480 * cabe}px`
  sujo = true; naTela = null; pendente = null; pintado = null
  cursorAtual = undefined
}
let desenhado = '' // o último quadro que foi inteiro à tela: o mouse passeando sobre ele só mexe no cursor
function desenhar() {
  const q = jogo.quadro(), este = `${jogo.estado().quadros} ${pacote.arte} ${JSON.stringify([q.fundo, q.camadas])}`
  if (pintado && este === desenhado && previsao.emDia()) return mostrarCursor(q)
  const frente = previsao.olhar(jogo, ADIANTE_SALA), pronta = pacote.arte === '1996' ? desenhar1996(q) : redesenhar(q, frente)
  if (pacote.arte === '1996') aquecer(q)
  mostrarCursor(q)
  desenhado = pronta ? este : ''
  if (!pronta) sujo = true // as imagens do quadro ainda vêm: a tela segue com o anterior, inteiro
  esperarRede()
}
// A sala abre antes de tudo dela chegar. Se um clique pede um desenho ou um som que ainda está na rede, o jogo e o som param juntos até ele chegar.
let esperando = false, naoEspere = 0
async function esperarRede() {
  if (esperando || pausado || carregando || !som.andando() || performance.now() < naoEspere) return
  const pecas = pacote.arte === '1996' ? [] : montar(jogo.quadro()).pecas
  const vozes = jogo.vozes().filter(v => !som.tocando.has(v.id) && !pacote.somPronto(v.cena, v.arquivo)) // a que já toca pode ser de uma sala que saiu da memória
  if (!vozes.length && (!pecas.length || pacote.redesenho.baixadas(pecas))) return // já veio: só falta abrir
  esperando = carregando = true
  som.parar()
  try { await Promise.all([pecas.length && pacote.redesenho.baixar(pecas), ...vozes.map(v => pacote.som(v.cena, v.arquivo))]) } catch (erro) { console.warn(erro); naoEspere = performance.now() + 10000 } // não vem: o jogo segue sem ele
  esperando = carregando = false; sujo = true
  if (jogo && !pausado && !document.hidden) som.seguir()
}
/** O que vem aí de uma cena: os desenhos dos dois primeiros segundos dela, que ela espera para abrir; os seguintes, segundo a segundo, até onde se sabe; e os sons. */
function oQueVem(cena) {
  const vistos = new Set(), ja = [], depois = []; let n = 0
  if (jogo) for (const f of [jogo.quadro(), ...previsao.olhar(jogo, 288)]) {
    const daqui = f.camadas.filter(([c]) => c === cena)
    if (daqui.length || f.cena === cena) n++
    for (const [, d] of daqui) if (!vistos.has(d)) { vistos.add(d); (n <= 48 ? ja : depois[Math.floor(n / 24) - 2] ??= []).push(d) }
  }
  return [ja, depois.filter(Boolean), n ? new Set(previsao.sons().filter(([c]) => c === cena).map(([, arquivo]) => arquivo)) : null]
}
/** A sala do quadro ainda não chegou: sem ela o palco sairia preto, e passaria por pintado. Fica a imagem anterior. */
const semSala = q => !!q.fundo && !pacote.vista(q.fundo)
function desenhar1996(q) {
  if (semSala(q)) return false
  const pecas = [], fundo = pacote.vista(q.fundo)?.fundo, F = fator
  if (fundo) pecas.push({ k: `${q.fundo}/fundo`, x: 0, y: 0, w: 640 * F, h: 480 * F, desenha: () => pincel.pedaco(fundo, 0, 0, fundo.width, fundo.height, 0, 0, 640 * F, 480 * F) })
  for (const [cena, d] of q.camadas) {
    const folhas = pacote.vista(cena)?.folhas
    if (!folhas) continue
    const [f, sx, sy, w, h, x, y] = pacote.midia.cenas[cena].desenhos[d]
    pecas.push({ k: `${cena}/${d}`, x: x * F, y: y * F, w: w * F, h: h * F, desenha: () => pincel.pedaco(folhas[f], sx, sy, w, h, x * F, y * F, w * F, h * F) })
  }
  repintar(pecas, false)
  return true
}

// Quase toda a sala fica parada de um quadro para o outro: só se pinta de novo o pedaço em que as peças mudaram.
let pintado = null // as peças que estão na tela, sem as imagens; null: pintar tudo
function repintar(pecas, liso) {
  const { width: W, height: H } = palco, partes = pintado ? ondeMudou(pintado, pecas, W, H) : [[0, 0, W, H]]
  pincel.comecar(liso)
  for (const [x, y, x2, y2] of partes) {
    pincel.abrir(x, y, x2 - x, y2 - y)
    for (const p of pecas) if (p.x < x2 && p.y < y2 && p.x + p.w > x && p.y + p.h > y) p.desenha ? p.desenha() : pincel.imagem(p.imagem, p.x, p.y)
    pincel.fechar()
  }
  pintado = pecas.map(({ k, x, y, w, h }) => ({ k, x, y, w, h }))
}
// A placa pode perder a tela (troca de placa, aparelho que dormiu): na volta, pinta tudo.
const pintarTudo = () => { pintado = naTela = null; sujo = true }
palco.addEventListener('contextrestored', pintarTudo)
document.addEventListener('visibilitychange', () => { if (!document.hidden) pintarTudo() })

// Um quadro redesenhado só vai à tela com todas as peças abertas, então ninguém pisca nem aparece pela metade.
// Se a máquina se atrasa, o quadro que esperava aparece assim que fica pronto, e depois vem o mais novo.
const ADIANTE = 12, ADIANTE_SALA = 36 // quadros pedidos antes: meio segundo; cenário, que demora mais a abrir, um e meio
let naTela = null, pendente = null
function montar(q, ver = pacote.vista) {
  const f = ver(q.fundo), pecas = []
  if (f?.nova?.fundo) pecas.push(['fundo', f.nova])
  else if (f?.fundo) pecas.push([() => pincel.pedaco(f.fundo, 0, 0, f.fundo.width, f.fundo.height, 0, 0, palco.width, palco.height), null, { k: `1996/${q.fundo}/fundo`, x: 0, y: 0, w: palco.width, h: palco.height }])
  for (const [cena, d] of q.camadas) {
    const v = ver(cena)
    if (v?.nova) pecas.push([d, v.nova])
    else if (v) { // a redesenhada desta cena não veio: vale a de 1996
      const [folha, sx, sy, w, h, x, y] = pacote.midia.cenas[cena].desenhos[d]
      pecas.push([() => pincel.pedaco(v.folhas[folha], sx, sy, w, h, x * fator, y * fator, w * fator, h * fator), null, { k: `1996/${cena}/${d}`, x: x * fator, y: y * fator, w: w * fator, h: h * fator }])
    }
  }
  return { chave: JSON.stringify([q.fundo, q.camadas, q.camadas.some(([c]) => !ver(c))]), pecas } // com peça faltando é outro quadro: quando ela chega, pinta-se de novo
}
/** As imagens dos quadros que vêm, na ordem em que aparecem. Quadro de outra sala traz o cenário dela; o da mesma já está na tela. */
function queVem(q, frente) {
  const pecas = [], vistos = new Set(), pedir = (chave, qual, c) => { if (c && !vistos.has(chave)) { vistos.add(chave); pecas.push([qual, c]) } }
  const cenario = cena => { const c = pacote.vista(cena)?.nova; if (c?.fundo) pedir(`${cena}/fundo`, 'fundo', c) }
  for (const f of frente.slice(0, ADIANTE)) { if (f.cena !== q.fundo) cenario(f.cena); for (const [cena, d] of f.camadas) pedir(`${cena}/${d}`, d, pacote.vista(cena)?.nova) }
  for (const f of frente.slice(ADIANTE)) if (f.cena !== q.fundo) cenario(f.cena)
  return pecas
}
function redesenhar(q, frente) {
  if (semSala(q)) return false
  const arte = pacote.redesenho, agora = montar(q), proximas = queVem(q, frente), igual = agora.chave === naTela
  arte.baixar(agora.pecas).catch(() => {}) // o que ainda estiver na rede, num pedido só
  arte.prender([...agora.pecas, ...!igual && pendente?.pecas || [], ...proximas], pacote.arte, jogo.estado().quadros)
  if (igual) { pendente = null; adiantar(proximas); return true }
  let imagens = arte.juntar(agora.pecas), feito = agora
  if (!imagens && pendente && pendente.chave !== naTela) { imagens = arte.juntar(pendente.pecas); feito = pendente }
  if (imagens) pintar(feito.chave, imagens)
  adiantar(proximas)
  if (feito === agora && imagens) pendente = null
  else if (imagens || !pendente) pendente = agora
  return pendente === null
}
/** Com a de 1996 na tela, a redesenhada do mesmo quadro vai se abrindo por trás, para a troca não esperar. */
let aquecido = 0
function aquecer(q) {
  if (aquecido++ % 6 || !pacote.outra(q.fundo)?.nova) return
  const { pecas } = montar(q, pacote.outra)
  pacote.redesenho.prender(pecas, pacote.outra(q.fundo).arte, jogo.estado().quadros); pacote.redesenho.juntar(pecas, false)
}
function adiantar(pecas) { pacote.redesenho.baixar(pecas).catch(() => {}); for (const peca of pecas) { if (!pacote.redesenho.cabe()) break; pacote.redesenho.juntar([peca], false) } }
function pintar(chave, coisas) { naTela = chave; repintar(coisas, true) }

// ---------- cursor ----------
let cursorAtual
const cursores = new Map()
function mostrarCursor(q) {
  const id = !q.cursorVisivel ? -1 : ponto ? jogo.mover(ponto) ?? q.cursor : q.cursor
  if (id === cursorAtual) return
  cursorAtual = id
  palco.style.cursor = id === -1 ? 'none' : imagemDoCursor(id)
}
function imagemDoCursor(id) {
  // O roteiro pede o cursor 48 para o Brian (Bedroom 1 Closet, Hall 3) e só existem 0 a 9: o PIXRUN lê um ponteiro nulo, e a seta some em cima dele.
  const c = pacote.cursores[id]
  if (!c) return 'none'
  const n = Math.max(1, Math.min(4, Math.round(escala))), chave = `${id}/${n}` // 128 px é o maior cursor que o navegador aceita
  if (!cursores.has(chave)) {
    const t = document.createElement('canvas'); t.width = c.w * n; t.height = c.h * n
    const p = t.getContext('2d'); p.imageSmoothingEnabled = false; p.drawImage(c.imagem, 0, 0, t.width, t.height)
    cursores.set(chave, `url(${t.toDataURL()}) ${c.x * n} ${c.y * n}, pointer`)
  }
  return cursores.get(chave)
}

// ---------- relógio ----------
let cenaNaTela = null, depoisDaAbertura = null // a sala em que cai quem pular a abertura
const buscarCena = nome => { if (nome && !pacote.pronta(nome)) pacote.preparar(nome).catch(e => e.largada || console.warn(e)) }
async function garantirCenas() {
  // As que o roteiro mandou carregar e as que o jogo vai mostrar nos próximos segundos, que em 1996 às vezes só carregavam na hora.
  const { atual, preparar } = jogo.cenas(), entrou = atual !== cenaNaTela
  if (entrou) previsao.olhar(jogo, ADIANTE_SALA)
  const vem = new Set([...preparar, ...previsao.cenas()])
  if (entrou) {
    cenaNaTela = atual
    corpo.classList.toggle('abertura', naAbertura()); capitulos.entrou(atual)
    if (!naAbertura()) depoisDaAbertura = null
    pacote.soltar(new Set([atual, ...vem, depoisDaAbertura]))
  }
  // Os sons gerais do primeiro segundo contam como parte da sala: sem isso, quem abre o jogo em rede lenta perde o começo da música.
  const logo = entrou ? previsao.sons(24).filter(([cena, arquivo]) => cena === null && !pacote.somPronto(cena, arquivo)) : []
  if (!pacote.pronta(atual) || logo.length) { // a sala da tela primeiro, sem dividir a rede com as outras
    carregando = true
    som.parar()
    try { await Promise.all([pacote.preparar(atual), ...logo.map(s => pacote.som(...s).catch(e => console.warn(e)))]) } catch (erro) { if (!erro.largada) falhar(erro); return false } // largada: já se foi para outra sala, e quem a pediu cuida do resto
    carregando = false
    if (!pausado) som.seguir()
  }
  for (const nome of vem) buscarCena(nome)
  for (const [cena, arquivo] of previsao.sons()) if (cena === null && !pacote.somPronto(cena, arquivo)) pacote.som(cena, arquivo).catch(e => console.warn(e))
  if ([...vem].every(pacote.pronta)) {
    if (depoisDaAbertura) buscarCena(depoisDaAbertura)
    if (pacote.redesenho && !trocandoArte) for (const nome of cenasDaTela()) pacote.trazer(nome, pacote.arte === '1996' ? arteNova() : '1996', true).catch(e => console.warn(nome, e))
  }
  return true
}
// Uma vez por segundo, o que não faz falta sai da memória: imagens e sons gerais fora do que se prevê, e as folhas de 1996 com o botão da arte longe.
let arrumado = 0, pertoDaArte = 0
const folhear = () => { pertoDaArte = performance.now(); if (jogo && pacote.arte !== '1996') pacote.folhear(cenasDaTela()) }
function arrumar() {
  const t = performance.now(); if (t - arrumado < 1000) return
  arrumado = t
  pacote.redesenho?.arrumar(previsao.tudo(), pacote.arte === '1996' ? pacote.outra : pacote.vista)
  pacote.fecharSons([...previsao.sons(), ...jogo.vozes().map(v => [v.cena, v.arquivo])])
  if (corpo.matches('.comando') || $('barra').matches(':focus-within')) pertoDaArte = t
  if (!trocandoArte && t - pertoDaArte > 10000) pacote.guardarFolhas()
}
let ocupado = false
async function passo() {
  requestAnimationFrame(passo)
  if (jogo) som.vigiar()
  if (!jogo || ocupado || pausado || carregando || esperando || caixa.open || capitulos.aberta() || !som.andando()) { if (jogo && sujo && !carregando) { sujo = false; desenhar() } return }
  ocupado = true
  try {
    // Engasgo de mais de meio segundo: o jogo não corre para alcançar, o relógio é que volta.
    if (som.agoraMs() - jogo.tempoMs() > 500) som.acertar(jogo.tempoMs())
    while (jogo.tempoMs() + QUADRO_MS <= som.agoraMs()) {
      if (clique && jogo.estado().quadros >= clique[0]) clicarSozinho()
      jogo.avancar()
      sujo = true
      if (!pacote.pronta(jogo.cenas().atual) && !(await garantirCenas())) return
      if (jogo.pedido()) { desenhar(); som.atualizar(jogo.vozes()); await atender(jogo.pedido()); break }
    }
    if (!jogo) return // o fim do jogo já voltou à capa
    tocarGuardado()
    if (sujo) { sujo = false; som.atualizar(jogo.vozes()); desenhar(); garantirCenas(); arrumar() }
    if (performance.now() - ultimoSalvo > 20000) guardarSemPressa()
  } catch (erro) { falhar(erro) } finally { ocupado = false }
}
function falhar(erro) {
  console.error(erro)
  pausado = true
  som?.parar()
  abrir(`<h2>${textos.t.travou}</h2><p>${escapar(erro.message)}</p>`, [[textos.t.voltarAoAuto, 'auto'], [textos.t.recomecar, 'novo']])
    .then(r => r === 'auto' && ler(vagaDaqui()) ? restaurar(vagaDaqui()) : (jogo = null, comecar())) // o estado travado não vira save
}

// ---------- abertura ----------
const naAbertura = (cena = jogo.cenas().atual) => /^(Intro|Titles)/.test(cena)
// Usa o Esc do original («sair da abertura no fim desta cena»), responde sim e corre até a primeira cena de jogo.
async function pularAbertura() {
  if (!naAbertura() || ocupado || carregando) return
  jogo.tecla(27)
  if (jogo.pedido()) jogo.responder('sim')
  for (let q = 0; q < 24 * 400 && naAbertura() && !jogo.pedido(); q++) jogo.avancar()
  if (await garantirCenas()) som.acertar(jogo.tempoMs())
  sujo = true
}
$('pular').addEventListener('click', e => { e.target.blur(); if (pausado) pausar(false); pularAbertura().catch(falhar) })

// ---------- entrada ----------
const lugar = e => {
  const r = palco.getBoundingClientRect(), x = Math.floor((e.clientX - r.left) / r.width * 640), y = Math.floor((e.clientY - r.top) / r.height * 480)
  return x >= 0 && y >= 0 && x < 640 && y < 480 ? { x, y } : null
}
function clicar(p, botao) {
  if (!p || !jogo || pausado || carregando || caixa.open) return false
  try { sujo = true; clique = null; return !!jogo.ponteiro({ ...p, botao }).rotina } catch (erro) { falhar(erro) }
}

// Dedo: o clique sai ao encostar, e não ao levantar, salvo onde segurar abre o inventário. O dedo é mais largo
// que o contorno do desenho, então vale o alvo mais perto. E como no toque não há cursor que suma para dizer
// «agora não», um anel mostra se valeu, e o toque dado no fim de uma animação espera um instante por ela.
const LARGURA_DO_DEDO = 15, PACIENCIA = 600
let dedo = null, guardado = null
const nadaAqui = p => jogo.mover(p) === 0
function alvoDoDedo(p) {
  if (!jogo.livre() || !nadaAqui(p)) return p
  const alcance = LARGURA_DO_DEDO * 640 / palco.getBoundingClientRect().width
  for (const parte of [.34, .67, 1]) for (let g = 0; g < 8; g++) {
    const q = { x: Math.round(p.x + Math.cos(g * Math.PI / 4) * alcance * parte), y: Math.round(p.y + Math.sin(g * Math.PI / 4) * alcance * parte) }
    if (q.x >= 0 && q.y >= 0 && q.x < 640 && q.y < 480 && !nadaAqui(q)) return q
  }
  return p
}
function segurarServe(p) {
  const { atores } = pacote.roteiro.cenas[jogo.cenas().atual], nome = jogo.toca(p)
  return !!atores.find(a => a.nome === nome)?.rotinas.RightClicked
}
function anel(e, valeu) {
  const a = document.createElement('i'); a.className = valeu ? 'anel valeu' : 'anel'
  a.style.left = `${e.clientX}px`; a.style.top = `${e.clientY}px`
  a.addEventListener('animationend', () => a.remove()); corpo.append(a)
}
function tocar(e, p, botao) {
  if (!jogo || pausado || carregando || caixa.open) return
  guardado = null
  if (jogo.livre()) return anel(e, clicar(p, botao))
  anel(e, false); guardado = { e, p, botao, ate: performance.now() + PACIENCIA }
}
function tocarGuardado() {
  if (!guardado || !jogo?.livre()) return
  const { e, p, botao, ate } = guardado; guardado = null
  if (performance.now() <= ate) anel(e, clicar(botao === 'direito' ? p : alvoDoDedo(p), botao))
}
palco.addEventListener('contextmenu', e => e.preventDefault())
palco.addEventListener('pointerdown', e => {
  e.preventDefault()
  if (som && !som.andando() && !pausado && !carregando) som.seguir()
  ponto = lugar(e)
  if (e.pointerType === 'mouse') return clicar(ponto, e.button === 2 || e.ctrlKey ? 'direito' : 'esquerdo')
  if (!ponto || !jogo || !e.isPrimary) return
  const p = alvoDoDedo(ponto)
  if (!segurarServe(p)) return tocar(e, p, 'esquerdo')
  dedo = { e, p, espera: setTimeout(() => { dedo = null; tocar(e, p, 'direito') }, 420) }
})
addEventListener('pointerup', () => { if (dedo) { clearTimeout(dedo.espera); const { e, p } = dedo; dedo = null; tocar(e, p, 'esquerdo') } })
addEventListener('pointercancel', () => { clearTimeout(dedo?.espera); dedo = null })
let sumir
const mostrarComandos = (sim, ms) => { if (sim && !corpo.classList.contains('comando')) folhear(); corpo.classList.toggle('comando', sim); clearTimeout(sumir); sumir = setTimeout(() => corpo.classList.remove('comando'), ms) }
// Um toque limpo não gera movimento: no celular, tocar fora do palco é que chama os comandos, e tocar de novo os guarda.
addEventListener('pointerdown', e => {
  if (!jogo || e.pointerType === 'mouse' || caixa.open) return
  if ($('barra').contains(e.target)) mostrarComandos(true, 5000)
  else if (!e.target.closest?.('button')) mostrarComandos(!lugar(e) && !corpo.classList.contains('comando'), 5000)
})
addEventListener('pointermove', e => {
  if (e.pointerType !== 'mouse') { if ($('barra').contains(e.target)) mostrarComandos(true, 5000); return }
  ponto = lugar(e); if (jogo) sujo = true
  // Os comandos aparecem só quando o mouse sai do palco ou chega ao canto deles.
  const perto = !lugar(e) || (e.clientX > innerWidth - 130 && e.clientY < 260 && e.clientY < innerHeight * .5 && $('barra').matches(':hover'))
  mostrarComandos(perto || e.clientY < 6, 2500)
})
addEventListener('keydown', e => {
  if (!jogo || caixa.open || e.metaKey || e.altKey || e.repeat) return
  const codigo = e.key === 'Escape' ? 27 : e.key === 'Enter' ? 13 : e.key === 'Backspace' ? 8 : e.key === 'Tab' ? 9
    : e.ctrlKey && /^[a-z]$/i.test(e.key) ? e.key.toLowerCase().charCodeAt(0) - 96 : e.key.length === 1 && !e.ctrlKey ? e.key.charCodeAt(0) : 0
  if (!codigo || codigo > 127) return
  e.preventDefault()
  if (pausado || carregando) return
  try { jogo.tecla(codigo); sujo = true } catch (erro) { falhar(erro) }
})

// ---------- pausa, salvar, caixas ----------
function pausar(sim) {
  pausado = sim
  corpo.classList.toggle('pausado', sim)
  textos.por(document.querySelector('[data-acao=pausar]'), sim ? 'continuar' : 'pausar')
  if (sim) folhear()
  sim ? som.parar() : som.seguir()
}
$('barra').addEventListener('focusin', () => jogo && folhear())
let ultimaSaida = 0
document.addEventListener('visibilitychange', () => {
  if (!jogo) return
  if (document.hidden) { guardar('auto'); som.parar(); ultimaSaida = Date.now(); return }
  if (!pausado && !carregando) som.seguir()
  maisNovoFora(Math.max(desde, ultimaSaida)).then(s => s && avisar(textos.t.jogouFora(aparelho(s))))
})
addEventListener('pagehide', () => jogo && guardar('auto'))

const escapar = t => String(t).replace(/[&<>"]/g, c => `&#${c.charCodeAt(0)};`)
function abrir(html, botoes) {
  caixa.innerHTML = `<form method="dialog">${html}<div class="linha">${botoes.map(([nome, valor, classe]) => `<button value="${valor}" class="${classe ?? ''}">${nome}</button>`).join('')}</div></form>`
  caixa.returnValue = ''
  caixa.showModal()
  return new Promise(ok => caixa.addEventListener('close', () => ok(caixa.returnValue), { once: true }))
}
function avisar(texto) {
  const a = $('aviso'); a.textContent = texto; a.classList.add('visivel')
  clearTimeout(avisar.t); avisar.t = setTimeout(() => a.classList.remove('visivel'), 2200)
}
const miniatura = () => { const mini = document.createElement('canvas'); mini.width = 96; mini.height = 72; mini.getContext('2d').drawImage(palco, 0, 0, 96, 72); return mini }
const retrato = () => ({ quando: Date.now(), desde, cena: jogo.cenas().atual, ...capitulos.passeio() && { lugar: capitulos.passeio().id }, estado: jogo.salvar() })
let vezDoSalvo = 0
function guardar(vaga) {
  ultimoSalvo = performance.now(); vezDoSalvo++
  if (vaga === 'auto') vaga = vagaDaqui()
  try { saves.guardar(vaga, { ...retrato(), mini: miniatura().toDataURL('image/jpeg', .7) }); return true } catch (erro) { console.warn('save', erro); return false }
}
/** O automático, com o jogo andando: buscar a miniatura na placa pararia a tela, então ela vem por trás e o save se grava quando chega. */
function guardarSemPressa() {
  ultimoSalvo = performance.now()
  const vez = ++vezDoSalvo, vaga = vagaDaqui(), s = retrato()
  miniatura().toBlob(b => {
    const leitor = new FileReader()
    leitor.onload = () => { if (vez === vezDoSalvo && jogo && vaga === vagaDaqui()) try { saves.guardar(vaga, { ...s, mini: leitor.result }) } catch (erro) { console.warn('save', erro) } } // outro save, mais novo, passou na frente
    if (b) leitor.readAsDataURL(b)
  }, 'image/jpeg', .7)
}
function deixarDeLado() {
  if (jogo && !jogo.fim()) guardar('auto')
  saves.preservar()
}
async function restaurar(vaga) {
  const s = typeof vaga === 'string' ? ler(vaga) : vaga
  if (!s) return
  if (vaga !== 'auto' && vaga !== 'passeio') deixarDeLado()
  if (vaga !== 'passeio') sairDoPasseio()
  try { jogo ??= abrirJogo(); jogo.restaurar(s.estado) } catch (erro) { console.error(erro); avisar(textos.t.saveVelho); return }
  await entrar()
}
const aparelho = s => s.nome === 'computador' ? textos.t.computador : s.nome
const hora = s => new Date(s.quando).toLocaleString(textos.lingua === 'pt' ? 'pt-BR' : undefined, { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' })
const linha = (valor, nome, s, vazia) =>
  `<button class="vaga" value="${valor}" ${!s && vazia ? 'disabled' : ''}><span>${escapar(nome)}<br><small>${s ? hora(s) : textos.t.vazia}</small></span>${s ? `<img src="${escapar(s.mini)}" width="64" height="48" alt="">` : ''}</button>`
const linhaDaVaga = (vaga, nome, vazia) => linha(vaga, nome, ler(vaga), vazia)
const vagas = vazia => [1, 2, 3].map(n => linhaDaVaga(n, `${textos.t.vaga} ${n}`, vazia)).join('')
async function telaSalvar() {
  const v = await abrir(`<h2>${textos.t.qualVaga}</h2>${vagas(false)}`, [[textos.t.voltar, '', 'fraco']])
  if (v) avisar(guardar(v) ? textos.t.salvo(v) : textos.t.naoSalvou)
  return !!v
}
async function telaCarregar() {
  const { t } = textos, fora = await saves.dosOutros(), antes = ler('antes') ?? []
  const v = await abrir(`<h2>${t.carregar}</h2>${linhaDaVaga('auto', t.automatico, true)}${vagas(true)}${fora.length ? `<h3>${t.deOutro}</h3>` : ''}${
    fora.slice(0, 4).map((s, i) => linha(`fora${i}`, `${aparelho(s)} · ${s.vaga === 'auto' ? t.automatico.toLowerCase() : `${t.vaga.toLowerCase()} ${s.vaga}`}`, s)).join('')}${antes.length ? `<h3>${t.anteriores}</h3>` : ''}${
    antes.map((s, i) => linha(`antes${i}`, t.anterior, s)).join('')}`, [[t.voltar, '', 'fraco']])
  if (v.startsWith('fora')) await trazer(fora[+v.slice(4)])
  else if (v.startsWith('antes')) await restaurar(antes[+v.slice(5)])
  else if (v) await restaurar(v)
}
async function trazer(s) {
  const inteiro = await saves.trazer(s)
  if (inteiro) await restaurar(inteiro); else avisar(textos.t.naoTrouxe)
}
// As poucas falas do programa que a edição brasileira deixou em inglês, e sem a interrogação nas duas.
const EM_PORTUGUES = {
  'Exit Intro at the end of this scene': 'Sair da abertura no fim desta cena?',
  'Are you sure you want to exit Creature Crunch': 'Quer mesmo sair do Creature Crunch?',
  'Hope you enjoyed playing Creature Crunch': 'Espero que você tenha gostado do Creature Crunch.',
  'Do you wish to save this game?': 'Quer salvar o jogo?',
}
async function atender(p) {
  som.parar()
  if (p.tipo === 'salvar') jogo.responder(await telaSalvar())
  else if (p.tipo === 'mensagem') {
    const r = await abrir(`<h2>Creature Crunch</h2><p>${escapar(textos.lingua === 'pt' ? EM_PORTUGUES[p.texto] ?? p.texto : p.botoes === 'ok' || /[?.!]$/.test(p.texto) ? p.texto : `${p.texto}?`)}</p>`, p.botoes === 'ok' ? [['OK', 'ok']] : [[textos.t.nao, 'nao', 'fraco'], [textos.t.sim, 'sim']])
    jogo.responder(r || (p.botoes === 'ok' ? 'ok' : 'nao'))
  } else {
    if (/^(Final|Credits)/.test(jogo.cenas().atual)) saves.apagar(vagaDaqui()) // acabou: não há de onde continuar
    corpo.classList.remove('jogando', 'abertura'); $('barra').hidden = true; jogo = null; som.acertar(0); sairDoPasseio(); atualizarCapa(); return
  }
  if (!pausado) som.seguir()
}
$('barra').addEventListener('click', async e => {
  const acao = e.target.dataset?.acao
  if (!acao || !jogo) return
  e.target.blur()
  if (acao === 'pausar') return pausar(!pausado)
  if (acao === 'tela') return document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen?.()
  som.parar()
  await (acao === 'salvar' ? telaSalvar() : acao === 'capitulos' ? telaCapitulos() : telaCarregar())
  if (!pausado && !carregando) som.seguir()
})
const volume = $('volume')
volume.value = localStorage.getItem('creature-crunch:volume') ?? 1
volume.addEventListener('input', () => { som?.volumeGeral(+volume.value); localStorage.setItem('creature-crunch:volume', volume.value) })

// ---------- idioma ----------
// Português é o jogo dele; English são as vozes da edição americana, e a tela vai junto. Qual vem primeiro: textos.js. A escolha é deste aparelho, não do save:
// qualquer save abre nas duas, porque as duas têm as mesmas cenas, variáveis e clipes na mesma ordem.
let troca = null // a troca em curso: quem abre um jogo espera por ela
function trocarVoz(qual) {
  if (pacote && !troca && qual !== pacote.lingua) troca = trocarJa(qual).finally(() => { troca = null })
}
async function trocarJa(qual) {
  textos.vestir(qual)
  while (ocupado || carregando) await new Promise(requestAnimationFrame)
  carregando = true
  som?.parar()
  try {
    await pacote.falar(qual)
    textos.lembrar(qual)
    if (jogo) { // segue do mesmo quadro, com as falas da outra
      const estado = jogo.salvar()
      jogo = abrirJogo(); jogo.restaurar(estado)
      som.acertar(jogo.tempoMs())
      expor()
    }
  } catch (erro) { console.warn(erro); avisar(textos.t.naoTrocouLingua) }
  carregando = false
  sujo = true
  textos.vestir(pacote.lingua); nomear()
  if (jogo && !pausado && !document.hidden) som.seguir()
}
for (const b of document.querySelectorAll('[data-voz]')) b.addEventListener('click', () => { b.blur(); trocarVoz(b.dataset.voz) })

// ---------- arte ----------
// A de 1996 ou a redesenhada, no tamanho que a tela pede. A escolha é deste aparelho; o jogo nem para enquanto a outra chega.
const ARTE = 'creature-crunch:arte'
const marcarArte = nova => { for (const b of document.querySelectorAll('[data-arte]')) b.setAttribute('aria-pressed', (b.dataset.arte === 'nova') === nova) }
const arteNova = () => opcoes.get('arte') in TAMANHOS ? opcoes.get('arte') : tamanhoDaTela()
const cenasDaTela = () => { const q = jogo.quadro(); return new Set([q.fundo, ...q.camadas.map(([cena]) => cena)].filter(Boolean)) }
let trocandoArte = null, pedida = null // a arte que a pessoa pediu por último, mesmo que ainda esteja a caminho
/** A tela só vira quando o quadro inteiro da outra arte está aberto: com ela à mão, é no mesmo instante, sem tela preta. */
async function trocarArte(qual) {
  const alvo = qual === '1996' ? qual : arteNova(), vez = trocandoArte = {}
  pedida = qual; marcarArte(qual !== '1996')
  try {
    if (alvo === pacote.arte) return
    if (jogo) {
      await Promise.all([...cenasDaTela()].map(nome => pacote.trazer(nome, alvo)))
      for (const ate = performance.now() + 2000; alvo !== '1996' && vez === trocandoArte && performance.now() < ate;) {
        const { pecas } = montar(jogo.quadro(), nome => pacote.outra(nome)?.arte === alvo ? pacote.outra(nome) : pacote.vista(nome))
        pacote.redesenho.prender(pecas, alvo, jogo.estado().quadros)
        if (pacote.redesenho.juntar(pecas)) break
        await new Promise(ok => setTimeout(ok, 4))
      }
    }
    if (vez !== trocandoArte) return // trocaram de novo no meio
    pacote.trocarArte(alvo)
    medir()
    if (jogo && !carregando) { sujo = false; desenhar() }
  } finally { if (vez === trocandoArte) trocandoArte = null }
}
for (const b of document.querySelectorAll('[data-arte]')) b.addEventListener('click', () => {
  b.blur(); localStorage.setItem(ARTE, b.dataset.arte)
  const demora = setTimeout(() => jogo && b.dataset.arte === 'nova' && avisar(textos.t.trazendoArte), 400)
  trocarArte(b.dataset.arte).catch(erro => { console.warn(erro); avisar(textos.t.naoTrocouArte) }).finally(() => clearTimeout(demora))
})

// ---------- capítulos ----------
// Passear não mexe no jogo da pessoa: ele é guardado ao entrar, e daí em diante o automático grava numa vaga à parte.
const vagaDaqui = () => capitulos.passeio() ? 'passeio' : 'auto'
const sairDoPasseio = () => { clique = null; if (capitulos.passeio()) { capitulos.sair(); medir() } }
let fechou = null, mornas = []
function soltarFrias() {
  const { atual, preparar } = jogo?.cenas() ?? { preparar: [] }
  pacote.soltar(new Set([...mornas, atual, ...preparar, ...jogo ? previsao.cenas() : [], depoisDaAbertura, pacote.roteiro.inicial, ler('auto')?.cena]))
}
const capitulos = criarCapitulos({
  lingua: () => pacote?.lingua ?? 'pt', avisar,
  async ir(item, estado) {
    clique = null
    await ligarSom()
    jogo ??= abrirJogo(); jogo.restaurar(estado)
    if (item.clique) clique = [...item.clique]
    await entrar()
    for (const ate = performance.now() + 4000; pacote.arte !== '1996' && montar(jogo.quadro()).chave !== naTela && performance.now() < ate;) await new Promise(requestAnimationFrame)
  },
  /** Vai buscando a sala; as três últimas ficam à mão, com as do jogo que estiver aberto. */
  aquecer(cena) {
    mornas = [cena, ...mornas.filter(c => c !== cena)].slice(0, 3)
    if (!pacote || pacote.pronta(cena)) return
    soltarFrias(); buscarCena(cena)
  },
  esfriar() { mornas = mornas.filter(c => pacote?.pronta(c)); if (pacote) soltarFrias() },
  meuJogo: () => capitulos.passeio() && ler('auto') ? { voltar: () => restaurar('auto') } : null,
  parado: () => { const s = !capitulos.passeio() && ler('passeio'), item = s && capitulos.doId(s.lugar); return item ? { ...item, voltar: () => seguirPasseio(s, item) } : null },
  aoFechar: () => fechou?.(),
})
async function seguirPasseio(s, item) { guardarMeu(); await ligarSom(); capitulos.marcar(item); await restaurar('passeio') }
const guardarMeu = () => { if (jogo && !jogo.fim() && !capitulos.passeio()) guardar('auto') }
function telaCapitulos(id) { guardarMeu(); return new Promise(ok => { fechou = ok; capitulos.mostrar(id) }) }
function clicarSozinho() {
  const [, x, y, b] = clique, r = palco.getBoundingClientRect(); clique = null
  jogo.ponteiro({ x, y, botao: b === 'd' ? 'direito' : 'esquerdo' })
  anel({ clientX: r.left + (x + .5) * r.width / 640, clientY: r.top + (y + .5) * r.height / 480 }, true)
}
const nomear = () => { capitulos.renomear(); if (deFora) $('trazer').textContent = textos.t.continuarDo(aparelho(deFora), hora(deFora)) }
$('ver-capitulos').addEventListener('click', e => { if (e.detail) e.target.blur(); telaCapitulos() })
capitulos.onde.addEventListener('click', () => document.querySelector('[data-acao=capitulos]').click())

// ---------- começo ----------
const novo = () => criarJogo({ roteiro: pacote.roteiro, midia: pacote.midia, cobre: pacote.cobre, semente: +(opcoes.get('semente') ?? Date.now() % 2147483647) })
function abrirJogo() { previsao = criarPrevisao(novo); return previsao.vigiar(novo()) }
async function entrar() {
  desde = Date.now()
  corpo.classList.add('jogando'); $('barra').hidden = false
  pausar(false)
  medir()
  cenaNaTela = null
  depoisDaAbertura = naAbertura() ? previsao.depoisDaAbertura(jogo, naAbertura) : null
  if (!(await garantirCenas())) return
  som.acertar(jogo.tempoMs())
  sujo = true
  expor()
}
const expor = () => { if (opcoes.has('depurar')) Object.assign(window, { jogo, som, pacote, pagina: { pincel, garantirCenas, desenhar, alvoDoDedo, capitulos, vezDoClique: () => clique, quadroNaTela: () => pacote.arte === '1996' || montar(jogo.quadro()).chave === naTela } }) }
async function comecar() { deixarDeLado(); sairDoPasseio(); jogo = abrirJogo(); jogo.iniciar(); await entrar() }
function atualizarCapa() {
  $('comecar').disabled = false
  $('continuar').hidden = !ler('auto')
  textos.por($('comecar'), ler('auto') ? 'doComeco' : 'jogar')
  $('ver-capitulos').hidden = false; nomear()
  mostrarDeFora()
}
// Jogou por último em outro aparelho: a capa oferece seguir de lá.
// Compara com a hora em que o jogo daqui foi aberto: uma aba esquecida grava sozinha e pareceria mais nova.
const maisNovoFora = async depois => (await saves.dosOutros()).find(s => s.vaga === 'auto' && s.quando > depois) ?? null
let deFora = null
async function mostrarDeFora() {
  const aqui = ler('auto')
  deFora = await maisNovoFora(aqui?.desde ?? aqui?.quando ?? 0)
  $('trazer').hidden = !deFora
  if (!deFora) return
  nomear()
  if (!jogo) buscarCena(deFora.cena)
}
/** Os sons gerais do primeiro segundo de um jogo (null: um novo), para o botão não esperar por eles. */
function primeirosSons(estado) {
  try {
    const j = novo(), p = criarPrevisao(novo); estado ? j.restaurar(estado) : j.iniciar(); p.olhar(j, 24)
    for (const [cena, arquivo] of p.sons(24)) if (cena === null) pacote.som(null, arquivo).catch(e => console.warn(e))
  } catch (erro) { console.warn(erro) } // save velho: quem avisa é o botão
}
const ligarSom = () => { som ??= criarSom(pacote); som.volumeGeral(+volume.value); return Promise.all([som.seguir(), troca]) }
$('comecar').addEventListener('click', async () => { await ligarSom(); comecar().catch(falhar) })
$('continuar').addEventListener('click', async () => { await ligarSom(); restaurar('auto') })
$('trazer').addEventListener('click', async () => { const s = deFora; await ligarSom(); trazer(s).catch(falhar) })
addEventListener('resize', () => {
  medir()
  clearTimeout(medir.t); medir.t = setTimeout(() => pacote && pedida && pedida !== '1996' && trocarArte('nova'), 400) // a janela mudou: talvez seja outro tamanho
})

try {
  pacote = await abrirPacote(); pacote.oQueVem = oQueVem; pacote.redesenho?.naPlaca(pincel.guardar)
  await Promise.all(pacote.cursores.map(async c => { c.imagem = new Image(); c.imagem.src = c.png; await c.imagem.decode() }))
  if (textos.lingua !== 'pt') await pacote.falar(textos.lingua).catch(e => console.warn(e))
  if (pacote.lingua !== textos.lingua) textos.vestir(pacote.lingua) // as vozes não vieram: a tela acompanha o que se vai ouvir
  if (pacote.redesenho) {
    const qual = opcoes.get('arte') ?? localStorage.getItem(ARTE) ?? 'nova'
    marcarArte(qual !== '1996'); await trocarArte(qual)
  } else for (const e of document.querySelectorAll('.arte')) e.hidden = true
  // Enquanto ele olha a capa: primeiro a sala em que parou, depois o começo, com os primeiros sons.
  if (ler('auto')?.cena in pacote.midia.cenas) buscarCena(ler('auto').cena)
  atualizarCapa()
  if (location.hash.length > 1) telaCapitulos(location.hash.slice(1)) // o endereço pode levar a um capítulo ou momento: /#lavanderia, /#lavanderia-rex
  pincel.preparar()
  buscarCena(pacote.roteiro.inicial)
  for (const estado of [null, ler('auto')?.estado]) if (estado !== undefined) primeirosSons(estado)
  requestAnimationFrame(passo)
} catch (erro) {
  console.error(erro)
  textos.por($('comecar'), 'naoCarregou')
  avisar(erro.message)
}

// O iPhone não deixa página virar tela cheia; lá o caminho é «Adicionar à Tela de Início».
if (!document.documentElement.requestFullscreen) document.querySelector('[data-acao=tela]').hidden = true
