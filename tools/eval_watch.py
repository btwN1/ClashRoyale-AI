#!/usr/bin/env python3
"""Eval standard for btwn1 AI.

Polls the local console API (default 127.0.0.1:8851) and keeps a persistent,
append-only record of battle outcomes, plays, latency and placement notes.
Then computes the metrics we need to compare model / tuning variants:

  * battles, wins, losses, draws, win rate
  * plays per battle
  * late plays (share of plays that landed after their target tick)
  * placement error in tiles (median / p90 / max)
  * inference ms, tap->issued ticks, frame age ms
  * reader / mode / autoplay health

Usage (runtime python that ships with the free model has torch, but this
script only needs stdlib):

  python eval_watch.py --out eval/baseline --seconds 900 --games 5
  python eval_watch.py --report eval/baseline     # recompute report only

The raw material is <out>/lines.jsonl (report-log lines) and
<out>/samples.jsonl (state snapshots).  Everything is deduplicated by
counting occurrences inside the rolling 30-line window.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import time
import urllib.request
from collections import Counter
from pathlib import Path

BASE = "http://127.0.0.1:8851"


def get_json(path: str, timeout: float = 4.0):
    with urllib.request.urlopen(BASE + path, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


class Recorder:
    def __init__(self, out: Path):
        self.out = out
        out.mkdir(parents=True, exist_ok=True)
        self.lines_path = out / "lines.jsonl"
        self.samples_path = out / "samples.jsonl"
        self.prev = Counter()
        self.lines_total = 0
        self.battles = 0
        self.last_report = None
        self.last_state = None
        self.errors = 0

    def _append(self, path: Path, rows):
        if not rows:
            return
        with path.open("a", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")

    def poll(self):
        try:
            rep = get_json("/api/report_log")
        except Exception as e:
            self.errors += 1
            if self.errors % 10 == 1:
                print(f"[eval] report_log: {type(e).__name__}: {e}", flush=True)
            return
        cur = Counter(str(x) for x in (rep.get("lines") or []))
        new_rows = []
        for line, n in cur.items():
            delta = n - self.prev.get(line, 0)
            for _ in range(max(0, delta)):
                new_rows.append({"ts": now_iso(), "line": line})
                if "battle over at t=" in line:
                    self.battles += 1
        self.prev = cur
        if new_rows:
            self._append(self.lines_path, new_rows)
            self.lines_total += len(new_rows)
        self.last_report = rep
        return rep

    def sample_state(self):
        try:
            st = get_json("/state?log=1")
        except Exception:
            return None
        self.last_state = st
        bot = st.get("bot") or {}
        row = {
            "ts": now_iso(),
            "ok": st.get("ok"),
            "mode": bot.get("mode"),
            "model": bot.get("model"),
            "plays": bot.get("plays"),
            "last_play": bot.get("last_play"),
            "status": bot.get("status"),
            "autoplay": bot.get("autoplay"),
            "warnings": bot.get("warnings"),
            "reader_error": bot.get("reader_error"),
        }
        self._append(self.samples_path, [row])
        return st


BATTLE_RE = re.compile(r"battle over at t=([0-9.]+)s: (YOU WON|you lost|no winner yet \(tiebreak\)).*?(\d+) plays")
LATE_RE = re.compile(r"late play: landed (\d+) tick\(s\) after its target")
PLACE_RE = re.compile(r"placement .*?: asked native \((\d+), (\d+)\), game got \((\d+), (\d+)\), off ([0-9.]+) tiles")
LAT_RE = re.compile(r"latency .*?: frame age (\d+) ms.*?inference (\d+) ms.*?tap sent (\d+) ms.*?tap -> issued (\d+) ticks")
PLAY_RE = re.compile(r"t=\s*([0-9.]+)s\s+(.+?) row (\d+) col (\d+)")


def read_jsonl(path: Path):
    if not path.exists():
        return []
    rows = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except Exception:
                    pass
    return rows


def compute_metrics(out: Path) -> dict:
    lines = [r["line"] for r in read_jsonl(out / "lines.jsonl")]
    battles = []
    late = []
    place = []
    lat = {"frame_age": [], "inference": [], "send": [], "tap_to_issued": []}
    plays = []
    for line in lines:
        m = BATTLE_RE.search(line)
        if m:
            battles.append({"t": float(m.group(1)), "result": m.group(2), "plays": int(m.group(3))})
        m = LATE_RE.search(line)
        if m:
            late.append(int(m.group(1)))
        m = PLACE_RE.search(line)
        if m:
            place.append(float(m.group(5)))
        m = LAT_RE.search(line)
        if m:
            lat["frame_age"].append(int(m.group(1)))
            lat["inference"].append(int(m.group(2)))
            lat["send"].append(int(m.group(3)))
            lat["tap_to_issued"].append(int(m.group(4)))
        m = PLAY_RE.search(line)
        if m:
            plays.append({"t": float(m.group(1)), "card": m.group(2).strip(), "row": int(m.group(3)), "col": int(m.group(4))})

    wins = sum(1 for b in battles if b["result"] == "YOU WON")
    losses = sum(1 for b in battles if b["result"] == "you lost")
    draws = sum(1 for b in battles if b["result"].startswith("no winner"))
    total_plays = sum(b["plays"] for b in battles) or len(plays)
    late_total = len(late)

    def stats(xs):
        if not xs:
            return None
        xs = sorted(xs)
        return {
            "n": len(xs),
            "median": statistics.median(xs),
            "mean": round(statistics.fmean(xs), 2),
            "p90": xs[min(len(xs) - 1, int(round(0.9 * (len(xs) - 1))))],
            "max": xs[-1],
        }

    samples = read_jsonl(out / "samples.jsonl")
    modes = Counter(s.get("mode") for s in samples if s.get("mode"))
    return {
        "generated": now_iso(),
        "lines": len(lines),
        "battles": len(battles),
        "wins": wins,
        "losses": losses,
        "draws": draws,
        "win_rate": round(wins / (wins + losses + draws), 4) if battles else None,
        "plays_total": total_plays,
        "plays_per_battle": round(total_plays / len(battles), 2) if battles else None,
        "late_plays": late_total,
        "late_share": round(late_total / total_plays, 4) if total_plays else None,
        "late_ticks": stats(late),
        "placement_tiles": stats(place),
        "frame_age_ms": stats(lat["frame_age"]),
        "inference_ms": stats(lat["inference"]),
        "tap_send_ms": stats(lat["send"]),
        "tap_to_issued_ticks": stats(lat["tap_to_issued"]),
        "modes": dict(modes),
        "battle_list": battles,
    }


def write_report(out: Path, m: dict) -> None:
    (out / "metrics.json").write_text(json.dumps(m, indent=1, ensure_ascii=False), encoding="utf-8")
    L = []
    L.append("# Eval report — btwn1 AI")
    L.append("")
    L.append(f"Generated: {m['generated']}  |  source lines: {m['lines']}")
    L.append("")
    if not m["battles"]:
        L.append("No finished battles recorded yet.")
    else:
        L.append("## Score")
        L.append("")
        L.append(f"- Battles: **{m['battles']}**  (W {m['wins']} / L {m['losses']} / D {m['draws']})")
        L.append(f"- Win rate: **{m['win_rate'] * 100:.1f}%**")
        L.append(f"- Plays per battle: **{m['plays_per_battle']}** (total {m['plays_total']})")
        L.append("")
        L.append("## Timing and precision")
        L.append("")
        if m["late_share"] is not None:
            L.append(f"- Late plays: **{m['late_plays']} / {m['plays_total']} = {m['late_share'] * 100:.1f}%**")
        for key, label in (
            ("late_ticks", "late by, ticks"),
            ("placement_tiles", "placement error, tiles"),
            ("inference_ms", "inference, ms"),
            ("frame_age_ms", "frame age, ms"),
            ("tap_send_ms", "tap send, ms"),
            ("tap_to_issued_ticks", "tap -> issued, ticks"),
        ):
            s = m[key]
            if s:
                L.append(f"- {label}: median {s['median']} | mean {s['mean']} | p90 {s['p90']} | max {s['max']} (n={s['n']})")
        L.append("")
        L.append("## Battles")
        L.append("")
        for i, b in enumerate(m["battle_list"], 1):
            L.append(f"{i}. {b['result']} at t={b['t']}s, {b['plays']} plays")
    if m["modes"]:
        L.append("")
        L.append("## Observed bot modes")
        L.append("")
        for k, v in m["modes"].items():
            L.append(f"- {k}: {v} samples")
    (out / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="eval/run")
    ap.add_argument("--seconds", type=float, default=900)
    ap.add_argument("--games", type=int, default=0, help="stop after N finished battles (0 = time only)")
    ap.add_argument("--interval", type=float, default=0.7)
    ap.add_argument("--state-every", type=float, default=3.0)
    ap.add_argument("--report", help="only recompute the report for this directory")
    a = ap.parse_args(argv)
    out = Path(a.out)
    if a.report:
        m = compute_metrics(Path(a.report))
        write_report(Path(a.report), m)
        print(json.dumps({k: m[k] for k in ("battles", "wins", "losses", "win_rate", "plays_per_battle", "late_share")}, indent=1))
        return 0

    rec = Recorder(out)
    t0 = time.time()
    last_state = 0.0
    last_print = 0.0
    print(f"[eval] recording to {out} for {a.seconds:.0f}s (stop after {a.games or '∞'} battles)", flush=True)
    try:
        while True:
            elapsed = time.time() - t0
            if elapsed > a.seconds:
                break
            rep = rec.poll()
            if time.time() - last_state >= a.state_every:
                rec.sample_state()
                last_state = time.time()
            if rec.battles and time.time() - last_print >= 10:
                last_print = time.time()
                mode = ((rec.last_report or {}).get("mode")) or "?"
                print(f"[eval] {elapsed:6.0f}s mode={mode} battles={rec.battles} lines={rec.lines_total}", flush=True)
            if a.games and rec.battles >= a.games:
                print(f"[eval] reached {rec.battles} finished battles, stopping", flush=True)
                break
            time.sleep(a.interval)
    except KeyboardInterrupt:
        print("[eval] interrupted", flush=True)
    m = compute_metrics(out)
    write_report(out, m)
    print(json.dumps({k: m[k] for k in ("battles", "wins", "losses", "win_rate", "plays_per_battle", "late_share")}, indent=1), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
