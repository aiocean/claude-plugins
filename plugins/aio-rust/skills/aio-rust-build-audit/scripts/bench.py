"""Cargo experiments for trusted workspaces. Each invocation owns a new output folder."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import re
import shutil
import subprocess
import time
import tomllib

from events import summarize


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def inventory(root, cargo):
    def probe(*args):
        try:
            p = subprocess.run(args, cwd=root, capture_output=True, text=True, timeout=20)
            return p.stdout.strip() if not p.returncode else None
        except (OSError, subprocess.TimeoutExpired):
            return None
    return dict(root=str(root), manifest=digest(root / 'Cargo.toml'), lock=digest(root / 'Cargo.lock'),
                cargo=probe(cargo, '-V'), shell_rustc=probe('rustc', '-Vv'),
                revision=probe('git', 'rev-parse', 'HEAD'),
                status=probe('git', 'status', '--porcelain', '--untracked-files=normal'))


def local(root, name):
    path = (root / name).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f'Path escapes workspace: {name}')
    return path


def copy_project(root, dest):
    def ignore(folder, names):
        omitted = {'.git', 'target', 'node_modules', '.venv', '__pycache__'}
        for name in names:
            if name in omitted:
                continue
            if (Path(folder) / name).is_symlink():
                raise ValueError('Use a self-contained workspace without symlinks for copied trials')
        return omitted
    shutil.copytree(root, dest, ignore=ignore)


def parser():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument('mode', choices=['ab', 'profiles', 'tests', 'worktrees'])
    p.add_argument('roots', nargs='+', type=Path)
    p.add_argument('-p', '--package', required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--cargo', default='cargo', help='Executable, or wrapper relative to each root')
    p.add_argument('--profile', help='Defaults to dev, or test for tests')
    p.add_argument('--runs', type=int, default=3)
    p.add_argument('-j', '--jobs', type=int, default=1)
    p.add_argument('--workers', type=int, default=2, help='Max simultaneous worktrees')
    p.add_argument('--edit', help='Relative .rs file for anonymous constant edit in private copies')
    p.add_argument('--tests-dir', default='tests', help='Relative to workspace root')
    p.add_argument('--suites', nargs='+', help='Top-level Cargo integration target names')
    p.add_argument('--level', type=int, choices=range(4), default=0)
    p.add_argument('--config', action='append', default=[], help='Candidate profile override for one-root A/B')
    p.add_argument('--features')
    p.add_argument('--no-default-features', action='store_true')
    return p


def validate(p, a):
    a.profile = a.profile or ('test' if a.mode == 'tests' else 'dev')
    a.roots = [x.resolve() for x in a.roots]
    a.out = a.out.resolve()
    count = len(a.roots)
    if len(set(a.roots)) != count or not {'profiles': count == 1, 'tests': count == 1,
            'ab': count in (1, 2), 'worktrees': count >= 2}[a.mode]:
        p.error('Check number of distinct workspace roots for this mode')
    if min(a.runs, a.jobs, a.workers) < 1:
        p.error('Runs, jobs and workers must be positive')
    for root in a.roots:
        if a.out.is_relative_to(root) or not (root / 'Cargo.toml').is_file():
            p.error('Pass Cargo roots and a new output directory outside all inputs')
    for value in (a.package, a.profile):
        if not re.fullmatch(r'[\w][\w-]*', value):
            p.error('Expected a simple package and profile name')
    if bool(a.config) != (a.mode == 'ab' and count == 1):
        p.error('Use --config only for a one-root ab trial, or provide two roots')
    for value in a.config:
        try:
            if set(tomllib.loads(value)) != {'profile'}:
                p.error('Only profile overrides are supported')
        except tomllib.TOMLDecodeError as exc:
            p.error(str(exc))
    if a.edit and (a.mode not in ('ab', 'profiles') or Path(a.edit).is_absolute()
                   or Path(a.edit).suffix != '.rs'):
        p.error('--edit requires a relative Rust source file in ab or profiles mode')
    if a.mode == 'tests':
        if Path(a.tests_dir).is_absolute() or not a.suites or len(set(a.suites)) < 2:
            p.error('Use a relative tests directory and at least two suites')
        if len(set(a.suites)) != len(a.suites) or any(
                not re.fullmatch('[a-zA-Z_][a-zA-Z_0-9]*', s) or s in ('main','audit_group')
                for s in a.suites):
            p.error('Use unique module identifiers excluding main and audit_group')
    elif a.suites or a.tests_dir != 'tests':
        p.error('Suite options require tests mode')
    a.out.mkdir(mode=0o700, parents=True, exist_ok=False)


def prepare(a):
    root = a.roots[0]
    arms = [('base', root, [])]
    if a.mode == 'profiles':
        key = f'profile.{a.profile}'
        arms += [(f'level{a.level}', root, [f'{key}.package.{a.package}.opt-level={a.level}']),
                 ('off', root, [f'{key}.lto="off"'])]
    elif a.mode == 'worktrees':
        arms = [(f'root{i}', r, []) for i, r in enumerate(a.roots)]
    elif a.mode == 'tests':
        arms = [('split', root, []), ('grouped', root, [])]
    else:
        arms.append(('candidate', a.roots[-1], a.config))
    result = []
    for name, root, configs in arms:
        if a.edit or a.mode == 'tests':
            if a.out.is_relative_to(root):
                raise ValueError('Recursive copy')
            dest = a.out / name / 'src'
            copy_project(root, dest)
            root = dest
        paths = []
        suites = []
        if a.edit:
            path = local(root, a.edit)
            if not path.is_file():
                raise ValueError(f'Edit source missing in copy: {path}')
            paths = [path]
        if a.mode == 'tests':
            folder = local(root, a.tests_dir)
            paths = [folder / (s + '.rs') for s in a.suites]
            if not all(p.is_file() for p in paths):
                raise ValueError('Missing top-level suite file')
            suites = a.suites
            if name == 'grouped':
                group = folder / 'audit_group'
                group.mkdir()
                paths = [p.rename(group / p.name) for p in paths]
                (group / 'main.rs').write_text(''.join(f'mod {s};\n' for s in suites))
                suites = ['audit_group']
        result.append((name, root, configs, suites, {p: p.read_bytes() for p in paths}))
    return result


def run(a, arm, index, phase):
    name, root, configs, suites, files = arm
    work = a.out / name
    work.mkdir(exist_ok=True)
    prefix = work / f'{phase}-{index}'
    for path, original in files.items():
        if suites:
            path.touch()
        else:
            path.write_bytes(original + f'\nconst _: usize = {index};\n'.encode())
    args = [a.cargo]
    for cfg in configs:
        args.extend(['--config', cfg])
    args += ['test' if suites else 'build', '--frozen', '-p', a.package, '--profile', a.profile,
             '-j', str(a.jobs), '--target-dir', str(work / 'target'), '--message-format=json', '--timings']
    if a.features:
        args += ['--features', a.features]
    if a.no_default_features:
        args.append('--no-default-features')
    if suites:
        args.append('--no-run')
        for suite in suites:
            args.extend(['--test', suite])
    events = prefix.with_suffix('.jsonl')
    with events.open('wb') as out, prefix.with_suffix('.log').open('wb') as err:
        start = time.perf_counter()
        proc = subprocess.run(args, stdout=out, stderr=err, cwd=root)
        elapsed = time.perf_counter() - start
    with events.open(errors='replace') as f:
        summary = summarize(f)
    record = dict(arm=name, phase=phase, index=index, command=args, seconds=elapsed,
                  exit=proc.returncode, events=str(events.relative_to(a.out)), **summary)
    if proc.returncode or not summary['single_success'] or summary['skipped_lines']:
        record['failure'] = 'Failed Cargo invocation or incomplete event stream'
        return record
    if suites:
        binaries = {}
        for line in events.read_text().splitlines():
            msg = json.loads(line)
            target = msg.get('target', {})
            if msg.get('executable') and 'test' in target.get('kind', []) and target['name'] in suites:
                binaries[target['name']] = Path(msg['executable'])
        if set(binaries) != set(suites):
            raise ValueError('Expected test executables missing')
        record['bytes'] = sum(path.stat().st_size for path in binaries.values())
        if index == 0:
            cases = []
            for suite, path in binaries.items():
                listing = subprocess.check_output([path, '--list'], cwd=root, text=True)
                for line in listing.splitlines():
                    if line.endswith(': test'):
                        case = line[:-6]
                        cases.append(case if name == 'grouped' else suite + '::' + case)
            record['cases'] = sorted(cases)
    return record


def experiment(a, result):
    arms = prepare(a)
    for i in range(a.runs + 1):
        order = arms if i % 2 == 0 else arms[::-1]
        phases = ['prime'] if i == 0 else ['warm']
        if i and a.mode == 'worktrees':
            phases = ['serial', 'parallel'] if i % 2 else ['parallel', 'serial']
        for phase in phases:
            start = time.perf_counter()
            if phase == 'parallel':
                with ThreadPoolExecutor(max_workers=a.workers) as pool:
                    samples = list(pool.map(lambda arm: run(a, arm, i, phase), order))
            else:
                samples = [run(a, arm, i, phase) for arm in order]
            wall = time.perf_counter() - start
            result['samples'].extend(samples)
            if any('failure' in x for x in samples):
                raise ValueError('Invalid sample. Inspect .log and .jsonl files')
            if a.mode == 'worktrees':
                result['batches'].append(dict(phase=phase, index=i, seconds=wall))
            if a.mode == 'tests' and not i:
                cases = samples[0]['cases']
                if not cases or cases != samples[1]['cases']:
                    raise ValueError('Empty or mismatched integration case lists')
                result['matched_cases'] = len(cases)
            if i and (a.edit or a.mode == 'tests'):
                for sample in samples:
                    changed = {e['target'] for e in sample['nonfresh']}
                    if not changed or (a.mode == 'tests' and
                            not set(a.suites if sample['arm'] == 'split' else ['audit_group']) <= changed):
                        raise ValueError('Intended invalidation missing. Check paths and filesystem timestamps')


def main():
    p = parser()
    a = p.parse_args()
    validate(p, a)
    data = dict(kind='bench', mode=a.mode, utc=datetime.now(timezone.utc).isoformat(),
                platform=platform.platform(), options=vars(a), samples=[], batches=[], success=False)
    try:
        data['inputs'] = [inventory(r, a.cargo) for r in a.roots]
        experiment(a, data)
        data['success'] = True
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        data['error'] = str(exc)
    finally:
        path = a.out / 'bench.json'
        path.write_text(json.dumps(data, indent=2, default=str), encoding='utf-8')
        print(path)
    if not data['success']:
        raise SystemExit(data['error'])


if __name__ == '__main__':
    main()
