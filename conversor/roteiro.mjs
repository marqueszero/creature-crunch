// Convert the 1996 disc scripts to pacote/roteiro.json. See docs/DESIGN.md for the format.
//
//   node conversor/roteiro.mjs [--disco <ADVENTURE[CRUNCH]>] [--pacote <directory>]
//
// Resolve every reference to a literal or a scope and name. Expand self references
// and discard editor indices.
import { pastaDaAventura, DISCO, PACOTE } from './pastas.mjs'
import { existsSync, mkdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { parseArgs } from 'node:util'
import { lerAventura, lerCena, lerToques } from './roteiro/leitor.mjs'

const { values: op } = parseArgs({ options: {
  disco: { type: 'string', default: pastaDaAventura(DISCO) },
  pacote: { type: 'string', default: PACOTE },
} })

// System constants used by the scripts (INTERRUN.DLL).
const SISTEMA = {
  HollowPointer: 0, Pointer: 1, North: 2, NorthEast: 3, East: 4, SouthEast: 5, South: 6, SouthWest: 7, West: 8, NorthWest: 9,
  AudioFade: 1, VideoFade: 2, DoClick: 0, DontClick: 1, DontCareClick: 2, MessageBoxYes: 6, MessageBoxNo: 7,
  IconExclamation: 48, IconInformation: 64, IconQuestion: 32, IconStop: 16, DefaultButton1: 0, DefaultButton2: 256, DefaultButton3: 512,
  EscKey: 27, SpaceKey: 32, ReturnKey: 13, EnterKey: 13, SaveKey: 19,
}
const MEMBRO = { nada: 0, rotina: 1, variavel: 2, video: 3, som: 4, cena: 5 }
const maiusculas = s => s.normalize('NFC').toUpperCase()

const ler = (...partes) => readFileSync(join(op.disco, ...partes))
const pasta = cena => `SCENARIO[${maiusculas(cena)}]`
const clipesNoArquivo = (...partes) => {
  const caminho = join(op.disco, ...partes)
  if (!existsSync(caminho)) return 0
  const b = readFileSync(caminho)
  return b.length ? b.readUInt32LE(0) : 0
}

const aventura = lerAventura(ler('CRUNCH.ADVENTURE.AUTHOR'), 'aventura')
const avisos = []
const conta = { rotinas: 0, comandos: 0, desligados: 0 }

/** Everything a routine can see. The scene (`cena`) is null for adventure-level routines. */
function escopo(cena, ator, onde) {
  const falha = texto => { throw new Error(`${onde.join('/')}: ${texto}`) }
  const acharAtor = nome => cena?.atores.find(a => a.nome === nome) ?? falha(`ator «${nome}» não existe`)

  /** Find a video or sound in its parent's list. Use the editor index only to break ties between duplicate names. */
  function posicao(lista, ref) {
    const iguais = lista.flatMap((n, i) => n === ref.nome ? [i] : [])
    if (iguais.length === 1) return iguais[0]
    if (!iguais.length) { avisos.push(`${onde.join('/')}: «${ref.nome}» não existe mais no disco`); return -1 }
    return iguais.includes(ref.indice) ? ref.indice : falha(`«${ref.nome}» aparece ${iguais.length} vezes`)
  }

  function dono(ref) {
    if (ref.dono === 'eu') return ator ? { ator } : cena ? { cena } : { aventura }
    if (ref.dono === 'cena') return cena ? { cena } : falha('rotina da aventura cita «cena»')
    if (ref.dono === 'ator') return { ator: acharAtor(ref.de) }
    if (ref.dono === 'aventura') return { aventura }
    falha(`dono «${ref.dono}» fora de lugar`)
  }

  function video(ref) {
    if (ref.dono === 'nenhum') return { video: null }
    const d = dono(ref), quem = d.ator ?? falha(`vídeo «${ref.nome}» fora de um ator`)
    const secao = posicao(quem.videos, ref)
    return { video: secao < 0 ? null : { cena: cena.nome, ator: quem.nome, arquivo: maiusculas(quem.nome), secao } }
  }

  function som(ref) {
    if (ref.dono === 'nenhum') return { som: null }
    const d = dono(ref), quem = d.ator ?? d.cena ?? aventura
    const clipe = posicao(quem.sons, ref), arquivo = maiusculas(quem.nome)
    if (clipe < 0) return { som: null }
    const caminho = quem === aventura ? [`${arquivo}.AUDIO.AUTHOR`] : [pasta(cena.nome), `${arquivo}.AUDIO.AUTHOR`]
    if (clipesNoArquivo(...caminho) <= clipe) falha(`som «${ref.nome}» sem clipe em ${caminho.join('/')}`)
    return { som: { cena: quem === aventura ? null : cena.nome, arquivo, clipe } }
  }

  /** Convert a script value to its JSON representation. */
  function literal(v) {
    switch (v.tipo) {
      case 'ator': {
        // Declarations treat the actor as a scene member. Commands use it as the scope.
        const nome = v.ref.dono === 'cena' ? v.ref.nome : v.ref.dono === 'ator' ? v.ref.de : ''
        return { ator: nome ? acharAtor(nome).nome : null }
      }
      case 'cena': {
        const nome = v.ref.nome
        if (nome && !aventura.cenas.includes(nome)) falha(`cena «${nome}» não existe`)
        return { cena: nome || null }
      }
      case 'video': return video(v.ref)
      case 'som': return som(v.ref)
      case 'ponto': return { ponto: v.valor }
      case 'nada': return null
      default: return v.valor
    }
  }

  /** Variable reference with scope and name { de, nome }. Add `ator` for an actor's variable. */
  function variavel(ref, rotina) {
    if (ref.membro !== MEMBRO.variavel) falha(`«${ref.nome}» não é variável`)
    if (ref.dono === 'local' || ref.dono === 'parametro') {
      const lista = ref.dono === 'local' ? rotina.locais : rotina.parametros
      if (!lista.some(v => v.nome === ref.nome)) falha(`${ref.dono} «${ref.nome}» não existe`)
      return { de: 'rotina', nome: ref.nome }
    }
    const d = dono(ref), quem = d.ator ?? d.cena ?? aventura
    if (!quem.variaveis.some(v => v.nome === ref.nome)) falha(`variável «${ref.nome}» não existe em ${quem.nome}`)
    return d.ator ? { de: 'ator', ator: quem.nome, nome: ref.nome } : { de: d.cena ? 'cena' : 'aventura', nome: ref.nome }
  }

  function operando(arg, rotina) {
    if (arg.literal) return literal(arg.literal)
    if (arg.ref.dono === 'sistema') return SISTEMA[arg.ref.nome] ?? falha(`constante «${arg.ref.nome}» desconhecida`)
    return variavel(arg.ref, rotina)
  }

  function comando(c, rotina) {
    const { alvo } = c
    const saida = {}
    if (alvo.dono === 'sistema' || alvo.dono === 'controle') saida.c = alvo.nome
    else {
      const d = dono(alvo), quem = d.ator ?? d.cena ?? aventura
      if (!quem.rotinas.some(r => r.nome === alvo.nome)) falha(`rotina «${alvo.nome}» não existe em ${quem.nome}`)
      saida.chama = alvo.nome
      if (d.ator) saida.ator = quem.nome
      else saida.de = d.cena ? 'cena' : 'aventura'
    }
    if (c.destino.dono !== 'nenhum') saida.para = variavel(c.destino, rotina)
    if (c.args.length) saida.args = Object.fromEntries(c.args.map(a => [a.nome, operando(a, rotina)]))
    if (!c.ligado) { saida.desligado = true; conta.desligados++ }
    return saida
  }

  const declara = v => ({ nome: v.nome, tipo: v.tipo, valor: literal(v) })
  return {
    variaveis: lista => lista.map(v => v.marca && cena && !ator ? { ...declara(v), guarda: true } : declara(v)),
    rotinas: lista => Object.fromEntries(lista.map(r => {
      const daqui = [...onde]
      onde.push(r.nome)
      conta.rotinas++
      const saida = {
        parametros: r.parametros.map(({ nome, tipo }) => ({ nome, tipo })), // the caller's value takes precedence
        locais: r.locais.map(declara),
        comandos: r.comandos.map((c, i) => {
          onde[daqui.length + 1] = `comando ${i}`
          conta.comandos++
          return comando(c, r)
        }),
      }
      onde.length = daqui.length
      return [r.nome, saida]
    })),
  }
}

function converteCena(nome) {
  const cena = lerCena(ler(pasta(nome), `${maiusculas(nome)}.SCENARIO.AUTHOR`), nome)
  if (cena.nome !== nome) throw new Error(`${nome}: o arquivo diz «${cena.nome}»`)
  if (cena.videos.length) throw new Error(`${nome}: a cena tem vídeo próprio`)
  const e = escopo(cena, null, [nome]), toques = {}
  const atores = cena.atores.map(a => {
    const dentro = escopo(cena, a, [nome, a.nome])
    const caminho = join(op.disco, pasta(nome), `${maiusculas(a.nome)}.VIDEO.RGB.AUTHOR`)
    const marcados = existsSync(caminho) ? lerToques(readFileSync(caminho)) : []
    if (marcados.some(t => t.length)) toques[maiusculas(a.nome)] = Object.fromEntries(marcados.flatMap((t, i) => t.length ? [[i, t]] : []))
    const [l, t, r, b] = a.retangulo
    return {
      nome: a.nome, z: a.z, retangulo: l > r || t > b ? null : a.retangulo,
      variaveis: dentro.variaveis(a.variaveis), rotinas: dentro.rotinas(a.rotinas),
    }
  })
  return { fundo: cena.fundo, variaveis: e.variaveis(cena.variaveis), atores, rotinas: e.rotinas(cena.rotinas), toques }
}

const geral = escopo(null, null, ['aventura'])
const roteiro = {
  nome: aventura.nome, inicial: aventura.inicial,
  aventura: { variaveis: geral.variaveis(aventura.variaveis), rotinas: geral.rotinas(aventura.rotinas) },
  cenas: Object.fromEntries(aventura.cenas.map(nome => [nome, converteCena(nome)])),
}

// Keep JSON compact and readable with one command, variable or segment per line.
const SOLTO = 110
function escreve(v, margem = '') {
  const reto = JSON.stringify(v)
  if (v === null || typeof v !== 'object' || reto.length + margem.length <= SOLTO || 'c' in v || 'chama' in v || 'tipo' in v) return reto
  const m = margem + ' '
  return Array.isArray(v)
    ? `[\n${v.map(x => m + escreve(x, m)).join(',\n')}\n${margem}]`
    : `{\n${Object.entries(v).map(([k, x]) => `${m}${JSON.stringify(k)}: ${escreve(x, m)}`).join(',\n')}\n${margem}}`
}
const texto = escreve(roteiro) + '\n'
if (JSON.stringify(JSON.parse(texto)) !== JSON.stringify(roteiro)) throw new Error('o json escrito não volta igual')
mkdirSync(op.pacote, { recursive: true })
const destino = join(op.pacote, 'roteiro.json')
writeFileSync(destino + '.tmp', texto)
renameSync(destino + '.tmp', destino)
for (const a of avisos) console.error('aviso:', a)
console.log(`roteiro.json: ${aventura.cenas.length} cenas, ${conta.rotinas} rotinas, ${conta.comandos} comandos (${conta.desligados} desligados), ${(texto.length / 1e6).toFixed(1)} MB`)
