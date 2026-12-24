// Cumpre as ordens do roteiro. Cada cena tem a sua mídia: ao sair sem descarregar, ela fica parada e
// guardada; o som é um só para o jogo todo. Uma ordem espera na fila da cena até os canais dela acabarem.
import { recolher } from './canais.js'
import { carregada, midiaNova } from './estado.js'
import { executar } from './interprete.js'
import { esquecer, registrar } from './memoria.js'
import { perguntaDeSaida } from './pedidos.js'
import * as som from './som.js'
import * as video from './video.js'

const FUNDO = 16
export const midiaDaCena = (e, cena = e.cena) => (e.midias[cena] ??= midiaNova())

// ---------- fila de espera ----------

const FICA = Symbol('fica')

const executa = {
  tocarVideo(j, m, o, antes) {
    // Na fila, um de cada vez.
    if (o.canal !== o.fila && (antes.some(a => a.fila === o.fila) || m.videos.some(v => v.fila === o.fila))) return FICA
    j.e.fases[o.fila] = 'ativa'
    video.comecar(j, m, o)
    j.rastro?.('V', 'comeca', o.canal, o.video.ator)
  },
  tocarSom(j, m, o) {
    if (j.e.fases[o.fila] !== 'ativa' && o.canal !== o.fila) return FICA
    j.e.fases[o.fila] = 'ativa'
    som.comecar(j, o)
    j.rastro?.('S', 'comeca', o.canal)
  },

  seguirCanal: (j, m, o) => noCanal(j, m, o, v => { v.pausado = false }),
  fecharLacoCanal: (j, m, o) => noCanal(j, m, o, video.fecharLaco),
  pararCanal(j, m, o) {
    if (j.gabarito) return noCanal(j, m, o, () => pararFilaDeVideo(j, m, o.alvo))
    if (o.alvo in j.e.fases) pararFilaDeVideo(j, m, o.alvo) // vale também para o que ainda nem começou
  },
  seguirVideo: (j, m, o) => comVideo(m, o, v => { v.pausado = false }),
  fecharLacoVideo: (j, m, o) => comVideo(m, o, video.fecharLaco),
  pararVideo: (j, m, o) => comVideo(m, o, v => pararFilaDeVideo(j, m, v.fila)),
  pararTodoVideo(j, m, o) { for (const fila of o.filas) pararFilaDeVideo(j, m, fila, o.informa) },

  pararFila: (j, m, o) => { if (o.alvo) pararFilaDeSom(j, o.alvo) },
  pararSom: (j, m, o) => { if (o.alvo) pararFilaDeSom(j, o.alvo) },
  fecharLacoFila: (j, m, o) => naFilaDeSom(j, o, () => som.fecharLaco(j, o.alvo)),
  fecharLacoSom: (j, m, o) => naFilaDeSom(j, o, () => som.fecharLaco(j, o.alvo)),
  fixarFila: (j, m, o) => naFilaDeSom(j, o, () => { j.e.som.fixas[o.alvo] = true }),
  baixarSom(j, m, o) { som.fade(j, o.ms, { subir: false, para: o.para }).origem = o.origem },
  subirSom(j, m, o) { som.fade(j, o.ms, { subir: true }) },
  volumeCheio(j) { j.e.som.volume = 65535 },
  esquecerAvisos(j, m) { m.avisos = []; j.e.avisosSom = [] },

  mostrarCursor(j, m, o) { m.cursorVisivel = o.sim },
  trocarCursor(j, m, o) { if (o.ator) m.cursores[o.ator] = o.cursor; else m.cursor = o.cursor },
}

function noCanal(j, m, o, faz) {
  if (!o.alvo || !(o.alvo in j.e.fases)) return
  if (j.e.fases[o.alvo] === 'espera') return FICA
  const v = m.videos.find(v => v.fila === o.alvo)
  if (v) faz(v)
}
function comVideo(m, o, faz) {
  const v = o.video && m.videos.find(v => video.mesmo(v.video, o.video))
  if (v) faz(v)
}
function naFilaDeSom(j, o, faz) {
  if (!o.alvo || !(o.alvo in j.e.fases)) return
  if (j.e.fases[o.alvo] === 'espera') return FICA
  faz()
}

/** Cumpre o que já pode ser cumprido, na ordem em que foi pedido, até nada mais andar. */
export function drenar(j, m) {
  const { fases } = j.e, viva = o => !o.canal || o.fila in fases
  while (m.esperas.length) {
    const lista = m.esperas, ficam = []
    m.esperas = []
    for (const o of lista) {
      if (!viva(o)) continue
      if (o.deps.some(d => d in fases) || executa[o.faz](j, m, o, ficam) === FICA) ficam.push(o)
    }
    m.esperas = ficam.filter(viva)
    if (m.esperas.length === lista.length) return
  }
}

/** Primeiro a cena da tela, depois as guardadas. No fim devolve os números dos canais que acabaram. */
export function escoar(j) {
  const { e } = j
  drenar(j, midiaDaCena(e))
  for (const nome of Object.keys(e.midias).filter(n => n !== e.cena).sort()) drenar(j, e.midias[nome])
  recolher(e)
}

/**
 * Comando dado a um vídeo, e não a um canal: o original (INTERRUN.DLL, FindChannel e FindCurrentVideo) acha o canal
 * na hora do comando, percorrendo todos por camada e lugar, inclusive o que ainda espera a vez. Encerrar laço só olha
 * o vídeo no ar, e só vale se o primeiro achado não tiver fim. Sem alvo, o comando não faz nada.
 */
function noCanalDoVideo(j, m, o) {
  const canais = [...m.videos]
  if (o.faz !== 'fecharLacoVideo') for (const x of m.esperas) if (x.faz === 'tocarVideo') canais.push({ ...x, ...video.vagaDe(j, m, x) })
  const achado = canais.filter(v => o.video && video.mesmo(v.video, o.video)).sort((a, b) => a.camada - b.camada || a.lugar - b.lugar)[0]
  if (!achado || (o.faz === 'fecharLacoVideo' && achado.limite)) return null
  return { ...o, faz: o.faz.replace(/Video$/, 'Canal'), alvo: achado.fila }
}

function esperar(j, o) {
  const { e } = j, dona = o.origem.cena
  // Ordem sobre um canal vai para a mídia que tem o canal.
  const deVideo = /Canal$/.test(o.faz) && Object.keys(e.midias).sort((a, b) => (b === e.cena) - (a === e.cena))
    .find(n => [...e.midias[n].videos, ...e.midias[n].esperas].some(v => v.canal && v.fila === o.alvo))
  const m = midiaDaCena(e, deVideo || dona)
  if (!j.gabarito && /^(parar|seguir|fecharLaco)Video$/.test(o.faz)) {
    o = noCanalDoVideo(j, m, o)
    if (!o) return
  }
  if (!j.gabarito && o.faz === 'tocarVideo' && o.canal === o.fila) o.lugar = video.lugarLivre(m)
  if (o.faz === 'pararSom' || o.faz === 'fecharLacoSom') o.alvo = filaDoSom(j, o.som)
  if (o.faz === 'pararTodoVideo') o.filas = [...new Set([...m.videos, ...m.esperas.filter(x => x.faz === 'tocarVideo')].map(v => v.fila))].sort((a, b) => a - b)
  m.esperas.push(o)
  drenar(j, m)
}

// ---------- parar ----------

function pararFilaDeVideo(j, m, fila, informa = false) {
  for (const v of m.videos.filter(v => v.fila === fila)) if (informa && v.informa) m.avisos.push(video.aviso(v, 'fim'))
  if (informa) for (const o of m.esperas) if (o.faz === 'tocarVideo' && o.fila === fila && o.informa) m.avisos.push(video.aviso(o, 'fim'))
  for (const v of m.videos) if (v.fila === fila) video.saiu(j, v)
  m.videos = m.videos.filter(v => v.fila !== fila)
  if (!informa) m.avisos = m.avisos.filter(a => a.fila !== fila)
  delete m.reservas[fila]
  delete j.e.fases[fila]
  j.rastro?.('V', 'para', fila)
}

export function pararFilaDeSom(j, fila) {
  if (!(fila in j.e.fases)) return
  const { som: estado } = j.e
  for (const f of new Set([fila, ...estado.ondas.filter(o => o.fila === fila).flatMap(o => som.juntas(estado, o)).map(o => o.fila)])) pararSoEsta(j, f)
}
function pararSoEsta(j, fila) {
  const { e } = j
  e.som.ondas = e.som.ondas.filter(o => o.fila !== fila)
  e.avisosSom = e.avisosSom.filter(a => a.fila !== fila)
  for (const m of Object.values(e.midias)) m.esperas = m.esperas.filter(o => o.faz !== 'tocarSom' || o.fila !== fila)
  acabarFilaDeSom(e, fila)
  j.rastro?.('S', 'para', fila)
}
export function acabarFilaDeSom(e, fila) {
  delete e.som.caudas[fila]; delete e.som.fixas[fila]; delete e.fases[fila]
}

const somEmEspera = e => Object.values(e.midias).flatMap(m => m.esperas).filter(o => o.faz === 'tocarSom')
export const filaTemSom = (e, fila) => e.som.ondas.some(o => o.fila === fila) || somEmEspera(e).some(o => o.fila === fila)
const filasDeSom = e => [...new Set([...e.som.ondas, ...somEmEspera(e)].map(o => o.fila))].sort((a, b) => a - b)
export const pararTodoSom = j => { for (const fila of filasDeSom(j.e)) pararFilaDeSom(j, fila) }

/** Fila em que o clipe é o que toca agora ou o próximo a tocar. */
function filaDoSom(j, qual) {
  const todos = [...j.e.som.ondas, ...somEmEspera(j.e)].sort((a, b) => a.canal - b.canal)
  return todos.find(o => som.mesmo(o.som, qual) && !todos.some(a => a.fila === o.fila && a.canal < o.canal))?.fila ?? null
}

// ---------- ordens de uma rotina ----------

export function aplicar(j, ordens) {
  if (++j.fundo > FUNDO) throw new Error(`mais de ${FUNDO} trocas de cena umas dentro das outras`)
  try {
    for (const o of ordens) {
      escoar(j)
      switch (o.faz) {
        case 'mudarDeCena': mudarDeCena(j, o); break
        case 'soltarCenas': for (const nome of o.cenas) soltarMidia(j, nome); break
        case 'pararTodoSom': {
          if (o.informa) j.e.avisosSom.push(...[...j.e.som.ondas, ...somEmEspera(j.e)].filter(x => x.informa).sort((a, b) => a.canal - b.canal).map(avisoDeSom))
          const avisos = j.e.avisosSom
          pararTodoSom(j)
          if (o.informa) j.e.avisosSom = avisos
          break
        }
        case 'pedir': j.e.pedidos.push(o.pedido); break
        case 'sair': j.e.pedidos.push(o.pergunta ? perguntaDeSaida() : { tipo: 'fim' }); break
        default:
          if (!executa[o.faz]) throw new Error(`ordem «${o.faz}» desconhecida`)
          esperar(j, o)
      }
    }
    recolher(j.e)
  } finally { j.fundo-- }
}
export const avisoDeSom = o => ({ canal: o.canal, fila: o.fila, som: o.som, origem: o.origem })

/** Roda uma rotina e cumpre as ordens dela. */
export function rodar(j, dono, nome, argumentos) {
  const saida = { ordens: [], fecha: false }
  executar(j, dono, nome, argumentos, saida)
  aplicar(j, saida.ordens)
}

// ---------- troca de cena ----------

/** Cada um só começa depois de cumpridas as ordens do anterior. */
export function fase(j, cena, nome) {
  for (const dono of j.roteiro.respondem(cena, nome)) { recolher(j.e); rodar(j, dono, nome) }
}

/** Larga a mídia de uma cena: os vídeos somem, o som continua na cena da tela. */
function soltarMidia(j, nome, destino = midiaDaCena(j.e)) {
  const { e } = j, m = e.midias[nome]
  if (!m) return
  destino.esperas.push(...m.esperas.filter(o => o.faz === 'tocarSom'))
  for (const v of [...m.videos, ...m.esperas.filter(o => o.faz === 'tocarVideo')]) delete e.fases[v.fila]
  for (const fila of Object.keys(m.reservas)) delete e.fases[fila]
  delete e.midias[nome]
}

function mudarDeCena(j, { cena: nome, descarrega, corte }) {
  const { e } = j, anterior = e.cena
  if (!carregada(e, nome)) { registrar(j, nome); fase(j, nome, 'PostLoad') }
  const nova = midiaDaCena(e, nome)
  if (anterior !== nome) {
    if (descarrega) {
      if (!j.saindo.has(anterior)) {
        j.saindo.add(anterior)
        try { fase(j, anterior, 'PreDestroy') } finally { j.saindo.delete(anterior) }
        esquecer(j, anterior)
      }
      soltarMidia(j, anterior, nova)
    } else {
      const velha = midiaDaCena(e, anterior), fixo = o => o.faz === 'tocarSom' && e.som.fixas[o.fila]
      nova.esperas.push(...velha.esperas.filter(fixo))
      velha.esperas = velha.esperas.filter(o => !fixo(o))
    }
  }
  e.cena = nome
  j.trocas++
  if (!j.gabarito) nova.cursorVisivel = false
  e.cursorDevido = true
  for (const f of corte ? ['PreCut', 'PostCut'] : ['PreCreate', 'PostCreate']) fase(j, nome, f)
  j.rastro?.('X', corte ? 'cut' : 'go', anterior, nome, descarrega)
}
