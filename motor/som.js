// Sons no ar: cada um é uma onda com começo e fim de ciclo em amostras. O motor não toca nada,
// só sabe quando cada volta acaba. `j.agora` é o instante, em amostras, do que está sendo tratado.
import { amostrasDe, msDe, TAXA } from './tempo.js'

const CHEIO = 65535
const clipe = (j, s) => (s.cena === null ? j.midia.global : j.midia.cenas[s.cena]).sons[s.arquivo][s.clipe]
export const mesmo = (a, b) => a.cena === b.cena && a.arquivo === b.arquivo && a.clipe === b.clipe

export function comecar(j, ordem) {
  const { som } = j.e, { canal, fila, som: qual, origem, informa } = ordem
  const { amostras, taxa } = clipe(j, qual), dura = Math.max(1, Math.round(amostras * TAXA / taxa))
  const base = canal === fila ? j.agora : Math.max(som.caudas[fila], 0)
  const inicio = base + amostrasDe(ordem.atraso), voltas = Math.max(0, ordem.voltas)
  som.caudas[fila] = inicio + dura * voltas  // laço sem fim não empurra o seguinte
  som.ondas.push({ canal, fila, som: qual, origem, informa, inicio, dura, fim: inicio + dura, voltas, restam: voltas, feitas: 0 })
  unir(j)
}

// ---------- o mesmo som sem fim, pedido de novo ----------
// Em 1996 ele soava em dobro, desencontrado (a música do Lab para quem viu a abertura). Aqui quem pede de novo ganha o seu canal,
// que o roteiro espera e para como sempre, mas não soma som: `com` é o canal que ele acompanha, no mesmo ponto da volta.

/** A onda sem fim do mesmo som que começou antes desta, ou vai começar. O gabarito não conhece a regra. */
function guiaDe(j, o) {
  if (j.gabarito || o.voltas) return
  const antes = (a, b) => a.inicio - b.inicio || a.canal - b.canal
  return j.e.som.ondas.filter(g => !g.voltas && !g.com && mesmo(g.som, o.som) && antes(g, o) < 0).sort(antes)[0]
}
/** Quem já começou passa a acompanhar. Marcado para depois ainda não conta: se o outro parar antes, ele toca na hora dele. */
export function unir(j) {
  for (const o of j.e.som.ondas) {
    const guia = !o.com && o.inicio <= j.agora && guiaDe(j, o)
    if (guia) Object.assign(o, { com: guia.canal, inicio: guia.inicio, fim: guia.fim, feitas: guia.feitas })
  }
}
/** Esta onda e as que soam como uma só com ela: parar ou encerrar uma vale para todas. */
export const juntas = (som, onda) => som.ondas.filter(o => (o.com ?? o.canal) === (onda.com ?? onda.canal))

/** Uma volta acabou: true se a onda recomeça. */
export function virarVolta(som, onda) {
  onda.feitas++
  if (onda.voltas !== 0 && (onda.restam === 0 || --onda.restam === 0)) return false
  onda.fim += onda.dura
  som.ondas.push(onda) // quem recomeça vai para o fim da lista
  return true
}

export function fecharLaco(j, fila) {
  const dela = j.e.som.ondas.filter(o => o.fila === fila).sort((a, b) => a.canal - b.canal)
  const onda = dela.find(o => o.inicio <= j.agora) ?? (j.gabarito ? null : dela[0]) // ainda no atraso: toca uma volta e acaba
  if (onda) for (const o of juntas(j.e.som, onda)) o.voltas = 1
}

export function fade(j, ms, { subir, para }) {
  const { fades, volume } = j.e.som, ultimo = fades.at(-1)
  const inicio = Math.max(j.agora, ultimo?.fim ?? j.agora)
  const de = subir ? 0 : ultimo ? (ultimo.para ? CHEIO : ultimo.ate) : volume
  const f = { inicio, fim: inicio + Math.floor((ms * TAXA + 999) / 1000), de, ate: subir ? CHEIO : 0, para: !!para }
  fades.push(f)
  return f
}

/** O que está soando ou marcado para soar, para a página ligar e desligar. */
export function vozes(j) {
  const { ondas, fades, volume } = j.e.som, f = fades[0]
  const fadeNaPagina = f ? { de: f.de / CHEIO, para: f.ate / CHEIO, inicioMs: msDe(f.inicio), fimMs: msDe(f.fim) } : null
  return ondas.filter(o => !o.com && !guiaDe(j, o)).map(o => ({
    id: o.canal, cena: o.som.cena, arquivo: clipe(j, o.som).arquivo, inicioMs: msDe(o.inicio),
    voltas: o.voltas === 0 ? 0 : o.feitas + Math.max(1, o.restam),
    volume: (f ? f.de : volume) / CHEIO, fade: fadeNaPagina,
  }))
}
