// Track sounds as waves with cycle boundaries in samples. The engine tracks loop endings while the page plays
// audio. `j.agora` is the current event time in samples.
import { amostrasDe, msDe, TAXA } from './tempo.js'

const CHEIO = 65535
const clipe = (j, s) => (s.cena === null ? j.midia.global : j.midia.cenas[s.cena]).sons[s.arquivo][s.clipe]
export const mesmo = (a, b) => a.cena === b.cena && a.arquivo === b.arquivo && a.clipe === b.clipe

export function comecar(j, ordem) {
  const { som } = j.e, { canal, fila, som: qual, origem, informa } = ordem
  const { amostras, taxa } = clipe(j, qual), dura = Math.max(1, Math.round(amostras * TAXA / taxa))
  const base = canal === fila ? j.agora : Math.max(som.caudas[fila], 0)
  const inicio = base + amostrasDe(ordem.atraso), voltas = Math.max(0, ordem.voltas)
  som.caudas[fila] = inicio + dura * voltas  // an infinite loop never advances to the next sound
  som.ondas.push({ canal, fila, som: qual, origem, informa, inicio, dura, fim: inicio + dura, voltas, restam: voltas, feitas: 0 })
  unir(j)
}

// ---------- repeated requests for an infinite loop ----------
// In 1996 identical loops could play twice out of sync, as with Lab music after the intro. Give each request
// a channel the script can wait on or stop without adding a second audio stream. `com` points to the channel
// it follows at the same loop position.

/**
 * Find another infinite wave of the same sound that started earlier or is about to
 * start. Skip in reference mode.
 */
function guiaDe(j, o) {
  if (j.gabarito || o.voltas) return
  const antes = (a, b) => a.inicio - b.inicio || a.canal - b.canal
  return j.e.som.ondas.filter(g => !g.voltas && !g.com && mesmo(g.som, o.som) && antes(g, o) < 0).sort(antes)[0]
}
/** Link waves once started. A scheduled wave may still play on its own if the other stops before its start time. */
export function unir(j) {
  for (const o of j.e.som.ondas) {
    const guia = !o.com && o.inicio <= j.agora && guiaDe(j, o)
    if (guia) Object.assign(o, { com: guia.canal, inicio: guia.inicio, fim: guia.fim, feitas: guia.feitas })
  }
}
/** Group waves sharing playback so stopping or ending one applies to all. */
export const juntas = (som, onda) => som.ondas.filter(o => (o.com ?? o.canal) === (onda.com ?? onda.canal))

/** A cycle ended. Return true if the wave restarts. */
export function virarVolta(som, onda) {
  onda.feitas++
  if (onda.voltas !== 0 && (onda.restam === 0 || --onda.restam === 0)) return false
  onda.fim += onda.dura
  som.ondas.push(onda) // move restarted waves to the end of the list
  return true
}

export function fecharLaco(j, fila) {
  const dela = j.e.som.ondas.filter(o => o.fila === fila).sort((a, b) => a.canal - b.canal)
  const onda = dela.find(o => o.inicio <= j.agora) ?? (j.gabarito ? null : dela[0]) // still delayed. Play one cycle and stop.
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

/** Expose active and scheduled sounds so the page can start and stop playback. */
export function vozes(j) {
  const { ondas, fades, volume } = j.e.som, f = fades[0]
  const fadeNaPagina = f ? { de: f.de / CHEIO, para: f.ate / CHEIO, inicioMs: msDe(f.inicio), fimMs: msDe(f.fim) } : null
  return ondas.filter(o => !o.com && !guiaDe(j, o)).map(o => ({
    id: o.canal, cena: o.som.cena, arquivo: clipe(j, o.som).arquivo, inicioMs: msDe(o.inicio),
    voltas: o.voltas === 0 ? 0 : o.feitas + Math.max(1, o.restam),
    volume: (f ? f.de : volume) / CHEIO, fade: fadeNaPagina,
  }))
}
