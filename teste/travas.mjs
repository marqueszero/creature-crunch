// As travas de 1996 que Pedro Lisboa descreve em github.com/phlisboa/creature-crunch-web, uma a uma, no nosso motor.
//   node teste/travas.mjs        ~10 s; sai com 1 se o jogador ficar preso em alguma (LINGUA=en também)
// Chefe (Foyer): na edição americana falta a pausa final do vídeo dos cachorros da caixa de areia. Piscina: pelo vaso, o
// cursor volta com o Wesley ainda na água; e o salto do trampolim que vem do temporizador não esconde o cursor.
import { criarJogo } from '../motor/jogo.js'
import { abrirPacote, json, PARTIDA_1996 } from './pacote.mjs'

const pacote = abrirPacote(), { semente, cliques } = json(import.meta.dirname, PARTIDA_1996), PRESO = 8000
const atender = j => { for (let p; (p = j.pedido()) && p.tipo !== 'fim';) j.responder(p.tipo === 'salvar' ? true : p.botoes === 'ok' ? 'ok' : 'sim') }
const anda = (j, n = 1) => { while (n-- > 0 && !j.fim()) { j.avancar(); atender(j) } }
const abre = save => { const j = criarJogo(pacote); j.restaurar(save); return j }
const espera = (j, ate, max = PRESO) => { let n = 0; for (; n < max && !ate() && !j.fim(); n++) anda(j); return n < max }
const livre = j => espera(j, () => j.livre())
const cena = j => j.quadro().cena, daCena = j => j.estado().variaveis.cenas[cena(j)].cena
const esquerdo = (x, y) => ({ x, y, botao: 'esquerdo' })
function alvos(j) {
  const v = new Map()
  for (let y = 4; y < 480; y += 10) for (let x = 4; x < 640; x += 10) { const a = j.toca({ x, y }); if (!v.has(a) && j.mover({ x, y })) v.set(a, esquerdo(x, y)) }
  return v
}
const clica = (j, ator) => { livre(j); anda(j, 60); livre(j); const p = alvos(j).get(ator); if (!p) falha(`${cena(j)}: «${ator}» não aceita clique`); else j.ponteiro(p) }
let falhas = 0
const falha = texto => { falhas++; console.error(`TRAVA  ${texto}`) }

// a partida até os pontos de que se precisa
const indice = quem => cliques.findIndex(c => c.quem === quem)
const chefe = indice('Foyer/Wesley/RightClicked'), trampolim = indice('Pool/OL - Diving Board/Clicked'), saves = {}
{
  const j = criarJogo({ ...pacote, semente }); j.iniciar(); atender(j)
  for (const [i, c] of cliques.entries()) {
    espera(j, () => j.estado().quadros >= c.quadro, Infinity)
    if (i === chefe || i === trampolim) saves[i] = JSON.stringify(j.salvar())
    if (i === trampolim) break
    j.ponteiro(c); atender(j)
  }
}

// 1. o chefe: cada item em primeiro e em último lugar, usado assim que o cursor volta, até os créditos
const itens = { CatFood: 'ItemCatFood', HairBall: 'ItemHairBall', BellBall: 'ItemBellBall', FakeMouse: 'ItemFakeMouse', DeadMouse: 'ItemDeadMouse', LitterBox: 'ItemLitterBox', Dish: 'ItemWaterDish', Plant: 'ItemPlant' }
const nomes = Object.keys(itens), wesley = cliques[chefe]
for (let k = 0; k < nomes.length; k++) {
  const ordem = [...nomes.slice(k), ...nomes.slice(0, k)], j = abre(saves[chefe]), { aventura } = j.estado().variaveis
  for (const n of nomes) aventura[itens[n]] = aventura.GotItem
  for (const n of ordem) {
    if (!livre(j) || !espera(j, () => j.livre() && j.toca(wesley) === 'Wesley')) { falha(`chefe, antes de ${n}: quadro ${j.estado().quadros}`); break }
    j.ponteiro(wesley); j.ponteiro(cliques[indice(`Inventory/${n}/Clicked`)])
  }
  clica(j, 'FrontDoor')
  if (!espera(j, () => j.fim(), 20000)) falha(`chefe, na ordem ${ordem.join(', ')}: ficou em ${cena(j)}`)
}
console.log(`chefe: ${nomes.length} ordens jogadas${falhas ? '' : ', todas até os créditos'}`)

// 2. e 3. a piscina: cada alvo, em cada terceiro quadro em que o cursor está à vista com o Wesley ainda a caminho
function janela(nome, j, quadros) {
  let casos = 0
  for (let q = 0; q < quadros; q += 3, anda(j, 3)) {
    if (!j.livre()) continue
    const save = JSON.stringify(j.salvar())
    for (const [ator, p] of alvos(j)) {
      const c = abre(save); casos++
      if (!c.ponteiro(p).rotina) continue
      if (!livre(c)) falha(`${nome}: clique em ${p.x},${p.y} (${ator}) no quadro ${j.estado().quadros}`)
    }
  }
  console.log(`${nome}: ${casos} cliques${falhas ? '' : ', o cursor sempre volta'}`)
}
{
  const j = abre(saves[trampolim])
  j.ponteiro(cliques[trampolim]); livre(j)
  espera(j, () => !daCena(j).OnDivingBoard) // 15 s parado, e ele pula sozinho
  janela('piscina, salto sozinho', j, 260)
}
{
  const j = abre(saves[trampolim])
  for (const [sala, porta] of [['Pool', 'doorway'], ['Bedroom', 'Hall Door'], ['Hall 2', 'upstairs'], ['Hall 3', 'Door3'], ['Bedroom 2', 'DoorBathroom']]) { clica(j, porta); espera(j, () => cena(j) !== sala) }
  clica(j, 'toilet'); clica(j, 'toilet')
  if (!espera(j, () => cena(j) === 'Pool')) falha(`não entrou na piscina pelo vaso: ${cena(j)}`)
  livre(j)
  janela('piscina, pelo vaso', j, 96)
}
if (falhas) process.exitCode = 1
