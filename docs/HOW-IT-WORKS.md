# How it works

[Português](pt/COMO-FUNCIONA.md) · [Back to the README](../README.md)

The 1996 disc is converted once into ordinary web files. A small engine with no screen runs the game's script at 24 frames per second. A web page draws the picture, plays the sound and passes the clicks along. It is all plain JavaScript modules, with no framework and no build step.

```
1996 disc ──► conversor/ ──► package (pictures, sound, script) ──► motor/ (rules) ──► web/ (screen, sound, mouse)
                                                                      └─► teste/ (automatic playthroughs)
```

The code comments are in English. Folder names and identifiers are in Portuguese. The main folders are `conversor` (converter), `motor` (engine), `desenho` (drawing tools) and `teste` (tests).

## The disc

The game was built with PixCel, an animation and authoring system written by Charles Scalfani and Stephen Poehlein. The disc holds:

- 56 scenes, from the opening road to the credits;
- 651 actors, meaning anything that can move or answer a click, with 1,741 routines and 8,673 commands between them;
- 1,225 sound clips;
- 22,254 drawings, or 19,608 once identical copies are removed.

Everything is laid out on a stage of 640 × 480. Most animations come in two versions, one in 256 colors for the computers of the time and one in full color. The remake uses the full color one.

PixCel had two halves: a player, `PIXRUN.EXE`, and a library with the rules, `INTERRUN.DLL`. When the data left a doubt about what should happen, the answer came from reading those two programs. None of their code is in this repository.

## The converter (`conversor/`)

It reads a copy of the disc and writes a package a browser understands:

- `roteiro.json`: the script, one command per line, for example "play this video", "wait", "if Wesley has the key";
- `midia.json`: where each drawing goes on the stage and how long it stays;
- backgrounds and drawings as lossless WebP;
- a one-bit mask for each drawing, so that a click lands on the drawing and not on the empty box around it;
- one FLAC file per sound clip.

After converting, a second program reopens everything and compares it with the disc, pixel by pixel. The result was zero errors. Some oddities belong to the disc itself: 30 backgrounds have red and blue swapped in the last column of pixels, which the converter repairs by copying the neighboring column.

## The engine (`motor/`)

The engine knows nothing about browsers, clocks or files. Each call moves the game by exactly one frame, 1/24 of a second. Random choices use a seed kept in the game state. So the same clicks at the same frames always give the same game, and that is what makes it testable.

There is no code for a particular room or character. If a scene goes wrong, the mistake is in how a command was understood, and fixing the command fixes it everywhere. A command the engine does not know stops with an error that says where it is.

Following the 1996 program brought out many small rules. A few of them:

- the authors switched off 40 commands and left them on the disc, and the original skips them;
- you can click whenever the cursor is visible, even in the middle of an animation;
- an animation layer that ends early holds its last drawing instead of vanishing.

In a few places the engine departs from 1996 on purpose. The original could lock up forever if you clicked at the wrong moment. Here the engine recognizes a wait that nothing will end and releases it after one second. The laboratory music no longer plays twice over itself, and characters no longer appear doubled when animations change.

## Comparing with 1996

The first reference was the old Swift engine from the [first attempt](HISTORY.md), which could already play from opening to credits. The new engine had to match it on 150 player actions: same scene, same character, same routine, same frame, across 39,543 frames. That run now takes less than a second.

Where the old engine turned out to be wrong, the original program became the reference. Played by the real 1996 click rules, the full game takes 152 clicks. The tests also repeat it with a real mouse in a real browser, in both languages, and click at random tens of thousands of times looking for a place where the player gets stuck.

One limit to be clear about: the pictures come straight from the disc and the rules were read from the original program, but the remake was not compared side by side with the original running on a 1996 computer.

## The page (`web/`)

- **Sound is the clock.** The game follows the time of the sound card, so voices and mouths stay together, and pausing the sound pauses everything.
- **It knows what comes next.** Because the game is exact, a silent copy of the engine runs up to 12 seconds ahead and tells the page which drawings, sounds and rooms will be needed. If you click, the copy starts again from there. That is why a new room is usually ready before the door finishes opening.
- **Art in two sizes.** The new drawings exist at 4.5 times the original size (2880 × 2160) and at 2.25 times (1440 × 1080), for phones and small windows. The engine does not know they exist: only the painting changes, and the click masks are still those of 1996. A button switches between the 1996 art and the new art in the middle of a scene.
- **Memory.** Only the drawings about to appear are kept open. In Chrome the pieces are combined with WebGL. In Safari they use the ordinary canvas, because WebGL there rounds colors differently.

## Two languages

The Brazilian and American discs were compared clip by clip. The pictures and rules come from the Brazilian one, which is newer and has fixes by the authors. English adds 636 voice clips and two small routines in the opening. The clips are matched by the names the authors gave them, so you can change language in the middle of a game, and a saved game opens in either one.

Outside Brazil the site opens in English, inside Brazil in Portuguese. A link ending in `/?en` or `/?pt` overrides that, and so does the button in the game.

## Saves and chapters

The whole game state is a small piece of JSON. Saving writes it to your own browser, so on the public site your game stays on your device.

The chapter screen uses the same idea: 27 chapters and 532 moments, each one a saved state plus the click that starts the joke. Twenty-six moments from the opening and the ending were picked by hand. The rest came from a program that clicked on everything, at every point of a full game. Looking around there does not touch your own save.

You can link to a chapter or moment with its name after a `#`, for example [the dinosaurs in the laundry room](https://creaturecrunch.x9kqz.uk/#lavanderia-rex).

## Convert the disc yourself

The repository already has the converted game in `jogo/`, so this is only for people who want to repeat the work or study the formats. You need FFmpeg, the WebP tools (`cwebp` and `dwebp`) and the contents of the [Brazilian CD](https://archive.org/details/creaturecrunchbr) (the folder with `STARTUP.EXE` and `PIXCEL/`) in `dados/disco-pt`. Then:

```sh
npm run converter           # about 1 minute, writes 247 MB to dados/pacote
npm run converter:confere   # compares every drawing and sound with the disc
npm run jogar               # then open http://127.0.0.1:8899/
```

For the English voices, put the [American CD](https://archive.org/details/creature-crunch-usa) in `dados/disco-en` and run `npm run converter:ingles`. The discs can also stay where they are, with `DISCO=/path` and `DISCO_EN=/path`. A game converted this way shows the 1996 art, since the new art is a separate layer.

`npm run teste` plays the whole game by itself, without a screen.

## More detail

[DESIGN.md](DESIGN.md) is the technical contract between the parts, with every file format.
