// Guarda os saves de cada aparelho em `dados/saves/` (ou SAVES=pasta), para o jogo começado num abrir no outro. Só ouve nesta máquina:
// quem fala com a rede de casa é o Caddy (`web/Caddyfile.exemplo`, caminho /saves).
// Um aparelho só escreve os seus; dos outros ele lê. Assim nenhum save apaga o de ninguém.
//   GET /saves?menos=APARELHO    lista, do mais novo ao mais velho, sem o estado do jogo
//   GET | PUT | DELETE /saves/APARELHO/VAGA    vaga: auto, 1, 2, 3
import { createServer } from 'node:http'
import { mkdirSync, readFileSync, readdirSync, renameSync, unlinkSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'

const PASTA = resolve(process.env.SAVES ?? join(import.meta.dirname, '../dados/saves')), PORTA = +(process.env.PORTA ?? 8898)
const MAIOR = 200_000, MAIS_ARQUIVOS = 400
mkdirSync(PASTA, { recursive: true })
const arquivos = () => readdirSync(PASTA).filter(a => /^[a-z0-9]{8,24}\.(auto|[123])\.json$/.test(a))

// O que chega vira texto na tela de outro aparelho: só entra o que tem a forma certa.
function valido(s) {
  return s && Number.isFinite(s.quando) && typeof s.cena === 'string' && s.cena.length < 60 && typeof s.nome === 'string' && s.nome.length < 30
    && typeof s.mini === 'string' && /^data:image\/jpeg;base64,[A-Za-z0-9+/=]*$/.test(s.mini) && s.estado && typeof s.estado === 'object'
}
function lista(menos) {
  return arquivos().flatMap(a => {
    const [aparelho, vaga] = a.split('.')
    if (aparelho === menos) return []
    try { const { quando, cena, nome, mini } = JSON.parse(readFileSync(join(PASTA, a), 'utf8')); return [{ aparelho, vaga, quando, cena, nome, mini }] } catch { return [] }
  }).sort((a, b) => b.quando - a.quando).slice(0, 12)
}

createServer(async (pede, da) => {
  const responde = (codigo, corpo) => { da.writeHead(codigo, { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' }); da.end(corpo ?? '') }
  try {
    const url = new URL(pede.url, 'http://x'), [, raiz, aparelho, vaga, resto] = url.pathname.split('/')
    if (raiz !== 'saves') return responde(404)
    if (!aparelho) return pede.method === 'GET' ? responde(200, JSON.stringify(lista(url.searchParams.get('menos')))) : responde(405)
    const nome = `${aparelho}.${vaga}.json`, arquivo = join(PASTA, nome)
    if (resto !== undefined || !/^[a-z0-9]{8,24}\.(auto|[123])\.json$/.test(nome)) return responde(404)
    if (pede.method === 'GET') { let s; try { s = readFileSync(arquivo, 'utf8') } catch { return responde(404) } return responde(200, s) }
    if (pede.method === 'DELETE') { try { unlinkSync(arquivo) } catch {} return responde(204) }
    if (pede.method !== 'PUT') return responde(405)
    const partes = []; let tamanho = 0
    for await (const p of pede) { if ((tamanho += p.length) > MAIOR) return responde(413); partes.push(p) }
    let s; try { s = JSON.parse(Buffer.concat(partes)) } catch { return responde(400) }
    if (!valido(s)) return responde(400)
    const ja = arquivos(); if (!ja.includes(nome) && ja.length >= MAIS_ARQUIVOS) return responde(507)
    writeFileSync(arquivo + '.novo', JSON.stringify(s)); renameSync(arquivo + '.novo', arquivo)
    responde(204)
  } catch (erro) { console.error(erro); if (!da.headersSent) responde(500) }
}).listen(PORTA, '127.0.0.1', () => console.log(`saves em ${PASTA}, porta ${PORTA}`))
