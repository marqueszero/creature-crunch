// O que vem pela frente. O jogo é exato: sem clique nem tecla, os próximos quadros já estão decididos, sorteio incluído.
// Uma cópia sem tela nem som anda alguns segundos na frente e conta quais desenhos, sons e cenas vêm. Não muda
// nada no jogo de verdade. Um clique, uma resposta ou um save aberto mudam o futuro: a cópia recomeça dali.
const LONGE = 24 * 12, POR_VEZ = 8

/** `novo`: cria um jogo igual ao que está na tela. */
export function criarPrevisao(novo) {
  let copia = null, fila = [], ate = 0, parada = false, velho = true, agora = 0
  const cenas = new Map(), sons = new Map() // quem vem → o primeiro e o último quadro em que faz falta
  const marcar = (mapa, chave) => { const q = mapa.get(chave); if (q) q[1] = ate; else mapa.set(chave, [ate, ate]) }
  const chave = q => JSON.stringify([q.cena, q.camadas])
  function andar() {
    const antes = copia.estado().quadros
    copia.avancar()
    ate = copia.estado().quadros
    if (ate === antes) { parada = true; return } // uma pergunta aberta: dali em diante depende da resposta
    const q = copia.quadro()
    fila.push({ quadro: ate, cena: q.cena, camadas: q.camadas, chave: chave(q) })
    marcar(cenas, q.cena); for (const n of copia.cenas().preparar) marcar(cenas, n)
    for (const v of copia.vozes()) marcar(sons, v.cena === null ? `/${v.arquivo}` : `${v.cena}/${v.arquivo}`)
  }
  return {
    /** Quem joga mexeu em algo: o que estava previsto não vale mais. */
    mudou() { velho = true },
    /** Nada mexeu no jogo desde a última vez que se olhou. */
    emDia: () => !velho,
    /** Avisa sozinho a cada clique, tecla, resposta ou save aberto neste jogo. */
    vigiar(jogo) {
      for (const nome of ['ponteiro', 'tecla', 'responder', 'restaurar']) { const faz = jogo[nome]; jogo[nome] = (...a) => { velho = true; return faz(...a) } }
      velho = true; return jogo
    },
    /** Os próximos `perto` quadros, em ordem: [{ quadro, cena, camadas }]. A cada chamada a cópia vai um pouco mais longe. */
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
    /** Tudo o que já se previu, em ordem. */
    tudo: () => fila,
    /** As cenas que vão ser mostradas ou carregadas até onde a cópia já chegou, da mais próxima à mais distante. */
    cenas: () => [...cenas].filter(([, [, fim]]) => fim > agora).map(([nome]) => nome),
    /** Os sons que vão tocar, [cena | null, arquivo], na ordem; `quantos`: só os que fazem falta nesses quadros. */
    sons: (quantos = Infinity) => [...sons].filter(([, [de, fim]]) => fim > agora && de <= agora + quantos).map(([k]) => { const i = k.indexOf('/'); return [i ? k.slice(0, i) : null, k.slice(i + 1)] }),
    /** Para onde vai quem pular a abertura agora, ou null. */
    depoisDaAbertura(jogo, naAbertura) {
      const c = novo(); c.restaurar(jogo.salvar()); c.tecla(27)
      if (c.pedido()) c.responder('sim')
      for (let q = 0; q < 24 * 60 && naAbertura(c.cenas().atual) && !c.pedido(); q++) c.avancar()
      return naAbertura(c.cenas().atual) ? null : c.cenas().atual
    },
  }
}
