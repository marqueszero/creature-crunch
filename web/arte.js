// A arte redesenhada (`pacote-4k/`): os mesmos desenhos do midia.json, pelo mesmo número, em 4,5× (g) ou 2,25× (p).
// Uma cena inteira aberta passaria de 1 GB. Por isso ela fica na memória como veio, comprimida, e cada desenho só é
// aberto quando vai aparecer: os do próximo meio segundo são pedidos antes, e os que saíram há mais tempo dão lugar.
// A sala também não espera o arquivo inteiro: vêm primeiro o cenário e os desenhos dos próximos segundos, e o resto chega por trás.
const BASE = '/pacote-4k/', bruto = r => r.arrayBuffer(), emJson = r => r.json()
// Em pontos abertos, 4 bytes cada. `teto`: até onde se abre adiantado, 192 MB e 48 MB; o instante mais pesado da partida inteira pede 43 milhões em g.
// `guarda`: quanto fica aberto do que não está para aparecer já, 96 MB e 24 MB. Cada imagem aberta ocupa duas vezes, na página e na placa.
export const TAMANHOS = { g: { escala: 4.5, teto: 48e6, guarda: 24e6 }, p: { escala: 2.25, teto: 12e6, guarda: 6e6 } }
const LEMBRA = 120 // quadros: o que apareceu há menos de 5 s fica à mão, porque quem se mexe parado costuma voltar à mesma pose

/** `ler` tira da resposta o que interessa; se a rede cair no meio dela, o pedido é refeito. */
async function buscar(nome, opcoes, ler = r => r) {
  for (let vez = 0; ; vez++) {
    try {
      const r = await fetch(BASE + nome, opcoes)
      if (r.ok) return await ler(r)
      throw Object.assign(new Error(`${nome}: ${r.status}`), { final: r.status === 404 })
    } catch (erro) {
      if (erro.final || vez === 3 || opcoes?.signal?.aborted) throw erro
      await new Promise(ok => setTimeout(ok, 400 * 2 ** vez))
    }
  }
}

const JUNTO = 48e3 // dois desenhos a menos disto um do outro no arquivo vêm num pedido só
/** O arquivo dos desenhos de uma cena, que chega aos poucos: pedaços na ordem em que fazem falta e o resto do começo ao fim. */
function criarArquivo(nome, tamanho, desistir) {
  const dados = new Uint8Array(tamanho), pedacos = [], { signal } = desistir, esperando = new Set()
  let ate = 0, inteiro = null // até onde chegou, do começo em diante
  const tem = (de, n) => de + n <= ate || pedacos.some(p => p.pronto && p.de <= de && de + n <= p.fim)
  const avisar = () => { for (const e of esperando) if (tem(e.de, e.n)) { esperando.delete(e); e.ok() } }
  async function correr(r, fim) {
    if (!r.body) { dados.set(new Uint8Array(await r.arrayBuffer()), ate); ate = fim; return avisar() }
    for (const leitor = r.body.getReader(); ;) {
      const { done, value } = await leitor.read()
      if (done) break
      dados.set(value, ate); ate += value.length; avisar()
    }
    if (ate < fim) throw new Error(`${nome}: parou em ${ate} de ${fim}`)
  }
  /** Pula o que já veio solto e diz onde começa o próximo pedaço grande que também já veio: até lá é o que falta pedir. */
  function vao() {
    for (let p; (p = pedacos.find(p => p.pronto && p.de <= ate && p.fim > ate));) ate = p.fim
    return Math.min(tamanho, ...pedacos.filter(p => p.pronto && p.de > ate && p.fim - p.de >= JUNTO).map(p => p.de))
  }
  /** O que falta do arquivo, do começo ao fim, sem trazer de novo o que já veio; se a rede cair, continua de onde parou. `r`: uma resposta que já começou. */
  async function tudo(r) {
    for (let vez = 0; ;) {
      const de = ate
      try {
        const fim = r ? tamanho : vao()
        if (ate >= tamanho) return avisar()
        r ??= await fetch(BASE + nome, { signal, priority: 'low', ...(ate || fim < tamanho) && { headers: { range: `bytes=${ate}-${fim < tamanho ? fim - 1 : ''}` } } })
        if (!r.ok) throw new Error(`${nome}: ${r.status}`)
        const parte = r.status === 206; if (!parte) ate = 0
        await correr(r, parte ? fim : tamanho); r = null; vez = 0
      } catch (erro) {
        if (ate > de) vez = 0
        if (signal.aborted || vez++ === 5) throw erro
        r = null; await new Promise(ok => setTimeout(ok, 400 * 2 ** vez))
      }
    }
  }
  const comecar = r => { if (!inteiro) { inteiro = tudo(r); inteiro.catch(erro => { inteiro = null; for (const e of esperando) e.erro(erro); esperando.clear(); if (!signal.aborted) console.warn(erro) }) } return inteiro }
  async function pedaco(p) {
    const r = await buscar(nome, { signal, priority: 'high', headers: { range: `bytes=${p.de}-${p.fim - 1}` } }, async r => r.status === 206 ? bruto(r) : r)
    if (r instanceof Response) { // o servidor só sabe mandar inteiro: que este sirva para todos
      if (inteiro) r.body?.cancel(); else comecar(r)
      return esperar(p.de, p.fim - p.de)
    }
    dados.set(new Uint8Array(r), p.de); p.pronto = true; avisar()
  }
  function esperar(de, n) { return tem(de, n) ? null : new Promise((ok, erro) => { const e = { de, n, ok, erro }; esperando.add(e) }) }
  return {
    tem,
    /** Promessa de que os trechos [de, bytes] chegaram; o que ninguém pediu ainda é pedido agora. */
    trazer(trechos) {
      const faltam = trechos.filter(([de, n]) => !tem(de, n)).sort((a, b) => a[0] - b[0]), novos = []
      for (const [de, n] of faltam) {
        if (pedacos.some(p => p.de <= de && de + n <= p.fim)) continue
        const u = novos.at(-1)
        if (u && de - u.fim < JUNTO) u.fim = Math.max(u.fim, de + n); else novos.push({ de, fim: de + n, pronto: false })
      }
      for (const p of novos) { pedacos.push(p); p.vem = pedaco(p); p.vem.catch(() => pedacos.splice(pedacos.indexOf(p), 1)) }
      return Promise.all([...new Set(faltam.map(([de, n]) => pedacos.find(p => p.de <= de && de + n <= p.fim)))].map(p => p.vem))
    },
    comecar,
    ler: (de, n) => dados.slice(de, de + n).buffer,
    get largado() { return signal.aborted },
    largar() { desistir.abort() },
  }
}

/** Celular fica no tamanho menor; tela que mostra o palco com mais de 1200 pontos de altura leva o maior. */
export function tamanhoDaTela() {
  const celular = matchMedia('(pointer: coarse)').matches && Math.min(screen.width, screen.height) < 600
  return !celular && Math.min(innerHeight, innerWidth * .75) * devicePixelRatio > 1200 ? 'g' : 'p'
}

// Abrir WebP grande no fio da página engasga o jogo no Safari: quem abre são estes ajudantes.
function criarAjudantes(quantos) {
  const codigo = `onmessage = async ({ data: [n, b, d] }) => { try { const i = await createImageBitmap(new Blob([b], { type: 'image/webp' }), { colorSpaceConversion: 'none', ...d && { premultiplyAlpha: 'premultiply' } }); postMessage([n, i], [i]) } catch (e) { postMessage([n, null, String(e)]) } }`
  const url = URL.createObjectURL(new Blob([codigo], { type: 'text/javascript' })), espera = new Map(), fila = []
  let n = 0
  const livres = Array.from({ length: quantos }, () => {
    const w = new Worker(url)
    w.onmessage = ({ data: [k, imagem, erro] }) => { const e = espera.get(k); espera.delete(k); livres.push(w); andar(); imagem ? e.ok(imagem) : e.erro(new Error(erro)) }
    return w
  })
  const andar = () => { while (livres.length && fila.length) { const t = fila.shift(), k = n++; espera.set(k, t); const b = t.bytes(); livres.pop().postMessage([k, b, t.folha], [b]) } }
  return {
    abrir(bytes, agora, folha = false) {
      const t = { bytes, folha }, pronta = new Promise((ok, erro) => Object.assign(t, { ok, erro }))
      fila[agora ? 'unshift' : 'push'](t); andar()
      return { pronta, apressar() { const i = fila.indexOf(t); if (i > 0) { fila.splice(i, 1); fila.unshift(t) } } } // já é a vez dele: passa na frente
    },
  }
}

/** null quando o pacote redesenhado não está no ar. */
export async function abrirArte() {
  let indice
  try { indice = await buscar('indice.json', {}, emJson) } catch (erro) { console.info('sem arte redesenhada:', erro.message); return null }
  const ajudantes = criarAjudantes(Math.min(4, Math.max(2, (navigator.hardwareConcurrency ?? 4) - 2)))
  const abertos = new Map() // chave → { imagem, pontos, carga }, do mais antigo ao mais novo uso
  let pontos = 0, maior = 0, surpresas = 0, atrasadas = 0, presos = new Set(), teto = TAMANHOS.g.teto, guarda = TAMANHOS.g.guarda, quadro = 0, passar = null

  const fecharUma = (chave, a) => { a.imagem.close(); abertos.delete(chave); pontos -= a.pontos }
  function podar() {
    if (pontos <= teto) return
    for (const [chave, a] of abertos) {
      if (presos.has(chave) || !a.imagem) continue
      fecharUma(chave, a)
      if (pontos <= teto) return
    }
  }
  /** A imagem, se já está aberta; senão pede e devolve null. `arquivo`: de onde vêm os bytes, se ainda podem estar na rede. */
  function imagem(chave, quantos, bytes, agora, arquivo, de, n) {
    const a = abertos.get(chave)
    if (a) { a.uso = quadro; abertos.delete(chave); abertos.set(chave, a); if (agora && !a.imagem) { a.agora = true; a.apressar?.(); if (!a.tarde) { a.tarde = true; atrasadas++ } } return a.imagem }
    const novo = { imagem: null, pontos: quantos, uso: quadro, tarde: agora, agora, apressar: null }
    if (agora) surpresas++
    abertos.set(chave, novo); pontos += quantos
    podar(); maior = Math.max(maior, pontos)
    const abrir = () => { const { pronta, apressar } = ajudantes.abrir(bytes, novo.agora); novo.apressar = apressar; return pronta }
    const pronta = !arquivo || arquivo.tem(de, n) ? abrir() : arquivo.trazer([[de, n]]).then(() => abertos.get(chave) === novo ? abrir() : null)
    pronta.then(i => { if (abertos.get(chave) === novo) novo.imagem = i && passar ? passar(i) : i; else i?.close() },
      erro => { if (!arquivo?.largado) console.warn(chave, erro); if (abertos.get(chave) === novo) { abertos.delete(chave); pontos -= quantos } })
    return null
  }

  // Os arquivos inteiros vêm um de cada vez, o da sala da tela na frente, sem tomar a rede do que está por aparecer.
  const inteiros = [], abrindo = new Set(); let atual = null
  function baixarInteiros() {
    const vez = inteiros.find(c => c.nome === atual) ?? inteiros[0]
    if (!vez || vez.vindo || (vez.nome !== atual && inteiros.some(c => c.vindo))) return
    vez.vindo = true
    vez.arquivo.comecar().catch(() => {}).then(() => { tirar(vez) })
  }
  function tirar(c) { const i = inteiros.indexOf(c); if (i >= 0) inteiros.splice(i, 1); c.completa(); baixarInteiros() }
  const trechos = (c, desenhos) => [...desenhos].map(d => c.lista[d]).filter(Boolean)
  /** As peças de cada cena, para pedir as vizinhas juntas. */
  const porCena = pecas => { const m = new Map(); for (const [qual, c] of pecas) if (c && qual !== 'fundo') m.get(c)?.push(qual) ?? m.set(c, [qual]); return [...m] }

  return {
    tem: nome => nome in indice.cenas,
    /** Baixa a cena, ainda comprimida: volta com o cenário e os desenhos `ja` à mão. `seguir()`, com a sala já aberta, traz cada grupo de `depois` e, por fim, o arquivo todo. */
    async preparar(nome, tamanho, [ja, depois] = [[], []]) {
      const { pasta, fundo, v } = indice.cenas[nome], raiz = `cenas/${pasta}/`, sufixo = v ? `?v=${v}` : '', desistir = new AbortController(), pedido = { priority: 'high', signal: desistir.signal }
      const vindo = { nome, desistir }; abrindo.add(vindo)
      let c, arquivo
      try {
        const cenario = fundo && buscar(`${raiz}fundo-${tamanho}.webp${sufixo}`, pedido, bruto); if (cenario) cenario.catch(() => {})
        const lista = (await buscar(`${raiz}arte.json${sufixo}`, pedido, emJson))[tamanho]
        arquivo = criarArquivo(`${raiz}${tamanho}.bin${sufixo}`, lista.reduce((n, d) => d ? Math.max(n, d[0] + d[1]) : n, 0), desistir)
        c = { nome, tamanho, lista, arquivo, fundo: null }; c.tudo = new Promise(ok => { c.completa = () => { c.veio = true; ok() } })
        const [f] = await Promise.all([cenario, arquivo.trazer(trechos(c, ja))])
        c.fundo = f || null
      } catch (erro) { const largada = desistir.signal.aborted; desistir.abort(); throw Object.assign(erro, { largada }) } finally { abrindo.delete(vindo) }
      c.seguir = async () => {
        for (const d of depois) if (!arquivo.largado) await arquivo.trazer(trechos(c, d)).catch(() => {}) // na ordem em que aparecem
        if (arquivo.largado) c.completa(); else { inteiros.push(c); baixarInteiros() }
      }
      return c
    },
    /** Quem está na tela passa na frente, e quem ainda vinha e já não é esperado sai da rede. */
    esperadas(nomes) { [atual] = nomes; for (const v of abrindo) if (!nomes.has(v.nome)) v.desistir.abort(); baixarInteiros() },
    /** O resto do arquivo desta cena ainda está vindo? */
    baixando: c => !!c && !c.veio,
    /** Os desenhos destas peças já saíram da rede? */
    baixadas: pecas => porCena(pecas).every(([c, ds]) => trechos(c, ds).every(([de, n]) => c.arquivo.tem(de, n))),
    baixar: pecas => Promise.all(porCena(pecas).map(([c, ds]) => c.arquivo.trazer(trechos(c, ds)))),
    /** Peça: ['fundo', cena], [desenho, cena] ou [função que desenha, null, { k, x, y, w, h }]. Devolve o que pôr na tela, na mesma ordem, ou null se falta alguma imagem. */
    juntar(pecas, agora = true) {
      const saida = []; let falta = false
      for (const [qual, c, lugar] of pecas) {
        if (!c) { saida.push({ desenha: qual, ...lugar }); continue }
        const chave = `${c.nome}/${c.tamanho}/`, { escala } = TAMANHOS[c.tamanho]
        if (qual === 'fundo') {
          const i = imagem(chave + qual, 640 * 480 * escala ** 2, () => c.fundo.slice(0), agora)
          saida.push({ k: chave + qual, imagem: i, x: 0, y: 0, w: 640 * escala, h: 480 * escala }); falta ||= !i
        } else {
          const d = c.lista[qual]; if (!d) continue // desenho vazio também no disco
          const [de, bytes, x, y, w, h] = d, i = imagem(chave + de, w * h, () => c.arquivo.ler(de, bytes), agora, c.arquivo, de, bytes)
          saida.push({ k: chave + qual, imagem: i, x, y, w, h }); falta ||= !i
        }
      }
      return falta ? null : saida
    },
    /** As peças que não podem sair da memória: as da tela e as que vêm já. `q`: o quadro do jogo. */
    prender(pecas, tamanho, q) {
      ({ teto, guarda } = TAMANHOS[tamanho]); quadro = q
      presos = new Set(pecas.filter(p => p[1]).map(([qual, c]) => `${c.nome}/${c.tamanho}/${qual === 'fundo' ? qual : c.lista[qual]?.[0]}`))
    },
    cabe: () => pontos < teto,
    /** Como uma imagem recém-aberta passa a ser guardada: `f(imagem)` devolve { width, height, close }. */
    naPlaca(f) { passar = f },
    /** Nada do que estava aberto vale mais: o que fizer falta se abre de novo. */
    esvaziar() { for (const a of abertos.values()) a.imagem?.close(); abertos.clear(); pontos = 0 },
    /** Fecha o que não aparece há um tempo nem vai aparecer até onde se previu; se ainda sobra, o que vai demorar mais. `frente`: os quadros previstos; `ver`: a vista de cada cena. */
    arrumar(frente, ver) {
      const vem = new Map(), livres = []
      for (const [i, f] of frente.entries()) for (const [cena, d] of f.camadas) { const c = ver(cena)?.nova, x = c?.lista[d]; if (x) { const chave = `${c.nome}/${c.tamanho}/${x[0]}`; if (!vem.has(chave)) vem.set(chave, i) } }
      for (const [chave, a] of abertos) {
        if (presos.has(chave) || !a.imagem) continue
        const falta = vem.get(chave), faz = Math.abs(quadro - a.uso) // um save aberto pode voltar no tempo
        if (falta === undefined && faz > LEMBRA) fecharUma(chave, a); else livres.push([falta ?? 1e4 + faz, chave, a])
      }
      if (pontos > guarda) for (const [, chave, a] of livres.sort((a, b) => b[0] - a[0])) { fecharUma(chave, a); if (pontos <= guarda) break }
    },
    /** Uma folha de 1996, aberta longe do fio da página. */
    async folha(blob) { const b = await blob.arrayBuffer(); return ajudantes.abrir(() => b, true, true).pronta },
    soltar(c) {
      c.arquivo.largar(); tirar(c)
      const raiz = `${c.nome}/${c.tamanho}/`
      for (const [chave, a] of abertos) if (chave.startsWith(raiz)) { a.imagem?.close(); abertos.delete(chave); pontos -= a.pontos }
    },
    medidas: () => ({ abertos: abertos.size, mb: Math.round(pontos * 4 / 1e6), maiorMb: Math.round(maior * 4 / 1e6), tetoMb: teto * 4 / 1e6, surpresas, atrasadas }),
  }
}

/**
 * Onde duas pilhas de peças { k, x, y, w, h } se veem diferentes: retângulos inteiros, sem sobreposição.
 * As peças que as duas têm na mesma ordem ficam; só as outras contam. Fora desses retângulos, cada ponto da tela é
 * coberto pelas mesmas peças na mesma ordem, então o que já está pintado ali continua certo, ponto a ponto.
 */
export function ondeMudou(antes, agora, largura, altura) {
  const igual = (a, b) => a.k === b.k && a.x === b.x && a.y === b.y && a.w === b.w && a.h === b.h
  let de = 0, a = antes.length, b = agora.length
  while (de < a && de < b && igual(antes[de], agora[de])) de++
  while (a > de && b > de && igual(antes[a - 1], agora[b - 1])) { a--; b-- }
  const A = antes.slice(de, a), B = agora.slice(de, b), soltas = []
  // A maior sequência comum entre os dois meios.
  const maior = Array.from({ length: A.length + 1 }, () => new Uint16Array(B.length + 1))
  for (let i = A.length - 1; i >= 0; i--) for (let j = B.length - 1; j >= 0; j--) maior[i][j] = igual(A[i], B[j]) ? maior[i + 1][j + 1] + 1 : Math.max(maior[i + 1][j], maior[i][j + 1])
  for (let i = 0, j = 0; i < A.length || j < B.length;) {
    if (i < A.length && j < B.length && igual(A[i], B[j])) { i++; j++ } else if (j === B.length || (i < A.length && maior[i + 1][j] >= maior[i][j + 1])) soltas.push(A[i++]); else soltas.push(B[j++])
  }
  const saida = []
  for (const p of soltas) {
    let r = [Math.max(0, Math.floor(p.x)), Math.max(0, Math.floor(p.y)), Math.min(largura, Math.ceil(p.x + p.w)), Math.min(altura, Math.ceil(p.y + p.h))]
    if (r[0] >= r[2] || r[1] >= r[3]) continue
    for (let n = 0; n < saida.length;) { // encostou noutro: viram um só, que pode encostar em mais um
      const s = saida[n]
      if (s[0] < r[2] && r[0] < s[2] && s[1] < r[3] && r[1] < s[3]) { r = [Math.min(r[0], s[0]), Math.min(r[1], s[1]), Math.max(r[2], s[2]), Math.max(r[3], s[3])]; saida.splice(n, 1); n = 0 } else n++
    }
    saida.push(r)
  }
  return saida
}

/** Os desenhos dos próximos quadros, na ordem em que vão aparecer: o vídeo que anda, a volta do laço e o seguinte da fila. */
export function adiante(estado, midia, quantos) {
  const m = estado.midias[estado.cena], saida = [], vistos = new Set()
  if (!m) return saida
  const secao = v => midia.cenas[v.cena]?.videos[v.arquivo]?.[v.secao]
  const desenhos = (v, q) => (secao(v)?.faixas ?? []).map(f => { let resta = q; for (const [d, dura] of f) if ((resta -= dura) < 0) return d; return -1 })
  const fila = m.videos.map(v => ({ video: v.video, quadro: v.quadro, pausado: v.pausado, fila: v.fila, resta: v.limite ? v.limite - v.ciclos : Infinity, espera: m.esperas.filter(o => o.faz === 'tocarVideo' && o.fila === v.fila) }))
  for (const o of m.esperas) if (o.faz === 'tocarVideo' && !fila.some(v => v.fila === o.fila)) fila.push({ video: o.video, quadro: -1, resta: 1, espera: [] })
  for (let n = 1; n <= quantos; n++) for (const v of fila) {
    if (!v.video || (v.pausado && !v.espera.length)) continue
    if (v.pausado || ++v.quadro >= (secao(v.video)?.quadros ?? 1)) {
      if (!v.pausado && --v.resta > 0) v.quadro = 0
      else if (v.espera.length) { const o = v.espera.shift(); Object.assign(v, { video: o.video, quadro: 0, pausado: false, resta: o.voltas || Infinity }) }
      else { v.video = null; continue }
    }
    for (const d of desenhos(v.video, v.quadro)) {
      const chave = `${v.video.cena}/${d}`
      if (d >= 0 && !vistos.has(chave)) { vistos.add(chave); saida.push([v.video.cena, d]) }
    }
  }
  return saida
}
