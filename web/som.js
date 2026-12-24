// Relógio e som. O tempo do jogo é o tempo da placa de áudio: suspender o áudio para tudo junto.
const FOLGA = 0.04 // o som sai 40 ms depois do quadro que o pediu, para começar sempre na hora marcada

export function criarSom(pacote) {
  const ctx = new AudioContext({ latencyHint: 'interactive' })
  const geral = ctx.createGain(), teto = ctx.createDynamicsCompressor()
  // Várias vozes cheias somadas passam do máximo e estalam: um limitador segura só os picos.
  Object.entries({ threshold: -4, knee: 0, ratio: 20, attack: 0.002, release: 0.12 }).forEach(([k, v]) => { teto[k].value = v })
  const saida = ctx.createGain(); saida.gain.value = 0.8 // o limitador do navegador sobe o volume por conta própria
  // Teste não faz barulho em aparelho nenhum (22/12): com ?depurar a última torneira fica fechada e o som se mede em `saida`. Para ouvir: ?depurar&som
  const torneira = ctx.createGain(), opcoes = new URLSearchParams(location.search); torneira.gain.value = opcoes.has('depurar') && !opcoes.has('som') ? 0 : 1
  geral.connect(teto).connect(saida).connect(torneira).connect(ctx.destination)
  const tocando = new Map() // id → { fonte, ganho, inicio, fim, voltas, duracao }
  let epoca = 0 // instante do áudio em que o jogo estava no zero
  const naPlaca = ms => epoca + ms / 1000 + FOLGA

  function calar(voz) { try { voz.fonte.stop() } catch {} voz.fonte.disconnect(); voz.ganho.disconnect() }

  function ligar(v) {
    const som = pacote.somPronto(v.cena, v.arquivo)
    if (!som) { pacote.som(v.cena, v.arquivo).catch(erro => console.error(erro)); return } // tenta de novo no próximo quadro
    const fonte = ctx.createBufferSource(), ganho = ctx.createGain()
    fonte.buffer = som; fonte.connect(ganho).connect(geral)
    const inicio = naPlaca(v.inicioMs), passou = Math.max(0, ctx.currentTime - inicio)
    const fim = v.voltas ? inicio + som.duration * v.voltas : Infinity
    const voz = { fonte, ganho, inicio, fim, voltas: v.voltas, duracao: som.duration }
    if (passou >= fim - inicio) return void tocando.set(v.id, { ...voz, acabou: true })
    fonte.loop = v.voltas !== 1
    fonte.start(Math.max(inicio, ctx.currentTime), passou % som.duration)
    if (fonte.loop && v.voltas) fonte.stop(fim)
    tocando.set(v.id, voz)
  }

  function volume(voz, v) {
    const g = voz.ganho.gain, chave = JSON.stringify([v.volume, v.fade])
    if (voz.acabou || voz.chave === chave) return
    voz.chave = chave
    g.cancelScheduledValues(0)
    if (!v.fade) return g.setValueAtTime(v.volume, ctx.currentTime)
    const { de, para, inicioMs, fimMs } = v.fade, a = naPlaca(inicioMs), b = naPlaca(fimMs), agora = ctx.currentTime
    const ja = b > a ? Math.min(1, Math.max(0, (agora - a) / (b - a))) : 1
    g.setValueAtTime(de + (para - de) * ja, Math.max(a, agora))
    if (b > agora) g.linearRampToValueAtTime(para, b)
  }

  // No iPhone, quem sai do jogo e volta (ou atende uma ligação) acha o áudio «interrupted», ou «running» com o relógio parado,
  // e resume() sozinho não o tira dali: o jogo ficava congelado até recarregar a página. Suspender e retomar resolve, sem toque.
  let quer = false, visto = -1, desde = 0, acordando = false
  const espera = ms => new Promise(ok => setTimeout(ok, ms)), noPrazo = p => Promise.race([p.catch(() => {}), espera(1000)])
  async function acordar() {
    if (acordando) return
    acordando = true
    for (let vez = 0; quer && !document.hidden && vez < 20; vez++) { // uma ligação pode durar: insiste, sem pressa
      await noPrazo(ctx.suspend())
      if (quer) await noPrazo(ctx.resume())
      const antes = ctx.currentTime; await espera(150)
      if (ctx.currentTime > antes) break
      await espera(500)
    }
    acordando = false; visto = -1; desde = performance.now()
  }

  return {
    ctx, tocando, geral, saida,
    // Quanto o jogo deveria ter andado, em ms.
    agoraMs: () => (ctx.currentTime - epoca) * 1000,
    // Diz que «agora» é o instante `ms` do jogo; usado ao começar, restaurar e depois de um engasgo.
    acertar(ms) { epoca = ctx.currentTime - ms / 1000; for (const v of tocando.values()) if (!v.acabou) calar(v); tocando.clear() },
    andando: () => ctx.state === 'running',
    parar() { quer = false; return ctx.suspend() },
    seguir() { quer = true; visto = -1; desde = performance.now(); return ctx.state === 'interrupted' ? acordar() : ctx.resume() },
    /** A cada quadro da tela: se o relógio devia andar e não anda, acorda a placa. */
    vigiar() {
      const agora = performance.now()
      if (!quer || acordando || ctx.state === 'suspended' || ctx.currentTime !== visto) { visto = ctx.currentTime; desde = agora } else if (agora - desde > 400) acordar()
    },
    volumeGeral(v) { geral.gain.value = v },
    atualizar(vozes) {
      const vivas = new Set()
      for (const v of vozes) {
        vivas.add(v.id)
        if (!tocando.has(v.id)) ligar(v)
        const voz = tocando.get(v.id)
        if (!voz) continue
        if (voz.voltas !== v.voltas && !voz.acabou) { // o laço foi mandado terminar: acaba na próxima emenda
          voz.voltas = v.voltas
          const ciclos = Math.max(1, Math.ceil((ctx.currentTime - voz.inicio) / voz.duracao))
          voz.fim = voz.inicio + voz.duracao * Math.max(ciclos, v.voltas || Infinity)
          if (voz.fim < Infinity) voz.fonte.stop(voz.fim)
        }
        volume(voz, v)
      }
      for (const [id, voz] of tocando) {
        if (vivas.has(id)) continue
        // Quem terminou sozinho ainda tem a folga para soar; quem foi cortado para já.
        if (!voz.acabou && voz.fim - ctx.currentTime > FOLGA * 2.5) calar(voz)
        tocando.delete(id)
      }
    },
  }
}
