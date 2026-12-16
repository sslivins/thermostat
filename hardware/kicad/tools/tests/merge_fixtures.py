#!/usr/bin/env python3
"""Merge sharded fixture results and prove coverage (lead ruling: split the
gates job with no loss of coverage).

    merge_fixtures.py --suite lib|ci --commit SHA --expect-ids FILE --out DIR SHARD_DIR...

--expect-ids is the runner's own --list output at this commit, taken
independently of the shards: the shards' registered list must equal it.

Each SHARD_DIR holds the runner's shard.json and fixtures.json (lib) or
ci_fixtures.json (ci).  Fails (exit 1, FIXTURE_COVERAGE / FIXTURE_FAIL) when
a shard is missing or repeated, the shards disagree on N, the registered id
list or the commit, the commit is not SHA, an id ran twice or never, an id
ran that is not registered, or any fixture failed.  Writes the merged
fixtures.json/.md (or ci_fixtures.json/.md, plus the C0 demo outputs) to
DIR, the files the gates artifact used to carry.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import shutil
import sys

NAMES = {"lib": "fixtures", "ci": "ci_fixtures"}


def merge(suite, commit, shard_dirs, expect_ids=None):
    """-> (merged results in registration order or None, problems, demo dir)"""
    name = NAMES[suite]
    bad, heads, runs, demo = [], [], [], None
    for d in map(pathlib.Path, shard_dirs):
        try:
            h = json.loads((d / "shard.json").read_text())
            r = json.loads((d / f"{name}.json").read_text())
        except (OSError, ValueError) as e:
            bad.append(f"FIXTURE_COVERAGE: {d}: unreadable shard output ({e})")
            continue
        if not isinstance(h, dict) or h.get("suite") != suite or not isinstance(r, list):
            bad.append(f"FIXTURE_COVERAGE: {d}: not a {suite} shard")
            continue
        heads.append((d, h))
        runs.append((d, r))
        if (d / "demo").is_dir():
            demo = d / "demo"
    if bad or not heads:
        return None, bad or ["FIXTURE_COVERAGE: no shard outputs"], demo
    n = {tuple(h["shard"])[1] for _d, h in heads}
    reg = {tuple(h["registered"]) for _d, h in heads}
    if len(n) != 1:
        bad.append(f"FIXTURE_COVERAGE: shards disagree on N: {sorted(n)}")
    if len(reg) != 1:
        bad.append("FIXTURE_COVERAGE: shards disagree on the registered fixture list")
    for d, h in heads:
        if h.get("commit") != commit:
            bad.append(f"FIXTURE_COVERAGE: {d}: ran on commit {h.get('commit')!r}, not {commit}")
    if bad:
        return None, bad, demo
    (total,) = n
    (registered,) = reg
    if expect_ids is not None and list(registered) != list(expect_ids):
        bad.append(f"FIXTURE_COVERAGE: the shards registered {len(registered)} id(s), the runner lists "
                   f"{len(expect_ids)} at this commit (missing {sorted(set(expect_ids) - set(registered))[:10]})")
    ks = sorted(h["shard"][0] for _d, h in heads)
    if ks != list(range(1, total + 1)):
        bad.append(f"FIXTURE_COVERAGE: shards {ks} present, need exactly 1..{total} once each")
    seen = {}
    for d, r in runs:
        for x in r:
            seen.setdefault(x.get("id"), []).append(x)
    for i in sorted(set(seen) - set(registered), key=str):
        bad.append(f"FIXTURE_COVERAGE: {i} ran but is not registered")
    for i in registered:
        if i not in seen:
            bad.append(f"FIXTURE_COVERAGE: {i} is registered but did not run")
        elif len(seen[i]) > 1:
            bad.append(f"FIXTURE_COVERAGE: {i} ran {len(seen[i])} times")
    merged = [seen[i][0] for i in registered if i in seen]
    for x in merged:
        if x.get("ok") is not True:
            bad.append(f"FIXTURE_FAIL: {x['id']} expect={x.get('expect')} got={x.get('codes')}")
    return merged, bad, demo


def write(suite, merged, out, demo):
    out.mkdir(parents=True, exist_ok=True)
    name = NAMES[suite]
    (out / f"{name}.json").write_text(json.dumps(merged, indent=1) + "\n")
    if suite == "lib":
        lines = ["| Fixture | Kind | Description | Expected | Emitted codes | Result |", "|---|---|---|---|---|---|"]
        for r in merged:
            lines.append(f"| {r['id']} | {r['kind']} | {r['desc']} | `{r['expect']}` | "
                         f"{', '.join(f'`{c}`' for c in r['codes']) or '—'} | {'pass' if r['ok'] else '**FAIL**'} |")
    else:
        lines = ["| Case | Description | Expected | Emitted codes | Result |", "|---|---|---|---|---|"]
        for r in merged:
            lines.append(f"| {r['id']} | {r['desc']} | `{r['expect']}` | "
                         f"{', '.join(f'`{c}`' for c in r['codes']) or '—'} | {'pass' if r['ok'] else '**FAIL**'} |")
    (out / f"{name}.md").write_text("\n".join(lines) + "\n")
    if demo is not None:
        if (out / "demo").exists():
            shutil.rmtree(out / "demo")
        shutil.copytree(demo, out / "demo")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", choices=sorted(NAMES), required=True)
    ap.add_argument("--commit", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--expect-ids", required=True, help="the runner's --list output at this commit")
    ap.add_argument("shards", nargs="+")
    a = ap.parse_args(argv)
    ids = [x.strip() for x in pathlib.Path(a.expect_ids).read_text().splitlines() if x.strip()]
    if not ids:
        print("FIXTURE_COVERAGE: --expect-ids is empty")
        return 1
    merged, bad, demo = merge(a.suite, a.commit, a.shards, ids)
    if a.suite == "ci" and merged is not None and demo is None:
        bad.append("FIXTURE_COVERAGE: no shard carried the C0 demo outputs")
    if merged is not None:
        write(a.suite, merged, pathlib.Path(a.out), demo)
    for b in bad:
        print(b)
    label = "fixtures" if a.suite == "lib" else "ci fixtures"
    n = len(merged or [])
    ok = sum(1 for x in merged or [] if x.get("ok") is True)
    print(f"{label}: {ok}/{n} ok (merged from {len(a.shards)} shard(s))" + (f"; {len(bad)} problem(s)" if bad else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
