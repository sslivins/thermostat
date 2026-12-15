"""Generate the project symbol library from reviewed YAML pin tables.

    python3 symgen.py <lib_dir>

Reads ``<lib_dir>/symbols/*.yaml`` and writes
``<lib_dir>/thermostat.kicad_sym``.  Every symbol is drawn here (no
stock-library copies), so the library has a single source: the YAML
pin tables, which carry the datasheet provenance fields.

YAML keys per symbol:
  name, ref, template (ic | stub | conn | tp | power | flag | fet_n | fet_p
  | one of TWO_PIN: r c c_pol l d d_schottky d_zener d_tvs d_tvs_bi led sw),
  value, description, footprint, fields{...},
  pins: [[number, name, type, side], ...]   (ic, stub, conn)
  pins: [[number, name, type, role], ...]   (fet_n, fet_p; role G | D | S)
  Pin names must be YAML strings: the loader (strictyaml) keeps on/off/
  yes/no as strings and a non-string name is an error here.
  power_net: <net>                          (power)
  in_bom / on_board                         (default yes; stub: no)
"""
from __future__ import annotations

import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import strictyaml  # noqa: E402
from kisexp import Q, dumps  # noqa: E402

G = 2.54
PIN_TYPES = {
    "input", "output", "bidirectional", "tri_state", "passive", "free",
    "unspecified", "power_in", "power_out", "open_collector",
    "open_emitter", "no_connect",
}
REQUIRED_FIELDS = [
    "Manufacturer", "MPN", "Datasheet", "DS_Rev", "LCSC", "JLC_Class",
    "Height_mm", "Side", "Mount", "Ratings", "Alternates", "Hand_Class",
    "State",
]


def font(size=1.27):
    return ["effects", ["font", ["size", str(size), str(size)]]]


def prop(name, value, x=0.0, y=0.0, hide=False, rot=0):
    p = ["property", Q(name), Q(value), ["at", f"{x:g}", f"{y:g}", str(rot)],
         ["show_name", "no"], ["do_not_autoplace", "no"]]
    if hide:
        p.append(["hide", "yes"])
    p.append(font())
    return p


def pin(ptype, x, y, ang, length, name, number, hidden=False):
    assert ptype in PIN_TYPES, ptype
    p = ["pin", ptype, "line", ["at", f"{x:g}", f"{y:g}", str(ang)],
         ["length", f"{length:g}"]]
    if hidden:
        p.append(["hide", "yes"])
    p += [["name", Q(name), font()], ["number", Q(str(number)), font()]]
    return p


def stroke(w=0.254):
    return ["stroke", ["width", f"{w:g}"], ["type", "default"]]


def rect(x1, y1, x2, y2, fill="background"):
    return ["rectangle", ["start", f"{x1:g}", f"{y1:g}"],
            ["end", f"{x2:g}", f"{y2:g}"], stroke(), ["fill", ["type", fill]]]


def poly(pts, fill="none", w=0.254):
    return ["polyline", ["pts"] + [["xy", f"{x:g}", f"{y:g}"] for x, y in pts],
            stroke(w), ["fill", ["type", fill]]]


def ceil_to(v, step):
    k = -(-v // step)
    return k * step


# Two-pin templates and the stock KiCad Device symbol whose pin numbers,
# names and types they must reproduce (lib_check CONVENTION), so stock and
# JLC footprints map pad-for-pin: R/C/L pad 1 = pin 1, diode pad 1 = K.
TWO_PIN = {
    "r": ("R", ("", "")), "c": ("C", ("", "")), "c_pol": ("C_Polarized", ("", "")),
    "l": ("L", ("1", "2")),
    "d": ("D", ("K", "A")), "d_schottky": ("D_Schottky", ("K", "A")),
    "d_zener": ("D_Zener", ("K", "A")), "d_tvs": ("D_Zener", ("K", "A")),
    "led": ("LED", ("K", "A")), "d_tvs_bi": ("D_TVS", ("A1", "A2")),
    "sw": (None, ("1", "2")),
}


def two_pin_body(tpl):
    """Vertical two-pin body between y=-2.54 and +2.54; pins (length 1.27)
    end there, pin 1 at the top (0, +3.81) like the stock R.  Every glyph
    reaches both pin ends: no gaps."""
    lead = lambda y0, y1: poly([(0, y0), (0, y1)])  # noqa: E731
    if tpl == "r":
        return [rect(-1.016, -2.54, 1.016, 2.54, "none")]
    if tpl == "l":
        return [rect(-1.016, -2.54, 1.016, 2.54, "outline")]
    if tpl in ("c", "c_pol"):
        g = [poly([(-2.032, 0.762), (2.032, 0.762)], w=0.508),
             poly([(-2.032, -0.762), (2.032, -0.762)], w=0.508),
             lead(2.54, 0.762), lead(-2.54, -0.762)]
        if tpl == "c_pol":  # "+" marks pin 1 (top plate)
            g += [poly([(-1.778, 1.778), (-0.762, 1.778)]), poly([(-1.27, 1.27), (-1.27, 2.286)])]
        return g
    if tpl in ("d", "d_schottky", "d_zener", "d_tvs", "led"):
        # cathode (pin 1) top, anode (pin 2) bottom; triangle points at K
        g = [poly([(-1.27, -1.27), (1.27, -1.27), (0, 1.27), (-1.27, -1.27)]),
             lead(1.27, 2.54), lead(-1.27, -2.54)]
        if tpl == "d":
            g.append(poly([(-1.27, 1.27), (1.27, 1.27)]))
        elif tpl == "d_schottky":
            g.append(poly([(-1.27, 0.762), (-1.27, 1.27), (1.27, 1.27), (1.27, 1.778)]))
        elif tpl in ("d_zener", "d_tvs"):
            g.append(poly([(-1.778, 0.762), (-1.27, 1.27), (1.27, 1.27), (1.778, 1.778)]))
        else:  # led: bar plus two emission arrows
            g.append(poly([(-1.27, 1.27), (1.27, 1.27)]))
            for dy in (0.0, -1.016):
                g.append(poly([(1.778, dy), (2.794, dy + 1.016)]))
                g.append(poly([(2.794, dy + 1.016), (2.286, dy + 1.016), (2.794, dy + 0.508),
                               (2.794, dy + 1.016)], fill="outline"))
        return g
    if tpl == "d_tvs_bi":
        return [poly([(-1.27, 2.54), (1.27, 2.54), (0, 0), (-1.27, 2.54)]),
                poly([(-1.27, -2.54), (1.27, -2.54), (0, 0), (-1.27, -2.54)]),
                poly([(-1.778, -0.508), (-1.27, 0), (1.27, 0), (1.778, 0.508)])]
    if tpl == "sw":
        return [poly([(0, -2.54), (1.27, 1.27)]), lead(2.54, 1.27)]
    raise ValueError(tpl)

def build_symbol(d):
    name = d["name"]
    tpl = d.get("template", "ic")
    for r in d.get("pins") or []:
        if not isinstance(r, list) or len(r) < 3 or not isinstance(r[1], str) or not isinstance(r[2], str):
            raise ValueError(f"{name}: pin {r!r}: name and type must be YAML strings "
                             "(quote ON/OFF/YES/NO and numeric names)")
    flds = d.get("fields", {}) or {}
    is_power = tpl in ("power", "flag")
    in_bom = d.get("in_bom", not is_power and tpl != "stub")
    on_board = d.get("on_board", not is_power and tpl != "stub")
    sym = ["symbol", Q(name)]
    if is_power:
        sym.append(["power", "global"])
        sym.append(["pin_numbers", ["hide", "yes"]])
        sym.append(["pin_names", ["offset", "0"], ["hide", "yes"]])
    elif tpl in TWO_PIN or tpl in ("tp", "fet_n", "fet_p"):
        sym.append(["pin_numbers", ["hide", "yes"]])
        sym.append(["pin_names", ["offset", "0"], ["hide", "yes"]])
    elif tpl == "darray":  # numbers shown (SOT-23 lead check), glyph carries the names
        sym.append(["pin_names", ["offset", "0"], ["hide", "yes"]])
    else:
        sym.append(["pin_names", ["offset", "1.016"]])
    sym += [["exclude_from_sim", "yes"], ["in_bom", "yes" if in_bom else "no"],
            ["on_board", "yes" if on_board else "no"],
            ["in_pos_files", "yes" if on_board else "no"],
            ["duplicate_pin_numbers_are_jumpers", "no"]]

    body = []
    pins = []
    if tpl in ("power", "flag"):
        net = d.get("power_net", name)
        is_gnd = "GND" in net or net.endswith("_N") or net == "VSS"
        if tpl == "flag":
            body.append(poly([(0, 0), (0, 1.27), (-1.016, 1.905), (0, 2.54),
                              (1.016, 1.905), (0, 1.27)]))
            pins.append(pin("power_out", 0, 0, 90, 0, "", 1))
            ref, val, vy = "#FLG", "PWR_FLAG", 3.81
        elif is_gnd:
            body.append(poly([(0, 0), (0, -1.27), (1.27, -1.27), (0, -2.54),
                              (-1.27, -1.27), (0, -1.27)]))
            pins.append(pin("power_in", 0, 0, 270, 0, "", 1))
            ref, val, vy = "#PWR", net, -3.81
        else:
            body.append(poly([(0, 0), (0, 1.27)]))
            body.append(poly([(-1.27, 1.27), (1.27, 1.27)], w=0.3))
            pins.append(pin("power_in", 0, 0, 90, 0, "", 1))
            ref, val, vy = "#PWR", net, 2.54
        props = [prop("Reference", ref, 0, vy - 2.54, hide=True),
                 prop("Value", val, 0, vy)]
        bbox = (-2.54, -5.08, 2.54, 5.08)
    elif tpl in TWO_PIN:
        body = two_pin_body(tpl)
        ptype = "passive"
        n1, n2 = TWO_PIN[tpl][1]
        pins = [pin(ptype, 0, 3.81, 270, 1.27, n1, 1),
                pin(ptype, 0, -3.81, 90, 1.27, n2, 2)]
        props = [prop("Reference", d.get("ref", "X"), 2.54, 0.635),
                 prop("Value", d.get("value", name), 2.54, -1.27)]
        bbox = (-2.54, -3.81, 2.54, 3.81)
    elif tpl == "tp":
        body = [["circle", ["center", "0", "1.27"], ["radius", "0.762"], stroke(),
                 ["fill", ["type", "none"]]]]
        pins = [pin("passive", 0, 0, 90, 0.508, "1", 1)]
        props = [prop("Reference", d.get("ref", "TP"), 1.524, 2.54),
                 prop("Value", d.get("value", name), 1.524, 0.508)]
        bbox = (-2.54, 0, 2.54, 2.54)
    elif tpl in ("fet_n", "fet_p"):
        # stock Q_NMOS_SSSGD / Q_PMOS convention: G left at (-5.08, 0), the
        # drain/source pins on the right rail; multi-pin D/S (power package
        # leads + exposed pad) are stacked on one point, first visible, the
        # rest hidden, so every pad maps to a pin (PADMAP) with one wire.
        rows = d["pins"]
        n = tpl == "fet_n"
        dy = 5.08 if n else -5.08  # drain end: top for N, bottom for P
        at = {"G": (-5.08, 0, 0), "D": (2.54, dy, 270 if n else 90), "S": (2.54, -dy, 90 if n else 270)}
        seen = set()
        for r in rows:
            role = r[3] if len(r) > 3 else None
            if role not in at:
                raise ValueError(f"{name}: fet pin {r[0]} needs role G|D|S, got {role!r}")
            x, y, ang = at[role]
            pins.append(pin(r[2], x, y, ang, 2.54, str(r[1]), r[0], hidden=role in seen))
            seen.add(role)
        if seen != {"G", "D", "S"}:
            raise ValueError(f"{name}: fet needs G, D and S pins, got {sorted(seen)}")
        s = 1 if n else -1
        body = [poly([(-2.54, 0), (-1.778, 0)]),
                poly([(-1.778, -1.905), (-1.778, 1.905)]),
                poly([(-1.016, 1.27), (-1.016, 2.032)], w=0.4),
                poly([(-1.016, -0.381), (-1.016, 0.381)], w=0.4),
                poly([(-1.016, -2.032), (-1.016, -1.27)], w=0.4),
                poly([(-1.016, 1.651 * s), (2.54, 1.651 * s), (2.54, 2.54 * s)]),
                poly([(-1.016, -1.651 * s), (2.54, -1.651 * s), (2.54, -2.54 * s)]),
                poly([(-1.016, 0), (0.762, 0), (0.762, -1.651 * s)])]
        # arrow on the body lead: into the channel for N, out for P
        tip, base = (-1.016, 0.254) if n else (0.254, -1.016)
        body.append(poly([(tip, 0), (base, 0.508), (base, -0.508), (tip, 0)], fill="outline"))
        props = [prop("Reference", d.get("ref", "Q"), 5.08, 1.27),
                 prop("Value", d.get("value", name), 5.08, -1.27)]
        bbox = (-5.08, -5.08, 2.54, 5.08)
    elif tpl == "darray":
        # discrete diodes in a 3-lead package (SOT-23): one diode per arm,
        # arms on the left joined at the common pin on the right.  Keys:
        # kind d|schottky|zener, common [num, name], arms [[num, name], ...]
        # (1 or 2), nc [[num, name], ...] (hidden no_connect pins for unused
        # leads, so every pad maps to a pin).  The glyph polarity is derived
        # from the verified pin roles: the common pin is named K or A, every
        # arm the opposite role (A1, A2 / K1, K2).  common_is, if given, is a
        # cross-check only: a contradiction is refused, never drawn.
        kind = d.get("kind", "d")
        arms = d.get("arms") or []
        if kind not in ("d", "schottky", "zener") or not 1 <= len(arms) <= 2:
            raise ValueError(f"{name}: darray needs kind d|schottky|zener and 1-2 arms")
        cn, cname = d["common"]
        role = lambda nm: (re.match(r"^([AK])\d*$", str(nm)) or [None, None])[1]  # noqa: E731
        cis = role(cname)
        if cis is None:
            raise ValueError(f"{name}: darray common pin name {cname!r} is not a diode role (K or A)")
        bad = [a for a in arms if role(a[1]) != ("A" if cis == "K" else "K")]
        if bad:
            raise ValueError(f"{name}: darray common pin {cname} ({cis}) needs arms of the opposite "
                             f"role; got {bad}")
        if "common_is" in d and d["common_is"] != cis:
            raise ValueError(f"{name}: common_is {d['common_is']!r} contradicts the common pin "
                             f"name {cname!r} (role {cis}); polarity comes from the pin roles")
        ys = [0.0] if len(arms) == 1 else [2.54, -2.54]
        pins.append(pin("passive", 7.62, 0, 180, 2.54, str(cname), cn))
        body.append(poly([(5.08, 0), (2.54, 0)]))
        if len(arms) == 2:
            body.append(poly([(2.54, 2.54), (2.54, -2.54)]))
        for (an, aname), y in zip(arms, ys):
            pins.append(pin("passive", -7.62, y, 0, 2.54, str(aname), an))
            body.append(poly([(-5.08, y), (-2.032, y)]))
            body.append(poly([(0.0, y), (2.54, y)]))
            # triangle between x -2.032 and 0; it points at the cathode
            xb, xt = (-2.032, 0.0) if cis == "K" else (0.0, -2.032)
            body.append(poly([(xb, y + 1.016), (xb, y - 1.016), (xt, y), (xb, y + 1.016)]))
            s = 1 if cis == "K" else -1  # hook direction follows the bar side
            if kind == "d":
                body.append(poly([(xt, y + 1.016), (xt, y - 1.016)]))
            elif kind == "schottky":
                body.append(poly([(xt - 0.508 * s, y + 0.762), (xt - 0.508 * s, y + 1.016), (xt, y + 1.016),
                                  (xt, y - 1.016), (xt + 0.508 * s, y - 1.016), (xt + 0.508 * s, y - 0.762)]))
            else:
                body.append(poly([(xt - 0.508 * s, y + 1.524), (xt, y + 1.016), (xt, y - 1.016),
                                  (xt + 0.508 * s, y - 1.524)]))
        for nn, nname in d.get("nc") or []:
            pins.append(pin("no_connect", 0, -5.08, 90, 2.54, str(nname), nn, hidden=True))
        top = max(ys) + 2.54
        bot = min(ys) - 2.54
        props = [prop("Reference", d.get("ref", "D"), 0, top + 1.27),
                 prop("Value", d.get("value", name), 0, bot - 1.27)]
    else:  # ic, stub, conn: rectangular body, pins left/right
        rows = d["pins"]
        left = [r for r in rows if (r[3] if len(r) > 3 else "L") == "L"]
        right = [r for r in rows if (r[3] if len(r) > 3 else "L") == "R"]
        nl = max(len(left), len(right), 1)
        lmax = max([len(str(r[1])) for r in left] + [1])
        rmax = max([len(str(r[1])) for r in right] + [1])
        w = max(10.16, ceil_to((lmax + rmax) * 1.27 * 0.75 + 5.08, 5.08))
        h = (nl + 1) * G
        y0 = ((nl - 1) * G) / 2.0
        y0 = round(y0 / 1.27) * 1.27
        plen = G
        for k, r in enumerate(left):
            ptype = r[2]
            pins.append(pin(ptype, -w / 2 - plen, y0 - k * G, 0, plen,
                            str(r[1]), r[0]))
        for k, r in enumerate(right):
            pins.append(pin(r[2], w / 2 + plen, y0 - k * G, 180, plen,
                            str(r[1]), r[0]))
        top = y0 + G
        bot = y0 - nl * G
        body.append(rect(-w / 2, top, w / 2, bot,
                         "none" if tpl == "stub" else "background"))
        if tpl == "stub":
            body.append(rect(-w / 2 + 0.635, top - 0.635, w / 2 - 0.635,
                             bot + 0.635, "none"))
        props = [prop("Reference", d.get("ref", "U"), 0, top + 1.27),
                 prop("Value", d.get("value", name), 0, bot - 1.27)]

    props.append(prop("Footprint", d.get("footprint", ""), hide=True))
    props.append(prop("Datasheet", flds.get("Datasheet", ""), hide=True))
    props.append(prop("Description", d.get("description", ""), hide=True))
    props.append(prop("Sym_Template", tpl, hide=True))
    if not is_power:
        for k in REQUIRED_FIELDS:
            if k == "Datasheet":
                continue
            props.append(prop(k, str(flds.get(k, "")), hide=True))
        for k, v in flds.items():
            if k not in REQUIRED_FIELDS:
                props.append(prop(k, str(v), hide=True))
    sym += props
    sym.append(["symbol", Q(f"{name}_0_1")] + body)
    sym.append(["symbol", Q(f"{name}_1_1")] + pins)
    sym.append(["embedded_fonts", "no"])
    return sym


def main(lib_dir):
    lib_dir = pathlib.Path(lib_dir)
    syms = []
    for f in sorted((lib_dir / "symbols").glob("*.yaml")):
        data = strictyaml.load(f.read_text())
        for d in data if isinstance(data, list) else [data]:
            syms.append(build_symbol(d))
    names = [s[1] for s in syms]
    dup = {n for n in names if names.count(n) > 1}
    if dup:
        sys.exit(f"duplicate symbol names: {sorted(dup)}")
    syms.sort(key=lambda s: s[1])
    lib = ["kicad_symbol_lib", ["version", "20251024"],
           ["generator", Q("thermostat_symgen")], ["generator_version", Q("10.0")]] + syms
    out = lib_dir / "thermostat.kicad_sym"
    out.write_text(dumps(lib) + "\n", newline="\n")
    print(f"wrote {out} ({len(syms)} symbols)")


if __name__ == "__main__":
    main(sys.argv[1])
