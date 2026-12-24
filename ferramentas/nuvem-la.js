// Programa do Cloudflare (Workers) na frente do endereço público. Com o servidor de casa de pé, tudo segue o caminho comum (a memória do Cloudflare e, atrás dela, o servidor).
// Se ele não responde, erra ou não tem o arquivo, quem responde é a cópia completa guardada junto com este programa (arquivos estáticos do Workers, em ASSETS).
// A cópia não vai na frente porque o arquivo parado do Cloudflare é lento quando ninguém o pediu há pouco (medido: a mesma partida em 27 a 45 s, contra 9 s pelo caminho comum).
// O envio não está neste repositório. Ele precisa pôr: os arquivos nos mesmos caminhos do site; cada .bin em pedaços, /partes<caminho>/<n>; e bins.js, com { caminho: [bytes, tamanho do pedaço, carimbo] }.
import { BINS } from './bins.js' // caminho: [bytes, tamanho da parte, carimbo]
const OFICIAL = 'creaturecrunch.x9kqz.uk', ESPERA = 5000, DESCANSO = 20000 // ms: quanto se espera a casa começar a responder; quanto tempo se vai direto à cópia depois de ela falhar
const COMUNS = { 'x-content-type-options': 'nosniff', 'referrer-policy': 'no-referrer', 'strict-transport-security': 'max-age=31536000' } // a página leva mais (a política de conteúdo de web/Caddyfile.exemplo), num arquivo _headers
let foraAte = 0
export default {
  async fetch(pedido, env, ctx) {
    ctx.passThroughOnException()
    const u = new URL(pedido.url), prova = u.hostname !== OFICIAL // o endereço de prova joga a mesma versão; com o cookie `casa=fora`, finge que a casa caiu
    if (u.protocol === 'http:') return Response.redirect(Object.assign(new URL(u), { protocol: 'https:' }), 301)
    if (u.pathname === '/pais') return new Response(`self.PAIS="${pedido.cf?.country ?? ''}"`, { headers: { ...COMUNS, 'content-type': 'text/javascript; charset=utf-8', 'cache-control': 'no-store' } })
    if (!['GET', 'HEAD'].includes(pedido.method)) return new Response(null, { status: 405, headers: COMUNS })
    const caiu = prova && /casa=fora/.test(pedido.headers.get('cookie') ?? '')
    let r = caiu || Date.now() < foraAte ? null : await daCasa(prova ? new Request(Object.assign(new URL(u), { hostname: OFICIAL }), pedido) : pedido)
    if (r?.ok || r && r.status < 500 && r.status !== 404) return prova ? semBuscador(r) : r
    if (!caiu && (!r || r.status >= 500)) foraAte = Date.now() + DESCANSO
    const c = await daCopia(pedido, u, env, ctx)
    return prova ? semBuscador(c.status === 404 && r ? r : c) : c.status === 404 && r ? r : c
  },
}
/** O endereço de prova é o mesmo jogo: só o oficial aparece nos buscadores. */
function semBuscador(r) { const s = new Response(r.body, r); s.headers.set('x-robots-tag', 'noindex'); return s }
/** A resposta da casa, ou null se ela não começou a responder a tempo. O prazo vale só até o começo: arquivo grande em rede lenta não é cortado. */
async function daCasa(pedido) {
  const desistir = new AbortController(), prazo = setTimeout(() => desistir.abort(), ESPERA)
  try { return await fetch(pedido, { signal: desistir.signal }) } catch { return null } finally { clearTimeout(prazo) }
}
/** Arquivo parado sai direto; desenho (`.bin`) mora em partes, porque o Cloudflare não manda trecho de arquivo parado nem aceita um acima de 25 MB. */
async function daCopia(pedido, u, env, ctx) {
  const [n, PARTE, marca] = BINS[u.pathname] ?? []
  if (!n) return env.ASSETS.fetch(pedido)
  const etag = `"${marca}"`, guarda = u.searchParams.has('v') ? 'public, max-age=31536000, immutable' : 'no-cache'
  if (pedido.headers.get('if-none-match')?.includes(etag)) return new Response(null, { status: 304, headers: { ...COMUNS, etag, 'cache-control': guarda } })
  let de = 0, ate = n - 1
  const r = /^bytes=(\d*)-(\d*)$/.exec([null, etag].includes(pedido.headers.get('if-range')) ? pedido.headers.get('range') ?? '' : ''), trecho = r && (r[1] || r[2])
  if (trecho) { if (r[1]) { de = +r[1]; if (r[2]) ate = Math.min(ate, +r[2]) } else de = Math.max(0, n - r[2]) }
  if (de > ate) return new Response(null, { status: 416, headers: { ...COMUNS, 'content-range': `bytes */${n}` } })
  const cabeca = { ...COMUNS, 'content-type': 'application/octet-stream', 'accept-ranges': 'bytes', 'cache-control': guarda, etag, ...trecho && { 'content-range': `bytes ${de}-${ate}/${n}` } }
  if (pedido.method === 'HEAD') return new Response(null, { headers: { ...cabeca, 'content-length': String(ate - de + 1) } })
  const pegar = async k => { const p = await env.ASSETS.fetch(new URL(`/partes${u.pathname}/${k}`, u)); if (!p.ok) throw new Error(`parte ${k}: ${p.status}`); return p }
  const k0 = Math.floor(de / PARTE), k1 = Math.floor(ate / PARTE), vindo = [], adiantar = k => { for (let j = k0 + vindo.length; j <= Math.min(k + 4, k1); j++) { vindo.push(pegar(j)); vindo.at(-1).catch(() => {}) } }
  adiantar(k0); await vindo[0]
  const { readable, writable } = new FixedLengthStream(ate - de + 1)
  ctx.waitUntil((async () => {
    try {
      for (let k = k0; k <= k1; k++) {
        adiantar(k)
        const p = await vindo[k - k0], a = Math.max(0, de - k * PARTE), b = Math.min(PARTE, ate + 1 - k * PARTE)
        if (a === 0 && (b === PARTE || ate === n - 1)) { await p.body.pipeTo(writable, { preventClose: true }); continue }
        const w = writable.getWriter(); await w.write(new Uint8Array(await p.arrayBuffer(), a, b - a)); w.releaseLock()
      }
      await writable.close()
    } catch (erro) { await writable.abort(erro).catch(() => {}) } // a página vê que faltou e pede de onde parou
  })())
  return new Response(readable, { status: trecho ? 206 : 200, headers: cabeca })
}
