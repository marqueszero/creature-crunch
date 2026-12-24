// As duas línguas da página, e qual delas a pessoa vê ao chegar (fora do Brasil, tela e vozes em inglês; no Brasil, em português).
// Vale primeiro a língua que vem no link (/?en, /?pt); depois o que ela já escolheu neste navegador; depois o país, que o Cloudflare diz e o Caddy repassa em `/pais`; sem país, a língua do navegador.
// Entra no <head>, sem `defer`: a página já aparece na língua certa.
self.textos = (() => {
  const T = {
    pt: {
      pausar: 'Pausar', continuar: 'Continuar', salvar: 'Salvar', carregar: 'Carregar', capitulos: 'Capítulos', telaCheia: 'Tela cheia', som: 'Som', lingua: 'Idioma', arte: 'Arte', redesenhada: 'Redesenhada',
      pular: 'Pular abertura', carregando: 'Carregando…', jogar: 'Jogar', doComeco: 'Do começo', sobre: 'Sobre o jogo', dica: 'Botão direito no Wesley abre o inventário. No toque, segure o dedo.', naoCarregou: 'Não carregou',
      qualVaga: 'Salvar em qual vaga?', vaga: 'Vaga', automatico: 'Automático', vazia: 'vazia', voltar: 'Voltar', salvo: n => `Salvo na vaga ${n}.`, naoSalvou: 'Não consegui salvar.', saveVelho: 'Este save não abre nesta versão.',
      deOutro: 'De outro aparelho', anteriores: 'Deixados para trás aqui', anterior: 'Jogo anterior', computador: 'computador', jogouFora: nome => `Você jogou no ${nome} depois daqui: está em Carregar.`, continuarDo: (nome, hora) => `Continuar do ${nome} · ${hora}`,
      naoTrouxe: 'Não consegui buscar o jogo do outro aparelho.', naoTrocouLingua: 'Não consegui trocar o idioma.', trazendoArte: 'Trazendo a arte redesenhada…', naoTrocouArte: 'Não consegui trocar a arte.', sim: 'Sim', nao: 'Não', travou: 'O jogo travou aqui', voltarAoAuto: 'Voltar ao último save automático', recomecar: 'Recomeçar',
    },
    en: {
      pausar: 'Pause', continuar: 'Continue', salvar: 'Save', carregar: 'Load', capitulos: 'Chapters', telaCheia: 'Full screen', som: 'Sound', lingua: 'Language', arte: 'Art', redesenhada: 'Redrawn',
      pular: 'Skip intro', carregando: 'Loading…', jogar: 'Play', doComeco: 'Start over', sobre: 'About the game', dica: 'Right-click Wesley to open the inventory. On a touch screen, press and hold.', naoCarregou: 'It did not load',
      qualVaga: 'Save to which slot?', vaga: 'Slot', automatico: 'Autosave', vazia: 'empty', voltar: 'Back', salvo: n => `Saved to slot ${n}.`, naoSalvou: 'Could not save.', saveVelho: 'This save does not open in this version.',
      deOutro: 'From another device', anteriores: 'Left behind here', anterior: 'Earlier game', computador: 'computer', jogouFora: nome => `You played on your ${nome} after this: it is under Load.`, continuarDo: (nome, hora) => `Continue from ${nome} · ${hora}`,
      naoTrouxe: 'Could not get the game from the other device.', naoTrocouLingua: 'Could not change the language.', trazendoArte: 'Getting the redrawn art…', naoTrocouArte: 'Could not change the art.', sim: 'Yes', nao: 'No', travou: 'The game got stuck here', voltarAoAuto: 'Back to the last autosave', recomecar: 'Start over',
    },
  }
  const CHAVE = 'creature-crunch:voz'
  const guardada = (() => { try { return localStorage.getItem(CHAVE) } catch { return null } })()
  const doPais = pais => pais === 'BR' ? 'pt' : /^[A-Z]{2}$/.test(pais ?? '') && pais !== 'XX' ? 'en' : /^pt\b/i.test(navigator.language) ? 'pt' : 'en'
  const NO_LINK = /([?&])(pt|en)(?=&|$)/, doLink = NO_LINK.exec(location.search ?? '')?.[2] // o link do convite já traz a língua: /?en, /?pt
  let lingua = doLink ?? (guardada in T ? guardada : doPais(self.PAIS))
  const vestir = (qual = lingua) => {
    lingua = qual
    document.documentElement.lang = qual === 'pt' ? 'pt-BR' : 'en'
    for (const e of document.querySelectorAll('[data-t]')) e.textContent = T[qual][e.dataset.t]
    document.querySelector('#sobre a')?.setAttribute('href', qual === 'pt' ? '/sobre' : '/about')
    for (const e of document.querySelectorAll('[data-rotulo]')) e.setAttribute(e.matches('[role=group]') ? 'aria-label' : 'title', T[qual][e.dataset.rotulo])
    for (const e of document.querySelectorAll('[data-voz]')) e.setAttribute('aria-pressed', e.dataset.voz === qual)
  }
  document.documentElement.lang = lingua === 'pt' ? 'pt-BR' : 'en'
  return {
    vestir, get lingua() { return lingua }, get t() { return T[lingua] },
    /** Muda o que um botão diz, nas duas línguas. */
    por(e, chave) { e.dataset.t = chave; e.textContent = T[lingua][chave] },
    lembrar(qual) {
      try { localStorage.setItem(CHAVE, qual) } catch {}
      if (doLink) history.replaceState(null, '', location.pathname + location.search.replace(NO_LINK, '$1').replace(/&&|\?&|[?&]$/g, m => m === '&&' ? '&' : m === '?&' ? '?' : '') + location.hash) // a escolha à mão vale mais que o link
    },
  }
})()
