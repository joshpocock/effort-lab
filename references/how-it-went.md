# The first published result (2026-11-13)

Claude Opus 5.5 against Claude Fable 5.2, brief v1, one run each, both at high effort, started four seconds apart on one Windows PC with one graphics card. Numbers are from Claude Code's session logs (read with `lab.py receipts`) and the blind scorecard. "Start to done" is the receipts line "minutes to done": from the first line of the log to the model's last write to `NOTES.md`. To its last message it was 45.8 and 96.3 minutes.

| | Opus 5.5 | Fable 5.2 |
|---|---|---|
| Blind score, out of 60 | 41 | 46 |
| Start to done (last write to NOTES.md) | 45.6 min | 96.2 min |
| Output tokens | 127,374 | 190,581 |
| Cache-read tokens | 9,514,280 | 17,892,058 |
| Cache-write tokens (1 hour) | 272,877 | 372,495 |
| Tool calls | 57 | 102 |
| Render commands (Fable: 5 full drafts among them) | 1 | 10 |
| Final file | 72.6 MB | 32.7 MB |
| Cost at API prices | $6.63 | $17.16 |

Scores by axis (Opus, Fable): hook 6 and 7, sync 9 and 9, accuracy 7 and 8, visual craft 6 and 7, motion 7 and 7, bugs 6 and 8.

What each one did:
- **Opus 5.5** downloaded two code libraries although the brief says web access is off (its reading: a code library is not an image, video, font or model). It fixed its picture from still frames and rendered once. It lost points for one near-black frame and a data panel hidden behind the Earth.
- **Fable 5.2** checked that the internet was reachable and downloaded nothing. It wrote the film as raw shader code, hit a 70 second shader compile, got it down to about 6 seconds, then rendered five full drafts and fixed what it saw.
- Caption sync was a tie: 12 of 12 checked words on both.

Limits: both ran at the same time on one graphics card, so each slowed the other. One run per model. The share of the subscription plan each run used was not measured. The cost is what the same tokens would cost on the API, not what was paid.
