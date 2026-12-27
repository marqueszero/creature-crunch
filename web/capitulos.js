// Browse chapters and moments in game order and step through them with Previous and Next.
// ferramentas/capitulos.mjs builds the data. Fetch the list when the screen opens and each state on touch.
// principal.js preserves the player's game before jumping to the selected point.
const BASE = '/capitulos/'
const TEXTO = {
  pt: { capitulos: 'Capítulos', fechar: 'Fechar', anterior: 'Anterior', proximo: 'Próximo', voltar: 'Voltar ao meu jogo', seguir: 'Seguir', momentos: 'Momentos', falhou: 'Os capítulos não carregaram.', naoVeio: 'Não carregou. Tente de novo.' },
  en: { capitulos: 'Chapters', fechar: 'Close', anterior: 'Previous', proximo: 'Next', voltar: 'Back to my game', seguir: 'Resume', momentos: 'Moments', falhou: 'The chapters did not load.', naoVeio: 'It did not load. Try again.' },
}
const SETA = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 4 7 12l8 8" fill="none" stroke="currentColor" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
const el = (tag, props = {}, ...filhos) => { const e = Object.assign(document.createElement(tag), props); e.append(...filhos); return e }

/**
 * `ir(item, estado)` jumps to a chapter or moment and resolves once visible. `aquecer(cena)` preloads a room
 * and `esfriar()` cancels pending loads.
 * `meuJogo()` returns { tem, voltar } for a waiting game (available, return). `parado()` returns { nome,
 * seguir } for the last tour (name, resume).
 */
export function criarCapitulos({ lingua, ir, aquecer, esfriar, meuJogo, parado, avisar, aoFechar }) {
  let lista = null, versao = '', atual = null, noMeio = null, indo = null
  const estados = new Map(), t = () => TEXTO[lingua()] ?? TEXTO.pt, nome = item => item[lingua()] ?? item.pt

  // ---------- data ----------
  const pedir = async (caminho, comVersao = true) => { const r = await fetch(BASE + caminho + (comVersao ? versao : '')); if (!r.ok) throw new Error(`${caminho}: ${r.status}`); return r }
  let vindo = null
  const carregar = () => vindo ??= (async () => {
    versao = await pedir('versao.json', false).then(r => r.json()).then(v => `?v=${v}`, () => '')
    lista = (await (await pedir('lista.json')).json()).capitulos
    for (const [n, c] of lista.entries()) { c.n = n; for (const [k, m] of c.momentos.entries()) Object.assign(m, { capitulo: c, k }) }
    return lista
  })().catch(erro => { vindo = null; throw erro })
  function estado(item) {
    if (!estados.has(item.id)) {
      const p = pedir(`e/${item.id}.json`).then(r => r.text()); p.catch(() => estados.delete(item.id))
      estados.set(item.id, p)
      if (estados.size > 12) estados.delete(estados.keys().next().value)
    }
    return estados.get(item.id)
  }
  /** Start fetching the state and room on touch or when a chapter settles at the center of the screen. */
  const preparar = item => { estado(item).catch(() => {}); for (const cena of [item.cena, ...item.vem ?? []]) aquecer(cena) }
  const imagem = (item, extra = {}) => el('img', { alt: '', loading: 'lazy', decoding: 'async', draggable: false, src: `${BASE}m/${item.id}.webp${versao}`, ...extra })

  const doId = id => lista?.flatMap(c => [c, ...c.momentos]).find(i => i.id === id) ?? null

  // ---------- screen ----------
  const trilho = el('div', { className: 'trilho' }), grade = el('ul', { className: 'momentos' }), luz = el('div', { className: 'luz' }), luz2 = el('div', { className: 'luz' })
  const fechar = el('button', { type: 'button', className: 'fechar', innerHTML: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 5l14 14M19 5 5 19" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"/></svg>' })
  const meu = el('button', { type: 'button', className: 'meu' }), lados = [-1, 1].map(d => el('button', { type: 'button', className: `lado ${d < 0 ? 'antes' : 'depois'}`, innerHTML: SETA, tabIndex: -1, ariaHidden: 'true' }))
  const tela = el('dialog', { id: 'capitulos' }, luz, luz2, el('div', { className: 'rolo' }, el('div', { className: 'faixa' }, trilho, ...lados), grade), el('header', {}, meu, fechar))
  document.body.append(tela)
  const rolo = tela.querySelector('.rolo'), cartoes = () => [...trilho.children]

  function desenhar() {
    tela.setAttribute('aria-label', t().capitulos); fechar.setAttribute('aria-label', t().fechar); grade.setAttribute('aria-label', t().momentos)
    trilho.replaceChildren(...lista.map(c => {
      const b = el('button', { type: 'button', className: 'cap' }, imagem(c), el('span', { textContent: nome(c) }))
      b.style.setProperty('--luz', `url(${c.luz})`)
      if (passeio()?.id === c.id) b.setAttribute('aria-current', 'true')
      b.addEventListener('click', () => { if (longe(b)) return centrar(c.n); escolher(c, b) })
      b.addEventListener('focus', () => { if (b.matches(':focus-visible')) centrar(c.n) })
      return b
    }))
    const m = meuJogo(), p = parado()
    meu.hidden = !m && !p
    meu.textContent = m ? t().voltar : p ? `${t().seguir} · ${nome(p)}` : ''
    meu.onclick = async () => { await (m ?? p).voltar(); tela.close() }
  }
  /** Tapping a barely visible card centers it first. */
  function longe(b) { const r = b.getBoundingClientRect(), a = trilho.getBoundingClientRect(); return Math.min(r.right, a.right) - Math.max(r.left, a.left) < r.width * .6 }
  const manso = () => matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth'
  function centrar(n, como = manso()) {
    const b = trilho.children[n]; if (!b) return
    trilho.scrollTo({ left: b.offsetLeft + b.offsetWidth / 2 - trilho.clientWidth / 2, behavior: como })
    if (como === 'instant') noCentro(n)
  }
  let demora
  function noCentro(n) {
    const c = lista[n]; if (!c || c === noMeio) return
    noMeio = c; esfriar() // keep rooms scrolled past from competing with visible images for bandwidth
    for (const [k, b] of cartoes().entries()) b.classList.toggle('meio', k === n)
    lados[0].disabled = n === 0; lados[1].disabled = n === lista.length - 1
    const [cima, baixo] = luz.classList.contains('acesa') ? [luz, luz2] : [luz2, luz]
    baixo.style.backgroundImage = `url(${c.luz})`; baixo.classList.add('acesa'); cima.classList.remove('acesa')
    grade.replaceChildren(...c.momentos.map(m => {
      const b = el('button', { type: 'button' }, imagem(m, { width: 320, height: 240 }), el('span', { textContent: nome(m) }))
      if (passeio()?.id === m.id) b.setAttribute('aria-current', 'true')
      b.addEventListener('pointerdown', () => preparar(m)); b.addEventListener('focus', () => b.matches(':focus-visible') && preparar(m))
      b.addEventListener('click', () => escolher(m, b))
      return el('li', {}, b)
    }))
    clearTimeout(demora); demora = setTimeout(async () => { await imagensNaTela(); if (tela.open && noMeio === c) preparar(c) }, 1200) // wait until browsing stops because a room loads about 4 MB of voices
  }
  /**
   * Prioritize visible images. On mobile, thumbnails stayed blank behind a
   * multi-megabyte room download (23 Dec).
   */
  const imagensNaTela = () => Promise.all([trilho.children[noMeio.n], ...grade.children].filter(e => e.getBoundingClientRect().top < innerHeight).map(e => e.querySelector('img')).filter(i => !i.complete)
    .map(i => new Promise(ok => { i.onload = i.onerror = ok; setTimeout(ok, 5000) })))
  let quadro = 0
  trilho.addEventListener('scroll', () => { cancelAnimationFrame(quadro); quadro = requestAnimationFrame(() => {
    const meio = trilho.scrollLeft + trilho.clientWidth / 2
    noCentro(cartoes().reduce((a, b, n, todos) => Math.abs(b.offsetLeft + b.offsetWidth / 2 - meio) < Math.abs(todos[a].offsetLeft + todos[a].offsetWidth / 2 - meio) ? n : a, 0))
  }) }, { passive: true })
  lados.forEach((b, k) => b.addEventListener('click', () => centrar(noMeio.n + (k ? 1 : -1))))
  fechar.addEventListener('click', () => tela.close())
  tela.addEventListener('close', () => { clearTimeout(demora); aoFechar() })

  async function escolher(item, b) {
    if (tela.classList.contains('indo')) return
    tela.classList.add('indo'); b.classList.add('escolhido')
    const foi = await abrir(item)
    tela.classList.remove('indo'); b.classList.remove('escolhido')
    if (foi) tela.close()
  }
  // Use arrows to navigate chapters and move into or out of moments. Keep these keystrokes out of the game.
  tela.addEventListener('keydown', e => {
    e.stopPropagation()
    const foco = document.activeElement, momentos = [...grade.querySelectorAll('button')], k = momentos.indexOf(foco), dir = { ArrowLeft: -1, ArrowRight: 1 }[e.key]
    const porLinha = momentos.filter(b => b.getBoundingClientRect().top === momentos[0].getBoundingClientRect().top).length
    let para = null
    if (k < 0) para = dir ? trilho.children[noMeio.n + dir] : e.key === 'Home' ? trilho.firstChild : e.key === 'End' ? trilho.lastChild : e.key === 'ArrowDown' ? momentos[0] : null
    else para = dir ? momentos[k + dir] : e.key === 'ArrowDown' ? momentos[k + porLinha] : e.key === 'ArrowUp' ? momentos[k - porLinha] ?? trilho.children[noMeio.n] : null
    if (!para) return
    e.preventDefault(); para.focus({ preventScroll: para.parentNode === trilho, focusVisible: true })
    if (para.parentNode === trilho) { centrar([...trilho.children].indexOf(para)); rolo.scrollTo({ top: 0, behavior: manso() }) }
  })

  /** Open at the chapter or within reach of the moment identified by `id`. */
  async function mostrar(id) {
    try { await carregar() } catch (erro) { console.warn(erro); avisar(t().falhou); aoFechar(); return }
    noMeio = null
    tela.showModal(); desenhar(); rolo.scrollTop = 0
    const este = doId(id) ?? passeio(), n = este ? (este.capitulo ?? este).n : 0
    centrar(n, 'instant'); trilho.children[n].focus({ preventScroll: true })
    if (doId(id)?.capitulo) { const b = grade.children[este.k].firstChild; b.scrollIntoView({ block: 'center' }); b.focus({ preventScroll: true, focusVisible: true }) }
  }

  // ---------- previous and next ----------
  const setas = [-1, 1].map(d => el('button', { type: 'button', innerHTML: SETA, className: d < 0 ? 'antes' : 'depois' })), onde = el('button', { type: 'button', className: 'onde' })
  const barra = el('nav', { id: 'passeio', hidden: true }, setas[0], onde, setas[1])
  document.body.append(barra)
  const passeio = () => atual
  /** Step by chapter when starting from a chapter. From a moment, step through moments across chapter boundaries. */
  function vizinho(d) {
    if (!atual || !lista) return null
    const todos = atual.capitulo ? lista.flatMap(c => c.momentos) : lista
    return todos[todos.indexOf(atual) + d] ?? null
  }
  function marcar(item) {
    atual = item; barra.hidden = !item; document.body.classList.toggle('passeando', !!item)
    if (!item) return
    barra.setAttribute('aria-label', t().capitulos); onde.textContent = nome(item); onde.title = t().capitulos
    setas.forEach((b, k) => { const v = vizinho(k ? 1 : -1); b.disabled = !v; b.setAttribute('aria-label', v ? `${k ? t().proximo : t().anterior}: ${nome(v)}` : k ? t().proximo : t().anterior); if (v) estado(v).catch(() => {}) })
  }
  /** Jump to the item. If another request arrives before completion, the latest wins. */
  function abrir(item) {
    const vez = indo = { item }
    return (async () => {
      try {
        const e = await estado(item)
        if (indo !== vez) return false
        marcar(item)
        await ir(item, e)
        return indo === vez
      } catch (erro) { console.warn(erro); if (indo === vez) avisar(t().naoVeio); return false }
    })()
  }
  const pular = d => { const v = vizinho(d); if (v) { preparar(v); abrir(v) } }
  setas.forEach((b, k) => { b.addEventListener('pointerdown', () => { const v = vizinho(k ? 1 : -1); if (v) preparar(v) }); b.addEventListener('click', e => { if (e.detail) b.blur(); pular(k ? 1 : -1) }) })
  addEventListener('keydown', e => {
    const d = { ArrowLeft: -1, ArrowRight: 1 }[e.key]
    if (!d || !atual || tela.open || e.repeat || e.metaKey || e.altKey || e.ctrlKey || e.target.matches?.('input') || document.querySelector('dialog[open]')) return
    e.preventDefault(); pular(d)
  })

  return {
    mostrar, abrir, passeio, onde,
    aberta: () => tela.open,
    texto: chave => t()[chave],
    /** Leaving the tour restores the player's game or clears the screen if none exists. */
    sair() { indo = null; marcar(null) },
    /** Update names when the voice language changes. */
    renomear() { marcar(atual) },
    /** Advance the chapter automatically when play reaches the next chapter's room. */
    entrou(cena) { if (atual && !atual.capitulo && lista[atual.n + 1]?.cena === cena) marcar(lista[atual.n + 1]) },
    /** Retrieve the chapter or moment of a saved tour. */
    doId,
    marcar, lista: carregar,
  }
}
