import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import lab  # noqa: E402


def run(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        lab.main(list(argv))
    return buf.getvalue()


def write_log(path):
    rows = [
        {"type": "user", "timestamp": "2026-01-01T10:00:00.000Z", "message": {"content": "go"}},
        {"type": "assistant", "timestamp": "2026-01-01T10:01:00.000Z", "message": {
            "id": "m1", "model": "claude-opus-5-5",
            "usage": {"input_tokens": 10, "output_tokens": 1000, "cache_read_input_tokens": 100000,
                      "cache_creation_input_tokens": 5000, "cache_creation": {"ephemeral_1h_input_tokens": 5000}},
            "content": [{"type": "tool_use", "id": "t1", "input": {"command": "npx hyperframes@0.8.222 render --quality draft"}}]}},
        # the same message id again (Claude Code logs one line per content block): must not be counted twice
        {"type": "assistant", "timestamp": "2026-01-01T10:01:01.000Z", "message": {
            "id": "m1", "model": "claude-opus-5-5",
            "usage": {"input_tokens": 10, "output_tokens": 1000, "cache_read_input_tokens": 100000,
                      "cache_creation_input_tokens": 5000, "cache_creation": {"ephemeral_1h_input_tokens": 5000}},
            "content": [{"type": "tool_use", "id": "t2", "input": {"command": "ls"}}]}},
        {"type": "user", "timestamp": "2026-01-01T10:30:00.000Z", "message": {
            "content": [{"type": "tool_result", "tool_use_id": "t2", "is_error": True, "content": "Exit code 1"}]}},
    ]
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\nnot json\n", encoding="utf-8")


class Receipts(unittest.TestCase):
    def test_counts_each_message_once(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "s.jsonl"
            write_log(log)
            r = lab.read_receipts(log)
        self.assertEqual(r["tokens"]["output"], 1000)
        self.assertEqual(r["tokens"]["cache_write_1h"], 5000)
        self.assertEqual(r["tokens"]["cache_write_5m"], 0)
        self.assertEqual(r["tool_calls"], 2)
        self.assertEqual(r["render_commands"], 1)
        self.assertEqual(r["tool_errors"], 1)
        self.assertEqual(r["minutes_start_to_last_model_message"], 1.0)   # stops at the last model message, not the last log line
        self.assertEqual(r["models"], ["claude-opus-5-5"])

    def test_cost_matches_the_published_run(self):
        # the two real runs from 2026-11-13, priced from references/prices.json
        prices = json.loads(lab.PRICES.read_text(encoding="utf-8"))["models"]
        opus = {"input": 112, "output": 127374, "cache_read": 9514280, "cache_write_5m": 0, "cache_write_1h": 272877}
        fable = {"input": 162, "output": 190581, "cache_read": 17892058, "cache_write_5m": 0, "cache_write_1h": 372495}
        self.assertEqual(lab.cost_usd(opus, prices["claude-opus-5-5"]), 6.63)
        self.assertEqual(lab.cost_usd(fable, prices["claude-fable-5-2"]), 17.16)

    def test_unknown_model_gives_no_cost(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "s.jsonl"
            write_log(log)
            out = json.loads(run("receipts", str(log), "--model", "some-future-model", "--json"))
        self.assertIsNone(out["api_price_cost_usd"])
        self.assertIn("pricing page", out["note"])


def assistant(ts, mid, model, out_tokens, content=None):
    return {"type": "assistant", "timestamp": ts, "message": {
        "id": mid, "model": model, "usage": {"input_tokens": 1, "output_tokens": out_tokens,
                                             "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0},
        "content": content or []}}


def write_rows(path, rows):
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")


class BadInput(unittest.TestCase):
    def test_no_assistant_messages_is_an_error_not_zeros(self):
        with tempfile.TemporaryDirectory() as d:
            for name, text in (("plain.txt", "hello\nworld\n"), ("empty.jsonl", ""),
                               ("user-only.jsonl", json.dumps({"type": "user", "timestamp": "2026-01-01T10:00:00Z",
                                                               "message": {"content": "hi"}}) + "\n")):
                f = Path(d) / name
                f.write_text(text, encoding="utf-8")
                with self.assertRaises(SystemExit) as cm:
                    lab.read_receipts(f)
                self.assertIn("no assistant messages", str(cm.exception.code), name)

    def test_missing_file_is_a_plain_error(self):
        with self.assertRaises(SystemExit) as cm:
            lab.read_receipts(Path("does-not-exist.jsonl"))
        self.assertIn("not a file", str(cm.exception.code))

    def test_blind_refuses_the_same_video_twice(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "one.mp4").write_bytes(b"same")
            (d / "copy.mp4").write_bytes(b"same")
            for second in ("one.mp4", "copy.mp4"):
                with self.assertRaises(SystemExit):
                    run("blind", str(d / "one.mp4"), str(d / second), "--out", str(d / "judge"))
            self.assertFalse((d / "judge" / "key.sealed.json").exists())


class Clocks(unittest.TestCase):
    def test_idle_gaps_over_30_minutes_are_not_working_minutes(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "s.jsonl"
            write_rows(log, [
                {"type": "user", "timestamp": "2026-01-01T10:00:00Z", "message": {"content": "go"}},
                assistant("2026-01-01T10:10:00Z", "m1", "claude-opus-5-5", 10),
                # the window sat open overnight, then the session was resumed
                {"type": "user", "timestamp": "2026-01-02T09:00:00Z", "message": {"content": "carry on"}},
                assistant("2026-01-02T09:20:00Z", "m2", "claude-opus-5-5", 10),
            ])
            r = lab.read_receipts(log)
        self.assertEqual(r["minutes_start_to_last_model_message"], 1400.0)    # raw: 23 h 20 min
        self.assertEqual(r["minutes_active"], 30.0)                            # 10 + 20, the 22 h 50 min gap left out
        self.assertEqual(r["idle_gaps_over_30_min"], [1370.0])
        self.assertIn("1 found", lab.format_receipts(lab.price_receipts(r)))

    def test_a_gap_of_exactly_30_minutes_still_counts(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "s.jsonl"
            write_rows(log, [{"type": "user", "timestamp": "2026-01-01T10:00:00Z", "message": {"content": "go"}},
                             assistant("2026-01-01T10:30:00Z", "m1", "claude-opus-5-5", 10)])
            r = lab.read_receipts(log)
        self.assertEqual((r["minutes_start_to_last_model_message"], r["minutes_active"]), (30.0, 30.0))

    def test_done_is_the_last_successful_write_to_notes(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "s.jsonl"
            write_rows(log, [
                {"type": "user", "timestamp": "2026-01-01T10:00:00Z", "message": {"content": "go"}},
                assistant("2026-01-01T10:20:00Z", "m1", "claude-opus-5-5", 10,
                          [{"type": "tool_use", "id": "w1", "name": "Write", "input": {"file_path": "run/NOTES.md"}}]),
                {"type": "user", "timestamp": "2026-01-01T10:20:01Z", "message": {"content": [
                    {"type": "tool_result", "tool_use_id": "w1", "content": "ok"}]}},
                assistant("2026-01-01T10:30:00Z", "m2", "claude-opus-5-5", 10,
                          [{"type": "tool_use", "id": "w2", "name": "Edit", "input": {"file_path": "NOTES.md"}}]),
                {"type": "user", "timestamp": "2026-01-01T10:30:00Z", "message": {"content": [
                    {"type": "tool_result", "tool_use_id": "w2", "content": "failed", "is_error": True}]}},
                assistant("2026-01-01T10:31:00Z", "m3", "claude-opus-5-5", 10),
            ])
            r = lab.read_receipts(log)
        self.assertEqual(r["minutes_to_done"], 20.0)      # the failed edit at 10:30 does not count
        self.assertEqual(r["minutes_start_to_last_model_message"], 31.0)

    def test_no_notes_means_done_not_found(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "s.jsonl"
            write_log(log)
            r = lab.price_receipts(lab.read_receipts(log))
        self.assertIsNone(r["minutes_to_done"])
        self.assertIn("not found", lab.format_receipts(r))


class TwoModels(unittest.TestCase):
    def rows(self, second_model):
        return [{"type": "user", "timestamp": "2026-01-01T10:00:00Z", "message": {"content": "go"}},
                assistant("2026-01-01T10:01:00Z", "m1", "claude-opus-5-5", 1000000),
                assistant("2026-01-01T10:02:00Z", "m2", second_model, 1000000)]

    def test_each_model_is_reported_and_priced(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "s.jsonl"
            write_rows(log, self.rows("claude-fable-5-2"))
            out = json.loads(run("receipts", str(log), "--json"))
            text = run("receipts", str(log))
        self.assertEqual(out["models"], ["claude-fable-5-2", "claude-opus-5-5"])
        self.assertEqual(out["tokens_by_model"]["claude-opus-5-5"]["output"], 1000000)
        self.assertEqual(out["api_price_cost_by_model"], {"claude-opus-5-5": 20.0, "claude-fable-5-2": 40.0})
        self.assertEqual(out["api_price_cost_usd"], 60.0)
        self.assertIn("2 models in this log", text)
        self.assertIn("claude-fable-5-2: output 1,000,000", text)

    def test_an_unpriced_second_model_names_it_and_still_prices_the_other(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "s.jsonl"
            write_rows(log, self.rows("some-future-model"))
            out = json.loads(run("receipts", str(log), "--json"))
        self.assertIsNone(out["api_price_cost_usd"])
        self.assertEqual(out["api_price_cost_by_model"]["claude-opus-5-5"], 20.0)
        self.assertIn("some-future-model", out["note"])


class RealRun(unittest.TestCase):
    def test_bundled_sample_log_gives_the_published_numbers(self):
        r = lab.price_receipts(lab.read_receipts(lab.SAMPLE_LOG))
        self.assertEqual(r["api_price_cost_usd"], 6.63)
        self.assertEqual(r["minutes_to_done"], 45.6)                       # the published "start to done"
        self.assertEqual(r["minutes_start_to_last_model_message"], 45.8)   # the raw clock
        self.assertEqual((r["tool_calls"], r["render_commands"], r["tool_errors"]), (57, 1, 1))

    def test_sample_log_has_no_private_text(self):
        text = lab.SAMPLE_LOG.read_text(encoding="utf-8")
        for bad in ("Users", "/home/", "D:", "C:"):
            self.assertNotIn(bad, text)
        self.assertNotRegex(text, r"[\w.+-]+@[\w-]+\.[a-z]{2,}")          # no email addresses


class DoctorAndSelftest(unittest.TestCase):
    def test_doctor_prints_one_line_per_check_and_passes_or_fails(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), self.assertRaises(SystemExit) as cm:
            lab.main(["doctor"])
        lines = buf.getvalue().strip().splitlines()
        topics = len([p for p in lab.TOPICS.iterdir() if p.is_dir()]) if lab.TOPICS.is_dir() else 0
        self.assertEqual(len(lines), 8 + topics)                            # 7 checks, one per topic, and a summary
        self.assertEqual(cm.exception.code, 0 if lines[-1].endswith("all checks pass") else 1)

    def test_doctor_fails_when_tools_are_missing(self):
        real = lab.shutil.which
        lab.shutil.which = lambda name: None
        try:
            checks = {name: ok for ok, name, _ in lab.doctor_checks()}
        finally:
            lab.shutil.which = real
        self.assertFalse(any(checks[n] for n in ("node", "npx", "ffmpeg", "claude")))
        self.assertTrue(checks["python"] and checks["brief files"])
        self.assertTrue(checks["voiceover"])                                # no ffprobe: the size check still passes

    def test_voiceover_is_present_and_about_46_seconds(self):
        ok, name, detail = lab.voiceover_check(lab.BRIEF / "assets" / "narration.mp3")
        self.assertTrue(ok, detail)
        self.assertEqual(name, "voiceover")

    def test_voiceover_check_fails_on_a_missing_or_placeholder_file(self):
        real = lab.shutil.which
        lab.shutil.which = lambda name: None                                # size-only path
        try:
            with tempfile.TemporaryDirectory() as d:
                mp3 = Path(d) / "narration.mp3"
                self.assertFalse(lab.voiceover_check(mp3)[0])               # missing
                mp3.write_text("version https://git-lfs.github.com/spec/v1\n", encoding="utf-8")
                self.assertFalse(lab.voiceover_check(mp3)[0])               # a git placeholder, not audio
        finally:
            lab.shutil.which = real

    def test_selftest_passes_and_leaves_a_report(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), self.assertRaises(SystemExit) as cm:
            lab.main(["selftest"])
        self.assertEqual(cm.exception.code, 0)
        self.assertTrue(buf.getvalue().startswith("selftest PASS"))
        report = (lab.OUTPUTS / "selftest.txt").read_text(encoding="utf-8")
        self.assertIn("$6.63", report)
        self.assertTrue(report.rstrip().endswith("selftest PASS"))


class SetupAndBlind(unittest.TestCase):
    def test_setup_copies_the_frozen_brief(self):
        with tempfile.TemporaryDirectory() as d:
            run("setup", d, "--name", "opus")
            r = Path(d) / "opus"
            self.assertEqual((r / "BRIEF.md").read_bytes(), (lab.BRIEF / "BRIEF.md").read_bytes())
            for f in ("narration.mp3", "narration.words.json", "narration.txt"):
                self.assertTrue((r / "assets" / f).is_file(), f)
            with self.assertRaises(SystemExit):          # a run folder must start empty
                run("setup", d, "--name", "opus")

    def test_blind_then_reveal(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "one.mp4").write_bytes(b"first")
            (d / "two.mp4").write_bytes(b"second")
            run("blind", str(d / "one.mp4"), str(d / "two.mp4"), "--out", str(d / "judge"), "--seed", "7")
            key = json.loads((d / "judge" / "key.sealed.json").read_text(encoding="utf-8"))
            self.assertEqual({Path(v).name for v in key.values()}, {"one.mp4", "two.mp4"})
            for letter, src in key.items():
                self.assertEqual((d / "judge" / f"{letter}.mp4").read_bytes(), Path(src).read_bytes())
            self.assertTrue((d / "judge" / "SCORECARD.md").is_file())
            import os, time
            self.assertLess(abs(os.path.getmtime(d / "judge" / "A.mp4") - time.time()), 120)   # fresh date, not the render time
            self.assertIn("A = ", run("reveal", str(d / "judge")))
            with self.assertRaises(SystemExit):          # never overwrite a sealed pair
                run("blind", str(d / "one.mp4"), str(d / "two.mp4"), "--out", str(d / "judge"))

    def test_launch_line_is_the_same_for_every_model(self):
        a, b = run("launch", "model-a").strip(), run("launch", "model-b").strip()
        self.assertEqual(a.replace("model-a", "X"), b.replace("model-b", "X"))
        self.assertIn("--effort high", a)

    def test_log_folder_name(self):
        self.assertEqual(lab.encode_project("/tmp/runs/opus").split("-")[-1], "opus")


class Topics(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = lab.TOPICS
        lab.TOPICS = Path(self.tmp.name) / "topics"

    def tearDown(self):
        lab.TOPICS = self.old
        self.tmp.cleanup()

    def script(self, beats=6, words=20):
        p = Path(self.tmp.name) / "script.txt"
        p.write_text("\n".join(" ".join(["word"] * words) for _ in range(beats)) + "\n", encoding="utf-8")
        return p

    def test_alignment_becomes_words_without_punctuation(self):
        text = "Hi, there. Go!"
        al = {"characters": list(text), "character_start_times_seconds": [i * 0.1 for i in range(len(text))],
              "character_end_times_seconds": [i * 0.1 + 0.05 for i in range(len(text))]}
        words = lab.words_from_alignment(al)
        self.assertEqual([w["word"] for w in words], ["Hi", "there", "Go"])
        self.assertEqual(words[1]["start"], 0.4)

    def test_new_topic_then_brief_then_setup(self):
        run("new-topic", "sun", "--title", "What if the Sun disappeared?", "--subject", "the Sun",
            "--script", str(self.script()))
        folder = lab.TOPICS / "sun"
        (folder / "assets" / "narration.mp3").write_bytes(b"not really audio")
        words = [{"word": "word", "start": i * 0.38, "end": i * 0.38 + 0.3} for i in range(120)]
        (folder / "assets" / "narration.words.json").write_text(json.dumps({"words": words}), encoding="utf-8")
        run("build-brief", "sun")
        brief = (folder / "BRIEF.md").read_text(encoding="utf-8")
        self.assertIn("with the Sun on screen", brief)
        self.assertEqual(brief.count(": a new visual idea that shows exactly this."), 6)
        out = Path(self.tmp.name) / "runs"
        run("setup", str(out), "--name", "a", "--topic", "sun")
        self.assertTrue((out / "a" / "assets" / "narration.words.json").is_file())
        self.assertIn("sun", run("topics"))

    def test_bad_scripts_and_names_are_refused(self):
        for argv in (("new-topic", "Bad Name", "--title", "t", "--subject", "s", "--script", str(self.script())),
                     ("new-topic", "moon", "--title", "t", "--subject", "s", "--script", str(self.script())),
                     ("new-topic", "x", "--title", "t", "--subject", "s", "--script", str(self.script(beats=2))),
                     ("new-topic", "y", "--title", "t", "--subject", "s", "--script", str(self.script(words=3)))):
            with self.assertRaises(SystemExit):
                run(*argv)

    def test_voice_needs_a_yes_and_unready_topics_are_refused(self):
        run("new-topic", "spin", "--title", "t", "--subject", "the Earth", "--script", str(self.script()))
        with self.assertRaises(SystemExit):
            run("voice", "spin")
        with self.assertRaises(SystemExit):
            run("setup", str(Path(self.tmp.name) / "runs"), "--name", "b", "--topic", "spin")


if __name__ == "__main__":
    unittest.main()
