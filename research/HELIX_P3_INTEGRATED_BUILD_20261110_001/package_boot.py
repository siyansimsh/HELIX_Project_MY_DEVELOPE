#!/usr/bin/env python3
"""Package only the new PL bitstream with the parent's immutable software."""
from __future__ import annotations
import json,shutil,subprocess
from pathlib import Path
from datetime import datetime,timezone
import qualify_build as q
import validate_artifacts as v
HERE=Path(__file__).resolve().parent
ART=HERE/'artifacts'
BOOTGEN=Path('/home/lab609/Xilinx/Vitis/2022.2/bin/bootgen')

def main():
    assert (ART/'BIT_LTX_XSA_EXPORT_PASS').is_file()
    parent_manifest=json.loads((q.PARENT/'artifacts/BOOT_MANIFEST.json').read_text())
    parent={'parent_boot':parent_manifest['boot'],'software_components':parent_manifest['components']}
    parent_boot=Path(parent['parent_boot']['path'])
    pinned={str(parent_boot):'e81b2d74806917406c11ce3c1ce6aeafae9410b5c43582d000025cba89ecb902'}
    for row in parent['software_components']:
        if row['role']!='PL_BITSTREAM':pinned[row['copied_path']]=row['sha256']
    assert q.sha(parent_boot)==parent['parent_boot']['sha256']==pinned[str(parent_boot)]
    bit=ART/'HELIX_P3_GRID_PRELOAD_E81_001.bit'
    inputs=ART/'boot_inputs';bif=ART/'boot.bif';output=ART/'BOOT_HELIX_P3_GRID_PRELOAD_E81_001.bin'
    assert not any(p.exists() for p in [inputs,bif,output]),'refuse packaging overwrite'
    inputs.mkdir()
    rows=[];paths={}
    for row in parent['software_components']:
        if row['role']=='PL_BITSTREAM':continue
        source=Path(row['copied_path']);expected=row['sha256']
        assert q.sha(source)==expected==pinned[str(source)]
        target=inputs/source.name;shutil.copy2(source,target)
        assert q.sha(target)==expected
        paths[row['role']]=target
        rows.append({'role':row['role'],'parent_source':v.descriptor(source),'copied_path':str(target),'bytes':target.stat().st_size,'sha256':expected})
    assert set(paths)=={'FSBL','PMUFW','APPLICATION'}
    target=inputs/f'HELIX_P3_GRID_PRELOAD_E81_001.{q.sha(bit)}.bit';shutil.copy2(bit,target)
    assert q.sha(target)==q.sha(bit)
    rows.append({'role':'PL_BITSTREAM','source':v.descriptor(bit),'copied_path':str(target),'bytes':target.stat().st_size,'sha256':q.sha(target)})
    bif.write_text('the_ROM_image:\n{\n'+f"  [bootloader, destination_cpu=a53-0] {paths['FSBL']}\n"+f"  [pmufw_image] {paths['PMUFW']}\n"+f'  [destination_device=pl] {target}\n'+f"  [destination_cpu=a53-0] {paths['APPLICATION']}\n"+'}\n')
    command=[str(BOOTGEN),'-arch','zynqmp','-image',str(bif),'-w','-o',str(output)]
    begin=datetime.now(timezone.utc).isoformat()
    proc=subprocess.run(command,text=True,capture_output=True)
    end=datetime.now(timezone.utc).isoformat()
    (ART/'BOOTGEN.stdout').write_text(proc.stdout);(ART/'BOOTGEN.stderr').write_text(proc.stderr)
    receipt={'command':command,'cwd':str(Path.cwd()),'started_utc':begin,'finished_utc':end,'exit_code':proc.returncode}
    (ART/'BOOTGEN_EXECUTION.json').write_text(json.dumps(receipt,indent=2)+'\n')
    assert proc.returncode==0 and output.is_file(),proc.stderr
    header=q.load(HERE.parent/'HELIX_RX72_M08M09_DIAGNOSTIC_BUILD_001/validate_boot_candidate.py')
    p=header.parse(header.inspect(parent_boot,ART/'PARENT_BOOT_READ_INSPECT.log'))
    c=header.parse(header.inspect(output,ART/'CANDIDATE_BOOT_READ_INSPECT.log'))
    assert p['total_images']==c['total_images']==3
    assert len(p['partitions'])==len(c['partitions'])==3
    for key in ['pmufw_length','pmufw_total_length','fsbl_length','fsbl_total_length','boot_attributes']:assert p[key]==c[key],key
    for pp,cc in zip(p['partitions'],c['partitions']):
        assert {k:value for k,value in pp.items() if k!='name'}=={k:value for k,value in cc.items() if k!='name'},(pp,cc)
    assert [row['dest_device'] for row in c['partitions']]==['PS','PL','PS']
    assert [row['core'] for row in c['partitions']]==['a53-0','none','a53-0']
    value={'terminal':'P3_ISOLATED_BOOT_PACKAGING_PASS','deployment':'NOT_DEPLOYED','live_effect':'UNVERIFIED',
           'parent_boot':v.descriptor(parent_boot),'components':rows,'bif':v.descriptor(bif),
           'bif_partition_order':['FSBL','PMUFW','PL_BITSTREAM','APPLICATION'],'bootgen':receipt,
           'boot':v.descriptor(output),'header':{'candidate':c,'parent':p,'attributes_match':True,'software_boot_lengths_match':True},
           'scope':['NO_SD_WRITE','NO_JTAG','NO_BOARD','NO_REBOOT','NO_RF']}
    (ART/'BOOT_MANIFEST.json').write_text(json.dumps(value,indent=2)+'\n')
    (ART/'BOOT_CANDIDATE_PASS').write_text(value['terminal']+'\n')
    print(json.dumps({'status':value['terminal'],'boot':value['boot']}))
if __name__=='__main__':main()
