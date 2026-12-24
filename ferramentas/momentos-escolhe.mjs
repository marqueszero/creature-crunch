// Das milhares de receitas que momentos-acha.mjs achou, escolhe o menor grupo que mostra tudo: primeiro uma para cada alvo que
// responde ao clique, depois as que trazem trecho de vídeo que ainda não apareceu. Escreve em capitulos.json, com nomes provisórios em
// inglês (os do disco) para os momentos novos; os que já têm nome ficam com ele.
//   node ferramentas/momentos-escolhe.mjs achados.json [mais.json …]
import { readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { abrirPacote, json } from '../teste/pacote.mjs'
import { chaveDe, chamou, cliquesDoRoteiro, comDesenho, anda, atender, pontosDaPartida, quieto, refazer, secoesDoRoteiro } from './momentos-acha.mjs'

const ARQUIVO = join(import.meta.dirname, 'capitulos.json'), escrito = json(ARQUIVO), pacote = abrirPacote(), { midia } = pacote, pontos = pontosDaPartida(pacote)
const receitas = process.argv.slice(2).flatMap(f => { const d = JSON.parse(readFileSync(f, 'utf8')); return d.receitas ?? Object.entries(d).filter(([, r]) => r.h.length).map(([k, r]) => ({ i: r.i, h: r.h, v: k.startsWith('quem:') ? [] : [[k + '@0', r.q - r.h.at(-1)[0]]] })) })
const eTrecho = k => /@\d+$/.test(k), falhou = []

/** Refaz a receita e mede, quadro a quadro, o que aparece depois do último clique (ou da espera): { v: Map(trecho → quadro), melhor, … }. */
function medir(r) {
  const base = r.h.length ? r.h.at(-1)[0] : pontos[r.i].quadro, comeco = Math.max(pontos[r.i].quadro, r.h.at(-2)?.[0] ?? 0, base - 12), j = refazer(pacote, pontos, r, comeco)
  const cena = j.quadro().cena, v = new Map(), antes = new Set(), cenas = new Set([cena]), quadros = [], sons = new Set(), mudos = new Set(j.vozes().map(v => v.id))
  const trecho = x => `${chaveDe(x.video)}@${midia.cenas[x.video.cena].videos[x.video.arquivo][x.video.secao].bandeiras.filter(([q, b]) => b && q && q < x.quadro).length}`
  const limite = r.espera ? Math.max(...r.v.filter(([k]) => eTrecho(k)).map(([, q]) => q), 0) + 60 : 1500
  for (let n = 0; n < limite && !j.fim(); n++) {
    const q = j.estado().quadros, ultimo = r.h.at(-1), e = j.estado()
    for (const x of e.midias[e.cena].videos) if (!x.pausado && comDesenho(midia, x.video)) { const k = trecho(x); if (q <= base) antes.add(k); else if (!v.has(k)) v.set(k, q) }
    if (ultimo && q === ultimo[0]) { j.ponteiro({ x: ultimo[1], y: ultimo[2], botao: ultimo[3] === 'd' ? 'direito' : 'esquerdo' }); atender(j) }
    cenas.add(j.quadro().cena); for (const s of j.vozes()) if (q > base && !mudos.has(s.id)) sons.add(`${s.cena ?? ''}/${s.arquivo}`)
    quadros.push([q, j.quadro().cena, e.midias[e.cena].videos.filter(x => !x.pausado && comDesenho(midia, x.video)).map(x => [trecho(x), caixas(x)])])
    if (!r.espera && (q > base + 30 && quieto(j) || q > base + 520 && j.livre())) break
    anda(j)
  }
  return { r, cena, v, antes, cenas: [...cenas], sons, quadros, base, comeco }
}
/** Os retângulos [x, y, x2, y2] do que o vídeo mostra agora, dentro do palco. */
function caixas({ video, quadro }) {
  return midia.cenas[video.cena].videos[video.arquivo][video.secao].faixas.flatMap(f => {
    let q = quadro
    for (const [d, dura] of f) if ((q -= dura) < 0) {
      if (d < 0) return []
      const [, , , w, h, x, y] = midia.cenas[video.cena].desenhos[d], c = [Math.max(0, x), Math.max(0, y), Math.min(640, x + w), Math.min(480, y + h)]
      return c[2] > c[0] && c[3] > c[1] ? [c] : []
    }
    return []
  })
}
/** O pedaço do palco que a imagem mostra: em volta do que acontece, em 4:3, com folga. */
function recortar(lista) {
  const x = Math.min(...lista.map(c => c[0])), y = Math.min(...lista.map(c => c[1])), x2 = Math.max(...lista.map(c => c[2])), y2 = Math.max(...lista.map(c => c[3]))
  const w = Math.min(640, Math.max(250, (x2 - x) * 1.35, (y2 - y) * 1.35 * 4 / 3)); if (w > 560) return null
  const h = w * .75, dentro = (v, max) => Math.round(Math.max(0, Math.min(max, v)))
  return [dentro((x + x2 - w) / 2, 640 - w), dentro((y + y2 - h) / 2, 480 - h), Math.round(w), Math.round(h)]
}

const vistos = new Set(), ouvidos = new Set(), quem = new Set(), escolhidos = []
/** O momento de uma medida, mostrando sobretudo `alvos` (os trechos que ele traz). */
function escolher(m, alvos, nome, soFala) {
  const ha = m.quadros.filter(([, , vs]) => vs.some(([k]) => alvos.has(k)))
  const primeiro = ha[0]?.[0] ?? m.base + 24, clica = primeiro - m.base <= 40 && m.r.h.length > 0
  const de = clica ? m.comeco : Math.max(m.comeco, primeiro - 26)
  // A foto: onde o que é deste momento ocupa mais a tela; entre iguais, o meio.
  const daSala = ha.filter(([, cena]) => cena === m.cena || /Closeup|Lab Game/.test(cena)), peso = (daSala.length ? daSala : ha).map(([q, , vs]) => [q, vs.reduce((a, [k, cs]) => a + (alvos.has(k) ? cs.reduce((s, c) => s + (c[2] - c[0]) * (c[3] - c[1]), 0) : 0), 0)]).filter(([q]) => q >= de && q < primeiro + 200), topo = Math.max(...peso.map(([, p]) => p)), bons = peso.filter(([, p]) => p >= topo * .93)
  const quadroDaFoto = bons[bons.length >> 1]?.[0] ?? primeiro + 10, foto = quadroDaFoto - de, cenaNoComeco = m.quadros.find(([q]) => q >= de)[1]
  const quadroDoPonto = pontos[m.r.i].quadro, naFoto = m.quadros.find(([q]) => q === quadroDaFoto)?.[1] ?? m.cena
  const sala = /Closeup|Lab Game|Inventory/.test(naFoto) ? /Inventory/.test(m.cena) ? pontos[m.r.i].cena : m.cena : naFoto
  const cap = escrito.capitulos.findLast(c => c.cena === sala && (c.cena !== 'Foyer' || c.quadro <= quadroDoPonto)) ?? escrito.capitulos.findLast(c => c.quadro <= quadroDoPonto)
  // O recorte segue o alvo clicado, se é ele que se mexe; numa resposta falada, o lugar do clique.
  const la = m.quadros.find(([q]) => q === quadroDaFoto)?.[2] ?? [], [, x, y] = m.r.h.at(-1) ?? [], arquivo = nome.split('/')[1].toUpperCase() + '#'
  const doAlvo = la.filter(([k]) => alvos.has(k) && k.split('/')[1].startsWith(arquivo)).flatMap(([, c]) => c), todas = la.filter(([k]) => alvos.has(k)).flatMap(([, c]) => c)
  const corte = /Closeup|Lab Game/.test(m.quadros.find(([q]) => q === quadroDaFoto)?.[1]) ? null : recortar(soFala && x !== undefined ? [[x, y, x, y]] : doAlvo.length ? doAlvo : todas.length ? todas : [[0, 0, 640, 480]])
  for (const k of m.v.keys()) vistos.add(k)
  for (const k of m.sons) ouvidos.add(k)
  escolhidos.push({ em: cap.id, cena: cenaNoComeco, nome, traz: soFala ? [`fala:${nome}`] : [...alvos], ...!clica && { de }, foto, ...corte && { corte }, r: { i: m.r.i, ...m.r.s !== undefined && { s: m.r.s }, h: m.r.h } })
}

// 1. Cada alvo que responde ao clique: a receita mais curta que mostra algo que não estava na tela.
const porQuem = Map.groupBy(receitas.filter(r => !r.espera && r.h.length), r => r.h.at(-1)[4]), quietos = []
for (const alvo of cliquesDoRoteiro(pacote.roteiro)) {
  const lista = porQuem.get(alvo); if (!lista) { falhou.push(alvo); continue }
  if (alvo === 'Inventory/Return/Clicked') { quem.add(alvo); quietos.push(alvo); continue } // só fecha o inventário
  let melhor = null
  for (const r of lista.sort((a, b) => a.h.length - b.h.length || b.v.length - a.v.length).slice(0, 6)) {
    let m; try { m = medir(r) } catch { continue }
    const traz = new Set([...m.v.keys()].filter(k => !vistos.has(k) && !m.antes.has(k)))
    const falas = [...m.sons].filter(k => !ouvidos.has(k)).length, nota = Math.min(traz.size, 4) * 3 + Math.min(falas, 2) - r.h.length * 2 + (m.cenas.length === 1 ? 1 : 0)
    if (!melhor || nota > melhor.nota) melhor = { m, traz, falas, nota }
  }
  if (!melhor) { falhou.push(alvo); continue }
  quem.add(alvo)
  // Nenhuma imagem nova: só entra se disser algo que ninguém disse, e a foto é de quem fala.
  if (!melhor.traz.size) {
    if (!melhor.falas || alvo.endsWith('RightClicked')) { quietos.push(alvo); continue }
    const aqui = new Set([...melhor.m.v.keys()].filter(k => !melhor.m.antes.has(k)))
    escolher(melhor.m, aqui.size ? aqui : new Set(melhor.m.v.keys()), alvo, true); continue
  }
  escolher(melhor.m, melhor.traz, alvo)
}
// 2. O que ainda não apareceu.
const falta = new Set(receitas.flatMap(r => r.v.map(([k]) => k)).filter(k => eTrecho(k) && !vistos.has(k)))
for (;;) {
  for (const k of falta) if (vistos.has(k)) falta.delete(k)
  const r = receitas.map(r => [r, r.v.filter(([k]) => falta.has(k)).length - r.h.length * .3 - (r.espera ? .2 : 0)]).filter(([r]) => r.v.some(([k]) => falta.has(k))).sort((a, b) => b[1] - a[1])[0]?.[0]
  if (!r) break
  let m; try { m = medir(r) } catch (e) { m = null }
  const traz = new Set(m ? [...m.v.keys()].filter(k => falta.has(k)) : [])
  if (!traz.size) { for (const [k] of r.v) if (falta.delete(k)) falhou.push(k); continue }
  escolher(m, traz, r.h.length && !r.espera ? r.h.at(-1)[4] : `${m.cena}/-/Espera`)
}

const todosOsSons = new Set(receitas.flatMap(r => r.v.map(([k]) => k)).filter(k => k.startsWith('som:')).map(k => k.slice(4)))
// 3. Nomes: os de antes ficam, reconhecidos pelo que o momento traz.
const slug = t => t.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''), ids = new Set()
const antes = new Map(escrito.momentos.filter(m => m.traz).map(m => [m.traz[0], m]))
const novos = escolhidos.map(e => {
  const ator = e.nome.split('/')[1], velho = antes.get(e.traz[0])?.pt ? antes.get(e.traz[0]) : null
  let id = velho?.id ?? `${e.em}-${slug(ator === '-' ? e.traz[0].split('/')[1] : ator)}`; for (let n = 2, raiz = id; ids.has(id); n++) id = `${raiz}-${n}`
  ids.add(id)
  return { id, em: e.em, pt: velho?.pt ?? '', en: velho?.en ?? '', ...velho?.ordem !== undefined && { ordem: velho.ordem }, foto: velho?.fotoFixa ?? e.foto, ...velho?.fotoFixa && { fotoFixa: velho.fotoFixa }, ...e.de && { de: e.de }, ...(velho?.corteFixo ?? e.corte) && { corte: velho?.corteFixo ?? e.corte }, ...velho?.corteFixo && { corteFixo: velho.corteFixo }, quem: e.nome, traz: e.traz, r: e.r }
})
const maoCheia = escrito.momentos.filter(m => m.r.q !== undefined) // os da abertura e do final, escritos à mão
// Os de maior graça vêm primeiro e as portas por último (`ordem`, escrita junto do nome); o resto, na ordem do disco.
const linhas = l => l.map(x => JSON.stringify(x)).join(',\n')
writeFileSync(ARQUIVO, `{\n"capitulos": [\n${linhas(escrito.capitulos)}\n],\n"momentos": [\n${linhas([...maoCheia, ...novos.sort((a, b) => (a.ordem ?? 0) - (b.ordem ?? 0))])}\n]\n}\n`)
const secoes = [...secoesDoRoteiro(pacote)], andam = new Set([...vistos].map(k => k.split('@')[0]))
console.log(`${novos.length} momentos (${escolhidos.filter(e => e.traz.length).length}); alvos que respondem ${quem.size}/${cliquesDoRoteiro(pacote.roteiro).length}, ${quietos.length} não trazem imagem própria; seções que acontecem ${secoes.filter(k => andam.has(k)).length}`)
console.log(`sons: ${[...todosOsSons].filter(k => ouvidos.has(k)).length} de ${todosOsSons.size} achados`)
console.log('por capítulo:', JSON.stringify(Object.fromEntries([...Map.groupBy(novos, n => n.em)].map(([k, v]) => [k, v.length]))))
console.log('sem imagem própria:', quietos.join(' | ')); console.log('não alcançados:', falhou.join(' | '))
