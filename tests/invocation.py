"""Test-only run_lmcode drivers; capture private inputs and preserve host exit status."""
import json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path


def compiler_cmd():
    compiler = os.environ.get('LMSCRIPT_BIN') or os.environ.get('LMSCRIPT') or 'lmscript'
    if sys.platform == 'win32' and Path(compiler + '.cmd').exists():
        return ['cmd.exe', '/c', compiler + '.cmd']
    return [compiler]


def run_sources(sources, *, dry=False, capture=None, capture_file=None, capture_only=False, check=False, extra_args=(), timeout=600):
    host = str(Path(os.environ.get('LMBLENDER_HOST', 'build/lmblender')).resolve())
    with tempfile.TemporaryDirectory(prefix='lmblender-invocation-') as directory:
        directory = Path(directory)
        status = directory / 'status'
        if capture_file:
            command = [sys.executable, str(Path(__file__).resolve()), '--capture-file-host',
                       str(Path(capture_file).resolve()), str(status), '--lmcode']
        else:
            command = [sys.executable, str(Path(__file__).resolve()), '--capture-host' if capture_only else '--host', host,
                       str(status), str(Path(capture).resolve()) if capture else '', '--lmcode']
        text = 'b = lmcode_build(' + json.dumps(command) + ');\n' if len(sources) > 1 else ''
        for i, source in enumerate(sources):
            raw = Path(source).read_text(encoding='utf-8')
            chunk = raw.split('end _lmcode_', 1)[0] + 'end _lmcode_\n'
            if len(sources) > 1:
                chunk = re.sub(r'\bp\s*=\s*_lmcode_', f'p{i} = _lmcode_', chunk, count=1)
                text += chunk
                text += f'b.add(p{i}, ["$DSLFILE"]);\n'
            else:
                text += chunk
        if len(sources) > 1:
            text += 'r = run_lmcode(b);\n'
        else:
            m = re.search(r'(\w+)\s*=\s*_lmcode_', text)
            var = m.group(1) if m else 'p'
            text += f'r = run_lmcode({var}, {{command:' + json.dumps(command + ['$DSLFILE']) + '});\n'
        text += 'println(json_stringify(r));\n'
        driver = directory / 'driver.lms'
        driver.write_text(text, encoding='utf-8')
        result = subprocess.run(compiler_cmd() + (['--check'] if check else ['--dry-run'] if dry else []) +
                                ['--base-dir', str(Path.cwd()), str(driver), *extra_args],
                                capture_output=True, text=True, timeout=timeout)
        if status.exists() and (result.returncode == 0 or int(status.read_text()) != 0):
            result.returncode = int(status.read_text())
        elif not check and not dry and not status.exists() and result.returncode == 0:
            result.returncode = 125
            result.stderr += "test driver did not execute the selected host\n"
        return result


if __name__ == '__main__':
    if sys.argv[1] == '--capture-file-host':
        dest, status, *args = sys.argv[2:]
        assert len(args) == 2 and args[0] == '--lmcode', args
        Path(dest).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(args[1], dest)
        sys.stdout.buffer.write(b'LMCODE_RETURN_BEGIN\n{"ok":true,"result":null}\nLMCODE_RETURN_END\n')
        sys.stdout.buffer.flush()
        Path(status).write_text('0')
        sys.exit(0)
    if sys.argv[1] in ('--host', '--capture-host'):
        host, status, capture, *args = sys.argv[2:]
        if capture:
            target = Path(capture); target.mkdir(parents=True, exist_ok=True)
            for i, source in enumerate(args[1:]):
                shutil.copyfile(source, target / f'{i}.lmcode')
        if sys.argv[1] == '--capture-host':
            assert capture and len(args) == 2
            sys.stdout.buffer.write(b'LMCODE_RETURN_BEGIN\n{"ok":true,"result":null}\nLMCODE_RETURN_END\n')
            sys.stdout.buffer.flush()
            Path(status).write_text('0')
            sys.exit(0)
        result = subprocess.run([host, *args])
        Path(status).write_text(str(result.returncode))
        sys.exit(result.returncode)
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--capture')
    parser.add_argument('--capture-file')
    parser.add_argument('--capture-only', action='store_true')
    parser.add_argument('sources', nargs='+')
    args, extra = parser.parse_known_args()
    if extra and extra[0] == '--':
        extra = extra[1:]
    result = run_sources(args.sources, dry=args.dry_run, capture=args.capture, capture_file=args.capture_file,
                         capture_only=args.capture_only, check=args.check, extra_args=extra, timeout=600)
    print(result.stdout, end=''); print(result.stderr, end='', file=sys.stderr)
    sys.exit(result.returncode)
