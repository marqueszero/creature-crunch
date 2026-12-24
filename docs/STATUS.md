# Status

[Português](pt/STATUS.md) · [Back to the README](../README.md)

December 23, 2026

## Working

- The whole game, from the opening to the credits, in the browser, with the 1996 click rules.
- All 56 scenes with new art, in the original 4:3 shape, and a button to go back to the 1996 art.
- Voices in English and Brazilian Portuguese, which you can switch during the game.
- Saved games, 27 chapters and 532 moments.
- An automatic full playthrough with a real mouse in a real browser reached the end in both languages. On the public site, 70 of 70 test clicks and taps reached the game.

## Known problems

- **Bathroom.** With very impatient clicking, Brian can vanish for two frames (seen once in 2,920 test games) or come back for about three seconds when he should be gone.
- **Two lines can be cut short** if you click too early: the pennant in the game room and the bull in the trophy room. The 1996 script does this too.
- **Music can overlap** for a few seconds in the library, if you look at two books in a row, and in the game room, if you click on several things. Also as in 1996.
- **Very small faces** are interpretations of a few pixels. See [what is still not right in the art](ART.md#what-is-still-not-right).
- On a slow connection, continuing a saved game can show about 2.6 seconds of black screen with no sign that it is loading.
- The game opened from an icon on the iPhone home screen, with the phone on its side, puts a thin strip of the stage under the system bar.

## Tested on

- Chrome and Safari's engine (WebKit) on a Mac, by automatic tests, and Safari on a Mac by hand.
- One real iPhone, a 15 Pro Max, upright and on its side.

## Not tested

- **Windows.** Never opened on a real Windows computer.
- **Android.** Never opened on a real Android phone. Phones were simulated.
- **Firefox.**
- A slow graphics card, except in simulation.
- Many hours of play in a row, to see whether memory grows.
- On the iPhone: locking the screen during a game, a phone call during a game, and mobile data.
- The remake side by side with the original running on a computer of the time.

If you try one of these, an issue saying "it works" is as useful as one saying it does not.

## What is next

There is no fixed plan. The game is complete, and what comes next is fixing what people find.
