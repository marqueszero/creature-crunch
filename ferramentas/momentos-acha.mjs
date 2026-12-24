// Acha como ver tudo o que o jogo tem: parte de cada ponto da partida de 1996, tenta cada alvo com os dois botões,
// segue o que trouxe novidade e por fim joga ao acaso, com semente fixa, atrás do que faltou.
// Uma receita é { i: ponto da partida, s?: sorteio, h: [[quadro, x, y, 'e' | 'd', quem]], v: [[o que apareceu, quadros depois do último clique]] }:
// repetida, dá sempre o mesmo resultado. Quem escolhe e grava os momentos é capitulos.mjs.
//   node ferramentas/momentos-acha.mjs [saida.json] [--juntos 8] [--folego 1]     cerca de um minuto
import { spawn } from 'node:child_process'
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { parseArgs } from 'node:util'
import { criarJogo } from '../motor/jogo.js'
import { emOrdem } from '../motor/video.js'
import { abrirPacote, DADOS, json, PASTA } from '../teste/pacote.mjs'

export const atender = j => { for (let p; (p = j.pedido()) && p.tipo !== 'fim';) j.responder(p.tipo === 'salvar' ? true : p.botoes === 'ok' ? 'ok' : 'sim') }
export const anda = j => { j.avancar(); atender(j) }
export const chamou = (r, cena) => `${r.dono === 'aventura' ? '<adventure>' : cena}/${r.dono === 'ator' ? r.ator : '-'}/${r.rotina}`
export const quieto = j => { const e = j.estado(), m = e.midias[e.cena]; return j.livre() && !m.esperas.length && !m.avisos.length && !e.avisosSom.length }

/** O estado logo antes de cada clique da partida; o ponto -1 é o jogo recém-aberto. */
export function pontosDaPartida(pacote) {
  const { semente, cliques } = json(import.meta.dirname, '../teste/partida-1996.json'), j = criarJogo({ ...pacote, semente }), pontos = []
  j.iniciar(); atender(j)
  for (const c of cliques) {
    while (j.estado().quadros < c.quadro) anda(j)
    pontos.push({ cena: j.quadro().cena, quadro: c.quadro, estado: JSON.stringify(j.salvar()) })
    j.ponteiro({ x: c.x, y: c.y, botao: c.botao }); atender(j)
  }
  return pontos
}
/** Refaz a receita até logo antes do último clique. */
export function refazer(pacote, pontos, r, ate = r.h.at(-1)?.[0] ?? 0) {
  const j = criarJogo(pacote); j.restaurar(pontos[r.i].estado)
  if (r.s !== undefined) j.estado().sorteio = r.s
  for (const [quadro, x, y, b, quem] of r.h) {
    while (j.estado().quadros < Math.min(quadro, ate)) anda(j)
    if (quadro > ate || quadro === ate && r.h.at(-1)[0] === quadro) break
    const cena = j.quadro().cena, fez = chamou(j.ponteiro({ x, y, botao: b === 'd' ? 'direito' : 'esquerdo' }), cena); atender(j)
    if (fez !== quem) throw new Error(`receita velha: ${cena} ${x},${y} chamou ${fez}, devia chamar ${quem}`)
  }
  while (j.estado().quadros < ate) anda(j)
  return j
}
/** As seções de vídeo com desenho que o roteiro cita. */
export function secoesDoRoteiro({ roteiro, midia }) {
  const saida = new Set()
  const ver = o => {
    if (!o || typeof o !== 'object') return
    if (o.video?.arquivo && comDesenho(midia, o.video)) saida.add(chaveDe(o.video))
    for (const v of Object.values(o)) ver(v)
  }
  ver(roteiro); return saida
}
export const chaveDe = v => `${v.cena}/${v.arquivo}#${v.secao}`
export const comDesenho = (midia, v) => !!midia.cenas[v.cena].videos[v.arquivo]?.[v.secao]?.faixas.some(f => f.some(([d]) => d >= 0))
export const cliquesDoRoteiro = roteiro => Object.entries(roteiro.cenas).flatMap(([cena, c]) =>
  [...c.atores.map(a => [a.nome, a.rotinas]), ['-', c.rotinas]].flatMap(([nome, r]) => ['Clicked', 'RightClicked'].filter(q => r[q]).map(q => `${cena}/${nome}/${q}`)))

function procurar(parte, partes, folego) {
  const pacote = abrirPacote(), { midia } = pacote, pontos = pontosDaPartida(pacote), cheias = new Map()
  const desenha = v => { const k = chaveDe(v); if (!cheias.has(k)) cheias.set(k, comDesenho(midia, v)); return cheias.get(k) ? k : null }
  const trecho = v => midia.cenas[v.video.cena].videos[v.video.arquivo][v.video.secao].bandeiras.filter(([q, b]) => b && q && q < v.quadro).length
  const paradas = new Set() // o que está na tela parado, ou andando sem ninguém mexer
  const olhar = (j, ver) => {
    const e = j.estado(); ver('cena:' + e.cena)
    for (const v of e.midias[e.cena].videos) { const k = desenha(v.video); if (k) v.pausado ? paradas.add(k) : ver(`${k}@${trecho(v)}`) }
    if (j.estado().quadros % 4 === 0) for (const v of j.vozes()) ver(`som:${v.cena ?? ''}/${v.arquivo}`)
  }
  /** Quem está em cada ponto, pela mesma regra do motor (atorEm, em video.js), com a ordem das camadas feita uma vez só. */
  function mapa(j) {
    const e = j.estado(), m = e.midias[e.cena], cena = pacote.roteiro.cenas[e.cena], camada = {}
    for (const v of emOrdem(m)) camada[v.video.ator] = v.camada
    const lista = cena.atores.filter(a => a.z >= 0).map((a, i) => ({ a, i, c: camada[a.nome] ?? a.z })).sort((x, y) => y.c - x.c || x.i - y.i).flatMap(({ a }) => {
      const v = m.videos.findLast(v => v.video.ator === a.nome), dentro = ([l, t, r, b]) => (x, y) => x >= l && x <= r && y >= t && y <= b
      if (!v) return a.retangulo ? [[a.nome, dentro(a.retangulo)]] : []
      const { video, quadro } = v, marca = pacote.roteiro.cenas[video.cena].toques[video.arquivo]?.[video.secao]?.find(([de, n]) => quadro >= de && quadro < de + n)
      if (marca) return marca[2] ? [[a.nome, dentro(marca[2])]] : []
      const ds = (midia.cenas[video.cena].videos[video.arquivo]?.[video.secao]?.faixas ?? []).map(f => { let q = quadro; for (const [d, dura] of f) if ((q -= dura) < 0) return d; return -1 }).filter(d => d >= 0)
      return ds.length ? [[a.nome, (x, y) => ds.some(d => pacote.cobre(video.cena, d, x, y))]] : []
    })
    return (x, y) => lista.find(([, tem]) => tem(x, y))?.[0] ?? null
  }
  /** Um ponto clicável por ator. Perguntar o cursor é caro, então cada ator tem poucas chances. */
  function alvos(j, passo = 8, x0 = 4, y0 = 4) {
    const vistos = new Map(), quem = mapa(j)
    for (let y = y0; y < 480; y += passo) for (let x = x0; x < 640; x += passo) {
      const a = quem(x, y), v = vistos.get(a) ?? { vezes: 0, ponto: null }
      if (v.ponto || v.vezes > (a === null ? 0 : 7)) continue
      v.vezes++; if (j.mover({ x, y })) v.ponto = { x, y, ator: a }
      vistos.set(a, v)
    }
    return [...vistos.values()].flatMap(v => v.ponto ?? [])
  }
  const abrir = estado => { const j = criarJogo(pacote); j.restaurar(estado); return j }
  const visto = new Set(), receitas = []
  let acaso = parte * 7919 + 17
  const sorteia = n => { acaso = (Math.imul(acaso, 1103515245) + 12345) & 0x7fffffff; return Math.floor(acaso / 0x80000000 * n) }

  /** Um clique (ou só esperar, com `c` nulo) e o que ele mostra. */
  function tentar(pt, c) {
    const j = abrir(pt.estado), cena = j.quadro().cena, antes = new Set(), quadro = j.estado().quadros
    olhar(j, k => antes.add(k)); for (const k of antes) paradas.add(k)
    let quem = null
    if (c) { const r = j.ponteiro(c); atender(j); if (!r.rotina) return null; quem = chamou(r, cena) }
    const v = new Map(), limite = c ? 1500 : 3000
    for (let q = 0; q < limite && !j.fim(); q++) {
      olhar(j, k => { if (!antes.has(k) && !v.has(k)) v.set(k, q) })
      if (c && (q > 6 && quieto(j) || q > 500 && j.livre())) break
      anda(j)
    }
    const h = c ? [...pt.h, [quadro, c.x, c.y, c.botao === 'direito' ? 'd' : 'e', quem]] : pt.h
    const novas = [...v.keys(), ...quem ? ['quem:' + quem] : []].filter(k => !visto.has(k))
    if (novas.length) { for (const k of novas) visto.add(k); receitas.push({ i: pt.i, ...pt.s !== undefined && { s: pt.s }, h, ...!c && { espera: quadro }, v: [...v] }) }
    return j.fim() ? null : { i: pt.i, s: pt.s, h, estado: JSON.stringify(j.salvar()), novas: novas.length }
  }
  const nomes = [...new Set(pontos.map(p => p.cena))]
  for (const cena of nomes.filter((_, n) => n % partes === parte)) {
    let ronda = pontos.map((p, i) => ({ ...p, i, h: [] })).filter(p => p.cena === cena)
    const todos = [...ronda]
    for (const p of ronda.slice(0, 2)) tentar(p, null) // quem fica parado também vê coisas
    for (let fundo = 0; fundo < 4 && ronda.length; fundo++) {
      const seguintes = []
      for (const pt of ronda) {
        const j = abrir(pt.estado); if (!j.livre()) continue
        for (const p of alvos(j)) for (const botao of ['esquerdo', 'direito']) { const f = tentar(pt, { ...p, botao }); if (f?.novas) seguintes.push(f) }
      }
      ronda = seguintes.slice(0, Math.round(40 * folego)); todos.push(...ronda)
    }
    // O mesmo alvo várias vezes seguidas: muita coisa muda na segunda, na terceira, na sexta.
    const daqui = todos.filter(p => !p.h.length)
    for (const pt of new Set([daqui[0], daqui[daqui.length >> 1], daqui.at(-1)])) {
      const j = abrir(pt.estado); if (!j.livre()) continue
      for (const { ator } of alvos(j)) for (let c = 0, aqui = pt; c < 7 && aqui; c++) {
        const k = abrir(aqui.estado); if (!k.livre() || k.quadro().cena !== cena) break
        const p = alvos(k).find(p => p.ator === ator); if (!p) break
        aqui = tentar(aqui, { ...p, botao: 'esquerdo' }); if (aqui?.novas) todos.push(aqui)
      }
    }
    // Ao acaso, com outros sorteios: o que depende de sorte ou de repetir.
    for (let n = 0; n < 140 * folego; n++) {
      const de = todos[sorteia(Math.min(todos.length, 200))], estado = JSON.parse(de.estado)
      let pt = de
      if (!de.h.length) { estado.sorteio = sorteia(0x7fffffff); pt = { ...de, s: estado.sorteio, estado: JSON.stringify(estado) } }
      for (let c = 0; c < 6 && pt; c++) {
        const j = abrir(pt.estado); if (!j.livre()) break
        const lista = alvos(j, 24, sorteia(24), sorteia(24)); if (!lista.length) break
        pt = tentar(pt, { ...lista[sorteia(lista.length)], botao: sorteia(5) ? 'esquerdo' : 'direito' })
        if (pt?.novas) todos.push(pt)
      }
    }
  }
  // Passeios longos, de sala em sala: o que pede um objeto de outra sala, ou chegar por outra porta.
  for (let n = 0; n < 60 * folego; n++) {
    const i = sorteia(pontos.length)
    let pt = { i, h: [], estado: pontos[i].estado }
    for (let c = 0; c < 24 && pt; c++) {
      const j = abrir(pt.estado); if (!j.livre()) break
      const lista = alvos(j, 24, sorteia(24), sorteia(24)); if (!lista.length) break
      pt = tentar(pt, { ...lista[sorteia(lista.length)], botao: sorteia(5) ? 'esquerdo' : 'direito' })
    }
  }
  return { receitas, paradas: [...paradas] }
}

if (process.argv[1] === import.meta.filename) {
  const { values: op, positionals: [saida = join(DADOS, 'momentos-achados.json')] } = parseArgs({ allowPositionals: true, options: { juntos: { type: 'string', default: '8' }, folego: { type: 'string', default: '1' }, parte: { type: 'string' } } })
  if (op.parte !== undefined) writeFileSync(saida, JSON.stringify(procurar(+op.parte, +op.juntos, +op.folego)))
  else {
    const pasta = mkdtempSync(join(tmpdir(), 'cc-momentos-')), comeco = Date.now()
    const partes = await Promise.all(Array.from({ length: +op.juntos }, (_, n) => new Promise((ok, erro) => {
      const f = join(pasta, `${n}.json`)
      spawn(process.execPath, [import.meta.filename, f, '--parte', String(n), '--juntos', op.juntos, '--folego', op.folego], { stdio: 'inherit' })
        .on('exit', s => s ? erro(new Error(`parte ${n} saiu com ${s}`)) : ok(JSON.parse(readFileSync(f, 'utf8'))))
    })))
    rmSync(pasta, { recursive: true })
    const receitas = partes.flatMap(p => p.receitas), paradas = [...new Set(partes.flatMap(p => p.paradas))]
    writeFileSync(saida, JSON.stringify({ receitas, paradas }))
    const pacote = abrirPacote(), tem = new Set(receitas.flatMap(r => [...r.v.map(([k]) => k), ...r.h.map(h => 'quem:' + h[4])]))
    const andam = new Set([...tem].filter(k => /@/.test(k)).map(k => k.split('@')[0])), secoes = [...secoesDoRoteiro(pacote)], cliques = cliquesDoRoteiro(pacote.roteiro), quietas = new Set(paradas.map(k => k.split('@')[0]))
    console.log(`${receitas.length} receitas em ${((Date.now() - comeco) / 1000).toFixed(0)} s; seções: ${secoes.filter(k => andam.has(k)).length} acontecem, ${secoes.filter(k => !andam.has(k) && quietas.has(k)).length} só estão na tela, de ${secoes.length}; trechos ${[...tem].filter(k => /@/.test(k)).length}; cliques ${cliques.filter(k => tem.has('quem:' + k)).length}/${cliques.length}`)
    console.log('seções que faltam:', secoes.filter(k => !andam.has(k) && !quietas.has(k) && !/^(Intro |Titles|Credits)/.test(k)).join(' | '))
    console.log('cliques que faltam:', cliques.filter(k => !tem.has('quem:' + k)).join(' | '))
  }
}
