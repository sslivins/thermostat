#!/usr/bin/env python3
"""Normalised-text hash of maker datasheets whose bytes change per download.

Lead ruling on #10 (7746880999): maker PDFs are not committed (public repo).
Some makers re-stamp the PDF on every download or every day (TI's
ti.com/lit symlinks are regenerated daily by iText: new CreationDate and
object ids, identical text), so their byte SHA-256 cannot be reproduced.
For those datasheets.yaml records (schema: tools/ds_schema.py)

    bytes_vary: true
    rev:        the maker's revision letter and date as printed
    text_sha256: sha256 of the normalised text (below)
    text_sha256_also: further accepted text hashes, each with why the
                copies differ and the ruling (the maker serves more than one
                copy of one revision); any other hash fails
    sha256:     the bytes of the copy the drawing was reviewed from (the
                graphics evidence; a text hash does not cover drawings)

Normalised text: ``pdftotext -enc UTF-8`` (poppler, version pinned by the
top-level ``text_tool`` in datasheets.yaml and checked here), lines matching
a per-download watermark pattern removed (WATERMARK below plus the entry's
optional ``strip`` regex list), then every whitespace run collapsed to one
space and the ends trimmed; SHA-256 of the UTF-8 bytes.

Pull-request CI and the live check are split (lead ruling #10 7749625624):

  ds_text.py hash FILE.pdf [--strip REGEX ...]   print the hashes (JSON)
  ds_text.py cache-key LIB/datasheets.yaml       the Actions cache key:
      ds-verified-<sha256 of the sorted id:accepted-text-hashes list>
  ds_text.py verify LIB/datasheets.yaml --cache DIR [--keep DIR]
      PR CI; never touches the network (lead ruling on the 738580e
      review).  Each bytes_vary doc is checked against DIR/<accepted text
      hash>.pdf, a copy the live job downloaded AND verified.  A cached
      copy is re-hashed (text and pages); a mismatch FAILS.  A doc with no
      cached copy FAILS with "cache miss: run datasheets-live".
  ds_text.py live LIB/datasheets.yaml --cache DIR --keep DIR --report FILE
      the only downloader (.github/workflows/datasheets-live.yml: weekly,
      workflow_dispatch, and pushes to hw/** that touch the library):
      re-downloads every bytes_vary doc; matching copies fill the cache, a
      mismatch is kept, written to the report and exits 1 (the workflow
      opens or updates an issue); unreachable URLs are reported.
  ds_text.py live PR/datasheets.yaml --pr-trusted MAIN/datasheets.yaml --cache DIR
      the main-scoped `pr: <N>` dispatch (lead ruling on the 81af588
      review).  The PR's manifest is untrusted data: schema-checked, every
      URL https, no strip regex that main does not already carry for that
      id, and refused BEFORE any request or write.  Downloads follow only
      https redirects; every body (redirects included) stops at MAX_BYTES;
      each connection (first request and every hop) resolves the host and
      refuses loopback/private/link-local/CGNAT/multicast addresses.  Success requires an offline
      verify of the PR's whole manifest against the filled cache (an
      unreachable doc with no valid cached copy fails), so the workflow
      never saves a partial cache key.
  ds_text.py survey LIB/datasheets.yaml          fetch every entry and
      report byte match / text hash / pages (maintenance; no exit status)

Exit 1 on any failure, a schema error or a wrong pdftotext version.  Rule
check, not a document review: it proves the cited text is what the maker
served when verified, not that the land or pin table was read correctly.
"""
from __future__ import annotations

import argparse
import hashlib
import http.client
import ipaddress
import json
import os
import pathlib
import re
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ds_schema  # noqa: E402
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
    try:
        th = hashlib.sha256(normalised(pdf, strip).encode()).hexdigest()
    except (RuntimeError, UnicodeDecodeError) as e:
        th = f"unreadable ({e})"
    return {"bytes_sha256": hashlib.sha256(b).hexdigest(), "text_sha256": th, "pages": pages(pdf)}


MAX_BYTES = 64 << 20     # no datasheet here is near this; a larger body is refused
MAX_REDIRECTS = 5
CGNAT = ipaddress.ip_network("100.64.0.0/10")


def redirect_ok(url, https_only):
    """a redirect target is followed only to http(s) (https only in pr mode)"""
    s = urllib.parse.urlsplit(url).scheme.lower()
    return s == "https" or (s == "http" and not https_only)


def address_refusal(ip):
    """why a resolved address may not be contacted in pr mode, else None
    (lead ruling on the 3cc662b review: loopback, private, link-local,
    CGNAT and multicast, v4 and v6; also unspecified and reserved)"""
    a = ipaddress.ip_address(ip.split("%", 1)[0])
    if isinstance(a, ipaddress.IPv6Address) and a.ipv4_mapped:
        a = a.ipv4_mapped
    # most specific first (169.254/16 and 0.0.0.0 are also is_private)
    for what, hit in (("loopback", a.is_loopback), ("link-local", a.is_link_local),
                      ("CGNAT", isinstance(a, ipaddress.IPv4Address) and a in CGNAT),
                      ("multicast", a.is_multicast), ("unspecified", a.is_unspecified),
                      ("private", a.is_private), ("reserved", a.is_reserved)):
        if hit:
            return f"{a} is {what}"
    return None


def public_address(host, port):
    """resolve host; refuse if ANY address is non-public; -> the address to
    connect to (the connection is pinned to it: no second lookup)"""
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as e:
        raise OSError(f"resolve {host}: {e}") from e
    addrs = [i[4][0] for i in infos]
    for ip in addrs:
        why = address_refusal(ip)
        if why:
            raise OSError(f"destination {host} refused: {why} (pr mode contacts public addresses only)")
    return addrs[0]


class _PublicHTTPSConnection(http.client.HTTPSConnection):
    """every connection, so the first request AND each redirect hop: the host
    is resolved and checked before connecting, the socket goes to the checked
    address, and TLS still verifies the certificate for the host name"""

    def connect(self):
        ip = public_address(self.host, self.port)
        sock = socket.create_connection((ip, self.port), self.timeout)
        self.sock = self._context.wrap_socket(sock, server_hostname=self.host)


class _PublicHTTPSHandler(urllib.request.HTTPSHandler):
    def __init__(self):
        super().__init__(context=ssl.create_default_context())

    def https_open(self, req):
        return self.do_open(_PublicHTTPSConnection, req, context=self._context)


class _Redirects(urllib.request.HTTPRedirectHandler):
    max_redirections = MAX_REDIRECTS

    def __init__(self, https_only):
        super().__init__()
        self.https_only = https_only

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not redirect_ok(newurl, self.https_only):
            raise urllib.error.URLError(f"redirect to {newurl!r} refused "
                                        f"({'https only' if self.https_only else 'http(s) only'})")
        # the base handler reads the redirect body unbounded after this call;
        # drain it here under the cap first (3cc662b review 1), so its read
        # finds nothing left
        _read_capped(fp, MAX_BYTES, "redirect body")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _opener(https_only):
    # only the http(s) handlers: no file:, ftp: or data: (build_opener adds
    # those).  pr mode: https only, through the public-address connection
    o = urllib.request.OpenerDirector()
    hs = [_PublicHTTPSHandler()] if https_only else [urllib.request.HTTPHandler(), urllib.request.HTTPSHandler()]
    for h in hs + [_Redirects(https_only), urllib.request.HTTPErrorProcessor(),
                   urllib.request.HTTPDefaultErrorHandler()]:
        o.add_handler(h)
    return o


def _read_capped(r, cap, what="body"):
    n = r.headers.get("Content-Length") if r.headers is not None else None
    if n and n.isdigit() and int(n) > cap:
        raise ValueError(f"{what}: Content-Length {n} exceeds the {cap}-byte cap")
    body = r.read(cap + 1)
    if len(body) > cap:
        raise ValueError(f"{what} exceeds the {cap}-byte cap")
    return body

def fetch(url, dest, tries=2, timeout=90, https_only=False):
    """None on success (dest written), else the reason (str)."""
    if not redirect_ok(url, https_only):
        return f"{url!r} refused ({'https only' if https_only else 'http(s) only'})"
    why = "?"
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/pdf,*/*"})
            with _opener(https_only).open(req, timeout=timeout) as r:
                body = _read_capped(r, MAX_BYTES)
            if not body.startswith(b"%PDF"):
                why = f"body is not a PDF ({len(body)} bytes, starts {body[:20]!r})"
            else:
                pathlib.Path(dest).write_bytes(body)
                return None
        except urllib.error.HTTPError as e:
            why = f"HTTP {e.code}"
        except Exception as e:  # noqa: BLE001 - any network failure is 'unreachable'
            why = f"{type(e).__name__}: {e}"
        if i + 1 < tries:
            time.sleep(3 * (i + 1))
    return why


class SchemaError(Exception):
    pass


def load(path):
    """-> (top-level map, {id: entry}); SchemaError on any schema error
    (the same strict schema lib_check applies)."""
    d = strictyaml.load(pathlib.Path(path).read_text())
    errs = ds_schema.errors(d)
    if errs:
        raise SchemaError("; ".join(errs))
    return d, {str(k): v for k, v in d["docs"].items()}


def text_docs(docs):
    return {k: v for k, v in docs.items() if v.get("bytes_vary") is True}


def accepted(v):
    """the accepted text hashes, primary first (ds_schema text_sha256_also)"""
    return [v["text_sha256"]] + [a["text_sha256"] for a in v.get("text_sha256_also") or []]


def cache_key(docs):
    s = "\n".join(sorted(f"{k}:{','.join(accepted(v))}" for k, v in text_docs(docs).items()))
    return "ds-verified-" + hashlib.sha256(s.encode()).hexdigest()[:32]


def mismatch(pdf, v):
    """[] if pdf matches the entry (one of its accepted text hashes, and the
    pages), else the reasons."""
    h = hashes(pdf, v.get("strip") or ())
    bad = []
    acc = accepted(v)
    if h["text_sha256"] not in acc:
        bad.append(f"text_sha256 {h['text_sha256']} is not an accepted hash (recorded {', '.join(acc)})")
    if h["pages"] != v["pages"]:
        bad.append(f"pages {h['pages']} != recorded {v['pages']}")
    if bad:
        try:
            revs = sorted(set(re.findall(r"[A-Z]{4}[0-9A-Z]{3,5} [^ ]{1,3} [A-Z]+ \d{4} [^ ]{1,3} REVISED [A-Z]+ \d{4}",
                                         normalised(pdf, v.get("strip") or ()))))[:2]
        except (RuntimeError, UnicodeDecodeError):
            revs = []
        bad.append(f"bytes {h['bytes_sha256']}, {pathlib.Path(pdf).stat().st_size} B, revision line(s) {revs}")
    return bad


def confined(d, name):
    """d/name, refusing any name that could leave d (81af588 review 1)"""
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}(\.cached)?\.pdf|[0-9a-f]{64}\.pdf", name):
        raise ValueError(f"refused file name {name!r}")
    d = pathlib.Path(d).resolve()
    p = (d / name).resolve()
    if p.parent != d:
        raise ValueError(f"refused file name {name!r}: leaves {d}")
    return p


def keep(src, keep_dir, name):
    if keep_dir:
        pathlib.Path(keep_dir).mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, confined(keep_dir, name))


def preflight(a):
    """-> (docs or None, fails)"""
    try:
        d, docs = load(a.yaml)
    except SchemaError as e:
        return None, [f"schema: {e}"]
    have = pdftotext_version()
    if f"pdftotext {have}" != d["text_tool"]:
        return None, [f"text_tool is {d['text_tool']!r} but this run has pdftotext {have}"]
    return docs, []


def report(ok, warns, fails, total, mode):
    for m in ok:
        print("OK   " + m)
    for m in warns:
        print(f"::warning title=datasheet not verified::{m}")
        print("WARN " + m)
    for m in fails:
        print(f"::error title=datasheet text hash::{m}")
        print("FAIL " + m)
    line = (f"ds_text {mode}: {total} bytes_vary doc(s): {len(ok)} verified, "
            f"{len(warns)} not verified (warning, not a pass), {len(fails)} failed")
    print(line)
    return line


def gh_output(**kw):
    p = os.environ.get("GITHUB_OUTPUT")
    if p:
        with open(p, "a") as f:
            for k, v in kw.items():
                f.write(f"{k}={v}\n")


def cmd_hash(a):
    out = hashes(a.file, a.strip)
    out["pdftotext"] = pdftotext_version()
    print(json.dumps(out, indent=1))
    return 0


def cmd_cache_key(a):
    try:
        _d, docs = load(a.yaml)
    except SchemaError as e:
        print(f"::error title=datasheets.yaml schema::{e}")
        return 1
    print(cache_key(docs))
    return 0


def cmd_verify(a):
    docs, fails = preflight(a)
    if docs is None:
        report([], [], fails, 0, "verify")
        gh_output(complete="false")
        return 1
    todo = text_docs(docs)
    cache = pathlib.Path(a.cache)
    cache.mkdir(parents=True, exist_ok=True)
    ok, more = verify_docs(todo, cache, a.keep)
    fails += more
    report(ok, [], fails, len(todo), "verify")
    gh_output(complete="true" if len(ok) == len(todo) else "false")
    return 1 if fails else 0


def verify_docs(todo, cache, keep_dir):
    """offline: each doc against a cached copy -> (ok, fails); no network"""
    ok, fails, warns = [], [], []
    for k, v in sorted(todo.items()):
        c = next((cache / f"{h}.pdf" for h in accepted(v) if (cache / f"{h}.pdf").exists()), None)
        if c is None:
            # 738580e review 2 (lead ruling): PR CI never downloads
            fails.append(f"{k} ({v['rev']}): cache miss: run datasheets-live (the scheduled/dispatched "
                         "workflow fills the cache from a verified download; PR CI never downloads)")
            continue
        bad = mismatch(c, v)
        if bad:
            keep(c, keep_dir, f"{k}.cached.pdf")
            fails.append(f"{k} ({v['rev']}): cached copy {c.name} does not verify: " + "; ".join(bad))
        else:
            ok.append(f"{k}: verified from the cache (a previously verified download)")
    assert len(ok) + len(warns) + len(fails) == len(todo), "every doc is in exactly one bucket"
    return ok, fails


def pr_refusals(docs, trusted_path):
    """the PR manifest is untrusted data (81af588 review 1): every reason to
    refuse it, found before any request or write"""
    try:
        _t, trusted = load(trusted_path)
    except SchemaError as e:
        return [f"trusted (main) manifest: schema: {e}"]
    bad = []
    for k, v in sorted(docs.items()):
        if not str(v.get("url", "")).startswith("https://"):
            bad.append(f"{k}: url {v.get('url')!r} is not https (pr mode allows https only)")
        st = list(v.get("strip") or [])
        known = list((trusted.get(k) or {}).get("strip") or [])
        if any(s not in known for s in st):
            bad.append(f"{k}: strip regex(es) {[s for s in st if s not in known]} are not on main for this id "
                       "(pr mode runs no PR-supplied pattern)")
    return bad


def cmd_live(a):
    docs, fails = preflight(a)
    if docs is None:
        report([], [], fails, 0, "live")
        return 1
    ok, warns = [], []
    pr = bool(a.pr_trusted)
    if pr and docs is not None:
        refused = pr_refusals(docs, a.pr_trusted)
        if refused:
            report([], [], [f"pr manifest refused: {m}" for m in refused], len(text_docs(docs)), "live")
            return 1
    todo = text_docs(docs) if docs is not None else {}
    cache = pathlib.Path(a.cache)
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        for k, v in sorted(todo.items()):
            pdf = confined(td, f"{k}.pdf")
            why = fetch(v["url"], pdf, https_only=pr)
            if why:
                warns.append(f"{k}: not verified, {v['url']} unreachable ({why})")
                continue
            bad = mismatch(pdf, v)
            if bad:
                keep(pdf, a.keep, f"{k}.pdf")
                fails.append(f"{k} ({v['rev']}) {v['url']}: " + "; ".join(bad))
            else:
                shutil.copyfile(pdf, confined(cache, f"{hashes(pdf, v.get('strip') or ())['text_sha256']}.pdf"))
                ok.append(f"{k}: live download verified, cached")
    if pr and docs is not None:
        # 81af588 review 2: the fill counts only if the PR's whole manifest
        # verifies offline against the prospective cache
        _ok, vf = verify_docs(todo, cache, None)
        fails += [f"pr fill incomplete (no cache is saved): {m}" for m in vf]
    line = report(ok, warns, fails, len(todo), "live")
    if a.report:
        body = [line, ""]
        body += [f"- FAIL {m}" for m in fails] + [f"- WARN {m}" for m in warns]
        pathlib.Path(a.report).write_text("\n".join(body) + "\n")
    return 1 if fails else 0


def cmd_survey(a):
    try:
        _, docs = load(a.yaml)
    except SchemaError as e:
        print(f"schema: {e}")
        return 1
    with tempfile.TemporaryDirectory() as td:
        for k, v in sorted(docs.items()):
            pdf = pathlib.Path(td) / f"{k}.pdf"
            why = fetch(v["url"], pdf, tries=1, timeout=60)
            if why:
                print(f"{k}\tUNREACHABLE\t{why}")
                continue
            h = hashes(pdf, v.get("strip") or ())
            same = "same" if h["bytes_sha256"] == v["sha256"] else "BYTES-DIFFER"
            print(f"{k}\t{same}\t{h['bytes_sha256']}\t{h['text_sha256']}\tpages {h['pages']}/{v['pages']}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    h = sub.add_parser("hash")
    h.add_argument("file")
    h.add_argument("--strip", nargs="*", default=[])
    k = sub.add_parser("cache-key")
    k.add_argument("yaml")
    v = sub.add_parser("verify")
    v.add_argument("yaml")
    v.add_argument("--cache", required=True, help="verified copies, named <text_sha256>.pdf")
    v.add_argument("--keep", help="copy every mismatching file here (CI uploads it)")
    lv = sub.add_parser("live")
    lv.add_argument("yaml")
    lv.add_argument("--cache", required=True)
    lv.add_argument("--keep")
    lv.add_argument("--report")
    lv.add_argument("--pr-trusted", help="pr mode: main's datasheets.yaml (YAML is the PR's, untrusted)")
    s = sub.add_parser("survey")
    s.add_argument("yaml")
    a = ap.parse_args(argv)
    return {"hash": cmd_hash, "cache-key": cmd_cache_key, "verify": cmd_verify, "live": cmd_live,
            "survey": cmd_survey}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
