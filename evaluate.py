#!/usr/bin/env python3
"""Score model outputs against data/answer_key.json.

Reads  outputs/<version>/tXX.txt   (v1, v2, v3 or any folder name you add, e.g. v4)
Writes results/summary.md, results/summary.csv, results/per_transcript.csv, results/errors.md
"""
import csv, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).parent
KEY = json.loads((ROOT / "data/answer_key.json").read_text(encoding="utf-8"))
NULLISH = {"", "none", "null", "n/a", "na", "unassigned", "unknown", "tbd", "unspecified", "nobody", "no one"}


def parse(raw):
    raw = raw.strip()
    m = re.search(r"\{.*\}", raw, re.S)
    if not m:
        return None
    try:
        obj = json.loads(m.group(0))
    except Exception:
        return None
    if not isinstance(obj, dict) or not isinstance(obj.get("action_items", []), list):
        return None
    return obj


def text_matches(text, groups):
    t = (text or "").lower()
    return any(all(w in t for w in g) for g in groups)


def owner_ok(model_owner, key_owner):
    mo = (str(model_owner).strip().lower() if model_owner is not None else "")
    if key_owner is None:
        return mo in NULLISH
    return key_owner in mo


def deadline_ok(model_dl, key_dl):
    md = (str(model_dl).strip() if model_dl is not None else "")
    if key_dl is None:
        return md.lower() in NULLISH
    return md == key_dl


ISO = re.compile(r"\d{4}-\d{2}-\d{2}")
OWNER_KEYS = ["owner", "assignee", "assigned_to", "responsible", "person", "who"]
DEADLINE_KEYS = ["deadline", "due_date", "due", "date"]
TASK_KEYS = ["task", "action", "description", "item"]


def field(item, names, lenient):
    """Strict: only the first (schema) name. Lenient: accept common alternative names."""
    for n in (names if lenient else names[:1]):
        if n in item:
            return item[n]
    return None


def norm_deadline(value, lenient):
    if lenient and isinstance(value, str):
        m = ISO.search(value)
        if m:
            return m.group(0)
    return value


def score_one(tid, obj, lenient=False):
    key = KEY[tid]
    res = {"key_items": len(key["action_items"]), "matched": 0, "owner_ok": 0, "deadline_ok": 0,
           "strict_ok": 0, "extras": 0, "key_decisions": len(key["decisions"]), "decisions_ok": 0}
    errors = []
    items = [i for i in (obj or {}).get("action_items", []) if isinstance(i, dict)]
    used = set()
    for k in key["action_items"]:
        cands = [(n, i) for n, i in enumerate(items) if n not in used and text_matches(str(field(i, TASK_KEYS, lenient) or ""), k["match"])]
        if not cands:
            errors.append(f"MISSED item {k['match'][0]} (expected owner={k['owner']}, deadline={k['deadline']})")
            continue
        def _o(i): return field(i, OWNER_KEYS, lenient)
        def _d(i): return norm_deadline(field(i, DEADLINE_KEYS, lenient), lenient)
        def _t(i): return field(i, TASK_KEYS, lenient)
        best = max(cands, key=lambda c: owner_ok(_o(c[1]), k["owner"]) + deadline_ok(_d(c[1]), k["deadline"]))
        n, i = best
        used.add(n)
        res["matched"] += 1
        o = owner_ok(_o(i), k["owner"])
        d = deadline_ok(_d(i), k["deadline"])
        res["owner_ok"] += o
        res["deadline_ok"] += d
        res["strict_ok"] += (o and d)
        if not o:
            errors.append(f"WRONG OWNER for '{_t(i)}': got {_o(i)!r}, expected {k['owner']!r}")
        if not d:
            errors.append(f"WRONG DEADLINE for '{_t(i)}': got {_d(i)!r}, expected {k['deadline']!r}")
    for n, i in enumerate(items):
        if n not in used:
            res["extras"] += 1
            errors.append(f"EXTRA / INVENTED item: '{field(i, TASK_KEYS, lenient)}' (owner={field(i, OWNER_KEYS, lenient)!r}, deadline={field(i, DEADLINE_KEYS, lenient)!r})")
    decs = [d if isinstance(d, str) else json.dumps(d) for d in (obj or {}).get("decisions", [])]
    for kd in key["decisions"]:
        if any(text_matches(d, kd["match"]) for d in decs):
            res["decisions_ok"] += 1
        else:
            errors.append(f"MISSED decision: {kd['note']}")
    return res, errors


def pct(a, b):
    return "n/a" if b == 0 else f"{100 * a / b:.1f}%"


def run(lenient):
    tag = "lenient" if lenient else "strict"
    versions = sorted(p.name for p in (ROOT / "outputs").iterdir()
                      if p.is_dir() and "_step" not in p.name and any(p.glob("t*.txt")))
    if not versions:
        sys.exit("No outputs found in outputs/<version>/. Run run_experiments.py first.")
    (ROOT / "results").mkdir(exist_ok=True)
    per_rows, summary_rows, err_md = [], [], [f"# Error log ({tag} scoring)\n"]
    for v in versions:
        tot = dict(n=0, valid=0, key_items=0, matched=0, owner_ok=0, deadline_ok=0, strict_ok=0,
                   extras=0, key_decisions=0, decisions_ok=0)
        err_md.append(f"\n## {v}\n")
        for tid in sorted(KEY):
            f = ROOT / "outputs" / v / f"{tid}.txt"
            if not f.exists():
                continue
            obj = parse(f.read_text(encoding="utf-8"))
            res, errs = score_one(tid, obj, lenient)
            tot["n"] += 1
            tot["valid"] += obj is not None
            for k in res:
                tot[k] += res[k]
            per_rows.append({"version": v, "transcript": tid, "json_valid": obj is not None, **res})
            if obj is None:
                err_md.append(f"- **{tid}**: INVALID JSON (output could not be parsed)")
            for e in errs:
                err_md.append(f"- **{tid}**: {e}")
        summary_rows.append({
            "version": v,
            "json_valid": pct(tot["valid"], tot["n"]),
            "item_recall": pct(tot["matched"], tot["key_items"]),
            "owner_accuracy": pct(tot["owner_ok"], tot["matched"]),
            "deadline_accuracy": pct(tot["deadline_ok"], tot["matched"]),
            "strict_item_accuracy": pct(tot["strict_ok"], tot["key_items"]),
            "false_items": tot["extras"],
            "decision_recall": pct(tot["decisions_ok"], tot["key_decisions"]),
            "transcripts_scored": tot["n"],
        })
    suffix = "" if not lenient else "_lenient"
    cols = list(summary_rows[0].keys())
    with open(ROOT / f"results/summary{suffix}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols); w.writeheader(); w.writerows(summary_rows)
    with open(ROOT / f"results/per_transcript{suffix}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(per_rows[0].keys())); w.writeheader(); w.writerows(per_rows)
    md = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    md += ["| " + " | ".join(str(r[c]) for c in cols) + " |" for r in summary_rows]
    (ROOT / f"results/summary{suffix}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (ROOT / f"results/errors{suffix}.md").write_text("\n".join(err_md) + "\n", encoding="utf-8")
    return "\n".join(md)


def main():
    print("STRICT scoring (exact schema: owner / deadline as ISO date, as the prompt asked in V2/V3)")
    print(run(False))
    print("\nLENIENT scoring (also accepts other field names like 'assignee', and a date inside text like '2026-11-04 (Wednesday)')")
    print(run(True))
    print("\nSaved in results/: summary.md, summary_lenient.md, errors.md, errors_lenient.md, per_transcript*.csv, summary*.csv")


if __name__ == "__main__":
    main()
