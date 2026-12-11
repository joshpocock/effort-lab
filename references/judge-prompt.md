# The blind judge prompt

Start a fresh Claude Code session in the judge folder (the one `lab.py blind` made), after moving `key.sealed.json` out of it. That folder holds A.mp4, B.mp4, BRIEF.md, SCORECARD.md and assets/narration.words.json. Judging by hand instead? Put those same five files in one folder first. Paste this:

```
There are two videos in this folder, A.mp4 and B.mp4. They were made from the same brief (BRIEF.md) by two
different AI models. You do not know which model made which, and you must not try to find out.

1. Check the format of both with ffprobe: size, frame rate, codec, length, audio.
2. Caption sync: pick 12 words spread across assets/narration.words.json. For each, pull a frame 0.10 s before
   the word starts and a frame 0.15 s after. The word should be missing or unlit before, and on screen or lit after.
3. Beat changes: for each of the six beats in BRIEF.md, pull a frame 0.2 s before and 0.2 s after its first word.
   The picture should change.
4. Scan every frame for flicker, frozen stretches, blank or near-black frames, and text that is cut off, covered
   or off screen.
5. Fill in SCORECARD.md: six scores from 1 to 10 for each video with one or two sentences of evidence each
   (give times in seconds), a total out of 60, your pick, the three differences a viewer would notice first,
   and a bug list for each video with times.

Judge only what is in the two files. Save your answer as BLIND-SCORE.md.
```

Notes:
- Use a different session from the ones that made the videos.
- The judge can be any model. In the first published run the judge was the cheaper of the two models, and it picked the other one.
- A human second opinion is worth having: watch both with sound before you read the score.
