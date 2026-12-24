# How it happened

[Português](pt/HISTORIA.md) · [Back to the README](../README.md)

This is the story of the remake, with the dates, the numbers and the things that went wrong. The dates come from the project's own commit history.

## The game

Creature Crunch came out in 1996, made by Class6 Interactive and TechToons, with Martin Short and Eugene Levy as the voices. A boy named Wesley rides his bicycle to the wrong mansion, a mad scientist turns him into a monster, and he has to find his way out with the help of Brian, a brain in a jar. You click on things. Almost everything answers with a joke.

In Brazil it was called Criatura Crunch, dubbed in Portuguese and sold with a magazine. That is the version Henrique Marques grew up with. He and his siblings finished it many times. Thirty years later he wanted to play it with his family at Christmas, and the disc no longer runs on the computers people have.

He counts about a year from the idea to today. The code is younger than that: the first recorded commit is from August 26, 2026, and the version you can play was started again from zero on December 21, 2026.

## First try: a Mac app that grew too much (August to October)

The first version was a native Mac app in Swift, written with AI coding agents (Claude and OpenAI's Codex). The disc has its own file formats, made for an engine called PixCel, and nobody had left a description of them. So the first days, from August 26 to 29, went into reading those files byte by byte: backgrounds, animations, sounds, and finally the scripts that run the game.

That part worked, and it is the reason the rest was possible. What did not work was everything built around it. Each small step got its own document, its own tests and its own checks. A review on October 7 said it plainly: the project was "not garbage, but optimized to prove slices, not to play". On that date a normal player could go from the front door to the laboratory and little else.

That same day the effort changed direction and an automatic run finally went from the opening to the credits, with 150 player actions. By October 9, when it stopped, the project had 180 commits, about 68,000 lines of Swift, 622 tests and 187 decision records. Henrique had still not played a single full game on it.

## Starting over (December 21)

On the evening of December 21 he asked for a fresh start: first make it run in a browser, then widescreen, then all the art in high resolution.

Starting over did not mean forgetting. Three things were kept from the old project: the knowledge of the file formats, the automatic run of 150 actions, and the old engine itself, used only as a reference to compare against. The architecture and the ceremony stayed behind.

| Time, December 21 | What existed |
|---|---|
| 20:06 | First commit: the request and the plan |
| 20:26 | The converter reads all pictures and sounds from the disc |
| 20:37 | The new engine plays the 150 actions exactly like the old one |
| 20:56 | The complete game, opening to credits, in the browser |
| 21:09 | Henrique has already played it on a phone and a Mac |
| 23:21 | English voices, taken from the American disc |

It went this fast because the hard reading had been done in August.

The new engine then had to stop imitating the old one. The old engine was wrong in places: it erased some drawings too early in 226 animation sections, for example, which made a diving board and a clock disappear. For those cases the original program from 1996 was read directly, and the new engine follows the original.

Playing it brought the first complaint: on the phone the finger "did not go right away". It was true. A tap took 131 ms to count and now takes 1. A slightly crooked tap, up to 10 pixels off, hit 30% of the targets and now hits 81%.

## The art, attempt one: curves by code

Henrique had one rule for the drawings: "redraw it yourself, not with an image generator". So the first method was pure code. It looked at every pixel of 1996, worked out how much ink and color was in it, and drew clean curves on top. In a sample of 600 drawings, 590 passed the automatic check with no piece missing. A walking Wesley looked great, and he approved it that night.

Two hours later he looked closely at the laboratory: "the teddy bear doesn't even look like a teddy bear, and Wesley's face and eyes are melted". He was right, and the automatic check had seen nothing. The code followed pixels without knowing what they were. On a teddy bear 28 pixels wide it joined an eye to the snout. On Wesley it joined eyelid, nose and mouth. On a paper note it merged the letters.

![Teddy bear, Wesley and a note, in 1996 and in three attempts](img/four-attempts.webp)

*Top row: 1996. A: curves by code, the attempt that melted. B: an upscaler made for cartoons (Real-ESRGAN). C: the upscaler that was chosen (Kandinsky ImageSR 2.0). All are tests, before any correction.*

## Attempt two: the upscaler sees, the drawing decides

The way out was his idea: use an upscaler running on his own computer to see more detail, and draw from there. The rule became "the upscaler sees, the hand signs". The program enlarges the drawing, and then our code puts back the 1996 colors, the outline and the transparency. Where the result is wrong, the line is drawn again in code, one drawing at a time.

The laboratory went live like this at 2:04 in the morning of December 22. The rest of the game became about 750 sheets of drawings for the upscaler, at close to a minute each when the machine did nothing else, and several minutes when it was shared. It ran mostly at night. The last sheet finished on December 23 at 9:56, and minutes later all 56 scenes were live with new art.

## Widescreen: started, almost finished, thrown away

The original plan had widescreen. Side extensions were drawn for 47 scenes besides the laboratory: more shelf, more wall, more forest. Characters who used to vanish at the edge of the screen needed something to vanish behind, so columns, curtains and door frames appeared. By the morning of December 22, 13 scenes were live in widescreen.

![The laboratory in widescreen, which was dropped](img/abandoned-widescreen.webp)

*The laboratory in widescreen. The left and right edges never existed in 1996.*

Around noon that day Henrique cut it: the original shape, with better art, was enough. The game went back to 4:3 the same afternoon. Looking back it was the right call. Every invented wall was something the authors had not drawn, and the time went to the faces.

## Small faces

When Wesley is far away, his whole face in 1996 is a few pixels, sometimes three or four for an eye. The upscaler turns that into a confident scribble. This took most of December 23.

The first lesson was about checking. All 56 scenes had been approved with some of these errors in plain sight, because the game builds a character from separate pieces (body, eyes, mouth) and each piece had been checked alone. There are 3,079 of these small pieces. Mounted together, Wesley had blurry eyes and a bear in the hallway had two mouths. Henrique saw it by playing. Since then every drawing is checked mounted, as the game shows it.

The second lesson was where to look for the answer. The animators of 1996 had drawn the same mouths and poses in larger sizes in other rooms. So the small Wesley began to be drawn as the big Wesley seen from afar: the 1996 pixels say where things are and which pose it is, and the larger drawing says what each line means. That is where the zigzag at the corner of his mouth came from, which was missing in our first corrections and which he noticed at once.

![Small mouths, before and after correction](img/small-mouths.webp)

*1996, then A, straight from the upscaler, then B, corrected.*

In that one day the eyes were redrawn in 322 drawings across 21 rooms, plus hundreds of mouths, teeth, noses and chins. A last pass looked at 4,351 face crops and found 14 more drawings with defects. All 14 were fixed.

## Two of everybody

In some animation changes a character appeared twice for a few frames, or vanished for one. From reading the original program, 1996 did this too. With blurry pixels the two copies almost matched and nobody noticed. With clean outlines you could see it.

In a test of one million frames, 5,316 showed the same figure twice in the same place. After the fix there were none, in 2.9 million frames. The fix only chooses what to paint. Timing, clicks and sounds stayed as they were.

## "It doesn't feel fast"

On the afternoon of December 23 he said the game did not feel optimized. Part of it was silly: the network in front of the site was telling browsers to keep the old code for four hours, so he was still playing the morning's heavy version. The rest was real work. Memory in Chrome fell from about 1,270 to 790 MB, and what is downloaded before you can play the laboratory fell from 50 to 28 MB. He asked for one condition, that the picture stay identical, so each change was compared with the version before it: 2,400 frames in Chrome and the same in Safari's engine, zero pixels different. The processor work per frame did not improve. In Chrome it got about 1 ms worse, which is the price of the memory.

## The last day

December 23 also brought the public address (10:44), the chapter screen with 27 chapters and 532 moments you can jump to (11:50), the language chosen by country, links that open in one language, a second copy of the site that answers if the main server is down, and this repository.

The new project has more than 290 commits in three days. It took far more than three days to know what to do in them.

## Who did what

Henrique Marques directed it. He chose the path, played, found the defects and decided what to keep and what to throw away. Claude Opus 5.6, working in Claude Code, wrote the code and drew the corrections, as curves in code. No image generator redrew a character. The enlarging was done by a free upscaler running locally, and [the page about the art](ART.md) explains what it got wrong.

Everything worth loving in the game was already on the disc in 1996. The names of the people who put it there are in the [credits](CREDITS.md).
