// StartTimer fires once. Scene timers run only while visible. Adventure timers always run.
import { passoMs } from './tempo.js'

export function ligar(e, dono, segundos) {
  const id = ++e.temporizadores.proximo
  e.temporizadores.lista.push({ id, dono, falta: segundos * 1000 })
  return id
}
export function desligar(e, id) {
  const antes = e.temporizadores.lista.length
  e.temporizadores.lista = e.temporizadores.lista.filter(t => t.id !== id)
  return e.temporizadores.lista.length < antes
}
export function esquecerCena(e, cena) {
  e.temporizadores.lista = e.temporizadores.lista.filter(t => t.dono.aventura || t.dono.cena !== cena)
}
/** Advance a frame and return expired timers. Retry any missed notifications next frame. */
export function avancar(e) {
  const ms = passoMs(e.temporizadores.passos++)
  return e.temporizadores.lista.filter(t => (t.dono.aventura || t.dono.cena === e.cena) && (t.falta -= ms) <= 0)
}
