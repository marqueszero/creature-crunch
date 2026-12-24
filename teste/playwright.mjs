// Abre o WebKit (motor do Safari) ou o Chrome instalado, pelo Playwright do package.json (npm install; o WebKit: npx playwright install webkit).
// CHROME=programa usa esse no lugar do instalado (Mac sem Chrome: o chrome-headless-shell do Playwright, com a placa ligada). PLACA=nao: Chrome sem placa de vídeo, tudo no processador.
/** Os processos dos navegadores de teste, na lista do `ps`. */
export const NOSSOS = { webkit: /webkit-\d+\/|com\.apple\.WebKit/, chromium: /playwright_chromiumdev_profile|chrome-headless-shell/ }
export async function playwright(motor) {
  const { CHROME, PLACA } = process.env, semTela = /headless-shell/.test(CHROME ?? ''), placa = PLACA === 'nao' ? ['--disable-gpu'] : CHROME ? ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--enable-gpu-rasterization'] : []
  // O Chrome sem janela é o instalado: o Chromium de teste monta a tela sem a placa de vídeo, se ninguém mandar usá-la.
  return (await import('playwright'))[motor].launch(motor !== 'chromium' ? {} : { ...CHROME ? { executablePath: CHROME } : { channel: 'chrome' }, args: [...semTela ? [] : ['--headless=new'], '--mute-audio', ...placa], ignoreDefaultArgs: ['--hide-scrollbars', ...semTela ? [] : ['--headless'], ...PLACA === 'nao' ? [] : ['--disable-gpu']] })
}
