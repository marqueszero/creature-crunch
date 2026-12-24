// Vídeos em cena: relógio de cada um, camadas, desenho e área de clique.
// Uma fila é uma sequência de vídeos no mesmo canal (PlayVideoNext); só o primeiro que resta anda.

const secaoDe = (j, v) => j.midia.cenas[v.cena]?.videos[v.arquivo]?.[v.secao] ?? { quadros: 1, bandeiras: [], faixas: [] }
const bandeira = (j, v) => secaoDe(j, v.video).bandeiras.find(([q]) => q === v.quadro)?.[1] ?? 0
export const mesmo = (a, b) => a.cena === b.cena && a.ator === b.ator && a.secao === b.secao

/** De trás para a frente: camada, e no empate o lugar mais antigo. */
export const emOrdem = m => [...m.videos].sort((a, b) => a.camada - b.camada || a.lugar - b.lugar)

// ---------- camadas ----------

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

/** «Na frente de» ou «atrás de» outro ator: só muda se a relação estiver invertida. */
function encostar(m, video, contaEle) {
  if (!video.junto) return
  const outro = emOrdem(m).find(v => (contaEle || v !== video) && v.video.ator === video.junto)
  if (outro) moverCamada(m, video, outro.camada, video.naFrente)
}

/** Ao acabar sozinho, o vídeo desfaz a relação e volta à camada escrita para o ator. */
function desencostar(j, m, video) {
  if (!video.junto) return
  const z = j.roteiro.ator(video.video.cena, video.video.ator).z
  const outro = [...m.videos].sort((a, b) => a.lugar - b.lugar).find(v => v.camada === z)
  if (outro) moverCamada(m, video, outro.camada, !video.naFrente, true)
}

// ---------- vida ----------

/** O menor lugar vago. O vídeo que ainda espera já tem o seu, dado na hora do comando. */
export function lugarLivre(m) {
  const tomados = new Set([...m.videos, ...Object.values(m.reservas), ...m.esperas].map(v => v.lugar))
  let lugar = 0
  while (tomados.has(lugar)) lugar++
  return lugar
}

/** Camada e lugar do canal em que uma ordem de tocar está. */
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

/** Anda um quadro em todos. Devolve os que acabaram; pausa quem entrou num quadro marcado. */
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

/** O laço termina na volta em curso. */
export const fecharLaco = v => { v.limite = v.ciclos + 1 }

// ---------- desenho e clique ----------

function desenhoNoQuadro(faixa, quadro) {
  for (const [desenho, duracao] of faixa) if ((quadro -= duracao) < 0) return desenho
  return -1
}

/** [[cena, desenho], …] de trás para a frente. */
export const camadas = (j, m) => aVista(j, m).flatMap(({ v, desenhos }) => desenhos.map(d => [v.video.cena, d]).reverse())

/**
 * O que cada vídeo mostra neste quadro, de trás para a frente: [{ v, desenhos }], desenhos da frente para trás.
 *
 * O roteiro de 1996 começa a animação nova e só solta a pose parada (RestartVideo); como o vídeo solto acaba no
 * quadro seguinte, os dois ficam na tela juntos. Às vezes o antigo ainda termina a volta, um segundo. No traço de
 * 1996 os dois quase sempre coincidiam ponto a ponto; no redesenhado o contorno sai em dobro. E há o contrário: a pose
 * sai com StopVideo e o vídeo solto só mostra o personagem no quadro seguinte, então por um quadro não há ninguém.
 * Isto só escolhe o que se pinta: relógio, camadas, clique e estado não sabem. `j.emDobro` desliga, para o teste ver
 * o problema.
 */
export function aVista(j, m) {
  const pilha = emOrdem(m).map(v => { const secao = secaoDe(j, v.video); return { v, secao, desenhos: semSobra(v.video, desenhosDe(secao, v.quadro)) } })
  if (j.emDobro) return pilha
  // Na ordem em que começaram: `velho` veio antes de `novo`.
  for (const p of pilha) if (!p.v.limite && p.desenhos.length && pilha.some(o => o.v.fila > p.v.fila && o.desenhos.length && o.v.video.ator === p.v.video.ator && o.v.video.cena === p.v.video.cena) && perdido(j, p.v)) p.desenhos = []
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

/** Quem saiu agora não foi substituído, e um vídeo que acabou de ser solto traz alguém para o lugar no próximo quadro: esse quadro se pinta já. */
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

/** Quem saiu e quem entrou neste quadro. Não é estado do jogo e não se salva: só `aVista` lê. */
const trocaDeAgora = j => j.troca?.quadro === j.e.quadros ? j.troca : (j.troca = { quadro: j.e.quadros, sairam: [], entraram: new Set() })
export function saiu(j, v) {
  const desenhos = desenhosDe(secaoDe(j, v.video), v.quadro)
  if (desenhos.length) trocaDeAgora(j).sairam.push({ v, desenhos })
}

/**
 * Laço que o roteiro perdeu. Quem joga clica no meio de uma entrada; a ordem de encerrar o laço roda antes de ele começar e não
 * acha nada, e a variável do canal passa a guardar o seguinte. Era o Brian do vaso, na tela junto do Brian da porta até sair da
 * sala. Só se esconde enquanto o mesmo ator está na tela em vídeo mais novo: às vezes o perdido é o único que resta. Conta só se
 * toda ordem que faz esse laço guarda o canal em variável que dura, e nenhuma o tem mais. Enfeite tocado sem guardar o canal não entra.
 */
function perdido(j, v) {
  if (!lacosGuardados(j.roteiro).has(chaveDe(v.video))) return false
  const { aventura, cenas } = j.e.variaveis, daCena = cenas[v.video.cena]
  return ![aventura, daCena?.cena, ...Object.values(daCena?.atores ?? {})].some(t => t && Object.values(t).some(x => x?.canal === v.fila && x.meio === 'video'))
}
const lacos = new WeakMap() // roteiro → vídeos em laço cujo canal toda ordem guarda
function lacosGuardados(roteiro) {
  if (!lacos.has(roteiro)) {
    const sim = new Set(), nao = new Set(), { aventura, cenas } = roteiro.dados
    for (const rotinas of [aventura.rotinas, ...Object.values(cenas).flatMap(c => [c.rotinas, ...c.atores.map(a => a.rotinas)])]) for (const { comandos } of Object.values(rotinas)) for (const { c, para, args } of comandos) {
      if (/^PlayVideo/.test(c) && !(args.Loops > 0) && args.Video.video) (para && para.de !== 'rotina' ? sim : nao).add(chaveDe(args.Video.video))
    }
    lacos.set(roteiro, new Set([...sim].filter(k => !nao.has(k))))
  }
  return lacos.get(roteiro)
}
const chaveDe = v => `${v.cena}/${v.arquivo}/${v.secao}`

// Erro de montagem gravado no disco de 1996: a peça fica parada na tela depois que o rosto dela saiu dali. [cena/arquivo/seção]: { peça: rosto }.
// Furnace, clique no Wesley com a caixa aberta: o nariz (72) é do rosto parado (35), e o rosto do susto já traz o seu; por um segundo eram dois.
// É a única das 57 animações com peça miúda parada por cima de rosto que muda.
const SOBRA = { 'Furnace/WESLEY/11': { 72: 35 } }
function semSobra(video, desenhos) {
  const s = SOBRA[chaveDe(video)]
  return s ? desenhos.filter(d => !(d in s) || desenhos.includes(s[d])) : desenhos
}
const desenhosDe = (secao, quadro) => secao.faixas.map(f => desenhoNoQuadro(f, quadro)).filter(d => d >= 0)

/** Na última volta, andando, sem marca de pausa pela frente: acaba sozinho. */
const saindo = ({ v, secao }) => !v.pausado && !!v.limite && v.ciclos + 1 >= v.limite && !secao.bandeiras.some(([q, b]) => b && q > v.quadro)

/** Falta no máximo um quadro além deste, sem figura nova. */
function parado({ v, secao, desenhos }) {
  const resta = secao.quadros - 1 - v.quadro
  return resta <= 0 || (resta === 1 && desenhosDe(secao, v.quadro + 1).every(d => desenhos.includes(d)))
}

/** Os dois vídeos têm no disco algum desenho em comum: mostram a mesma coisa no mesmo lugar. */
const comuns = new WeakMap() // seção → pergunta que lembra as respostas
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

/** Quando o novo começou, a figura do velho cabia na dele? */
function cabiaNoComeco(j, velho, novo) {
  const { quadros } = velho.secao, faz = novo.v.quadro + novo.v.ciclos * novo.secao.quadros, antes = ((velho.v.quadro - faz) % quadros + quadros) % quadros
  return cobrem(j, novo.v, desenhosDe(novo.secao, 0), desenhosDe(velho.secao, antes))
}

/** O desenho `d` do vídeo novo é uma pose do que o velho já mostra, na mesma faixa e no mesmo lugar? */
const dublado = (j, velho, novo, d) => velho.secao.faixas.some(f => {
  if (!f.some(([x]) => x === d)) return false
  const agora = desenhoNoQuadro(f, velho.v.quadro)
  return velho.desenhos.includes(agora) && (agora === d || cobrem(j, novo, [agora], [d], .5))
})

/** `cima` tapa ao menos `parte` dos pontos de `baixo`? Olha um ponto em cada nove; a resposta não muda, então fica guardada. */
const tapados = new WeakMap() // cena da mídia → Map(chave → parte tapada)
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
    if (!pontos) return false // fora da tela, ou a máscara da cena ainda não chegou
    sabe.set(chave, tapa / pontos)
  }
  return sabe.get(chave) >= parte
}

const dentro = ([l, t, r, b], x, y) => x >= l && x <= r && y >= t && y <= b

/** O ator da cena que está sob o ponto, ou null. Vídeo no ar vale pelo desenho ou pela área marcada; sem vídeo, o retângulo. */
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
