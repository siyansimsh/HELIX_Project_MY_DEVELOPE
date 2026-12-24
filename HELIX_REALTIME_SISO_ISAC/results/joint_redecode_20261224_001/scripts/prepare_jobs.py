"""Write one HELIX_HOST_JOB_V1 decode job per selected window (the live JOB.json's phy and public_dir, one input).
Jobs and their output folders go to WORK_DIR (scratch); the job list to WORK_DIR/JOBS.json.
Usage: prepare_jobs.py SELECTION.json WORK_DIR
"""
import json
import sys
import zipfile
from pathlib import Path

sel = json.loads(Path(sys.argv[1]).read_text())
work = Path(sys.argv[2])
work.mkdir(parents=True, exist_ok=False)
results = Path(sys.argv[1]).resolve().parents[1]
jobs, template = [], {}
for item in sel['items']:
    root = results / item['session']
    if item['session'] not in template:
        proof = sorted((root / 'decode_proof').glob('*.zip'))[0]
        with zipfile.ZipFile(proof) as z:
            live = json.loads(z.read('JOB.json'))
        template[item['session']] = dict(public_dir=live['public_dir'], phy=live['phy'], profile_id=live['profile_id'],
                                         proof=str(proof))
    t = template[item['session']]
    for a in item['attempts']:
        name = Path(a['path']).stem
        out = work / name
        out.mkdir()
        job = dict(contract='HELIX_HOST_JOB_V1', operation='decode', ordinal=0, job_id='REDECODE_' + name,
                   profile_id=t['profile_id'], public_dir=t['public_dir'], phy=t['phy'],
                   inputs=[dict(index=0, attempt_id='REDECODE_' + name, path=a['path'], sha256=a['sha256'])],
                   output=str(out))
        (work / f'{name}.job.json').write_text(json.dumps(job, indent=1))
        jobs.append(dict(name=name, job=str(work / f'{name}.job.json'), output=str(out)))
(work / 'JOBS.json').write_text(json.dumps(dict(jobs=jobs, templates=template), indent=1))
print('jobs', len(jobs), 'templates', {k[-19:]: v['proof'][-40:] for k, v in template.items()})
