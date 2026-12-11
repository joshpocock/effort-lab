# Doing it by hand (no code execution)

1. Make an empty folder. Copy `brief/BRIEF.md`, `brief/SCORECARD.md` and the three files in `brief/assets/` into it (the assets go in a folder named `assets`).
2. In that folder, install the HyperFrames skills for Claude Code (`npx hyperframes@0.8.222 skills`). Keep these five in `.claude/skills`: hyperframes, hyperframes-core, hyperframes-animation, hyperframes-cli, hyperframes-audio.
3. Open a terminal in that folder and start Claude Code with the model you want and high effort. Paste:

```
Read BRIEF.md in this folder and make the video it describes. Work only inside this folder. You are done when renders/final.mp4 exists and meets every MUST in the brief. Then write NOTES.md: what you built, what broke and how you fixed it, and anything left unfinished.
```

4. Leave it alone until `renders/final.mp4` and `NOTES.md` exist. Note the start time and the time `NOTES.md` is written (that is "start to done"). Before you start: one run took 45.6 to 96.2 minutes of model time on our tests ($6.63 to $17.16 at API prices; on a plan it counts against your usage limit).
5. For a comparison, repeat in a second empty folder with the other model. Change nothing else.
6. To score blind, copy the two videos into a new folder, flip a coin to name them `A.mp4` and `B.mp4`, and write down which is which on paper. Copy `BRIEF.md`, `SCORECARD.md` and `assets/narration.words.json` into that folder too (the judge needs all three). Then use `references/judge-prompt.md`.
7. Tokens and cost: Claude Code's `/cost` or `/usage` shows the session's tokens. Multiply by the prices in `references/prices.json`, or read the current ones from the official pricing page.
