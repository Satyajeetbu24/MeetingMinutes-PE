#!/usr/bin/env python3
"""Run prompt versions v1, v2, v3 on the 10 test transcripts.

API mode   : python run_experiments.py --provider gemini        (or openai / anthropic)
Manual mode: python run_experiments.py --provider manual        (copy-paste into any chat UI)
             python run_experiments.py --provider manual --version v3 --step 2

API keys are read from environment variables:
  GEMINI_API_KEY, OPENAI_API_KEY, ANTHROPIC_API_KEY
"""
import argparse, json, os, pathlib, re, sys, time
import urllib.request, urllib.error

ROOT = pathlib.Path(__file__).parent
PIPELINES = {
    "v1": ["v1_baseline.txt"],
    "v2": ["v2_structured.txt"],
    "v3": ["v3_extract.txt", "v3_verify.txt"],
    "v4": ["v4_extract.txt", "v4_verify.txt"],   # extract, then verify
}
DEFAULT_MODELS = {"gemini": "gemini-3.5-flash-lite", "openai": "gpt-4o-mini", "anthropic": "claude-haiku-5-5"}


def http_json(url, body, headers):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode())


def call_llm(provider, model, prompt):
    for attempt in range(6):
        try:
            if provider == "gemini":
                key = os.environ["GEMINI_API_KEY"]
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
                out = http_json(url, {"contents": [{"parts": [{"text": prompt}]}],
                                      "generationConfig": {"temperature": 0, "maxOutputTokens": 8192}},
                                {"Content-Type": "application/json"})
                cand = out["candidates"][0]
                reason = cand.get("finishReason", "STOP")
                text = "".join(p.get("text", "") for p in cand["content"]["parts"] if not p.get("thought"))
                if reason != "STOP":
                    # the reply was cut off or blocked: this is an API fault, not a prompt result, so ask again
                    print(f"   finishReason={reason}: reply was cut off, asking again...")
                    time.sleep(5)
                    continue
                return text
            if provider == "openai":
                out = http_json("https://api.openai.com/v1/chat/completions",
                                {"model": model, "temperature": 0,
                                 "messages": [{"role": "user", "content": prompt}]},
                                {"Content-Type": "application/json",
                                 "Authorization": "Bearer " + os.environ["OPENAI_API_KEY"]})
                return out["choices"][0]["message"]["content"]
            if provider == "anthropic":
                out = http_json("https://api.anthropic.com/v1/messages",
                                {"model": model, "max_tokens": 1500, "temperature": 0,
                                 "messages": [{"role": "user", "content": prompt}]},
                                {"Content-Type": "application/json",
                                 "x-api-key": os.environ["ANTHROPIC_API_KEY"],
                                 "anthropic-version": "2023-06-01"})
                return out["content"][0]["text"]
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="ignore")[:300]
            if e.code in (429, 500, 503):
                wait = 15 * (attempt + 1)
                print(f"   HTTP {e.code}, waiting {wait}s and retrying...")
                time.sleep(wait)
                continue
            sys.exit(f"API error {e.code}: {msg}")
        except KeyError as e:
            sys.exit(f"Missing environment variable or unexpected response: {e}")
    sys.exit("Too many failures, stopping.")


def clean_json_text(raw):
    """Strip code fences and surrounding text so the draft can be passed on to step 2."""
    m = re.search(r"\{.*\}", raw, re.S)
    return m.group(0) if m else raw.strip()


def out_dir(version, step, total):
    name = version if step == total else f"{version}_step{step}"
    d = ROOT / "outputs" / name
    d.mkdir(parents=True, exist_ok=True)
    return d


def fill(template, transcript, draft=""):
    return template.replace("<<TRANSCRIPT>>", transcript).replace("<<DRAFT>>", draft)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", required=True, choices=["gemini", "openai", "anthropic", "manual"])
    ap.add_argument("--model")
    ap.add_argument("--version", default="all", help="v1, v2, v3 or all")
    ap.add_argument("--step", type=int, default=0, help="manual mode only: which step to prepare (v3 has 2)")
    ap.add_argument("--only", help="run a single transcript id, e.g. t03")
    args = ap.parse_args()

    model = args.model or DEFAULT_MODELS.get(args.provider)
    versions = list(PIPELINES) if args.version == "all" else [args.version]
    ids = sorted(p.stem for p in (ROOT / "data/transcripts").glob("t*.txt"))
    if args.only:
        ids = [args.only]

    for v in versions:
        files = PIPELINES[v]
        total = len(files)
        steps = ([args.step or 1] if args.provider == "manual" else range(1, total + 1))
        for step in steps:
            template = (ROOT / "prompts" / files[step - 1]).read_text(encoding="utf-8")
            for tid in ids:
                transcript = (ROOT / "data/transcripts" / f"{tid}.txt").read_text(encoding="utf-8")
                draft = ""
                if step > 1:
                    prev = out_dir(v, step - 1, total) / f"{tid}.txt"
                    if not prev.exists():
                        sys.exit(f"Missing {prev}. Finish the previous step first.")
                    draft = clean_json_text(prev.read_text(encoding="utf-8"))
                prompt = fill(template, transcript, draft)
                if args.provider == "manual":
                    d = ROOT / "manual_prompts" / f"{v}_step{step}"
                    d.mkdir(parents=True, exist_ok=True)
                    (d / f"{tid}.txt").write_text(prompt, encoding="utf-8")
                else:
                    print(f"[{v} step {step}/{total}] {tid} ...")
                    reply = call_llm(args.provider, model, prompt)
                    (out_dir(v, step, total) / f"{tid}.txt").write_text(reply, encoding="utf-8")
                    time.sleep(1)
            if args.provider == "manual":
                dest = out_dir(v, step, total).relative_to(ROOT)
                print(f"{v} step {step}: prompts are in manual_prompts/{v}_step{step}/ . "
                      f"Paste each into a NEW chat, save the reply as {dest}/tXX.txt")
    print("Done. Next: python evaluate.py")


if __name__ == "__main__":
    main()
