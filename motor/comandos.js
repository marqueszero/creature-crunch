// System command implementations. `x` is the current routine (interprete.js). le() reads an argument and
// guarda() stores the result.
// ordens.js executes each order { faz, deps, origem, … } (action, dependencies, origin).
import { liberar, ocupar, resolver } from './canais.js'
import { numero, sortear } from './estado.js'
import { carregar, descarregar } from './memoria.js'
import { perguntar } from './pedidos.js'
import * as temporizadores from './temporizadores.js'

/** Channels that must finish before this order can run. */
const esperas = x => [['AfterVideoChannel', 'video'], ['AfterAudioChannel', 'som']]
  .flatMap(([arg, meio]) => x.tem(arg) ? resolver(x.j.e, x.le(arg), meio) ?? [] : [])

function ordena(x, ordem, deps = esperas(x)) {
  x.saida.fecha = true
  x.saida.ordens.push({ ...ordem, deps, origem: x.dono })
}

const conta = (a, b, f) => x => x.guarda(f(numero(x.le(a)), numero(x.le(b))) | 0)

function toca(x, meio, { seguinte, informa }) {
  const arg = meio === 'video' ? x.le('Video').video : x.le('Audio').som
  if (!arg) return x.guarda(-1)
  const deps = esperas(x)
  const fila = seguinte ? resolver(x.j.e, x.le('Channel'), meio) : null
  const ordem = meio === 'video'
    ? { faz: 'tocarVideo', video: arg, voltas: x.le('Loops'), pausado: x.le('StartPaused'), junto: x.le('ZOrderSprite').ator, naFrente: x.le('InFront') }
    : { faz: 'tocarSom', som: arg, voltas: x.le('Loops'), atraso: x.le('MilliSecDelay') }
  const novo = ocupar(x.j.e, meio, fila)
  ordena(x, { ...ordem, informa, canal: novo.canal, fila: novo.fila }, deps)
  x.guarda(novo.valor)
}

/** A stop with no dependencies immediately frees the channel number for the next Play. */
function noCanal(x, meio, faz) {
  const fila = resolver(x.j.e, x.le('Channel'), meio), deps = esperas(x)
  if (faz.startsWith('parar') && !deps.length && fila) liberar(x.j.e, meio, fila)
  ordena(x, { faz, alvo: fila }, deps)
}
const video = faz => x => ordena(x, { faz, video: x.le('Video').video })
const som = faz => x => ordena(x, { faz, som: x.le('Audio').som })
const cursor = (x, ordem) => { const antes = x.saida.fecha; ordena(x, ordem); x.saida.fecha = antes }

function solta(x, nomes) {
  for (const nome of nomes) descarregar(x, nome)
  ordena(x, { faz: 'soltarCenas', cenas: nomes })
}
const nada = () => {}

export const comandos = {
  Set: x => x.guarda(x.le('Value')),
  Not: x => x.guarda(!numero(x.le('Flag'))),
  Add: conta('Sum1', 'Sum2', (a, b) => a + b),
  Subtract: conta('Diff1', 'Diff2', (a, b) => a - b),
  Multiply: conta('Prod1', 'Prod2', Math.imul),
  Random: x => x.guarda(sortear(x.j.e, numero(x.le('BeginRange')), numero(x.le('EndRange')))),

  PlayVideo: x => toca(x, 'video', { seguinte: false, informa: false }),
  PlayVideoInform: x => toca(x, 'video', { seguinte: false, informa: true }),
  PlayVideoNext: x => toca(x, 'video', { seguinte: true, informa: false }),
  PlayVideoNextInform: x => toca(x, 'video', { seguinte: true, informa: true }),
  RestartVideo: video('seguirVideo'),
  StopVideo: video('pararVideo'),
  EndVideoLoop: video('fecharLacoVideo'),
  RestartVideoChannel: x => noCanal(x, 'video', 'seguirCanal'),
  StopVideoChannel: x => noCanal(x, 'video', 'pararCanal'),
  EndVideoChannelLoop: x => noCanal(x, 'video', 'fecharLacoCanal'),
  StopAllVideo: x => ordena(x, { faz: 'pararTodoVideo', informa: x.le('GenerateInforms') }),

  PlayAudio: x => toca(x, 'som', { seguinte: false, informa: false }),
  PlayAudioInform: x => toca(x, 'som', { seguinte: false, informa: true }),
  PlayAudioNext: x => toca(x, 'som', { seguinte: true, informa: false }),
  PlayAudioNextInform: x => toca(x, 'som', { seguinte: true, informa: true }),
  StopAudio: som('pararSom'),
  EndAudioLoop: som('fecharLacoSom'),
  StopAudioChannel: x => noCanal(x, 'som', 'pararFila'),
  EndAudioChannelLoop: x => noCanal(x, 'som', 'fecharLacoFila'),
  SetChannelToStatic: x => noCanal(x, 'som', 'fixarFila'),
  StopAllAudio: x => {
    x.j.e.canais.som.fill(null)
    ordena(x, { faz: 'pararTodoSom', informa: x.le('GenerateInforms') })
  },
  FadeOutAudio: x => ordena(x, { faz: 'baixarSom', ms: numero(x.le('MilliSeconds')), para: x.le('StopAfterFade') }),
  FadeInAudio: x => ordena(x, { faz: 'subirSom', ms: numero(x.le('MilliSeconds')) }),
  RestoreVolume: x => ordena(x, { faz: 'volumeCheio' }),
  FlushProcessor: x => ordena(x, { faz: 'esquecerAvisos' }),

  // The whole scene arrives together, so media prefetch commands can report success immediately.
  LoadVideo: x => x.guarda(true), LoadVideoInBackground: x => x.guarda(true), LoadPartialVideo: x => x.guarda(true),
  LoadAudio: nada, LoadAudioInBackground: nada,
  UnloadAudio: x => { x.saida.fecha = true },

  ShowCursor: x => ordena(x, { faz: 'mostrarCursor', sim: true }),
  HideCursor: x => ordena(x, { faz: 'mostrarCursor', sim: false }),
  SetCursor: x => cursor(x, { faz: 'trocarCursor', ator: x.dono.ator, cursor: x.le('CursorType') }),
  SetSpriteCursor: x => cursor(x, { faz: 'trocarCursor', ator: x.le('Value').ator, cursor: x.le('CursorType') }),
  SetScenarioCursor: x => cursor(x, { faz: 'trocarCursor', ator: null, cursor: x.le('CursorType') }),

  StartTimer: x => { x.saida.fecha = true; x.guarda(temporizadores.ligar(x.j.e, x.dono, numero(x.le('Seconds')))) },
  KillTimer: x => { x.saida.fecha = true; temporizadores.desligar(x.j.e, numero(x.le('TimerId'))) },

  LoadScenario: x => carregar(x, x.le('NewScenario').cena),
  LoadScenarioInBackground: x => carregar(x, x.le('NewScenario').cena),
  UnLoadScenario: x => solta(x, [x.le('OldScenario').cena]),
  UnLoadAllScenarios: x => solta(x, Object.keys(x.j.e.variaveis.cenas).filter(n => n !== x.j.e.cena).sort()),
  GoToScenario: x => ordena(x, { faz: 'mudarDeCena', cena: x.le('NewScenario').cena, descarrega: x.le('UnloadCurrent'), corte: false }),
  CutToScenario: x => ordena(x, { faz: 'mudarDeCena', cena: x.le('NewScenario').cena, descarrega: x.le('UnloadCurrent'), corte: true }),
  GetScenario: x => x.guarda({ cena: x.j.e.cena }),

  SaveGame: x => ordena(x, { faz: 'pedir', pedido: { tipo: 'salvar' } }),
  ExitGame: x => ordena(x, { faz: 'sair', pergunta: x.le('Prompt') }),
  MessageBoxOK: x => ordena(x, { faz: 'pedir', pedido: { tipo: 'mensagem', texto: x.le('Message'), botoes: 'ok' } }),
  MessageBoxYesNo: x => x.guarda(perguntar(x.j, x.le('Message')) ? 6 : 7),
  Trace: nada,
}
