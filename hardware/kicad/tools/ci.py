"""Gate 2b KiCad CI driver (plan §6.2).  Fail-closed.

    python3 ci.py [--root KI] --out OUT [--no-fixtures] [--policy product|demo]

--policy product (the default, and the only policy allowed on the real
tree) requires exactly the product projects main and plate with their
boards and their canonical identity (dir, root schematic and, for main,
the reviewed ports manifest main/ports.yaml) in every state; a gated
project with ports must produce boundary.json.  --policy demo (CI
fixtures on the demo tree only) accepts any project set.  Under every
policy, project paths must be plain relative paths inside the tree, file
keys bare names, no symlinks, and no two projects may resolve to one
directory or root schematic.

KI (default: the directory above tools/) holds projects.yaml, which states
for the library and every project whether it is generated from YAML or
frozen (hand-maintained in the KiCad GUI).  Steps run even after a
gate failure so the artifact set is complete, except that an invalid
registry or project identity stops the run at step 1 (no gate executes
against an aliased or redirected project):

  1. state     projects.yaml schema and the files each state requires
               (PROJECT_STATE)
  2. regen     generated library/projects must equal a fresh generator run
               into a temp dir, as an exact file set (REGEN_DIFF,
               REGEN_MISSING, REGEN_EXTRA).  Frozen items are not
               regenerated and are never written to.
  3. lib_check library integrity (absent library: deferred, recorded)
  4. gates-*   ERC gate, boundary check, PDF/netlist/BOM per project that
               is not a skeleton (frozen projects are gated the same way)
  5. bom       reference BOM; --eligible only when library and every
               project are frozen AND every preceding step (state, regen,
               lib_check, gates-*) passed; failed steps are passed as
               --prereq-failed so the summary says why
  6. fixtures  gate fixtures and CI fixtures (skipped with --no-fixtures)
  7. outputs   every mandatory output exists and is non-empty
               (OUTPUT_MISSING); deferred outputs are listed, not silent

Writes OUT/steps.tsv (step, status), OUT/ci-findings.json (codes from all
step logs) and exits 1 on any failed step.  manifest.py runs after this.
"""
from __future__ import annotations

import argparse
import filecmp
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

import yaml

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import schgen  # noqa: E402
import fpgen  # noqa: E402

CODE_RE = re.compile(r"^(\[\w+\] )?([A-Z][A-Z0-9_]+): ")
STATES_LIB = ("absent", "generated", "frozen")
STATES_PRJ = ("skeleton", "generated", "frozen")
PRJ_KEYS = {"dir", "root", "status", "design", "ports", "waivers", "board"}
HANDOFF = "FROZEN.md"
# hand-kept files a generated project dir may hold besides generator output
PRJ_INPUTS = {"design.yaml", "ports.yaml", "waivers.yaml", "README.md", HANDOFF}
GEN_SUFFIX = (".kicad_sch", ".kicad_pro", ".kicad_sym")
GEN_NAMES = ("sym-lib-table", "fp-lib-table")
# product policy: project id -> fixed board and whether a ports manifest
# (the contract boundary gate) is mandatory in every state
# and the canonical identity (directory, root schematic, reviewed manifest):
# two ids may never alias one project, and main's boundary manifest is its own
PRODUCT = {
    "main": {"board": "main", "dir": "main", "root": "thermostat-main.kicad_sch", "ports": "ports.yaml"},
    "plate": {"board": "plate", "dir": "plate", "root": "thermostat-plate.kicad_sch", "ports": None},
}
FILE_KEYS = ("root", "design", "ports", "waivers")
DEFERRED = {
    "pin_tables": "connector/pin tables: generated from the drawn connector sheets (phase 1 end)",
    "test_points": "test-point list: after the stable sheets carry their TPs (phase 1 end)",
    "pcb": "PCB outline/placement, DRC, Gerbers, drills, placement: phase 2 (plan §9)",
}


class Run:
    def __init__(self, out: pathlib.Path):
        self.out = out
        self.rows = []
        self.findings = []
        self.fail = False

    def record(self, step, status, lines):
        self.rows.append((step, status))
        for ln in lines:
            m = CODE_RE.match(ln)
            if m:
                self.findings.append({"step": step, "code": m.group(2), "msg": ln})
        if status not in ("0", "ok") and not status.startswith(("SKIP", "DEFER")):
            self.fail = True
            print(f"STEP FAILED: {step} ({status})")

    def py(self, step, args):
        print(f"::group::{step}")
        r = subprocess.run([sys.executable] + [str(a) for a in args], capture_output=True, text=True)
        txt = r.stdout + r.stderr
        (self.out / f"{step}.log").write_text(txt)
        print(txt.rstrip())
        print("::endgroup::")
        lines = txt.splitlines()
        if r.returncode and not any(CODE_RE.match(x) for x in lines):
            # a crash or an uncoded failure is still a coded finding (fail closed)
            lines.append(f"STEP_CRASH: {step} exited {r.returncode} without a finding code: "
                         + (txt.strip().splitlines() or [""])[-1][:200])
        self.record(step, str(r.returncode), lines)
        return r.returncode

    def inline(self, step, lines):
        (self.out / f"{step}.log").write_text("\n".join(lines) + "\n")
        print(f"::group::{step}")
        print("\n".join(lines) or f"{step}: ok")
        print("::endgroup::")
        self.record(step, "1" if any(CODE_RE.match(x) for x in lines) else "0", lines)


def load_state(ki: pathlib.Path, policy="product"):
    """projects.yaml -> (library dict, projects dict, problems)."""
    bad = []
    p = ki / "projects.yaml"
    try:
        st = yaml.safe_load(p.read_text())
    except (OSError, yaml.YAMLError) as e:
        return None, {}, [f"PROJECT_STATE: {p.name} unreadable: {e}"]
    if not isinstance(st, dict) or st.get("schema") != 1 or set(st) - {"schema", "library", "projects"}:
        return None, {}, ["PROJECT_STATE: projects.yaml needs schema: 1, library, projects only"]
    lib = st.get("library") or {}
    prjs = st.get("projects") or {}
    if set(lib) != {"dir", "status"} or lib.get("status") not in STATES_LIB:
        bad.append(f"PROJECT_STATE: library needs dir and status in {STATES_LIB}")
    if not isinstance(prjs, dict):
        return lib, {}, bad + ["PROJECT_STATE: projects must be a map"]
    for name, pr in prjs.items():
        if not isinstance(pr, dict) or not {"dir", "root", "status"} <= set(pr) or set(pr) - PRJ_KEYS:
            bad.append(f"PROJECT_STATE: {name}: keys must be dir, root, status [+ design, ports, waivers, board]")
            continue
        if pr["status"] not in STATES_PRJ:
            bad.append(f"PROJECT_STATE: {name}: status {pr['status']!r} not in {STATES_PRJ}")
        if "ports" in pr and (not isinstance(pr["ports"], str) or not pr["ports"].strip()):
            bad.append(f"PROJECT_STATE: {name}: ports must name a manifest file (got {pr['ports']!r})")
    if policy == "product":
        if set(prjs) != set(PRODUCT):
            bad.append(f"PROJECT_STATE: product projects must be exactly {sorted(PRODUCT)}, "
                       f"got {sorted(prjs)}")
        for name, rule in PRODUCT.items():
            pr = prjs.get(name)
            if not isinstance(pr, dict):
                continue
            if pr.get("board") != rule["board"]:
                bad.append(f"PROJECT_STATE: {name}: board must be {rule['board']!r}, got {pr.get('board')!r}")
            if rule["ports"] and not (isinstance(pr.get("ports"), str) and pr["ports"].strip()):
                bad.append(f"PROJECT_STATE: {name}: the contract boundary manifest (ports) is mandatory")
            for k in ("dir", "root", "ports"):
                if pr.get(k) != rule[k]:
                    bad.append(f"PROJECT_STATE: {name}: {k} must be {rule[k]!r} (canonical product identity), "
                               f"got {pr.get(k)!r}")
    return lib, prjs, bad


def identity(ki: pathlib.Path, prjs):
    """Path identity, checked before any gate runs: every project directory
    is a plain relative path inside the tree (no absolute path, no ..,
    no symlink), file keys are bare file names, and no two projects share a
    directory or a root schematic after resolution.  The ports manifest is
    a regular file inside its own project directory."""
    bad, seen_dir, seen_root = [], {}, {}
    kr = ki.resolve()
    for name, pr in prjs.items():
        if not isinstance(pr, dict):
            continue
        dv = str(pr.get("dir", ""))
        pp = pathlib.PurePosixPath(dv)
        if not dv or pp.is_absolute() or "\\" in dv or ".." in pp.parts or dv in (".", "./"):
            bad.append(f"PROJECT_STATE: {name}: dir {dv!r} must be a plain relative path inside the tree")
            continue
        for k in FILE_KEYS:
            v = pr.get(k)
            if v is not None and (not isinstance(v, str) or "/" in v or "\\" in v or v in (".", "..")):
                bad.append(f"PROJECT_STATE: {name}: {k} {v!r} must be a bare file name in the project dir")
        d = ki / dv
        rd = d.resolve()
        p, link = d, False
        while p != ki and p != p.parent:
            link = link or p.is_symlink()
            p = p.parent
        if link:
            bad.append(f"PROJECT_STATE: {name}: dir {dv!r} is or passes through a symlink")
        if rd != kr and kr not in rd.parents:
            bad.append(f"PROJECT_STATE: {name}: dir {dv!r} escapes the KiCad tree")
        if rd in seen_dir:
            bad.append(f"PROJECT_STATE: {name}: dir aliases project {seen_dir[rd]} ({dv!r})")
        seen_dir.setdefault(rd, name)
        root = (rd / str(pr.get("root", ""))).resolve()
        if root in seen_root:
            bad.append(f"PROJECT_STATE: {name}: root schematic aliases project {seen_root[root]}")
        seen_root.setdefault(root, name)
        for k in FILE_KEYS:
            v = pr.get(k)
            if isinstance(v, str) and (d / v).is_symlink():
                bad.append(f"PROJECT_STATE: {name}: {k} {v!r} is a symlink (redirected identity)")
    return bad


def check_state(ki, lib, prjs):
    bad = []
    if lib:
        ld = ki / lib.get("dir", "lib")
        sym = ld / "thermostat.kicad_sym"
        ymls = sorted((ld / "symbols").glob("*.yaml")) if (ld / "symbols").is_dir() else []
        s = lib.get("status")
        if s == "absent" and (sym.exists() or ymls):
            bad.append("PROJECT_STATE: library status absent but library files exist")
        if s == "generated" and not ymls:
            bad.append("PROJECT_STATE: library generated but no symbols/*.yaml source")
        if s == "frozen":
            if not (ld / HANDOFF).exists():
                bad.append(f"PROJECT_STATE: library frozen without {HANDOFF} handoff note")
            if ymls:
                bad.append("PROJECT_STATE: library frozen but symbols/*.yaml remain (delete at freeze)")
            if not sym.exists():
                bad.append("PROJECT_STATE: library frozen but thermostat.kicad_sym missing")
    known = set()
    for name, pr in prjs.items():
        if not isinstance(pr, dict) or pr.get("status") not in STATES_PRJ:
            continue
        d = ki / pr["dir"]
        known.add(d.resolve())
        root = d / pr["root"]
        s = pr["status"]
        design = d / pr.get("design", "design.yaml")
        if s == "skeleton":
            if list(d.glob("*.kicad_sch")):
                bad.append(f"PROJECT_STATE: {name}: skeleton but schematics exist")
            continue
        if not (d / pr.get("waivers", "waivers.yaml")).exists():
            bad.append(f"PROJECT_STATE: {name}: waivers file missing")
        if pr.get("ports") and not (d / pr["ports"]).exists():
            bad.append(f"PROJECT_STATE: {name}: ports manifest {pr['ports']} missing")
        if s == "generated":
            if not design.exists():
                bad.append(f"PROJECT_STATE: {name}: status generated but {design.name} missing")
            elif (d / HANDOFF).exists():
                bad.append(f"PROJECT_STATE: {name}: {HANDOFF} present but status generated")
        if s == "frozen":
            if not (d / HANDOFF).exists():
                bad.append(f"PROJECT_STATE: {name}: frozen without {HANDOFF} handoff note")
            if design.exists():
                bad.append(f"PROJECT_STATE: {name}: frozen but {design.name} remains (delete at freeze)")
            if not root.exists():
                bad.append(f"PROJECT_STATE: {name}: frozen but {pr['root']} missing")
    # a schematic outside every declared project is unmanaged
    for sch in sorted(ki.rglob("*.kicad_sch")):
        rel = sch.relative_to(ki)
        if rel.parts[0] in ("tools", "out") or any(p.endswith("-backups") for p in rel.parts):
            continue
        if sch.parent.resolve() not in known:
            bad.append(f"PROJECT_STATE: {rel} is not in any projects.yaml entry")
    return bad


def regen(ki, lib, prjs, keep=None):
    """keep: if given, every project's fresh generator output is copied to
    keep/<dir>/ with its hand-kept inputs, so the artifact carries the
    generated files for review and commit.  The copy is evidence only; the
    check below still compares the committed tree."""
    bad = []
    with tempfile.TemporaryDirectory(prefix="elec-sch-regen-") as td:
        td = pathlib.Path(td)
        if lib and lib.get("status") == "generated":
            ld = ki / lib["dir"]
            shutil.copytree(ld / "symbols", td / "lib" / "symbols")
            r = subprocess.run([sys.executable, str(HERE / "symgen.py"), str(td / "lib")],
                               capture_output=True, text=True)
            if r.returncode:
                bad.append(f"REGEN_DIFF: symgen failed: {r.stdout}{r.stderr}".strip())
            elif not (ld / "thermostat.kicad_sym").exists():
                bad.append(f"REGEN_MISSING: {lib['dir']}/thermostat.kicad_sym")
            elif not filecmp.cmp(td / "lib" / "thermostat.kicad_sym", ld / "thermostat.kicad_sym", False):
                bad.append(f"REGEN_DIFF: {lib['dir']}/thermostat.kicad_sym differs from symgen output")
            # generated footprints (fpgen, from provenance land_pattern records);
            # a missing provenance.yaml is lib_check's PROVENANCE finding
            try:
                names = fpgen.build(ld, td / "fp") if (ld / "provenance.yaml").exists() else []
            except Exception as e:  # noqa: BLE001 - any generator failure fails the step
                bad.append(f"REGEN_DIFF: fpgen failed: {type(e).__name__}: {e}")
                names = []
            for n in names:
                have = ld / "thermostat.pretty" / f"{n}.kicad_mod"
                if not have.exists():
                    bad.append(f"REGEN_MISSING: {lib['dir']}/thermostat.pretty/{n}.kicad_mod")
                elif not filecmp.cmp(td / "fp" / f"{n}.kicad_mod", have, False):
                    bad.append(f"REGEN_DIFF: {lib['dir']}/thermostat.pretty/{n}.kicad_mod differs from fpgen output")
        for name, pr in prjs.items():
            if not isinstance(pr, dict) or pr.get("status") != "generated":
                continue
            d = ki / pr["dir"]
            design = d / pr.get("design", "design.yaml")
            if not design.exists():
                continue  # PROJECT_STATE already reported
            gen = td / f"gen-{name}"
            # generator output carries no absolute paths (libs via
            # ${KIPRJMOD}), so a temp-dir run is byte-comparable
            try:
                written = set(schgen.build(design, gen))
            except Exception as e:  # GenError or a crash: both fail the step
                bad.append(f"REGEN_DIFF: {name}: generator failed: {e}")
                continue
            expect = set(schgen.generated_files(design))
            if keep is not None:
                kd = keep / pr["dir"]
                shutil.copytree(gen, kd, dirs_exist_ok=True)
                for f in (pr.get("design", "design.yaml"), pr.get("ports"), pr.get("waivers", "waivers.yaml")):
                    if f and (d / f).is_file():
                        shutil.copy2(d / f, kd / f)
            if written != expect:
                bad.append(f"REGEN_DIFF: {name}: generator wrote {sorted(written)} != declared {sorted(expect)}")
            if pr["root"] not in expect:
                bad.append(f"PROJECT_STATE: {name}: root {pr['root']} is not a generated file")
            present = {p.name for p in d.iterdir() if p.is_file() and
                       (p.suffix in GEN_SUFFIX or p.name in GEN_NAMES)}
            for f in sorted(expect - present):
                bad.append(f"REGEN_MISSING: {name}/{f}")
            for f in sorted(present - expect):
                bad.append(f"REGEN_EXTRA: {name}/{f} is not generator output (stale or hand-added)")
            for f in sorted(expect & present):
                if not filecmp.cmp(gen / f, d / f, False):
                    bad.append(f"REGEN_DIFF: {name}/{f} differs from schgen output")
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(HERE.parent))
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-fixtures", action="store_true")
    ap.add_argument("--hold-baseline", default="git",
                    help="lib_check hold baseline: 'git' (merge base) or a JSON file (CI fixtures)")
    ap.add_argument("--hold-comments", help="recorded API responses for cleared holds (CI fixtures)")
    ap.add_argument("--policy", choices=("product", "demo"), default="product")
    a = ap.parse_args()
    ki = pathlib.Path(a.root).resolve()
    out = pathlib.Path(a.out).resolve()
    if out.exists():
        shutil.rmtree(out)  # never let a previous run's outputs count
    out.mkdir(parents=True)
    run = Run(out)
    ver = subprocess.run(["kicad-cli", "--version"], capture_output=True, text=True).stdout.strip()
    (out / "kicad-version.txt").write_text(ver + "\n")

    lib, prjs, bad = load_state(ki, a.policy)
    if a.policy != "product" and ki == HERE.parent.resolve():
        bad.append("PROJECT_STATE: the product tree must run with --policy product")
    bad += identity(ki, prjs)
    blocked = bool(bad)
    if not bad:
        bad = check_state(ki, lib, prjs)
    run.inline("state", bad)
    if blocked:
        # an invalid registry or project identity never reaches a gate: the
        # state step already fails the run; nothing below executes
        run.record("regen", "SKIP: blocked by state (registry/identity invalid)", [])
        run.record("gates", "SKIP: blocked by state (registry/identity invalid)", [])
        prjs, lib = {}, None
    else:
        run.inline("regen", regen(ki, lib, prjs, out / "regen") if lib is not None else
                   ["PROJECT_STATE: regen not run (projects.yaml invalid)"])

    mandatory = ["steps.tsv", "kicad-version.txt", "ci-findings.json"]
    lib_dir = ki / (lib or {}).get("dir", "lib")
    if lib and lib.get("status") != "absent":
        # land-pattern records are required for product parts; the demo
        # fixture library (not real parts) is exempt
        run.py("lib_check", [HERE / "lib_check.py", lib_dir, "--require-fields"]
               + (["--require-land-pattern", "--hold-baseline", a.hold_baseline] if a.policy == "product" else [])
               + (["--hold-comments", a.hold_comments] if a.policy == "product" and a.hold_comments else [])
               + (["--frozen"] if lib.get("status") == "frozen" else []) + [
                             "--projects"]
               + [ki / pr["dir"] for pr in prjs.values()
                  if isinstance(pr, dict) and pr.get("status") in ("generated", "frozen")]
               + ["--json", out / "lib_check.json"])
        mandatory.append("lib_check.json")
        if a.policy == "product":
            # catalog: LCSC maker match, JLC class vs the dated snapshot, no drift
            run.py("lib_catalog", [HERE / "lib_catalog.py", lib_dir, "--check"])
        # KiCad must load every footprint; the SVGs are the reviewer's
        # land-pattern renders (artifact lib-svg/)
        if (lib_dir / "thermostat.pretty").exists():
            (out / "lib-svg").mkdir()
            r = subprocess.run(["kicad-cli", "fp", "export", "svg", "--output", str(out / "lib-svg"),
                                str(lib_dir / "thermostat.pretty")], capture_output=True, text=True)
            n_fp = len(list((lib_dir / "thermostat.pretty").glob("*.kicad_mod")))
            n_svg = len(list((out / "lib-svg").glob("*.svg")))
            lines = [] if r.returncode == 0 and n_svg == n_fp else [
                f"LIB_RENDER: kicad-cli rc {r.returncode}, {n_svg} svg for {n_fp} footprints: "
                + (r.stderr or r.stdout)[-400:]]
            run.inline("lib_render", lines)
            if a.policy == "product":
                # what a fab receives: each footprint plotted to Gerber by the
                # pinned kicad-cli and compared with its land_pattern record
                run.py("lp_plot", [HERE / "lp_plot.py", lib_dir, "--out", out / "lp-plot",
                                   "--json", out / "lp_plot.json"])
                mandatory += ["lp_plot.json", "lp-plot/lp_plot.json"]
    elif not blocked:
        run.record("lib_check", "DEFER: library status absent (milestone 2)", [])

    raws = []
    for name, pr in prjs.items():
        if not isinstance(pr, dict) or pr.get("status") not in ("generated", "frozen"):
            run.record(f"gates-{name}", "DEFER: skeleton (no schematic yet)", [])
            continue
        d = ki / pr["dir"]
        args = [HERE / "gates.py", d / pr["root"], "--waivers", d / pr.get("waivers", "waivers.yaml"),
                "--out", out / name, "--exports"]
        if "ports" in pr:
            args += ["--ports", d / str(pr["ports"])]
            mandatory.append(f"{name}/boundary.json")
        run.py(f"gates-{name}", args)
        stem = pathlib.Path(pr["root"]).stem
        raws.append(f"{out / name / (stem + '-bom-raw.csv')}={pr.get('board', name)}")
        mandatory += [f"{name}/{stem}.pdf", f"{name}/{stem}.net", f"{name}/{stem}-bom-raw.csv",
                      f"{name}/erc.json", f"{name}/findings.json"]

    # preview (informational, never a gate result): when the committed tree
    # drifts from the generator, the same gates run on the fresh output in
    # regen/ so one CI run shows the ERC, boundary, PDF and BOM of the
    # design under review.  The regen step has already failed this run.
    regen_bad = any(s == "regen" and st not in ("0", "ok") for s, st in run.rows)
    if regen_bad and (out / "regen").is_dir():
        link = out / "regen" / (lib or {}).get("dir", "lib")
        if not link.exists():
            link.symlink_to(lib_dir, target_is_directory=True)
        praws = []
        for name, pr in prjs.items():
            pd = out / "regen" / str(pr.get("dir", "")) if isinstance(pr, dict) else None
            if pd is None or pr.get("status") != "generated" or not (pd / pr["root"]).is_file():
                continue
            args = [sys.executable, HERE / "gates.py", pd / pr["root"], "--waivers",
                    pd / pr.get("waivers", "waivers.yaml"), "--out", out / "preview" / name, "--exports"]
            if "ports" in pr:
                args += ["--ports", pd / str(pr["ports"])]
            r = subprocess.run([str(a) for a in args], capture_output=True, text=True)
            (out / f"preview-{name}.log").write_text(r.stdout + r.stderr)
            print(f"::group::preview-{name}\n{r.stdout}{r.stderr}::endgroup::")
            run.record(f"preview-{name}", f"SKIP: preview of uncommitted generator output, rc={r.returncode} "
                       "(informational; regen already fails this run)", [])
            praws.append(f"{out / 'preview' / name / (pathlib.Path(pr['root']).stem + '-bom-raw.csv')}"
                         f"={pr.get('board', name)}")
        if praws:
            stub = ki.parent / "bom" / "bom-g2b-stub.csv"
            args = [sys.executable, HERE / "bom_build.py", "--raw"] + praws + [
                "--out", out / "preview" / "bom", "--prereq-failed", "regen"]
            if stub.exists():
                args += ["--stub", stub]
            r = subprocess.run([str(a) for a in args], capture_output=True, text=True)
            (out / "preview-bom.log").write_text(r.stdout + r.stderr)
            run.record("preview-bom", f"SKIP: preview BOM, rc={r.returncode} (informational)", [])
        link.unlink()

    if raws:
        stub = ki.parent / "bom" / "bom-g2b-stub.csv"
        # candidacy is never computed after a failed prerequisite gate
        failed = [s for s, st in run.rows if s in ("state", "regen", "lib_check", "lib_catalog", "lib_render", "lp_plot")
                  or s.startswith("gates-")
                  if st not in ("0", "ok") and not st.startswith(("SKIP", "DEFER"))]
        frozen = (lib or {}).get("status") == "frozen" and all(
            isinstance(pr, dict) and pr.get("status") == "frozen" for pr in prjs.values())
        args = [HERE / "bom_build.py", "--raw"] + raws + ["--out", out / "bom"]
        if stub.exists():
            args += ["--stub", stub]
        if failed:
            args += ["--prereq-failed"] + failed
        elif frozen:
            args.append("--eligible")
        run.py("bom", args)
        mandatory += ["bom/bom-g2b-refs.csv", "bom/bom-g2b-summary.json"]
    elif not blocked:
        run.record("bom", "DEFER: no gated project yet", [])

    if a.no_fixtures:
        run.record("fixtures", "SKIP: --no-fixtures (CI-fixture child run)", [])
    else:
        run.py("fixtures", [HERE / "tests" / "run_fixtures.py", "--out", out / "fixtures"])
        run.py("ci_fixtures", [HERE / "tests" / "run_ci_fixtures.py", "--out", out / "ci_fixtures"])
        mandatory += ["fixtures/fixtures.json", "fixtures/fixtures.md", "ci_fixtures/ci_fixtures.json",
                      "ci_fixtures/ci_fixtures.md", "ci_fixtures/demo/demo/demo.pdf"]

    for k, why in DEFERRED.items():
        run.record(f"defer-{k}", f"DEFER: {why}", [])

    # steps.tsv and ci-findings.json are written before the output check so
    # it can see them; the check's own row is appended afterwards
    def flush():
        (out / "steps.tsv").write_text("".join(f"{s}\t{st}\n" for s, st in run.rows))
        (out / "ci-findings.json").write_text(json.dumps(run.findings, indent=1) + "\n")
    flush()
    miss = [f"OUTPUT_MISSING: {m}" for m in mandatory
            if not (out / m).is_file() or (out / m).stat().st_size == 0]
    run.inline("outputs", miss)
    flush()
    print("---- steps ----")
    print((out / "steps.tsv").read_text())
    sys.exit(1 if run.fail else 0)


if __name__ == "__main__":
    main()
