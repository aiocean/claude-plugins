"""Record an isolated nightly Cargo run or inspect existing build-analysis sessions."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cargo", default="cargo", help="Reviewed nightly Cargo executable")
    parser.add_argument("--configured", action="store_true",
                        help="Wrapper already provides nightly, analysis flags, frozen mode and isolated outputs")
    parser.add_argument("--json", type=Path, help="New JSON summary path for audit.py report")
    parser.add_argument("--id", help="Generate reports for this recorded session")
    parser.add_argument("command", nargs=argparse.REMAINDER, help="After -- specify build, test or check and its arguments")
    opts = parser.parse_args()
    if opts.json and (opts.json.exists() or not opts.json.parent.is_dir()):
        parser.error("Choose a new JSON file under an existing directory")
    command = opts.command
    if command[:1] == ["--"]:
        command = command[1:]
    if command and (opts.id or command[0] not in ("build", "test", "check")):
        parser.error("Choose --id or a build, check or test command")
    if any(arg.startswith(("--config", "--target-dir", "--build-dir")) for arg in command):
        parser.error("Keep analysis outputs isolated")
    prefix = [opts.cargo]
    if not opts.configured:
        version = subprocess.check_output(prefix + ["-V"], text=True)
        if "nightly" not in version:
            parser.error("Select installed nightly Cargo explicitly or use stable --timings and fingerprint logs")
        prefix += ["-Zbuild-analysis", "--config", "build.analysis.enabled=true",
                   "--config", 'build.target-dir="target/audit-nightly"', "--frozen"]

    def sessions():
        result = subprocess.run(prefix + ["report", "sessions"], capture_output=True, text=True)
        output = result.stdout + result.stderr
        if result.returncode and "no sessions found" not in output:
            sys.exit(output)
        ids = re.findall(r"^\s*-\s+([\w.-]+)\s*$", output, re.M)
        if result.returncode == 0 and not ids:
            sys.exit("Unrecognized session listing. Inspect cargo report sessions manually.")
        return ids, output

    before, listing = sessions()
    sid = opts.id
    if command:
        subprocess.run(prefix + command, check=True)
        after, listing = sessions()
        added = set(after) - set(before)
        if len(added) != 1:
            sys.exit(listing + "Could not attribute a unique session. Inspect the logs and pass --id.")
        sid = added.pop()
    print(listing, flush=True)
    summary = dict(kind="native", session=sid, listing=listing)
    if sid:
        for report in ("rebuilds", "timings"):
            result = subprocess.run(prefix + ["report", report, "--id", sid], text=True, capture_output=True)
            summary[report] = result.stdout + result.stderr
            print(summary[report], flush=True)
            result.check_returncode()
    if opts.json:
        with opts.json.open("x", encoding="utf-8") as stream:
            json.dump(summary, stream, indent=2)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.returncode)
    except OSError as exc:
        sys.exit(str(exc))
