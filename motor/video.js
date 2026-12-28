// Track each scene video's clock, layers, drawing and hit area.
// PlayVideoNext queues videos on one channel. Only the first remaining video advances.

const secaoDe = (j, v) => j.midia.cenas[v.cena]?.videos[v.arquivo]?.[v.secao] ?? { quadros: 1, bandeiras: [], faixas: [] }
const bandeira = (j, v) => secaoDe(j, v.video).bandeiras.find(([q]) => q === v.quadro)?.[1] ?? 0
export const mesmo = (a, b) => a.cena === b.cena && a.ator === b.ator && a.secao === b.secao

/** Sort back to front by layer, breaking ties by earlier slot. */
export const emOrdem = m => [...m.videos].sort((a, b) => a.camada - b.camada || a.lugar - b.lugar)

// ---------- layers ----------

function moverCamada(m, video, para, naFrente, voltando = false) {
  const de = video.camada
  if (naFrente ? de >= para : de <= para) return
  for (const outro of m.videos) {
    if (outro === video || (voltando && outro.video.ator === video.video.ator && !outro.junto)) continue
    const c = outro.camada
    if (naFrente ? de < c && c <= para : para <= c && c < de) outro.camada += naFrente ? -1 : 1
  }
  video.camada = para
}

/** Move in front of or behind another actor only if the current order is reversed. */
function encostar(m, video, contaEle) {
  if (!video.junto) return
  const outro = emOrdem(m).find(v => (contaEle || v !== video) && v.video.ator === video.junto)
  if (outro) moverCamada(m, video, outro.camada, video.naFrente)
}

/** When playback ends naturally, undo the relative placement and restore the actor's scripted layer. */
function desencostar(j, m, video) {
  if (!video.junto) return
  const z = j.roteiro.ator(video.video.cena, video.video.ator).z
  const outro = [...m.videos].sort((a, b) => a.lugar - b.lugar).find(v => v.camada === z)
  if (outro) moverCamada(m, video, outro.camada, !video.naFrente, true)
}

// ---------- playback ----------

/** Find the lowest free slot. Even a waiting video reserves one when the command runs. */
export function lugarLivre(m) {
  const tomados = new Set([...m.videos, ...Object.values(m.reservas), ...m.esperas].map(v => v.lugar))
  let lugar = 0
  while (tomados.has(lugar)) lugar++
  return lugar
}

/** Find the channel layer and slot for a play order. */
export const vagaDe = (j, m, ordem) => m.videos.find(v => v.fila === ordem.fila) ?? m.reservas[ordem.fila]
  ?? { camada: j.roteiro.ator(ordem.video.cena, ordem.video.ator).z, lugar: (ordem.canal === ordem.fila ? ordem : m.esperas.find(o => o.canal === ordem.fila))?.lugar ?? Infinity }

export function comecar(j, m, ordem) {
  const antes = m.reservas[ordem.fila], lugar = antes?.lugar ?? ordem.lugar ?? lugarLivre(m)
  delete m.reservas[ordem.fila]
  const { canal, fila, video, origem, informa, junto, naFrente } = ordem
  const v = {
    canal, fila, video, origem, informa, junto, naFrente,
    quadro: 0, ciclos: 0, limite: ordem.voltas === 0 ? 0 : Math.max(1, ordem.voltas), pausado: ordem.pausado,
    camada: antes?.camada ?? j.roteiro.ator(video.cena, video.ator).z, lugar,
  }
  m.videos.push(v)
  trocaDeAgora(j).entraram.add(canal)
  encostar(m, v, !!antes)
  if (bandeira(j, v)) v.pausado = true
  if (informa && v.pausado) m.avisos.push(aviso(v, 'pausa'))
}

export const aviso = (v, tipo) => ({ canal: v.canal, fila: v.fila, tipo, video: v.video, origem: v.origem })

/** Advance all videos one frame. Return finished ones and pause those reaching a marked frame. */
export function avancar(j, m, temSeguinte) {
  const andou = new Set(), acabou = []
  for (const v of m.videos) {
    if (v.pausado) continue
    andou.add(v)
    if (v.quadro + 1 < secaoDe(j, v.video).quadros) v.quadro++
    else if (v.limite && v.ciclos + 1 >= v.limite) acabou.push(v)
    else { v.quadro = 0; v.ciclos++ }
  }
  for (const v of [...m.videos]) {
    if (acabou.includes(v)) {
      desencostar(j, m, v)
      saiu(j, v)
      m.videos.splice(m.videos.indexOf(v), 1)
      if (temSeguinte(v)) m.reservas[v.fila] = { camada: v.camada, lugar: v.lugar }
      if (v.informa) m.avisos.push(aviso(v, 'fim'))
      j.rastro?.('V', 'fim', v.canal)
    } else if (andou.has(v) && bandeira(j, v)) {
      v.pausado = true
      if (v.informa) m.avisos.push(aviso(v, 'pausa'))
    }
  }
  return acabou
}

/** Stop looping after the current cycle. */
export const fecharLaco = v => { v.limite = v.ciclos + 1 }

// ---------- drawing and hit testing ----------

function desenhoNoQuadro(faixa, quadro) {
  for (const [desenho, duracao] of faixa) if ((quadro -= duracao) < 0) return desenho
  return -1
}

/** Return [scene, drawing] pairs from back to front. */
export const camadas = (j, m) => aVista(j, m).flatMap(({ v, desenhos }) => desenhos.map(d => [v.video.cena, d]).reverse())

/**
 * Return visible videos back to front as [{ v, desenhos }], with each video's drawings
 * (desenhos) front to back.
 *
 * The 1996 script starts a new animation and resumes the still pose with RestartVideo. The old video ends on
 * the next frame or after finishing a cycle, sometimes a full second later. Both poses remain visible. They
 * usually aligned pixel for pixel in 1996, but redraws show double outlines.
 * Conversely, StopVideo may remove the pose a frame before the resumed video shows the
 * character, leaving a blank frame.
 * Adjust drawing only. Timing, layers, hit testing and state stay unchanged. Tests set j.emDobro to
 * expose the original overlap.
 */
export function aVista(j, m) {
  const pilha = emOrdem(m).map(v => { const secao = secaoDe(j, v.video); return { v, secao, desenhos: semSobra(v.video, desenhosDe(secao, v.quadro)) } })
  if (j.emDobro) return pilha
  for (const p of pilha) if (!p.v.limite && p.desenhos.length && substituido(j, m, pilha, p.v)) p.desenhos = []
  // Process in start order. `velho` (old) started before `novo` (new).
  const comFigura = m.videos.map(v => pilha.find(p => p.v === v)).filter(p => p.desenhos.length)
  comFigura.forEach((velho, a) => {
    const parecidos = comunsDe(velho.secao), sai = saindo(velho), ultimo = sai && parado(velho)
    for (let b = a + 1; b < comFigura.length; b++) {
      const novo = comFigura[b]
      if (velho.v.video.cena !== novo.v.video.cena) continue
      const mesmaCoisa = parecidos(novo.secao)
      if (sai && (mesmaCoisa && !novo.v.pausado ? cabiaNoComeco(j, velho, novo) : ultimo && cobrem(j, novo.v, novo.desenhos, velho.desenhos))) velho.desenhos = []
      else if (mesmaCoisa) novo.desenhos = novo.desenhos.filter(d => !dublado(j, velho, novo.v, d))
      if (!velho.desenhos.length) break
    }
  })
  if (j.troca?.quadro === j.e.quadros) for (const { v, desenhos } of j.troca.sairam) taparBuraco(j, pilha, v, desenhos)
  return pilha
}

/** If a departing character leaves a gap and a resumed video fills it next frame, draw that frame now. */
function taparBuraco(j, pilha, saiu, figura) {
  const daCena = pilha.filter(p => p.v.video.cena === saiu.video.cena)
  if (daCena.some(p => p.desenhos.some(d => figura.includes(d)))) return
  if (cobrem(j, saiu, daCena.filter(p => j.troca.entraram.has(p.v.canal)).flatMap(p => p.desenhos), figura, .5)) return
  for (const p of daCena) {
    const { v, secao } = p, solto = !v.pausado && ((!v.quadro && !v.ciclos) || bandeira(j, v))
    if (!solto || v.quadro + 1 >= secao.quadros) continue
    const tirados = desenhosDe(secao, v.quadro).filter(d => !p.desenhos.includes(d)), vem = desenhosDe(secao, v.quadro + 1).filter(d => !tirados.includes(d))
    if (vem.some(d => !p.desenhos.includes(d) && (cobrem(j, saiu, [d], figura, .5) || cobrem(j, saiu, figura, [d], .5)))) p.desenhos = vem
  }
}

/** Record this frame's exits and entries only for `aVista` (visible videos). Keep them out of saved state. */
const trocaDeAgora = j => j.troca?.quadro === j.e.quadros ? j.troca : (j.troca = { quadro: j.e.quadros, sairam: [], entraram: new Set() })
export function saiu(j, v) {
  const desenhos = desenhosDe(secaoDe(j, v.video), v.quadro)
  if (desenhos.length) trocaDeAgora(j).sairam.push({ v, desenhos })
}

/**
 * EndVideoLoop can miss a queued pose. Keep painting it while its replacement waits, even if the
 * script has already reassigned the channel. Once the action takes over, leave the old queue
 * running for the script and hit testing. Derive the handoff from the current frame, including
 * after restoring a save or skipping frames.
 */
function substituido(j, m, pilha, v) {
  const { guardados, acoes } = posesDoRoteiro(j.roteiro.dados)
  const { cena, ator } = v.video, ref = guardados.get(chaveDe(v.video))
  if (!ref) return false
  const posterior = o => o.fila > v.fila && o.video.cena === cena
  const novo = pilha.some(p => posterior(p.v) && p.v.video.ator === ator && p.desenhos.length)
  const { aventura, cenas } = j.e.variaveis, daCena = cenas[cena]
  if (!novo) {
    if (v.pausado || m.esperas.some(o => o.alvo === v.fila || o.deps.includes(v.fila))) return false
    // A joint movie owns its actors through its last frame, which may be empty.
    const juntos = m.videos.some(o => posterior(o) && o.limite === 1 && !o.pausado && acoes.get(chaveDe(o.video))?.includes(ator))
    if (!juntos && !jaSaiu(j, v, ref)) return false
  }
  return ![aventura, daCena?.cena, ...Object.values(daCena?.atores ?? {})].some(t => t && Object.values(t).some(x => x?.canal === v.fila && x.meio === 'video'))
}

/** The exit movie may finish before the scene changes. Require a newer, finished channel
 * in the pose's own variable and a fade whose next command leaves this scene. */
function jaSaiu(j, v, ref) {
  const fade = j.e.som.fades[0], cena = v.video.cena
  if (!fade?.para || fade.origem?.cena !== cena) return false
  const fim = j.roteiro.rotina(fade.origem, 'FadeDoneInform')
  if (fim?.comandos.find(o => !o.desligado)?.c !== 'GoToScenario') return false
  const { aventura, cenas } = j.e.variaveis
  const tabela = ref.de === 'aventura' ? aventura : ref.de === 'cena' ? cenas[cena]?.cena : cenas[cena]?.atores[ref.ator]
  const atual = tabela?.[ref.nome]
  return atual?.meio === 'video' && atual.canal > v.fila && !(atual.canal in j.e.fases)
}

/** Only count loops whose play commands always store their channel. A straight-line routine
 * that ends poses and plays a single movie identifies its cast. Discard ambiguous uses. */
const poses = new WeakMap() // shared script data → loop variables and actors in joint movies
function posesDoRoteiro(dados) {
  if (poses.has(dados)) return poses.get(dados)
  const guardados = new Map(), ignorados = new Set(), acoes = new Map(), { aventura, cenas } = dados
  for (const rotinas of [aventura.rotinas, ...Object.values(cenas).flatMap(c => [c.rotinas, ...c.atores.map(a => a.rotinas)])]) for (const { comandos } of Object.values(rotinas)) {
    const ativos = comandos.filter(o => !o.desligado), videos = ativos.filter(o => /^PlayVideo/.test(o.c))
    for (const { para, args } of videos) {
      if (!args.Video.video) continue
      const chave = chaveDe(args.Video.video)
      if (!(args.Loops > 0)) {
        const ref = guardados.get(chave)
        if (para && para.de !== 'rotina' && (!ref || (ref.de === para.de && ref.ator === para.ator && ref.nome === para.nome))) guardados.set(chave, para)
        else ignorados.add(chave)
      }
      const atores = videos.length === 1 && args.Loops === 1 && !ativos.some(o => /^If/.test(o.c))
        ? ativos.filter(o => o.c === 'EndVideoLoop' && o.args.Video.video?.cena === args.Video.video.cena).map(o => o.args.Video.video.ator) : []
      acoes.set(chave, acoes.has(chave) ? acoes.get(chave).filter(a => atores.includes(a)) : atores)
    }
  }
  for (const k of ignorados) guardados.delete(k)
  const resultado = { guardados, acoes }
  poses.set(dados, resultado)
  return resultado
}
const chaveDe = v => `${v.cena}/${v.arquivo}/${v.secao}`

// Some original frames leave a sprite behind after its face moves. Map
// [scene/file/section] to { sprite: face }.
// In Furnace, click Wesley with the box open. Nose 72 belongs to still face 35. The startled face has its
// own, so both appeared for one second.
// This is the only case among 57 animations with a small stationary sprite over a changing face.
const SOBRA = { 'Furnace/WESLEY/11': { 72: 35 } }
function semSobra(video, desenhos) {
  const s = SOBRA[chaveDe(video)]
  return s ? desenhos.filter(d => !(d in s) || desenhos.includes(s[d])) : desenhos
}
const desenhosDe = (secao, quadro) => secao.faixas.map(f => desenhoNoQuadro(f, quadro)).filter(d => d >= 0)

/** Playing the final cycle with no pause marker ahead, so it will finish on its own. */
const saindo = ({ v, secao }) => !v.pausado && !!v.limite && v.ciclos + 1 >= v.limite && !secao.bandeiras.some(([q, b]) => b && q > v.quadro)

/** At most one more frame remains with no new drawing. */
function parado({ v, secao, desenhos }) {
  const resta = secao.quadros - 1 - v.quadro
  return resta <= 0 || (resta === 1 && desenhosDe(secao, v.quadro + 1).every(d => desenhos.includes(d)))
}

/** A shared disc drawing means both videos show the same thing in the same place. */
const comuns = new WeakMap() // section → cached query function
function comunsDe(secao) {
  if (!comuns.has(secao)) {
    const dela = new Set(secao.faixas.flat().map(([d]) => d)), sabe = new Map()
    comuns.set(secao, outra => {
      if (!sabe.has(outra)) sabe.set(outra, outra.faixas.some(f => f.some(([d]) => d >= 0 && dela.has(d))))
      return sabe.get(outra)
    })
  }
  return comuns.get(secao)
}

/** Did the old figure fit inside the new one when the new video started? */
function cabiaNoComeco(j, velho, novo) {
  const { quadros } = velho.secao, faz = novo.v.quadro + novo.v.ciclos * novo.secao.quadros, antes = ((velho.v.quadro - faz) % quadros + quadros) % quadros
  return cobrem(j, novo.v, desenhosDe(novo.secao, 0), desenhosDe(velho.secao, antes))
}

/** Is drawing d from the new video a pose of the old figure on the same track at the same location? */
const dublado = (j, velho, novo, d) => velho.secao.faixas.some(f => {
  if (!f.some(([x]) => x === d)) return false
  const agora = desenhoNoQuadro(f, velho.v.quadro)
  return velho.desenhos.includes(agora) && (agora === d || cobrem(j, novo, [agora], [d], .5))
})

/**
 * Does cima (top) cover at least fraction parte of baixo (bottom)? Sample one pixel in
 * nine and cache the result.
 */
const tapados = new WeakMap() // media scene → map from lookup key to covered fraction
function cobrem(j, v, cima, baixo, parte = .9) {
  const { cena } = v.video, midia = j.midia.cenas[cena], chave = `${cima}|${baixo}`
  let sabe = tapados.get(midia)
  if (!sabe) tapados.set(midia, sabe = new Map())
  if (!sabe.has(chave)) {
    let pontos = 0, tapa = 0
    const vistos = new Set()
    for (const d of baixo) {
      const [, , , w, h, x, y] = midia.desenhos[d]
      for (let b = Math.max(0, Math.ceil(y / 3) * 3); b < Math.min(480, y + h); b += 3) for (let a = Math.max(0, Math.ceil(x / 3) * 3); a < Math.min(640, x + w); a += 3) {
        const p = b * 640 + a
        if (vistos.has(p) || !j.cobre(cena, d, a, b)) continue
        vistos.add(p); pontos++
        if (cima.some(c => j.cobre(cena, c, a, b))) tapa++
      }
    }
    if (!pontos) return false // offscreen or still waiting for the scene mask
    sabe.set(chave, tapa / pontos)
  }
  return sabe.get(chave) >= parte
}

const dentro = ([l, t, r, b], x, y) => x >= l && x <= r && y >= t && y <= b

/**
 * Return the actor at this point or null. Test a playing video's drawing or marked hit area,
 * otherwise use the rectangle.
 */
export function atorEm(j, m, cena, x, y) {
  const camadaDe = {}
  for (const v of emOrdem(m)) camadaDe[v.video.ator] = v.camada
  const atores = j.roteiro.cena(cena).atores.filter(a => a.z >= 0)
    .map((a, i) => ({ a, i, camada: camadaDe[a.nome] ?? a.z })).sort((a, b) => b.camada - a.camada || a.i - b.i)
  for (const { a } of atores) {
    const v = m.videos.findLast(v => v.video.ator === a.nome)
    if (v ? acerta(j, v, x, y) : a.retangulo && dentro(a.retangulo, x, y)) return a.nome
  }
  return null
}

function acerta(j, { video, quadro }, x, y) {
  const marcado = j.roteiro.cena(video.cena).toques[video.arquivo]?.[video.secao]?.find(([de, quantos]) => quadro >= de && quadro < de + quantos)
  if (marcado) return marcado[2] !== null && dentro(marcado[2], x, y)
  return secaoDe(j, video).faixas.some(f => {
    const d = desenhoNoQuadro(f, quadro)
    return d >= 0 && j.cobre(video.cena, d, x, y)
  })
}
