# Brief: "What if the Moon disappeared?" (effort-lab frozen brief v1, 2026-11-13)

You are making a finished faceless YouTube Short, the kind a space or "what if" channel posts. A real
narration track is provided. Your job is the whole picture: every visual, the captions, the timing, the render.

## Inputs (in this folder)
- `assets/narration.mp3`: the voiceover, 46.25 seconds. It is the only audio in the video.
- `assets/narration.words.json`: every spoken word with its start and end time in seconds.
- `assets/narration.txt`: the script, one sentence group per line.
- `.claude/skills/`: the HyperFrames skills. Read them before you build.

## MUST (a miss on any of these is a failed run)
1. Output `renders/final.mp4`: 1080x1920, 30 fps, H.264, length 46.3 to 48.0 seconds.
2. The narration is the only audio, starting at 0.0 s, in sync, not cut off.
3. Rendered with HyperFrames: `npx hyperframes@0.8.222` (HTML, CSS, JS; Three.js allowed). No other renderer.
4. Every visual is made in code inside this folder. No downloaded images, video, fonts or models (web
   access is off). System fonts and anything you draw or generate yourself are fine.
5. Captions: the spoken words on screen, word by word, each word appearing or highlighted within 0.15 s
   of its time in `narration.words.json`. Readable on a phone: never cut off, never off screen.
6. Frame 0 is already a strong picture (not black, not a title card), with the Moon on screen.
7. A new visual idea for each beat below, changing on that beat's first word:
   - "What if the Moon disappeared tonight? Not exploded. Just gone.": the Moon vanishes.
   - "First, the night goes dark...": the night sky without moonlight, stars take over.
   - "Then the oceans calm down...": tides shrink to about a third (show the difference).
   - "Next, the clock stops changing...": Earth's spin and day length (the slowdown stopping).
   - "And then the scary part...": Earth's tilt wobbling, seasons swinging.
   - "So one night without the Moon...": the closing contrast, one night against a million years.
8. Deterministic: the same frame every render (seed every random number, animate from the timeline only).

## The bar
Make it look like the best space channel on YouTube, not a slideshow: depth, light, real motion on every
frame, a camera that moves, no flat clip art, no empty frames. You choose the palette, type, 2D or 3D.

## Rules
- Work only inside this folder. No subagents. Stop when `renders/final.mp4` meets every MUST.
- Then write `NOTES.md`: what you built, every problem you hit and how you fixed it, what is unfinished.

## How it is judged (`SCORECARD.md`, scored blind from the two MP4s)
Hook at frame 0, sync (words and beats), accuracy of the science shown, visual craft, motion, bugs
(overflow, flicker, blank or broken frames). Each 1 to 10. Plus the receipts: wall time, tokens,
API-equivalent cost, share of plan, render attempts and errors.
