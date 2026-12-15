"""Generate native KiCad 10 schematics from a reviewed YAML design.

    python3 schgen.py <design.yaml> <out_dir>

The design YAML is the reviewed source for the Gate 2b schematics; the
generated ``.kicad_sch``/``.kicad_pro`` files are committed and CI checks
that regenerating gives identical files (``ci.sh regen``).

Connectivity is drawn explicitly: every connected pin gets a short wire
stub ending in a label.  The label kind follows the net:
  * net in ``power_nets``           -> project power symbol (global)
  * net in the sheet's ``ports``    -> hierarchical label
  * otherwise                       -> local label
  * pin mapped to ``NC``            -> no-connect flag
Sub-sheets are instantiated on the root sheet; each sheet pin gets a stub
and a local label of the same name, which joins the sheets.

Design keys: project, title, rev, lib (path to thermostat.kicad_sym,
relative to the design file), power_nets [..], sheets [..].
Sheet keys: name, file (root: omit), ports {NAME: shape}, parts [..],
flags [net, ..] (PWR_FLAG), notes [..].
Part keys: ref, sym, value, footprint, fields {..}, dnp, pins {num: net}.
"""
from __future__ import annotations

import json
import pathlib
import sys
import uuid

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from kisexp import Q, dumps, find, find_all, parse  # noqa: E402

G = 2.54
NS = uuid.UUID("6f1d2c3a-1b7e-4d2f-9a51-0c9e2b7f4a10")
PAPERS = [("A4", 297, 210), ("A3", 420, 297), ("A2", 594, 420),
          ("A1", 841, 594), ("A0", 1189, 841)]
SCH_VERSION = "20260306"


def uid(*parts) -> Q:
    return Q(str(uuid.uuid5(NS, "/".join(str(p) for p in parts))))


def snap(v):
    return round(v / 1.27) * 1.27


def f(v):
    return f"{round(v, 4):g}"


def font(size=1.27, justify=None):
    e = ["effects", ["font", ["size", f(size), f(size)]]]
    if justify:
        e.append(["justify"] + justify.split())
    return e


class Lib:
    def __init__(self, path):
        tree = parse(pathlib.Path(path).read_text())
        self.syms = {str(s[1]): s for s in find_all(tree, "symbol")}

    def get(self, name):
        if name not in self.syms:
            raise KeyError(f"symbol {name!r} not in project library")
        return self.syms[name]

    def pins(self, name):
        """{number: (x, y, angle, type, name)} in symbol coordinates."""
        out = {}
        for unit in find_all(self.get(name), "symbol"):
            for p in find_all(unit, "pin"):
                at = find(p, "at")
                num = str(find(p, "number")[1])
                nm = str(find(p, "name")[1])
                out[num] = (float(at[1]), float(at[2]), int(at[3]), p[1], nm)
        return out

    def is_power(self, name):
        return find(self.get(name), "power") is not None

    def embedded(self, name):
        s = list(self.get(name))
        s[1] = Q(f"thermostat:{name}")
        return s


def rot(dx, dy, a):
    """Symbol offset (y up) -> schematic offset (y down) for rotation a."""
    x, y = dx, -dy
    for _ in range((a // 90) % 4):
        x, y = y, -x
    return x, y


def outward(pin_ang, a):
    """Unit vector pointing away from the body at a pin's connection end."""
    # pin angle points from the connection end into the body
    v = {0: (-1, 0), 90: (0, 1), 180: (1, 0), 270: (0, -1)}[pin_ang]
    x, y = v
    for _ in range((a // 90) % 4):
        x, y = y, -x
    return x, y


def text_len(s, size=1.27):
    return len(s) * size * 0.9 + 1.0


class Sheet:
    def __init__(self, design, sdef, lib, root_uuid, sheet_uuid, path):
        self.d = design
        self.s = sdef
        self.lib = lib
        self.root_uuid = root_uuid
        self.uuid = sheet_uuid
        self.path = path  # instance path string
        self.items = []
        self.used = set()
        self.pwr_n = 0
        self.key = sdef.get("file", "root")

    def next_ref(self, prefix):
        cnt = self.d.setdefault("_refcount", {})
        cnt[prefix] = cnt.get(prefix, 0) + 1
        return f"{prefix}{cnt[prefix]:04d}"

    # -- primitives ---------------------------------------------------
    def wire(self, x1, y1, x2, y2, tag):
        self.items.append(["wire", ["pts", ["xy", f(x1), f(y1)], ["xy", f(x2), f(y2)]],
                           ["stroke", ["width", "0"], ["type", "default"]],
                           ["uuid", uid(self.key, "w", tag)]])

    def label(self, kind, name, x, y, ang, tag, shape=None):
        just = "left bottom" if ang in (0, 90) else "right bottom"
        if kind == "hierarchical_label":
            just = "left" if ang in (0, 90) else "right"
            # hierarchical label angle points away from the wire end
            ang = (ang + 180) % 360
        el = [kind, Q(name)]
        if shape:
            el.append(["shape", shape])
        el += [["at", f(x), f(y), str(ang)], font(1.27, just), ["uuid", uid(self.key, "l", tag)]]
        self.items.append(el)

    def noconnect(self, x, y, tag):
        self.items.append(["no_connect", ["at", f(x), f(y)], ["uuid", uid(self.key, "nc", tag)]])

    def symbol(self, lib_name, ref, value, x, y, a, props, tag, dnp=False, power=False):
        pins = self.lib.pins(lib_name)
        sym = ["symbol", ["lib_id", Q(f"thermostat:{lib_name}")], ["at", f(x), f(y), str(a)],
               ["unit", "1"], ["body_style", "1"], ["exclude_from_sim", "yes"]]
        libsym = self.lib.get(lib_name)
        in_bom = find(libsym, "in_bom")[1]
        on_board = find(libsym, "on_board")[1]
        sym += [["in_bom", in_bom], ["on_board", on_board], ["in_pos_files", on_board],
                ["dnp", "yes" if dnp else "no"], ["uuid", uid(self.key, "s", tag)]]
        base = {str(p[1]): p for p in find_all(libsym, "property")}
        allp = {k: str(v[2]) for k, v in base.items()}
        allp.update({"Reference": ref, "Value": value})
        allp.update({k: str(v) for k, v in (props or {}).items()})
        for k, v in allp.items():
            hide = k not in ("Reference", "Value") or power and k == "Reference"
            if k == "Reference" and power:
                hide = True
            bp = base.get(k)
            if bp is not None:
                dx, dy = float(find(bp, "at")[1]), float(find(bp, "at")[2])
            else:
                dx, dy = 0.0, 0.0
            ox, oy = rot(dx, dy, a) if k in ("Reference", "Value") else (0, 0)
            p = ["property", Q(k), Q(v), ["at", f(x + ox), f(y + oy), "0"],
                 ["show_name", "no"], ["do_not_autoplace", "no"]]
            if hide:
                p.append(["hide", "yes"])
            p.append(font())
            sym.append(p)
        for num in sorted(pins, key=lambda s: (len(s), s)):
            sym.append(["pin", Q(num), ["uuid", uid(self.key, "p", tag, num)]])
        sym.append(["instances", ["project", Q(self.d["project"]),
                                  ["path", Q(self.path), ["reference", Q(ref)], ["unit", "1"]]]])
        self.items.append(sym)
        self.used.add(lib_name)
        return pins

    # -- composite ----------------------------------------------------
    def attach(self, net, px, py, ox, oy, tag):
        ports = self.s.get("ports", {}) or {}
        if net == "NC":
            self.noconnect(px, py, tag)
            return
        ex, ey = px + ox * G, py + oy * G
        self.wire(px, py, ex, ey, tag)
        ang = {(-1, 0): 180, (1, 0): 0, (0, -1): 90, (0, 1): 270}[(ox, oy)]
        if net in self.d.get("power_nets", []):
            self.symbol(net, self.next_ref("#PWR"), net, ex, ey, 0, None,
                        f"pwr{tag}", power=True)
        elif net in ports:
            shape = ports[net]
            self.label("hierarchical_label", net, ex, ey, ang if ang in (0, 180) else ang,
                       tag, shape=shape)
        else:
            self.label("label", net, ex, ey, ang, tag)

    def place_parts(self, x0, y0, width):
        parts = self.s.get("parts", []) or []
        x, y, row_h = x0, y0, 0.0
        max_x = x0
        for part in parts:
            name = part["sym"]
            pins = self.lib.pins(name)
            two = len(pins) <= 2 and all(abs(p[0]) < 0.01 for p in pins.values())
            a = 90 if two else 0
            nets = {str(k): str(v) for k, v in (part.get("pins") or {}).items()}
            unknown = set(nets) - set(pins)
            if unknown:
                raise SystemExit(f"{part['ref']}: pins {sorted(unknown)} not on symbol {name}")
            # extents
            xs, ys = [], []
            lab_l = lab_r = 0.0
            for num, (px, py, pa, pt, pn) in pins.items():
                sx, sy = rot(px, py, a)
                xs.append(sx)
                ys.append(sy)
                net = nets.get(num, "")
                ln = text_len(net) + G + 2.54
                if sx < 0:
                    lab_l = max(lab_l, ln)
                else:
                    lab_r = max(lab_r, ln)
            minx, maxx = min(xs), max(xs)
            miny, maxy = min(ys) - G, max(ys) + G
            w = (maxx - minx) + lab_l + lab_r + 2 * G
            h = (maxy - miny) + 4 * G
            if x + w > x0 + width and x > x0:
                x = x0
                y += row_h
                row_h = 0.0
            cx = snap(x + lab_l - minx + G)
            cy = snap(y - miny + 2 * G)
            missing = [n for n in pins if n not in nets]
            if missing:
                raise SystemExit(f"{part['ref']}: unassigned pins {missing} (use NC)")
            self.symbol(name, part["ref"], str(part.get("value", name)), cx, cy, a,
                        {**(part.get("fields") or {}),
                         **({"Footprint": part["footprint"]} if part.get("footprint") else {})},
                        part["ref"], dnp=bool(part.get("dnp")))
            for num, (px, py, pa, pt, pn) in pins.items():
                sx, sy = rot(px, py, a)
                ox, oy = outward(pa, a)
                self.attach(nets[num], cx + sx, cy + sy, ox, oy, f"{part['ref']}.{num}")
            x += w
            max_x = max(max_x, x)
            row_h = max(row_h, h)
        return max_x, y + row_h

    def flags(self, x0, y0):
        x = x0
        for net in self.s.get("flags", []) or []:
            self.symbol("PWR_FLAG", self.next_ref("#FLG"), "PWR_FLAG", x, y0, 0, None,
                        f"flg{net}", power=True)
            self.wire(x, y0, x, y0 + G, f"flg{net}")
            self.symbol(net, self.next_ref("#PWR"), net, x, y0 + G, 180, None,
                        f"flgp{net}", power=True)
            x += 6 * G
        return y0 + 4 * G if self.s.get("flags") else y0

    def notes(self, x0, y0):
        y = y0
        for n in self.s.get("notes", []) or []:
            self.items.append(["text", Q(n), ["exclude_from_sim", "no"], ["at", f(x0), f(y), "0"],
                               font(1.27, "left bottom"), ["uuid", uid(self.key, "t", n[:40])]])
            y += G * (1 + n.count("\n"))
        return y + G

    def emit(self, children=None, sheet_instances=False, page_w=None):
        tb = ["title_block", ["title", Q(self.s.get("title", self.d.get("title", "")) + (
            "" if self.s.get("name") == "root" else f" - {self.s['name']}"))],
              ["rev", Q(str(self.d.get("rev", "")))],
              ["company", Q(self.d.get("company", ""))]]
        for i, c in enumerate(self.d.get("comments", [])[:9], 1):
            tb.append(["comment", str(i), Q(c)])
        libs = ["lib_symbols"] + [self.lib.embedded(n) for n in sorted(self.used)]
        doc = ["kicad_sch", ["version", SCH_VERSION], ["generator", Q("thermostat_schgen")],
               ["generator_version", Q("10.0")], ["uuid", Q(str(self.uuid))],
               ["paper", Q(self.paper)], tb, libs] + self.items
        if children:
            doc += children
        if sheet_instances:
            doc.append(["sheet_instances", ["path", Q("/"), ["page", Q("1")]]])
        doc.append(["embedded_fonts", "no"])
        return dumps(doc) + "\n"

    def layout(self, extra_w=0):
        width = float(self.s.get("width", 380))
        y = 25.4
        y = self.notes(20.32, y)
        y = self.flags(25.4, y + G)
        mx, my = self.place_parts(20.32, y, width - extra_w)
        return mx, my


def choose_paper(w, h):
    for name, pw, ph in PAPERS:
        if w + 20 <= pw and h + 30 <= ph:
            return name
    return "A0"


def build(design_path, out_dir):
    design_path = pathlib.Path(design_path)
    d = yaml.safe_load(design_path.read_text())
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    lib = Lib((design_path.parent / d["lib"]).resolve())
    proj = d["project"]
    root_uuid = uid(proj, "root")
    sheets = d["sheets"]
    root_def = next(s for s in sheets if s.get("name") == "root")
    subs = [s for s in sheets if s.get("name") != "root"]

    root = Sheet(d, root_def, lib, root_uuid, root_uuid, f"/{root_uuid}")
    mx, my = root.layout()
    # sheet symbols, stacked down the left below the root parts
    children = []
    y = my + 2 * G
    x = 50.8
    col_w = 0
    for i, s in enumerate(subs):
        su = uid(proj, "sheet", s["file"])
        ports = list((s.get("ports") or {}).items())
        hgt = max(4, len(ports) + 1) * G
        maxlen = max([len(p) for p, _ in ports] + [len(s["name"])])
        wdt = snap(max(30.48, maxlen * 1.27 * 0.9 + 10.16))
        if y + hgt > 560:
            y = my + 2 * G
            x += col_w + 60
            col_w = 0
        blk = ["sheet", ["at", f(x), f(y)], ["size", f(wdt), f(hgt)],
               ["exclude_from_sim", "no"], ["in_bom", "yes"], ["on_board", "yes"], ["dnp", "no"],
               ["stroke", ["width", "0"], ["type", "solid"]],
               ["fill", ["color", "0", "0", "0", "0"]], ["uuid", su],
               ["property", Q("Sheetname"), Q(s["name"]), ["at", f(x), f(y - 0.7), "0"],
                ["show_name", "no"], ["do_not_autoplace", "no"], font(1.524, "left bottom")],
               ["property", Q("Sheetfile"), Q(s["file"]), ["at", f(x), f(y + hgt + 0.6), "0"],
                ["show_name", "no"], ["do_not_autoplace", "no"], font(1.27, "left top")]]
        for k, (pname, shape) in enumerate(ports):
            py = y + (k + 1) * G
            blk.append(["pin", Q(pname), shape, ["at", f(x), f(py), "180"],
                        ["uuid", uid(proj, "sp", s["file"], pname)], font(1.27, "left")])
            root.wire(x, py, x - G, py, f"sp{s['file']}{pname}")
            root.label("label", pname, x - G, py, 180, f"sp{s['file']}{pname}")
        blk.append(["instances", ["project", Q(proj), ["path", Q(f"/{root_uuid}"),
                                                       ["page", Q(str(i + 2))]]]])
        children.append(blk)
        col_w = max(col_w, wdt)
        y += hgt + 4 * G
    root.paper = choose_paper(max(mx, x + col_w + 20), max(y, my))
    (out / f"{proj}.kicad_sch").write_text(root.emit(children, sheet_instances=True), newline="\n")

    pro_sheets = [[str(root_uuid), "Root"]]
    for s in subs:
        su = uid(proj, "sheet", s["file"])
        sh = Sheet(d, s, lib, su, su, f"/{root_uuid}/{su}")
        mx, my = sh.layout()
        sh.paper = choose_paper(mx, my)
        (out / s["file"]).write_text(sh.emit(), newline="\n")
        pro_sheets.append([str(su), s["name"]])

    pro = {"meta": {"filename": f"{proj}.kicad_pro", "version": 3},
           "sheets": pro_sheets,
           "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
           "text_variables": {}}
    (out / f"{proj}.kicad_pro").write_text(json.dumps(pro, indent=2) + "\n", newline="\n")
    rel = pathlib.Path(lib_rel(out, (design_path.parent / d["lib"]).resolve()))
    (out / "sym-lib-table").write_text(
        "(sym_lib_table\n\t(version 7)\n\t(lib (name \"thermostat\") (type \"KiCad\") "
        f"(uri \"${{KIPRJMOD}}/{rel.as_posix()}\") (options \"\") (descr \"project library\"))\n)\n",
        newline="\n")
    fp = d.get("fp_lib")
    if fp:
        relfp = pathlib.Path(lib_rel(out, (design_path.parent / fp).resolve()))
        (out / "fp-lib-table").write_text(
            "(fp_lib_table\n\t(version 7)\n\t(lib (name \"thermostat\") (type \"KiCad\") "
            f"(uri \"${{KIPRJMOD}}/{relfp.as_posix()}\") (options \"\") (descr \"project footprints\"))\n)\n",
            newline="\n")
    print(f"generated {proj}: {1 + len(subs)} sheets in {out}")


def lib_rel(out_dir, target):
    import os
    return os.path.relpath(target, out_dir.resolve())


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
