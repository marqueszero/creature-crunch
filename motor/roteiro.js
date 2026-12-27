// Query the converted script. A routine's scope is { cena, ator, aventura } (scene, actor, adventure).

/** Report the exact script location with scene, routine and command index. */
export class ErroDeRoteiro extends Error {
  constructor(texto, dono, rotina, indice) {
    super(`${dono.aventura ? 'aventura' : dono.cena}${dono.ator ? '/' + dono.ator : ''}/${rotina}, comando ${indice}: ${texto}`)
    Object.assign(this, { name: 'ErroDeRoteiro', cena: dono.cena, ator: dono.ator, rotina, indice })
  }
}

export function abrirRoteiro(dados) {
  const atores = {}
  for (const [nome, cena] of Object.entries(dados.cenas)) atores[nome] = new Map(cena.atores.map(a => [a.nome, a]))
  const cena = nome => dados.cenas[nome] ?? falta(`cena «${nome}»`)
  const ator = (deCena, nome) => atores[deCena]?.get(nome) ?? falta(`ator «${nome}» em ${deCena}`)
  const rotinasDe = dono => dono.aventura ? dados.aventura.rotinas : (dono.ator ? ator(dono.cena, dono.ator) : cena(dono.cena)).rotinas
  return {
    dados, cena, ator,
    rotina: (dono, nome) => Object.hasOwn(rotinasDe(dono), nome) ? rotinasDe(dono)[nome] : null,
    /** Phase handlers run in disc order for actors, then for the scene. */
    respondem: (nome, fase) => [
      ...(fase === 'PostLoad' ? [] : cena(nome).atores.filter(a => Object.hasOwn(a.rotinas, fase)).map(a => ({ cena: nome, ator: a.nome, aventura: false }))),
      ...(Object.hasOwn(cena(nome).rotinas, fase) ? [{ cena: nome, ator: null, aventura: false }] : []),
    ],
  }
}
const falta = oque => { throw new Error(`${oque} não existe no roteiro`) }
