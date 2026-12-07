"""Check corruption detection and same S4 boot_gate assessment after legacy export."""
import json
import shutil
from pathlib import Path
import tempfile
import sys
from packed import Packed,import_legacy
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'runbooks/p3_p0'))
from boot_gate import score

def test():
    stage=HERE.parent/'p3_lab_20261207_P3PDUA_boot1/BOOT_GATE/S4'
    orig=score(stage)
    with tempfile.TemporaryDirectory(prefix='tdm-compat-') as t:
        tmp=Path(t);pack=tmp/'pack'
        import_legacy(stage/'p3_run',pack)
        converted=Packed(pack);new=tmp/'stage';new.mkdir()
        root=converted.export(new/'p3_run',engine=True)
        shutil.copyfile(stage/'P3_SESSION_CONFIG.json',new/'P3_SESSION_CONFIG.json')
        for f in ['AUTHORIZATION_CLAIM.json','LOW_TIME_OBSERVER.csv']:
            shutil.copyfile(stage/'p3_run'/f,root/f)
        observed=score(new)
        assert all(observed[k]==v for k,v in orig.items() if k!='receipt')
        raw=pack/'raw/iq.bin'
        with raw.open('r+b') as f:f.seek(81111);f.write(bytes([converted.payload[81111]^1]))
        try:Packed(pack)
        except ValueError:pass
        else:raise AssertionError('corrupt raw accepted')
        idx=pack/'Grid.index.json'
        raw.write_bytes(converted.payload);idx.write_bytes(idx.read_bytes()+b' ')
        try:Packed(pack)
        except ValueError:pass
        else:raise AssertionError('corrupt index accepted')
    return dict(boot_gate=orig['verdict'],windows=orig['paired'],identical_fields_excluding_derived_receipt=True,
                modified_raw_rejected=True,modified_index_rejected=True)
if __name__=='__main__':
    p=HERE/'READER_CHECK.json';p.write_text(json.dumps(test(),indent=2)+'\n')
