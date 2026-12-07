"""Independently compare the dedicated AGC checker, including per-symbol signs, for every burst."""
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from archive import D, SESSIONS, checked, load, atomic_json, Packed, import_legacy
from packed import legacy_view
from replay import canonical
import sys
sys.path.insert(0,str(D.parents[1]/'runbooks/p3_p0'))
from check_agc_polarity import evaluate

def compare():
    groups={}
    for label,rel in SESSIONS.items():
        root=D.parent/rel
        previous=D.parent/'demo_prep_002b/replay_maps'/label/'EQUIVALENCE.json'
        frozen={x['source']['sha256']:x['polarity_sha256'] for x in load(previous)['rd']} if previous.is_file() else {}
        rows=[]
        for ep in sorted((root/'events').glob('*.json')):
            event=load(ep)
            if event['role']!='SENSE':continue
            folder=checked(event['receipt']).parent
            with TemporaryDirectory(prefix='tdm22-sign-') as t:
                derived=Path(t)/'compat'
                if (folder/'Grid.index.json').exists():
                    pack=Packed(folder)
                else:
                    location=Path(t)/'packed';import_legacy(folder,location);pack=Packed(location)
                pack.export(derived)
                result=canonical(evaluate(derived,event['aperture']))
                digest=hashlib.sha256(result).hexdigest()
                if frozen:
                    assert digest==frozen[event['receipt']['sha256']]
                    reference='V2.1 historical checker receipt'
                else:
                    with legacy_view(folder) as original:
                        assert result==canonical(evaluate(original,event['aperture']))
                    reference='fresh V2.1 reader and checker on saved physical input'
                rows.append(dict(burst=event['name'],full_checker_sha256=digest,reference=reference))
        groups[label]=rows
    assert sum(map(len,groups.values()))==94
    return groups

if __name__=='__main__':atomic_json(D/'POLARITY_REPLAY.json',compare())
