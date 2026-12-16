#!/usr/bin/env python3
"""Tests for merge_fixtures.py: sharding must not lose coverage."""
from __future__ import annotations

import json
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import merge_fixtures  # noqa: E402
import shard  # noqa: E402

IDS = ["P0", "N1", "N2", "N3", "N4"]
SHA = "a" * 40
CASES = []


def case(fn):
    CASES.append(fn)
    return fn


def shards(root, n=2, ids=IDS, commit=SHA, fail=(), drop=(), extra=(), header_ids=None, ks=None):
    dirs = []
    for k in (ks or range(1, n + 1)):
        d = root / f"s{k}-{len(dirs)}"
        d.mkdir()
        mine = [i for j, i in enumerate(ids) if shard.mine(j, (k, n)) and i not in drop]
        if k == 1:
            mine += list(extra)
        res = [{"id": i, "kind": "lib", "desc": "", "expect": "pass", "codes": [], "ok": i not in fail,
                "findings": []} for i in mine]
        (d / "shard.json").write_text(json.dumps(shard.header("lib", commit, (k, n), header_ids or ids)))
        (d / "fixtures.json").write_text(json.dumps(res))
        dirs.append(d)
    return dirs


def run(root, dirs, ids=IDS):
    m, bad, _demo = merge_fixtures.merge("lib", SHA, dirs, ids)
    return m, bad


@case
def complete_set_merges_in_order(root):
    m, bad = run(root, shards(root, 3))
    assert not bad and [x["id"] for x in m] == IDS, (bad, m)


@case
def missing_shard_fails(root):
    _m, bad = run(root, shards(root, 3)[:2])
    assert any("need exactly 1..3" in b for b in bad), bad


@case
def repeated_shard_fails(root):
    _m, bad = run(root, shards(root, 2, ks=[1, 1, 2]))
    assert any("need exactly 1..2" in b for b in bad) and any("ran 2 times" in b for b in bad), bad


@case
def fixture_that_did_not_run_fails(root):
    _m, bad = run(root, shards(root, 2, drop=["N3"]))
    assert any("N3 is registered but did not run" in b for b in bad), bad


@case
def unregistered_result_fails(root):
    _m, bad = run(root, shards(root, 2, extra=["X9"]))
    assert any("X9 ran but is not registered" in b for b in bad), bad


@case
def failed_fixture_fails(root):
    _m, bad = run(root, shards(root, 2, fail=["N2"]))
    assert any(b.startswith("FIXTURE_FAIL: N2") for b in bad), bad


@case
def other_commit_fails(root):
    _m, bad = run(root, shards(root, 2, commit="b" * 40))
    assert any("ran on commit" in b for b in bad), bad


@case
def shards_registering_fewer_ids_than_the_runner_lists_fail(root):
    # a shard built from a tree that lost a fixture: the runner's own list wins
    short = IDS[:-1]
    _m, bad = run(root, shards(root, 2, ids=short, header_ids=short), ids=IDS)
    assert any("the runner lists 5" in b for b in bad), bad


def main():
    fails = 0
    for fn in CASES:
        with tempfile.TemporaryDirectory(prefix="elec-sch-mf-") as td:
            try:
                fn(pathlib.Path(td))
                print(f"PASS {fn.__name__}")
            except Exception as x:  # noqa: BLE001
                fails += 1
                print(f"FAIL {fn.__name__}: {type(x).__name__}: {x}")
    print(f"test_merge_fixtures: {len(CASES) - fails}/{len(CASES)} passed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())