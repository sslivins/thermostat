#!/usr/bin/env python3
"""ds_text.py cache/live tests (1cf360b review 2, lead ruling #10
7749625624).  Needs pdftotext/pdfinfo (poppler); serves hand-built PDFs
from a local HTTP server.  Exit 1 on any failed case.

  python3 tests/test_ds_text.py
"""
from __future__ import annotations

import contextlib
import functools
import http.server
import io
import pathlib
import shutil
import sys
import tempfile
import threading

TOOLS = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import ds_text  # noqa: E402


def pdf(text, npages=1):
    """a minimal valid PDF with `text` on every page"""
    objs = ["<< /Type /Catalog /Pages 2 0 R >>",
            "<< /Type /Pages /Kids [%s] /Count %d >>" % (" ".join(f"{4 + 2 * i} 0 R" for i in range(npages)), npages),
            "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    for i in range(npages):
        s = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET"
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {5 + 2 * i} 0 R "
                    "/Resources << /Font << /F1 3 0 R >> >> >>")
        objs.append(f"<< /Length {len(s)} >>\nstream\n{s}\nendstream")
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offs = []
    for n, o in enumerate(objs, 1):
        offs.append(out.tell())
        out.write(f"{n} 0 obj\n{o}\nendobj\n".encode())
    x = out.tell()
    out.write(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode())
    for o in offs:
        out.write(f"{o:010d} 00000 n \n".encode())
    out.write(f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{x}\n%%EOF\n".encode())
    return out.getvalue()


class Env:
    def __init__(self, root):
        self.root = root
        self.www = root / "www"
        self.www.mkdir()
        self.cache = root / "cache"
        self.keep = root / "keep"
        h = functools.partial(Quiet, directory=str(self.www))
        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.srv.server_address[1]}"
        self.tool = f"pdftotext {ds_text.pdftotext_version()}"

    def serve(self, name, body):
        (self.www / name).write_bytes(body)
        return f"{self.base}/{name}"

    def text_hash(self, body):
        p = self.root / "h.pdf"
        p.write_bytes(body)
        return ds_text.hashes(p)["text_sha256"]

    def yaml(self, docs, bytes_vary="true", name="datasheets.yaml", strip=None):
        lines = ["schema: 1", f'text_tool: "{self.tool}"', 'fetched: "test"', "docs:"]
        for k, (url, th, n, *also) in docs.items():
            extra = ""
            if also:
                extra = ", text_sha256_also: [" + ", ".join(
                    f'{{text_sha256: "{a[0]}", why: "{a[1]}", ruling: "#10 7752472985"}}' for a in also[0]) + "]"
            lines.append(f'  {k}: {{url: "{url}", doc: "R1", pages: {n}, sha256: \"{"0" * 64}\", '
                         f'bytes_vary: {bytes_vary}, rev: "R1", text_sha256: \"{th}\"{extra}'
                         + (f", strip: ['{strip}']" if strip else "") + "}")
        p = self.root / name
        p.write_text("\n".join(lines) + "\n")
        return str(p)

    def run(self, *argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = ds_text.main(list(argv))
        return rc, buf.getvalue()


class Quiet(http.server.SimpleHTTPRequestHandler):
    requests = 0  # every request the stand-in vendor server receives
    connections = 0  # every TCP connection it accepts (a refused destination gets none)
    redirects = {}  # path -> Location, or (Location, body, send Content-Length): a 302

    def handle(self):
        Quiet.connections += 1
        super().handle()

    def do_GET(self):
        Quiet.requests += 1
        if self.path in Quiet.redirects:
            r = Quiet.redirects[self.path]
            loc, body, with_len = (r, b"", True) if isinstance(r, str) else r
            self.send_response(302)
            self.send_header("Location", loc)
            if with_len:
                self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()

    def do_HEAD(self):
        Quiet.requests += 1
        super().do_HEAD()

    def log_message(self, *a):
        pass


CASES = []


def case(fn):
    CASES.append(fn)
    return fn


A = pdf("Datasheet A revision 1")
B = pdf("Datasheet A revision 2")


@case
def quoted_true_is_a_schema_error(e):
    url = e.serve("a.pdf", A)
    y = e.yaml({"a": (url, e.text_hash(A), 1)}, bytes_vary='"true"')
    rc, out = e.run("verify", y, "--cache", str(e.cache))
    assert rc == 1 and "bytes_vary must be a YAML boolean" in out, out
    rc, out = e.run("cache-key", y)
    assert rc == 1, out


@case
def live_fills_then_pr_verifies_without_network(e):
    url = e.serve("a.pdf", A)
    y = e.yaml({"a": (url, e.text_hash(A), 1)})
    rc, out = e.run("live", y, "--cache", str(e.cache), "--keep", str(e.keep), "--report", str(e.root / "r"))
    assert rc == 0 and "1 verified" in out and "live download verified, cached" in out, out
    (e.www / "a.pdf").unlink()  # maker URL gone: the cache alone verifies
    n = Quiet.requests
    rc, out = e.run("verify", y, "--cache", str(e.cache))
    assert rc == 0 and "verified from the cache" in out and "1 verified" in out, out
    assert Quiet.requests == n, "PR verify contacted the vendor"


@case
def cold_pr_cache_makes_no_vendor_request(e):
    # 738580e review 2 (lead ruling): PR CI never downloads; a miss fails
    y = e.yaml({"a": (e.serve("a.pdf", A), e.text_hash(A), 1)})
    n = Quiet.requests
    rc, out = e.run("verify", y, "--cache", str(e.cache), "--keep", str(e.keep))
    assert rc == 1 and "cache miss: run datasheets-live" in out and "1 failed" in out, out
    assert Quiet.requests == n, f"PR verify made {Quiet.requests - n} vendor request(s)"
    assert not list(e.cache.glob("*.pdf"))


@case
def verify_has_no_fill_option(e):
    y = e.yaml({"a": (e.serve("a.pdf", A), e.text_hash(A), 1)})
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            e.run("verify", y, "--cache", str(e.cache), "--fill")
    except SystemExit as x:
        assert x.code == 2, x.code
    else:
        raise AssertionError("verify accepted --fill")


@case
def corrupted_cache_fails(e):
    th = e.text_hash(A)
    y = e.yaml({"a": (e.serve("a.pdf", A), th, 1)})
    e.cache.mkdir()
    (e.cache / f"{th}.pdf").write_bytes(B)  # a copy that does not match its name
    rc, out = e.run("verify", y, "--cache", str(e.cache), "--keep", str(e.keep))
    assert rc == 1 and "cached copy" in out and "1 failed" in out, out
    assert (e.keep / "a.cached.pdf").exists()


@case
def live_unreachable_is_not_verified(e):
    y = e.yaml({"a": (f"{e.base}/missing.pdf", e.text_hash(A), 1)})
    rc, out = e.run("live", y, "--cache", str(e.cache), "--keep", str(e.keep), "--report", str(e.root / "r"))
    assert rc == 0 and "0 verified, 1 not verified" in out and "HTTP 404" in out, out
    assert not list(e.cache.glob("*.pdf"))


@case
def live_mismatch_is_not_cached(e):
    y = e.yaml({"a": (e.serve("a.pdf", B), e.text_hash(A), 1)})
    rc, out = e.run("live", y, "--cache", str(e.cache), "--keep", str(e.keep), "--report", str(e.root / "r"))
    assert rc == 1 and "is not an accepted hash" in out, out
    assert not list(e.cache.glob("*.pdf")) and (e.keep / "a.pdf").exists()


@case
def page_count_mismatch_fails(e):
    two = pdf("Datasheet A revision 1", 2)
    y = e.yaml({"a": (e.serve("a.pdf", two), e.text_hash(two), 1)})
    rc, out = e.run("live", y, "--cache", str(e.cache), "--keep", str(e.keep), "--report", str(e.root / "r"))
    assert rc == 1 and "pages 2 != recorded 1" in out, out


@case
def live_mismatch_exits_1_with_report(e):
    y = e.yaml({"a": (e.serve("a.pdf", B), e.text_hash(A), 1),
                "b": (e.serve("b.pdf", A), e.text_hash(A), 1)})
    rep = e.root / "report.md"
    rc, out = e.run("live", y, "--cache", str(e.cache), "--keep", str(e.keep), "--report", str(rep))
    assert rc == 1 and "1 verified" in out and "1 failed" in out, out
    assert "FAIL a (R1)" in rep.read_text() and (e.keep / "a.pdf").exists()


@case
def live_match_fills_cache(e):
    th = e.text_hash(A)
    y = e.yaml({"a": (e.serve("a.pdf", A), th, 1)})
    rc, out = e.run("live", y, "--cache", str(e.cache), "--keep", str(e.keep), "--report", str(e.root / "r"))
    assert rc == 0 and (e.cache / f"{th}.pdf").exists(), out


@case
def cache_key_follows_text_hashes(e):
    y1 = e.yaml({"a": ("http://x/a.pdf", e.text_hash(A), 1)})
    k1 = e.run("cache-key", y1)[1].strip()
    y2 = e.yaml({"a": ("http://x/a.pdf", e.text_hash(B), 1)})
    k2 = e.run("cache-key", y2)[1].strip()
    assert k1.startswith("ds-verified-") and k1 != k2, (k1, k2)


C = pdf("Datasheet A revision 3")
WHY = "maker serves two copies of R1; addendum date differs"


@case
def second_accepted_hash_verifies(e):
    # lead ruling #10 7752472985 (#14): a listed second copy verifies, live
    # and from the cache, and is cached under its own hash
    hb = e.text_hash(B)
    y = e.yaml({"a": (e.serve("a.pdf", B), e.text_hash(A), 1, [(hb, WHY)])})
    rc, out = e.run("live", y, "--cache", str(e.cache), "--keep", str(e.keep), "--report", str(e.root / "r"))
    assert rc == 0 and "1 verified" in out and (e.cache / f"{hb}.pdf").exists(), out
    (e.www / "a.pdf").unlink()
    rc, out = e.run("verify", y, "--cache", str(e.cache))
    assert rc == 0 and "verified from the cache" in out, out


@case
def unlisted_third_hash_still_fails(e):
    y = e.yaml({"a": (e.serve("a.pdf", C), e.text_hash(A), 1, [(e.text_hash(B), WHY)])})
    rc, out = e.run("live", y, "--cache", str(e.cache), "--keep", str(e.keep), "--report", str(e.root / "r"))
    assert rc == 1 and "is not an accepted hash" in out and "1 failed" in out, out
    assert not list(e.cache.glob("*.pdf"))
    rc, out = e.run("verify", y, "--cache", str(e.cache), "--keep", str(e.keep))
    assert rc == 1 and "cache miss: run datasheets-live" in out, out


@case
def accepted_hash_needs_why_and_no_duplicate(e):
    ha = e.text_hash(A)
    y = e.yaml({"a": ("http://x/a.pdf", ha, 1, [(e.text_hash(B), "")])})
    rc, out = e.run("cache-key", y)
    assert rc == 1 and "why must say" in out, out
    y = e.yaml({"a": ("http://x/a.pdf", ha, 1, [(ha, WHY)])})
    rc, out = e.run("cache-key", y)
    assert rc == 1 and "duplicates an accepted text hash" in out, out


@case
def cache_key_follows_accepted_hashes(e):
    ha = e.text_hash(A)
    k1 = e.run("cache-key", e.yaml({"a": ("http://x/a.pdf", ha, 1)}))[1].strip()
    k2 = e.run("cache-key", e.yaml({"a": ("http://x/a.pdf", ha, 1, [(e.text_hash(B), WHY)])}))[1].strip()
    assert k1 != k2, (k1, k2)


# ---------------------------------------------------------------- 81af588 review: the pr: fill
DEAD = "https://127.0.0.1:1"   # https, nothing listening: unreachable without a server


def pr_live(e, y, trusted):
    return e.run("live", y, "--pr-trusted", trusted, "--cache", str(e.cache), "--keep", str(e.keep),
                 "--report", str(e.root / "r"))


def nothing_written(e):
    return not (e.cache.exists() and any(e.cache.iterdir())) and not e.keep.exists()


@case
def pr_path_traversal_id_refused_before_any_request(e):
    trusted = e.yaml({"a": (f"{DEAD}/a.pdf", e.text_hash(A), 1)}, name="main.yaml")
    for bad in ("../../evil", "a/b", "/abs", "x.pdf"):
        n = Quiet.requests
        y = e.yaml({f'"{bad}"': (e.serve("a.pdf", A), e.text_hash(A), 1)})
        rc, out = pr_live(e, y, trusted)
        assert rc == 1 and "it is used as a file name" in out, (bad, out)
        assert Quiet.requests == n and nothing_written(e), bad
    try:
        ds_text.confined(e.root, "../x.pdf")
    except ValueError:
        pass
    else:
        raise AssertionError("confined accepted ../x.pdf")


@case
def pr_non_https_url_refused_before_any_request(e):
    trusted = e.yaml({"a": (f"{DEAD}/a.pdf", e.text_hash(A), 1)}, name="main.yaml")
    y = e.yaml({"a": (e.serve("a.pdf", A), e.text_hash(A), 1)})   # http:// stub
    n = Quiet.requests
    rc, out = pr_live(e, y, trusted)
    assert rc == 1 and "is not https" in out and "pr manifest refused" in out, out
    assert Quiet.requests == n and nothing_written(e)


@case
def pr_strip_not_on_main_refused(e):
    trusted = e.yaml({"a": (f"{DEAD}/a.pdf", e.text_hash(A), 1)}, name="main.yaml")
    y = e.yaml({"a": (f"{DEAD}/a.pdf", e.text_hash(A), 1)}, strip="(a+)+$")
    rc, out = pr_live(e, y, trusted)
    assert rc == 1 and "are not on main for this id" in out and nothing_written(e), out


@case
def pr_unreachable_new_doc_fails_and_saves_nothing(e):
    trusted = e.yaml({"a": (f"{DEAD}/a.pdf", e.text_hash(A), 1)}, name="main.yaml")
    y = e.yaml({"a": (f"{DEAD}/a.pdf", e.text_hash(A), 1), "b": (f"{DEAD}/b.pdf", e.text_hash(B), 1)})
    rc, out = pr_live(e, y, trusted)
    assert rc == 1 and "pr fill incomplete (no cache is saved)" in out and "cache miss" in out, out
    assert not list(e.cache.glob("*.pdf"))


@case
def pr_unreachable_doc_with_valid_cached_copy_passes(e):
    ha, hb = e.text_hash(A), e.text_hash(B)
    trusted = e.yaml({"a": (f"{DEAD}/a.pdf", ha, 1)}, name="main.yaml")
    e.cache.mkdir()
    (e.cache / f"{ha}.pdf").write_bytes(A)
    (e.cache / f"{hb}.pdf").write_bytes(B)
    y = e.yaml({"a": (f"{DEAD}/a.pdf", ha, 1), "b": (f"{DEAD}/b.pdf", hb, 1)})
    rc, out = pr_live(e, y, trusted)
    assert rc == 0 and "pr fill incomplete" not in out and "2 not verified" in out, out
    rc, out = e.run("verify", y, "--cache", str(e.cache))
    assert rc == 0 and "2 verified" in out, out


@case
def redirect_to_another_scheme_is_refused(e):
    Quiet.redirects = {"/r1.pdf": "ftp://127.0.0.1/a.pdf", "/r2.pdf": "file:///etc/passwd"}
    try:
        y = e.yaml({"a": (f"{e.base}/r1.pdf", e.text_hash(A), 1), "b": (f"{e.base}/r2.pdf", e.text_hash(A), 1)})
        rc, out = e.run("live", y, "--cache", str(e.cache), "--report", str(e.root / "r"))
        assert out.count("refused") >= 2 and "0 verified" in out, out
        assert not list(e.cache.glob("*.pdf"))
    finally:
        Quiet.redirects = {}
    assert ds_text.redirect_ok("https://x/a.pdf", True) and not ds_text.redirect_ok("http://x/a.pdf", True)


@case
def oversize_body_is_refused(e):
    cap = ds_text.MAX_BYTES
    ds_text.MAX_BYTES = 100
    try:
        y = e.yaml({"a": (e.serve("a.pdf", A), e.text_hash(A), 1)})
        rc, out = e.run("live", y, "--cache", str(e.cache), "--report", str(e.root / "r"))
        assert "exceeds the 100-byte cap" in out and not list(e.cache.glob("*.pdf")), out
    finally:
        ds_text.MAX_BYTES = cap


# ---------------------------------------------------------------- 3cc662b review (lead ruling)
@case
def oversize_redirect_body_is_refused(e):
    # (a) the cap covers every body read, redirect responses included; with and without Content-Length
    cap = ds_text.MAX_BYTES
    ds_text.MAX_BYTES = len(A) + 64
    e.serve("a.pdf", A)
    big = b"x" * (4 * ds_text.MAX_BYTES)
    Quiet.redirects = {"/r-len.pdf": (f"{e.base}/a.pdf", big, True),
                       "/r-nolen.pdf": (f"{e.base}/a.pdf", big, False),
                       "/r-ok.pdf": (f"{e.base}/a.pdf", b"moved", True)}
    try:
        th = e.text_hash(A)
        y = e.yaml({"a": (f"{e.base}/r-len.pdf", th, 1), "b": (f"{e.base}/r-nolen.pdf", th, 1)})
        rc, out = e.run("live", y, "--cache", str(e.cache), "--report", str(e.root / "r"))
        assert "redirect body: Content-Length" in out and "redirect body exceeds" in out, out
        assert "0 verified, 2 not verified" in out and not list(e.cache.glob("*.pdf")), out
        y = e.yaml({"a": (f"{e.base}/r-ok.pdf", th, 1)})   # control: a small redirect body is followed
        rc, out = e.run("live", y, "--cache", str(e.cache), "--report", str(e.root / "r"))
        assert rc == 0 and "1 verified" in out, out
    finally:
        ds_text.MAX_BYTES = cap
        Quiet.redirects = {}


@case
def pr_non_public_destination_gets_no_connection(e):
    # (b) pr mode resolves the host before each connection (first request and
    # every redirect hop) and refuses non-public addresses: the listener sees nothing
    port = e.srv.server_address[1]
    trusted = e.yaml({"a": (f"{DEAD}/a.pdf", e.text_hash(A), 1)}, name="main.yaml")
    y = e.yaml({"a": (f"https://127.0.0.1:{port}/a.pdf", e.text_hash(A), 1),
                "b": (f"https://localhost:{port}/b.pdf", e.text_hash(A), 1)})
    n = Quiet.connections
    rc, out = pr_live(e, y, trusted)
    assert rc == 1 and out.count("is loopback") >= 2 and "pr fill incomplete" in out, out
    assert Quiet.connections == n, f"{Quiet.connections - n} connection(s) reached a refused destination"
    # a redirect hop opens its connection through the same class; a direct hop to it is refused too
    try:
        ds_text._PublicHTTPSConnection("127.0.0.1", port, timeout=5).connect()
    except OSError as x:
        assert "is loopback" in str(x), x
    else:
        raise AssertionError("connected to loopback")
    assert Quiet.connections == n
    hs = ds_text._opener(True).handlers
    assert not any(type(h) is ds_text.urllib.request.HTTPHandler for h in hs), "pr opener has plain http"
    assert sum(isinstance(h, ds_text.urllib.request.HTTPSHandler) for h in hs) == 1
    assert any(type(h) is ds_text._PublicHTTPSHandler for h in hs)


@case
def address_classes_are_refused_v4_and_v6(e):
    bad = {"127.0.0.1": "loopback", "10.1.2.3": "private", "172.16.0.1": "private", "192.168.1.1": "private",
           "169.254.169.254": "link-local", "100.64.0.1": "CGNAT", "100.127.255.254": "CGNAT",
           "224.0.0.1": "multicast", "0.0.0.0": "unspecified", "::1": "loopback", "fe80::1": "link-local",
           "fc00::1": "private", "fd12:3456::1": "private", "ff02::1": "multicast", "::": "unspecified",
           "::ffff:127.0.0.1": "loopback", "::ffff:10.0.0.1": "private"}
    for ip, what in bad.items():
        why = ds_text.address_refusal(ip)
        assert why and what in why, (ip, why)
    for ip in ("8.8.8.8", "1.1.1.1", "100.63.255.255", "100.128.0.1", "2001:4860:4860::8888"):
        assert ds_text.address_refusal(ip) is None, (ip, ds_text.address_refusal(ip))


def main():
    fails = 0
    for fn in CASES:
        root = pathlib.Path(tempfile.mkdtemp(prefix="dstext-"))
        e = Env(root)
        try:
            fn(e)
            print(f"PASS {fn.__name__}")
        except Exception as x:  # noqa: BLE001
            fails += 1
            print(f"FAIL {fn.__name__}: {type(x).__name__}: {x}")
        finally:
            e.srv.shutdown()
            shutil.rmtree(root, ignore_errors=True)
    print(f"test_ds_text: {len(CASES) - fails}/{len(CASES)} passed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
