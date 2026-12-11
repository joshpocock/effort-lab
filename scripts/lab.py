#!/usr/bin/env python3
"""Effort Lab: make a faceless space "what if" Short in code on any topic, run the same frozen brief on one or two
Claude models, and read the receipts. The Moon brief in brief/ is the frozen benchmark; new topics live in topics/.

    python lab.py doctor                             check Python, Node 22+, npx, ffmpeg, the claude CLI, the brief files and the voiceover
    python lab.py selftest                           prove the tools work on the bundled sample log (one PASS line)
    python lab.py new-topic sun --title "What if the Sun disappeared?" --subject "the Sun" --script sun.txt
                                                     start a new topic from your own script (one beat per line)
    python lab.py voice sun --yes                    make its voiceover and word timings with ElevenLabs (sends the script text)
    python lab.py build-brief sun                    write the topic's BRIEF.md once its voiceover and word timings are in place
    python lab.py topics                             list the topics and whether each one is ready to run
    python lab.py setup RUNS_DIR --name opus [--topic sun]
                                                     make a clean run folder with the brief and the voiceover (default: moon)
    python lab.py launch claude-opus-5-5             print the exact line that starts a run (same for every model)
    python lab.py find-log RUNS_DIR/opus             find Claude Code's session log for that run folder
    python lab.py receipts SESSION.jsonl             time, tokens, tool calls, renders, errors and API-price cost
    python lab.py blind opus/renders/final.mp4 fable/renders/final.mp4 --out judge
                                                     copy the two videos to judge/A.mp4 and judge/B.mp4 by coin flip
    python lab.py reveal judge                       show which model was A and which was B

Standard library only (Python 3.8+). Every file stays on your computer. The one exception is `voice`, which sends your
script text (never anything else) to ElevenLabs with your own key, and only when you pass --yes.
"""
import base64
import os
import urllib.error
import urllib.request
import argparse
import datetime
import filecmp
import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BRIEF = ROOT / "brief"
TOPICS = ROOT / "topics"
SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")
DEFAULT_VOICE = "JBFqnCBsd6RMkjVDRZzb"     # ElevenLabs stock voice George, the Moon Short's narrator
DEFAULT_VOICE_MODEL = "eleven_v4"
PRICES = ROOT / "references" / "prices.json"
SAMPLE_LOG = ROOT / "tests" / "fixtures" / "opus-run-2026-11-13.jsonl"
OUTPUTS = ROOT / "tests" / "outputs"
BRIEF_FILES = ("BRIEF.md", "SCORECARD.md", "assets/narration.mp3", "assets/narration.words.json", "assets/narration.txt")
SKILLS = ("hyperframes", "hyperframes-core", "hyperframes-animation", "hyperframes-cli", "hyperframes-audio")
PROMPT = ("Read BRIEF.md in this folder and make the video it describes. Work only inside this folder. "
          "You are done when renders/final.mp4 exists and meets every MUST in the brief. Then write NOTES.md: "
          "what you built, what broke and how you fixed it, and anything left unfinished.")
RENDER = re.compile(r"hyperframes(?:@[0-9A-Za-z.-]+)? +render(?![0-9A-Za-z_-])")
FLAGS = "--effort high --setting-sources project --permission-mode bypassPermissions --disallowedTools Agent,Task,WebSearch,WebFetch"
IDLE_MINUTES = 30          # a gap longer than this between two log events is idle time, not work
NOTES_TOOLS = ("Write", "Edit", "MultiEdit")


def fail(message):
    """Stop with a plain message (exit code 1), never a traceback."""
    sys.exit(f"error: {message}")


def launch_line(model):
    return f'claude "{PROMPT}" --model {model} {FLAGS}'


# ---------------------------------------------------------------- doctor and selftest


def _version(cmd):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        return (out.stdout or out.stderr).strip().splitlines()[0] if (out.stdout or out.stderr).strip() else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def doctor_checks():
    """Each check is (ok, name, detail). Nothing here starts a model run or downloads anything."""
    checks = []
    py = sys.version_info
    checks.append((py >= (3, 8), "python", f"{py.major}.{py.minor}.{py.micro} (need 3.8 or newer)"))
    node = shutil.which("node")
    if node:
        v = _version([node, "--version"])
        m = re.match(r"v?(\d+)", v)
        checks.append((bool(m) and int(m.group(1)) >= 22, "node", f"{v or 'version unreadable'} (need 22 or newer)"))
    else:
        checks.append((False, "node", "not found on PATH: install Node 22 or newer from nodejs.org"))
    for tool, why in (("npx", "comes with Node; runs HyperFrames"),
                      ("ffmpeg", "the render and the judge use it: install it and put it on PATH"),
                      ("claude", "Claude Code: install it and sign in to a Claude plan or API account")):
        found = shutil.which(tool)
        checks.append((bool(found), tool, "found on PATH" if found else f"not found on PATH ({why})"))
    missing = [f for f in BRIEF_FILES if not (BRIEF / f).is_file()]
    checks.append((not missing, "brief files", "all 5 present" if not missing else "missing: " + ", ".join(missing)))
    checks.append(voiceover_check(BRIEF / "assets" / "narration.mp3"))
    if TOPICS.is_dir():
        for folder in sorted(p for p in TOPICS.iterdir() if p.is_dir()):
            missing = [f for f in TOPIC_FILES if not (folder / f).is_file()]
            checks.append((not missing, f"topic {folder.name}"[:12], "ready" if not missing else "missing: " + ", ".join(missing)))
    return checks


VOICE_SECONDS = 46.25          # the frozen voiceover's length
VOICE_BYTES = 741084           # its size in bytes, used when ffprobe is not installed


def voiceover_check(path):
    """The voiceover must be the real 46.25 s file, not missing, cut short or a git placeholder.
    Uses ffprobe for the length when it is on PATH, otherwise checks the size only."""
    if not path.is_file():
        return (False, "voiceover", f"{path.name} is missing: re-download the skill (the file ships in brief/assets)")
    size = path.stat().st_size
    probe = shutil.which("ffprobe")
    if probe:
        out = _version([probe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)])
        try:
            secs = float(out)
        except ValueError:
            return (False, "voiceover", f"ffprobe could not read {path.name}; the file may be damaged")
        ok = abs(secs - VOICE_SECONDS) <= 0.1
        return (ok, "voiceover", f"{secs:.2f} s (need about {VOICE_SECONDS} s)")
    ok = abs(size - VOICE_BYTES) <= VOICE_BYTES * 0.05
    return (ok, "voiceover", f"{size:,} bytes (need about {VOICE_BYTES:,}; length not checked, ffprobe not found)")


def cmd_doctor(a):
    checks = doctor_checks()
    for ok, name, detail in checks:
        print(f"{'PASS' if ok else 'FAIL'}  {name:12} {detail}")
    bad = [n for ok, n, _ in checks if not ok]
    print("doctor: all checks pass" if not bad else f"doctor: {len(bad)} check(s) failed: {', '.join(bad)}")
    sys.exit(0 if not bad else 1)


def cmd_selftest(a):
    """Receipts on the bundled sample log must give the published $6.63 and 45.6 minutes; bad input must be refused;
    setup and blind must work in a temporary folder. Writes tests/outputs/selftest.txt."""
    report, problems = [], []

    def check(ok, text):
        report.append(f"{'ok  ' if ok else 'FAIL'} {text}")
        if not ok:
            problems.append(text)

    r = price_receipts(read_receipts(SAMPLE_LOG))
    report += ["receipts on tests/fixtures/opus-run-2026-11-13.jsonl (the real Opus run, trimmed, paths removed):", "",
               format_receipts(r), ""]
    check(r["api_price_cost_usd"] == 6.63, f"cost at API price is $6.63 (got {r['api_price_cost_usd']})")
    check(r["minutes_to_done"] == 45.6, f"minutes to done is 45.6 (got {r['minutes_to_done']})")
    check((r["tool_calls"], r["render_commands"], r["tokens"]["output"]) == (57, 1, 127374),
          "57 tool calls, 1 render command, 127,374 output tokens")
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        junk = d / "not-a-log.txt"
        junk.write_text("hello\n", encoding="utf-8")
        try:
            read_receipts(junk)
            check(False, "a file with no assistant messages is refused")
        except SystemExit:
            check(True, "a file with no assistant messages is refused")
        _quiet(cmd_setup, argparse.Namespace(runs_dir=str(d), name="selftest"))
        check(all((d / "selftest" / f).is_file() for f in BRIEF_FILES), "setup copies the brief, scorecard and voiceover")
        (d / "one.mp4").write_bytes(b"first")
        (d / "two.mp4").write_bytes(b"second")
        _quiet(cmd_blind, argparse.Namespace(first=str(d / "one.mp4"), second=str(d / "two.mp4"), out=str(d / "judge"), seed=1))
        check(all((d / "judge" / f).is_file() for f in ("A.mp4", "B.mp4", "key.sealed.json", "BRIEF.md", "SCORECARD.md",
                                                       "assets/narration.words.json")), "blind makes A, B, the key and the judge files")
    verdict = "selftest PASS" if not problems else f"selftest FAIL: {'; '.join(problems)}"
    report.append("")
    report.append(verdict)
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    (OUTPUTS / "selftest.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    print(f"{verdict} ($6.63 and 45.6 min from the sample log; full report in tests/outputs/selftest.txt)"
          if not problems else verdict)
    sys.exit(0 if not problems else 1)


def _quiet(fn, ns):
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        fn(ns)


# ---------------------------------------------------------------- setup and launch


def cmd_setup(a):
    src = brief_dir(getattr(a, "topic", None))
    run = Path(a.runs_dir) / a.name
    if run.exists() and any(run.iterdir()):
        fail(f"{run} already has files in it. Pick a new name; a run folder must start empty.")
    (run / "assets").mkdir(parents=True, exist_ok=True)
    for f in ("BRIEF.md", "SCORECARD.md"):
        shutil.copy2(src / f, run / f)
    for f in ("narration.mp3", "narration.words.json", "narration.txt"):
        shutil.copy2(src / "assets" / f, run / "assets" / f)
    print(f"run folder ready: {run} (topic: {topic_name(getattr(a, 'topic', None))})")
    print("next:")
    print(f"  1. cd \"{run}\"")
    print("  2. install the HyperFrames skills into this folder's .claude/skills: npx hyperframes@0.8.222 skills")
    print("     (keep these five: " + ", ".join(SKILLS) + ")")
    print("  3. read this before step 4: the line runs with permission checks off inside this folder, and one run")
    print("     used 45 to 96 minutes of model time on our tests ($6.63 to $17.16 at API prices; on a plan it counts")
    print("     against your usage limit). Then start the run:")
    print("     " + launch_line("<model>"))
    print("     <model> is claude-opus-5-5 or claude-fable-5-2 (any Claude model id works; add its price to references/prices.json)")


def cmd_launch(a):
    print(launch_line(a.model))


def encode_project(path):
    """Claude Code names a project's log folder after its path, with every non-alphanumeric character as '-'."""
    return re.sub(r"[^A-Za-z0-9]", "-", str(Path(path).resolve()))


def cmd_find_log(a):
    base = Path(a.claude_home or (Path.home() / ".claude")) / "projects" / encode_project(a.run_folder)
    logs = sorted(base.glob("*.jsonl"), key=lambda p: p.stat().st_mtime) if base.is_dir() else []
    if not logs:
        fail(f"no session log found in {base}")
    print(logs[-1])


# ---------------------------------------------------------------- receipts


def parse_ts(ts):
    return datetime.datetime.fromisoformat(str(ts).replace("Z", "+00:00"))


def read_receipts(log_path):
    """Read one Claude Code session log. Refuses a file with no assistant messages.

    Three clocks, all from the log's own timestamps:
      minutes_to_done      start to the model's last successful write to NOTES.md (the published "start to done")
      minutes_raw          start to the model's last message
      minutes_active       minutes_raw without any gap over 30 minutes between two events (a resumed or idle session)
    """
    path = Path(log_path)
    if not path.is_file():
        fail(f"{path} is not a file. Pass Claude Code's session log (.jsonl); `lab.py find-log <run folder>` finds it.")
    seen, stamps, last_model = {}, [], None
    tools = renders = errors = assistant_rows = 0
    notes_calls, done = set(), None
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if not isinstance(d, dict):
            continue
        ts = None
        if d.get("timestamp"):
            try:
                ts = parse_ts(d["timestamp"])
                stamps.append(ts)
            except ValueError:
                ts = None
        msg = d.get("message") if isinstance(d.get("message"), dict) else {}
        if d.get("type") == "assistant":
            assistant_rows += 1
            model = msg.get("model")
            model = model if model and not str(model).startswith("<") else None   # "<synthetic>" is not a model
            if model and ts:
                last_model = max(last_model, ts) if last_model else ts
            if msg.get("id") and msg.get("usage"):
                seen[msg["id"]] = (model, msg["usage"])     # one count per message id (logs repeat a message per block)
            for c in msg.get("content") or []:
                if isinstance(c, dict) and c.get("type") == "tool_use":
                    tools += 1
                    inp = c.get("input") or {}
                    renders += len(RENDER.findall(str(inp.get("command", ""))))
                    target = str(inp.get("file_path", "")).replace("\\", "/").split("/")[-1]
                    if c.get("name") in NOTES_TOOLS and target == "NOTES.md":
                        notes_calls.add(c.get("id"))
        if d.get("type") == "user" and isinstance(msg.get("content"), list):
            for c in msg["content"]:
                if not (isinstance(c, dict) and c.get("type") == "tool_result"):
                    continue
                if c.get("is_error"):
                    errors += 1
                elif c.get("tool_use_id") in notes_calls and ts:
                    done = max(done, ts) if done else ts
    if not assistant_rows:
        fail(f"no assistant messages in {path}. This is not a Claude Code session log, or the run never started.")
    by_model = {}
    for model, u in seen.values():
        if model is None and not any(u.get(k) for k in ("input_tokens", "output_tokens", "cache_read_input_tokens",
                                                         "cache_creation_input_tokens")):
            continue          # a resumed session logs an empty "<synthetic>" message: it used no tokens, so skip it
        tok = by_model.setdefault(model or "unknown", {"input": 0, "output": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0})
        tok["input"] += u.get("input_tokens", 0)
        tok["output"] += u.get("output_tokens", 0)
        tok["cache_read"] += u.get("cache_read_input_tokens", 0)
        cc = u.get("cache_creation") or {}
        w5, w1 = cc.get("ephemeral_5m_input_tokens", 0), cc.get("ephemeral_1h_input_tokens", 0)
        if not (w5 or w1):                               # older logs give only the total: price it as a 5-minute write
            w5 = u.get("cache_creation_input_tokens", 0)
        tok["cache_write_5m"] += w5
        tok["cache_write_1h"] += w1
    keys = ("input", "output", "cache_read", "cache_write_5m", "cache_write_1h")
    total = {k: sum(t[k] for t in by_model.values()) for k in keys}
    start = min(stamps) if stamps else None
    end = last_model or (max(stamps) if stamps else None)   # the clock stops at the model's last message
    raw = active = 0.0
    idle = []
    if start and end:
        raw = (end - start).total_seconds() / 60
        span = sorted(t for t in stamps if start <= t <= end)
        for a, b in zip(span, span[1:]):
            gap = (b - a).total_seconds() / 60
            if gap > IDLE_MINUTES:
                idle.append(round(gap, 1))
            else:
                active += gap
    return {"models": sorted(m for m in by_model if m != "unknown"),
            "minutes_to_done": round((done - start).total_seconds() / 60, 1) if done and start else None,
            "minutes_start_to_last_model_message": round(raw, 1),
            "minutes_active": round(active, 1),
            "idle_gaps_over_30_min": idle,
            "tokens": total, "tokens_by_model": by_model, "tool_calls": tools,
            "render_commands": renders, "tool_errors": errors}


def cost_usd(tokens, price):
    """Dollars for these tokens at one model's prices (USD per million tokens)."""
    return round((tokens["input"] * price["input"] + tokens["output"] * price["output"]
                  + tokens["cache_read"] * price["cache_read"] + tokens["cache_write_5m"] * price["cache_write_5m"]
                  + tokens["cache_write_1h"] * price["cache_write_1h"]) / 1e6, 2)


def price_receipts(r, model=None):
    """Add the API-price cost: each model in the log at its own price, or every token at --model's price."""
    prices = json.loads(PRICES.read_text(encoding="utf-8"))
    table = prices["models"]
    r["prices_read_on"] = prices["read_on"]
    if model:
        r["priced_as"] = model
        r["api_price_cost_usd"] = cost_usd(r["tokens"], table[model]) if model in table else None
        if model not in table:
            r["note"] = f"no price for model {model!r} in references/prices.json: add it from the official pricing page"
        return r
    by = {m: (cost_usd(t, table[m]) if m in table else None) for m, t in r["tokens_by_model"].items()}
    r["api_price_cost_by_model"] = by
    missing = sorted(m for m, c in by.items() if c is None)
    r["api_price_cost_usd"] = None if missing else round(sum(by.values()), 2)
    if missing:
        r["note"] = (f"no price for {', '.join(repr(m) for m in missing)} in references/prices.json: "
                     "add it from the official pricing page")
    return r


def format_receipts(r):
    lines = [f"{'model':17} " + (", ".join(r["models"]) or "unknown")]
    if len(r["models"]) > 1:
        lines.append(f"{'':17} {len(r['models'])} models in this log: tokens and cost for each are below the totals")
    done = r["minutes_to_done"]
    lines.append(f"{'minutes to done':17} " + (f"{done} (start to the model's last write to NOTES.md)" if done is not None
                                               else "not found (no write to NOTES.md in this log)"))
    lines.append(f"{'minutes raw':17} {r['minutes_start_to_last_model_message']} (start to the model's last message)")
    idle = r["idle_gaps_over_30_min"]
    lines.append(f"{'minutes active':17} {r['minutes_active']} (raw minus gaps over {IDLE_MINUTES} min: "
                 + (f"{len(idle)} found, {round(sum(idle), 1)} min left out)" if idle else "none found)"))
    for k, v in r["tokens"].items():
        lines.append(f"{k:17} {v:,}")
    lines += [f"{'tool calls':17} {r['tool_calls']}", f"{'render commands':17} {r['render_commands']}",
              f"{'tool errors':17} {r['tool_errors']}"]
    by = r.get("api_price_cost_by_model") or {}
    if len(r["tokens_by_model"]) > 1:
        for m, t in r["tokens_by_model"].items():
            c = by.get(m)
            lines.append(f"  {m}: output {t['output']:,}, cache_read {t['cache_read']:,}, "
                         + (f"${c:.2f} at API price" if c is not None else "no price in references/prices.json"))
    if r["api_price_cost_usd"] is None:
        lines.append(f"{'cost':17} {r['note']}")
    else:
        how = f", every token priced as {r['priced_as']}" if r.get("priced_as") else ""
        lines.append(f"{'cost at API price':17} ${r['api_price_cost_usd']:.2f} (prices read {r['prices_read_on']}{how}; "
                     "on a subscription you did not pay this)")
    return "\n".join(lines)


def cmd_receipts(a):
    r = price_receipts(read_receipts(a.log), a.model)
    print(json.dumps(r, indent=1) if a.json else format_receipts(r))


# ---------------------------------------------------------------- topics (any space "what if")

TOPIC_FILES = ("topic.json", "BRIEF.md", "SCORECARD.md", "assets/narration.mp3", "assets/narration.words.json",
               "assets/narration.txt")


def topic_name(topic):
    return topic or "moon"


def brief_dir(topic):
    """The folder a run copies from: brief/ for the frozen Moon benchmark, topics/<slug>/ for any other topic."""
    if topic in (None, "", "moon"):
        return BRIEF
    folder = TOPICS / topic
    if not folder.is_dir():
        fail(f"no topic called '{topic}'. Make it with: python scripts/lab.py new-topic {topic} --title ... --script ...")
    missing = [f for f in TOPIC_FILES if not (folder / f).is_file()]
    if missing:
        fail(f"topic '{topic}' is not ready, missing: {', '.join(missing)}. Run `voice` (or add your own voiceover "
             f"and word timings), then `build-brief {topic}`.")
    return folder


def read_beats(text):
    beats = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if not 4 <= len(beats) <= 8:
        fail(f"the script needs 4 to 8 beats, one per line (got {len(beats)}). The first line is the hook.")
    words = sum(len(b.split()) for b in beats)
    if not 80 <= words <= 170:
        fail(f"the script is {words} words. Aim for 100 to 140 (about 40 to 55 seconds of voice).")
    return beats


def cmd_new_topic(a):
    if not SLUG.match(a.slug) or a.slug == "moon":
        fail("the topic name must be lowercase letters, numbers and dashes (and not 'moon', the frozen benchmark)")
    folder = TOPICS / a.slug
    if folder.exists() and any(folder.iterdir()):
        fail(f"{folder} already exists. Pick a new name; a topic is frozen once it has been run.")
    beats = read_beats(Path(a.script).read_text(encoding="utf-8"))
    (folder / "assets").mkdir(parents=True, exist_ok=True)
    (folder / "assets" / "narration.txt").write_text("\n".join(beats) + "\n", encoding="utf-8")
    meta = {"slug": a.slug, "title": a.title, "subject": a.subject, "created": datetime.date.today().isoformat(),
            "facts": a.facts or ""}
    (folder / "topic.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(f"topic started: {folder}")
    print("next: check every fact in assets/narration.txt, then make the voiceover:")
    print(f"  python scripts/lab.py voice {a.slug} --yes      (sends the script text to ElevenLabs with ELEVENLABS_API_KEY)")
    print(f"  or put your own assets/narration.mp3 and assets/narration.words.json there, then: build-brief {a.slug}")


def words_from_alignment(alignment):
    """ElevenLabs character timings -> [{word, start, end}], punctuation stripped like the Moon file."""
    chars = alignment["characters"]
    starts = alignment["character_start_times_seconds"]
    ends = alignment["character_end_times_seconds"]
    words, cur, t0, t1 = [], "", None, None
    for ch, s0, s1 in zip(chars, starts, ends):
        if ch.isspace():
            if cur:
                words.append((cur, t0, t1))
            cur, t0 = "", None
            continue
        if t0 is None:
            t0 = s0
        cur += ch
        t1 = s1
    if cur:
        words.append((cur, t0, t1))
    out = []
    for w, s0, s1 in words:
        clean = w.strip(".,!?;:\"()[]")
        if clean:
            out.append({"word": clean, "start": round(s0, 3), "end": round(s1, 3)})
    return out


def cmd_voice(a):
    folder = TOPICS / a.topic
    txt = folder / "assets" / "narration.txt"
    if not txt.is_file():
        fail(f"no topic '{a.topic}' with a script. Start it with new-topic first.")
    if (folder / "assets" / "narration.mp3").exists():
        fail(f"topic '{a.topic}' already has a voiceover. A topic's voice is frozen once made; start a new topic to change it.")
    if not a.yes:
        fail("this sends the script text in assets/narration.txt to ElevenLabs with your own API key and uses your "
             "ElevenLabs characters. Nothing else is sent. Re-run with --yes to go ahead.")
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        fail("set ELEVENLABS_API_KEY first, or make the voiceover any way you like and add your own "
             "assets/narration.mp3 and assets/narration.words.json")
    beats = read_beats(txt.read_text(encoding="utf-8"))
    text = " ".join(beats)
    body = json.dumps({"text": text, "model_id": a.model}).encode()
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{a.voice_id}/with-timestamps?output_format=mp3_44100_128",
        data=body, headers={"xi-api-key": key, "Content-Type": "application/json"})
    try:
        data = json.loads(urllib.request.urlopen(req, timeout=180).read())
    except urllib.error.HTTPError as e:
        fail(f"ElevenLabs said {e.code}: {e.read()[:300].decode('utf-8', 'replace')}")
    except (urllib.error.URLError, OSError) as e:
        fail(f"could not reach ElevenLabs: {e}")
    (folder / "assets" / "narration.mp3").write_bytes(base64.b64decode(data["audio_base64"]))
    words = words_from_alignment(data.get("alignment") or data["normalized_alignment"])
    (folder / "assets" / "narration.words.json").write_text(json.dumps(
        {"text": text, "voice": f"ElevenLabs voice {a.voice_id}, {a.model}", "words": words}, indent=1), encoding="utf-8")
    print(f"voiceover made: {len(words)} words, ends at {words[-1]['end']:.2f} s")
    _build_brief(a.topic)


def audio_seconds(path, words):
    probe = shutil.which("ffprobe")
    if probe:
        try:
            return float(_version([probe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]))
        except ValueError:
            pass
    return words[-1]["end"] + 0.3


def _build_brief(topic):
    folder = TOPICS / topic
    meta = json.loads((folder / "topic.json").read_text(encoding="utf-8"))
    words = json.loads((folder / "assets" / "narration.words.json").read_text(encoding="utf-8"))["words"]
    beats = read_beats((folder / "assets" / "narration.txt").read_text(encoding="utf-8"))
    secs = audio_seconds(folder / "assets" / "narration.mp3", words)
    if not 30 <= secs <= 62:
        fail(f"the voiceover is {secs:.2f} s. Keep it between 30 and 60 seconds.")
    lo, hi = round(secs + 0.05, 1), round(secs + 1.75, 1)
    beat_lines = "\n".join(f'   - "{b}": a new visual idea that shows exactly this.' for b in beats)
    brief = f"""# Brief: "{meta['title']}" (effort-lab topic brief, {meta['created']})

You are making a finished faceless YouTube Short, the kind a space or "what if" channel posts. A real
narration track is provided. Your job is the whole picture: every visual, the captions, the timing, the render.

## Inputs (in this folder)
- `assets/narration.mp3`: the voiceover, {secs:.2f} seconds. It is the only audio in the video.
- `assets/narration.words.json`: every spoken word with its start and end time in seconds.
- `assets/narration.txt`: the script, one beat per line.
- `.claude/skills/`: the HyperFrames skills. Read them before you build.

## MUST (a miss on any of these is a failed run)
1. Output `renders/final.mp4`: 1080x1920, 30 fps, H.264, length {lo} to {hi} seconds.
2. The narration is the only audio, starting at 0.0 s, in sync, not cut off.
3. Rendered with HyperFrames: `npx hyperframes@0.8.222` (HTML, CSS, JS; Three.js allowed). No other renderer.
4. Every visual is made in code inside this folder. No downloaded images, video, fonts or models (web
   access is off). System fonts and anything you draw or generate yourself are fine.
5. Captions: the spoken words on screen, word by word, each word appearing or highlighted within 0.15 s
   of its time in `narration.words.json`. Readable on a phone: never cut off, never off screen.
6. Frame 0 is already a strong picture (not black, not a title card), with {meta['subject']} on screen.
7. A new visual idea for each beat below, changing on that beat's first word:
{beat_lines}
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
"""
    (folder / "BRIEF.md").write_text(brief, encoding="utf-8")
    card = (BRIEF / "SCORECARD.md").read_text(encoding="utf-8")
    card = re.sub(r"\| Accuracy \|[^|]*\|",
                  "| Accuracy | The science on screen matches the narration, line by line, and adds nothing it does not say |",
                  card)
    (folder / "SCORECARD.md").write_text(card, encoding="utf-8")
    print(f"BRIEF.md written for '{topic}' ({secs:.2f} s voiceover, {len(beats)} beats). Ready: "
          f"python scripts/lab.py setup <runs folder> --name <run> --topic {topic}")


def cmd_build_brief(a):
    folder = TOPICS / a.topic
    for f in ("topic.json", "assets/narration.txt", "assets/narration.mp3", "assets/narration.words.json"):
        if not (folder / f).is_file():
            fail(f"topic '{a.topic}' is missing {f}")
    _build_brief(a.topic)


def cmd_topics(a):
    print("moon      ready   What if the Moon disappeared? (the frozen benchmark, brief/)")
    if not TOPICS.is_dir():
        return
    for folder in sorted(p for p in TOPICS.iterdir() if p.is_dir()):
        missing = [f for f in TOPIC_FILES if not (folder / f).is_file()]
        title = ""
        if (folder / "topic.json").is_file():
            title = json.loads((folder / "topic.json").read_text(encoding="utf-8")).get("title", "")
        print(f"{folder.name:9} {'ready  ' if not missing else 'not yet'} {title}"
              + ("" if not missing else f"  (missing: {', '.join(missing)})"))


# ---------------------------------------------------------------- blind judging


def cmd_blind(a):
    out = Path(a.out)
    pair = [Path(a.first), Path(a.second)]
    for p in pair:
        if not p.is_file():
            fail(f"not found: {p}")
    if pair[0].resolve() == pair[1].resolve() or filecmp.cmp(pair[0], pair[1], shallow=False):
        fail("the two videos are the same file. Pass the two different renders.")
    if (out / "key.sealed.json").exists():
        fail(f"{out} already holds a blind pair. Use a new folder.")
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(a.seed) if a.seed is not None else random.SystemRandom()
    if rng.random() < 0.5:
        pair.reverse()
    key = {}
    for letter, src in zip("AB", pair):
        dst = out / f"{letter}{src.suffix}"
        shutil.copyfile(src, dst)                    # plain copy: the render times would give the order away
        key[letter] = str(src)
    (out / "key.sealed.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    src = brief_dir(getattr(a, "topic", None))
    for f in ("SCORECARD.md", "BRIEF.md"):
        shutil.copy2(src / f, out / f)
    (out / "assets").mkdir(exist_ok=True)
    shutil.copy2(src / "assets" / "narration.words.json", out / "assets" / "narration.words.json")
    print(f"blind pair ready in {out}: A{pair[0].suffix} and B{pair[1].suffix}, plus BRIEF.md, SCORECARD.md and assets/narration.words.json")
    sizes = [round((out / f"{l}{p.suffix}").stat().st_size / 1e6, 1) for l, p in zip("AB", pair)]
    if min(sizes) and max(sizes) / min(sizes) > 1.5:
        print(f"note: A is {sizes[0]} MB and B is {sizes[1]} MB. If anyone knows each model's file size, that gives the pair away.")
        print("      Keep sizes out of the judge's reach (do not give it references/how-it-went.md).")
    print("Move key.sealed.json somewhere the judge cannot read before you start the judge, then use references/judge-prompt.md.")


def cmd_reveal(a):
    key = Path(a.folder) / "key.sealed.json"
    if not key.is_file():
        fail(f"no key.sealed.json in {a.folder} (put it back to reveal)")
    for letter, src in json.loads(key.read_text(encoding="utf-8")).items():
        print(f"{letter} = {src}")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Effort Lab: a faceless space what-if Short on any topic, any two Claude models, real receipts.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("doctor", help="check Python, Node 22+, npx, ffmpeg, the claude CLI, the brief files and the voiceover length")
    s.set_defaults(fn=cmd_doctor)
    s = sub.add_parser("selftest", help="run receipts on the bundled sample log and check setup and blind (one PASS line)")
    s.set_defaults(fn=cmd_selftest)
    s = sub.add_parser("setup", help="make a clean run folder with the brief and voiceover")
    s.add_argument("runs_dir"); s.add_argument("--name", required=True)
    s.add_argument("--topic", help="a topic from topics/ (default: moon, the frozen benchmark)"); s.set_defaults(fn=cmd_setup)
    s = sub.add_parser("new-topic", help="start a new space what-if topic from your own script (one beat per line)")
    s.add_argument("slug"); s.add_argument("--title", required=True)
    s.add_argument("--subject", required=True, help="what must be on screen at frame 0, e.g. 'the Sun'")
    s.add_argument("--script", required=True, help="a text file, 4 to 8 beats, one per line, the hook first")
    s.add_argument("--facts", help="where the facts come from (kept in topic.json for the judge and for you)")
    s.set_defaults(fn=cmd_new_topic)
    s = sub.add_parser("voice", help="make a topic's voiceover and word timings with ElevenLabs (needs --yes)")
    s.add_argument("topic"); s.add_argument("--voice-id", default=DEFAULT_VOICE)
    s.add_argument("--model", default=DEFAULT_VOICE_MODEL)
    s.add_argument("--yes", action="store_true"); s.set_defaults(fn=cmd_voice)
    s = sub.add_parser("build-brief", help="write a topic's BRIEF.md from its script, voiceover and word timings")
    s.add_argument("topic"); s.set_defaults(fn=cmd_build_brief)
    s = sub.add_parser("topics", help="list topics and whether each is ready")
    s.set_defaults(fn=cmd_topics)
    s = sub.add_parser("launch", help="print the line that starts a run")
    s.add_argument("model"); s.set_defaults(fn=cmd_launch)
    s = sub.add_parser("find-log", help="find Claude Code's session log for a run folder")
    s.add_argument("run_folder"); s.add_argument("--claude-home"); s.set_defaults(fn=cmd_find_log)
    s = sub.add_parser("receipts", help="time, tokens, tool calls, renders, errors, API-price cost")
    s.add_argument("log"); s.add_argument("--model", help="price every token as this model (default: each model at its own price)")
    s.add_argument("--json", action="store_true"); s.set_defaults(fn=cmd_receipts)
    s = sub.add_parser("blind", help="copy two videos to A and B by coin flip")
    s.add_argument("first"); s.add_argument("second"); s.add_argument("--out", required=True)
    s.add_argument("--seed", type=int); s.add_argument("--topic", help="the topic both videos were made from (default: moon)")
    s.set_defaults(fn=cmd_blind)
    s = sub.add_parser("reveal", help="show which video was A and which was B")
    s.add_argument("folder"); s.set_defaults(fn=cmd_reveal)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
