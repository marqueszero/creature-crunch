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
// Sync across devices only with an explicit port. On the public site saves stay in the browser.
const saves = criarSaves(location.port !== '' && (!opcoes.has('depurar') || opcoes.has('saves'))), { ler } = saves
let pacote, som, jogo, previsao, escala = 1, fator = 1, pausado = false, carregando = false, sujo = true, ponto = null, ultimoSalvo = 0
let desde = 0 // when this game was opened on this device
let clique = null // chapter tour trigger as [frame, x, y, 'e' (left) or 'd' (right)]

// ---------- display ----------
function medir() {
  const arte = pacote?.arte ?? '1996', nova = arte !== '1996'
  let cabe = Math.min(innerWidth / 640, innerHeight / 480), faixa = 0
  // Keep Previous and Next outside the stage. Reserve a strip below it when margins are too small.
  const lado = (innerWidth - 640 * cabe) / 2, emVolta = (innerHeight - 480 * cabe) / 2, noPasseio = !!capitulos.passeio()
  if (noPasseio && lado < 62 && emVolta < 62) cabe = Math.min(innerWidth / 640, (innerHeight - (faixa = 64)) / 480)
  palco.style.bottom = `${faixa}px`; corpo.classList.toggle('passeio-embaixo', noPasseio && lado < 62)
  // Give redrawn art an even width so the centered stage lands on whole pixels in an even-width window.
  if (nova) cabe = Math.floor(640 * cabe * devicePixelRatio / 2) * 2 / devicePixelRatio / 640
  escala = cabe
  // Scale original art by a whole number to avoid blur. Composite redraws at native size. Let the browser
  // downscale both to fit.
  fator = nova ? TAMANHOS[arte].escala : Math.max(1, Math.min(6, Math.ceil(cabe * devicePixelRatio)))
  palco.width = 640 * fator; palco.height = 480 * fator
  palco.style.width = `${640 * cabe}px`; palco.style.height = `${480 * cabe}px`
  sujo = true; naTela = null; pendente = null; pintado = null
  cursorAtual = undefined
}
let desenhado = '' // last fully displayed frame. Mouse movement over it updates only the cursor.
function desenhar() {
  const q = jogo.quadro(), este = `${jogo.estado().quadros} ${pacote.arte} ${JSON.stringify([q.fundo, q.camadas])}`
  if (pintado && este === desenhado && previsao.emDia()) return mostrarCursor(q)
  const frente = previsao.olhar(jogo, ADIANTE_SALA), pronta = pacote.arte === '1996' ? desenhar1996(q) : redesenhar(q, frente)
  if (pacote.arte === '1996') aquecer(q)
  mostrarCursor(q)
  desenhado = pronta ? este : ''
  if (!pronta) sujo = true // images still loading. Keep the previous complete frame visible.
  esperarRede()
}
// Open rooms before all assets arrive. If a click needs a drawing or sound still in transit, pause gameplay
// and audio together until it arrives.
let esperando = false, naoEspere = 0
async function esperarRede() {
  if (esperando || pausado || carregando || !som.andando() || performance.now() < naoEspere) return
  const pecas = pacote.arte === '1996' ? [] : montar(jogo.quadro()).pecas
  const vozes = jogo.vozes().filter(v => !som.tocando.has(v.id) && !pacote.somPronto(v.cena, v.arquivo)) // a playing sound can belong to an unloaded room
  if (!vozes.length && (!pecas.length || pacote.redesenho.baixadas(pecas))) return // downloaded and awaiting decode
  esperando = carregando = true
  som.parar()
  try { await Promise.all([pecas.length && pacote.redesenho.baixar(pecas), ...vozes.map(v => pacote.som(v.cena, v.arquivo))]) } catch (erro) { console.warn(erro); naoEspere = performance.now() + 10000 } // unavailable. Continue without it.
  esperando = carregando = false; sujo = true
  if (jogo && !pausado && !document.hidden) som.seguir()
}
/**
 * Predict a scene's first two seconds of drawings for startup, then one-second groups as far ahead as
 * possible, plus sounds.
 */
function oQueVem(cena) {
  const vistos = new Set(), ja = [], depois = []; let n = 0
  if (jogo) for (const f of [jogo.quadro(), ...previsao.olhar(jogo, 288)]) {
    const daqui = f.camadas.filter(([c]) => c === cena)
    if (daqui.length || f.cena === cena) n++
    for (const [, d] of daqui) if (!vistos.has(d)) { vistos.add(d); (n <= 48 ? ja : depois[Math.floor(n / 24) - 2] ??= []).push(d) }
  }
  return [ja, depois.filter(Boolean), n ? new Set(previsao.sons().filter(([c]) => c === cena).map(([, arquivo]) => arquivo)) : null]
}
/** Keep the previous image until the room loads. Otherwise a black stage would count as a completed frame. */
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

// Most of the room stays still between frames. Repaint only regions where sprites changed.
let pintado = null // visible sprites without image data. Null requests a full repaint.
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
// Redraw everything after graphics context loss, for example after sleep or a GPU switch.
const pintarTudo = () => { pintado = naTela = null; sujo = true }
palco.addEventListener('contextrestored', pintarTudo)
document.addEventListener('visibilitychange', () => { if (!document.hidden) pintarTudo() })

// Wait for every sprite before showing a redrawn frame to prevent flicker or partial figures.
// If decoding falls behind, show the waiting frame as soon as it is ready, then the latest one.
const ADIANTE = 12, ADIANTE_SALA = 36 // request frames half a second ahead and slower backgrounds a second and a half ahead
let naTela = null, pendente = null
function montar(q, ver = pacote.vista) {
  const f = ver(q.fundo), pecas = []
  if (f?.nova?.fundo) pecas.push(['fundo', f.nova])
  else if (f?.fundo) pecas.push([() => pincel.pedaco(f.fundo, 0, 0, f.fundo.width, f.fundo.height, 0, 0, palco.width, palco.height), null, { k: `1996/${q.fundo}/fundo`, x: 0, y: 0, w: palco.width, h: palco.height }])
  for (const [cena, d] of q.camadas) {
    const v = ver(cena)
    if (v?.nova) pecas.push([d, v.nova])
    else if (v) { // fall back to 1996 art for scenes without a redraw
      const [folha, sx, sy, w, h, x, y] = pacote.midia.cenas[cena].desenhos[d]
      pecas.push([() => pincel.pedaco(v.folhas[folha], sx, sy, w, h, x * fator, y * fator, w * fator, h * fator), null, { k: `1996/${cena}/${d}`, x: x * fator, y: y * fator, w: w * fator, h: h * fator }])
    }
  }
  return { chave: JSON.stringify([q.fundo, q.camadas, q.camadas.some(([c]) => !ver(c))]), pecas } // a missing sprite changes frame identity so its arrival triggers a repaint
}
/**
 * List upcoming images in display order. Include backgrounds for other rooms since the
 * current one is already visible.
 */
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
  arte.baixar(agora.pecas).catch(() => {}) // combine remaining network reads in one request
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
/** While showing original art, decode the same redrawn frame in the background for instant switching. */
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
  // The script requests cursor 48 for Brian in Bedroom 1 Closet and Hall 3. Only 0–9 exist, so PIXRUN reads a
  // null pointer and the arrow disappears over him.
  const c = pacote.cursores[id]
  if (!c) return 'none'
  const n = Math.max(1, Math.min(4, Math.round(escala))), chave = `${id}/${n}` // browsers cap cursor size at 128 px
  if (!cursores.has(chave)) {
    const t = document.createElement('canvas'); t.width = c.w * n; t.height = c.h * n
    const p = t.getContext('2d'); p.imageSmoothingEnabled = false; p.drawImage(c.imagem, 0, 0, t.width, t.height)
    cursores.set(chave, `url(${t.toDataURL()}) ${c.x * n} ${c.y * n}, pointer`)
  }
  return cursores.get(chave)
}

// ---------- clock ----------
let cenaNaTela = null, depoisDaAbertura = null // room reached by skipping the intro
const buscarCena = nome => { if (nome && !pacote.pronta(nome)) pacote.preparar(nome).catch(e => e.largada || console.warn(e)) }
async function garantirCenas() {
  // Load scenes requested by the script and those about to appear in the next few seconds. The original
  // sometimes loaded them only on entry.
  const { atual, preparar } = jogo.cenas(), entrou = atual !== cenaNaTela
  if (entrou) previsao.olhar(jogo, ADIANTE_SALA)
  const vem = new Set([...preparar, ...previsao.cenas()])
  if (entrou) {
    cenaNaTela = atual
    corpo.classList.toggle('abertura', naAbertura()); capitulos.entrou(atual)
    if (!naAbertura()) depoisDaAbertura = null
    pacote.soltar(new Set([atual, ...vem, depoisDaAbertura]))
  }
  // Include shared sounds from the first second in the room load so slow connections do not
  // miss the start of the music.
  const logo = entrou ? previsao.sons(24).filter(([cena, arquivo]) => cena === null && !pacote.somPronto(cena, arquivo)) : []
  if (!pacote.pronta(atual) || logo.length) { // give the visible room exclusive use of the connection first
    carregando = true
    som.parar()
    try { await Promise.all([pacote.preparar(atual), ...logo.map(s => pacote.som(...s).catch(e => console.warn(e)))]) } catch (erro) { if (!erro.largada) falhar(erro); return false } // abandoned after moving to another room. Its own load request handles the rest.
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
// Once a second release images and shared sounds outside the forecast and unused original sheets when the
// pointer is far from the art button.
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
    // After a stall over half a second, move the clock back to avoid fast-forwarding the game.
    if (som.agoraMs() - jogo.tempoMs() > 500) som.acertar(jogo.tempoMs())
    while (jogo.tempoMs() + QUADRO_MS <= som.agoraMs()) {
      if (clique && jogo.estado().quadros >= clique[0]) clicarSozinho()
      jogo.avancar()
      sujo = true
      if (!pacote.pronta(jogo.cenas().atual) && !(await garantirCenas())) return
      if (jogo.pedido()) { desenhar(); som.atualizar(jogo.vozes()); await atender(jogo.pedido()); break }
    }
    if (!jogo) return // the ending already returned to the title screen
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
    .then(r => r === 'auto' && ler(vagaDaqui()) ? restaurar(vagaDaqui()) : (jogo = null, comecar())) // never save a stuck state
}

// ---------- intro ----------
const naAbertura = (cena = jogo.cenas().atual) => /^(Intro|Titles)/.test(cena)
// Use the original Esc action to leave the intro at the end of this scene. Confirm and advance to
// the first playable scene.
async function pularAbertura() {
  if (!naAbertura() || ocupado || carregando) return
  jogo.tecla(27)
  if (jogo.pedido()) jogo.responder('sim')
  for (let q = 0; q < 24 * 400 && naAbertura() && !jogo.pedido(); q++) jogo.avancar()
  if (await garantirCenas()) som.acertar(jogo.tempoMs())
  sujo = true
}
$('pular').addEventListener('click', e => { e.target.blur(); if (pausado) pausar(false); pularAbertura().catch(falhar) })

// ---------- input ----------
const lugar = e => {
  const r = palco.getBoundingClientRect(), x = Math.floor((e.clientX - r.left) / r.width * 640), y = Math.floor((e.clientY - r.top) / r.height * 480)
  return x >= 0 && y >= 0 && x < 640 && y < 480 ? { x, y } : null
}
function clicar(p, botao) {
  if (!p || !jogo || pausado || carregando || caixa.open) return false
  try { sujo = true; clique = null; return !!jogo.ponteiro({ ...p, botao }).rotina } catch (erro) { falhar(erro) }
}

// Fire on touch down except where a long press opens inventory. Choose the nearest target to allow for
// fingers wider than the outline.
// Touch has no cursor to hide when input is blocked. Show acceptance with a ring and briefly buffer taps near
// the end of an animation.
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
// A stationary tap generates no movement. On phones, tap outside the stage to show controls
// and tap again to hide them.
addEventListener('pointerdown', e => {
  if (!jogo || e.pointerType === 'mouse' || caixa.open) return
  if ($('barra').contains(e.target)) mostrarComandos(true, 5000)
  else if (!e.target.closest?.('button')) mostrarComandos(!lugar(e) && !corpo.classList.contains('comando'), 5000)
})
addEventListener('pointermove', e => {
  if (e.pointerType !== 'mouse') { if ($('barra').contains(e.target)) mostrarComandos(true, 5000); return }
  ponto = lugar(e); if (jogo) sujo = true
  // Show controls only when the mouse leaves the stage or reaches their corner.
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

// ---------- pause, saves and dialogs ----------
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
/**
 * Read autosave thumbnails from the GPU asynchronously to avoid freezing playback. Write the save
 * when the thumbnail arrives.
 */
function guardarSemPressa() {
  ultimoSalvo = performance.now()
  const vez = ++vezDoSalvo, vaga = vagaDaqui(), s = retrato()
  miniatura().toBlob(b => {
    const leitor = new FileReader()
    leitor.onload = () => { if (vez === vezDoSalvo && jogo && vaga === vagaDaqui()) try { saves.guardar(vaga, { ...s, mini: leitor.result }) } catch (erro) { console.warn('save', erro) } } // superseded by a newer save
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
// Handle prompts left in English in the Brazilian edition and variants without a
// question mark in both languages.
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
    if (/^(Final|Credits)/.test(jogo.cenas().atual)) saves.apagar(vagaDaqui()) // game over. Nothing left to resume.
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

// ---------- language ----------
// Switch both UI and voices between the Brazilian and US editions. See textos.js for initial selection. Store
// the choice per device. Both languages share scenes, variables and clip order, so either can load any save.
let troca = null // wait for the current language switch before opening a game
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
    if (jogo) { // resume on the same frame with the new voice track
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

// ---------- art ----------
// Remember original or redrawn art per device and choose the resolution for this screen. Keep playing while
// the other version loads.
const ARTE = 'creature-crunch:arte'
const marcarArte = nova => { for (const b of document.querySelectorAll('[data-arte]')) b.setAttribute('aria-pressed', (b.dataset.arte === 'nova') === nova) }
const arteNova = () => opcoes.get('arte') in TAMANHOS ? opcoes.get('arte') : tamanhoDaTela()
const cenasDaTela = () => { const q = jogo.quadro(); return new Set([q.fundo, ...q.camadas.map(([cena]) => cena)].filter(Boolean)) }
let trocandoArte = null, pedida = null // most recent art request, even if still loading
/**
 * Switch only once the full replacement frame is decoded. With cached art this is immediate
 * and avoids a black screen.
 */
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
    if (vez !== trocandoArte) return // selection changed again during the switch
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

// ---------- chapters ----------
// Preserve the player's game on entering a tour. Autosave the tour to a separate slot.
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
  /** Prefetch the room. Keep the last three handy alongside the active game's rooms. */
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

// ---------- startup ----------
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
// Offer to resume on the title screen if another device was used more recently.
// Compare against when this game opened. An idle tab could otherwise appear newer after autosaving.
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
/** Preload shared sounds for the game's first second so the button responds immediately. Null starts a new game. */
function primeirosSons(estado) {
  try {
    const j = novo(), p = criarPrevisao(novo); estado ? j.restaurar(estado) : j.iniciar(); p.olhar(j, 24)
    for (const [cena, arquivo] of p.sons(24)) if (cena === null) pacote.som(null, arquivo).catch(e => console.warn(e))
  } catch (erro) { console.warn(erro) } // let the button report an outdated save
}
const ligarSom = () => { som ??= criarSom(pacote); som.volumeGeral(+volume.value); return Promise.all([som.seguir(), troca]) }
$('comecar').addEventListener('click', async () => { await ligarSom(); comecar().catch(falhar) })
$('continuar').addEventListener('click', async () => { await ligarSom(); restaurar('auto') })
$('trazer').addEventListener('click', async () => { const s = deFora; await ligarSom(); trazer(s).catch(falhar) })
addEventListener('resize', () => {
  medir()
  clearTimeout(medir.t); medir.t = setTimeout(() => pacote && pedida && pedida !== '1996' && trocarArte('nova'), 400) // window resized. Reconsider art resolution.
})

try {
  pacote = await abrirPacote(); pacote.oQueVem = oQueVem; pacote.redesenho?.naPlaca(pincel.guardar)
  await Promise.all(pacote.cursores.map(async c => { c.imagem = new Image(); c.imagem.src = c.png; await c.imagem.decode() }))
  if (textos.lingua !== 'pt') await pacote.falar(textos.lingua).catch(e => console.warn(e))
  if (pacote.lingua !== textos.lingua) textos.vestir(pacote.lingua) // voice track unavailable. Match the UI to the voices that will play.
  if (pacote.redesenho) {
    const qual = opcoes.get('arte') ?? localStorage.getItem(ARTE) ?? 'nova'
    marcarArte(qual !== '1996'); await trocarArte(qual)
  } else for (const e of document.querySelectorAll('.arte')) e.hidden = true
  // While the title screen is visible, preload the last room, then the opening and its first sounds.
  if (ler('auto')?.cena in pacote.midia.cenas) buscarCena(ler('auto').cena)
  atualizarCapa()
  if (location.hash.length > 1) telaCapitulos(location.hash.slice(1)) // URLs can target a chapter or moment, e.g. /#lavanderia or /#lavanderia-rex
  pincel.preparar()
  buscarCena(pacote.roteiro.inicial)
  for (const estado of [null, ler('auto')?.estado]) if (estado !== undefined) primeirosSons(estado)
  requestAnimationFrame(passo)
} catch (erro) {
  console.error(erro)
  textos.por($('comecar'), 'naoCarregou')
  avisar(erro.message)
}

// On iPhone use Add to Home Screen for full-screen play.
if (!document.documentElement.requestFullscreen) document.querySelector('[data-acao=tela]').hidden = true
