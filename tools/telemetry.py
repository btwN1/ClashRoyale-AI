#!/usr/bin/env python3
"""Battle telemetry for ClashRoyale AI: state frames + opponent decks + per-archetype score.

This is the data layer the API path needs.  The official Clash Royale API does
not expose placements, so the only real placement data we can get is what the
console already reads from the emulator: /state carries tick, both players,
hand/next indices, elixir and every entity with x/y/hp/card_id.  We record that
while autoplay runs and join it with the opponent deck line the console writes
when ClashAI's RoyaleAPI lookup is enabled.

What it produces in --out:
  lines.jsonl      deduped console report lines (plays, results, latency, deck)
  frames.jsonl     compact state snapshots, one per observed game tick
  battles.jsonl    one row per finished battle: result, plays, opponent deck
  telemetry.json   aggregates: win rate by archetype, play cells, timing
  report.md        human-readable summary

Usage:
  python telemetry.py --out telemetry/run --seconds 1200 --games 2
  python telemetry.py --report telemetry/run
  python telemetry.py --analyze-only telemetry/run
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import time
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

DEFAULT_BASE = "http://127.0.0.1:8851"

BATTLE_RE = re.compile(
    r"battle over at t=([0-9.]+)s: (YOU WON|you lost|no winner yet \(tiebreak\)|.*?)(?:\.|,)?\s*(\d+) plays"
)
LATE_RE = re.compile(r"late play: landed (\d+) tick\(s\) after its target")
PLACE_RE = re.compile(
    r"placement .*?: asked native \((\d+), (\d+)\), game got \((\d+), (\d+)\), off ([0-9.]+) tiles"
)
LAT_RE = re.compile(
    r"latency .*?: frame age (\d+) ms.*?inference (\d+) ms.*?tap sent (\d+) ms.*?tap -> issued (\d+) ticks"
)
PLAY_RE = re.compile(r"t=\s*([0-9.]+)s\s+(.+?) row (\d+) col (\d+)")
PLAY_TILE_RE = re.compile(r"t=\s*([0-9.]+)s\s+(.+?)\s+tile \(\s*([0-9.]+),\s*([0-9.]+)\)")
OPP_DECK_RE = re.compile(
    r"opponent (#[0-9A-Z]+) (.+?) \((\d+) trophies\), equipped deck per API: (.+)$"
)
MISSED_RE = re.compile(r"missed (\d+) decision turn")

# Rough archetype buckets, keyed by the opponent's win condition.  A deck is
# classified by the first card family it contains, so the result is a label
# for grouping, not a claim about the opponent's exact strategy.
ARCHETYPES = (
    ("siege", {"x-bow", "mortar"}),
    ("bait", {"goblin-barrel", "goblin-gang", "skeleton-army", "princess", "goblin-drill"}),
    ("bridge_spam", {"battle-ram", "ram-rider", "bandit", "royal-ghost", "wall-breakers"}),
    ("cycle", {"hog-rider", "miner", "skeletons", "ice-spirit", "goblin-curse"}),
    ("beatdown", {"golem", "lava-hound", "electro-giant", "goblin-giant", "elixir-golem"}),
    ("air", {"balloon", "lava-hound", "phoenix"}),
    ("control", {"graveyard", "royal-giant", "mega-knight", "pekka", "goblin-cage"}),
)


def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def classify_deck(cards: list[str]) -> str:
    keys = {c.split(" (")[0].strip().casefold().replace(".", "").replace(" ", "-") for c in cards}
    # heavy win conditions decide the plan before support cards like Goblin Barrel
    order = sorted(ARCHETYPES, key=lambda a: a[0] not in ("beatdown", "control", "siege"))
    for name, needs in order:
        if keys & needs:
            return name
    return "other"


def get_json(base: str, path: str, timeout: float = 4.0):
    with urllib.request.urlopen(base + path, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def read_jsonl(path: Path) -> list[dict]:
    rows = []
    if not path.exists():
        return rows
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except Exception:
                    pass
    return rows


def append_jsonl(path: Path, rows) -> None:
    if not rows:
        return
    with path.open("a", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


class Recorder:
    def __init__(self, out: Path, base: str, frame_interval: float):
        self.out = out
        out.mkdir(parents=True, exist_ok=True)
        self.base = base.rstrip("/")
        self.frame_interval = frame_interval
        self.prev_lines = Counter()
        self.lines_total = 0
        self.frames_total = 0
        self.battles = 0
        self.last_tick = None
        self.last_frame_at = 0.0
        self.errors = 0
        self.last_report = None

    def poll_lines(self) -> None:
        try:
            rep = get_json(self.base, "/api/report_log")
        except Exception as e:
            self.errors += 1
            if self.errors % 20 == 1:
                print(f"[tel] report_log: {type(e).__name__}: {e}", flush=True)
            return
        cur = Counter(str(x) for x in (rep.get("lines") or []))
        rows = []
        for line, n in cur.items():
            for _ in range(max(0, n - self.prev_lines.get(line, 0))):
                rows.append({"ts": now_iso(), "line": line})
                if "battle over at t=" in line:
                    self.battles += 1
        self.prev_lines = cur
        self.last_report = rep
        if rows:
            append_jsonl(self.out / "lines.jsonl", rows)
            self.lines_total += len(rows)

    def poll_frame(self) -> None:
        if time.time() - self.last_frame_at < self.frame_interval:
            return
        self.last_frame_at = time.time()
        try:
            st = get_json(self.base, "/state?log=1")
        except Exception as e:
            self.errors += 1
            if self.errors % 20 == 1:
                print(f"[tel] state: {type(e).__name__}: {e}", flush=True)
            return
        if not st.get("ok"):
            return
        tick = st.get("tick")
        if tick is None:
            return
        if tick == self.last_tick:
            return
        self.last_tick = tick
        players = []
        for p in st.get("players") or []:
            players.append(
                {
                    "s": p.get("side"),
                    "el": p.get("elixir"),
                    "hand": p.get("hand_indices"),
                    "next": (p.get("next") or {}).get("card_id"),
                }
            )
        ents = []
        for e in st.get("entities") or []:
            if e.get("effect"):
                continue
            ents.append(
                [e.get("x"), e.get("y"), e.get("side"), e.get("hp"), e.get("max_hp"), e.get("card_id")]
            )
        row = {
            "ts": now_iso(),
            "t": tick,
            "side": st.get("local_side"),
            "p": players,
            "e": ents,
            "opp": st.get("opponent"),
            "pl": st.get("pending"),
        }
        append_jsonl(self.out / "frames.jsonl", [row])
        self.frames_total += 1

    def run(self, seconds: float, games: int) -> None:
        t0 = time.time()
        last_print = 0.0
        print(
            f"[tel] recording {self.base} -> {self.out} for {seconds:.0f}s (stop after {games or '?'} battles)",
            flush=True,
        )
        while True:
            elapsed = time.time() - t0
            if elapsed > seconds:
                break
            self.poll_lines()
            self.poll_frame()
            if time.time() - last_print >= 10:
                last_print = time.time()
                mode = ((self.last_report or {}).get("mode")) or "?"
                print(
                    f"[tel] {elapsed:6.0f}s mode={mode} battles={self.battles} "
                    f"frames={self.frames_total} lines={self.lines_total} errors={self.errors}",
                    flush=True,
                )
            if games and self.battles >= games:
                print(f"[tel] reached {self.battles} finished battles, stopping", flush=True)
                break
            time.sleep(0.25)


def analyze(out: Path) -> dict:
    lines = [r["line"] for r in read_jsonl(out / "lines.jsonl")]
    frames = read_jsonl(out / "frames.jsonl")

    results = []
    opponent_deck = None
    opponent_tag = None
    late, place, missed = [], [], []
    lat = defaultdict(list)
    plays = []
    for line in lines:
        m = OPP_DECK_RE.search(line)
        if m:
            opponent_tag = m.group(1)
            opponent_deck = [c.strip() for c in m.group(4).split(",")]
            continue
        m = BATTLE_RE.search(line)
        if m:
            results.append(
                {
                    "t": float(m.group(1)),
                    "result_raw": m.group(2),
                    "plays": int(m.group(3)),
                    "opponent_tag": opponent_tag,
                    "opponent_deck": opponent_deck,
                    "archetype": classify_deck(opponent_deck) if opponent_deck else "unknown",
                }
            )
            opponent_deck, opponent_tag = None, None
            continue
        m = LATE_RE.search(line)
        if m:
            late.append(int(m.group(1)))
        m = PLACE_RE.search(line)
        if m:
            place.append(float(m.group(5)))
        m = MISSED_RE.search(line)
        if m:
            missed.append(int(m.group(1)))
        m = LAT_RE.search(line)
        if m:
            lat["frame_age"].append(int(m.group(1)))
            lat["inference"].append(int(m.group(2)))
            lat["send"].append(int(m.group(3)))
            lat["tap_to_issued"].append(int(m.group(4)))
        m = PLAY_RE.search(line) or PLAY_TILE_RE.search(line)
        if m:
            plays.append({"t": float(m.group(1)), "card": m.group(2).strip()})

    def won(r: dict) -> bool | None:
        s = r["result_raw"]
        if "YOU WON" in s or "'result': 'won'" in s or s.strip() == "won":
            return True
        if "you lost" in s or "'result': 'lost'" in s or s.strip() == "lost":
            return False
        if "no winner" in s or "draw" in s:
            return None
        return None

    by_arch = defaultdict(lambda: {"battles": 0, "wins": 0, "losses": 0, "draws": 0, "plays": 0})
    for r in results:
        b = by_arch[r["archetype"]]
        b["battles"] += 1
        b["plays"] += r["plays"]
        w = won(r)
        if w is True:
            b["wins"] += 1
        elif w is False:
            b["losses"] += 1
        else:
            b["draws"] += 1
    for b in by_arch.values():
        decided = b["wins"] + b["losses"] + b["draws"]
        b["win_rate"] = round(b["wins"] / decided, 4) if decided else None
        b["plays_per_battle"] = round(b["plays"] / b["battles"], 2) if b["battles"] else None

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

    cards = Counter(p["card"] for p in plays)
    durations = [r["t"] for r in results]
    summary = {
        "generated": now_iso(),
        "lines": len(lines),
        "frames": len(frames),
        "frames_with_entities": sum(1 for f in frames if f.get("e")),
        "battles": len(results),
        "wins": sum(1 for r in results if won(r) is True),
        "losses": sum(1 for r in results if won(r) is False),
        "draws": sum(1 for r in results if won(r) is None),
        "plays_total": sum(r["plays"] for r in results) or len(plays),
        "plays_per_battle": round(sum(r["plays"] for r in results) / len(results), 2) if results else None,
        "late_ticks": stats(late),
        "placement_tiles": stats(place),
        "missed_turns": stats(missed),
        "frame_age_ms": stats(lat["frame_age"]),
        "inference_ms": stats(lat["inference"]),
        "tap_send_ms": stats(lat["send"]),
        "tap_to_issued_ticks": stats(lat["tap_to_issued"]),
        "battle_seconds": stats(durations),
        "by_archetype": dict(sorted(by_arch.items())),
        "cards_played": dict(cards.most_common(20)),
        "results": results,
    }
    (out / "telemetry.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8")
    append_jsonl(out / "battles.jsonl", results)

    L = ["# Telemetry - ClashRoyale AI", "", f"Generated: {summary['generated']}", ""]
    L.append(f"- Lines: {summary['lines']}  |  frames: {summary['frames']} ({summary['frames_with_entities']} with entities)")
    L.append(f"- Battles: **{summary['battles']}** (W {summary['wins']} / L {summary['losses']} / D {summary['draws']})")
    if summary["plays_per_battle"] is not None:
        L.append(f"- Plays per battle: **{summary['plays_per_battle']}**")
    L.append("")
    L.append("## By opponent archetype")
    L.append("")
    if not summary["by_archetype"]:
        L.append("No finished battles with a known opponent deck yet.")
    for name, b in summary["by_archetype"].items():
        wr = "?" if b["win_rate"] is None else f"{b['win_rate'] * 100:.0f}%"
        L.append(
            f"- **{name}**: {b['battles']} battles, W {b['wins']} / L {b['losses']} / D {b['draws']}, "
            f"win rate {wr}, {b['plays_per_battle']} plays/battle"
        )
    L.append("")
    L.append("## Timing / precision")
    L.append("")
    for key, label in (
        ("late_ticks", "late by, ticks"),
        ("placement_tiles", "placement error, tiles"),
        ("missed_turns", "missed turns per event"),
        ("inference_ms", "inference, ms"),
        ("frame_age_ms", "frame age, ms"),
        ("tap_send_ms", "tap send, ms"),
        ("tap_to_issued_ticks", "tap -> issued, ticks"),
    ):
        s = summary[key]
        if s:
            L.append(f"- {label}: median {s['median']} | mean {s['mean']} | p90 {s['p90']} | max {s['max']} (n={s['n']})")
    L.append("")
    L.append("## Battles")
    L.append("")
    for i, r in enumerate(results, 1):
        deck = ", ".join(r["opponent_deck"] or []) or "deck unknown (no API intel)"
        L.append(f"{i}. {r['result_raw'][:80]} at t={r['t']}s, {r['plays']} plays, archetype **{r['archetype']}**")
        L.append(f"   - opponent: {r['opponent_tag'] or '?'} - {deck}")
    (out / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    return summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="telemetry/run")
    ap.add_argument("--base", default=DEFAULT_BASE)
    ap.add_argument("--seconds", type=float, default=900)
    ap.add_argument("--games", type=int, default=0)
    ap.add_argument("--frame-interval", type=float, default=0.2)
    ap.add_argument("--report", help="recompute report for this directory")
    ap.add_argument("--analyze-only", help="alias for --report")
    a = ap.parse_args(argv)
    target = Path(a.report or a.analyze_only) if (a.report or a.analyze_only) else None
    if target is not None:
        summary = analyze(target)
        print(json.dumps({k: summary[k] for k in ("battles", "wins", "losses", "draws", "by_archetype")}, indent=1, ensure_ascii=False))
        return 0
    rec = Recorder(Path(a.out), a.base, a.frame_interval)
    try:
        rec.run(a.seconds, a.games)
    except KeyboardInterrupt:
        print("[tel] interrupted", flush=True)
    summary = analyze(Path(a.out))
    print(json.dumps({k: summary[k] for k in ("battles", "wins", "losses", "plays_per_battle", "by_archetype")}, indent=1, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
