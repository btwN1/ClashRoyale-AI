#!/usr/bin/env python3
"""Top-ladder meta scan through the official Clash Royale API.

Reads the global Path of Legends leaderboard, walks every player's battlelog
and counts the decks, cards and archetypes those players use - and how often
they win with them.  This is metadata only: the official API has no placement
data, so it cannot teach a bot where to put a card.

Usage:
  python meta_scan.py --players 50 --out meta/2026-12-06
  python meta_scan.py --from-json meta/2026-12-06/meta.json   # render only

The token is read from %LOCALAPPDATA%\\Clash AI\\build\\cr_api_token.txt by
default.  It must be a Clash Royale developer key whitelisted for the IP that
makes the requests (the RoyaleAPI proxy 45.79.218.79 is the usual choice).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from telemetry import classify_deck  # noqa: E402

API = "https://proxy.royaleapi.dev/v1"
DEFAULT_TOKEN = Path(os.environ.get("LOCALAPPDATA", "")) / "Clash AI" / "build" / "cr_api_token.txt"


def read_token(path: Path) -> str:
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        raise SystemExit(f"empty token file: {path}")
    return text


def get(path: str, key: str):
    req = urllib.request.Request(
        API + path,
        headers={
            "Authorization": f"Bearer {key}",
            "Accept": "application/json",
            "User-Agent": "clashroyale-ai-meta-scan/1.0",
        },
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 2:
                time.sleep(2 + attempt * 2)
                continue
            raise


def slug(name: str) -> str:
    return name.strip().casefold().replace(" ", "-").replace(".", "")


def render(result: dict, out: Path) -> None:
    """Write meta.md next to meta.json (works for fresh and cached scans)."""
    battles = int(result.get("battles") or 0)
    L = [
        "# Top-ladder meta - Path of Legends",
        "",
        f"Generated: {result.get('generated', '?')}; players {result.get('players', 0)}, ranked battles {battles}.",
        "",
        "## What the top plays",
        "",
        "| archetype | battles | win rate |",
        "|---|---|---|",
    ]
    L += [f"| {k} | {v['games']} | {v['win_rate'] * 100:.0f}% |" for k, v in result.get("archetypes", {}).items()]
    L += ["", "## How the top fares against each archetype", "", "| opponent archetype | battles | win rate |", "|---|---|---|"]
    L += [f"| {k} | {v['games']} | {v['win_rate'] * 100:.0f}% |" for k, v in result.get("vs_archetypes", {}).items()]
    L += ["", "## Cards (top 30 by usage)", "", "| card | share of decks | win rate |", "|---|---|---|"]
    L += [f"| {c['card']} | {c['use_rate'] * 100:.0f}% | {c['win_rate'] * 100:.0f}% |" for c in result.get("cards", [])]
    L += ["", "## Most played decks", ""]
    L += [
        f"{i}. {', '.join(d['cards'])} - {d['games']} battles, {d['wins']} wins, {d['players']} players"
        for i, d in enumerate(result.get("decks", []), 1)
    ]
    (out / "meta.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--players", type=int, default=50, help="leaderboard depth (default 50)")
    ap.add_argument("--out", default="meta/latest", help="output folder")
    ap.add_argument("--pause", type=float, default=0.15, help="seconds between player requests")
    ap.add_argument("--token-file", default=str(DEFAULT_TOKEN), help="path to the API token file")
    ap.add_argument("--from-json", default="", help="re-render meta.md from an existing meta.json")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    if a.from_json:
        result = json.loads(Path(a.from_json).read_text(encoding="utf-8"))
        render(result, out)
        print(f"[meta] rendered {out / 'meta.md'} from {a.from_json}", flush=True)
        return 0

    key = read_token(Path(a.token_file))
    board = get(f"/locations/global/pathoflegend/players?limit={a.players}", key).get("items") or []
    print(f"[meta] {len(board)} top players", flush=True)

    deck_stats = defaultdict(lambda: {"games": 0, "wins": 0, "players": set()})
    card_use, card_win = Counter(), Counter()
    arch = defaultdict(lambda: {"games": 0, "wins": 0})
    vs_arch = defaultdict(lambda: {"games": 0, "wins": 0})
    battles_seen = 0

    for i, p in enumerate(board, 1):
        tag = p["tag"]
        try:
            log = get("/players/" + urllib.parse.quote(tag) + "/battlelog", key)
        except Exception as e:
            print(f"[meta] {tag}: {e}", flush=True)
            continue
        for b in log if isinstance(log, list) else []:
            if b.get("type") not in ("pathOfLegend", "PvP", "ladder", "rankedWithTrophies"):
                continue
            team = (b.get("team") or [{}])[0]
            opp = (b.get("opponent") or [{}])[0]
            cards = [c.get("name", "?") for c in team.get("cards") or []]
            ocards = [c.get("name", "?") for c in opp.get("cards") or []]
            if len(cards) != 8:
                continue
            won = int(team.get("crowns") or 0) > int(opp.get("crowns") or 0)
            battles_seen += 1

            key_deck = " | ".join(sorted(cards))
            d = deck_stats[key_deck]
            d["games"] += 1
            d["wins"] += won
            d["players"].add(tag)

            for c in cards:
                card_use[c] += 1
                card_win[c] += won

            ar = classify_deck([slug(c) for c in cards])
            arch[ar]["games"] += 1
            arch[ar]["wins"] += won
            if len(ocards) == 8:
                oa = classify_deck([slug(c) for c in ocards])
                vs_arch[oa]["games"] += 1
                vs_arch[oa]["wins"] += won

        if i % 10 == 0:
            print(f"[meta] {i}/{len(board)} players, {battles_seen} ranked battles", flush=True)
        time.sleep(a.pause)

    top_decks = sorted(deck_stats.items(), key=lambda kv: (-kv[1]["games"], -kv[1]["wins"]))[:15]
    result = {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "players": len(board),
        "battles": battles_seen,
        "archetypes": {
            k: {**v, "win_rate": round(v["wins"] / v["games"], 3)}
            for k, v in sorted(arch.items(), key=lambda kv: -kv[1]["games"])
        },
        "vs_archetypes": {
            k: {**v, "win_rate": round(v["wins"] / v["games"], 3)}
            for k, v in sorted(vs_arch.items(), key=lambda kv: -kv[1]["games"])
        },
        "cards": [
            {"card": c, "use": n, "use_rate": round(n / max(battles_seen, 1), 3), "win_rate": round(card_win[c] / n, 3)}
            for c, n in card_use.most_common(30)
        ],
        "decks": [
            {"cards": k.split(" | "), "games": v["games"], "wins": v["wins"], "players": len(v["players"])}
            for k, v in top_decks
        ],
    }
    (out / "meta.json").write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
    render(result, out)
    print(json.dumps({"battles": battles_seen, "archetypes": result["archetypes"]}, indent=1, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
