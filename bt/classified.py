"""Read results/survivor_classification.csv and check it against the survivors."""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def classification() -> dict[str, str]:
    """{mutant name: verdict}"""
    out = {}
    with (ROOT / "results/survivor_classification.csv").open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            module, qual = row["function"].split(".", 1)
            mangled = "xǁ" + qual.replace(".", "ǁ") if "." in qual else f"x_{qual}"
            for number in row["mutants"].split():
                out[f"boltons.{module}.{mangled}__mutmut_{number}"] = row["verdict"]
    return out


def equivalent() -> set[str]:
    return {m for m, verdict in classification().items() if verdict == "equivalent"}


def main() -> None:
    check = json.loads((ROOT / "results/survivor_check.json").read_text(encoding="utf-8"))["survivors"]
    verdicts = classification()
    missing, extra = set(check) - set(verdicts), set(verdicts) - set(check)
    wrong = [m for m, v in check.items() if v["difference"] and verdicts.get(m) == "equivalent"]
    print(f"{len(verdicts)} classified: {len(equivalent())} equivalent, "
          f"{len(verdicts) - len(equivalent())} under-tested; unclassified {sorted(missing)}, "
          f"not survivors {sorted(extra)}, contradicted by an input {wrong}")
    if missing or extra or wrong:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
