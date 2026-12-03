"""Copy subagent answers into llm_raw/ and audit what each subagent did.

    python scripts/collect.py <dir with *_rep*_*.md answers> <dir with subagent transcripts>

The audit keeps one row per subagent in llm_raw/audit.csv: the model that
answered, the tools it called and whether it touched any file other than its
task and its answer. A row with violation=yes must be rerun.
"""

import csv
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def audit(transcript: Path):
    models, tools, paths, usage, seen = set(), [], set(), {}, set()
    for line in transcript.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        message = entry.get("message")
        if not isinstance(message, dict) or message.get("role") != "assistant":
            continue
        if message.get("model"):
            models.add(message["model"])
        if message.get("id") and message.get("usage"):
            usage[message["id"]] = message["usage"].get("output_tokens", 0)
        for block in message.get("content") or []:
            # SubagentHandback only delivers the final "done" message.
            if (isinstance(block, dict) and block.get("type") == "tool_use"
                    and block["name"] != "SubagentHandback" and block["id"] not in seen):
                seen.add(block["id"])  # a transcript can log one call more than once
                tools.append(block["name"])
                paths.add(str(block["input"].get("file_path", "?")).replace("\\", "/"))
    return models, tools, paths, sum(usage.values())


def main(answers: Path, transcripts: Path) -> None:
    rows = []
    for t in sorted(transcripts.glob("*.jsonl")):
        models, tools, paths, tokens = audit(t)
        outs = [p for p in paths if "/llm/out/" in p]
        if len(outs) != 1:
            continue
        name = Path(outs[0]).stem
        others = [p for p in paths if "/llm/in/" not in p and p != outs[0]]
        clean = not others and set(tools) <= {"Read", "Write"} and tools.count("Write") == 1
        rows.append({"answer": name, "model": " ".join(sorted(models)), "tools": " ".join(tools),
                     "output_tokens": tokens, "violation": "no" if clean else "yes",
                     "other_paths": " ".join(others), "transcript": t.stem})
    rows.sort(key=lambda r: r["answer"])
    for answer in answers.glob("*.md"):
        arm, rep, rest = re.fullmatch(r"([BCD])_(rep\d)_(\w+)", answer.stem).groups()
        dest = ROOT / "llm_raw" / arm / rep / f"{rest}.md"
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(answer, dest)
    with (ROOT / "llm_raw/audit.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} answers audited; models: {sorted({r['model'] for r in rows})}; "
          f"violations: {[r['answer'] for r in rows if r['violation'] == 'yes']}")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
