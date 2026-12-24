// Confere o roteiro inteiro sem jogar: todo comando é conhecido, toda chamada entrega os parâmetros,
// todo vídeo e som citado existe na mídia, e nenhum nome é ambíguo dentro da rotina.
import { comandos } from '../motor/comandos.js'
import { abrirPacote } from './pacote.mjs'

const { roteiro, midia } = abrirPacote()
const fluxo = new Set(['If', 'IfNot', 'IfEqual', 'IfNotEqual', 'IfGreaterThanOrEqual', 'ElseIf', 'ElseIfNot', 'ElseIfEqual', 'ElseIfNotEqual', 'Else', 'EndIf', 'Repeat', 'Until', 'Return'])
const problemas = []
let n = 0

function rotinas(dono, lista, cena) {
  for (const [nome, r] of Object.entries(lista)) {
    const falha = (i, t) => problemas.push(`${dono}/${nome} ${i}: ${t}`)
    const nomes = [...r.parametros, ...r.locais].map(v => v.nome)
    if (new Set(nomes).size !== nomes.length) falha('', 'parâmetro e local com o mesmo nome')
    let abertos = 0
    r.comandos.forEach((c, i) => {
      n++
      if (c.c && !fluxo.has(c.c) && !Object.hasOwn(comandos, c.c)) falha(i, `comando ${c.c}`)
      if (!c.desligado) {
        if (/^If/.test(c.c)) abertos++
        if (c.c === 'EndIf') abertos--
        if (/^Else/.test(c.c) && !abertos) falha(i, 'Else sem If')
      }
      if (c.chama) {
        const alvo = c.ator ? cena.atores.find(a => a.nome === c.ator) : c.de === 'aventura' ? roteiro.aventura : cena
        const quer = alvo.rotinas[c.chama].parametros.map(p => p.nome).sort(), da = Object.keys(c.args ?? {}).sort()
        if (quer.join() !== da.join()) falha(i, `${c.chama} quer (${quer}) e recebe (${da})`)
      }
      for (const a of Object.values(c.args ?? {})) {
        if (a?.video && !midia.cenas[a.video.cena].videos[a.video.arquivo]?.[a.video.secao]) falha(i, `vídeo ${JSON.stringify(a.video)} fora da mídia`)
        if (a?.som && !(a.som.cena ? midia.cenas[a.som.cena] : midia.global).sons[a.som.arquivo]?.[a.som.clipe]) falha(i, `som ${JSON.stringify(a.som)} fora da mídia`)
        if (a && typeof a === 'object' && (('video' in a && !a.video) || ('som' in a && !a.som))) falha(i, `${c.c ?? c.chama} sem mídia`)
      }
    })
    if (abertos) falha('', `${abertos} If sem EndIf`)
  }
}
rotinas('aventura', roteiro.aventura.rotinas)
for (const [nome, c] of Object.entries(roteiro.cenas)) {
  rotinas(nome, c.rotinas, c)
  for (const a of c.atores) rotinas(`${nome}/${a.nome}`, a.rotinas, c)
}
console.log(problemas.join('\n'))
console.log(`${n} comandos, ${problemas.length} observações`)
