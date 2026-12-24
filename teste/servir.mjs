// Serve a página, o motor e o que o conversor pôs em dados/. Só esta máquina alcança.
// Uso: node teste/servir.mjs [porta 8899]     ARTE=pasta da arte redesenhada, se não for dados/pacote-4k (sem ela, o jogo abre com a de 1996); CAPITULOS=pasta dos capítulos; PAIS=US faz de conta que a visita vem de lá
import { ARTE, CAPITULOS, PACOTE_LIDO } from '../conversor/pastas.mjs'
import { createReadStream, statSync } from 'node:fs'
import { createServer } from 'node:http'
import { extname, join, normalize } from 'node:path'
const raiz = join(import.meta.dirname, '..')
const TIPO = { '.js': 'text/javascript', '.json': 'application/json', '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.webp': 'image/webp', '.png': 'image/png', '.wav': 'audio/wav', '.m4a': 'audio/mp4' }
createServer((q, r) => {
  const c = normalize(decodeURIComponent(new URL(q.url, 'http://x').pathname))
  const f = c === '/' ? join(raiz, 'web/index.html') : ['/about', '/sobre'].includes(c) ? join(raiz, `web${c}.html`) : c.startsWith('/pacote-4k/') ? join(ARTE, c.slice(11)) : c.startsWith('/capitulos/') ? join(CAPITULOS, c.slice(11)) : c.startsWith('/pacote/') ? join(PACOTE_LIDO, c.slice(8)) : /^\/(web|motor)\//.test(c) ? join(raiz, c) : null
  if (c === '/pais') { r.writeHead(200, { 'content-type': 'text/javascript', 'cache-control': 'no-store' }).end(`self.PAIS="${process.env.PAIS ?? ''}"`); return }
  let s; try { s = f && statSync(f) } catch {}
  if (!s?.isFile()) { r.writeHead(c.startsWith('/saves') ? 204 : 404).end(); return }
  r.writeHead(200, { 'content-type': TIPO[extname(f)] ?? 'application/octet-stream', 'content-length': s.size, 'cache-control': 'no-store' }); createReadStream(f).pipe(r)
}).listen(+(process.argv[2] ?? 8899), '127.0.0.1', function () { console.log(`http://127.0.0.1:${this.address().port}/`) })
