# Local Bug Triage Desk — HER Hack-Astron #10

A solo QA/support person's morning ticket queue, triaged entirely on their own
machine: local **Spark-X2.6-1.7B** (in SparkACEHarness) classifies each ticket,
a deterministic QA gate validates the JSON and refuses fake urgency, and the
result is a reviewable Excel + report where unsafe rows are flagged
`needs-human` instead of silently guessed. Private tickets never leave the machine.

**Measured result (real Harness run, 22 Dec 2026): 9/12 exact-match**
(category+urgency vs expected labels written before the run), 2 needs-human,
3 misses kept visible in `output-harness/report.md`. Prompt history on the
same 12 tickets: v1 4/12 → v2 9/12 → v3 8/12 (rejected). A mock classifier
scores 11/12 — mock numbers are not claimed as model scores.

## What's in this repo
- `src/triage.py` — classifier interface (mock or local endpoint) + validation gate + Excel/report writer
- `data/tickets.json` — 12 synthetic tickets (missing fields, fake-urgent, real critical; no real user data)
- `tests/test_triage.py` — gate tests, 6/6 pass
- `output-harness/` — `triage.xlsx`, `report.md`, `rows.json` from the real SparkACEHarness run
- `evidence/` — Harness screenshots (Settings → Models, workbench, conversation), raw model outputs verbatim, run summary and notes

Model weights and the SparkACEHarness checkout are **not** in this repo
(links below).

## Reproduce — mock (no model, 1 minute)
```bash
pip install openpyxl pytest
python3 src/triage.py          # writes output/triage.xlsx + report.md
python3 -m pytest tests/ -q    # 6 passed
```

## Reproduce — real local Spark run
1. Clone SparkACEHarness at commit `9f77f678277b483671c6e49aefe53f853eefc379`
   (https://github.com/XHToken/spark-ace-harness), Node 24.11+ / pnpm 11:
   `pnpm install --frozen-lockfile`, then `pnpm web`.
2. Settings → Models: import `Spark-X2.6-1.7B-Q4_K_M.gguf` (1,686 MB) from
   https://huggingface.co/XHToken/Spark-X2.6-1.7B-GGUF
   (HF revision `547ea7e236a6021ff027eab8e393f1bc38b6de81`).
   Context 16,384, tool mode "confirm / Ask every time", no credentials.
3. Send each ticket from `data/tickets.json` with prompt v2 (rules in
   `evidence/RUN_NOTES.md`), keep raw JSON, feed it through the gate in
   `src/triage.py`, or point the scaffold at a local OpenAI-compatible
   endpoint: `python3 src/triage.py --endpoint http://127.0.0.1:<port>/v1`.

Platform note, honestly: our run was on a Linux x64 VM (CPU-only, 4 threads),
which is not a listed Quick Start platform (macOS ARM64 / Windows x64). We
added a linux-x64 CPU entry to `resources/local-model/runtime.json` and built
the pinned llama fork into a linux-x64 `llama-server`; no model or Harness
logic was changed. On Windows/macOS the stock prebuilt runtime applies.
Speed was the weak point here (~190–600 s/ticket through the Harness on that
VM; the same model via llama.cpp directly did all 12 in 92.2 s, also 9/12).

## Disclosure
Human participant: Luân (Đỗ Nguyễn Thành Luân), solo. AI assistance (Muse)
helped with research, scaffold/gate code, running the local setup, and
drafting. All classification inference was local Spark-X2.6; no cloud model
classified any ticket. Spark-X2.6 and SparkACEHarness are Apache-2.0.
