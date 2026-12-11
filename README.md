# Effort Lab

A free Claude Code skill that makes a finished faceless space "what if" Short in code from one prompt: the frozen Moon brief, two more ready topics (the Sun disappearing, Earth stopping spinning), or any space topic you write. It also runs the same brief on any two Claude models so you can see which one is worth paying for, with receipts.

![Five frames from each finished Short: the Opus 5.5 run on top, the Fable 5.2 run below](docs/finished-shorts.jpg)

*Real output, not a mock-up: five frames from each finished 47 second Short, both made from this brief on 2026-11-13 with one prompt each.*

**What a run costs:** the skill is free (MIT), but every run uses your own Claude Code plan or API credits. On our two test runs that was 45.6 minutes on Opus 5.5 and 96.2 minutes on Fable 5.2, which would have cost **$6.63 and $17.16 at API prices**. On a plan you pay nothing extra, but a run counts against your usage limit. The receipts and blind-judge tools cost nothing to run.

**Claude never posts anything. Every file stays in the folder you choose, and no run starts without your typed yes. The one thing that ever leaves your computer is a new topic's script text, sent to ElevenLabs with your own key if you ask the skill to voice it.**

![Five frames from each topic Short: the Sun disappearing on top, Earth stopping spinning below](docs/topic-shorts.jpg)

*Two more Shorts made with this skill on 2026-11-16, both on Opus 5.5, from the briefs in `topics/`. Sun: 46.8 s, $5.97 at API prices. Spin: 47.2 s, $5.46. Both runs were cut off by a desktop restart about 40 minutes in and resumed with one "Continue." message, so their clocks (62.0 and 58.4 minutes to done) include a 10.5 and an 11.3 minute gap. Working time was about 51 and 47 minutes.*

## Install (Claude Code)

Paste this into Claude Code and it does the rest:

```
https://github.com/joshpocock/effort-lab

Install this skill into my Claude Code skills folder. Then run
python scripts/lab.py doctor
python scripts/lab.py selftest
from the skill folder, read tests/outputs/selftest.txt, and tell me what passed and what failed before you say it works.
Then confirm /effort-lab is available.
```

`doctor` prints one line per check (Python 3.8+, Node 22+, npx, ffmpeg, the `claude` command, the brief files, and that the voiceover is there and 46.25 seconds long) and exits 0 when all pass. `selftest` reads the bundled sample log from our Opus run and must print `selftest PASS` with $6.63 and 45.6 minutes. Neither one starts a model run or downloads anything.

### By hand

Windows (PowerShell):

```
git clone https://github.com/joshpocock/effort-lab.git "$HOME\.claude\skills\effort-lab"
```

Mac or Linux (not tested yet):

```
git clone https://github.com/joshpocock/effort-lab.git ~/.claude/skills/effort-lab
```

Then run `python scripts/lab.py doctor` and `python scripts/lab.py selftest` inside that folder.

You need Claude Code on a Claude plan or API account, Node 22 or newer (HyperFrames runs through `npx`), ffmpeg, and Python 3.8 or newer. The render happens on your computer. This is a Claude Code skill: the Claude app can read the brief but cannot render the video.

## What you get

| File | The job |
|---|---|
| `brief/BRIEF.md` | The frozen brief: a 47 second vertical Short, "What if the Moon disappeared?", six beats, eight rules |
| `brief/assets/narration.mp3` | The voiceover, 46.25 seconds (`doctor` checks it is there and the right length) |
| `brief/assets/narration.words.json` | The start and end time of every spoken word |
| `brief/SCORECARD.md` | Six scores out of 10, judged blind |
| `references/judge-prompt.md` | The prompt for the blind judge |
| `scripts/lab.py` | Checks your setup, sets up clean run folders, prints the launch line, reads the receipts, shuffles the two videos to A and B |
| `topics/sun/`, `topics/spin/` | Two more ready briefs with their voiceovers: "What if the Sun disappeared?" and "What if Earth stopped spinning?" |
| `references/how-it-went.md` | The first published result, to compare yours against |
| `docs/finished-shorts.jpg` | Frames from both finished Shorts (the picture at the top) |

For a new subject, write the script yourself (4 to 8 beats, one per line) and check the facts. `lab.py new-topic` turns it into a brief, and `lab.py voice` (or your own voiceover plus word timings) gives it a voice.

## Commands

Type `/effort-lab`, then say one of these:

| Say this | What happens |
|---|---|
| "make the Moon short" | Claude builds this Short from the brief and renders `renders/final.mp4` (45.6 minutes on Opus in our run) |
| "make the Sun short" / "make the spin short" | The same, from `topics/sun` or `topics/spin` |
| "make a what-if short about ..." | Helps you write and fact-check the script, makes the topic, voices it after your yes, then builds it |
| "run the effort lab on Opus and Fable" | Two clean folders, one run per model, receipts and a blind score |
| "what did this run cost" | Reads the session log and prices the tokens at API rates |
| "score these two videos blind" | Shuffles them to A and B and hands you the judge prompt |

It works on any two Claude models. `references/prices.json` has prices for `claude-opus-5-5` and `claude-fable-5-2`; for any other model, add its price from the official pricing page or the receipts say "no price".

## One example, start to finish

Real output from the first published run (Claude Opus 5.5 against Claude Fable 5.2, 2026-11-13, one run each). `python scripts/lab.py selftest` reproduces it from the bundled sample log:

```
$ python scripts/lab.py receipts <opus session log>
model             claude-opus-5-5
minutes to done   45.6 (start to the model's last write to NOTES.md)
minutes raw       45.8 (start to the model's last message)
minutes active    45.8 (raw minus gaps over 30 min: none found)
input             112
output            127,374
cache_read        9,514,280
cache_write_5m    0
cache_write_1h    272,877
tool calls        57
render commands   1
tool errors       1
cost at API price $6.63 (prices read 2026-11-14; on a subscription you did not pay this)
```

The Fable run: 96.2 minutes to done, 190,581 output tokens, 102 tool calls, ten render commands, $17.16. The blind judge gave Fable 46 out of 60 and Opus 41. Full table in `references/how-it-went.md`.

**Which time we publish.** "Minutes to done" runs from the first line of the session log to the model's last successful write to `NOTES.md`, the last step the brief asks for. That is the 45.6 and 96.2 we quote everywhere. "Minutes raw" runs to the model's last message (45.8 and 96.3: it said a few words after the notes). "Minutes active" leaves out any gap over 30 minutes between two log lines, so a session left open overnight or resumed the next day is not counted as work.

## The tools

`scripts/lab.py` is standard-library Python. Run `python scripts/lab.py --help`. Tests: `python -m unittest discover tests`. If you cannot run code, `references/by-hand.md` has the same steps by hand.

`receipts` refuses a file with no assistant messages (it is not a session log), names every model in a log that used more than one and prices each at its own rate, and reports raw and active minutes.

HyperFrames is HeyGen's open-source renderer (Apache 2.0). It is not included here; the brief pins `npx hyperframes@0.8.222`. Its skills come from `npx hyperframes@0.8.222 skills`; keep these five in each run folder: hyperframes, hyperframes-core, hyperframes-animation, hyperframes-cli, hyperframes-audio. That command installs the current skills, so they can differ from ours over time.

## The fine print

- The launch line runs Claude Code with permission checks off inside the run folder, so the model can work without stopping. Use an empty folder with nothing else in it.
- One run is one data point. Models vary from run to run; run it twice before you decide.
- The cost figure is what the tokens would cost on the API. On a subscription you pay in usage, and this tool cannot read your share of plan.
- Prices in `references/prices.json` are dated. Check the official pricing page and update them.
- The brief is frozen at v1. If you change it, your result is not comparable with anyone else's.
- The voiceovers were generated with ElevenLabs (the stock voice George) and are used under ElevenLabs' terms. The Sun and spin facts and their sources are in each `topic.json`. No footage, images or files from any other creator are included.
