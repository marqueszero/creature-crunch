// Use the audio device as the game clock so suspending audio pauses everything together.
const FOLGA = 0.04 // schedule sound 40 ms after the requesting frame for consistent start times

export function criarSom(pacote) {
  const ctx = new AudioContext({ latencyHint: 'interactive' })
  const geral = ctx.createGain(), teto = ctx.createDynamicsCompressor()
  // Mixing full-scale voices can clip and crackle. Limit only the peaks.
  Object.entries({ threshold: -4, knee: 0, ratio: 20, attack: 0.002, release: 0.12 }).forEach(([k, v]) => { teto[k].value = v })
  const saida = ctx.createGain(); saida.gain.value = 0.8 // compensate for the browser limiter's automatic gain
  // Silent tests on all devices (22 Dec). With ?depurar, mute the final output and measure at `saida`
  // (output). Use ?depurar&som to listen.
  const torneira = ctx.createGain(), opcoes = new URLSearchParams(location.search); torneira.gain.value = opcoes.has('depurar') && !opcoes.has('som') ? 0 : 1
  geral.connect(teto).connect(saida).connect(torneira).connect(ctx.destination)
  const tocando = new Map() // ID → { fonte, ganho, inicio, fim, voltas, duracao } (source, gain, start, end, loops, duration)
  let epoca = 0 // audio clock time corresponding to game time zero
  const naPlaca = ms => epoca + ms / 1000 + FOLGA

  function calar(voz) { try { voz.fonte.stop() } catch {} voz.fonte.disconnect(); voz.ganho.disconnect() }

  function ligar(v) {
    const som = pacote.somPronto(v.cena, v.arquivo)
    if (!som) { pacote.som(v.cena, v.arquivo).catch(erro => console.error(erro)); return } // retry next frame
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

  // After switching apps or taking a call on iPhone, audio can be "interrupted" or "running" with a frozen
  // clock. Calling resume() alone left the game frozen until reload. Suspend and resume
  // to recover without a tap.
  let quer = false, visto = -1, desde = 0, acordando = false
  const espera = ms => new Promise(ok => setTimeout(ok, ms)), noPrazo = p => Promise.race([p.catch(() => {}), espera(1000)])
  async function acordar() {
    if (acordando) return
    acordando = true
    for (let vez = 0; quer && !document.hidden && vez < 20; vez++) { // calls can last a while, so space out retries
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
    // Elapsed game time expected in milliseconds.
    agoraMs: () => (ctx.currentTime - epoca) * 1000,
    // Align audio now with game time `ms` on startup, restore or after a stall.
    acertar(ms) { epoca = ctx.currentTime - ms / 1000; for (const v of tocando.values()) if (!v.acabou) calar(v); tocando.clear() },
    andando: () => ctx.state === 'running',
    parar() { quer = false; return ctx.suspend() },
    seguir() { quer = true; visto = -1; desde = performance.now(); return ctx.state === 'interrupted' ? acordar() : ctx.resume() },
    /** On each display frame, wake the audio device if its clock should be advancing but is stuck. */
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
        if (voz.voltas !== v.voltas && !voz.acabou) { // end the loop at the next cycle boundary
          voz.voltas = v.voltas
          const ciclos = Math.max(1, Math.ceil((ctx.currentTime - voz.inicio) / voz.duracao))
          voz.fim = voz.inicio + voz.duracao * Math.max(ciclos, v.voltas || Infinity)
          if (voz.fim < Infinity) voz.fonte.stop(voz.fim)
        }
        volume(voz, v)
      }
      for (const [id, voz] of tocando) {
        if (vivas.has(id)) continue
        // Let natural endings play through the scheduling margin. Stop interrupted sounds immediately.
        if (!voz.acabou && voz.fim - ctx.currentTime > FOLGA * 2.5) calar(voz)
        tocando.delete(id)
      }
    },
  }
}
