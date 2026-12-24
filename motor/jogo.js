// A porta do motor (contrato em docs/pt/DESENHO.md). Sem navegador, relógio nem arquivo: quem chama dá o roteiro,
// a mídia e a máscara, e pede um quadro por vez.
import { acabou, contarFade, contarSom, contarTudo, contarVencidos, livre, notandoLivre } from './avisos.js'
import { recolher } from './canais.js'
import { copia, estadoNovo, midiaNova, VERSAO } from './estado.js'
import { cursorEm, ponteiro, tecla } from './entrada.js'
import { registrar, registrarAventura } from './memoria.js'
import { acabarFilaDeSom, avisoDeSom, escoar, fase, filaTemSom, midiaDaCena, pararTodoSom, rodar } from './ordens.js'
import { pedidoAberto, Pergunta } from './pedidos.js'
import { abrirRoteiro } from './roteiro.js'
import { socorrer } from './socorro.js'
import * as som from './som.js'
import * as temporizadores from './temporizadores.js'
import { amostrasDe, msDoQuadro } from './tempo.js'
import * as video from './video.js'

export function criarJogo({ roteiro, midia, cobre, semente = 1, rastro = null, gabarito = false, emDobro = false }) {
  // j.e é o estado, e o único que se salva; o resto é do momento.
  const j = {
    roteiro: abrirRoteiro(roteiro), midia, cobre, rastro, e: estadoNovo(semente),
    gabarito,          // só para o teste: repete os desvios do motor antigo em relação a 1996
    emDobro,           // só para o teste: pinta também a pose que está saindo, como 1996 (video.js, aVista)
    agora: 0,          // instante em amostras do que está sendo tratado
    trocas: 0,         // conta as trocas de cena, para o quadro saber que uma aconteceu
    fundo: 0, saindo: new Set(), respostas: null,
    troca: null,       // quem saiu e quem entrou neste quadro (video.js, taparBuraco)
    antesDaTecla: null, // estado de antes da tecla que pediu para sair: é ele que se salva
  }

  function iniciar() {
    const { inicial } = roteiro
    j.e.cena = inicial
    j.e.cursorDevido = true
    registrarAventura(j)
    registrar(j, inicial)
    const aventura = { cena: inicial, ator: null, aventura: true }
    fase(j, inicial, 'PostLoad')
    if (j.roteiro.rotina(aventura, 'PreCreate')) rodar(j, aventura, 'PreCreate')
    notandoLivre(j, () => { fase(j, inicial, 'PreCreate'); fase(j, inicial, 'PostCreate') })
  }

  // ---------- um quadro ----------

  function avancar() {
    if (pedidoAberto(j.e)) return
    j.e.quadros++
    const agora = amostrasDe(msDoQuadro(j.e.quadros))
    passarSom(agora)
    j.agora = agora
    som.unir(j)
    notandoLivre(j, () => {
      // Uma pausa logo no primeiro quadro é contada antes de o relógio andar.
      const anda = !midiaDaCena(j.e).avisos.length && !j.e.avisosSom.length
      if (anda) passarVideo()
      escoar(j)
      const vencidos = anda ? temporizadores.avancar(j.e) : []
      if (!contarTudo(j)) contarVencidos(j, vencidos)
      if (!gabarito) socorrer(j)
    })
  }

  /** Tudo que o som fez até `agora`, na ordem em que aconteceu. */
  function passarSom(agora) {
    for (let n = 0; ; n++) {
      if (n > 10000) throw new Error('som sem fim no mesmo quadro')
      const { som: estado } = j.e
      const onda = estado.ondas.reduce((a, o) => o.fim <= agora && (!a || o.fim < a.fim) ? o : a, null)
      const fade = estado.fades[0]
      if (fade && fade.fim <= agora && fade.fim <= (onda?.fim ?? Infinity)) { acabarFade(fade); continue }
      if (!onda) return
      j.agora = onda.fim
      estado.ondas.splice(estado.ondas.indexOf(onda), 1)
      j.rastro?.('W', onda.canal, onda.fim)
      if (som.virarVolta(estado, onda)) continue
      notandoLivre(j, () => {
        if (onda.informa) j.e.avisosSom.push(avisoDeSom(onda))
        contarSom(j, onda.canal)
        recolher(j.e)
      })
      if (!(onda.fila in j.e.fases) || filaTemSom(j.e, onda.fila)) continue
      notandoLivre(j, () => {
        acabarFilaDeSom(j.e, onda.fila)
        j.rastro?.('S', 'fim', onda.fila)
        escoar(j)
        contarSom(j, onda.fila)
        recolher(j.e)
      })
    }
  }

  function acabarFade(fade) {
    j.agora = fade.fim
    j.e.som.fades.shift()
    j.e.som.volume = fade.para ? 65535 : fade.ate
    if (fade.ate !== 0) return
    notandoLivre(j, () => {
      if (fade.para) pararTodoSom(j)
      escoar(j)
      contarFade(j, fade.origem)
      recolher(j.e)
    })
  }

  function passarVideo() {
    const m = midiaDaCena(j.e)
    const temSeguinte = v => m.esperas.some(o => o.faz === 'tocarVideo' && o.fila === v.fila)
    for (const v of video.avancar(j, m, temSeguinte)) if (!m.reservas[v.fila]) delete j.e.fases[v.fila]
  }

  // ---------- quem joga ----------

  /** A tecla pode parar numa pergunta; aí nada dela valeu, e responder() a refaz. */
  function comRespostas(codigo, respostas) {
    const antes = copia(j.e)
    j.respostas = [...respostas]
    try { notandoLivre(j, () => tecla(j, codigo)) } catch (motivo) {
      if (!(motivo instanceof Pergunta)) throw motivo
      j.e = antes
      j.e.pergunta = { codigo, respostas, texto: motivo.texto }
      j.fundo = 0
    } finally { j.respostas = null }
    if (j.e.pedidos.some(p => p.saida)) j.antesDaTecla = antes
  }

  function responder(valor) {
    const { pergunta, pedidos } = j.e
    if (pergunta) {
      j.e.pergunta = null
      return comRespostas(pergunta.codigo, [...pergunta.respostas, valor])
    }
    const p = pedidos[0]
    if (!p || p.tipo === 'fim') return
    pedidos.shift()
    if (!p.saida) return
    if (p.tipo === 'mensagem') pedidos.push(...(valor === 'sim' ? [{ tipo: 'salvar', saida: true }] : []), { tipo: 'fim' })
    else if (!valor) j.e = j.antesDaTecla // desistiu de salvar: também desiste de sair
  }

  return {
    iniciar, avancar, responder,
    ponteiro: p => (pedidoAberto(j.e) ? { aceito: false, ator: null, rotina: null } : ponteiro(j, p)),
    tecla(codigo) { if (!pedidoAberto(j.e)) comRespostas(codigo, []) },
    mover: p => cursorEm(j, p),
    toca: ({ x, y }) => video.atorEm(j, midiaDaCena(j.e), j.e.cena, x, y),
    quadro() {
      const m = midiaDaCena(j.e)
      return { cena: j.e.cena, fundo: j.e.cena, camadas: video.camadas(j, m), cursor: m.cursor, cursorVisivel: m.cursorVisivel }
    },
    /** O mesmo quadro, vídeo a vídeo; `emDobro` mostra sem o conserto. Só para o teste. */
    aVista: (emDobro = j.emDobro) => video.aVista({ ...j, emDobro }, midiaDaCena(j.e)),
    vozes: () => som.vozes(j),
    cenas: () => ({ atual: j.e.cena, preparar: Object.keys(j.e.variaveis.cenas).filter(n => n !== j.e.cena) }),
    pedido: () => pedidoAberto(j.e),
    livre: () => livre(j),
    fim: () => acabou(j.e),
    tempoMs: () => msDoQuadro(j.e.quadros),
    salvar() {
      const e = copia(j.e.pedidos.some(p => p.saida) && j.antesDaTecla ? j.antesDaTecla : j.e)
      return { ...e, pedidos: e.pedidos.filter(p => p.tipo !== 'salvar'), pergunta: null }
    },
    restaurar(json) {
      const e = typeof json === 'string' ? JSON.parse(json) : copia(json)
      if (e?.versao !== VERSAO) throw new Error(`save da versão ${e?.versao}, o motor é ${VERSAO}`)
      Object.assign(j, { e, agora: amostrasDe(msDoQuadro(e.quadros)), antesDaTecla: null, troca: null })
      som.unir(j) // save de antes da regra pode trazer dois canais do mesmo som
    },
    /** O estado por dentro, para teste e diagnóstico. */
    estado: () => j.e,
  }
}
