// This Cloudflare Worker normally serves from cache backed by the origin. On timeout, error or missing file,
// fall back to a complete static copy in ASSETS. A cold static copy took 27–45 s for the same playthrough
// versus 9 s on the normal path (23 Dec).
// Deploy static files at the site's paths, split each .bin into /partes<path>/<n> and supply bins.js mapping
// each path to [bytes, chunk size, version tag].
import { BINS } from './bins.js' // path → [bytes, chunk size, version tag]
const OFICIAL = 'creaturecrunch.x9kqz.uk', ESPERA = 5000, DESCANSO = 20000 // milliseconds to wait for the origin, then time to use the fallback directly after a failure
const COMUNS = { 'x-content-type-options': 'nosniff', 'referrer-policy': 'no-referrer', 'strict-transport-security': 'max-age=31536000' } // HTML also needs a content policy in _headers. See the Caddy example.
let foraAte = 0
export default {
  async fetch(pedido, env, ctx) {
    ctx.passThroughOnException()
    const u = new URL(pedido.url), prova = u.hostname !== OFICIAL // the test host serves the same build. The `casa=fora` cookie simulates an origin outage.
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
/** Keep the test copy out of search results so only the official site is indexed. */
function semBuscador(r) { const s = new Response(r.body, r); s.headers.set('x-robots-tag', 'noindex'); return s }
/**
 * Return the origin response or null on timeout. Time only the initial response so large transfers on slow
 * connections can finish.
 */
async function daCasa(pedido) {
  const desistir = new AbortController(), prazo = setTimeout(() => desistir.abort(), ESPERA)
  try { return await fetch(pedido, { signal: desistir.signal }) } catch { return null } finally { clearTimeout(prazo) }
}
/**
 * Serve static files directly. Split art files (.bin) because static hosting here lacks range responses and
 * limits files to 25 MB.
 */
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
    } catch (erro) { await writable.abort(erro).catch(() => {}) } // the client detects the short read and resumes from the last byte
  })())
  return new Response(readable, { status: trecho ? 206 : 200, headers: cabeca })
}
