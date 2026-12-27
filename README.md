# Creature Crunch Remastered

[Português](docs/pt/README.md)

This is a free fan remake, for the browser, of Creature Crunch, the 1996 PC game (Criatura Crunch: O Monstro in Brazil, Monster Mix in the Netherlands). It is the whole game, with the original voices and the art remastered in HD, and you can play it online.

**Play it now: [creaturecrunch.x9kqz.uk/?en](https://creaturecrunch.x9kqz.uk/?en)** (nothing to install). There is also [a page about the game](https://creaturecrunch.x9kqz.uk/about).

Creature Crunch is a point-and-click cartoon. Wesley, a boy on a bicycle, stops at the wrong mansion, gets turned into a monster by a mad scientist, and has to find his way out with a brain in a jar. Its voices are Martin Short and Eugene Levy. The disc no longer runs on today's computers. This version runs on a computer or a phone.

![Wesley in the laboratory, 1996 on the left and today on the right](docs/img/lab-wesley.webp)

*Left: 1996, enlarged. Right: today. A button in the game switches between them.*

## Thank you

This exists because of the people who made the game thirty years ago. Thank you to **Ted Mathot** and **John Mathot**, who directed and produced it; to **Ken Segall**, who wrote it; to **Charles Scalfani** and **Stephen Poehlein**, who built the software that brought it to life; to **Bill Ungerman** and **Glenn Lacey** for the music and the sound; to **Martin Short** and **Eugene Levy** for the voices; and to every artist, animator and painter in the credits.

In Brazil we played it in Portuguese, and for us Wesley will always sound like **Marcelo Campos**. Thank you to him and to the whole Brazilian cast.

Thank you also to the people who kept the discs, the manual and the music at the [Internet Archive](https://archive.org), so that the game was not lost: **denzquix**, **discpreserver**, **Games&Cigarettes**, **cyberzon**, **VLC's Archive**, **Villermen** and **Nightsy**. [What each of them kept](docs/CREDITS.md#the-people-who-kept-the-discs) is in the credits.

Everybody's name is in the **[credits](docs/CREDITS.md)**. If you worked on the game and something there is wrong or missing, please open an issue.

I grew up with this game. My siblings and I finished it many times, and I wanted to share it with my family this Christmas.

*Henrique Marques*

## What is in it

- The complete game, from the opening to the credits, following the rules of the 1996 original.
- All 56 scenes in higher resolution, up to 2880 × 2160, in the original shape of the screen.
- English and Brazilian Portuguese voices. You can switch in the middle of a sentence.
- 27 chapters and 532 moments you can jump to, such as [the dinosaurs in the laundry room](https://creaturecrunch.x9kqz.uk/?en#lavanderia-rex).
- Saved games, kept in your own browser.

It has not been tested on a real Windows computer or Android phone yet. [Status](docs/STATUS.md) lists what is known to be wrong.

## Read more

- **[How it happened](docs/HISTORY.md)**: the story, with the attempts that failed.
- **[How it works](docs/HOW-IT-WORKS.md)**: the 1996 disc, the converter, the engine, the page.
- **[Design](docs/DESIGN.md)**: the technical contract between the parts, with every file format.
- **[The art](docs/ART.md)**: how each drawing was enlarged and corrected, with before and after.
- **[Credits](docs/CREDITS.md)** and **[status](docs/STATUS.md)**.

## The whole game is here

As far as we know, nobody sells or looks after Creature Crunch anymore, and very few people still have the disc. A repository that only worked with a disc from 1996 would not keep the game alive. So this one has everything: the 1996 art, the new art, the Portuguese and English voices, the music and the game script, ready to run.

You need [Node.js](https://nodejs.org) 24 or newer and about 2 GB of free space. Nothing else, not even an internet connection after the download.

```sh
git clone https://github.com/marqueszero/creature-crunch
cd creature-crunch
npm start                   # then open http://127.0.0.1:8899/
```

Please make copies. Fork it, download it, keep it on a disk somewhere.

The original discs are kept by the Internet Archive: the [Brazilian](https://archive.org/details/creaturecrunchbr) and the [American](https://archive.org/details/creature-crunch-usa) one, and also the [soundtrack](https://archive.org/details/criatura-crunch-trilha-sonora-oficial). If you want to repeat the conversion from the disc, [How it works](docs/HOW-IT-WORKS.md#convert-the-disc-yourself) has the steps.

## The folders

| Folder | What is in it |
|---|---|
| `motor/` | the engine: the rules of the game, with no screen |
| `web/` | the page: picture, sound, mouse and touch |
| `conversor/` | the disc converter |
| `desenho/` | the art tools |
| `servidor/` | an optional small server to share saved games between your devices |
| `teste/` | the tests, including automatic playthroughs |
| `ferramentas/` | other tools, such as the one that makes the chapters |
| `jogo/` | the game data: art, voices, music and script |
| `docs/` | these texts |

The code comments are in English. Folder names and identifiers are in Portuguese.

## How it was made

Henrique Marques directed it, played it, found the defects and made the choices. Claude Opus 5.6, in Claude Code, wrote the code and drew the corrections as curves in code. A free upscaler running on a local computer made the first pass of the art. No image generator redrew a character.

Pedro Lisboa made his own independent browser port in 2026, and it is worth seeing too: [phlisboa/creature-crunch-web](https://github.com/phlisboa/creature-crunch-web).

## License

The code and the texts are under the [MIT license](LICENSE): use them for anything. The characters, art, voices and music come from the 1996 game and were made by the people in the [credits](docs/CREDITS.md). They are here so the game is not lost, and the MIT license does not cover them, because they are not ours to license. If you made this game and want to change something here, please open an issue.
