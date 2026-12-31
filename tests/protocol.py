"""Invocation framing, builder order, validation, and real dry metadata controls."""
import json, os, subprocess, sys
from pathlib import Path
from invocation import run_sources
from parse_frame import parse_frame_text

work = Path(sys.argv[1]) / 'protocol'
work.mkdir(parents=True, exist_ok=True)
host = os.environ['LMBLENDER_HOST']
schema = Path('schema/lmblender.dsl.json').resolve()


def source(name, body):
    path = work / (name + '.lms')
    path.write_text('p = _lmcode_ schema=' + json.dumps(str(schema)) + ';\n' + body + '\nend _lmcode_\n', encoding='utf-8')
    return path


first, second = work / 'first.txt', work / 'second.txt'
a = source('a', 'file_write(' + json.dumps(str(first)) + ',"a"); lmcode_return_put("v", 1);')
b = source('b', 'file_write(' + json.dumps(str(second)) + ',file_read(' + json.dumps(str(first)) + ')+"b"); lmcode_return_put("v", 2);')
bad = source('bad', 'scene.expect_int(1, 2);')

r = run_sources([a, b], capture=work / 'capture')
assert r.returncode == 0 and json.loads(r.stdout) == {'ok': True, 'result': [{'v': 1}, {'v': 2}], 'parts': 2}, r
assert second.read_text() == 'ab', second.read_text()
first.unlink(); second.unlink()

r = run_sources([a, bad, b], capture=work / 'failed-capture')
assert r.returncode == 3 and json.loads(r.stdout)['part'] == 1 and first.exists() and not second.exists(), r
first.unlink()

files = [str((work / 'capture' / f'{i}.lmcode').resolve()) for i in range(2)]


def hostrun(args, env=None):
    return subprocess.run([host, *args], env=env, capture_output=True, text=True, timeout=30)


r = hostrun(['--dry-run', '--lmcode', str((work / 'failed-capture' / '1.lmcode').resolve())])
assert r.returncode == 0 and parse_frame_text(r.stdout)['dry'] is True and not r.stderr, r

r = hostrun(['--lmcode', *files, str(work / 'missing.lmcode')])
assert r.returncode == 3 and parse_frame_text(r.stdout)['phase'] == 'load' and not first.exists(), r

manifest = work / 'invocation.json'
metadata = {'version': 1, 'mode': 'builder', 'dry': True, 'parts': [{'index': i, 'file': p} for i, p in enumerate(files)]}
manifest.write_text(json.dumps(metadata), encoding='utf-8')
env = dict(os.environ, LMCODE_INVOCATION_FILE=str(manifest.resolve()))
r = hostrun(['--lmcode', *files], env)
assert r.returncode == 0 and parse_frame_text(r.stdout)['dry'] is True and not first.exists() and not second.exists(), r

metadata['dry'] = False
manifest.write_text(json.dumps(metadata), encoding='utf-8')
r = hostrun(['--dry-run', '--lmcode', *files], env)
assert r.returncode == 2 and parse_frame_text(r.stdout)['phase'] == 'cli' and not first.exists(), r

env['LMCODE_INVOCATION_FILE'] = str(work / 'absent.json')
r = hostrun(['--lmcode', *files], env)
assert r.returncode == 2 and parse_frame_text(r.stdout)['phase'] == 'cli' and not first.exists(), r

r = hostrun(['--lmcode-schema', '--json'], env)
assert r.returncode == 0 and r.stdout == schema.read_text(encoding='utf-8'), r

r = hostrun(['--lmcode', *files])
assert r.returncode == 0 and parse_frame_text(r.stdout)['parts'] == 2, r

# v0.3.142 retired flags must exit 2 without opening files and point callers to the new form.
old_prefix = '--' + 'dsl'
missing_old = str(work / 'must-not-open.dslb')
for flag, rest in [(old_prefix, [missing_old]), (old_prefix + '-schema', ['--json']), (old_prefix + '-signatures', [])]:
    r = hostrun([flag, *rest])
    assert r.returncode == 2, (flag, r)
    assert missing_old not in r.stdout + r.stderr, (flag, r)
    f = parse_frame_text(r.stdout)
    assert f.get('ok') is False and f.get('phase') == 'cli' and f.get('code') == 'CLI_USAGE', (flag, f)
    for token in ('v0.3.142', '--lmcode', 'run_lmcode(p)', 'LMCODE_RETURN_BEGIN'):
        assert token in f.get('message', '') and token in r.stderr, (flag, token, f, r.stderr)

print('PASS framing, builder order, stop-on-error, load-before-write, dry metadata, passive introspection and v0.3.142 migration notice')
