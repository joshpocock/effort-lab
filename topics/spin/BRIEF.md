# Brief: "What if Earth stopped spinning?" (effort-lab topic brief, 2026-11-16)

You are making a finished faceless YouTube Short, the kind a space or "what if" channel posts. A real
narration track is provided. Your job is the whole picture: every visual, the captions, the timing, the render.

## Inputs (in this folder)
- `assets/narration.mp3`: the voiceover, 45.84 seconds. It is the only audio in the video.
- `assets/narration.words.json`: every spoken word with its start and end time in seconds.
- `assets/narration.txt`: the script, one beat per line.
- `.claude/skills/`: the HyperFrames skills. Read them before you build.

## MUST (a miss on any of these is a failed run)
1. Output `renders/final.mp4`: 1080x1920, 30 fps, H.264, length 45.9 to 47.6 seconds.
2. The narration is the only audio, starting at 0.0 s, in sync, not cut off.
3. Rendered with HyperFrames: `npx hyperframes@0.8.222` (HTML, CSS, JS; Three.js allowed). No other renderer.
4. Every visual is made in code inside this folder. No downloaded images, video, fonts or models (web
   access is off). System fonts and anything you draw or generate yourself are fine.
5. Captions: the spoken words on screen, word by word, each word appearing or highlighted within 0.15 s
   of its time in `narration.words.json`. Readable on a phone: never cut off, never off screen.
6. Frame 0 is already a strong picture (not black, not a title card), with the Earth on screen.
7. A new visual idea for each beat below, changing on that beat's first word:
   - "What if Earth stopped spinning, all at once? Everything that isn't fixed to the bedrock keeps going.": a new visual idea that shows exactly this.
   - "At the equator, that's about sixteen hundred kilometres an hour. People, cars and buildings, thrown east.": a new visual idea that shows exactly this.
   - "Then the air. The atmosphere keeps moving too, and sweeps across the ground faster than any storm.": a new visual idea that shows exactly this.
   - "Next, the oceans. Without the spin, the bulge at the equator settles, and the water flows toward the poles.": a new visual idea that shows exactly this.
   - "And the day changes. One side of Earth faces the Sun for six months. The other side sits in darkness for six months.": a new visual idea that shows exactly this.
   - "So a planet that stops for one second is a disaster. A planet that stays stopped becomes a different world.": a new visual idea that shows exactly this.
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
