"""Summarize one Cargo --message-format=json invocation without executing Cargo."""
import argparse
import json
from pathlib import Path


def summarize(lines):
    fresh = 0
    compiled = []
    scripts = 0
    finished = []
    skipped = 0
    for line in lines:
        try:
            event = json.loads(line)
        except ValueError:
            event = None
        if not isinstance(event, dict) or "reason" not in event:
            skipped += 1
            continue
        reason = event["reason"]
        if reason == "compiler-artifact":
            if event.get("fresh") is True:
                fresh += 1
            elif event.get("fresh") is False:
                target = event.get("target", {})
                compiled.append(dict(package=event.get("package_id"), target=target.get("name"),
                                     kind=target.get("kind"), features=event.get("features")))
            else:
                skipped += 1
        elif reason == "build-script-executed":
            scripts += 1
        elif reason == "build-finished":
            finished.append(event.get("success"))
    return dict(single_success=finished == [True], build_finished=finished,
                skipped_lines=skipped, fresh_artifacts=fresh, nonfresh_artifacts=len(compiled),
                build_script_messages=scripts, nonfresh=compiled)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    args = parser.parse_args()
    with args.log.open(encoding="utf-8", errors="replace") as stream:
        summary = summarize(stream)
    print(json.dumps(summary, indent=2))
    if not summary["single_success"]:
        raise SystemExit(1)
