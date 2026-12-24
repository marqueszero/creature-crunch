// Executa uma rotina do começo ao fim, de uma vez. Contas, variáveis e chamadas acontecem na hora;
// vídeo, som, cursor e troca de cena saem como ordens, na sequência em que o roteiro as deu.
import { comandos } from './comandos.js'
import { numero } from './estado.js'
import { ErroDeRoteiro } from './roteiro.js'

const FUNDO = 16, PASSOS = 100000

/** O que uma rotina pede ao resto do motor. `fecha`: algo aqui tira o cursor do jogador. */
export const saidaNova = () => ({ ordens: [], fecha: false })

const igual = (a, b) => {
  if (a?.video === null || b?.video === null || a?.som === null || b?.som === null) return false
  const objeto = v => typeof v === 'object' && !v.canal
  return objeto(a) || objeto(b) ? JSON.stringify(a) === JSON.stringify(b) : numero(a) === numero(b)
}
const testes = {
  If: x => !!numero(x.le('Test')),
  IfNot: x => !numero(x.le('Test')),
  IfEqual: x => igual(x.le('Test1'), x.le('Test2')),
  IfNotEqual: x => !igual(x.le('Test1'), x.le('Test2')),
  IfGreaterThanOrEqual: x => numero(x.le('Test1')) >= numero(x.le('Test2')),
}

function tabela(j, quadro, ref) {
  const { cenas, aventura } = j.e.variaveis
  switch (ref.de) {
    case 'rotina': return quadro.variaveis
    case 'aventura': return aventura
    case 'cena': return cenas[quadro.dono.cena].cena
    case 'ator': return cenas[quadro.dono.cena].atores[ref.ator]
  }
}
function ler(j, quadro, operando) {
  if (operando === null || typeof operando !== 'object' || !('de' in operando)) return operando
  const v = tabela(j, quadro, operando)?.[operando.nome]
  if (v === undefined) throw new Error(`variável «${operando.nome}» sem valor`)
  return v
}

/** Roda a rotina e devolve o valor do Return, ou undefined. As ordens se juntam em `saida`. */
export function executar(j, dono, nome, argumentos = {}, saida = saidaNova(), fundo = 0) {
  const rotina = j.roteiro.rotina(dono, nome)
  if (!rotina) throw new Error(`rotina «${nome}» não existe em ${JSON.stringify(dono)}`)
  if (fundo > FUNDO) throw new Error(`«${nome}»: mais de ${FUNDO} rotinas umas dentro das outras`)
  j.rastro?.('R', dono, nome)

  const quadro = { dono, variaveis: Object.fromEntries(rotina.locais.map(v => [v.nome, v.valor])) }
  for (const p of rotina.parametros) if (p.nome in argumentos) quadro.variaveis[p.nome] = argumentos[p.nome]

  const blocos = []      // um por If aberto: { vale: o de fora executa, feito: um ramo já executou, aqui: este ramo executa }
  const voltas = []      // índice de cada Repeat aberto
  let passos = 0, i = 0
  const x = {
    j, dono, saida, comando: null,
    le: arg => {
      if (!(arg in (x.comando.args ?? {}))) throw new Error(`falta o argumento ${arg}`)
      return ler(j, quadro, x.comando.args[arg])
    },
    tem: arg => arg in (x.comando.args ?? {}),
    guarda: valor => { const { para } = x.comando; if (para) tabela(j, quadro, para)[para.nome] = valor },
    chama: (outro, rotinaDele, args = {}) => executar(j, outro, rotinaDele, args, saida, fundo + 1),
  }

  for (; i < rotina.comandos.length; i++) {
    const comando = x.comando = rotina.comandos[i]
    if (comando.desligado && !j.gabarito) continue
    if (++passos > PASSOS) throw new ErroDeRoteiro('laço sem fim', dono, nome, i)
    const bloco = blocos.at(-1), vale = bloco ? bloco.vale && bloco.aqui : true
    const { c } = comando
    try {
      if (c === 'EndIf') { blocos.pop(); if (vale || bloco?.vale) j.rastro?.('C', i, c); continue }
      if (c === 'Else') {
        bloco.aqui = !bloco.feito; bloco.feito = true
        if (bloco.vale) j.rastro?.('C', i, c)
        continue
      }
      if (c?.startsWith('ElseIf')) {
        const tenta = bloco.vale && !bloco.feito
        bloco.aqui = tenta && testes[c.slice(4)](x)
        if (tenta) { bloco.feito = bloco.aqui; j.rastro?.('C', i, c, bloco.aqui) }
        continue
      }
      if (c in testes) {
        const aqui = vale && testes[c](x)
        blocos.push({ vale, aqui, feito: aqui })
        if (vale) j.rastro?.('C', i, c, aqui)
        continue
      }
      if (!vale) continue
      if (c === 'Until') {
        const basta = !!numero(x.le('Test'))
        j.rastro?.('C', i, c, basta)
        if (basta) voltas.pop(); else i = voltas.at(-1)
        continue
      }
      j.rastro?.('C', i, c ?? comando.chama)
      if (c === 'Repeat') voltas.push(i)
      else if (c === 'Return') return x.tem('ReturnValue') ? x.le('ReturnValue') : undefined
      else if (comando.chama) {
        const alvo = comando.ator ? { cena: dono.cena, ator: comando.ator, aventura: false }
          : { cena: dono.cena, ator: null, aventura: comando.de === 'aventura' }
        const valor = x.chama(alvo, comando.chama, Object.fromEntries(Object.keys(comando.args ?? {}).map(a => [a, x.le(a)])))
        if (valor !== undefined) x.guarda(valor)
      } else {
        const faz = Object.hasOwn(comandos, c) ? comandos[c] : null
        if (!faz) throw new Error(`comando «${c}» desconhecido`)
        faz(x)
      }
    } catch (erro) {
      if (!(erro instanceof Error) || erro instanceof ErroDeRoteiro) throw erro
      throw Object.assign(new ErroDeRoteiro(erro.message, dono, nome, i), { cause: erro })
    }
  }
}
