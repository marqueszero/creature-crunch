// Consulta ao roteiro convertido. «Dono» de uma rotina: { cena, ator, aventura }.

/** Erro com o lugar exato do roteiro: cena, rotina e índice do comando. */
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
    /** Quem de uma cena responde a uma fase: atores na ordem do disco, depois a cena. */
    respondem: (nome, fase) => [
      ...(fase === 'PostLoad' ? [] : cena(nome).atores.filter(a => Object.hasOwn(a.rotinas, fase)).map(a => ({ cena: nome, ator: a.nome, aventura: false }))),
      ...(Object.hasOwn(cena(nome).rotinas, fase) ? [{ cena: nome, ator: null, aventura: false }] : []),
    ],
  }
}
const falta = oque => { throw new Error(`${oque} não existe no roteiro`) }
