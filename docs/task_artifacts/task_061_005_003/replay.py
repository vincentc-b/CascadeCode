"""Run sequential disposable controls from the two immutable Git trees."""
import hashlib
import json
import os
import platform
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from tests.lifecycle.test_delivery_capture import MANIFEST, OUTPUT, capture_delivery

manifest = json.loads(MANIFEST.read_text())
original = json.loads(OUTPUT.read_text())
candidate = 'ee0533064f68d1aa86f628968b6ddbfa6412f1eb'
baseline = manifest['baseline_revision']
evidence = dict(candidate=candidate, baseline=baseline, host=platform.platform(),
                python=sys.version, git=subprocess.check_output(['git','--version'], text=True).strip(),
                dependencies=hashlib.sha256(subprocess.check_output([sys.executable,'-m','pip','freeze'])).hexdigest(),
                controls=[], records=[])
output = Path(__file__).with_name('raw.json')
for scenario, record in zip(manifest['scenarios'], original['records'], strict=True):
    assert record['source_revision'] == baseline and not record['comparison_eligible']
    for side, revision in [('baseline', baseline), ('candidate', candidate)]:
        evidence['records'].append(capture_delivery(
            manifest, scenario, side=side, pair_id=record['pair_id'], source_revision=revision,
            target_revision=None, observed={}, start_ns=None, end_ns=None,
            stages=record['stages'], counts=record['invocations']['lifecycle'],
            result='blocked_before_dispatch', measurement_scope='unknown',
            exclusion_reason='Live model and forge delivery authorization unavailable',
            missing=record['missing']))

selector = 'tests/lifecycle/test_approval_to_rollup_scenario.py::test_lifecycle_approval_to_rollup_system_scenario'
for revision, mode in [(baseline,None), (candidate,'disabled'), (candidate,'enabled'),
                       (candidate,'enabled'), (candidate,'disabled')]:
    with tempfile.TemporaryDirectory() as root:
        archive = subprocess.check_output(['git','-C',str(MANIFEST.parents[3]),'archive',revision])
        subprocess.run(['tar','xf','-'],input=archive,cwd=root,check=True)
        env = dict(os.environ, PYTHONPATH=root)
        env.pop('CASCADE_TASK_JOURNEY_OBSERVATIONS',None)
        if mode:
            env['CASCADE_TASK_JOURNEY_OBSERVATIONS'] = mode
        cmd = [sys.executable,'-m','pytest','-q','--tb=short',selector + ('[control]' if mode else '')]
        start = time.time_ns()
        run = subprocess.run(cmd,cwd=root,env=env,capture_output=True,text=True)
        end = time.time_ns()
        evidence['controls'].append(dict(revision=revision,mode=mode,command=cmd,start_ns=start,
            end_ns=end,exit_code=run.returncode,stdout=run.stdout,stderr=run.stderr,
            comparison_eligible=False,exclusion_reason='Scripted multi-Task pytest process'))
        output.write_text(json.dumps(evidence,indent=2)+'\n')
        print(mode,run.returncode,run.stdout[-400:],flush=True)
