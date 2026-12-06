#!/usr/bin/env python3
"""Compare two eval_watch capture folders (A/B) on the metrics that matter.

Usage:
  python compare_eval.py <baseline_dir> <candidate_dir> [--json]

It reads metrics.json when present, and lines.jsonl for the cold-start details
(unique "missed ... decision turn(s)" events and their decide time).
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import statistics
import sys


def load_metrics(d: pathlib.Path) -> dict:
    p = d / "metrics.json"
    if p.is_file():
        return json.loads(p.read_text(encoding="utf-8"))
    return {}


def load_lines(d: pathlib.Path) -> list[str]:
    p = d / "lines.jsonl"
    if not p.is_file():
        return []
    rows = []
    seen = set()
    for raw in p.read_text(encoding="utf-8").splitlines():
        if not raw.strip():
            continue
        rec = json.loads(raw)
        key = (rec.get("ts"), rec.get("line"))
        if key in seen:
            continue
        seen.add(key)
        rows.append(str(rec.get("line") or ""))
    return rows


def missed_stats(lines: list[str]) -> dict:
    events = []
    per_battle = []
    for line in lines:
        m = re.search(r"missed (\d+) decision turn\(s\) at tick (-?\d+).*?decide (\d+) ms", line)
        if m:
            events.append({"turns": int(m.group(1)), "tick": int(m.group(2)), "decide_ms": int(m.group(3)), "line": line})
    if events:
        per_battle = events
    return {
        "unique_events": len(per_battle),
        "missed_turns_total": sum(e["turns"] for e in per_battle),
        "cold_decide_ms": [e["decide_ms"] for e in per_battle],
        "events": per_battle,
    }


def summarize(d: pathlib.Path) -> dict:
    m = load_metrics(d)
    lines = load_lines(d)
    out = {
        "dir": str(d),
        "battles": m.get("battles"),
        "wins": m.get("wins"),
        "losses": m.get("losses"),
        "win_rate": m.get("win_rate"),
        "plays_per_battle": m.get("plays_per_battle"),
        "late_ticks": m.get("late_ticks"),
        "inference_ms": m.get("inference_ms"),
        "frame_age_ms": m.get("frame_age_ms"),
        "tap_to_issued_ticks": m.get("tap_to_issued_ticks"),
        "placement_tiles": m.get("placement_tiles"),
        "battle_list": m.get("battle_list"),
        "missed": missed_stats(lines),
    }
    return out


def fmt(v) -> str:
    if v is None:
        return "-"
    if isinstance(v, float):
        return f"{v:.4g}"
    return str(v)


def dist(d, key: str, sub: str) -> str:
    if not d:
        return "-"
    return fmt(d.get(key))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("baseline", type=pathlib.Path)
    ap.add_argument("candidate", type=pathlib.Path)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    b = summarize(a.baseline)
    c = summarize(a.candidate)
    if a.json:
        print(json.dumps({"baseline": b, "candidate": c}, indent=1))
        return 0
    rows = [
        ("battles", b["battles"], c["battles"]),
        ("wins", b["wins"], c["wins"]),
        ("losses", b["losses"], c["losses"]),
        ("win_rate", b["win_rate"], c["win_rate"]),
        ("plays/battle", b["plays_per_battle"], c["plays_per_battle"]),
    ]
    for name in ("late_ticks", "inference_ms", "frame_age_ms", "tap_to_issued_ticks", "placement_tiles"):
        for stat in ("median", "mean", "p90", "max"):
            rows.append((f"{name}.{stat}", (b.get(name) or {}).get(stat), (c.get(name) or {}).get(stat)))
    rows += [
        ("missed.events", b["missed"]["unique_events"], c["missed"]["unique_events"]),
        ("missed.turns_total", b["missed"]["missed_turns_total"], c["missed"]["missed_turns_total"]),
        ("missed.cold_decide_ms", b["missed"]["cold_decide_ms"], c["missed"]["cold_decide_ms"]),
    ]
    width = max(len(r[0]) for r in rows)
    print(f"{'metric'.ljust(width)}  {'baseline':>24}  {'candidate':>24}")
    for name, x, y in rows:
        print(f"{name.ljust(width)}  {fmt(x):>24}  {fmt(y):>24}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
