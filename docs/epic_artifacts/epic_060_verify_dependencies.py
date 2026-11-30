"""Read-only measurement of the human-identified installation; never authorizes it.

Run with the exact target interpreter and -I -B. --capture writes only the owned
evidence snapshot; normal execution compares fresh observations with that snapshot.
"""
import hashlib
import importlib.metadata as metadata
import importlib.util
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import zipfile

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

BASE = Path('/tmp/cascade-epic55-distribution.OtOQh5ND')
VENV = BASE / 'venv'
SITE = VENV / 'lib/python3.12/site-packages'
WHEEL = BASE / 'reviewed-artifacts/cascade-0.0.1-py3-none-any.whl'
SNAPSHOT = Path(__file__).with_name('epic_060_dependency_inventory.json')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def measure():
    assert sys.prefix == str(VENV), sys.prefix
    assert sys.version_info[:3] == (3, 12, 8), sys.version
    assert metadata.distribution('cascade').locate_file('') == SITE
    assert sha(WHEEL) == '13fdd9ebf14dc2f59853258e6d80e03872c2af6adc30a002adb5bba7028cc236'
    files = {}
    with zipfile.ZipFile(WHEEL) as archive:
        for name in sorted(archive.namelist()):
            if name.startswith('cascade/') and not name.endswith('/'):
                digest = hashlib.sha256(archive.read(name)).hexdigest()
                assert sha(SITE / name) == digest, name
                files[name] = digest
    source = hashlib.sha256()
    python_files = sorted((SITE / 'cascade').rglob('*.py'))
    assert len(python_files) == 343, len(python_files)
    for path in python_files:
        name = path.relative_to(SITE / 'cascade').as_posix().encode()
        body = path.read_bytes()
        source.update(len(name).to_bytes(4, 'big'))
        source.update(name)
        source.update(len(body).to_bytes(8, 'big'))
        source.update(body)
    assert source.hexdigest() == '85efa9c0540737f199cec02ddafc92492a9f09f03dbfaf975b06fdabfe931cba'
    entry = importlib.util.find_spec('cascade.workspace.worker')
    assert entry.origin == str(SITE / 'cascade/workspace/worker.py'), entry.origin
    inventory = sorted([
        {'name': d.metadata['Name'], 'version': d.version,
         'root': str(d.locate_file('')), 'requires': sorted(d.requires or [])}
        for d in metadata.distributions()
    ], key=lambda d: (canonicalize_name(d['name']), d['root']))
    # Resolve active transitive requirements, including requested extras.
    pending = [('cascade', '')]
    seen = set()
    closure = {}
    edges = []
    while pending:
        name, extra = pending.pop()
        name = canonicalize_name(name)
        if (name, extra) in seen:
            continue
        seen.add((name, extra))
        dist = metadata.distribution(name)
        if name not in closure:
            measured = {}
            for relative in dist.files or []:
                path = Path(dist.locate_file(relative))
                if path.is_file() and path.suffix != '.pyc':
                    measured[str(path.resolve())] = sha(path)
            assert measured, name
            closure[name] = {'version': dist.version, 'root': str(dist.locate_file('')),
                             'files': dict(sorted(measured.items()))}
        for raw in dist.requires or []:
            req = Requirement(raw)
            if req.marker and not req.marker.evaluate({'extra': extra}):
                continue
            resolved = metadata.distribution(req.name)
            assert req.specifier.contains(resolved.version, prereleases=True), (name, raw, resolved.version)
            edges.append([name, extra, raw, resolved.version])
            pending.append((req.name, ''))
            pending.extend((req.name, e) for e in req.extras)
    git = shutil.which('git')
    assert git
    return {
        'package': {'version': metadata.version('cascade'), 'wheel': str(WHEEL),
                    'wheel_sha256': sha(WHEEL), 'entry': entry.origin,
                    'files': files, 'python_file_count': len(python_files),
                    'source_fingerprint': source.hexdigest()},
        'environment': {'host': platform.node(), 'platform': sys.platform,
                        'architecture': platform.machine(), 'executable': sys.executable,
                        'python_version': platform.python_version(), 'python_sha256': sha(sys.executable),
                        'venv_config_sha256': sha(VENV / 'pyvenv.cfg'),
                        'visible_distributions': inventory, 'resolved_closure': closure,
                        'requirement_edges': sorted(edges)},
        'git': {'path': str(Path(git).resolve()), 'sha256': sha(git),
                'version': subprocess.check_output([git, '--version'], text=True, timeout=5).strip()},
    }


if __name__ == '__main__':
    actual = measure()
    if sys.argv[1:] == ['--capture']:
        SNAPSHOT.write_text(json.dumps(actual, indent=2, sort_keys=True) + '\n')
        print(json.dumps({'snapshot': str(SNAPSHOT), 'sha256': sha(SNAPSHOT),
                          'visible_distributions': len(actual['environment']['visible_distributions']),
                          'resolved_closure': {k: v['version'] for k, v in actual['environment']['resolved_closure'].items()},
                          'git': actual['git']}))
    else:
        assert sha(SNAPSHOT) == '7aa4da8f40ba9594e1be82f7f1429af574d417321b82376ad3675dadf1e599c6', 'Pinned evidence snapshot changed'
        expected = json.loads(SNAPSHOT.read_text())
        assert actual == expected, 'Installed prerequisites changed; remeasure and review before proceeding'
        print('epic_060_existing_prerequisites_verified')
