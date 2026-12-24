// StartTimer: dispara uma vez. Conta só com a cena dele na tela (os da aventura, sempre).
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
/** Anda um quadro e devolve os que venceram. Vencido que não chegou a ser contado volta no quadro seguinte. */
export function avancar(e) {
  const ms = passoMs(e.temporizadores.passos++)
  return e.temporizadores.lista.filter(t => (t.dono.aventura || t.dono.cena === e.cena) && (t.falta -= ms) <= 0)
}
