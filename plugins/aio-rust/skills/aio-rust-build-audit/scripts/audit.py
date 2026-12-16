"""Run a local scan or benchmark, or combine existing evidence in a Markdown report."""
import argparse
import csv
from collections import defaultdict
import json
from pathlib import Path
import re
from statistics import median
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / 'assets'


def template(name, **fields):
    body = (ASSETS / (name + '.md')).read_text(encoding='utf-8')
    return re.sub(r'\{\{(\w+)\}\}', lambda m: fields[m[1]], body)


def cell(value):
    return ' '.join(str(value).split()).replace('|', '&#124;').replace('<', '&lt;').replace('>', '&gt;')


def stats(series, comparable):
    lines = []
    base = next(iter(series.values()))
    for label, values in series.items():
        mid = median(values)
        saving = '—'
        note = 'Baseline'
        if values is not base:
            if not comparable or len(values) != len(base) or not median(base):
                note = 'Check inputs'
            elif len(values) < 3:
                note = 'Too few runs'
            else:
                saving = f'{100 * (1 - mid / median(base)):+.1f}%'
                overlap = max(min(base), min(values)) <= min(max(base), max(values))
                note = 'Ranges overlap' if overlap else 'Separated ranges'
        raw = ', '.join(f'{v:.4f}' for v in values)
        lines.append(f'| {cell(label)} | {raw} | {mid:.4f} | {min(values):.4f}–{max(values):.4f} | {saving} | {note} |')
    return '\n'.join(lines)


def benchmark(d):
    if not d['success']:
        return '### Failed trial\n\n' + cell(d.get('error', 'Interrupted')) + '. No percentage calculated.'
    opts = d['options']
    mode = d['mode']
    scenario = f"{mode} · {opts['package']} · {opts['profile']} · {opts['jobs']} Cargo jobs per process"
    tree = mode == 'worktrees'
    timings = defaultdict(list)
    tasks = defaultdict(list)
    prime = []
    sizes = {}
    fresh = defaultdict(list)
    for s in d['samples']:
        if s['phase'] == 'prime':
            prime.append(f"{s['arm']} {s['seconds']:.4f}s")
            continue
        label = s['arm']
        if tree:
            tasks[s['phase'] + ' ' + label].append(s['seconds'])
        else:
            timings[label].append(s['seconds'])
        fresh[label].append(s['nonfresh_artifacts'])
        if 'bytes' in s:
            sizes[label] = s['bytes']
    detail = ['Initial builds excluded from medians. ' + ', '.join(prime) + '.']
    if mode == 'profiles':
        detail.append(f"Overrides tested independently against the original profile: package opt-level {opts['level']} and profile LTO off.")
    elif mode == 'ab' and opts.get('config'):
        detail.append('Candidate overrides — ' + cell(', '.join(opts['config'])))
    elif mode == 'ab':
        detail.append('Base and candidate — ' + ' → '.join(cell(Path(r['root']).name) for r in d['inputs']))
    if tree:
        scenario += f" · {len(d['inputs'])} roots · up to {opts['workers']} workers · warm repeats"
        for batch in d['batches']:
            if batch['phase'] != 'prime':
                timings[batch['phase']].append(batch['seconds'])
        detail.append('Individual median seconds including event collection by Cargo\n\n' +
                      '\n'.join(f'- {label} {median(samples):.4f}' for label, samples in tasks.items()))
        detail.append('Batch time includes orchestration and event parsing. Initial builds ran serially.')
    elif mode == 'tests':
        detail.append(f"Matched {d['matched_cases']} case IDs by listing. Test bodies were not run. "
                      f"Last executable totals in bytes were {cell(sizes)}.")
    elif opts.get('edit'):
        detail.append('Synthetic constant edit in private copies. Check the actual invalidated targets.')
    else:
        detail.append('Warm repeats without a source edit. These measurements describe no-op latency.')
    detail.append('Nonfresh artifacts per measured run — ' + ' · '.join(f'{key} {v}' for key,v in fresh.items()))
    keys = ['cargo', 'shell_rustc', 'lock', 'manifest']
    comparable = all(len({r[k] for r in d['inputs']}) == 1 for k in keys)
    if not comparable:
        detail.append('Compiler, lock or manifest inputs differ. Review them before drawing conclusions.')
    if len(d['inputs']) > 1:
        detail.append('Verify source revisions, dirty files, paths and effective compiler flags in bench.json.')
    baseline = {'tests': 'split', 'worktrees': 'serial'}.get(mode, 'base')
    timings = {baseline: timings[baseline], **timings}
    return template('worktrees' if tree else 'before-after', scenario=cell(scenario),
                    rows=stats(timings, comparable), details='\n\n'.join(detail))


def scan(d):
    g = d.get('graph', {})
    notes = [f"### {cell(d.get('package') or 'Workspace')} · {cell(d['scanned_utc'])}",
             f"Declared workspace entries {cell(d.get('workspace', []))}. Lock present {d['lock']}."]
    for key in ['manifest_error', 'warning']:
        if key in d:
            notes.append('Warning — ' + cell(d[key]))
    if 'features' in g:
        notes.append('Graph package counts ' + cell(g['package_counts']))
        if 'shared' in g:
            notes.append(f"{g['different_count']} of {g['shared']} shared labels differ in features. "
                         "This does not establish a rebuild count.")
    elif 'graph' in d:
        notes.append('Graph unavailable. ' + cell(g.get('hint', g.get('error'))))
    if 'comparison' in d:
        delta = d['comparison']
        notes.append('Changed snapshot fields ' + cell(delta['changed_fields']))
        for name, changes in delta.get('packages', {}).items():
            notes.append(cell(name) + ' — ' + ', '.join(f'{k} {len(v)}' for k,v in changes.items()))
        for key in ('graph_comparison', 'note'):
            if key in delta:
                notes.append(cell(delta[key]))
    if not d['reports']:
        notes.append('No historical timings found in the selected window.')
    for r in d['reports']:
        title = f"{r['file']} · {r.get('profile','?')} · {r.get('total time','?')} · "
        title += f"{r.get('fresh units','?')}/{r.get('total units','?')} fresh"
        if r.get('longest'):
            unit = r['longest'][0]
            title += f" · longest unit {unit['Unit']} {unit['Total']}"
        notes.append(cell(title))
        for key in ('warning', 'timeline_warning'):
            if key in r:
                notes.append(cell(r[key]))
    return '\n\n'.join(notes)


def render(paths):
    blocks, sources, warnings = [], [], []
    for path in paths:
        d = json.loads(path.read_text(encoding='utf-8'))
        if d.get('kind') == 'bench':
            blocks.append(benchmark(d))
            if not d['success']:
                warnings.append('Failed or incomplete trial')
        elif d.get('schema') == 1 and 'scanned_utc' in d:
            blocks.append(scan(d))
            if 'warning' in d or 'manifest_error' in d or ('graph' in d and 'features' not in d['graph']):
                warnings.append('Partial scan')
        elif d.get('kind') == 'native':
            sid = d.get('session')
            if sid:
                blocks.append('### Native session ' + cell(sid) + '\n\n' +
                              '\n'.join('    ' + line for line in d['rebuilds'].splitlines()) +
                              '\n\n' + cell(d['timings']))
            else:
                blocks.append('### Recorded sessions\n\n' + cell(d['listing']))
        elif 'single_success' in d:
            blocks.append(f"Cargo events · success {d['single_success']} · fresh {d['fresh_artifacts']} · "
                          f"nonfresh {d['nonfresh_artifacts']} · skipped {d['skipped_lines']}")
            if not d['single_success'] or d['skipped_lines']:
                warnings.append('Review event stream')
        else:
            raise ValueError(f'Unsupported input {path.name}')
        sources.append('- ' + cell(path.parent.name + '/' + path.name))
        blocks[-1] += '\n\nEvidence — ' + cell(path.parent.name + '/' + path.name)
    return template('report', summary=' · '.join(warnings) or 'Evidence collected. Interpretation pending.',
                    scope='\n'.join(sources), findings='\n\n'.join(blocks),
                    limits='Historical and measured results are separate. Review raw inputs before attributing causes.')


def ledger(paths, output):
    fields = (ASSETS / 'ledger.csv').read_text().strip().split(',')
    with output.open('x', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for path in paths:
            d = json.loads(path.read_text(encoding='utf-8'))
            if d.get('kind') != 'bench':
                continue
            opts = d['options']
            for sample in d['samples']:
                arm = sample['arm']
                idx = int(arm[4:]) if d['mode'] == 'worktrees' else int(arm == 'candidate')
                env = d['inputs'][min(idx, len(d['inputs'])-1)]
                dirty = env.get('status')
                row = dict(utc=d['utc'], project=opts['package'], revision=env.get('revision'),
                           dirty_scope='unknown' if dirty is None else ('dirty' if dirty else 'clean'),
                           lock_sha256=env.get('lock'), host=d['platform'], profile=opts['profile'],
                           features=opts.get('features'), scenario=d['mode'], arm=arm,
                           cache_state=sample['phase'], jobs=opts['jobs'], trial=sample['index'],
                           exit=sample['exit'], wall_seconds=sample['seconds'],
                           fresh_artifacts=sample['fresh_artifacts'],
                           nonfresh_artifacts=sample['nonfresh_artifacts'],
                           executable_bytes=sample.get('bytes'),
                           evidence=str(path.parent / sample['events']),
                           notes=sample.get('failure') or env.get('cargo'))
                for key, value in row.items():
                    if isinstance(value, str) and value.lstrip().startswith(('=', '+', '-', '@')):
                        row[key] = "'" + value
                writer.writerow(row)


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument('action', choices=['scan', 'bench', 'report'])
    p.add_argument('--out', type=Path, required=True, help='New private output directory')
    p.add_argument('files', nargs='*', type=Path, help='Existing JSON inputs for report')
    argv = sys.argv[1:]
    cut = argv.index('--') if '--' in argv else len(argv)
    args = p.parse_args(argv[:cut])
    extra = argv[cut+1:]
    out = args.out.resolve()
    if args.action == 'report':
        if not args.files or extra:
            p.error('Supply JSON files before any --')
    elif args.files or any(x.startswith('--out') for x in extra):
        p.error('Place helper arguments after -- and set --out only once')
    if args.action != 'bench':
        out.mkdir(parents=True, mode=0o700, exist_ok=False)
    rc = 0
    paths = args.files
    if args.action != 'report':
        path = out / (args.action + '.json')
        cmd = [sys.executable, '-B', str(HERE / (args.action + '.py')), *extra]
        if args.action == 'bench':
            if out.exists():
                p.error('Choose a new output directory')
            rc = subprocess.call(cmd + ['--out', str(out)])
        else:
            with path.open('wb') as stream:
                rc = subprocess.call(cmd, stdout=stream)
        if not path.is_file() or not path.stat().st_size:
            raise SystemExit(rc or 1)
        paths = [path]
    report = out / 'report.md'
    body = render(paths)
    with report.open('x', encoding='utf-8') as stream:
        stream.write(body)
    (out / 'checklist.md').write_bytes((ASSETS / 'checklist.md').read_bytes())
    ledger(paths, out / 'ledger.csv')
    print(report)
    raise SystemExit(rc)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as error:
        sys.exit(f'Audit error: {error}')
