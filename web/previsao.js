// Without input the next frames are deterministic, including random draws. Run a silent, headless copy a few
// seconds ahead to predict drawings, sounds and scenes without changing the live game.
// Restart prediction after a click, prompt response or loaded save changes the future.
const LONGE = 24 * 12, POR_VEZ = 8

/** `novo` creates a copy of the game on screen. */
export function criarPrevisao(novo) {
  let copia = null, fila = [], ate = 0, parada = false, velho = true, agora = 0
  const cenas = new Map(), sons = new Map() // upcoming asset → first and last frames needing it
  const marcar = (mapa, chave) => { const q = mapa.get(chave); if (q) q[1] = ate; else mapa.set(chave, [ate, ate]) }
  const chave = q => JSON.stringify([q.cena, q.camadas])
  function andar() {
    const antes = copia.estado().quadros
    copia.avancar()
    ate = copia.estado().quadros
    if (ate === antes) { parada = true; return } // stop at an open prompt because later frames depend on the answer
    const q = copia.quadro()
    fila.push({ quadro: ate, cena: q.cena, camadas: q.camadas, chave: chave(q) })
    marcar(cenas, q.cena); for (const n of copia.cenas().preparar) marcar(cenas, n)
    for (const v of copia.vozes()) marcar(sons, v.cena === null ? `/${v.arquivo}` : `${v.cena}/${v.arquivo}`)
  }
  return {
    /** player input invalidated the forecast */
    mudou() { velho = true },
    /** Nothing has changed since the last prediction check. */
    emDia: () => !velho,
    /** Invalidate predictions automatically on every click, key, response or loaded save in this game. */
    vigiar(jogo) {
      for (const nome of ['ponteiro', 'tecla', 'responder', 'restaurar']) { const faz = jogo[nome]; jogo[nome] = (...a) => { velho = true; return faz(...a) } }
      velho = true; return jogo
    },
    /**
     * Return the next `perto` frames in order as [{ quadro, cena, camadas }] (frame, scene, layers). Advance
     * the copy a little farther on each call.
     */
    olhar(jogo, perto) {
      agora = jogo.estado().quadros
      while (fila.length && fila[0].quadro < agora) fila.shift()
      if (fila[0]?.quadro === agora) { if (fila[0].chave !== chave(jogo.quadro())) velho = true; fila.shift() } else if (agora > ate) velho = true
      if (velho || agora < (fila[0]?.quadro ?? agora) - 1) {
        copia ??= novo(); copia.restaurar(jogo.salvar())
        fila = []; ate = agora; parada = velho = false; cenas.clear(); sons.clear()
      }
      for (let n = 0; !parada && ate - agora < LONGE && (ate - agora < perto || n < POR_VEZ); n++) andar()
      return fila.slice(0, perto)
    },
    /** Return all predictions so far in order. */
    tudo: () => fila,
    /** List scenes shown or loaded within the forecast, nearest first. */
    cenas: () => [...cenas].filter(([, [, fim]]) => fim > agora).map(([nome]) => nome),
    /** List sounds in playback order as [scene or null, file]. `quantos` limits the lookahead in frames. */
    sons: (quantos = Infinity) => [...sons].filter(([, [de, fim]]) => fim > agora && de <= agora + quantos).map(([k]) => { const i = k.indexOf('/'); return [i ? k.slice(0, i) : null, k.slice(i + 1)] }),
    /** Return the destination of skipping the intro now, or null. */
    depoisDaAbertura(jogo, naAbertura) {
      const c = novo(); c.restaurar(jogo.salvar()); c.tecla(27)
      if (c.pedido()) c.responder('sim')
      for (let q = 0; q < 24 * 60 && naAbertura(c.cenas().atual) && !c.pedido(); q++) c.avancar()
      return naAbertura(c.cenas().atual) ? null : c.cenas().atual
    },
  }
}
