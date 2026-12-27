// A loaded scene has live variables and has run PostLoad. The page manages its media.
import { carregada } from './estado.js'
import { esquecerCena } from './temporizadores.js'

const iniciais = lista => Object.fromEntries(lista.map(v => [v.nome, v.valor]))

export const registrarAventura = j => { j.e.variaveis.aventura = iniciais(j.roteiro.dados.aventura.variaveis) }

export function registrar(j, nome) {
  const { variaveis, atores } = j.roteiro.cena(nome)
  j.e.variaveis.cenas[nome] = {
    cena: { ...iniciais(variaveis), ...j.e.guardadas[nome] },
    atores: Object.fromEntries(atores.map(a => [a.nome, iniciais(a.variaveis)])),
  }
}

/** Unload the scene. Keep only variables the authors marked persistent. */
export function esquecer(j, nome) {
  const { e } = j, valores = e.variaveis.cenas[nome].cena
  e.guardadas[nome] = Object.fromEntries(j.roteiro.cena(nome).variaveis.filter(v => v.guarda).map(v => [v.nome, valores[v.nome]]))
  delete e.variaveis.cenas[nome]
  const dela = origem => !origem.aventura && origem.cena === nome
  e.avisosSom = e.avisosSom.filter(a => !dela(a.origem))
  for (const o of e.som.ondas) if (dela(o.origem)) o.informa = false
  for (const m of Object.values(e.midias)) for (const o of m.esperas) if (o.faz === 'tocarSom' && dela(o.origem)) o.informa = false
  esquecerCena(e, nome)
}

/** Handle LoadScenario inside a routine. */
export function carregar(x, nome) {
  if (carregada(x.j.e, nome)) return
  registrar(x.j, nome)
  for (const dono of x.j.roteiro.respondem(nome, 'PostLoad')) x.chama(dono, 'PostLoad')
}

/** For UnLoadScenario inside a routine, let the scene run its exit handler before unloading. */
export function descarregar(x, nome) {
  const { j } = x
  if (nome === j.e.cena) throw new Error(`descarregar «${nome}», que está na tela`)
  if (!carregada(j.e, nome) || j.saindo.has(nome)) return
  j.saindo.add(nome)
  try { for (const dono of j.roteiro.respondem(nome, 'PreDestroy')) x.chama(dono, 'PreDestroy') } finally { j.saindo.delete(nome) }
  esquecer(j, nome)
}
