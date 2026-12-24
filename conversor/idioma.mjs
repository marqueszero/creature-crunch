// Outra língua para o mesmo jogo: lê o disco dessa edição e grava só o que muda em relação ao daqui.
//
//   node conversor/idioma.mjs [--disco <ADVENTURE[CRUNCH] da outra edição>] [--lingua en] [--so dados | --confere]
//
// --confere não grava: diz se cada clipe do pacote é o do disco, pela soma que todo FLAC guarda do som original.
// Imagens, máscaras e regras são sempre as do disco daqui, que é o mais novo e já traz consertos dos autores.
// Saem `idiomas/<lingua>.json` e os clipes diferentes, em `som/<lingua>/` ao lado dos daqui (contrato em docs/pt/DESENHO.md).
import { pastaDaAventura, DISCO, DISCO_EN, PACOTE } from './pastas.mjs'
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { tmpdir } from 'node:os'
import { dirname, join, resolve } from 'node:path'
import { parseArgs } from 'node:util'
import { lerCena, sonsDe } from './midia/disco.mjs'
import { criarFila, flac, gravar } from './midia/saida.mjs'
import * as leitor from './roteiro/leitor.mjs'

const { values: op } = parseArgs({ options: {
  disco: { type: 'string', default: pastaDaAventura(DISCO_EN) }, lingua: { type: 'string', default: 'en' },
  daqui: { type: 'string', default: pastaDaAventura(DISCO) },
  pacote: { type: 'string', default: PACOTE },
  so: { type: 'string' }, confere: { type: 'boolean' }, processos: { type: 'string', default: '3' },
} })
if (!op.disco || !/^[a-z]{2}$/.test(op.lingua) || (op.so && op.so !== 'dados')) throw new Error('uso: node conversor/idioma.mjs --disco <pasta> [--lingua en] [--so dados]')
const maiusculas = s => s.normalize('NFC').toUpperCase(), json = v => JSON.stringify(v)
const ler = (disco, ...partes) => readFileSync(join(disco, ...partes))
const impressao = ({ taxa, pcm }) => `${taxa}:` + createHash('sha1').update(pcm).digest('hex')

/** Posição no outro disco de cada clipe daqui, pelo nome que os autores deram: a ordem da lista muda entre edições. */
function ordemPorNome(daqui, deles, onde) {
  const a = daqui.map(maiusculas), b = deles.map(maiusculas)
  if (json([...a].sort()) !== json([...b].sort())) throw new Error(`${onde}: os nomes dos sons não são os mesmos`)
  if (json(a) === json(b)) return a.map((_, i) => i)
  if (new Set(a).size !== a.length) throw new Error(`${onde}: nome repetido e fora de ordem`)
  return a.map(n => b.indexOf(n))
}

const conta = { clipes: 0, iguais: 0, diferentes: 0, foraDeOrdem: [], rotinas: [] }, gravarSons = []
/** Clipes de um arquivo na outra língua, na ordem daqui; null se nenhum muda. */
function sonsNaOutra(raiz, clipes, pcms, dados, ordem, onde) {
  const deles = []
  sonsDe(dados, 'x', {}, deles, new Set())
  if (deles.length !== clipes.length || ordem.length < clipes.length) throw new Error(`${onde}: ${clipes.length} clipes aqui, ${deles.length} lá, ${ordem.length} nomes`)
  if (ordem.some((n, i) => n !== i)) conta.foraDeOrdem.push(onde)
  let muda = false
  const saida = clipes.map((c, i) => {
    const d = deles[ordem[i]], aqui = pcms.find(p => p.arquivo === c.arquivo)
    conta.clipes++
    if (impressao(d) === impressao(aqui)) { conta.iguais++; return c }
    conta.diferentes++; muda = true
    const arquivo = c.arquivo.replace(/^som\//, `som/${op.lingua}/`)
    gravarSons.push([join(op.pacote, raiz, arquivo), d])
    return { arquivo, taxa: d.taxa, amostras: d.pcm.length / 2 }
  })
  return muda ? saida : null
}

// O roteiro de lá, pelo mesmo conversor.
const temp = mkdtempSync(join(tmpdir(), 'crunch-idioma-'))
execFileSync(process.execPath, [join(import.meta.dirname, 'roteiro.mjs'), '--disco', op.disco, '--pacote', temp], { stdio: ['ignore', 'ignore', 'inherit'] })
const la = JSON.parse(readFileSync(join(temp, 'roteiro.json'), 'utf8')), aqui = JSON.parse(readFileSync(join(op.pacote, 'roteiro.json'), 'utf8'))
rmSync(temp, { recursive: true })
if (json(Object.keys(la.cenas)) !== json(Object.keys(aqui.cenas))) throw new Error('as cenas não são as mesmas')

const saida = { lingua: op.lingua, global: {}, cenas: {}, rotinas: {} }
const nomesGlobais = d => leitor.lerAventura(ler(d, 'CRUNCH.ADVENTURE.AUTHOR'), 'aventura').sons.map(s => s.nome ?? s)
{
  const sons = {}, pcms = []
  sonsDe(ler(op.daqui, 'CRUNCH.AUDIO.AUTHOR'), 'CRUNCH', sons, pcms, new Set())
  const novos = sonsNaOutra('global', sons.CRUNCH, pcms, ler(op.disco, 'CRUNCH.AUDIO.AUTHOR'), ordemPorNome(nomesGlobais(op.daqui), nomesGlobais(op.disco), 'aventura'), 'aventura')
  if (novos) saida.global.CRUNCH = novos
}

// Comandos que tocam som, já com os clipes na ordem daqui: se ainda assim diferem, a rotina de lá é que combina com a fala de lá.
const toca = (rotina, troca) => rotina.comandos.filter(c => /^PlayAudio/.test(c.c) && !c.desligado).map(c => {
  const { AutoUnload, ...args } = structuredClone(c.args)
  return json([c.c, c.para, troca(args)])
})

for (const nome of Object.keys(aqui.cenas)) {
  const pasta = `SCENARIO[${maiusculas(nome)}]`, roteiroDe = d => leitor.lerCena(ler(d, pasta, `${maiusculas(nome)}.SCENARIO.AUTHOR`), nome)
  const { midia, pcms } = lerCena(op.daqui, nome), a = roteiroDe(op.daqui), b = roteiroDe(op.disco)
  const nomes = c => new Map([[maiusculas(c.nome), c.sons], ...c.atores.map(t => [maiusculas(t.nome), t.sons])])
  const nA = nomes(a), nB = nomes(b), ordens = {}
  const arquivos = new Map(readdirSync(join(op.disco, pasta)).map(f => [maiusculas(f), f]))
  for (const [arquivo, clipes] of Object.entries(midia.sons)) {
    const onde = `${nome}/${arquivo}`
    if (!clipes.length) continue
    const deLa = arquivos.get(`${arquivo}.AUDIO.AUTHOR`)
    if (!deLa) throw new Error(`${onde}: não existe no outro disco`)
    // Som sem dono no roteiro é sobra dos autores: ninguém o toca.
    if (!nA.has(arquivo)) { conta.semDono = [...(conta.semDono ?? []), onde]; continue }
    const ordem = ordemPorNome(nA.get(arquivo).map(s => s.nome ?? s), nB.get(arquivo).map(s => s.nome ?? s), onde)
    ordens[arquivo] = ordem
    const novos = sonsNaOutra(`cenas/${midia.pasta}`, clipes, pcms, ler(op.disco, pasta, deLa), ordem, onde)
    if (novos) (saida.cenas[nome] ??= {})[arquivo] = novos
  }

  const traduz = v => {
    if (!v || typeof v !== 'object') return v
    if (v.som?.cena === nome && ordens[v.som.arquivo]) return { som: { ...v.som, clipe: ordens[v.som.arquivo].indexOf(v.som.clipe) } }
    return Array.isArray(v) ? v.map(traduz) : Object.fromEntries(Object.entries(v).map(([k, x]) => [k, traduz(x)]))
  }
  const donos = c => [[null, c.rotinas], ...c.atores.map(t => [t.nome, t.rotinas])]
  const deLa = new Map(donos(la.cenas[nome]))
  for (const [ator, rotinas] of donos(aqui.cenas[nome])) for (const [r, rotina] of Object.entries(rotinas)) {
    const outra = deLa.get(ator)?.[r]
    if (!outra) throw new Error(`${nome}/${ator ?? '-'}/${r}: não existe no outro disco`)
    if (json(toca(rotina, x => x)) === json(toca(outra, traduz))) continue
    conta.rotinas.push(`${nome}/${ator ?? '-'}/${r}`);
    (saida.rotinas[nome] ??= []).push({ ator, nome: r, rotina: traduz(outra) })
  }
}

if (op.confere) {
  const errados = gravarSons.filter(([arquivo, { taxa, pcm }]) => {
    if (!existsSync(arquivo)) return true
    const b = readFileSync(arquivo), amostras = Number(b.readBigUInt64BE(18) & 0xfffffffffn) // STREAMINFO: taxa em 20 bits, total em 36, MD5 em seguida
    return b.toString('latin1', 0, 4) !== 'fLaC' || b.readUIntBE(18, 3) >> 4 !== taxa || amostras !== pcm.length / 2 || !b.subarray(26, 42).equals(createHash('md5').update(pcm).digest())
  })
  const mesmo = readFileSync(join(op.pacote, 'idiomas', `${op.lingua}.json`), 'utf8') === json(saida) + '\n'
  console.log(`${op.lingua}: ${gravarSons.length - errados.length} de ${gravarSons.length} clipes iguais ao disco, lista ${mesmo ? 'igual' : 'DIFERENTE'}`)
  if (errados.length) console.log(errados.slice(0, 8).map(e => e[0]).join('\n'))
  process.exit(errados.length || !mesmo ? 1 : 0)
}

mkdirSync(join(op.pacote, 'idiomas'), { recursive: true })
if (op.so !== 'dados') {
  const { fila, todas } = criarFila(Math.max(1, Number(op.processos)))
  for (const [destino, som] of gravarSons) { if (!existsSync(dirname(destino))) mkdirSync(dirname(destino), { recursive: true }); await fila(() => flac(destino, som)) }
  await Promise.all(todas)
}
gravar(join(op.pacote, 'idiomas', `${op.lingua}.json`), json(saida) + '\n') // por último: quem lê o json acha os sons
console.log(json(conta).replaceAll(',"', ',\n "'))
