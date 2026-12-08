# Contributing

Thanks for looking. The most useful contributions are **data and fixes**, not promises.

## Before you open a PR

- Keep claims tied to logs. If you report a win rate, include the folder produced by
  `tools/telemetry.py` with opponent tags removed.
- Run the tools on Windows with Python 3.10+ and the standard library only. No new runtime
  dependencies without a good reason.
- Do not add the game, the paid model, model weights, activation keys, tokens or leaked code.
  PRs containing them are closed.

## Reporting a bug

Open an issue, or message **[@OGshizik](https://t.me/OGshizik)** on Telegram for problems,
cooperation or setup help. Include:

1. what you did (Start consoles, Play, mode, emulator version);
2. the relevant lines from the battle log (redact tags);
3. the output of `Invoke-RestMethod http://127.0.0.1:8851/api/report_log`;
4. whether `frames.jsonl` was empty.

## Publishing telemetry

Sanitise before committing:

```powershell
python tools/telemetry.py --out telemetry/run --games 20
```

Replace every `#TAG` with `#OPP01`, `#OPP02`, ... and remove player names. The sample in
`samples/run20/` shows the expected shape.

## Style

- Python: standard library, type hints where they help, no global mutable state.
- Docs: short paragraphs, tables for numbers, no marketing language.
- Russian and English docs should stay in sync when both are changed.
