"""Test actual compiled name/SHA predicates and the frozen A/B localhost scenarios."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from build import BASE, OUT, SUB
sys.path.insert(0,str(BASE))
import test_ab
from helix_isac.storage import descriptor, load

def main():
    host=OUT/'host'
    text=(host/'p3_session_main.cpp').read_text()
    predicate=re.search(r'static bool ab_drain_image\(.*?\n}', text, re.S)[0]
    assert 'require(ab_drain_image(session_boot) &&' in text
    assert 'const bool drain_image=ab_drain_image(session_boot);' in text
    assert 'qualified_image(k1.get<std::string>("image"),session_boot)' in text
    images=load(SUB/'runbooks/p3_p0/images.json')
    comparisons=0
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        p=Path(tmp)
        (p/'id.cpp').write_text('#include <string>\n#include <iostream>\n#include "p3_boot_profiles.hpp"\n'+predicate+
            '\nint main(int argc,char**argv){if(argc!=3)return 2;std::cout<<(ab_drain_image(argv[2])&&qualified_image(argv[1],argv[2]));}')
        subprocess.run(['g++','-std=c++17','-I',str(host),str(p/'id.cpp'),'-o',str(p/'id')],check=True)
        for name in [*images,'UNKNOWN']:
            for other,sha in [*((n,r['sha256']) for n,r in images.items()),('UNKNOWN','0'*64)]:
                result=subprocess.check_output([p/'id',name,sha],text=True)
                assert result==str(int(name==other and name in ('P3PD','P3PDU','P3PDUA')))
                comparisons+=1
        # Reuse the same archived test harness; only retarget the ABI-identical executable.
        test_ab.OUT=OUT
        cases=[test_ab.one(p,label,db,fail,agc) for label,db,fail,agc in (
            ('A',0,False,0x80000320),('B',3,False,0x80000320),('LOW_VREF',0,False,0x80000200),
            ('BYPASS',0,False,0x320),('FAIL_STAGING',3,True,0x80000320))]
    result=dict(scope='COMPILED_IMAGE_PREDICATES_AND_LOCALHOST_SHIM',physical_authorization_exercised=False,
                status='PASS',name_sha_combinations=comparisons,cases=cases,binary=descriptor(host/'p3_continuous_session'))
    (OUT/'REVIEW.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
