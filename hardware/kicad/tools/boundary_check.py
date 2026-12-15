"""Boundary check: stub ports vs the reviewed manifest (plan §6.3).

    python3 boundary_check.py <project.kicad_sch> <ports.yaml> [--json out.json]

The manifest (ports.yaml) is hand-written and never generated from the
schematic.  It is schema-checked first (MANIFEST: exact stub keys, state
placeholder | drawn, known net classes, expected_sources shape, stub
source tables naming listed nets).

Connectivity proof: kicad-cli exports a *boundary-view* netlist from a
temporary copy of the project in which only two kinds of instance change,
identified by role, not by name: stub placeholders (library State=stub,
on_board/in_bom no, not power) and PWR_FLAGs (power symbol, Value
PWR_FLAG).  They become on_board and get a hidden BoundaryRole property,
because KiCad otherwise omits both from netlists.  A second, native export
of the untouched project must agree on every non-boundary node
(VIEW_DIVERGENCE otherwise), so the temporary edit cannot change
connectivity.

Codes: PORT_MISSING, PORT_UNLISTED, PORT_UNDECLARED (a placeholder pin on
any listed net, wildcard nets included, that the manifest does not
declare), ENDPOINT_MISMATCH, ENDPOINT_EXTRA, DRIVER_COUNT, OD_PULL_MISSING,
OD_PUSH_PULL, PULL_MISMATCH, ANALOG_DRIVER, POWER_DECL (expected sources vs
the owner's inventory in the placeholder's Sources field), POWER_OBSERVED,
POWER_TRANSITION, FLAG_SET (exactly one flag per manifest net, none
unplaced, no-connect set), CHAIN_ORDER, VIEW_DIVERGENCE, MANIFEST, SOURCE_ATTR, SOURCE_ENDPOINT, SOURCE_CLASS,
CLI_FAIL.  Exit 1 if any finding.

Owner/revision evidence: every stub-owned expected source carries owner
and rev in both states, which must equal the stub's owner and stub_rev.  A
placeholder carries Owner, Stub_Rev and Sources fields; a drawn owner
sheet carries title-block comments Owner, Owner_Rev and Sources, and every
observed stub-owned source must sit on that sheet.  A revision bump is
therefore one commit touching the manifest, the sheet and the sources.

Source identity: a stub's inventory (``sources: {net: [REF | REF:PIN]}``)
binds each (net, REF) to exactly one expected_sources row, and that row
must carry the full attribution stub/owner/rev of that stub (SOURCE_ATTR:
a row naming an inventory REF with the stub, owner or rev stripped, or a
REF claimed by two stubs).  Once the stub is drawn every inventory entry
names its pin (REF:PIN), and an observed row's endpoint must be exactly
that refdes and pin, on that net (SOURCE_ENDPOINT: a different component
standing in, a different pin, or a bare REF in a drawn inventory).  Every
observed row, stub-owned or stable, names its own refdes as endpoint (no
aliasing).  Stable sources with no owner stay allowed: they appear in no
stub inventory.  A (stub, net, REF) is declared once (a second pin for the
same REF, or a second row for the same refdes, is SOURCE_ATTR whatever the
order), and source declarations (inventory or expected_sources) are only
accepted on the power/ground classes that enforce them (SOURCE_CLASS).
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
def export_net(proj_sch: pathlib.Path, net: pathlib.Path):
    r = subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr",
                        "-o", str(net), str(proj_sch)], capture_output=True, text=True)
    if r.returncode != 0 or not net.exists():
        raise RuntimeError(f"CLI_FAIL netlist export rc={r.returncode}: {r.stderr[-400:]}")
    return parse(net.read_text())


def role_prop(sym, role):
    ref = next((p for p in find_all(sym, "property") if p[1] == "Reference"), None)
    at = list(find(ref, "at")) if ref is not None else ["at", "0", "0", "0"]
    return ["property", Q("BoundaryRole"), Q(role), at, ["hide", "yes"],
            ["effects", ["font", ["size", "1.27", "1.27"]]]]


def boundary_view(sch: pathlib.Path, tmp: pathlib.Path):
    """Netlist of a temp copy in which only stub placeholders (lib symbol
    State=stub, on_board/in_bom no, not power) become on_board, and PWR_FLAG
    power symbols become ordinary parts; both get a hidden BoundaryRole
    field (placeholder | flag) so they are identified by role, not by ref.
    Returns (view_tree, native_tree): the native netlist of the untouched
    project, for the VIEW_DIVERGENCE comparison."""
    src = sch.parent
    native = export_net(sch, tmp / "native.net")
    dst = tmp / "proj"
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("*.net", "*.json", "*-backups"))
    for tbl in ("sym-lib-table", "fp-lib-table"):
        p = dst / tbl
        if p.exists():
            p.write_text(p.read_text().replace("${KIPRJMOD}", str(src.resolve())))
    for f in dst.glob("*.kicad_sch"):
        try:
            tree = parse(f.read_text())
        except (ValueError, IndexError) as e:
            raise RuntimeError(f"CLI_FAIL schematic {f.name} unreadable: {e}")
        stub_libs, flag_libs = set(), set()
        for ls in find_all(find(tree, "lib_symbols") or [], "symbol"):
            ob, ib = find(ls, "on_board"), find(ls, "in_bom")
            pw = find(ls, "power")
            pr = {str(p[1]): str(p[2]) for p in find_all(ls, "property")}
            if (pw is None and ob and ob[1] == "no" and ib and ib[1] == "no"
                    and pr.get("State") == "stub"):
                ob[1] = "yes"
                stub_libs.add(str(ls[1]))
            elif pw is not None and pr.get("Value") == "PWR_FLAG":
                ls.remove(pw)
                if ob:
                    ob[1] = "yes"
                for p in find_all(ls, "property"):
                    if p[1] == "Reference":
                        p[2] = Q("FLG")
                flag_libs.add(str(ls[1]))
        for s in find_all(tree, "symbol"):
            lid = str(find(s, "lib_id")[1])
            if lid in stub_libs or lid in flag_libs:
                ob = find(s, "on_board")
                if ob:
                    ob[1] = "yes"
                s.insert(len(s) - 1, role_prop(s, "placeholder" if lid in stub_libs else "flag"))
            if lid in flag_libs:
                for p in find_all(s, "property"):
                    if p[1] == "Reference":
                        p[2] = Q(str(p[2]).lstrip("#"))
                for r in walk(s, "reference"):
                    r[1] = Q(str(r[1]).lstrip("#"))
        f.write_text(dumps(tree) + "\n")
    return export_net(dst / sch.name, tmp / "view.net"), native


def view_divergence(vcomps, vnets, ncomps, nnets, out):
    """The view may only ADD placeholder/flag nodes; everything else equal."""
    added = {r for r, c in vcomps.items() if c.get("BoundaryRole") in ("placeholder", "flag")}
    clash = added & set(ncomps)
    if clash:
        out.add("VIEW_DIVERGENCE", f"boundary refs collide with real parts: {sorted(clash)}")
    if set(vcomps) - added != set(ncomps):
        out.add("VIEW_DIVERGENCE", f"component sets differ: view-only {sorted(set(vcomps) - added - set(ncomps))} "
                f"native-only {sorted(set(ncomps) - set(vcomps))}")
    key = lambda nodes: sorted((x["ref"], x["pin"], x["type"]) for x in nodes)  # noqa: E731
    vn = {k: key([x for x in v if x["ref"] not in added]) for k, v in vnets.items()}
    vn = {k: v for k, v in vn.items() if v}
    nn = {k: key(v) for k, v in nnets.items() if v}
    # a net consisting only of placeholder pins does not exist natively
    for k in sorted(set(vn) | set(nn)):
        if vn.get(k) != nn.get(k):
            out.add("VIEW_DIVERGENCE", f"net {k}: view {vn.get(k)} != native {nn.get(k)}")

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


SHEET_KEYS = ("Owner", "Owner_Rev", "Sources")


def read_sheets(tree):
    """Netlist design section -> ({sheet name: {Owner, Owner_Rev, Sources}},
    {ref: sheet name}).  A drawn owner sheet states its owner, the owner's
    revision and its source inventory as title-block comments
    ``Owner: #9`` / ``Owner_Rev: 9r7`` / ``Sources: V_BR:U94``."""
    sheets = {}
    for sh in walk(find(tree, "design"), "sheet"):
        name = str(find(sh, "name")[1]).strip("/")
        kv = {}
        tb = find(sh, "title_block")
        for c in find_all(tb, "comment") if tb is not None else []:
            v = find(c, "value")
            txt = str(v[1]) if v is not None and len(v) > 1 else ""
            k, sep, val = txt.partition(":")
            if sep and k.strip() in SHEET_KEYS:
                kv[k.strip()] = val.strip()
        sheets[name] = kv
    where = {}
    for c in walk(find(tree, "components"), "comp"):
        sp = find(c, "sheetpath")
        nm = find(sp, "names") if sp is not None else None
        where[str(find(c, "ref")[1])] = str(nm[1]).strip("/") if nm is not None else ""
    return sheets, where


# ---------------------------------------------------------------- checks
def ep(s: str):
    """'U2:3 CTRL' -> ('U2', '3', 'CTRL'|None)."""
    s = str(s).strip()
    head, _, fn = s.partition(" ")
    ref, _, pin = head.partition(":")
    return ref, pin, (fn.strip() or None)


STUB_KEYS = {"sheet", "placeholder", "stub_rev", "state", "owner", "sources"}
NET_KEYS = {"name", "stub", "class", "endpoints", "endpoints_reason", "declared", "drivers",
            "pulls", "observed_driver", "expected_sources"}
CLASSES = {"push_pull", "open_drain", "analog", "resistive", "power", "ground"}
SOURCE_CLASSES = ("power", "ground")  # classes whose check enforces source identity
SRC_KEYS = {"id", "owner", "stub", "rev", "state", "endpoint"}


def validate_manifest(m, out: Findings):
    """Schema and coverage of the hand-written manifest.  True if usable."""
    bad = lambda msg: out.add("MANIFEST", msg)  # noqa: E731
    if not isinstance(m, dict) or m.get("schema") != 1:
        bad("ports manifest needs schema: 1")
        return False
    extra = set(m) - {"schema", "stubs", "flags", "chain", "nets"}
    if extra:
        bad(f"unknown top-level keys {sorted(extra)}")
    stubs = m.get("stubs")
    nets = m.get("nets")
    if not isinstance(stubs, dict) or not isinstance(nets, list) or not nets:
        bad("stubs must be a map and nets a non-empty list")
        return False
    ok = True
    for sid, st in stubs.items():
        if not isinstance(st, dict) or set(st) != STUB_KEYS:
            bad(f"stub {sid}: keys must be exactly {sorted(STUB_KEYS)}")
            ok = False
            continue
        if st["state"] not in ("placeholder", "drawn"):
            bad(f"stub {sid}: unknown state {st['state']!r} (placeholder | drawn)")
            ok = False
        if not isinstance(st["sources"], dict) or any(
                not isinstance(v, list) or not all(
                    isinstance(x, str) and re.fullmatch(r"[A-Za-z_]\w*(:\w+)?", x) for x in v)
                for v in st["sources"].values()):
            bad(f"stub {sid}: sources must map net -> [REF or REF:PIN]")
            ok = False
    names = []
    for n in nets:
        if not isinstance(n, dict) or "name" not in n or "class" not in n:
            bad(f"net entry {n!r} lacks name/class")
            ok = False
            continue
        names.append(n["name"])
        if set(n) - NET_KEYS:
            bad(f"{n['name']}: unknown keys {sorted(set(n) - NET_KEYS)}")
        if n["class"] not in CLASSES:
            bad(f"{n['name']}: unknown class {n['class']!r}")
            ok = False
        if n.get("stub") is not None and n["stub"] not in stubs:
            bad(f"{n['name']}: stub {n['stub']!r} not defined")
        for s in n.get("expected_sources", []) or []:
            if not isinstance(s, dict) or set(s) - SRC_KEYS or s.get("state") not in ("declared", "observed"):
                bad(f"{n['name']}: expected_sources entry {s!r} invalid "
                    "(keys id/owner/stub/rev/state/endpoint; state declared | observed)")
                ok = False
                continue
            # a stub-owned source carries its owner and the owner's revision
            # in BOTH states; an observed source names its visible endpoint
            need = (["owner", "rev"] if s.get("stub") is not None else []) + \
                (["endpoint"] if s["state"] == "observed" else ["stub"])
            miss = [k for k in need if not str(s.get(k) or "").strip()]
            if ":" in str(s.get("id", "")) or not str(s.get("id") or "").strip():
                bad(f"{n['name']}: expected source id {s.get('id')!r} must be a bare refdes")
                ok = False
            if miss:
                bad(f"{n['name']}: expected source {s.get('id')} lacks {miss}")
                ok = False
        if n["class"] in ("power", "ground") and "expected_sources" not in n:
            bad(f"{n['name']}: power/ground net needs expected_sources (may be [])")
        # source declarations are only meaningful where check_power enforces
        # them: reclassifying a net must not silently drop the owner checks
        if "expected_sources" in n and n["class"] not in SOURCE_CLASSES:
            out.add("SOURCE_CLASS", f"{n['name']}: expected_sources on class {n['class']!r} "
                    f"(source identity is enforced only on {SOURCE_CLASSES})")
            ok = False
        # one row per refdes per net, checked before anything collapses them
        rids = [s.get("id") for s in (n.get("expected_sources") or []) if isinstance(s, dict)]
        for r in sorted({x for x in rids if rids.count(x) > 1}, key=str):
            out.add("SOURCE_ATTR", f"{n['name']}: source {r} declared in {rids.count(r)} expected_sources rows")
            ok = False
    dup = {x for x in names if names.count(x) > 1}
    if dup:
        bad(f"duplicate nets {sorted(dup)}")
    cls_of = {n["name"]: n["class"] for n in nets if isinstance(n, dict) and "name" in n and "class" in n}
    for sid, st in stubs.items():
        if isinstance(st, dict):
            for net, ents in (st.get("sources") or {}).items():
                if net not in names:
                    bad(f"stub {sid}: sources name net {net} which the manifest does not list")
                elif cls_of.get(net) not in SOURCE_CLASSES:
                    out.add("SOURCE_CLASS", f"stub {sid}: inventory names net {net} of class "
                            f"{cls_of.get(net)!r}, which does not enforce source identity")
                    ok = False
                # one declaration per (stub, net, REF): a second pin for the
                # same REF must not select the source by list order
                refs = [str(e).partition(":")[0].strip() for e in (ents or []) if isinstance(ents, list)]
                for r in sorted({x for x in refs if refs.count(x) > 1}):
                    out.add("SOURCE_ATTR", f"stub {sid}: {net} inventory declares {r} {refs.count(r)} times "
                            f"({[e for e in ents if str(e).partition(':')[0].strip() == r]})")
                    ok = False
    return ok


def inv_entries(st, net):
    """Stub inventory for one net -> {ref: pin or None}."""
    out = {}
    for e in ((st.get("sources") or {}).get(net) or []):
        ref, _, pin = str(e).partition(":")
        out[ref.strip()] = pin.strip() or None
    return out


def parse_sources(s: str):
    """Placeholder Sources field 'V_BR:U90,U91; V_x:U2' -> {net: {ids}}."""
    out = {}
    for part in filter(None, (x.strip() for x in (s or "").split(";"))):
        net, _, ids = part.partition(":")
        out[net.strip()] = {i.strip() for i in ids.split(",") if i.strip()}
    return out


def check(manifest, comps, nets, out: Findings, sheets=None, where=None):
    stubs = manifest.get("stubs", {}) or {}
    sheets, where = sheets or {}, where or {}
    placeholders = {v["placeholder"]: k for k, v in stubs.items()}
    flag_refs = {r for r, c in comps.items() if c.get("BoundaryRole") == "flag"}
    role_ph = {r for r, c in comps.items() if c.get("BoundaryRole") == "placeholder"}
    for r in sorted(role_ph - set(placeholders)):
        out.add("PORT_UNLISTED", f"stub placeholder {r} is not a manifest stub")

    # stub state, revision and the owner's source inventory
    for sid, st in stubs.items():
        ph = st["placeholder"]
        present = ph in role_ph
        if ph in comps and not present:
            out.add("POWER_TRANSITION", f"stub {sid}: {ph} exists but is not a stub placeholder")
        if present:
            want = {k: set(v) for k, v in (st.get("sources") or {}).items() if v}
            got = parse_sources(comps[ph].get("Sources", ""))
            if got != want:
                out.add("POWER_DECL", f"stub {sid}: placeholder {ph} Sources {comps[ph].get('Sources')!r} "
                        f"(owner inventory) != manifest sources {st.get('sources')}")
        state = st.get("state", "placeholder")
        if state == "placeholder" and not present:
            out.add("POWER_TRANSITION", f"stub {sid}: placeholder {ph} missing but state=placeholder")
        if state == "drawn" and present:
            out.add("POWER_TRANSITION", f"stub {sid}: state=drawn but placeholder {ph} still present")
        if present and comps[ph].get("Stub_Rev") != str(st["stub_rev"]):
            out.add("POWER_TRANSITION",
                    f"stub {sid}: sheet Stub_Rev={comps[ph].get('Stub_Rev')!r} != manifest {st['stub_rev']!r}")
        if present and comps[ph].get("Owner") != str(st["owner"]):
            out.add("POWER_DECL", f"stub {sid}: placeholder {ph} Owner={comps[ph].get('Owner')!r} "
                    f"!= manifest owner {st['owner']!r}")
        if state == "drawn":
            # the drawn sheet itself is the evidence: owner, revision and
            # source inventory in its title block must match the manifest
            sh = sheets.get(str(st["sheet"]))
            if sh is None:
                out.add("POWER_TRANSITION", f"stub {sid}: drawn sheet {st['sheet']!r} not in the schematic")
            else:
                if sh.get("Owner") != str(st["owner"]):
                    out.add("POWER_DECL", f"stub {sid}: drawn sheet Owner={sh.get('Owner')!r} "
                            f"!= manifest owner {st['owner']!r}")
                if sh.get("Owner_Rev") != str(st["stub_rev"]):
                    out.add("POWER_TRANSITION", f"stub {sid}: drawn sheet Owner_Rev={sh.get('Owner_Rev')!r} "
                            f"!= manifest stub_rev {st['stub_rev']!r} (stale drawn revision)")
                want = {k: set(v) for k, v in (st.get("sources") or {}).items() if v}
                if parse_sources(sh.get("Sources", "")) != want:
                    out.add("POWER_DECL", f"stub {sid}: drawn sheet Sources={sh.get('Sources')!r} "
                            f"(owner inventory) != manifest sources {st.get('sources')}")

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
            elif r not in role_ph:
                out.add("PORT_MISSING", f"{name}: declared {r}:{p} is not a stub placeholder pin")
        declk = {(r, p) for r, p, _ in decl}
        # every placeholder pin on the net must be declared, wildcard or not
        for k in sorted(x for x in have - declk if x[0] in role_ph):
            out.add("PORT_UNDECLARED", f"{name}: stub pin {k[0]}:{k[1]} on net but not declared")
        any_ep = n.get("endpoints") == "*"
        if any_ep:
            # the wildcard waives only the enumeration of stable loads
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
            for k in sorted(have - expk - declk):
                if k[0] not in role_ph:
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
            check_power(n, name, nodes, pwr_out, stub_pwr, placeholders, stubs, comps, manifest, out, where)
        else:
            out.add("MANIFEST", f"{name}: unknown class {cls}")

    # unlisted nets touching a stub placeholder
    for name, nodes in nets.items():
        if name in listed:
            continue
        hit = [x for x in nodes if x["ref"] in role_ph and "no_connect" not in x["type"]]
        if hit:
            out.add("PORT_UNLISTED", f"{name}: crosses stub pin(s) "
                    + ", ".join(f"{x['ref']}:{x['pin']}" for x in hit) + " but is not in ports.yaml")

    # flags
    fl = manifest.get("flags", {}) or {}
    want_flags = set(fl.get("pwr_flag", []))
    got_flags = {}
    for nm, nodes in nets.items():
        k = len({x["ref"] for x in nodes if x["ref"] in flag_refs})
        if k:
            got_flags[nm] = k
    if want_flags != set(got_flags):
        out.add("FLAG_SET", f"PWR_FLAG nets {sorted(got_flags)} != manifest {sorted(want_flags)}")
    for nm, k in sorted(got_flags.items()):
        if k > 1:
            out.add("FLAG_SET", f"{nm}: {k} PWR_FLAGs (exactly one per flagged net)")
    unplaced = flag_refs - {x["ref"] for nodes in nets.values() for x in nodes}
    if unplaced:
        out.add("FLAG_SET", f"PWR_FLAG(s) on no net: {sorted(unplaced)}")
    want_nc = {tuple(ep(e)[:2]) for e in fl.get("no_connect", [])}
    got_nc = set()
    for nm, nodes in nets.items():
        for x in nodes:
            if "no_connect" in x["type"] and x["type"] != "no_connect" and x["ref"] in role_ph:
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


def check_power(n, name, nodes, pwr_out, stub_pwr, placeholders, stubs, comps, manifest, out, where):
    srcs = n.get("expected_sources", []) or []
    if stub_pwr:
        out.add("POWER_OBSERVED", f"{name}: power_out on stub placeholder "
                + ", ".join(f"{x['ref']}:{x['pin']}" for x in stub_pwr))
    observed = [s for s in srcs if s.get("state") == "observed"]
    declared = [s for s in srcs if s.get("state") == "declared"]
    vis = {(x["ref"], x["pin"]) for x in pwr_out if x["ref"] not in placeholders
           and comps.get(x["ref"], {}).get("BoundaryRole") != "flag"}
    want = {tuple(ep(s["endpoint"])[:2]) for s in observed}
    if vis != want:
        out.add("POWER_OBSERVED", f"{name}: visible power_out {sorted(vis)} != observed sources {sorted(want)}")
    for s in declared:
        sid = s.get("stub")
        st = stubs.get(sid)
        if st is None:
            out.add("POWER_DECL", f"{name}: declared source {s.get('id')} names unknown stub {sid}")
            continue
        if st.get("state", "placeholder") != "placeholder" or \
                comps.get(st["placeholder"], {}).get("BoundaryRole") != "placeholder":
            out.add("POWER_TRANSITION", f"{name}: {s.get('id')} declared but stub {sid} is drawn")
    for s in observed:
        sid = s.get("stub")
        if sid and stubs.get(sid, {}).get("state", "placeholder") == "placeholder":
            out.add("POWER_TRANSITION", f"{name}: {s.get('id')} marked observed while stub {sid} is a placeholder")
        if sid in stubs:
            ref = ep(s["endpoint"])[0]
            if where.get(ref) != str(stubs[sid]["sheet"]):
                out.add("POWER_DECL", f"{name}: observed source {s.get('id')} ({ref}) is on sheet "
                        f"{where.get(ref)!r}, not owner sheet {stubs[sid]['sheet']!r}")
    # owner and revision of every stub-owned source, in both states
    for s in srcs:
        sid = s.get("stub")
        st = stubs.get(sid)
        if st is None:
            continue
        if str(s.get("owner")) != str(st["owner"]):
            out.add("POWER_DECL", f"{name}: {s.get('id')} owner {s.get('owner')!r} != stub {sid} owner {st['owner']!r}")
        if str(s.get("rev")) != str(st["stub_rev"]):
            out.add("POWER_TRANSITION", f"{name}: {s.get('id')} rev {s.get('rev')!r} != stub {sid} "
                    f"rev {st['stub_rev']!r}")
    # completeness against each stub's own source table
    ids = {s.get("id") for s in srcs}
    owner_of = {}
    for sid, st in stubs.items():
        for ref in inv_entries(st, name):
            if ref in owner_of:
                out.add("SOURCE_ATTR", f"{name}: {ref} claimed by stubs {owner_of[ref]} and {sid}")
            owner_of.setdefault(ref, sid)
            if ref not in ids:
                out.add("POWER_DECL", f"{name}: stub {sid} supplies {ref} but expected_sources lacks it")
    for s in srcs:
        sid = s.get("stub")
        if sid and s.get("id") not in inv_entries(stubs.get(sid, {}), name):
            out.add("POWER_DECL", f"{name}: source {s.get('id')} not in stub {sid}'s source table")
    # identity: an inventory REF binds its row to the full attribution of
    # the owning stub; stripping stub/owner/rev does not make it "stable"
    for s in srcs:
        osid = owner_of.get(s.get("id"))
        if osid is None:
            continue
        ost = stubs[osid]
        # wrong (non-empty) owner/rev values are POWER_DECL/POWER_TRANSITION
        # below; here: wrong or missing stub, or stripped owner/rev
        if s.get("stub") != osid or not str(s.get("owner") or "").strip() or \
                not str(s.get("rev") or "").strip():
            out.add("SOURCE_ATTR", f"{name}: {s.get('id')} is in stub {osid}'s inventory but its row has "
                    f"stub={s.get('stub')!r} owner={s.get('owner')!r} rev={s.get('rev')!r} "
                    f"(need {osid!r}/{ost['owner']!r}/{ost['stub_rev']!r})")
    # endpoint identity: refdes, pin and net of every observed row
    onnet = {(x["ref"], x["pin"]) for x in nodes}
    for s in observed:
        r, p = ep(s["endpoint"])[:2]
        if r != s.get("id"):
            out.add("SOURCE_ENDPOINT", f"{name}: observed source {s.get('id')} names endpoint {r}:{p} "
                    "(a different component; the endpoint refdes must be the source id)")
        if (r, p) not in onnet:
            out.add("SOURCE_ENDPOINT", f"{name}: observed endpoint {r}:{p} is not on net {name}")
        osid = owner_of.get(s.get("id"))
        if osid is not None and stubs[osid].get("state") == "drawn":
            ipin = inv_entries(stubs[osid], name)[s.get("id")]
            if ipin is None:
                out.add("SOURCE_ENDPOINT", f"{name}: drawn stub {osid} inventory names {s.get('id')} "
                        "without its pin (REF:PIN required once drawn)")
            elif ipin != p:
                out.add("SOURCE_ENDPOINT", f"{name}: observed {r}:{p} != owner-declared {s.get('id')}:{ipin}")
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
        try:
            manifest = yaml.safe_load(pathlib.Path(a.ports).read_text())
        except OSError as e:
            raise ValueError(f"ports manifest unreadable: {e}") from None
        if validate_manifest(manifest, out):
            with tempfile.TemporaryDirectory(prefix="elec-sch-bnd-") as td:
                tree, ntree = boundary_view(pathlib.Path(a.sch).resolve(), pathlib.Path(td))
            comps, nets = read_netlist(tree)
            ncomps, nnets = read_netlist(ntree)
            view_divergence(comps, nets, ncomps, nnets, out)
            sheets, where = read_sheets(tree)
            check(manifest, comps, nets, out, sheets, where)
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
