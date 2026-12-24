// A metade de teste/grava.mjs que roda no Chromium sem janela: desenha os quadros do plano e mistura o som em OfflineAudioContext.
// Pinta como o web/principal.js e soma como o web/som.js, sem usar a página do jogo. Nunca abre um AudioContext: não há como fazer barulho.
const plano = await (await fetch('/plano')).json(), { L, A, QPS, TAXA, t0, t1, quadros, midia } = plano
const bruto = async nome => { const r = await fetch(nome.split('/').map(encodeURIComponent).join('/')); if (!r.ok) throw new Error(`${nome}: ${r.status}`); return r.arrayBuffer() }
const mandar = async (onde, dados) => { const r = await fetch(onde, { method: 'POST', body: dados }); if (!r.ok) throw new Error(await r.text()) }

// ---------- som ----------
const ANTES = 2, ATRASO = Math.round(.006 * TAXA) // 2 s de embalo para o limitador; ele devolve o som 6 ms depois
const abertos = new Map(), decodificador = new OfflineAudioContext(1, 1, 22050) // na taxa do disco, como o jogo
const abrirSom = c => { if (!abertos.has(c)) abertos.set(c, bruto('/pacote/' + c).then(b => decodificador.decodeAudioData(b))); return abertos.get(c) }
function limitador(ctx) { const c = ctx.createDynamicsCompressor(); Object.entries({ threshold: -4, knee: 0, ratio: 20, attack: .002, release: .12 }).forEach(([k, v]) => { c[k].value = v }); return c }

window.misturar = async () => {
  const buffers = new Map(); await Promise.all([...new Set(plano.sons.map(s => s.caminho))].map(async c => buffers.set(c, await abrirSom(c))))
  const zero = Math.max(0, t0 - ANTES), pula = Math.round((t0 - zero) * TAXA), N = Math.round((t1 - t0) * TAXA)
  const ctx = new OfflineAudioContext(5, pula + N + ATRASO, TAXA), barra = [ctx.createGain(), ctx.createGain()], tudo = ctx.createGain()
  for (const b of barra) b.connect(tudo)
  for (const s of plano.sons) {
    const b = buffers.get(s.caminho), fonte = ctx.createBufferSource(), g = ctx.createGain(), comeca = Math.max(s.inicio - zero, 0), passou = Math.max(0, zero - s.inicio)
    fonte.buffer = b; fonte.loop = s.voltas !== 1; fonte.connect(g).connect(barra[s.voz ? 0 : 1])
    if (s.fim !== null && s.fim - zero <= comeca) continue
    // Curva de volume; o que passou antes do zero vira o valor de partida.
    let anterior = null
    for (const [tipo, t, v] of s.ganho) {
      const x = t - zero
      if (x >= 0) {
        if (anterior && anterior[1] < 0 && tipo === 'rampa') g.gain.setValueAtTime(anterior[2] + (v - anterior[2]) * (0 - anterior[1]) / (x - anterior[1]), 0)
        tipo === 'fixa' ? g.gain.setValueAtTime(v, x) : g.gain.linearRampToValueAtTime(v, x)
      }
      anterior = [tipo, x, v]
    }
    fonte.start(comeca, passou % b.duration); if (s.fim !== null) fonte.stop(s.fim - zero)
  }
  // O limitador aplica o mesmo ganho aos dois canais e se guia pelo mais alto. Num vai a mistura; no outro, um fio constante e baixíssimo,
  // que sai valendo o ganho do instante. Com ele cada faixa recebe o que a mistura recebeu, e a soma das duas é a mistura.
  const FIO = 1e-4, fio = ctx.createConstantSource(); fio.offset.value = FIO; fio.start()
  const par = ctx.createChannelMerger(2), volta = ctx.createChannelSplitter(2), junta = ctx.createChannelMerger(5), teto = limitador(ctx)
  tudo.connect(par, 0, 0); fio.connect(par, 0, 1); par.connect(teto).connect(volta)
  volta.connect(junta, 0, 0); volta.connect(junta, 1, 1); barra[0].connect(junta, 0, 2); barra[1].connect(junta, 0, 3); tudo.connect(junta, 0, 4); junta.connect(ctx.destination)
  const r = await ctx.startRendering(), c = k => r.getChannelData(k), [cheio, ganho, voz, resto, cru] = [0, 1, 2, 3, 4].map(c)
  const V = new Float32Array(N), M = new Float32Array(N), T = new Float32Array(N); let menor = Infinity, maior = 0, estouro = 0
  for (let i = 0; i < N; i++) {
    const e = pula + i, s = e + ATRASO, g = ganho[s] / FIO
    V[i] = voz[e] * g * .8; M[i] = resto[e] * g * .8; T[i] = cheio[s] * .8
    menor = Math.min(menor, g); maior = Math.max(maior, g); estouro = Math.max(estouro, Math.abs(cru[e]))
  }
  window.mistura = T
  await mandar('/som/vozes', V); await mandar('/som/musica-efeitos', M); await mandar('/som/mistura', T)
  return { limitadorSeguraDb: +(20 * Math.log10(menor / maior)).toFixed(2), picoAntesDoLimitador: +estouro.toFixed(3) }
}

/** Toca o mesmo trecho pelo web/som.js do jogo, num contexto fora do tempo real que se faz passar pela placa, e compara com a nossa mistura.
 *  Duas vezes: como ele é, e com a folga de 40 ms aumentada para 60. Som pedido no meio de um quadro chega ao jogo uns 2 ms depois da hora e entra
 *  meia amostra torto; aqui entra na hora. Com a folga maior o jogo também entra na hora, e o que sobrar de diferença é erro nosso. */
window.provar = async () => {
  const passos = await (await fetch('/prova')).json(), zero = passos[0][0] / 1000, N = window.mistura.length, codigo = await (await fetch('/web/som.js')).text(), saida = {}
  const buffers = new Map(); await Promise.all([...new Set(passos.flatMap(p => p[1].map(v => v.caminho)))].map(async c => buffers.set(c, await abrirSom(c))))
  const caminho = new Map(passos.flatMap(p => p[1].map(v => [`${v.cena}|${v.arquivo}`, v.caminho])))
  if (!codigo.includes('const FOLGA = 0.04 ')) throw new Error('a folga do web/som.js mudou: acertar provar()')
  for (const [nome, FOLGA] of [['contraOJogo', .04], ['contraOJogoSemAtraso', .06]]) {
    const ctx = new OfflineAudioContext(1, Math.round((t1 - zero + .2) * TAXA), TAXA), verdadeiro = window.AudioContext
    window.AudioContext = function () { return ctx }
    const { criarSom } = await import(URL.createObjectURL(new Blob([codigo.replace('const FOLGA = 0.04 ', `const FOLGA = ${FOLGA} `)], { type: 'text/javascript' })))
    const som = criarSom({ somPronto: (cena, arquivo) => buffers.get(caminho.get(`${cena}|${arquivo}`)), som: async () => {} })
    window.AudioContext = verdadeiro
    som.acertar(passos[0][0]); som.atualizar(passos[0][1])
    for (const [ms, vozes] of passos.slice(1)) ctx.suspend(ms / 1000 - zero).then(() => { som.atualizar(vozes); ctx.resume() })
    const jogo = (await ctx.startRendering()).getChannelData(0), desloca = Math.round((t0 - zero + FOLGA) * TAXA) + ATRASO
    let e = 0, p = 0, pior = 0, quando = 0
    for (let i = 0; i < N; i++) { const d = Math.abs(jogo[desloca + i] - window.mistura[i]); e += d * d; p += window.mistura[i] ** 2; if (d > pior) { pior = d; quando = i / TAXA } }
    saida[nome] = { db: +(10 * Math.log10(e / p)).toFixed(1), pior: +pior.toFixed(5), aos: +quando.toFixed(3) }
  }
  return saida
}

// ---------- imagem ----------
const palco = new OffscreenCanvas(L, A), tela = palco.getContext('2d', { alpha: false, willReadFrequently: true })
const pequeno = new OffscreenCanvas(3200, 2400), antiga = pequeno.getContext('2d', { alpha: false }) // 1996: 5× inteiro e depois reduz, como a página
const ajuste = { colorSpaceConversion: 'none' }

window.filmar = async arte => {
  const nova = arte === 'nova', indice = nova ? (await (await fetch('/pacote-4k/indice.json')).json()).cenas : {}, vistas = new Map(), imagens = new Map()
  const vista = nome => { if (!vistas.has(nome)) vistas.set(nome, abrirVista(nome)); return vistas.get(nome) }
  async function abrirVista(nome) {
    const m = midia[nome]
    if (nova && !indice[nome]) throw new Error(`${nome} não tem arte redesenhada`)
    if (nova) { const raiz = `/pacote-4k/cenas/${indice[nome].pasta}/`, [lista, bin] = await Promise.all([bruto(raiz + 'arte.json').then(b => JSON.parse(new TextDecoder().decode(b)).g), bruto(raiz + 'g.bin')]); return { lista, bin, fundo: indice[nome].fundo && raiz + 'fundo-g.webp' } }
    const raiz = `/pacote/cenas/${m.pasta}/`, abre = async n => createImageBitmap(new Blob([await bruto(raiz + n)]), { ...ajuste, premultiplyAlpha: 'premultiply' })
    const [fundo, folhas] = await Promise.all([m.fundo && abre(m.fundo), Promise.all(m.folhas.map(abre))]); return { fundo, folhas }
  }
  /** As imagens de um quadro redesenhado, de trás para a frente. */
  const pecas = async ([fundo, camadas], n) => {
    const pega = (chave, abre) => { const i = imagens.get(chave) ?? { p: abre() }; i.uso = n; imagens.set(chave, i); return i.p }
    const f = fundo && await vista(fundo), saida = f?.fundo ? [pega(`${fundo}/fundo`, async () => createImageBitmap(new Blob([await bruto(f.fundo)]), ajuste)).then(i => [i, 0, 0])] : []
    for (const [cena, d] of camadas) {
      const v = await vista(cena), p = v.lista[d]; if (!p) continue
      const [de, bytes, x, y] = p
      saida.push(pega(`${cena}/${de}`, () => createImageBitmap(new Blob([v.bin.slice(de, de + bytes)], { type: 'image/webp' }), ajuste)).then(i => [i, x, y]))
    }
    return Promise.all(saida)
  }
  // Quadros iguais seguidos viram um só, com a conta de quantas vezes vale.
  const grupos = []; for (const q of quadros) { const k = JSON.stringify(q); grupos.at(-1)?.k === k ? grupos.at(-1).vezes++ : grupos.push({ k, q, vezes: 1 }) }
  for (let n = 0; n < grupos.length; n++) {
    const { q, vezes } = grupos[n]
    if (nova) {
      for (const g of grupos.slice(n + 1, n + 5)) pecas(g.q, n).catch(() => {}) // vai abrindo as próximas; o erro aparece na vez delas
      const coisas = await pecas(q, n)
      tela.fillStyle = '#000'; tela.fillRect(0, 0, L, A); for (const [i, x, y] of coisas) tela.drawImage(i, x, y)
      for (const [chave, i] of imagens) if (i.uso < n - 24) { imagens.delete(chave); i.p.then(b => b.close(), () => {}) }
    } else {
      antiga.setTransform(5, 0, 0, 5, 0, 0); antiga.imageSmoothingEnabled = false
      const f = q[0] && await vista(q[0])
      if (f?.fundo) antiga.drawImage(f.fundo, 0, 0, 640, 480); else { antiga.fillStyle = '#000'; antiga.fillRect(0, 0, 640, 480) }
      for (const [cena, d] of q[1]) { const { folhas } = await vista(cena), [k, sx, sy, w, h, x, y] = midia[cena].desenhos[d]; antiga.drawImage(folhas[k], sx, sy, w, h, x, y, w, h) }
      tela.imageSmoothingEnabled = true; tela.imageSmoothingQuality = 'high'; tela.drawImage(pequeno, 0, 0, L, A)
    }
    await mandar(`/quadro/${vezes}`, tela.getImageData(0, 0, L, A).data)
  }
  for (const i of imagens.values()) i.p.then(b => b.close(), () => {})
}
window.pronto = true
