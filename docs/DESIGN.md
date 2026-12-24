# Design

[Back to the README](../README.md) · [How it works](HOW-IT-WORKS.md), for a shorter explanation

The 1996 disc becomes a package of ordinary files. A small engine with no screen runs the script at 24 frames per second. A page draws, plays sound and receives the mouse. It is plain JavaScript in modules, with no dependencies and no build step: the same engine runs in the browser and in Node, where it is compared with the reference.

```
1996 disc ──► conversor/ ──► pacote/ (media + roteiro.json) ──► motor/ (rules) ──► web/ (screen, sound, mouse)
                                                                  └─► teste/ (compares with the old engine)
```

File names, fields and functions are in Portuguese, as in the code. "The reference" is the old engine, from the [first attempt](HISTORY.md), described under [Checking](#checking).

## Rules that do not change

- Game coordinates are always 640 × 480. Enlarging is the page's job. The 4K art changes the drawing and `escala` (scale), never a rule.
- No rule in the engine mentions a scene or a character by name. If a scene goes wrong, the mistake is in a command.
- The engine knows nothing about browsers, clocks or files. Time enters through `avancar()`, one frame per call. Random choices use a seed kept in the state.
- A command the engine does not know stops with an error that gives the scene, routine and index. Nothing is skipped silently.
- The whole state is one JSON (`salvar`/`restaurar`, save and restore).

## Package (the contract between the parts)

In this repository the package is in `jogo/pacote/`.

```
roteiro.json                 { inicial: "<scene>", … } scenes, actors, variables, routines and commands (only what the engine uses)
midia.json                   every scene, without pixels: { cenas: { "<Scene name>": Midia }, global: { sons } }
cenas/<folder>/fundo.webp    RGB background, lossless
cenas/<folder>/a0.webp …     sheets of drawings, lossless, up to 4096 × 4096, with transparency
cenas/<folder>/mascara.bin   1 bit per pixel of each drawing, for the click
cenas/<folder>/som/*.flac    one file per clip
global/som/*.flac            the 113 clips that belong to the whole adventure
cursores.json, capa.png      the 10 original cursors and the original cover
```

`Midia`:

```
{ pasta, largura, altura, fundo, folhas: ["a0.webp"],
  desenhos: [[sheet, sx, sy, w, h, x, y, posMascara]],      // x, y = place on the 640 × 480 stage
  videos: { "<FILE IN CAPITALS>": [ { quadros, bandeiras: [[frame, value]], faixas: [ [[drawing | -1, duration], …] ] } ] },
  sons:   { "<FILE IN CAPITALS>": [ { arquivo, taxa, amostras } ] } }
```

The key in `videos` and `sons` is the name of the original file without its extension. The index in the list is the section or the clip, in the order of the disc. `faixas` (layers) are in the order of the disc: the first is the one in front, so drawing goes from the last to the first and the click checks from the first to the last. The durations of each layer always add up to `quadros` (frames). A layer that is shorter on the disc holds its last drawing (the old engine erased it, and was wrong in 226 sections). `x` and `y` can go past the edge: the drawing comes whole. `arquivo` already includes `som/`. `mascara.bin`: rows aligned to the byte, highest bit on the left, starting at `posMascara`.

`roteiro.json` (made by `conversor/roteiro.mjs`, one command per line):

```
{ nome, inicial, aventura: { variaveis, rotinas },
  cenas: { "<Name>": { fundo, variaveis, rotinas, toques, atores: [{ nome, z, retangulo | null, variaveis, rotinas }] } } }
variable   { nome, tipo, valor, guarda?: true }              // guarda = survives when the scene is unloaded
routine    { parametros: [{ nome, tipo }], locais: [variable], comandos }
command    { c: "PlayVideo", para?, args?, desligado?: true }   // switched off by the authors: the original skips it
call       { chama: "<Routine>", ator: "<Actor>" | de: "cena" | "aventura", para?, args? }
reference  { de: "rotina" | "cena" | "aventura" | "ator", ator?, nome }
value      number, boolean, text, { ponto }, { ator }, { cena }, { video: { cena, ator, arquivo, secao } }, { som: { cena | null, arquivo, clipe } }
toques     { "<FILE>": { "<section>": [[firstFrame, frames, [left, top, right, bottom] | null], …] } }   // click area when it is not the drawing itself
```

### Another language

`node conversor/idioma.mjs --disco <American ADVENTURE[CRUNCH]>` compares the two editions and writes only what changes: `idiomas/en.json` and 636 clips in `som/en/`, next to the Brazilian ones. `--confere` checks each clip against the disc without writing anything.

```
idiomas/en.json   { lingua, global: { "<FILE>": [clips] }, cenas: { "<Scene>": { "<FILE>": [clips] } },
                    rotinas: { "<Scene>": [{ ator | null, nome, rotina }] } }
```

- `web/lingua.js` puts this on top of the Brazilian package. The page and the tests use the same file. The engine does not know that languages exist.
- Pictures and rules are those of the Brazilian disc, which is newer and has fixes by the authors (cursor, memory, the missing pause in a video of the dogs). From the American disc come only the routines that play sound in a different way: two, in the opening (`Intro Sc.K` and `Intro Sc.S`).
- The clips stay in the Brazilian order, matched by the name the authors gave them: in `Intro Lab Wide` and `Intro Sc.K` the order changed between editions. That is why a saved game works in both languages and does not say which one it was made in. The choice belongs to the device (`creature-crunch:voz`).
- Changing language in the middle of a game means saving, putting on the other language and restoring at the same frame. The line being spoken keeps the duration of the old language, only that time.
- The lines have different durations, so each language has its own playthrough: `teste/partida-1996.en.json`. `LINGUA=en` in front of any test plays it in English. The reference is always the Brazilian one.

## Engine (the contract with the page)

```
import { criarJogo } from './motor/jogo.js'
const jogo = criarJogo({ roteiro, midia, cobre, semente })   // cobre(scene, drawing, x, y) → does the drawing have a pixel there?
jogo.iniciar()
jogo.avancar()                       // one frame
jogo.ponteiro({ x, y, botao })       // 'esquerdo' (left) | 'direito' (right); returns { aceito, ator, rotina }
jogo.mover({ x, y })                 // returns the cursor that applies there
jogo.tecla(codigo)                   // ASCII, like WM_CHAR in the original: Esc 27, Enter 13, Ctrl+S 19
jogo.quadro()                        // { cena, fundo: scene, camadas: [[scene, drawing], …] from back to front, cursor, cursorVisivel }
jogo.vozes()                         // [{ id, cena | null, arquivo, inicioMs, voltas (0 = endless), volume, fade }]
                                     // volume 0–1; fade: null | { de, para, inicioMs, fimMs }
jogo.cenas()                         // { atual, preparar: [names] }  what the page must have loaded
jogo.pedido()                        // null | { tipo: 'salvar' } | { tipo: 'mensagem', texto, botoes: 'ok' | 'simnao' } | { tipo: 'fim' }
jogo.responder(valor)                // salvar: true | false; mensagem: 'ok' | 'sim' | 'nao'. While a request is open, avancar() does not move
jogo.salvar() / jogo.restaurar(json)
jogo.tempoMs()
```

`vozes()` describes what is sounding, not what changed. The page compares it with what is already playing, starts what is missing and cuts what is gone. This way a restored save comes back with the sound in place.

An endless sound is heard only once (`unir`, in `motor/som.js`; December 23, 2026). The 1996 script asks for the `Lab` music again when the player watched the whole opening, and the two copies played out of step. Now the second request gets its own channel, which the script keeps, waits for and stops as always, but it silently follows the wave that is already playing (`com`): `vozes()` returns only one, nothing starts again, and stopping or ending one of the channels applies to all of them. An old save with both channels is put right when it is opened. Music with a fixed number of repeats is left out, because the notice that it ended starts the next piece. Nothing changes in reference mode. Proof: `node teste/musica.mjs`.

The click follows the original: it counts when the cursor is visible and different from 0 (the hollow one, "there is nothing to click here"), even while an animation is running. If `mover()` gives 0 or `null`, `ponteiro()` returns `aceito: false`.

Video channels work as in `INTERRUN.DLL`: each scene has an array of channels, and `PlayVideo` gives the video the lowest free place **at the moment of the command**, even if it is going to wait. Who receives an order is found at that moment, by layer and then by place: `StopVideo` and `RestartVideo` count the ones that are waiting; `EndVideoLoop` looks only at what is playing, and if the first one is not an endless loop it does nothing.

What gets painted goes through `aVista`, in `motor/video.js` (December 23, 2026), which only chooses drawings: clock, clicks, sounds, random choices and state do not know about it. The 1996 script starts the new animation and then releases the still pose, which stays on screen for one more frame or longer. At other times it removes the pose one frame before the new animation shows the character. `aVista` hides the repeated figure, brings forward by one frame the one that was missing, and silences the loop the script lost track of (the second Brian in `Bathroom`) while the same actor is on screen in a newer video. It applies to both sets of art. `criarJogo({ emDobro: true })` turns it off. Proof: `node teste/dobro.mjs`, and with `--desligado` it has to report the problem. If you change what a frame shows, `node ferramentas/capitulos.mjs` makes again only the pictures that changed.

`motor/socorro.js` gives the cursor back when no pending order is going to do it: it follows the chain (video → notice → routine) and ignores music and decorative timers, which never end.

Beyond the contract: `livre()` says whether the player can act, `fim()` whether the game is over, `estado()` is the state from the inside (tests and diagnosis), and `criarJogo({ gabarito: true })` imitates the deviations of the old engine and is only for comparing. `mover()` returns `null` when the cursor is hidden.

The page skips the opening through the game's own `Esc` and translates the four dialog boxes that the Brazilian edition left in English (`web/principal.js`).

## Redrawn art (`pacote-4k/`)

A separate package, in `jogo/pacote-4k/`, with the same scenes and the same drawing numbers. The engine, the click and the masks do not know about it: only the painting on the screen changes. A scene that is missing from it appears with the 1996 art.

```
indice.json               { versao: 1, cenas: { "<Name>": { pasta, fundo, vazios, g, p } } }   // g, p = bytes
cenas/<folder>/g.bin      the drawings at 4.5× (2880 × 2160 stage), one WebP after another
cenas/<folder>/p.bin      the same at 2.25× (1440 × 1080), for phones and small windows
cenas/<folder>/arte.json  { g: [[start, bytes, X, Y, W, H] | null, …], p: […] }   // in the order of midia.desenhos; X, Y on the large stage; null = also empty in 1996
cenas/<folder>/fundo-g.webp, fundo-p.webp
```

4.5 is not a whole number: each drawing is painted already at the fraction of a pixel where it falls on the stage, and equal drawings in places with a different fraction are different images. That is why X and Y are whole numbers and pieces that touch do not open a gap.

The page downloads the scene compressed and opens a drawing only when it is about to appear (`web/arte.js`), with a memory ceiling: 192 MB for `g`, 48 MB for `p`. Once a second it closes what will not appear as far as the forecast reaches and has not appeared in the last 5 s, and it keeps at most 96 MB (24 for `p`) of what is not needed right away. In Chrome the pieces are combined in WebGL, off screen (`web/pincel.js`), because its ordinary drawing keeps closed images in the graphics card. In Safari WebGL rounds differently, so the ordinary drawing stays. The general sounds are downloaded and opened when the forecast says they are going to play. The 1996 sheets are opened when the mouse reaches the controls, except on a device that takes more than 250 ms to open them. The frame goes to the screen only when all its pieces are ready; until then the previous one stays, so nothing flickers. `?arte=1996|nova|g|p` forces the choice.

Widescreen was dropped on December 22, 2026. That art is not in this repository. The code that draws it is in `desenho/lados_*`. The page and the assembly no longer know how to show it; `indice.json` still carries `largo: false`, which the page does not read.

## What comes next (`web/previsao.js`)

The game is exact: without a click, the next frames are already decided, random choices included. A copy of the engine, with no screen and no sound, runs up to 12 s ahead and tells the page which drawings, sounds and scenes are coming. This way the new room arrives and is opened before the door closes. A click, a key, an answer or an opened save starts the copy again. `node teste/previsao.mjs` proves it frame by frame. The scene on screen downloads first, then the ones in the forecast. The 20 MB of general sounds come in the gaps.

`node teste/troca-sala.mjs` and `teste/abertura.mjs` measure the wait on good and bad home networks (`teste/rede.mjs`); `teste/iphone.mjs` does the same on a real iPhone. `teste/recorte.mjs` checks the camera cutout and the bottom bar, and `teste/volta.mjs` the return from the background.

Making and checking the art (all in `desenho/`): `tudo.sh FOLDER 20` paints everything, sharing the work between computers, and continues from where it stopped; `pacote4k.py FOLDER --refaz list.json` repaints only some drawings; `fundos4k.py` corrects the color of the backgrounds that come from the upscaler; `junta.py BATCH BACKGROUNDS DESTINATION` assembles everything and writes the index. Then come `tom.py` (tone, holes, leftovers), `encosto.py` (gaps between pieces), `montado.py` (whole frames against 1996) and `folhas.py` (contact sheets). Another batch in the same format goes in through the same `junta.py`.

Test of the button: `node teste/servir.mjs` and `node teste/arte.mjs`. Rhythm and memory: `node teste/ritmo-arte.mjs --cenas Foyer --motor webkit`. Cost of each phase (processor, memory, network), which is valid even on a busy machine: `node teste/esforco.mjs --trechos file --sala Foyer`; on a Mac without Chrome, `CHROME=` points to chrome-headless-shell, and `PLACA=nao` pretends there is no graphics card.

## Chapters and moments (`capitulos/`)

The screen is `web/capitulos.js`. The data is in `jogo/capitulos/`: `lista.json` (read when the screen opens), `m/<id>.webp` (the picture, when it comes into view) and `e/<id>.json` (the state of the engine, the same as a save, only on a tap). All of it is written by `ferramentas/capitulos.mjs`, from `ferramentas/capitulos.json`: name, order, picture and recipe of each moment. A recipe is a point in the 1996 playthrough (`i`), the random seed if it matters (`s`) and the clicks up to there (`h`). The page opens half a second before the last click and makes it by itself.

The state works in both languages. If you change the engine, `node ferramentas/capitulos.mjs --confere` says whether the data is out of date. If you change a drawing, use `--fotos`. Looking around writes to the slot `creature-crunch:passeio`, never to the player's own. Test: `teste/capitulos.mjs` (`--so motor|pagina|saves`, `--parte 1/4`).

## Checking

The old engine is the reference. `teste/partida.mjs` repeats in Node the 150-input playthrough recorded in the old project (`Config/playthrough/player-input.json`, not in this repository) and compares scene, actor, routine and frame, action by action. At the first difference it stops and shows it. The picture is checked by sampling against frames from the reference.

The old engine was also compiled to WebAssembly, so that it runs in Node without building anything, and the 150-action playthrough gave the same frames and hashes. That build is not in this repository. It served to compare state and picture, and was the fallback for playing in case the new engine took too long. It is not the base of the new game: it erases drawings too early in 226 sections, loads 58 MB of engine, reads the 1996 disc in the browser and uses 512 to 577 MB.

On the page: `node teste/pagina.mjs [address]` repeats the 1996 playthrough with a real mouse, up to the credits.

In Node, without a browser: `teste/acaso.mjs N STEPS SECONDS` plays at random from points of the playthrough and reports an error or a stuck player; `teste/tela.mjs` draws any frame as PNG. In Chromium: `teste/tempo-real.mjs` runs on the real clock, records what comes out and compares it with the sum of the sounds the engine asked for; `teste/dedo.mjs` measures the touch. For the voices: `teste/voz.mjs` takes saves made in one language to the credits in the other, and `teste/troca-voz.mjs` switches in the middle of a line, on the page.

`teste/grava.mjs` records any stretch of the playthrough as lossless video, in both sets of art with the same frames, and the sound in tracks (voices, music and effects, mix), with the clock stopped. The half that draws and adds up is `teste/grava-tela.js`. `teste/falas.json` says which clips are speech, whose they are, the text and the click that plays them.
