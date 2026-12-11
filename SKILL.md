---
name: effort-lab
description: Make a finished faceless space "what if" Short entirely in code from one prompt, on the frozen Moon brief or any new space topic (the Sun, Earth stopping, your own), and run the same frozen brief on two Claude models to see which one is worth paying for, with real receipts (time, tokens, renders, API-price cost) and a blind score. Use when someone says "make the Moon short", "make a what-if space short", "make a short about what if the Sun disappeared", "new topic", "run the effort lab", "test Fable against Opus", "compare two Claude models on the same brief", "which Claude is better at animation", "score these two videos blind", "what did this run cost", or "run the same-brief test".
---

# Effort Lab

One frozen brief for a 47 second faceless space Short (the Moon, the benchmark), the voiceover with the timing of every word, a blind scorecard, and a tool that reads the receipts. Two more ready topics ship in `topics/` (the Sun disappearing, Earth stopping spinning), and `lab.py new-topic` makes a brief for any space "what if" from your own script. Run it once for a finished Short, or on two models for a fair comparison. Claude never posts, uploads or spends anything: every file stays in the folder you choose.

The tools actually run: `scripts/lab.py` is plain Python (standard library only, 3.8 or newer). The render uses HyperFrames through `npx` (Node 22 or newer) and needs Claude Code on a computer. If code execution is off, say so and walk the user through `references/by-hand.md` instead.

## Steps

0. **Check the setup first.** Run `python scripts/lab.py doctor` (one line per check, exit 0 when all pass) and `python scripts/lab.py selftest` (must print `selftest PASS`; the report is `tests/outputs/selftest.txt`). Fix any FAIL line before a run.
1. **Ask which job and which topic.** One Short ("make it"), or the test on two models ("compare"). Topic: `python scripts/lab.py topics` lists the ready ones (moon, sun, spin). For the test, ask which two models and confirm both run at the same effort level (the default is high).
   - **A new topic:** write 4 to 8 beats, one per line, 100 to 140 words, the hook first, and check every fact with the user before anything else. Then `python scripts/lab.py new-topic <slug> --title "What if ...?" --subject "<what is on screen at frame 0>" --script <file> --facts "<sources>"`. For the voice, either the user supplies `assets/narration.mp3` and `assets/narration.words.json` and you run `build-brief <slug>`, or, after a typed yes, `python scripts/lab.py voice <slug> --yes`: it sends only the script text to ElevenLabs with the user's own `ELEVENLABS_API_KEY` and uses their characters. A topic is frozen once voiced.
2. **Set up a clean folder per run.** `python scripts/lab.py setup <runs folder> --name <run name> [--topic <slug>]` copies `brief/BRIEF.md`, the scorecard and the voiceover files into an empty folder. A run folder must start empty: never reuse one, never edit `BRIEF.md` between runs.
3. **Install the HyperFrames skills in each run folder** so the model can read them (`npx hyperframes@0.8.222 skills`, choosing Claude Code and the project folder). Keep these five in `.claude/skills`: hyperframes, hyperframes-core, hyperframes-animation, hyperframes-cli, hyperframes-audio. Both run folders must end up with the same skills. Ask before running `npx`: it downloads a package.
4. **Start the run.** `python scripts/lab.py launch <model>` prints the line. It is the same for every model: one prompt, high effort, project settings only, no subagents, no web tools. Before starting, tell the user two things and get a typed yes: it runs with permission checks off inside that folder, and one run used 45.6 minutes (Opus 5.5) to 96.2 minutes (Fable 5.2) of model time on the published runs, $6.63 to $17.16 at API prices; on a plan it counts against the usage limit. For one Short in the current session, give the same time and cost warning, get a typed yes, then read `BRIEF.md` and build it yourself, following every MUST.
5. **Do not touch a run.** No follow-up messages, no fixes. It is done when `renders/final.mp4` exists and the model has written `NOTES.md`.
6. **Read the receipts.** `python scripts/lab.py find-log <run folder>` then `python scripts/lab.py receipts <log>`: minutes to done (the published clock: start to the last write to `NOTES.md`), raw and active minutes, tokens per model, tool calls, render commands, errors and the cost at API prices from `references/prices.json`. If the model is not in that file, add its prices from the official pricing page; never guess a price.
7. **Score blind (two runs).** `python scripts/lab.py blind <first mp4> <second mp4> --out <judge folder> [--topic <slug>]` copies them to A and B by coin flip. Move `key.sealed.json` out of that folder, then give a fresh Claude session the prompt in `references/judge-prompt.md`. Only after the scorecard is filled in, put the key back and run `python scripts/lab.py reveal <judge folder>`.
8. **Report.** A table with both runs side by side: blind score out of 60, minutes, output tokens, tool calls, renders, cost at API prices, each MUST missed, and where each run broke (from its `NOTES.md`). Then one plain recommendation: which model for volume, which for the one that has to be right.

## Hard rules

- The brief is frozen. If you change a word of `BRIEF.md`, the voiceover or the scorecard, say the result is not comparable with anyone else's. Only Moon results compare with the published ones; a new topic compares only with runs on that same topic.
- Never send anything off the computer except the one `voice` call, and only after a typed yes.
- The model is the only thing that changes between two runs: same folder contents, same skills, same effort, same prompt.
- Never state a number you did not read from a log, a file or the scorecard. Share of a subscription plan cannot be read by this tool: say "not measured".
- Dollar figures are what the tokens would cost on the API. On a subscription the user did not pay that; say so every time.
- One run is one data point. Say so, and suggest a second run before a firm verdict.
- The judge never sees the key, the run folders, the notes, the model names or `references/how-it-went.md` (its file sizes give the pair away).

## What to hand back

The path to each `renders/final.mp4`, the receipts table, the filled scorecard, the bug list with times, and the recommendation. `references/how-it-went.md` has the first published result to compare against. End with one question: **"Want to run it again on a different model or effort level?"**
