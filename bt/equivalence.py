"""Search for inputs that tell surviving mutants from the original code.

    python -m bt.equivalence            # writes results/survivor_check.json

Survivors = mutants alive in any arm D round 3 suite once tests coupled to the
implementation are removed. Each mutant runs in its own process on the same
deterministic inputs as the original. A difference proves the mutant is NOT
equivalent and shows the input; no difference is evidence, not proof.

Positive control: up to 12 killed mutants per function go through the same
check. The share of them it notices shows how far "no difference" can be trusted.
"""

from __future__ import annotations

import json
import os
import random
import subprocess
import sys
from collections import Counter
from pathlib import Path

from bt.mutation import located, split_mutant

ROOT = Path(__file__).resolve().parent.parent


def words(rng, alphabet, n, longest):
    return ["".join(rng.choice(alphabet) for _ in range(rng.randint(0, longest))) for _ in range(n)]


def cases(target: str):
    """Yield (label, callable) pairs that exercise one target function."""
    from datetime import date, datetime, timedelta
    from itertools import islice

    from boltons import strutils as s, timeutils as t, urlutils as u

    rng = random.Random(20261202)
    if target == "strutils.args2cmd":
        for _ in range(30000):
            a = words(rng, 'a \t"\\', rng.randint(0, 3), 6)
            yield repr(a), lambda a=a: s.args2cmd(a)
    elif target == "strutils.ellipsize":
        for text in words(rng, "ab  .,;1", 60000, 24):
            for m in (rng.randint(0, 26), rng.randint(2, 12)):
                e = rng.choice(["…", "...", ""])
                yield repr((text, m, e)), lambda x=text, m=m, e=e: s.ellipsize(x, m, ellipsis=e)
    elif target == "strutils.format_int_list":
        for _ in range(40000):
            a = [rng.randint(0, 9) for _ in range(rng.randint(0, 8))]
            yield repr(a), lambda a=a: s.format_int_list(a)
    elif target in ("strutils.singularize", "strutils.pluralize", "strutils._match_case"):
        vocab = list(s._IRR_S2P) + list(s._IRR_P2S)
        vocab += [w + e for w in words(rng, "abeiosuxyXz", 4000, 5)
                  for e in ("", "s", "y", "ies", "es", "ss", "sses", "ch", "sh", "X", "x")]
        for w in vocab:
            for f in (str, str.upper, str.title):
                yield repr(f(w)), lambda w=f(w): (s.singularize(w), s.pluralize(w))
    elif target == "timeutils.daterange":
        for _ in range(60000):
            a = date(2019, 1, 1) + timedelta(days=rng.randint(0, 800))
            b = rng.choice([None, a, a + timedelta(days=rng.randint(-90, 90))])
            step = rng.choice([rng.randint(-40, 40), timedelta(days=rng.randint(-9, 9)),
                               (rng.randint(-1, 1), rng.randint(-3, 3), rng.randint(-32, 32))])
            inc = rng.random() < 0.5
            yield repr((a, b, step, inc)), lambda a=a, b=b, c=step, i=inc: list(
                islice(t.daterange(a, b, c, i), 60))
    elif target == "timeutils.isoparse":
        for _ in range(40000):
            base = "2020-0%d-1%dT1%d:2%d:3%d" % tuple(rng.randint(1, 9) for _ in range(5))
            frac = rng.choice(["", "." + "".join(rng.choice("0123456789") for _ in range(rng.randint(1, 9)))])
            tz = rng.choice(["", "Z", "+05:30", "-0530", "+05:30:15", "-053015", "+05:30:15.25", "+0530:15"])
            yield base + frac + tz, lambda x=base + frac + tz: t.isoparse(x)
        for x in words(rng, "0123456789-T:+.Z ", 20000, 20):
            yield x, lambda x=x: t.isoparse(x)
    elif target == "timeutils.parse_timedelta":
        for x in words(rng, "0123456789.+-eE dhmsw", 120000, 10):
            yield x, lambda x=x: t.parse_timedelta(x)
    elif target in ("timeutils.relative_time", "timeutils.decimal_relative_time"):
        now = datetime(2026, 1, 1)
        for _ in range(20000):
            d = timedelta(seconds=rng.choice([1, 60, 3600, 86400, 604800]) * rng.uniform(-70, 70))
            n = rng.randint(0, 3)
            yield repr((d, n)), lambda d=d, n=n: (
                t.relative_time(now - d, now, n), t.decimal_relative_time(now - d, now, n))
    elif target == "urlutils.find_all_links":
        bits = ["www.a.com", "http://b.org/x", "ftp://c.net:21", " ", "see ", ",", "(", ")", "!", "x",
                "http://d.com:bad", "HTTPS://E.com", "&amp;", "a:b", "//z"]
        for _ in range(20000):
            text = "".join(rng.choice(bits) for _ in range(rng.randint(0, 6)))
            kw = {"with_text": rng.random() < 0.5, "default_scheme": rng.choice(["https", False]),
                  "schemes": rng.choice([(), ("http",)])}
            yield repr((text, kw)), lambda x=text, k=kw: u.find_all_links(x, **k)
    elif target in ("urlutils.unquote", "urlutils.unquote_to_bytes"):
        for x in words(rng, "%0aAfFcCeE2é ", 30000, 12):
            for enc in ("utf-8", "latin-1", None):
                yield repr((x, enc)), lambda x=x, e=enc: (
                    u.unquote(x), u.unquote(x, e), u.unquote_to_bytes(x))
    elif target.startswith("urlutils.URL.") or target == "urlutils.parse_url":
        for _ in range(20000):
            x = "".join([rng.choice(["http:", "https:", "mailto:", "", "x:"]), rng.choice(["//", ""]),
                         rng.choice(["", "u@", "u:p@", "é:%40@"]),
                         rng.choice(["a.com", "bücher.de", "[::1]", "1.2.3.4", ""]),
                         rng.choice(["", ":", ":0", ":80", ":81", ":x"]),
                         rng.choice(["", "/", "/a b/é", "/../x"]), rng.choice(["", "?a=1&b", "#f%20"])])

            def call(x=x):
                url = u.URL(x)
                return [u.parse_url(x)] + [url.to_text(q) for q in (False, True)] + [
                    url.get_authority(q, w) for q in (False, True) for w in (False, True)]
            yield x, call


def worker(target: str) -> None:
    import boltons.urlutils

    # python -m puts the working directory first, so make sure it is the mutated copy.
    assert "/mutants/" in boltons.urlutils.__file__, boltons.urlutils.__file__
    for label, call in cases(target):
        try:
            out = repr(call())
        except Exception as exc:
            out = f"{type(exc).__name__}: {exc}"
        print(json.dumps([label, out]))


def outputs(run_dir: str, target: str, mutant: str) -> list[str]:
    env = dict(os.environ, MUTANT_UNDER_TEST=mutant, PYTHONHASHSEED="0",
               PYTHONPATH=f"{run_dir}/mutants:{ROOT}", PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run([sys.executable, "-m", "bt.equivalence", "--worker", target], env=env,
                          cwd=f"{run_dir}/mutants", capture_output=True, text=True, check=True,
                          timeout=60).stdout.splitlines()


def main() -> None:
    alive, run_dir = Counter(), None
    for rep in (1, 2, 3):
        data = json.loads((ROOT / f"results/decoupled/D/rep{rep}_round3.json").read_text(encoding="utf-8"))
        alive.update(data["mutation"]["survivors"])
        run_dir = located(data["mutation"]["run_dir"])
    original, report = {}, {}
    for mutant in sorted(alive):
        target = ".".join(split_mutant(mutant))
        if target not in original:
            original[target] = outputs(run_dir, target, "")
        base = original[target]
        if not base:
            verdict = {"inputs": 0, "difference": None}
        else:
            try:
                got = outputs(run_dir, target, mutant)
            except subprocess.SubprocessError as exc:
                got = [json.dumps(["(whole run)", f"{type(exc).__name__}"])]
            diff = next(((a, b) for a, b in zip(base, got) if a != b), None)
            if diff is None and len(base) != len(got):
                diff = (f"{len(base)} results", f"{len(got)} results")
            verdict = {"inputs": len(base), "difference": diff}
        report[mutant] = {"alive_in_reps": alive[mutant], **verdict}
        print(mutant.removeprefix("boltons."), alive[mutant],
              "DIFFERENT " + str(diff)[:230] if verdict["difference"] else f"same on {verdict['inputs']}")
    control = {}
    for target, base in original.items():
        module = target.split(".")[0]
        meta = json.loads(Path(f"{run_dir}/mutants/boltons/{module}.py.meta").read_text(encoding="utf-8"))
        killed = [m for m in sorted(meta["exit_code_by_key"])
                  if ".".join(split_mutant(m)) == target and m not in alive]
        sample = random.Random(1).sample(killed, min(12, len(killed)))
        noticed = 0
        for mutant in sample:
            try:
                noticed += outputs(run_dir, target, mutant) != base
            except subprocess.SubprocessError:
                noticed += 1
        control[target] = {"killed_mutants_tried": len(sample), "noticed": noticed, "inputs": len(base)}
        print(f"control {target}: noticed {noticed} of {len(sample)} killed mutants")
    (ROOT / "results/survivor_check.json").write_text(
        json.dumps({"control": control, "survivors": report}, indent=1, ensure_ascii=False) + "\n",
        encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        worker(sys.argv[2])
    else:
        main()
