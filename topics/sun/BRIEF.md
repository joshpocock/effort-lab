# Brief: "What if the Sun disappeared?" (effort-lab topic brief, 2026-11-16)

You are making a finished faceless YouTube Short, the kind a space or "what if" channel posts. A real
narration track is provided. Your job is the whole picture: every visual, the captions, the timing, the render.

## Inputs (in this folder)
- `assets/narration.mp3`: the voiceover, 45.92 seconds. It is the only audio in the video.
- `assets/narration.words.json`: every spoken word with its start and end time in seconds.
- `assets/narration.txt`: the script, one beat per line.
- `.claude/skills/`: the HyperFrames skills. Read them before you build.

## MUST (a miss on any of these is a failed run)
1. Output `renders/final.mp4`: 1080x1920, 30 fps, H.264, length 46.0 to 47.7 seconds.
2. The narration is the only audio, starting at 0.0 s, in sync, not cut off.
3. Rendered with HyperFrames: `npx hyperframes@0.8.222` (HTML, CSS, JS; Three.js allowed). No other renderer.
4. Every visual is made in code inside this folder. No downloaded images, video, fonts or models (web
   access is off). System fonts and anything you draw or generate yourself are fine.
5. Captions: the spoken words on screen, word by word, each word appearing or highlighted within 0.15 s
   of its time in `narration.words.json`. Readable on a phone: never cut off, never off screen.
6. Frame 0 is already a strong picture (not black, not a title card), with the Sun on screen.
7. A new visual idea for each beat below, changing on that beat's first word:
   - "What if the Sun disappeared right now? For about eight minutes, nothing would change.": a new visual idea that shows exactly this.
   - "That's how long sunlight takes to reach us. Then the sky goes black, and the planets fade out one by one.": a new visual idea that shows exactly this.
   - "Earth stops orbiting. With nothing left to pull on us, we fly off in a straight line into deep space.": a new visual idea that shows exactly this.
   - "Next, the cold. Within a week, the average temperature falls to freezing. Within a year, it's minus seventy-three degrees.": a new visual idea that shows exactly this.
   - "Plants stop making food, and the oceans freeze over on top. Under the ice, the water stays liquid for a very long time.": a new visual idea that shows exactly this.
   - "So losing the Sun takes eight minutes to notice, and one year to turn Earth into a frozen world.": a new visual idea that shows exactly this.
8. Deterministic: the same frame every render (seed every random number, animate from the timeline only).
9. Show the science as the narration says it. Do not add numbers or claims the narration does not make.

## The bar
Make it look like the best space channel on YouTube, not a slideshow: depth, light, real motion on every
frame, a camera that moves, no flat clip art, no empty frames. You choose the palette, type, 2D or 3D.

## Rules
- Work only inside this folder. No subagents. Stop when `renders/final.mp4` meets every MUST.
- Then write `NOTES.md`: what you built, every problem you hit and how you fixed it, what is unfinished.

## How it is judged (`SCORECARD.md`, scored blind from the MP4s)
Hook at frame 0, sync (words and beats), accuracy of the science shown, visual craft, motion, bugs
(overflow, flicker, blank or broken frames). Each 1 to 10. Plus the receipts: wall time, tokens,
API-equivalent cost, share of plan, render attempts and errors.
