"""Fixture sharding (lead ruling: split the gates job into parallel jobs
with no loss of coverage).

Each runner (run_fixtures.py, run_ci_fixtures.py) takes --shard K/N
(1-based) and --commit SHA and writes, besides its results, a header
{suite, commit, shard: [K, N], registered: [every fixture id, in order]}.
merge_fixtures.py then proves coverage: every shard 1..N present exactly
once, the same registered list and commit in each, every registered id
run exactly once and passed.  A fixture id cannot be dropped by sharding.
"""
from __future__ import annotations

import re

SHARD = re.compile(r"^([1-9][0-9]*)/([1-9][0-9]*)$")


def parse(s):
    """'K/N' -> (K, N) with 1 <= K <= N; None -> (1, 1)"""
    if s is None:
        return 1, 1
    m = SHARD.match(s)
    if not m or not 1 <= int(m.group(1)) <= int(m.group(2)):
        raise SystemExit(f"--shard must be K/N with 1 <= K <= N, got {s!r}")
    return int(m.group(1)), int(m.group(2))


def mine(index, shard):
    """round robin: fixture number `index` (0-based, registration order)
    belongs to shard K of N when index % N == K - 1"""
    k, n = shard
    return index % n == k - 1


def header(suite, commit, shard, registered):
    return {"suite": suite, "commit": commit or "", "shard": list(shard), "registered": list(registered)}
