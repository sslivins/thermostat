"""The one schema of lib/datasheets.yaml, shared by lib_check.py and
ds_text.py (1cf360b review 2): a value of the wrong YAML type is an error,
never coerced (``bytes_vary: "true"`` is a string, not the boolean, and is
rejected rather than read as either).

Doc ids match SAFE_ID (lowercase letters, digits, _ and -; they name
files).  Top level: exactly schema (1), text_tool ("pdftotext <version>"), fetched
(text) and docs (map id -> entry).  Entry keys:

  url       http(s) URL the copy was fetched from          required
  doc       document id and revision as printed            required
  pages     page count (integer)                           required
  sha256    SHA-256 of the bytes of the copy the drawing   required
            was reviewed from: the graphics evidence (a
            text hash does not cover drawings)
  bytes_vary  boolean; true: the maker stamps each download optional
  rev       == doc; required with bytes_vary true, else forbidden
  text_sha256 64 hex; required with bytes_vary true, else forbidden
  strip     list of regexes (ds_text watermark lines); bytes_vary only
  text_sha256_also  bytes_vary only: further accepted text hashes (lead
            ruling #10 7752472985: the maker serves more than one copy of
            the same revision).  A list of {text_sha256, why, ruling}: why
            says how the copies differ, ruling cites the decision; each
            enters through a reviewed commit.  No duplicates, none equal to
            text_sha256.  Any other text hash still fails.
  no_paste  list (lib_check validates the entries)          optional
"""
from __future__ import annotations

import re

TOP = {"schema", "text_tool", "fetched", "docs"}
REQ = ("url", "doc", "pages", "sha256")
OPT = {"bytes_vary", "rev", "text_sha256", "text_sha256_also", "strip", "no_paste"}
ALSO = {"text_sha256", "why", "ruling"}
HEX = re.compile(r"[0-9a-f]{64}")
# a doc id is also a file name (ds_text scratch and mismatch copies): no
# path separators, dots, "..", or absolute paths (81af588 review 1)
SAFE_ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")


def errors(d):
    """-> list of error strings ([] = valid)."""
    if not isinstance(d, dict):
        return ["datasheets.yaml: top level must be a map"]
    out = []
    if set(d) != TOP:
        out.append(f"datasheets.yaml: top-level keys must be exactly {sorted(TOP)}, got {sorted(map(str, d))}")
    if d.get("schema") != 1 or type(d.get("schema")) is not int:
        out.append(f"datasheets.yaml: schema must be the integer 1, got {d.get('schema')!r}")
    tool = d.get("text_tool")
    if not isinstance(tool, str) or not re.fullmatch(r"pdftotext \S+", tool):
        out.append(f"datasheets.yaml: text_tool must be 'pdftotext <version>', got {tool!r}")
    if not isinstance(d.get("fetched"), str) or not d["fetched"].strip():
        out.append("datasheets.yaml: fetched must be non-empty text")
    docs = d.get("docs")
    if not isinstance(docs, dict) or not docs:
        return out + ["datasheets.yaml: docs must be a non-empty map"]
    for k, v in docs.items():
        w = f"datasheets.yaml {k}"
        if not isinstance(k, str) or not SAFE_ID.fullmatch(k):
            out.append(f"{w}: id must match {SAFE_ID.pattern} (it is used as a file name)")
        if not isinstance(v, dict):
            out.append(f"{w}: entry must be a map")
            continue
        miss = [x for x in REQ if x not in v]
        extra = sorted(set(map(str, v)) - set(REQ) - OPT)
        if miss or extra:
            out.append(f"{w}: missing {miss} / unknown keys {extra}")
        if not isinstance(v.get("url"), str) or not re.match(r"https?://\S+$", v["url"]):
            out.append(f"{w}: url must be an http(s) URL, got {v.get('url')!r}")
        if not isinstance(v.get("doc"), str) or not v["doc"].strip():
            out.append(f"{w}: doc must be non-empty text, got {v.get('doc')!r}")
        if type(v.get("pages")) is not int or v["pages"] < 1:
            out.append(f"{w}: pages must be a positive integer, got {v.get('pages')!r}")
        if not isinstance(v.get("sha256"), str) or not HEX.fullmatch(v["sha256"]):
            out.append(f"{w}: sha256 must be 64 lowercase hex (the reviewed copy's bytes), got {v.get('sha256')!r}")
        if "no_paste" in v and not isinstance(v["no_paste"], list):
            out.append(f"{w}: no_paste must be a list")
        bv = v.get("bytes_vary", False)
        if type(bv) is not bool:
            out.append(f"{w}: bytes_vary must be a YAML boolean (true/false, unquoted), got {bv!r}")
            continue
        if bv:
            if not isinstance(v.get("rev"), str) or not v["rev"].strip() or v.get("rev") != v.get("doc"):
                out.append(f"{w}: bytes_vary needs rev equal to the printed doc revision "
                           f"({v.get('rev')!r} vs doc {v.get('doc')!r})")
            if not isinstance(v.get("text_sha256"), str) or not HEX.fullmatch(v["text_sha256"]):
                out.append(f"{w}: bytes_vary needs text_sha256 (64 hex), got {v.get('text_sha256')!r}")
            also = v.get("text_sha256_also", [])
            if not isinstance(also, list) or not also and "text_sha256_also" in v:
                out.append(f"{w}: text_sha256_also must be a non-empty list of {sorted(ALSO)} maps")
            else:
                seen = {v.get("text_sha256")}
                for i, a in enumerate(also):
                    ww = f"{w} text_sha256_also[{i}]"
                    if not isinstance(a, dict) or set(map(str, a)) != ALSO:
                        out.append(f"{ww}: keys must be exactly {sorted(ALSO)}")
                        continue
                    h = a["text_sha256"]
                    if not isinstance(h, str) or not HEX.fullmatch(h):
                        out.append(f"{ww}: text_sha256 must be 64 hex, got {h!r}")
                    elif h in seen:
                        out.append(f"{ww}: {h} duplicates an accepted text hash")
                    seen.add(h)
                    for f in ("why", "ruling"):
                        if not isinstance(a[f], str) or len(a[f].strip()) < 8:
                            out.append(f"{ww}: {f} must say why the copies differ / cite the ruling, got {a[f]!r}")
            st = v.get("strip", [])
            if not isinstance(st, list) or any(not isinstance(s, str) for s in st):
                out.append(f"{w}: strip must be a list of regex strings")
            else:
                for s in st:
                    try:
                        re.compile(s)
                    except re.error as e:
                        out.append(f"{w}: strip regex {s!r}: {e}")
        else:
            bad = sorted({"rev", "text_sha256", "text_sha256_also", "strip"} & set(v))
            if bad:
                out.append(f"{w}: {bad} only apply with bytes_vary: true")
    return out
