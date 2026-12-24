# The art

[Português](pt/ARTE.md) · [Back to the README](../README.md)

The 1996 art was drawn and painted by people, then stored at 640 × 480. The aim was to show the same drawings on today's screens without turning them into something else: where there is an eye there must be an eye, and hands keep the same number of fingers.

![The laboratory in 1996 and today](img/lab.webp)

## How a drawing is remade

1. **Sheets.** The drawings of an animation are placed together on sheets with a plain background, in a color that scene does not use.
2. **Enlarging.** A free upscaler, [Kandinsky ImageSR 2.0](https://huggingface.co/kandinskylab/Kandinsky-ImageSR-2.0), enlarges each sheet four times on a local computer, set to its most faithful level (creativity 0).
3. **Signing.** Our own code brings the result to 4.5 times the original size and puts back what the upscaler changes: the flat colors of 1996, clean black outlines, glass and shadow transparency. What stood still between two frames in 1996 is held still.
4. **Correcting.** Someone has to look. Where the enlarged drawing is wrong, the lines are drawn again as curves in code, in the files under `desenho/`. These corrections were drawn by Claude Opus 5.6 and judged against the 1996 drawing.
5. **Mounting.** The character is put together as in the game (body, eyes, mouth) and compared again, this time with the room around it.

The painted backgrounds took a similar path. Of the 55 that were reviewed, 35 were fine and 20 were corrected by hand. In a few, the upscaler had turned soft, out-of-focus paint into hard-edged spots, and the 1996 softness was brought back. The lettering of the opening and the credits did not go through the upscaler. It was set again with matching fonts, in the positions measured in 1996.

## What the upscaler is, and what it is not

It would be easy to say that no artificial intelligence touched the drawings, and it would be false. The upscaler is an AI model. Even at its most faithful setting it guesses, and in our tests it changed letters and invented small faces. That is why its output is the start of the work and not the end. No image generator was asked to draw a character, and nobody typed a description of Wesley anywhere.

Two other methods were tried and dropped. This image shows all of them on the hardest things in the laboratory:

![1996 and three methods](img/four-attempts.webp)

*Top row: 1996. A: curves drawn by code from the pixels, which confused the bear's face and broke the letters. B: Real-ESRGAN, an upscaler made for cartoons, which lost the texture of the paint. C: Kandinsky ImageSR 2.0, the one that was chosen.*

## Small faces

The hardest part was the smallest. Far from the camera, Wesley's eye is three or four pixels. Nobody can read a drawing there, not even a machine. But the animators of 1996 had drawn the same poses and mouths in larger sizes in other rooms, so those drawings became the model. The 1996 pixels say where each thing is, and the larger drawing says what it is.

![Small mouths](img/small-mouths.webp)

*1996, then A, straight from the upscaler, then B, corrected.*

A correction is reduced back to the 1996 size and compared with the original, so that the pose, size and expression stay the same. Sometimes the corrected line is clearer than anything in the original pixels. In those cases we drew the intention, and it is an interpretation.

## Before and after

![Wesley in the laboratory](img/lab-wesley.webp)

![Wesley in the red bedroom](img/wesley-face.webp)

![The kitchen](img/kitchen.webp)

![The laundry room](img/laundry.webp)

![The dinosaurs in the laundry room](img/laundry-dinosaurs.webp)

![The game room](img/game-room.webp)

![The trophy room](img/trophy-room.webp)

In every pair the left side is the 1996 drawing, only enlarged, and the right side is what the game shows today. In the game, a button switches between the two.

## What is still not right

- **The smallest faces are guesses.** They are careful guesses, but the information is not in the pixels.
- **The brain in the jar.** The folds of Brian's brain are one pixel wide in 1996 and change a little from frame to frame. The clean line makes that more visible.
- **The brain stem in the pool** came out slightly pinker than the original and changes tone between some frames.
- **Small marks.** Here and there a stray dot from 1996 is a little darker, or a very soft cloud has brush strokes instead of grain.
- **Not everything was seen by eye.** Every Wesley face was checked. For other characters, bodies and backgrounds, a last pass measured 6,538 places and looked at the 768 worst.

If you see something wrong, open an issue with the room and, if possible, a screenshot. It helps a lot to compare with the 1996 art first, because some oddities were already there.
