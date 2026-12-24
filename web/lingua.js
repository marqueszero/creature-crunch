// O pacote em outra língua: o daqui com os sons, e as poucas rotinas, de `idiomas/<lingua>.json` por cima.
// Sem navegador: a página e os testes do Node usam o mesmo. O pacote daqui não muda.
export function vestirLingua({ roteiro, midia }, outra) {
  const m = { ...midia, cenas: { ...midia.cenas }, global: { ...midia.global, sons: { ...midia.global.sons, ...outra.global } } }
  for (const [nome, sons] of Object.entries(outra.cenas)) m.cenas[nome] = { ...midia.cenas[nome], sons: { ...midia.cenas[nome].sons, ...sons } }
  const r = { ...roteiro, cenas: { ...roteiro.cenas } }
  for (const [nome, trocas] of Object.entries(outra.rotinas)) {
    const cena = structuredClone(roteiro.cenas[nome])
    for (const { ator, nome: qual, rotina } of trocas) (ator === null ? cena : cena.atores.find(a => a.nome === ator)).rotinas[qual] = rotina
    r.cenas[nome] = cena
  }
  return { roteiro: r, midia: m }
}
