"""Local Bug Triage Desk — HER Hack-Astron #10 scaffold.
Mock classifier now; 31/12 swap --endpoint to local Spark-X2.6 via SparkACEHarness
(OpenAI-compatible local endpoint). Validation gate is deterministic: schema,
allowed values, missing-field detection, fake-urgent downgrade, needs-human flags.
"""
import argparse, json, re, sys, urllib.request
from pathlib import Path

CATEGORIES = {"bug", "question", "feature-request", "account", "performance", "unknown"}
URGENCIES = {"critical", "high", "medium", "low", "needs-human"}

PROMPT = """Classify this support ticket. Reply ONLY JSON:
{"category":"bug|question|feature-request|account|performance|unknown",
 "urgency":"critical|high|medium|low|needs-human",
 "missing":["steps"|"version"|"device"], "action":"one short sentence"}
Rules: shouting URGENT alone is not urgency; missing steps/version on a bug => needs-human.
Ticket: {title}\n{body}"""

def mock_classify(t):
    text = (t["title"] + " " + t["body"]).lower()
    missing = []
    if not re.search(r"steps|reproducible|open |add item", text): missing.append("steps")
    if "version" not in text and "web" not in text: missing.append("version")
    if not re.search(r"chrome|android|iphone|windows", text): missing.append("device")
    if any(k in text for k in ["export", "how to"]): cat = "question"
    elif any(k in text for k in ["dark mode", "avatar"]): cat = "feature-request"
    elif "password" in text: cat = "account"
    elif "slow" in text: cat = "performance"
    elif len(text.split()) < 8: cat = "unknown"
    else: cat = "bug"
    if "500" in text and "blocked" in text: urg = "critical"
    elif cat in ("question", "feature-request") or "typo" in text: urg = "low"
    elif cat == "performance": urg = "medium"
    elif missing and cat in ("bug", "unknown"): urg = "needs-human"
    else: urg = "high"
    return {"category": cat, "urgency": urg, "missing": missing,
            "action": "Ask reporter for missing info" if urg == "needs-human" else "Route to owner queue"}

def endpoint_classify(t, base, model):
    payload = json.dumps({"model": model, "temperature": 0, "messages": [
        {"role": "user", "content": PROMPT.format(**t)}]}).encode()
    req = urllib.request.Request(base.rstrip("/") + "/chat/completions", data=payload,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        content = json.load(r)["choices"][0]["message"]["content"]
    return json.loads(re.search(r"\{.*\}", content, re.S).group(0))

def validate(t, out):
    """Harness-style delivery gate: returns (row, errors). Never trusts raw model output."""
    errors = []
    if out.get("category") not in CATEGORIES: errors.append("bad category")
    if out.get("urgency") not in URGENCIES: errors.append("bad urgency")
    if not isinstance(out.get("missing"), list): errors.append("missing not list")
    # fake-urgent guard: shouting without impact evidence cannot stay critical/high
    text = (t["title"] + " " + t["body"])
    if out.get("urgency") in ("critical", "high") and not re.search(
            r"500|blocked|cannot|gone|loops|wrong|never arrives", text, re.I):
        out["urgency"] = "low"; errors.append("fake-urgent downgraded")
    needs_human = out.get("urgency") == "needs-human" or bool(errors)
    return {**t, **out, "needs_human": needs_human, "gate_notes": "; ".join(errors)}, errors

def run(tickets, classify):
    rows = []
    for t in tickets:
        try:
            out = classify(t)
        except Exception as e:  # failure case: row kept, flagged, never dropped
            out = {"category": "unknown", "urgency": "needs-human", "missing": [],
                   "action": f"Classifier failed: {e}"}
        row, _ = validate(t, out)
        rows.append(row)
    return rows

def score(rows):
    ok = sum(1 for r in rows if r["category"] == r["expected"]["category"]
             and r["urgency"] == r["expected"]["urgency"])
    return ok, len(rows)

def write_outputs(rows, outdir):
    outdir.mkdir(parents=True, exist_ok=True)
    from openpyxl import Workbook
    wb = Workbook(); ws = wb.active; ws.title = "Triage"
    cols = ["id", "title", "category", "urgency", "missing", "needs_human", "action", "gate_notes"]
    ws.append(cols)
    for r in rows:
        ws.append([r["id"], r["title"], r["category"], r["urgency"],
                   ", ".join(r["missing"]), r["needs_human"], r["action"], r["gate_notes"]])
    for c in ws.columns: ws.column_dimensions[c[0].column_letter].width = 22
    wb.save(outdir / "triage.xlsx")
    ok, n = score(rows)
    lines = [f"# Local Bug Triage Desk — report", f"Rows: {n} | exact-match vs expected: {ok}/{n}",
             f"Needs-human: {sum(r['needs_human'] for r in rows)}", ""]
    lines += [f"- {r['id']} [{r['category']}/{r['urgency']}] {r['title']}"
              + (f" ⚠ needs-human ({', '.join(r['missing'])})" if r["needs_human"] else "")
              for r in rows]
    (outdir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (outdir / "rows.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--endpoint", help="local OpenAI-compatible base, e.g. http://127.0.0.1:PORT/v1")
    ap.add_argument("--model", default="Spark-X2.6-1.7B")
    a = ap.parse_args()
    root = Path(__file__).parent.parent
    tickets = json.loads((root / "data/tickets.json").read_text(encoding="utf-8"))
    classify = (lambda t: endpoint_classify(t, a.endpoint, a.model)) if a.endpoint else mock_classify
    rows = run(tickets, classify)
    write_outputs(rows, root / "output")
    ok, n = score(rows)
    print(f"{'ENDPOINT' if a.endpoint else 'MOCK'} run: {n} rows, exact {ok}/{n}, "
          f"needs-human {sum(r['needs_human'] for r in rows)} -> output/triage.xlsx + report.md")
