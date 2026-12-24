// O jogo servido por uma rede de casa de mentira: tantos Mbit/s para tudo junto e tantos ms de ida e volta, com o mesmo cache do Caddy.
// Também dirige um celular de verdade: a página pergunta aqui o que rodar e devolve a resposta, sem inspetor nem cabo.
// Uso solto: node teste/rede.mjs [porta] [--mbit 30] [--ms 15] [--pasta .] [--casa]     --casa deixa a rede de casa alcançar (celular)
// Em outro script: const r = await servirRede({ mbit, ms, pasta, casa }); r.url; r.mbit = 200; await r.pagina.js('…'); r.fechar()
import { ARTE, CAPITULOS, PACOTE_LIDO } from '../conversor/pastas.mjs'
import { createReadStream, readFileSync, statSync } from 'node:fs'
import { execFileSync } from 'node:child_process'
import { mkdtempSync, rmSync } from 'node:fs'
import { createServer } from 'node:http'
import { createSecureServer } from 'node:http2'
import { networkInterfaces, tmpdir } from 'node:os'
import { extname, join, normalize, resolve } from 'node:path'
import { parseArgs } from 'node:util'
import { gzipSync } from 'node:zlib'

const AQUI = resolve(import.meta.dirname, '..')
const TIPO = { '.js': 'text/javascript', '.json': 'application/json', '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.webp': 'image/webp', '.png': 'image/png', '.flac': 'audio/flac' }
const deCasa = ip => /^(::ffff:)?(127|10|192\.168|172\.(1[6-9]|2\d|3[01]))\.|^::1$/.test(ip ?? '')
const CONTROLE = `<script>(async () => { const id = Math.random().toString(36).slice(2); for (;;) { try {
  const r = await fetch('/comando?id=' + id); if (r.status === 410) return; if (r.status !== 200) continue
  const { n, codigo } = await r.json(); let s; try { s = { n, valor: await (0, eval)(codigo) } } catch (e) { s = { n, erro: String(e.stack || e) } }
  await fetch('/resposta', { method: 'POST', body: JSON.stringify(s) }) } catch { await new Promise(ok => setTimeout(ok, 300)) } } })()</script>`

/** Um certificado de mentira, só para o navegador de teste falar HTTP/2 como fala com o Cloudflare: muitos pedidos ao mesmo tempo, num cano só. */
function certificado() {
  const d = mkdtempSync(join(tmpdir(), 'crunch-cert-'))
  try {
    execFileSync('openssl', ['req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-keyout', `${d}/k`, '-out', `${d}/c`, '-days', '2', '-subj', '/CN=127.0.0.1'], { stdio: 'ignore' })
    return { key: readFileSync(`${d}/k`), cert: readFileSync(`${d}/c`), allowHTTP1: true }
  } finally { rmSync(d, { recursive: true }) }
}

/** `h2`: por HTTP/2, como o site público (abrir com ignoreHTTPSErrors). `pasta`: de onde vêm web/ e motor/. Os pacotes são os de dados/. */
export async function servirRede({ porta = 0, mbit = 0, ms = 0, pasta = AQUI, casa = false, h2 = false } = {}) {
  const rede = { mbit, ms, bytes: 0, pedidos: 0 }, fila = []
  // O cano é um só: a cada instante reparte o que coube desde o último entre quem está baixando.
  let antes = performance.now(), credito = 0
  const cano = setInterval(() => {
    const t = performance.now(); credito = Math.min(credito + (t - antes) * rede.mbit * 125, 400e3 + rede.mbit * 1250); antes = t
    for (let parados = 0; fila.length && credito > 0 && parados < fila.length;) {
      const e = fila.shift()
      if (e.r.destroyed) continue // quem pediu desistiu
      if (e.r.stream ? e.r.stream.writableNeedDrain : e.r.writableNeedDrain) { fila.push(e); parados++; continue }
      const b = e.dados.subarray(e.de, e.de + 16384); e.de += b.length; credito -= b.length; rede.bytes += b.length; parados = 0
      if (e.de >= e.dados.length) e.r.end(b); else { e.r.write(b); fila.push(e) }
    }
  }, 2)
  let pergunta = null, n = 0; const abas = [], espera = new Map()
  const servidor = (h2 ? f => createSecureServer(certificado(), f) : createServer)(async (q, r) => {
    if (!deCasa(q.socket.remoteAddress)) return q.socket.destroy()
    const u = new URL(q.url, 'http://x'), c = normalize(decodeURIComponent(u.pathname))
    if (c === '/comando') { // manda a aba aberta por último; as antigas, que o Safari suspende, saem da conversa
      const id = u.searchParams.get('id'); if (!abas.includes(id)) abas.push(id)
      if (id !== abas.at(-1)) return r.writeHead(410).end()
      pergunta?.r.writeHead(204).end(); pergunta = { r }; entregar(); return
    }
    if (c === '/rede') { for (const k of ['mbit', 'ms']) if (u.searchParams.has(k)) rede[k] = +u.searchParams.get(k); return r.writeHead(204).end() }
    if (c === '/rodar' && /127\.0\.0\.1$/.test(q.socket.remoteAddress)) { // só deste Mac: curl --data 'código' http://127.0.0.1:porta/rodar
      let s = ''; for await (const p of q) s += p
      return void rede.pagina.js(s).then(v => r.end(JSON.stringify(v) + '\n'), e => r.writeHead(500).end(e.message + '\n'))
    }
    if (c === '/resposta') { let s = ''; for await (const p of q) s += p; const { n: k, valor, erro } = JSON.parse(s), e = espera.get(k); espera.delete(k); erro ? e?.erro(new Error(erro)) : e?.ok(valor); return r.writeHead(204).end() }
    const f = c === '/' ? join(pasta, 'web/index.html') : /^\/(web|motor)\//.test(c) ? join(pasta, c) : c.startsWith('/pacote/') ? join(PACOTE_LIDO, c.slice(8)) : c.startsWith('/pacote-4k/') ? join(ARTE, c.slice(11)) : c.startsWith('/capitulos/') ? join(CAPITULOS, c.slice(11)) : null
    let s; try { s = f && statSync(f) } catch {}
    rede.pedidos++
    if (rede.ms) await new Promise(ok => setTimeout(ok, rede.ms))
    if (!s?.isFile()) return r.writeHead(c.startsWith('/saves') ? 204 : 404).end()
    const etag = `"${s.mtimeMs.toString(36)}-${s.size.toString(36)}"`, cabeca = { 'content-type': TIPO[extname(f)] ?? 'application/octet-stream', 'cache-control': 'no-cache', etag }
    if (q.headers['if-none-match'] === etag) return r.writeHead(304, cabeca).end()
    if (c === '/' && casa) return r.writeHead(200, { ...cabeca, etag: '"c"' }).end(readFileSync(f, 'utf8').replace('</body>', CONTROLE + '</body>'))
    if (/\.(js|json|css|html)$/.test(f) && /gzip/.test(q.headers['accept-encoding'])) { // como o Caddy
      const dados = gzipSync(readFileSync(f), { level: 5 }); r.writeHead(200, { ...cabeca, 'content-encoding': 'gzip', 'content-length': dados.length })
      return rede.mbit ? void fila.push({ r, dados, de: 0 }) : void r.end(dados)
    }
    const parte = q.headers.range?.match(/^bytes=(\d+)-(\d*)$/), de = parte ? +parte[1] : 0, fim = parte?.[2] ? Math.min(+parte[2], s.size - 1) : s.size - 1 // um pedaço do arquivo, como o Caddy e o Cloudflare
    r.writeHead(parte ? 206 : 200, { ...cabeca, 'content-length': fim - de + 1, ...parte && { 'content-range': `bytes ${de}-${fim}/${s.size}` } })
    if (!rede.mbit || !s.size) return void createReadStream(f, { start: de, end: Math.max(0, fim) }).pipe(r)
    fila.push({ r, dados: readFileSync(f).subarray(de, fim + 1), de: 0 })
  })
  const pendentes = []
  function entregar() { if (pergunta && pendentes.length) { const p = pendentes.shift(), { r } = pergunta; pergunta = null; if (r.destroyed) { pendentes.unshift(p); return } r.writeHead(200, { 'content-type': 'application/json' }).end(JSON.stringify(p)) } }
  await new Promise(ok => servidor.listen(porta, casa ? '0.0.0.0' : '127.0.0.1', ok))
  const ip = casa ? process.env.IP ?? Object.values(networkInterfaces()).flat().find(i => i.family === 'IPv4' && i.address.startsWith('192.168.')).address : '127.0.0.1'
  return Object.assign(rede, {
    url: `http${h2 ? 's' : ''}://${ip}:${servidor.address().port}/`,
    /** Roda na página do celular e devolve o valor. */
    pagina: { js: (codigo, prazo = 60000) => new Promise((ok, erro) => {
      const k = ++n; espera.set(k, { ok, erro }); pendentes.push({ n: k, codigo }); entregar()
      setTimeout(() => { if (espera.delete(k)) { const i = pendentes.findIndex(p => p.n === k); if (i >= 0) pendentes.splice(i, 1); erro(new Error(`a página não respondeu em ${prazo / 1000} s: ${codigo.slice(0, 80)}`)) } }, prazo).unref()
    }) },
    /** A rede cai agora: tudo o que estava vindo morre no meio. */
    cair() { fila.length = 0; servidor.closeAllConnections() },
    fechar() { clearInterval(cano); servidor.close(); servidor.closeAllConnections?.() },
  })
}

if (process.argv[1] === import.meta.filename) {
  const { values: op, positionals: [porta = 8897] } = parseArgs({ allowPositionals: true, options: { mbit: { type: 'string', default: '0' }, ms: { type: 'string', default: '0' }, pasta: { type: 'string', default: AQUI }, casa: { type: 'boolean', default: false } } })
  console.log((await servirRede({ porta: +porta, mbit: +op.mbit, ms: +op.ms, pasta: resolve(op.pasta), casa: op.casa })).url)
}
