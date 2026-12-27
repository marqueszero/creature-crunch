// Open WebKit (Safari's engine) or installed Chrome.
// Use the project Playwright dependency. Install WebKit with npx playwright install webkit.
// CHROME selects another executable such as Playwright's GPU-enabled chrome-headless-shell. PLACA=nao forces
// CPU rendering in Chrome.
/** Find the test browsers' processes in `ps` output. */
export const NOSSOS = { webkit: /webkit-\d+\/|com\.apple\.WebKit/, chromium: /playwright_chromiumdev_profile|chrome-headless-shell/ }
export async function playwright(motor) {
  const { CHROME, PLACA } = process.env, semTela = /headless-shell/.test(CHROME ?? ''), placa = PLACA === 'nao' ? ['--disable-gpu'] : CHROME ? ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--enable-gpu-rasterization'] : []
  // Use installed Chrome in headless mode because test Chromium defaults to software rendering.
  return (await import('playwright'))[motor].launch(motor !== 'chromium' ? {} : { ...CHROME ? { executablePath: CHROME } : { channel: 'chrome' }, args: [...semTela ? [] : ['--headless=new'], '--mute-audio', ...placa], ignoreDefaultArgs: ['--hide-scrollbars', ...semTela ? [] : ['--headless'], ...PLACA === 'nao' ? [] : ['--disable-gpu']] })
}
