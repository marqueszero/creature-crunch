// O estado inteiro do jogo é este objeto, só com dados que o JSON guarda. Nada do jogo mora fora dele.
export const VERSAO = 1

export const estadoNovo = semente => ({
  versao: VERSAO,
  quadros: 0,
  sorteio: semente >>> 0,
  cena: null,                                       // a que está na tela
  cursorDevido: false,                              // houve clique ou troca de cena: a volta do cursor vira IdleInform
  variaveis: { aventura: {}, cenas: {} },           // cenas: só as carregadas; { cena: {}, atores: {} }
  guardadas: {},                                    // cena → variáveis que atravessam a descarga
  presoHa: 0,                                       // quadros seguidos numa espera sem saída (socorro.js)
  proximoCanal: 0,
  canais: { video: [], som: [] },                   // número do canal → id de quem o ocupa
  fases: {},                                        // id da fila → 'espera' | 'ativa'; quem não está aqui acabou
  midias: {},                                       // cena → vídeos, ordens à espera e cursores
  som: { ondas: [], caudas: {}, fixas: {}, fades: [], volume: 65535 },
  avisosSom: [],                                    // sons com aviso que acabaram e ainda não foram contados ao roteiro
  temporizadores: { proximo: 0, passos: 0, lista: [] },
  pedidos: [],                                      // o que a página precisa mostrar ou perguntar
  pergunta: null,                                   // tecla suspensa até a resposta: { codigo, respostas, texto }
})

export const midiaNova = () => ({
  videos: [],                                       // na ordem em que começaram
  reservas: {},                                     // fila entre um vídeo e o seguinte: guarda a camada
  esperas: [],                                      // ordens dadas que ainda dependem de um canal
  avisos: [],                                       // pausas e fins de vídeo ainda não contados ao roteiro
  cursorVisivel: false, cursor: 0, cursores: {},
})

export const copia = v => JSON.parse(JSON.stringify(v))
export const carregada = (e, cena) => cena in e.variaveis.cenas
/** Número pelo qual o roteiro enxerga um valor: canal vira o número dele, lógico vira 0 ou 1. */
export const numero = v => typeof v === 'object' && v?.canal ? v.numero : Number(v)

/** Gerador do MSVCRT com a escala do original, inclusive o fim + 1 quando o sorteio dá 32767. */
export function sortear(e, de, ate) {
  if (!(de >= 0 && de <= ate && ate <= 32767)) throw new Error(`sorteio de ${de} a ${ate}`)
  e.sorteio = (Math.imul(e.sorteio, 214013) + 2531011) >>> 0
  return de + Math.floor((ate - de + 1) * ((e.sorteio >>> 16) & 32767) / 32767)
}
