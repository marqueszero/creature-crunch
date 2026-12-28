// Check animation transitions for duplicates and missing characters (aVista in motor/video.js). No two videos
// should show the same figure at one position. An actor should never loop at two locations from different
// events. A departing pose must leave no gap before its replacement.
//   node teste/dobro.mjs [--juntos 8] [--receitas file] [--lista output.json]    Exit 1 on a match.
//   node teste/dobro.mjs --desligado    Disable the fix and exit 1 if no issue is detected.
// Play to the credits in both languages, try every target with both buttons at each step and click as soon as
// the cursor returns. Check fixed regressions separately from the random sample. --receitas adds paths from
// ferramentas/momentos-acha.mjs. Requires dwebp like tela.mjs.
// Treat figures as identical if they share a drawing or one contains the other with matching colors on two
// thirds of the pixels at first overlap. Keep that decision until one leaves. Exclude mouths or eyes over
// bodies, foreground objects and crossing characters.
import assert from 'node:assert/strict'
import { execFileSync, spawn } from 'node:child_process'
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { parseArgs } from 'node:util'
import { atender, pontosDaPartida } from '../ferramentas/momentos-acha.mjs'
import { criarJogo } from '../motor/jogo.js'
import { abrirPacote, json, PASTA } from './pacote.mjs'

const { values: op } = parseArgs({ options: { juntos: { type: 'string', default: '8' }, receitas: { type: 'string' }, lista: { type: 'string' }, desligado: { type: 'boolean' }, parte: { type: 'string' }, saida: { type: 'string' } } })
const CRUZA = .2, IGUAL = .65, POUCO = 12, DENTRO = 30, SOBRA = .5, IMPACIENTES = 6, FOLEGO = 700
// Early clicks can lose loops when entering Bathroom through the toilet or interacting with
// Broom and Box in Furnace.
const ENTRADAS = [{ cena: 'Trophy Room', ator: 'Bull eats Wesley', rodadas: 40 }, { cena: 'Furnace', rodadas: 40 }]

// ---------- figures sampled at one bit per four pixels ----------
function figuras(pacote) {
  const { midia } = pacote, mascaras = new Map(), pares = new Map(), folhas = new Map(), P = 10
  const conta = v => { v -= v >>> 1 & 0x55555555; v = (v & 0x33333333) + (v >>> 2 & 0x33333333); return Math.imul(v + (v >>> 4) & 0x0f0f0f0f, 0x01010101) >>> 24 }
  function mascara(cena, ds) {
    const chave = `${cena}/${ds}`; let m = mascaras.get(chave); if (m) return m
    const b = new Uint32Array(P * 240); let n = 0
    for (const d of ds) {
      const [, , , w, h, x, y] = midia.cenas[cena].desenhos[d]
      for (let Y = Math.max(0, y + (y & 1)); Y < Math.min(480, y + h); Y += 2) for (let X = Math.max(0, x + (x & 1)); X < Math.min(640, x + w); X += 2) if (pacote.cobre(cena, d, X, Y)) b[(Y >> 1) * P + (X >> 6)] |= 1 << (X >> 1 & 31)
    }
    for (const v of b) if (v) n += conta(v)
    mascaras.set(chave, m = { b, n, id: mascaras.size, cena, ds: [...ds] }); return m
  }
  /** Count shared pixels. */
  const cruza = (x, y) => { const k = x.id * 1e6 + y.id; let r = pares.get(k); if (r === undefined) { const a = x.b, b = y.b; r = 0; for (let i = 0; i < a.length; i++) if (a[i] & b[i]) r += conta(a[i] & b[i]); pares.set(k, r) } return r }
  function cor(cena, ds, X, Y) {
    const c = midia.cenas[cena]
    for (const d of ds) if (pacote.cobre(cena, d, X, Y)) {
      const [f, sx, sy, , , x, y] = c.desenhos[d], nome = `${c.pasta}/${c.folhas[f]}`
      if (!folhas.has(nome)) { const b = execFileSync('dwebp', ['-quiet', '-pam', join(PASTA, 'cenas', nome), '-o', '-'], { maxBuffer: 1 << 28 }), fim = b.indexOf('ENDHDR\n') + 7, campo = q => +b.toString('latin1', 0, fim).match(new RegExp(`${q} (\\d+)`))[1]; if (folhas.size > 5) folhas.delete(folhas.keys().next().value); folhas.set(nome, { w: campo('WIDTH'), n: campo('DEPTH'), px: b.subarray(fim) }) }
      const p = folhas.get(nome), i = ((sy + Y - y) * p.w + sx + X - x) * p.n
      return [p.px[i], p.px[i + 1], p.px[i + 2]]
    }
  }
  const iguais = new Map()
  /** Fraction of overlapping pixels with matching colors. */
  function igual(x, y) {
    const k = x.id * 1e6 + y.id, { cena } = x; if (iguais.has(k)) return iguais.get(k)
    const a = x.b, b = y.b; let n = 0, m = 0
    for (let i = 0; i < a.length; i++) for (let v = a[i] & b[i], q = 0; v; v >>>= 1, q++) if (v & 1) { const X = (i % P * 32 + q) * 2, Y = Math.floor(i / P) * 2, u = cor(cena, x.ds, X, Y), w = cor(cena, y.ds, X, Y); n++; if (Math.abs(u[0] - w[0]) + Math.abs(u[1] - w[1]) + Math.abs(u[2] - w[2]) < 24) m++ }
    iguais.set(k, n ? m / n : 0); return n ? m / n : 0
  }
  return { mascara, cruza, igual }
}

// ---------- inspect every frame ----------
function criarVigia(pacote) {
  const f = figuras(pacote), casos = new Map(), perdidos = new Map(), sumicos = new Map(), nome = v => `${v.video.ator}#${v.video.secao}`
  const sairam = new WeakSet() // queue objects are unique to a playthrough, unlike their IDs
  let quadros = 0, juntos = new Map(), desde = new Map(), cenaAntes = null, ultimo = null, repete = [], antes = [], vazios = []
  const anota = (onde, chave, dados) => { const c = onde.get(chave) ?? { ...dados, quadros: 0 }; c.quadros++; onde.set(chave, c); repete.push(c) }
  function ver(j, de) {
    const e = j.estado(); quadros++
    if (cenaAntes !== e.cena) { juntos = new Map(); desde = new Map(); cenaAntes = e.cena; ultimo = null; antes = []; vazios = [] }
    const pilha = j.aVista(), tudo = op.desligado ? pilha : j.aVista(true)
    for (const { v } of pilha) if (!desde.has(v.fila)) desde.set(v.fila, e.quadros)
    // Reuse the previous result while the figures stay the same.
    const agoraE = pilha.map((p, i) => `${p.v.canal}:${p.desenhos}${p.desenhos.length === tudo[i].desenhos.length ? '' : `-${tudo[i].desenhos}`}`).join('|')
    if (agoraE === ultimo) { for (const c of repete) c.quadros++; vazios = []; return }
    ultimo = agoraE; repete = []
    const L = pilha.filter(p => p.desenhos.length).map(p => ({ ...p, f: f.mascara(p.v.video.cena, p.desenhos) })), agora = new Map()
    for (let a = 0; a < L.length; a++) for (let b = a + 1; b < L.length; b++) {
      const x = L[a], y = L[b], n = x.f.cena === y.f.cena ? f.cruza(x.f, y.f) : 0, menor = Math.min(x.f.n, y.f.n); if (n < POUCO || n < CRUZA * menor) continue
      const par = `${x.v.canal}|${y.v.canal}`, mesma = juntos.get(par) || x.desenhos.some(d => y.desenhos.includes(d)) || (n >= DENTRO && n >= .9 * menor && !(x.v.pausado && y.v.pausado) && f.igual(x.f, y.f) >= IGUAL)
      agora.set(par, mesma)
      if (mesma) anota(casos, `${x.f.cena}: ${nome(x.v)} + ${nome(y.v)}`, { quadro: e.quadros, de, desenhos: `${x.desenhos} + ${y.desenhos}` })
    }
    juntos = agora
    const vivos = L.filter(p => !p.v.limite && !p.v.pausado), mesmoAtor = (x, y) => x.video.ator === y.video.ator && x.video.cena === y.video.cena
    for (const [a, x] of vivos.entries()) for (const y of vivos.slice(a + 1)) if (mesmoAtor(x.v, y.v) && desde.get(x.v.fila) !== desde.get(y.v.fila)) anota(perdidos, `${x.f.cena}: ${nome(x.v)} + ${nome(y.v)}`, { quadro: e.quadros, de, desenhos: `${x.desenhos} + ${y.desenhos}` })
    // Detect a gap if a departing figure has no replacement until a paused video covers it or
    // appears inside it next frame.
    const cobre = (o, ds) => ds.length > 0 && f.cruza(o.f, f.mascara(o.f.cena, ds)) >= SOBRA * o.f.n, eram = new Map(antes.map(p => [p.v.canal, p.desenhos])), andavam = new Set(antes.filter(p => p.andava).map(p => p.v.canal))
    const novos = p => p.desenhos.filter(d => !eram.get(p.v.canal)?.includes(d))
    for (const o of vazios) for (const p of pilha) if (p.v.video.cena === o.f.cena && o.quietos.get(p.v.canal) === String(eram.get(p.v.canal) ?? '')) for (const d of novos(p)) {
      const x = f.mascara(o.f.cena, [d]); if (x.n >= DENTRO && f.cruza(o.f, x) >= SOBRA * Math.min(o.f.n, x.n)) { anota(sumicos, `${o.f.cena}: ${nome(o.v)}`, { quadro: e.quadros - 1, de, desenhos: `${o.desenhos}, volta em ${nome(p.v)}` }); break }
    }
    vazios = antes.filter(o => o.f.n >= DENTRO && !pilha.some(p => p.v.canal === o.v.canal) && !L.some(p => p.desenhos.some(d => o.desenhos.includes(d))) && !cobre(o, L.filter(p => p.f.cena === o.f.cena).flatMap(novos)))
      .map(o => ({ ...o, quietos: new Map(pilha.filter(p => !p.v.pausado && !novos(p).length && !andavam.has(p.v.canal)).map(p => [p.v.canal, String(p.desenhos)])) }))
    antes = L.map(p => ({ ...p, andava: !p.v.pausado }))
    // Check coverage independently of the script analysis in the painter.
    function representado(p) {
      const { v } = p, { cena, arquivo } = v.video
      if (v.limite || v.pausado || p.desenhos.length) return false
      const outros = L.filter(o => mesmoAtor(o.v, v))
      for (const o of outros) {
        if (o.f.n >= DENTRO) return true
        // A talking mouth may be tiny. Count its body if another movie actually draws it.
        const corpo = tudo.find(x => x.v === o.v).desenhos.filter(d => L.some(x => x.f.cena === cena && x.desenhos.includes(d)))
        if (f.mascara(cena, corpo).n >= DENTRO) return true
      }
      if (outros.length) return false
      // A joint action has the actor's next pose queued directly behind it.
      const m = e.midias[e.cena]
      if (m.esperas.some(o => o.faz === 'tocarVideo' && !o.voltas && mesmoAtor(v, o) &&
        L.some(x => x.v.fila > v.fila && x.v.fila < o.fila && x.f.cena === cena && x.v.limite === 1 && !x.v.pausado && o.deps.includes(x.v.fila)))) return true
      // An exit has no return pose. Require a drawing shared with the actor and remember the
      // last frame of that movie through the following fade, only for this particular loop.
      const filmes = pacote.midia.cenas[cena].videos[arquivo]
      for (const o of pilha) if (o.v.fila > v.fila && o.v.video.cena === cena && o.v.informa && o.v.limite === 1 && !o.v.pausado) {
        const ids = new Set(o.secao.faixas.flat().map(([d]) => d))
        if (!filmes.some(s => s.faixas.some(t => t.some(([d]) => d >= 0 && ids.has(d))))) continue
        if (o.v.quadro === o.secao.quadros - 1 && !tudo.find(x => x.v === o.v).desenhos.length) sairam.add(v)
        if (o.desenhos.length || sairam.has(v)) return true
      }
      return sairam.has(v) && e.som.fades[0]?.para
    }
    if (!op.desligado) for (const [i, p] of pilha.entries()) {
      const tirou = tudo[i].desenhos.filter(d => !p.desenhos.includes(d)); if (!tirou.length || representado(p)) continue
      const { cena } = p.v.video, resto = L.filter(o => o.v.video.cena === cena).flatMap(o => o.desenhos), t = f.mascara(cena, tirou), n = t.n
      if (n && (!resto.length || f.cruza(t, f.mascara(cena, resto)) < SOBRA * n)) anota(sumicos, `${cena}: ${nome(p.v)}`, { quadro: e.quadros, de, desenhos: `${tirou}` })
    }
  }
  return { ver, resultado: () => ({ quadros, casos: [...casos], perdidos: [...perdidos], sumicos: [...sumicos] }) }
}

// ---------- fixed regressions ----------
// Start at a 1996 playthrough checkpoint. Pin the door and litter box sequences and the two
// impatient runs that exposed the small-mouth false positive with seven and six workers.
const FIXOS = [
  { nome: 'porta', i: 34, h: [[13244, 60, 4], [13532, 32, 130], [13612, 32, 130], [13825, 32, 130]], inicio: 13828, duracao: 71 },
  { nome: 'areia', i: 34, h: [[13244, 60, 4], [13532, 578, 18], [13612, 466, 410], [13740, 466, 410]], inicio: 13756, duracao: 333 },
  { nome: 'touro', i: 34, h: [[13244, 60, 4], [13540, 479, 105], [13621, 48, 415], [13732, 544, 196], [13732, 121, 292, 'd'], [13732, 66, 302]], inicio: 13756, duracao: 2 },
  { nome: 'touro', i: 85, h: [[23742, 60, 4], [24037, 447, 421], [24107, 425, 26], [24177, 59, 286], [24296, 530, 233, 'd'], [24313, 56, 288]], inicio: 24326, duracao: 2 },
]

function fixos(pacote, pontos) {
  for (const { nome, i, h, inicio, duracao } of FIXOS) {
    const j = criarJogo(pacote), vigia = criarVigia(pacote), de = `fixo ${nome} ${i}`
    j.restaurar(pontos[i].estado)
    let n = 0, copias = 0, pose = 0, entrada = 0
    while (j.estado().quadros < inicio + duracao) {
      const q = j.estado().quadros
      while (h[n]?.[0] === q) {
        const [, x, y, b] = h[n++]
        assert.ok(j.ponteiro({ x, y, botao: b === 'd' ? 'direito' : 'esquerdo' }).aceito, `${de}: clique ${q}`)
        atender(j)
      }
      assert.ok(!j.fim(), de)
      vigia.ver(j, de)
      if (j.estado().cena === 'Bathroom') {
        const pilha = j.aVista(), tem = (ator, secao = 0) => pilha.some(p => p.v.video.ator === ator && p.v.video.secao === secao && p.desenhos.length)
        // Follow the actual body track on the disc, including the empty last exit frame.
        const corpo = (ator, faixa) => {
          const p = pilha.find(o => o.v.video.ator === ator)
          assert.ok(p, `${de}: ${ator} ${q}`)
          let t = p.v.quadro
          const [d] = p.secao.faixas.at(faixa).find(([, n]) => (t -= n) < 0)
          if (d >= 0) assert.ok(pilha.some(o => o.desenhos.includes(d)), `${de}: desenho ${d} em ${q}`)
        }
        const vaso = tem('Home Position Brian', 1)
        if (tem('Home Position Wesley', 5)) { assert.ok(vaso, `${de}: pose ${q}`); pose++ }
        if (tem('Toilet Entrance')) { corpo('Toilet Entrance', 0); assert.equal(vaso, !!op.desligado, `${de}: entrada ${q}`); entrada++ }
        if (q >= inicio) {
          if (vaso) copias++
          if (nome === 'touro') {
            // The door movie draws the body (39), the speaking video adds a small mouth (200).
            const ds = j.quadro().camadas.map(([, d]) => d)
            assert.equal(ds.filter(d => d === 39).length, op.desligado ? 2 : 1, `${de}: corpo ${q}`)
            assert.ok(ds.includes(200), `${de}: boca ${q}`)
          } else if (nome === 'areia') corpo('Kitty Litter', -1)
          else if (q < inicio + 23) corpo('Door Exit', 0)
        }
      } else assert.ok(q < inicio, `${de}: saiu cedo ${q}`)
      j.avancar(); atender(j)
    }
    assert.equal(n, h.length)
    assert.equal(pose, i === 34 ? 48 : 96)
    assert.equal(entrada, 75)
    assert.equal(copias, op.desligado ? duracao : 0, de)
    if (nome === 'porta') assert.equal(j.estado().cena, 'Bedroom 2')
    const { casos, perdidos, sumicos } = vigia.resultado()
    if (!op.desligado) assert.deepEqual([...casos, ...perdidos, ...sumicos], [], de)
    console.log(`${de}: vaso em ${copias}/${duracao} quadros da ação, pose mantida por ${pose} quadros`)
  }
}

// ---------- playthroughs ----------
const PEDACOS = 2
function medir(parte, partes) {
  const lingua = parte === 1 ? 'en' : 'pt', pacote = { ...abrirPacote(PASTA, lingua), emDobro: !!op.desligado }, vigia = criarVigia(pacote)
  const anda = (j, de) => { j.avancar(); atender(j); vigia.ver(j, de) }
  const abre = estado => { const j = criarJogo(pacote); j.restaurar(estado); return j }
  if (parte < PEDACOS) {
    const { semente, fim, cliques } = json(import.meta.dirname, lingua === 'pt' ? 'partida-1996.json' : `partida-1996.${lingua}.json`), j = criarJogo({ ...pacote, semente })
    j.iniciar(); atender(j)
    for (let i = 0; !j.fim() && j.estado().quadros <= fim;) { for (; cliques[i]?.quadro === j.estado().quadros; i++) { j.ponteiro(cliques[i]); atender(j) } anda(j, `partida ${lingua}`) }
    return { ...vigia.resultado(), jogadas: 1 }
  }
  const pontos = pontosDaPartida(pacote), cenas = Map.groupBy(pontos.map((p, i) => ({ ...p, i })), p => p.cena), carga = Array(partes - PEDACOS).fill(0), minhas = new Set()
  for (const [cena, l] of [...cenas].sort((a, b) => b[1].length - a[1].length)) { const k = carga.indexOf(Math.min(...carga)); carga[k] += l.length; if (k === parte - PEDACOS) minhas.add(cena) }
  if (parte === PEDACOS) fixos(pacote, pontos)
  let jogadas = 0, acaso = 7
  const sorteia = n => { acaso = Math.imul(acaso, 1103515245) + 12345 & 0x7fffffff; return Math.floor(acaso / 0x80000000 * n) }
  const quieto = j => { const e = j.estado(), m = e.midias[e.cena]; return j.livre() && !m.esperas.length && !m.avisos.length }
  function alvos(j, passo = 14) {
    const v = new Map()
    for (let y = 4; y < 480; y += passo) for (let x = 4; x < 640; x += passo) { const a = j.toca({ x, y }); if (!v.has(a) && j.mover({ x, y })) v.set(a, { x, y }) }
    return v
  }
  const feitos = new Set()
  for (const cena of minhas) for (const pt of cenas.get(cena)) {
    const base = abre(pt.estado); if (!base.livre()) continue
    const alvo = alvos(base), tela = base.aVista(true).map(p => nomeDe(p.v)).join()
    for (const [ator, p] of alvo) for (const botao of ['esquerdo', 'direito']) {
      const chave = `${cena}/${ator}/${botao}/${tela}`; if (feitos.has(chave)) continue; feitos.add(chave)
      const j = abre(pt.estado); if (!j.ponteiro({ ...p, botao }).rotina) continue
      atender(j); jogadas++
      for (let q = 0; q < FOLEGO && !j.fim() && !(q > 8 && quieto(j)); q++) anda(j, `ponto ${pt.i}, ${ator}, ${botao}`)
    }
    for (let n = 0; n < IMPACIENTES; n++) impaciente(pt.estado, `ponto ${pt.i}, impaciente ${n}`)
    for (const { ator, rodadas } of ENTRADAS.filter(e => e.cena === cena)) {
      const j = abre(pt.estado), p = ator && alvo.get(ator); if (ator && !p) continue
      if (p) { j.ponteiro({ ...p, botao: 'esquerdo' }); atender(j); for (let q = 0; q < 4000 && j.estado().cena === cena; q++) anda(j, `ponto ${pt.i}, ${ator}`) }
      const estado = j.salvar()
      for (let n = 0; n < rodadas; n++) impaciente(estado, `ponto ${pt.i}, ${ator ?? 'insistente'} ${n}`)
    }
  }
  /** Click again on the first available frame or shortly afterward. */
  function impaciente(estado, de) {
    const j = abre(estado); jogadas++
    for (let c = 0; c < 5 && !j.fim(); c++) {
      for (let q = 0; q < FOLEGO && !j.livre() && !j.fim(); q++) anda(j, de)
      for (let q = sorteia(3) * sorteia(20); q > 0; q--) anda(j, de)
      for (let t = 0; t < 30; t++) { const p = { x: sorteia(640), y: sorteia(480) }; if (j.mover(p)) { j.ponteiro({ ...p, botao: sorteia(6) ? 'esquerdo' : 'direito' }); atender(j); break } }
    }
    for (let q = 0; q < 120 && !j.fim(); q++) anda(j, de)
  }
  if (op.receitas) for (const [n, r] of JSON.parse(readFileSync(op.receitas)).receitas.entries()) {
    if (!minhas.has(pontos[r.i]?.cena)) continue
    const j = abre(pontos[r.i].estado); if (r.s !== undefined) j.estado().sorteio = r.s
    jogadas++
    for (const [q, x, y, b] of r.h) { while (j.estado().quadros < q && !j.fim()) anda(j, `receita ${n}`); j.ponteiro({ x, y, botao: b === 'd' ? 'direito' : 'esquerdo' }); atender(j) }
    for (let q = 0; q < (r.h.length ? FOLEGO : 1500) && !j.fim() && !(r.h.length && q > 8 && quieto(j)); q++) anda(j, `receita ${n}`)
  }
  return { ...vigia.resultado(), jogadas, gastou: process.uptime() }
}
const nomeDe = v => `${v.video.ator}#${v.video.secao}`

if (op.parte !== undefined) writeFileSync(op.saida, JSON.stringify(medir(+op.parte, +op.juntos)))
else {
  const pasta = mkdtempSync(join(tmpdir(), 'cc-dobro-')), comeco = Date.now(), partes = Math.max(PEDACOS + 1, +op.juntos)
  const tudo = await Promise.all(Array.from({ length: partes }, (_, n) => new Promise((ok, erro) => {
    const saida = join(pasta, `${n}.json`)
    spawn(process.execPath, [import.meta.filename, '--parte', String(n), '--juntos', String(partes), '--saida', saida, ...op.receitas ? ['--receitas', op.receitas] : [], ...op.desligado ? ['--desligado'] : []], { stdio: 'inherit' })
      .on('exit', s => s ? erro(new Error(`parte ${n} saiu com ${s}`)) : ok(JSON.parse(readFileSync(saida, 'utf8'))))
  })))
  rmSync(pasta, { recursive: true })
  if (process.env.TEMPOS) console.log(tudo.map(t => `${t.jogadas}/${t.quadros}/${t.gastou?.toFixed(0)}`).join(' '))
  const junta = campo => { const g = new Map(); for (const t of tudo) for (const [k, c] of t[campo]) { const o = g.get(k); if (o) o.quadros += c.quadros; else g.set(k, c) } return [...g].sort((a, b) => b[1].quadros - a[1].quadros) }
  const soma = l => l.reduce((a, [, c]) => a + c.quadros, 0), casos = junta('casos'), perdidos = junta('perdidos'), sumicos = junta('sumicos')
  for (const [titulo, l] of [['em dobro', casos], ['o mesmo em dois lugares', perdidos], ['sem ninguém no lugar', sumicos]]) for (const [k, c] of l.slice(0, 40)) console.log(`${titulo}: ${k}, ${c.quadros} quadros; o primeiro no ${c.quadro} (${c.de}), desenhos ${c.desenhos}`)
  if (op.lista) writeFileSync(op.lista, JSON.stringify({ casos, perdidos, sumicos }))
  console.log(`${tudo.reduce((a, t) => a + t.quadros, 0)} quadros de ${tudo.reduce((a, t) => a + t.jogadas, 0)} jogadas: ${soma(casos)} em dobro (${casos.length} pares), ${soma(perdidos)} com o mesmo em dois lugares, ${soma(sumicos)} sem o personagem${op.desligado ? ', com o conserto desligado' : ''} · ${((Date.now() - comeco) / 1000).toFixed(0)} s`)
  process.exitCode = op.desligado ? +!(casos.length && perdidos.length && sumicos.length) : +!!(casos.length || perdidos.length || sumicos.length)
}
