# HER #10 real run on Muse VM — 22/12/2026

## Done for real (no PC needed)
- Official model downloaded to VM: XHToken/Spark-X2.6-1.7B-GGUF
  `Spark-X2.6-1.7B-Q4_K_M.gguf`, 1,686 MB, HF revision 547ea7e236a6021ff027eab8e393f1bc38b6de81,
  sha256 7abd9859c10924be3c583945456fa9b25d0569484876105a7b7376f7938fffb7 (evidence/model-sha256.txt).
- Ran locally on VM CPU via llama.cpp (llama-cpp-python 0.3.38), n_ctx=8192, 4 threads,
  thinking disabled (`</think>`), temperature 0. Load 2.9s (warm), inference 92.2s / 12 tickets.
- Prompt v1: exact-match 4/12. Prompt v2 (category/urgency/missing rules spelled out): **9/12**,
  needs-human 3, validation gate downgraded fake-urgent T-001 + T-011. Mock was 11/12.
  Misses v2: T-001 (high→gate low, expected needs-human), T-005 (medium vs high),
  T-011 (bug/critical→gate low, expected unknown/needs-human).
- Artifacts: output-real/triage.xlsx + report.md + rows.json;
  evidence/raw-model-outputs.json (verbatim), run-log.txt, run-summary.json, walkthrough.png.
- Tests 6/6 pass.

## NOT done — the one remaining step
SparkACEHarness itself was cloned (commit 9f77f678277b483671c6e49aefe53f853eefc379) but NOT
installed/run: the cloned content failed the VM's execution-risk check, so running/installing
it needs Luân's explicit go-ahead. Also its Quick Start lists only macOS ARM64 + Windows x64
(Node 24.11+, pnpm 11, `pnpm web`, first launch fetches prebuilt runtime) — Linux VM is not a
listed platform, so even with approval it may not run here; fallback is Luân's Windows PC.
Rules require Harness + local Spark evidence (20%) — the llama.cpp run alone is NOT submittable
as-is; do not claim Harness evidence until the Harness actually runs.

## Remaining to submit (03/01, after audit)
1. Luân approves running SparkACEHarness code (VM attempt first; Windows PC only if VM fails).
2. Run same 12 tickets inside Harness, screenshot Settings→Models + workbench + output.
3. Fill SUBMISSION_TEMPLATE.md with real numbers, HF Discussion on XHToken/Spark-X2.6-1.7B-GGUF
   + registration comment on Issue #7. Nothing posted yet.

## Harness run — 22/12 evening (Luân approved VM route)
- Installed SparkACEHarness on VM: pnpm 11.5.2 frozen lockfile, uv 0.11.19 linux-x64
  (official sha256 verified), patched resources/local-model/runtime.json +linux-x64 cpu,
  built llama fork (pinned commit) -> resources/local-model/runtime/linux-x64/llama-server.
- Isolated SPARKACEHARNESS_HOME=run/harness-home, empty workspace, no credentials,
  toolMode confirm ("Ask every time"), context 16384, output 4096, CPU 4 threads.
  Model hardlinked from existing VM copy, not re-downloaded.
- Ran 12 tickets as 12 Harness conversations (prompt v2). Exact-match 9/12 after gate,
  needs-human 2 (T-001 model needs-human, T-011 gate fake-urgent downgrade critical->low).
  Scorer = category+urgency exact: misses T-005 (account vs bug), T-008 (high vs needs-human),
  T-011 (low after gate vs needs-human). Missing-field extras on several rows, see rows.json.
- Slow on VM CPU: ~190-600s/ticket, total client 4509s. Reasoning text saved separately.
- Evidence: run/evidence-harness/ (models/settings/workbench/conversation screenshots,
  raw-harness-outputs.json, run-summary.json, logs), output-harness/triage.xlsx+report.md.
- Nothing posted to HF / Issue #7. Audit + submission still pending.
