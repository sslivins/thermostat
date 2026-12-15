"""Boundary check: stub ports vs the reviewed manifest (plan §6.3).

    python3 boundary_check.py <project.kicad_sch> <ports.yaml> [--json out.json]

Exports a *boundary-view* netlist with kicad-cli from a temporary copy of
the project in which only two things change: stub placeholders become
``on_board yes`` and PWR_FLAG instances lose the ``#`` prefix.  KiCad
otherwise omits both from netlists.  Connectivity is KiCad's own.

Every finding carries a reason code; exit 1 if any finding.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from kisexp import Q, dumps, find, find_all, parse, walk  # noqa: E402


class Findings(list):
    def add(self, code, msg):
        self.append({"code": code, "msg": msg})


# ---------------------------------------------------------------- netlist
def boundary_view(sch: pathlib.Path, tmp: pathlib.Path):
    src = sch.parent
    dst = tmp / "proj"
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("*.net", "*.json", "*-backups"))
    libdir = src  # sym-lib-table may point outside; rewrite to absolute
    for tbl in ("sym-lib-table", "fp-lib-table"):
        p = dst / tbl
        if p.exists():
            t = p.read_text().replace("${KIPRJMOD}", str(libdir.resolve()))
            p.write_text(t)
    for f in dst.glob("*.kicad_sch"):
        try:
            tree = parse(f.read_text())
        except (ValueError, IndexError) as e:
            raise RuntimeError(f"CLI_FAIL schematic {f.name} unreadable: {e}")
        stub_libs = set()
        for ls in find_all(find(tree, "lib_symbols") or [], "symbol"):
            ob = find(ls, "on_board")
            ib = find(ls, "in_bom")
            if find(ls, "power") is None and ob and ob[1] == "no" and ib and ib[1] == "no":
                ob[1] = "yes"
                stub_libs.add(str(ls[1]))
            if str(ls[1]).endswith(":PWR_FLAG"):
                pw = find(ls, "power")
                if pw:
                    ls.remove(pw)
                ob = find(ls, "on_board")
                if ob:
                    ob[1] = "yes"
                for p in find_all(ls, "property"):
                    if p[1] == "Reference":
                        p[2] = Q("FLG")
        for s in find_all(tree, "symbol"):
            lid = str(find(s, "lib_id")[1])
            if lid in stub_libs or lid.endswith(":PWR_FLAG"):
                ob = find(s, "on_board")
                if ob:
                    ob[1] = "yes"
            if lid.endswith(":PWR_FLAG"):
                for p in find_all(s, "property"):
                    if p[1] == "Reference":
                        p[2] = Q(str(p[2]).lstrip("#"))
                for r in walk(s, "reference"):
                    r[1] = Q(str(r[1]).lstrip("#"))
        f.write_text(dumps(tree) + "\n")
    net = tmp / "view.net"
    r = subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr",
                        "-o", str(net), str(dst / sch.name)], capture_output=True, text=True)
    if r.returncode != 0 or not net.exists():
        raise RuntimeError(f"CLI_FAIL netlist export rc={r.returncode}: {r.stderr[-400:]}")
    return parse(net.read_text())


def norm_net(name: str) -> str:
    if name.startswith("/") and name.count("/") == 1:
        return name[1:]
    return name.lstrip("/")


def read_netlist(tree):
    comps = {}
    for c in walk(find(tree, "components"), "comp"):
        ref = str(find(c, "ref")[1])
        fields = {}
        for fl in walk(c, "field"):
            nm = find(fl, "name")
            if nm is not None and len(fl) > 2:
                fields[str(nm[1])] = str(fl[2])
        val = find(c, "value")
        fields["Value"] = str(val[1]) if val else ""
        comps[ref] = fields
    nets = {}
    for n in walk(find(tree, "nets"), "net"):
        name = norm_net(str(find(n, "name")[1]))
        nodes = []
        for nd in find_all(n, "node"):
            ref = str(find(nd, "ref")[1])
            pin = str(find(nd, "pin")[1])
            pf = find(nd, "pinfunction")
            fn = str(pf[1]) if pf else ""
            if fn.endswith("_" + pin):
                fn = fn[: -len(pin) - 1]
            pt = str(find(nd, "pintype")[1])
            nodes.append({"ref": ref, "pin": pin, "fn": fn, "type": pt})
        nets[name] = nodes
    return comps, nets


# ---------------------------------------------------------------- checks
def ep(s: str):
    """'U2:3 CTRL' -> ('U2', '3', 'CTRL'|None)."""
    s = str(s).strip()
    head, _, fn = s.partition(" ")
    ref, _, pin = head.partition(":")
    return ref, pin, (fn.strip() or None)


def check(manifest, comps, nets, out: Findings):
    stubs = manifest.get("stubs", {}) or {}
    placeholders = {v["placeholder"]: k for k, v in stubs.items()}
    flag_refs = {r for r in comps if r.startswith("FLG")}

    # stub state and revision
    for sid, st in stubs.items():
        ph = st["placeholder"]
        present = ph in comps
        state = st.get("state", "placeholder")
        if state == "placeholder" and not present:
            out.add("POWER_TRANSITION", f"stub {sid}: placeholder {ph} missing but state=placeholder")
        if state == "drawn" and present:
            out.add("POWER_TRANSITION", f"stub {sid}: state=drawn but placeholder {ph} still present")
        if present and comps[ph].get("Stub_Rev") != str(st["stub_rev"]):
            out.add("POWER_TRANSITION",
                    f"stub {sid}: sheet Stub_Rev={comps[ph].get('Stub_Rev')!r} != manifest {st['stub_rev']!r}")

    listed = set()
    for n in manifest.get("nets", []):
        name = n["name"]
        listed.add(name)
        cls = n["class"]
        if name not in nets:
            out.add("PORT_MISSING", f"{name}: net not found in schematic")
            continue
        nodes = [x for x in nets[name] if x["ref"] not in flag_refs]
        have = {(x["ref"], x["pin"]) for x in nodes}
        byk = {(x["ref"], x["pin"]): x for x in nodes}
        decl = [ep(e) for e in n.get("declared", [])]
        for r, p, fn in decl:
            if (r, p) not in have:
                out.add("PORT_MISSING", f"{name}: stub port {r}:{p} not on this net")
        any_ep = n.get("endpoints") == "*"
        if any_ep:
            if cls not in ("power", "ground") or not n.get("endpoints_reason"):
                out.add("ENDPOINT_MISMATCH", f"{name}: wildcard endpoints need class power/ground and a reason")
        else:
            exp = [ep(e) for e in n.get("endpoints", [])]
            expk = {(r, p) for r, p, _ in exp}
            for r, p, fn in exp:
                if (r, p) not in have:
                    out.add("ENDPOINT_MISMATCH", f"{name}: expected endpoint {r}:{p} not on net")
                elif fn and byk[(r, p)]["fn"] != fn:
                    out.add("ENDPOINT_MISMATCH",
                            f"{name}: {r}:{p} is {byk[(r, p)]['fn']!r}, manifest says {fn!r}")
            declk = {(r, p) for r, p, _ in decl}
            for k in sorted(have - expk - declk):
                if k[0] in placeholders:
                    out.add("PORT_MISSING", f"{name}: undeclared stub pin {k[0]}:{k[1]} on net")
                else:
                    out.add("ENDPOINT_EXTRA", f"{name}: unexpected endpoint {k[0]}:{k[1]}")
        for r, p, fn in decl:
            x = byk.get((r, p))
            if x and fn and x["fn"] != fn:
                out.add("PORT_MISSING", f"{name}: stub pin {r}:{p} is {x['fn']!r}, manifest says {fn!r}")

        outputs = [x for x in nodes if x["type"].split("+")[0] in ("output", "tri_state")]
        ocs = [x for x in nodes if x["type"].split("+")[0] == "open_collector"]
        pwr_out = [x for x in nodes if x["type"].split("+")[0] == "power_out"]
        stub_pwr = [x for x in pwr_out if x["ref"] in placeholders]

        if cls == "push_pull":
            if len(outputs) != 1:
                out.add("DRIVER_COUNT", f"{name}: {len(outputs)} output drivers (need exactly 1)")
            drv = {(r, p) for r, p, _ in (ep(e) for e in n.get("drivers", []))}
            if drv and {(x["ref"], x["pin"]) for x in outputs} != drv and len(outputs) == 1:
                out.add("DRIVER_COUNT", f"{name}: driver {outputs[0]['ref']}:{outputs[0]['pin']} not the declared one")
            check_pulls(n, nodes, name, nets, out, "PULL_MISMATCH")
        elif cls == "open_drain":
            if outputs:
                out.add("OD_PUSH_PULL", f"{name}: push-pull output on open-drain net: "
                        + ", ".join(f"{x['ref']}:{x['pin']}" for x in outputs))
            if not ocs:
                out.add("OD_PUSH_PULL", f"{name}: no open_collector endpoint")
            check_pulls(n, nodes, name, nets, out, "OD_PULL_MISSING")
        elif cls == "resistive":
            if outputs and not n.get("drivers"):
                out.add("DRIVER_COUNT", f"{name}: undeclared output on resistive node")
        elif cls == "analog":
            ph_out = [x for x in outputs if x["ref"] in placeholders]
            if ph_out:
                out.add("ANALOG_DRIVER", f"{name}: stub analog pin typed output: "
                        + ", ".join(f"{x['ref']}:{x['pin']}" for x in ph_out))
            if len(outputs) > 1:
                out.add("ANALOG_DRIVER", f"{name}: {len(outputs)} output drivers")
            od = n.get("observed_driver")
            got = {f"{x['ref']}:{x['pin']}" for x in outputs if x["ref"] not in placeholders}
            want = {ep(od)[0] + ":" + ep(od)[1]} if od else set()
            if got != want and not ph_out and len(outputs) <= 1:
                out.add("ANALOG_DRIVER", f"{name}: observed driver {sorted(got)} != manifest {sorted(want)}")
        elif cls in ("power", "ground"):
            check_power(n, name, nodes, pwr_out, stub_pwr, placeholders, stubs, comps, manifest, out)
        else:
            out.add("MANIFEST", f"{name}: unknown class {cls}")

    # unlisted nets touching a stub placeholder
    for name, nodes in nets.items():
        if name in listed:
            continue
        hit = [x for x in nodes if x["ref"] in placeholders and "no_connect" not in x["type"]]
        if hit:
            out.add("PORT_UNLISTED", f"{name}: crosses stub pin(s) "
                    + ", ".join(f"{x['ref']}:{x['pin']}" for x in hit) + " but is not in ports.yaml")

    # flags
    fl = manifest.get("flags", {}) or {}
    want_flags = set(fl.get("pwr_flag", []))
    got_flags = {nm for nm, nodes in nets.items()
                 if any(x["ref"] in flag_refs for x in nodes)}
    if want_flags != got_flags:
        out.add("FLAG_SET", f"PWR_FLAG nets {sorted(got_flags)} != manifest {sorted(want_flags)}")
    want_nc = {tuple(ep(e)[:2]) for e in fl.get("no_connect", [])}
    got_nc = set()
    for nm, nodes in nets.items():
        for x in nodes:
            if "no_connect" in x["type"] and x["type"] != "no_connect" and x["ref"] in placeholders:
                got_nc.add((x["ref"], x["pin"]))
    if want_nc != got_nc:
        out.add("FLAG_SET", f"no-connected stub pins {sorted(got_nc)} != manifest {sorted(want_nc)}")

    # chain
    pin_net = {}
    for nm, nodes in nets.items():
        for x in nodes:
            pin_net[(x["ref"], x["pin"])] = nm
    for a, b in manifest.get("chain", []) or []:
        ka, kb = ep(a)[:2], ep(b)[:2]
        if pin_net.get(ka) is None or pin_net.get(ka) != pin_net.get(kb):
            out.add("CHAIN_ORDER", f"chain hop {a} -> {b} not on one net "
                    f"({pin_net.get(ka)} / {pin_net.get(kb)})")


def check_pulls(n, nodes, name, nets, out, code):
    pulls = n.get("pulls", []) or []
    res = [x for x in nodes if x["ref"].startswith("R")]
    want = {p["ref"] for p in pulls}
    got = {x["ref"] for x in res}
    if want != got:
        out.add(code, f"{name}: pull resistors {sorted(got)} != manifest {sorted(want)}")
        return
    for p in pulls:
        other = None
        for nm, nd in nets.items():
            if nm == name:
                continue
            if any(x["ref"] == p["ref"] for x in nd):
                other = nm
        if other != p["rail"]:
            out.add(code, f"{name}: {p['ref']} goes to {other}, manifest says {p['rail']}")


def check_power(n, name, nodes, pwr_out, stub_pwr, placeholders, stubs, comps, manifest, out):
    srcs = n.get("expected_sources", []) or []
    if stub_pwr:
        out.add("POWER_OBSERVED", f"{name}: power_out on stub placeholder "
                + ", ".join(f"{x['ref']}:{x['pin']}" for x in stub_pwr))
    observed = [s for s in srcs if s.get("state") == "observed"]
    declared = [s for s in srcs if s.get("state") == "declared"]
    vis = {(x["ref"], x["pin"]) for x in pwr_out if x["ref"] not in placeholders}
    want = {tuple(ep(s["endpoint"])[:2]) for s in observed}
    if vis != want:
        out.add("POWER_OBSERVED", f"{name}: visible power_out {sorted(vis)} != observed sources {sorted(want)}")
    for s in declared:
        sid = s.get("stub")
        st = stubs.get(sid)
        if st is None:
            out.add("POWER_DECL", f"{name}: declared source {s.get('id')} names unknown stub {sid}")
            continue
        if st.get("state", "placeholder") != "placeholder" or st["placeholder"] not in comps:
            out.add("POWER_TRANSITION", f"{name}: {s.get('id')} declared but stub {sid} is drawn")
        if str(s.get("rev")) != str(st["stub_rev"]):
            out.add("POWER_TRANSITION", f"{name}: {s.get('id')} rev {s.get('rev')} != stub {sid} rev {st['stub_rev']}")
    for s in observed:
        sid = s.get("stub")
        if sid and stubs.get(sid, {}).get("state", "placeholder") == "placeholder":
            out.add("POWER_TRANSITION", f"{name}: {s.get('id')} marked observed while stub {sid} is a placeholder")
    # completeness against each stub's own source table
    ids = {s.get("id") for s in srcs}
    for sid, st in stubs.items():
        for src in (st.get("sources", {}) or {}).get(name, []):
            if src not in ids:
                out.add("POWER_DECL", f"{name}: stub {sid} supplies {src} but expected_sources lacks it")
    for s in srcs:
        sid = s.get("stub")
        if sid and s.get("id") not in (stubs.get(sid, {}).get("sources", {}) or {}).get(name, []):
            out.add("POWER_DECL", f"{name}: source {s.get('id')} not in stub {sid}'s source table")
    if len({s.get("id") for s in srcs}) != len(srcs):
        out.add("POWER_DECL", f"{name}: duplicate expected_sources ids")
    fl = set((manifest.get("flags", {}) or {}).get("pwr_flag", []))
    if not observed and n["class"] == "power" and name not in fl:
        out.add("FLAG_SET", f"{name}: no observed source and no PWR_FLAG in manifest")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sch")
    ap.add_argument("ports")
    ap.add_argument("--json")
    a = ap.parse_args()
    out = Findings()
    try:
        manifest = yaml.safe_load(pathlib.Path(a.ports).read_text())
        with tempfile.TemporaryDirectory(prefix="elec-sch-bnd-") as td:
            tree = boundary_view(pathlib.Path(a.sch).resolve(), pathlib.Path(td))
        comps, nets = read_netlist(tree)
        check(manifest, comps, nets, out)
    except RuntimeError as e:
        code = str(e).split(" ", 1)[0]
        out.add(code if re.fullmatch(r"[A-Z_]+", code) else "CLI_FAIL", str(e))
    except (ValueError, KeyError, IndexError, TypeError, yaml.YAMLError) as e:
        out.add("MANIFEST", f"{type(e).__name__}: {e}")
    for x in out:
        print(f"{x['code']}: {x['msg']}")
    print(f"boundary_check: {len(out)} finding(s)")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(out, indent=1) + "\n")
    sys.exit(1 if out else 0)


if __name__ == "__main__":
    main()
