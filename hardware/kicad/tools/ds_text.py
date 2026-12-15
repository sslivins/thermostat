#!/usr/bin/env python3
"""Normalised-text hash of maker datasheets whose bytes change per download.

Lead ruling on #10 (7746880999): maker PDFs are not committed (public repo).
Some makers re-stamp the PDF on every download or every day (TI's
ti.com/lit symlinks are regenerated daily by iText: new CreationDate and
object ids, identical text), so their byte SHA-256 cannot be reproduced.
For those datasheets.yaml records

    bytes_vary: true
    rev:        the maker's revision letter and date as printed
    text_sha256: sha256 of the normalised text (below)
    sha256:     the byte hash of the download used (informational)

Normalised text: ``pdftotext -enc UTF-8`` (poppler, version pinned by the
top-level ``text_tool`` in datasheets.yaml and checked here), lines matching
a per-download watermark pattern removed (WATERMARK below plus the entry's
optional ``strip`` regex list), then every whitespace run collapsed to one
space and the ends trimmed; SHA-256 of the UTF-8 bytes.

  ds_text.py hash FILE.pdf [--strip REGEX ...]   print the hashes (JSON)
  ds_text.py verify LIB/datasheets.yaml          CI: fresh download per
      bytes_vary entry; a text hash or page count that differs FAILS; an
      unreachable URL (HTTP error, timeout, non-PDF body) is a WARNING
      (GitHub ::warning::), never a pass; the run summary says how many
      were verified.  Exit 1 on any failure or a wrong pdftotext version.
  ds_text.py survey LIB/datasheets.yaml          fetch every entry and
      report byte match / text hash / pages (maintenance; no exit status)

Rule check, not a document review: it proves the cited text is what the
maker serves now, not that the land or pin table was read correctly.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import strictyaml  # noqa: E402

UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/120.0 Safari/537.36")
# per-download stamps seen on distributor/maker copies; a line is dropped
# only if it matches one of these in full
WATERMARK = [
    r"Downloaded (from|by) .*",
    r"Delivered by .*",
    r"Datasheet (downloaded|generated) (on|at) .*",
]


def pdftotext_version():
    r = subprocess.run(["pdftotext", "-v"], capture_output=True, text=True)
    m = re.search(r"pdftotext version (\S+)", r.stdout + r.stderr)
    return m.group(1) if m else None


def pages(pdf):
    r = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True)
    m = re.search(r"^Pages:\s+(\d+)", r.stdout, re.M)
    return int(m.group(1)) if m else None


def normalised(pdf, strip=()):
    r = subprocess.run(["pdftotext", "-enc", "UTF-8", str(pdf), "-"], capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(f"pdftotext failed: {r.stderr.decode(errors='replace')[:200]}")
    pats = [re.compile(p) for p in list(WATERMARK) + list(strip)]
    keep = [ln for ln in r.stdout.decode("utf-8", errors="strict").splitlines()
            if not any(p.fullmatch(ln.strip()) for p in pats)]
    return " ".join(" ".join(keep).split())


def hashes(pdf, strip=()):
    b = pathlib.Path(pdf).read_bytes()
    return {"bytes_sha256": hashlib.sha256(b).hexdigest(),
            "text_sha256": hashlib.sha256(normalised(pdf, strip).encode()).hexdigest(),
            "pages": pages(pdf)}


def fetch(url, dest, tries=2, timeout=90):
    """dest on success, else the reason (str)."""
    why = "?"
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/pdf,*/*"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read()
            if not body.startswith(b"%PDF"):
                why = f"body is not a PDF ({len(body)} bytes, starts {body[:20]!r})"
            else:
                pathlib.Path(dest).write_bytes(body)
                return None
        except urllib.error.HTTPError as e:
            why = f"HTTP {e.code}"
        except Exception as e:  # noqa: BLE001 - any network failure is 'unreachable'
            why = f"{type(e).__name__}: {e}"
        time.sleep(3 * (i + 1))
    return why


def load(path):
    d = strictyaml.load(pathlib.Path(path).read_text()) or {}
    return d, {str(k): v for k, v in (d.get("docs") or {}).items()}


def cmd_hash(a):
    out = hashes(a.file, a.strip)
    out["pdftotext"] = pdftotext_version()
    print(json.dumps(out, indent=1))
    return 0


def cmd_verify(a):
    d, docs = load(a.yaml)
    want = str(d.get("text_tool") or "")
    have = pdftotext_version()
    fails, warns, ok = [], [], []
    if f"pdftotext {have}" != want:
        fails.append(f"text_tool is {want!r} but this run has pdftotext {have}")
    todo = {k: v for k, v in docs.items() if isinstance(v, dict) and v.get("bytes_vary") is True}
    with tempfile.TemporaryDirectory() as td:
        for k, v in sorted(todo.items()):
            pdf = pathlib.Path(td) / f"{k}.pdf"
            why = fetch(str(v.get("url")), pdf)
            if why:
                warns.append(f"{k}: not verified, {v.get('url')} unreachable ({why})")
                continue
            h = hashes(pdf, v.get("strip") or ())
            bad = []
            if h["text_sha256"] != v.get("text_sha256"):
                bad.append(f"text_sha256 {h['text_sha256']} != recorded {v.get('text_sha256')}")
            if h["pages"] != v.get("pages"):
                bad.append(f"pages {h['pages']} != recorded {v.get('pages')}")
            if bad:
                revs = sorted(set(re.findall(r"[A-Z]{4}[0-9A-Z]{3,5} [^ ]{1,3} [A-Z]+ \d{4} [^ ]{1,3} REVISED [A-Z]+ \d{4}",
                                             normalised(pdf, v.get("strip") or ()))))[:2]
                bad.append(f"download bytes {h['bytes_sha256']}, {pdf.stat().st_size} B, revision line(s) {revs}")
                if a.keep:
                    pathlib.Path(a.keep).mkdir(parents=True, exist_ok=True)
                    (pathlib.Path(a.keep) / f"{k}.pdf").write_bytes(pdf.read_bytes())
                fails.append(f"{k} ({v.get('rev')}): " + "; ".join(bad))
            else:
                note = "bytes identical" if h["bytes_sha256"] == v.get("sha256") else "bytes differ (expected)"
                ok.append(f"{k}: text hash verified ({note})")
    for m in ok:
        print("OK   " + m)
    for m in warns:
        print(f"::warning title=datasheet not verified::{m}")
        print("WARN " + m)
    for m in fails:
        print(f"::error title=datasheet text hash::{m}")
        print("FAIL " + m)
    print(f"ds_text verify: {len(todo)} bytes_vary doc(s): {len(ok)} verified, "
          f"{len(warns)} unreachable (warning, not a pass), {len(fails)} failed")
    return 1 if fails else 0


def cmd_survey(a):
    _, docs = load(a.yaml)
    with tempfile.TemporaryDirectory() as td:
        for k, v in sorted(docs.items()):
            if not isinstance(v, dict):
                continue
            pdf = pathlib.Path(td) / f"{k}.pdf"
            why = fetch(str(v.get("url")), pdf, tries=1, timeout=60)
            if why:
                print(f"{k}\tUNREACHABLE\t{why}")
                continue
            h = hashes(pdf, v.get("strip") or ())
            same = "same" if h["bytes_sha256"] == v.get("sha256") else "BYTES-DIFFER"
            print(f"{k}\t{same}\t{h['bytes_sha256']}\t{h['text_sha256']}\tpages {h['pages']}/{v.get('pages')}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    h = sub.add_parser("hash")
    h.add_argument("file")
    h.add_argument("--strip", nargs="*", default=[])
    v = sub.add_parser("verify")
    v.add_argument("yaml")
    v.add_argument("--keep", help="copy every mismatching download here (CI uploads it)")
    s = sub.add_parser("survey")
    s.add_argument("yaml")
    a = ap.parse_args()
    return {"hash": cmd_hash, "verify": cmd_verify, "survey": cmd_survey}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
