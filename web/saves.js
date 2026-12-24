// Os saves moram neste navegador; uma cópia vai ao servidor de saves (servidor/saves.mjs), se houver, para outro aparelho continuar dali.
// Sem ele, tudo segue valendo aqui.
const chave = vaga => `creature-crunch:${vaga}`

export function criarSaves(rede) {
  const meu = (() => {
    try {
      let id = localStorage.getItem(chave('aparelho'))
      if (!id) localStorage.setItem(chave('aparelho'), id = Array.from(crypto.getRandomValues(new Uint8Array(8)), b => b.toString(16).padStart(2, '0')).join(''))
      return id
    } catch { return null }
  })()
  const a = navigator.userAgent
  const nome = /iPhone/.test(a) ? 'iPhone' : /iPad/.test(a) || (/Macintosh/.test(a) && navigator.maxTouchPoints > 1) ? 'iPad' : /Android/.test(a) ? 'Android' : /Macintosh/.test(a) ? 'Mac' : 'computador'
  const pedir = (caminho, opcoes = {}) => rede && meu ? fetch(`/saves${caminho}`, { signal: AbortSignal.timeout(1500), ...opcoes }).catch(() => null) : Promise.resolve(null)

  const ler = vaga => { try { return JSON.parse(localStorage.getItem(chave(vaga))) } catch { return null } }
  // keepalive: a cópia chega mesmo se a página estiver fechando (o navegador aceita até 64 KB; o save tem uns 25).
  const enviar = (vaga, save, fechando) => pedir(`/${meu}/${vaga}`, { method: 'PUT', keepalive: fechando, body: JSON.stringify({ ...save, nome }) })
  for (const vaga of ['auto', '1', '2', '3']) { const s = ler(vaga); if (s) enviar(vaga, s, false) } // o que foi salvo sem o servidor por perto

  return {
    ler,
    guardar(vaga, save) {
      localStorage.setItem(chave(vaga), JSON.stringify(save))
      if (vaga !== 'passeio') enviar(vaga, save, true) // o passeio pelos capítulos é só daqui
    },
    apagar(vaga) { localStorage.removeItem(chave(vaga)); pedir(`/${meu}/${vaga}`, { method: 'DELETE', keepalive: true }) },
    // O automático vai ser trocado por outro jogo: o daqui sai da frente, mas não some. Ficam os três últimos.
    preservar() {
      const s = ler('auto')
      if (!s || /^(Intro|Titles)/.test(s.cena)) return
      localStorage.setItem(chave('antes'), JSON.stringify([s, ...(ler('antes') ?? []).filter(v => v.quando !== s.quando)].slice(0, 3)))
    },
    async dosOutros() { const r = await pedir(`?menos=${meu}`); return r?.ok ? r.json().catch(() => []) : [] },
    async trazer({ aparelho, vaga }) { const r = await pedir(`/${aparelho}/${vaga}`); return r?.ok ? r.json().catch(() => null) : null },
  }
}
