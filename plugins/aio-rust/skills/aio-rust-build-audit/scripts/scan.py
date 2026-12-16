"""Inspect local Cargo evidence. Python 3.11+. No subprocess unless --graph is set."""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
from hashlib import sha256
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tomllib


class Table(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = []
        self.cell = None
        self.row = []

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.row = []
        elif tag in ("td", "th"):
            self.cell = []

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.cell is not None:
            self.row.append(" ".join(" ".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.row:
            self.rows.append(self.row)


def timing(path):
    table = Table()
    html = path.read_text(errors="replace")
    table.feed(html)
    summary = {"file": path.name}
    columns = []
    units = []
    for row in table.rows:
        label = row[0].lower().rstrip(":")
        if len(row) == 2 and label in ("targets", "profile", "fresh units", "dirty units",
                                        "total units", "total time", "rustc"):
            summary[label] = row[1]
        if "Unit" in row and "Total" in row:
            columns = row
        elif columns and len(row) == len(columns):
            item = dict(zip(columns, row))
            if re.match(r"^[0-9.]+s", item["Total"]):
                units.append({k: v for k, v in item.items() if k})
    if "total time" not in summary:
        summary["warning"] = "Unrecognized or incomplete report. Inspect manually."
    summary["longest"] = sorted(units, key=lambda x: float(x["Total"].split("s")[0]),
                                reverse=True)[:5]
    marker = re.search(r"const\s+UNIT_DATA\s*=\s*", html)
    if marker:
        try:
            data, _ = json.JSONDecoder().raw_decode(html, marker.end())
            summary["timeline_seconds"] = sorted([
                {"name": u["name"], "target": u.get("target"), "start": u["start"],
                 "end": round(u["start"] + u["duration"], 4)}
                for u in data], key=lambda u: u["start"])
        except (ValueError, KeyError, TypeError):
            summary["timeline_warning"] = "Unsupported UNIT_DATA format"
    return summary


def graph(cargo, packages, target, selection):
    trees = {}
    for package in packages:
        args = [cargo, "tree", "--frozen", "--color", "never", "-p", package,
                *selection, "--prefix", "none", "--format", "{p}|{f}"]
        if target:
            args.extend(["--target", target])
        result = subprocess.run(args, capture_output=True, text=True, timeout=90)
        if result.returncode:
            return {"failed": args, "exit": result.returncode,
                    "hint": "Run this command locally for details. Check lock, toolchain and cached sources."}
        variants = defaultdict(set)
        for line in result.stdout.splitlines():
            if not line.strip():
                continue
            name, sep, features = line.removesuffix(" (*)").partition("|")
            if not sep:
                return {"error": "Unexpected tree format"}
            variants[name].add(tuple(sorted(filter(None, features.split(",")))))
        trees[package] = {k: list(map(list, sorted(v))) for k, v in variants.items()}
    out = {"package_counts": {k: len(v) for k, v in trees.items()}, "features": trees}
    if len(packages) == 2:
        a, b = trees.values()
        common = a.keys() & b.keys()
        diff = sorted(k for k in common if a[k] != b[k])
        out.update(shared=len(common), different_count=len(diff), different=diff)
    return out


def inputs():
    return {name: sha256(Path(name).read_bytes()).hexdigest()
            for name in ("Cargo.toml", "Cargo.lock") if Path(name).is_file()}


def compare(old, new, contrast=False):
    fields = ["root", "inputs_sha256", "manifest_profiles", "default_members", "executables", "env_names",
              "config_candidates", "toolchain_files", "graph_request", "timings_dir_checked"]
    delta = {"changed_fields": [k for k in fields if old.get(k) != new.get(k)]}
    previous = {r["file"] for r in old.get("reports", [])}
    delta["reports_only_in_current_window"] = [
        r["file"] for r in new["reports"] if r["file"] not in previous]
    before = old.get("graph", {}).get("features")
    after = new.get("graph", {}).get("features")
    previous_request, current_request = old.get("graph_request"), new.get("graph_request")
    same = previous_request == current_request
    if before and after and before.keys() == after.keys() and (
            same or (contrast and previous_request[:2] == current_request[:2])):
        if not same:
            delta["selection_contrast"] = {"before": previous_request, "after": current_request}
            delta["note"] = "Selection changed. These graph differences do not measure rebuilds or regressions."
        delta["packages"] = {}
        for package, a in before.items():
            b = after[package]
            delta["packages"][package] = {
                "added_labels": sorted(b.keys() - a.keys()),
                "removed_labels": sorted(a.keys() - b.keys()),
                "changed_features": sorted(k for k in a.keys() & b.keys() if a[k] != b[k])}
    else:
        delta["graph_comparison"] = "Skipped. Need two successful graphs with identical requests."
    return delta


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", default=".", help="Workspace root")
    parser.add_argument("--timings", type=Path, help="Report directory relative to root or absolute")
    parser.add_argument("--limit", type=int, default=4)
    parser.add_argument("--graph", nargs="+", metavar="PACKAGE", help="One or two package specs")
    parser.add_argument("--cargo", default="cargo", help="Executable or reviewed wrapper path")
    parser.add_argument("--target")
    parser.add_argument("--include-dev", action="store_true", help="Include development edges for test analysis")
    parser.add_argument("--no-default-features", action="store_true")
    features = parser.add_mutually_exclusive_group()
    features.add_argument("--all-features", action="store_true")
    features.add_argument("--features", help="Comma-separated feature names for the selected package")
    parser.add_argument("--baseline", type=Path, help="Previous scan JSON relative to caller")
    parser.add_argument("--contrast", action="store_true", help="Compare differing tree selections for the same packages")
    options = parser.parse_args()
    if options.contrast and not (options.graph and options.baseline):
        parser.error("--contrast requires --graph and --baseline")
    baseline = None
    if options.baseline:
        try:
            baseline = json.loads(options.baseline.read_text(encoding="utf-8"))
        except (ValueError, OSError) as error:
            parser.error(str(error))
        if not isinstance(baseline, dict) or baseline.get("schema") != 1:
            parser.error("Expected a version 1 scan JSON file")
    if options.graph and (len(options.graph) > 2 or len(set(options.graph)) != len(options.graph)):
        parser.error("Choose one or two distinct packages")
    selection = ["-e", "normal,build,dev" if options.include_dev else "normal,build"]
    if options.no_default_features:
        selection.append("--no-default-features")
    if options.all_features:
        selection.append("--all-features")
    if options.features:
        selection.extend(["--features", options.features])
    if not options.graph and (options.target or selection != ["-e", "normal,build"]):
        parser.error("Target, feature and edge options require --graph")
    if options.features and len(options.graph) > 1:
        parser.error("Use --features with one package per scan to avoid ambiguous selection")
    os.chdir(options.root)
    root = Path.cwd()
    if not Path("Cargo.toml").is_file():
        parser.error("Pass the directory containing the workspace Cargo.toml")
    home = Path(os.environ.get("CARGO_HOME", Path.home() / ".cargo"))
    configs = [p / ".cargo" / f for p in (root, *root.parents) for f in ("config", "config.toml")]
    configs.extend([home / "config", home / "config.toml"])
    pins = [p / f for p in (root, *root.parents) for f in ("rust-toolchain", "rust-toolchain.toml")]
    out = {"schema": 1, "scanned_utc": datetime.now(timezone.utc).isoformat(),
           "inputs_sha256": inputs(), "root": str(root), "lock": Path("Cargo.lock").is_file(),
           "executables": {k: shutil.which(k) for k in ("cargo", "rustc", "rustup", options.cargo)},
           "config_candidates": [str(p) for p in dict.fromkeys(configs) if p.is_file()],
           "toolchain_files": [str(p) for p in pins if p.is_file()],
           "env_names": sorted(k for k in os.environ if k.startswith(
               ("CARGO_PROFILE_", "CARGO_BUILD_", "CARGO_TARGET_", "RUSTC", "RUSTFLAGS",
                "CARGO_ENCODED_RUSTFLAGS", "RUSTUP_TOOLCHAIN", "RUSTDOCFLAGS", "SCCACHE_")))}
    try:
        manifest = tomllib.loads(Path("Cargo.toml").read_text(encoding="utf-8"))
        out.update(package=manifest.get("package", {}).get("name"),
                   workspace=manifest.get("workspace", {}).get("members", []),
                   default_members=manifest.get("workspace", {}).get("default-members"),
                   resolver=manifest.get("workspace", {}).get("resolver"),
                   manifest_profiles=manifest.get("profile", {}),
                   patch_packages=[sorted(v) for v in manifest.get("patch", {}).values()])
    except tomllib.TOMLDecodeError as error:
        out["manifest_error"] = str(error)
    directory = options.timings or Path(os.environ.get("CARGO_TARGET_DIR") or
                                       os.environ.get("CARGO_BUILD_TARGET_DIR") or "target") / "cargo-timings"
    files = sorted(directory.glob("cargo-timing-*.html"), reverse=True)
    latest = directory / "cargo-timing.html"
    if not files and latest.is_file():
        files = [latest]
    out["timings_dir_checked"] = str(directory)
    out["reports"] = [timing(p) for p in files[:max(0, options.limit)]]
    if options.graph:
        try:
            out["graph_request"] = [options.cargo, options.graph, options.target]
            if selection != ["-e", "normal,build"]:
                out["graph_request"].append(selection)
            out["graph"] = graph(options.cargo, options.graph, options.target, selection)
        except (OSError, subprocess.TimeoutExpired) as error:
            out["graph"] = {"error": str(error)}
    if inputs() != out["inputs_sha256"]:
        out["warning"] = "Workspace manifest or lock changed during scan. Repeat on stable inputs."
    if baseline:
        out["comparison"] = compare(baseline, out, options.contrast)
    print(json.dumps(out, indent=2, ensure_ascii=False))
    if options.graph and "features" not in out["graph"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
