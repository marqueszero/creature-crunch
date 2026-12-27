// Overlay the sounds and few changed routines from `idiomas/<lingua>.json` on the base package.
// Share this browser-independent code with Node tests. Keep the base package intact.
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
