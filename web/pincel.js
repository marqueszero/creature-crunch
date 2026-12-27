// Render the supplied sprites in order. In Chrome, composite into an offscreen WebGL buffer and copy the
// finished region to a regular canvas.
// Chrome's standard drawing path held up to 400 MB of closed images on the GPU until the screen stopped
// changing. WebGL releases each promptly and keeps just the GPU copy, at an extra 0.3 ms of GPU time per
// frame (23 Dec). Passing GPU-backed images directly to the standard renderer stalled
// for up to 300 ms per image.
// Keep the stage on a regular canvas because browsers downscale WebGL differently. teste/igual.mjs verifies
// pixel equality. Safari rounds some WebGL pixels one level differently and already releases closed images.
// Use standard drawing there and in browsers without GPU support.
const VERTICE = `#version 300 es
uniform vec4 lugar; uniform vec2 pontos; out vec2 onde;
void main() { vec2 q = vec2(gl_VertexID & 1, gl_VertexID >> 1), z = (lugar.xy + q * lugar.zw) / vec2(LADO) * 2. - 1.; onde = q * pontos; gl_Position = vec4(z.x, -z.y, 0, 1); }`
const PONTO = `#version 300 es
precision highp float; uniform sampler2D imagem; uniform bool liso; uniform vec2 pontos; in vec2 onde; out vec4 cor;
void main() { cor = liso ? texture(imagem, onde / pontos) : texelFetch(imagem, ivec2(onde), 0); }`
const BANCADA = [1440, 1080] // one quarter of the large stage takes 6 MB. Split larger regions into tiles.
const RECORTES = 4e6 // GPU pixel budget for original sprites (16 MB)

/** `perdeu` signals a lost GPU context. Invalidate all open images. */
export function criarPincel(palco, perdeu) {
  const tela = palco.getContext('2d', { alpha: false }), simples = comum(palco, tela); let atual = simples
  return {
    get gl() { return atual !== simples },
    /**
     * Set up the buffer after the title screen is ready and before decoding the first image. Slow phones can
     * take tenths of a second.
     */
    preparar() { if (atual === simples && /Chrom(e|ium)\//.test(navigator.userAgent)) try { atual = emGl(tela, () => { atual = simples; perdeu() }) ?? simples } catch (erro) { console.warn(erro) } },
    /** Wrap a newly decoded image for the renderer as { width, height, close }. */
    guardar: i => atual.guardar(i),
    comecar(suave) { atual.comecar(suave) },
    /** Until `fechar` (finish), update only this region, starting from black. */
    abrir(x, y, w, h) { atual.abrir(x, y, w, h) },
    imagem(i, x, y) { atual.imagem(i, x, y) },
    pedaco(...a) { atual.pedaco(...a) },
    fechar() { atual.fechar() },
  }
}

function comum(palco, tela) {
  let tudo = false
  return {
    guardar: i => i,
    comecar(suave) { tela.imageSmoothingEnabled = suave },
    abrir(x, y, w, h) {
      tudo = w === palco.width && h === palco.height
      if (!tudo) { tela.save(); tela.beginPath(); tela.rect(x, y, w, h); tela.clip() }
      tela.fillStyle = '#000'; tela.fillRect(x, y, w, h)
    },
    imagem(i, x, y) { tela.drawImage(i, x, y) },
    pedaco(folha, sx, sy, w, h, X, Y, W, H) { tela.drawImage(folha, sx, sy, w, h, X, Y, W, H) },
    fechar() { if (!tudo) tela.restore() },
  }
}

function emGl(tela, perdeu) {
  const [L, A] = BANCADA, bancada = new OffscreenCanvas(L, A)
  const g = bancada.getContext('webgl2', { alpha: false, antialias: false, depth: false, stencil: false, failIfMajorPerformanceCaveat: true })
  if (!g) return null
  // Chrome can silently run WebGL on the CPU without hardware acceleration. That was three times slower than
  // standard drawing (23 Dec).
  const nome = g.getExtension('WEBGL_debug_renderer_info') ? g.getParameter(0x9246) : g.getParameter(g.RENDERER)
  if (/swiftshader|llvmpipe|softpipe|software|basic render/i.test(nome) || g.getParameter(g.MAX_TEXTURE_SIZE) < 4096) { g.getExtension('WEBGL_lose_context')?.loseContext(); return null }
  const p = g.createProgram()
  for (const [tipo, texto] of [[g.VERTEX_SHADER, VERTICE.replace('LADO', `${L}, ${A}`)], [g.FRAGMENT_SHADER, PONTO]]) { const s = g.createShader(tipo); g.shaderSource(s, texto); g.compileShader(s); g.attachShader(p, s) }
  g.linkProgram(p); if (!g.getProgramParameter(p, g.LINK_STATUS)) return null
  g.useProgram(p); const u = Object.fromEntries(['lugar', 'pontos', 'liso'].map(k => [k, g.getUniformLocation(p, k)]))
  g.viewport(0, 0, L, A); g.disable(g.DITHER); g.enable(g.SCISSOR_TEST); g.enable(g.BLEND); g.blendFunc(g.ONE, g.ONE_MINUS_SRC_ALPHA); g.clearColor(0, 0, 0, 1); g.pixelStorei(g.UNPACK_COLORSPACE_CONVERSION_WEBGL, g.NONE)
  bancada.addEventListener('webglcontextlost', perdeu) // use standard drawing from here on
  const recortes = new Map(), nomes = new WeakMap(); let n = 0, usados = 0, liso = false, area = null, fila = []
  function textura(i, sx, sy, w, h) {
    const t = g.createTexture(); g.bindTexture(g.TEXTURE_2D, t); g.texStorage2D(g.TEXTURE_2D, 1, g.RGBA8, w, h)
    g.pixelStorei(g.UNPACK_SKIP_PIXELS, sx); g.pixelStorei(g.UNPACK_SKIP_ROWS, sy); g.texSubImage2D(g.TEXTURE_2D, 0, 0, 0, w, h, g.RGBA, g.UNSIGNED_BYTE, i)
    for (const k of [g.TEXTURE_WRAP_S, g.TEXTURE_WRAP_T]) g.texParameteri(g.TEXTURE_2D, k, g.CLAMP_TO_EDGE)
    for (const k of [g.TEXTURE_MIN_FILTER, g.TEXTURE_MAG_FILTER]) g.texParameteri(g.TEXTURE_2D, k, g.LINEAR)
    return t
  }
  return {
    /** Upload the image to the GPU and release the page copy. */
    guardar(i) { const { width, height } = i, t = textura(i, 0, 0, width, height); i.close(); return { textura: t, width, height, close: () => g.deleteTexture(t) } },
    comecar(suave) { liso = suave },
    abrir(...a) { area = a; fila = [] },
    imagem(i, x, y) { fila.push([i.textura, i.width, i.height, x, y, i.width, i.height, 0]) },
    /** Upload only the visible sprite from a 1996 sheet. */
    pedaco(folha, sx, sy, w, h, X, Y, W, H) {
      if (!nomes.has(folha)) nomes.set(folha, ++n)
      const chave = `${nomes.get(folha)}/${sx},${sy},${w},${h}`; let r = recortes.get(chave)
      if (r) recortes.delete(chave); else { r = { t: textura(folha, sx, sy, w, h), pontos: w * h }; usados += r.pontos }
      recortes.set(chave, r) // least to most recently used
      fila.push([r.t, w, h, X, Y, W, H, liso ? 1 : 0])
    },
    fechar() {
      const [x0, y0, w0, h0] = area
      for (let y = y0; y < y0 + h0; y += A) for (let x = x0; x < x0 + w0; x += L) {
        const w = Math.min(L, x0 + w0 - x), h = Math.min(A, y0 + h0 - y)
        g.scissor(0, A - h, w, h); g.clear(g.COLOR_BUFFER_BIT)
        for (const [t, pw, ph, X, Y, W, H, suave] of fila) if (X < x + w && Y < y + h && X + W > x && Y + H > y) {
          g.bindTexture(g.TEXTURE_2D, t); g.uniform4f(u.lugar, X - x, Y - y, W, H); g.uniform2f(u.pontos, pw, ph); g.uniform1i(u.liso, suave); g.drawArrays(g.TRIANGLE_STRIP, 0, 4)
        }
        tela.drawImage(bancada, 0, 0, w, h, x, y, w, h)
      }
      fila = []
      for (const [k, v] of recortes) { if (usados <= RECORTES) break; g.deleteTexture(v.t); recortes.delete(k); usados -= v.pontos }
    },
  }
}
