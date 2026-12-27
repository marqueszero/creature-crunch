// Play each infinite sound only once. The original script requests Lab music again after the full intro and
// repeats the diving board creak on a second climb. Both could overlap out of sync. A
// single stop must silence them.
//   node teste/musica.mjs    About 2 s. Exit 1 for duplicate or lingering loops. Also supports LINGUA=en.
import { criarJogo } from '../motor/jogo.js'
import { copia } from '../motor/estado.js'
import { abrirPacote, json, PARTIDA_1996 } from './pacote.mjs'

const pacote = abrirPacote(), { semente, fim, cliques } = json(import.meta.dirname, PARTIDA_1996)
let falhas = 0
const exige = (certo, oque) => { if (!certo) { falhas++; console.error(`ERRADO  ${oque}`) } }
const atender = j => { for (let p; (p = j.pedido()) && p.tipo !== 'fim';) j.responder(p.tipo === 'salvar' ? true : p.botoes === 'ok' ? 'ok' : 'sim') }
const semFim = j => j.vozes().filter(v => v.voltas === 0).map(v => `${v.cena ?? 'geral'}/${v.arquivo}`)
const dobrados = j => { const nomes = semFim(j); return [...new Set(nomes.filter((n, i) => nomes.indexOf(n) !== i))] }

// 1. Check every frame and click of the playthrough including the full intro.
let naPiscina, noLab
{
  const j = criarJogo({ ...pacote, semente }), achados = new Map()
  const olha = () => { for (const nome of dobrados(j)) { const a = achados.get(nome) ?? { cena: j.quadro().cena, de: j.estado().quadros, quadros: new Set() }; a.quadros.add(j.estado().quadros); achados.set(nome, a) } }
  const vai = quadro => { while (j.estado().quadros < quadro && !j.fim()) { j.avancar(); atender(j); olha() } }
  j.iniciar(); atender(j); olha()
  for (const c of cliques) {
    vai(c.quadro)
    noLab ??= j.quadro().cena === 'Lab' && JSON.stringify(j.salvar())
    if (c.quem === 'Pool/OL - Diving Board/Clicked') naPiscina ??= { save: JSON.stringify(j.salvar()), sobe: c }
    j.ponteiro(c); atender(j); olha()
  }
  vai(fim + 1)
  exige(j.fim() && j.estado().quadros === fim, `a partida devia acabar no quadro ${fim}, e está no ${j.estado().quadros}`)
  for (const [nome, a] of achados) exige(false, `partida: ${nome} soa em dobro em ${a.cena}, do quadro ${a.de}, por ${(a.quadros.size / 24).toFixed(0)} s`)
  console.log(`partida: ${j.estado().quadros} quadros${achados.size ? '' : ', nenhum som sem fim em dobro'}`)
}

// 2. Jumping as soon as the cursor returns leaves the board creaking. Climbing again must keep a single loop
// and the next jump must silence it.
{
  const j = criarJogo(pacote), anda = n => { while (n--) { j.avancar(); atender(j) } }, livre = () => { for (let n = 0; !j.livre() && n < 3000; n++) anda(1) }
  const rangido = () => j.estado().som.ondas.filter(o => o.som.cena === 'Pool' && o.som.arquivo === 'WESLEY' && o.som.clipe === 13).length
  j.restaurar(naPiscina.save)
  const pula = cliques[cliques.indexOf(naPiscina.sobe) + 1]
  j.ponteiro(naPiscina.sobe); livre(); j.ponteiro(pula); livre()
  j.ponteiro(naPiscina.sobe); livre(); anda(24)
  exige(rangido() > 0, 'trampolim: o caso não se repetiu, e o teste não prova nada')
  exige(!dobrados(j).length, `trampolim: ${dobrados(j)} em dobro no quadro ${j.estado().quadros}`)
  j.ponteiro(pula); anda(48)
  exige(!rangido(), `trampolim: ${rangido()} rangido ainda no ar 2 s depois do pulo, quadro ${j.estado().quadros}`)
  console.log('trampolim: jogado')
}

// 3. Load an old save with two active channels and expect only one.
{
  const antigo = JSON.parse(noLab), { ondas } = antigo.som, onda = ondas.find(o => o.voltas === 0 && !o.com)
  antigo.som.ondas = ondas.filter(o => o === onda || o.voltas !== 0 || o.som.arquivo !== onda.som.arquivo || o.som.clipe !== onda.som.clipe)
  const canal = ++antigo.proximoCanal, atraso = 60000
  antigo.canais.som.push(canal); antigo.fases[canal] = 'ativa'
  antigo.som.ondas.push({ ...onda, canal, fila: canal, inicio: onda.inicio + atraso, fim: onda.fim + atraso > antigo.quadros * 918.75 + onda.dura ? onda.fim + atraso - onda.dura : onda.fim + atraso })
  const j = criarJogo(pacote); j.restaurar(antigo)
  exige(semFim(j).length === 1, `save antigo: ${semFim(j).length} músicas ao abrir`)
  for (let q = 0; q < 24 * 40; q++) j.avancar()
  exige(semFim(j).length === 1, `save antigo: ${semFim(j).length} músicas 40 s depois`)
  const k = criarJogo(pacote); k.restaurar(j.salvar())
  exige(JSON.stringify(k.vozes()) === JSON.stringify(j.vozes()), 'save antigo: salvar e abrir de novo mudou o som')
  console.log('save antigo: aberto')
}

// 4. Exercise individual sound commands with a small script assigning commands to each key.
{
  const som = clipe => ({ som: { cena: 'Sala', arquivo: 'S', clipe } }), canal = nome => ({ de: 'cena', nome }), LONGO = som(0), CURTO = som(1), JA = { AfterVideoChannel: -1, AfterAudioChannel: -1 }
  const toca = (Audio, para, mais = {}) => ({ c: 'PlayAudio', args: { Audio, MilliSecDelay: 0, Loops: Audio === LONGO ? 0 : 1, ...JA, ...mais }, para: canal(para) })
  const teclas = {
    a: [toca(LONGO, 'c1')], b: [toca(LONGO, 'c2')], d: [toca(LONGO, 'c2', { MilliSecDelay: 1500 })],
    n: [toca(CURTO, 'c2'), { c: 'PlayAudioNext', args: { Channel: canal('c2'), Audio: LONGO, MilliSecDelay: 0, Loops: 0 } }],
    s: [{ c: 'StopAudio', args: { Audio: LONGO, ...JA } }], e: [{ c: 'EndAudioLoop', args: { Audio: LONGO, ...JA } }],
    1: [{ c: 'StopAudioChannel', args: { Channel: canal('c1'), ...JA } }], 2: [{ c: 'StopAudioChannel', args: { Channel: canal('c2'), ...JA } }],
    3: [{ c: 'EndAudioChannelLoop', args: { Channel: canal('c2'), ...JA } }],
    w: [toca(CURTO, 'c3', { AfterAudioChannel: canal('c2') })], // wait for the second channel to finish
    r: [{ c: 'StopAudio', args: { Audio: LONGO, ...JA } }, toca(LONGO, 'c1')], // stop and restart in the same routine
  }
  const comandos = Object.entries(teclas).flatMap(([t, faz]) => [{ c: 'IfEqual', args: { Test1: { de: 'rotina', nome: 'Key' }, Test2: t.charCodeAt(0) } }, ...faz, { c: 'EndIf' }])
  const roteiro = { nome: 'brinquedo', inicial: 'Sala', aventura: { variaveis: [], rotinas: {} }, cenas: { Sala: {
    fundo: null, toques: {}, atores: [], variaveis: ['c1', 'c2', 'c3'].map(nome => ({ nome, tipo: 'canal', valor: -1 })), rotinas: { KeyInputInform: { parametros: [{ nome: 'Key' }], locais: [], comandos } } } } }
  const midia = { global: { sons: {} }, cenas: { Sala: { desenhos: [], videos: {}, sons: { S: [{ arquivo: 'longo', taxa: 22050, amostras: 4 * 22050 }, { arquivo: 'curto', taxa: 22050, amostras: 2 * 22050 }] } } } }
  /** Play sequences like "a 24 b 24 s". Letters press keys and numbers advance frames. Return the playing sounds. */
  const joga = (partitura, j = criarJogo({ roteiro, midia, cobre: () => false })) => {
    if (!j.estado().cena) j.iniciar()
    for (const passo of partitura.split(' ')) if (/^\d\d+$/.test(passo)) for (let q = +passo; q--;) { j.avancar(); if (dobrados(j).length) exige(false, `«${partitura}»: em dobro no quadro ${j.estado().quadros}`), q = 0 } else j.tecla(passo.charCodeAt(0))
    return j
  }
  const soa = j => j.vozes().map(v => v.arquivo).join('+')
  for (const [partitura, quer, porque] of [
    ['a 24 b', 'longo', 'pedir de novo não soma'], ['a 24 b 24 s', '', 'StopAudio uma vez cala'], ['a 24 b 24 1', '', 'parar o primeiro canal cala'], ['a 24 b 24 2', '', 'parar o segundo canal cala'],
    ['a 24 b 24 e 10', 'longo', 'encerrar o laço deixa a volta acabar'], ['a 24 b 24 e 96', '', 'encerrar o laço uma vez cala'], ['a 24 b 24 3 96', '', 'encerrar pelo segundo canal cala'],
    ['a 24 b 24 b 24 a 24 s', '', 'quatro pedidos, uma parada'], ['a 24 b 12 w 48', 'longo', 'quem espera o segundo canal continua esperando'], ['a 24 b 12 w 12 1 12', 'curto', 'e anda quando a música para'],
    ['d 12 e 48', 'longo', 'encerrar antes de o som começar deixa tocar uma volta'], ['d 12 e 132', '', 'e só uma'],
    ['a 24 r', 'longo', 'parar e pedir na mesma rotina recomeça'], ['a 24 e 12 b 12', 'longo+longo', 'pedido depois de encerrar começa outro'], ['a 24 e 12 b 96 s', '', 'e uma parada o cala'],
    ['a 24 d 12 1 12', 'longo', 'o que tem hora para começar não morre com o que tocava antes'], ['a 24 d 48 1 12', '', 'e, já começado, para junto'],
    ['a 24 n 12', 'longo+curto', 'o seguinte da fila ainda não conta'], ['a 24 n 12 1 48', 'longo', 'e começa na hora dele'], ['a 24 n 96 2', '', 'e para junto depois de começar'],
  ]) { const deu = soa(joga(partitura)); exige(deu === quer, `«${partitura}», ${porque}: soa «${deu}», devia «${quer}»`) }
  // keep the same voice across both requests without restarting. End the loop at the audible cycle boundary.
  const j = joga('a 24'), antes = JSON.stringify(j.vozes()); joga('b 24', j)
  exige(JSON.stringify(j.vozes()) === antes, 'o segundo pedido mexeu no que tocava')
  joga('3', j); const [v] = j.vozes(); exige(j.vozes().length === 1 && v.voltas === 1 && v.inicioMs === 0, `encerrar pelo segundo canal: ${JSON.stringify(j.vozes())}`)
  const s = criarJogo({ roteiro, midia, cobre: () => false }); s.restaurar(copia(joga('a 24 b 24').salvar())); joga('2', s); exige(soa(s) === '', 'salvo com dois pedidos e aberto, parar uma vez não calou')
  console.log('ordens de som: 20 partituras')
}
if (falhas) process.exitCode = 1; else console.log('tudo certo')
