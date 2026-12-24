// A gramática dos roteiros de 1996 (*.ADVENTURE.AUTHOR e *.SCENARIO.AUTHOR): uma só para os 57 arquivos.
// Tudo é little-endian; texto = tamanho u8 + windows-1252; lista = quantidade u16 + itens.
// Cada registro começa com o byte de versão 1. O arquivo tem de acabar exatamente no último byte.

const windows1252 = new TextDecoder('windows-1252')
export const TIPOS = { 0: 'nada', 1: 'inteiro', 3: 'texto', 4: 'logico', 5: 'ponto', 13: 'ator', 14: 'video', 15: 'som', 16: 'cena' }
export const DONOS = ['nenhum', 'eu', 'cena', 'aventura', 'sistema', 'controle', 'parametro', 'local', 'ator']

class Leitor {
  constructor(bytes, onde) { this.b = bytes; this.p = 0; this.onde = onde }
  erro(texto) { throw new Error(`${this.onde}: ${texto} em 0x${this.p.toString(16)}`) }
  u8() { return this.b[this.p++] }
  u16() { const v = this.b.readUInt16LE(this.p); this.p += 2; return v }
  u32() { const v = this.b.readUInt32LE(this.p); this.p += 4; return v }
  i32() { return this.u32() | 0 }
  texto() { const n = this.u8(); const s = windows1252.decode(this.b.subarray(this.p, this.p + n)); this.p += n; return s }
  versao() { const v = this.u8(); if (v !== 1) { this.p--; this.erro(`versão ${v}`) } }
  igual(valor, oque) { const v = this.u32(); if (v !== valor) this.erro(`${oque} = ${v}, esperava ${valor}`) }
  lista(item) { return Array.from({ length: this.u16() }, () => item(this)) }
}

// Aponta para uma variável, rotina, vídeo, som, ator ou cena. `indice` é a posição na lista do dono,
// guardada pelo editor; só vale para desempatar nomes repetidos.
function referencia(l) {
  l.versao()
  const r = { dono: DONOS[l.u32()], membro: l.u32(), tipo: l.u32(), de: l.texto(), nome: l.texto() }
  l.u32()
  r.indice = l.i32()
  if (!r.dono || r.membro > 5) l.erro(`referência ${JSON.stringify(r)}`)
  return r
}

function valor(l) {
  const tipo = TIPOS[l.u32()], marca = l.u32()
  switch (tipo) {
    case 'nada': return { tipo, marca }
    case 'inteiro': return { tipo, marca, valor: l.i32() }
    case 'logico': return { tipo, marca, valor: l.u32() !== 0 }
    case 'texto': return { tipo, marca, valor: l.texto() }
    case 'ponto': return { tipo, marca, valor: [l.i32(), l.i32()] }
    case undefined: return l.erro('tipo de valor desconhecido')
    default: return { tipo, marca, ref: referencia(l) }
  }
}

function registro(l) {
  l.versao()
  const nome = l.texto()
  l.texto(); l.u8()
  return { nome, ...valor(l) }
}

function argumento(l) {
  l.versao()
  const nome = l.texto()
  l.texto(); l.u8()
  const forma = l.u32()
  if (forma === 1) return { nome, literal: registro(l) }
  if (forma === 2) return { nome, ref: referencia(l) }
  l.erro(`argumento de forma ${forma}`)
}

function comando(l) {
  l.versao()
  l.igual(0, 'início de comando')
  l.u32() // recuo no editor
  const destino = referencia(l), alvo = referencia(l), args = l.lista(argumento), nota = l.texto(), ligado = l.u32()
  if (ligado > 1) l.erro(`comando ligado = ${ligado}`)
  return { destino, alvo, args, nota, ligado: ligado === 1 }
}

function rotina(l) {
  l.versao()
  const nome = l.texto()
  l.texto(); l.u8()
  const r = { nome, parametros: l.lista(registro), locais: l.lista(registro), devolve: registro(l), comandos: l.lista(comando) }
  for (let i = 0; i < 3; i++) l.igual(0, 'fim de rotina')
  return r
}

function nomeado(l) { l.versao(); const nome = l.texto(); l.texto(); return nome }
const colecoes = l => ({ rotinas: l.lista(rotina), sons: l.lista(nomeado), videos: l.lista(nomeado) })

function ator(l) {
  l.versao()
  const nome = l.texto()
  l.texto(); l.u8()
  const a = { nome, z: l.i32(), variaveis: l.lista(registro), ...colecoes(l) }
  l.u16()
  a.retangulo = [l.i32(), l.i32(), l.i32(), l.i32()]
  l.u32() // ponteiro da memória de quem gravou
  return a
}

/** Paleta e tabelas de mistura para telas de 256 cores: o jogo novo não usa, só confere a conta. */
function paleta(l) {
  l.u32() // ponteiro
  l.versao()
  if (![0, 0x01000000].includes(l.u32())) l.erro('paleta') // só Bathroom traz o segundo
  l.igual(236, 'cores da paleta')
  l.p += 256 * 3 // as 20 últimas cores são do Windows: memória sem uso
  const resto = l.b.length - l.p - 4
  if (resto < 0 || resto % 256) l.erro(`tabelas de cor com ${resto} bytes`)
  l.p += resto
  if (l.u32() > 1) l.erro('fim do arquivo')
}

export function lerCena(bytes, onde) {
  const l = new Leitor(bytes, onde)
  l.versao()
  const nome = l.texto()
  l.texto(); l.u8()
  const cena = { nome, fundo: l.texto(), variaveis: l.lista(registro), atores: l.lista(ator), ...colecoes(l) }
  paleta(l)
  return cena
}

export function lerAventura(bytes, onde) {
  const l = new Leitor(bytes, onde)
  l.versao()
  const nome = l.texto()
  l.p += 20
  const inicial = l.texto()
  l.p += 8
  const a = { nome, inicial, cenas: l.lista(x => x.texto()), variaveis: l.lista(registro), ...colecoes(l) }
  if (l.p !== bytes.length) l.erro(`sobram ${bytes.length - l.p} bytes`)
  return a
}

const VAZIO = 0x7fffffff
/**
 * O segundo retângulo de cada quadro de um VIDEO.AUTHOR. Quando difere do primeiro (que é o contorno
 * dos desenhos), os autores marcaram à mão a área de clique. Devolve, por seção, os trechos marcados:
 * [quadroInicial, quadros, [esquerda, topo, direita, base] | null].
 */
export function lerToques(b) {
  if (b.length <= 5) return []
  const total = b.readUInt32LE(0), inicios = [b.readUInt32LE(5)]
  for (let i = 1; i < total; i++) inicios.push(b.readUInt32LE(5 + i * 4))
  return inicios.map(inicio => {
    const quadros = b.readUInt32LE(inicio + 14), um = inicio + 18, dois = um + quadros * 20 + 4, trechos = []
    for (let q = 0; q < quadros; q++) {
      const a = um + q * 20, c = dois + q * 20
      if (b.compare(b, c, c + 16, a, a + 16) === 0) continue
      const r = [0, 4, 8, 12].map(k => b.readInt32LE(c + k)), area = r[0] === VAZIO ? null : r
      const u = trechos.at(-1)
      if (u && u[0] + u[1] === q && JSON.stringify(u[2]) === JSON.stringify(area)) u[1]++
      else trechos.push([q, 1, area])
    }
    return trechos
  })
}
