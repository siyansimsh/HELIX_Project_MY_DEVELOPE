#!/usr/bin/env python3
"""Check matching current BIT/LTX/XSA and original BOOT component lineage."""
from __future__ import annotations
import json,re,zipfile,hashlib
from pathlib import Path
import qualify_build as q
HERE=Path(__file__).resolve().parent
ART=HERE/'artifacts'
base='HELIX_P3_GRID_PRELOAD_E81_001'
parent_helper=q.load(q.ORIGINAL/'validate_exported_artifacts.py')

def descriptor(p):return {'path':str(p),'bytes':p.stat().st_size,'sha256':q.sha(p)}
def coremap(path):
    doc=json.loads(path.read_text())
    return {c['name']:c for c in doc['ltx_root']['ltx_data'][0]['debug_cores'] if c.get('type')=='ILA_V3'}
def ports(core):
    result={}
    for pin in core['pins']:
        assert pin['type']=='DATA_TRIGGER'
        index=pin['portIndex'];lo,hi=sorted((pin['leftIndex'],pin['rightIndex']))
        nets=[s['name'] for n in pin['nets'] for s in n.get('subnets',[n])]
        assert len(nets)==hi-lo+1,(pin,nets)
        port=result.setdefault(index,{})
        for bit,net in zip(range(hi,lo-1,-1),nets):
            assert bit not in port,(index,bit)
            port[bit]=net
    for index,bits in result.items():assert set(bits)==set(range(len(bits))),(index,bits)
    return result

def main():
    assert (HERE/'receipts/BUILD_QUALIFICATION_PASS').is_file()
    receipt=q.facts(ART/'ARTIFACT_RECEIPT.tsv')
    files={role:ART/f'{base}{suffix}' for role,suffix in [('BIT','.bit'),('LTX','.ltx'),('XSA','_include_bit.xsa')]}
    for role,path in files.items():
        assert receipt[f'{role}_SHA256']==q.sha(path)
        assert int(receipt[f'{role}_BYTES'])==path.stat().st_size
    assert receipt['ROUTED_DCP_SHA256']==q.sha(HERE/'build/candidate_routed.dcp')
    current=coremap(files['LTX']);parent=coremap(q.PARENT/'artifacts/HELIX_RX72_PSS_RESET_UNCACHED_001.ltx')
    assert set(current)==set(parent)=={'u_ila_ofdm_input','u_ila_rx72_s02s03'}
    reports=(HERE/'build/route_debug_core.rpt').read_text(errors='replace')
    mapped={}
    for name,c in current.items():
        p=ports(c);pp=ports(parent[name]);widths={str(k):len(v) for k,v in p.items()}
        assert {k:len(v) for k,v in p.items()}=={k:len(v) for k,v in pp.items()}
        assert c['spec']=='labtools_ila_v6'
        uuid=c['uuid'].replace('-','').upper()
        m=re.search(r'UUID of Debug Core "'+re.escape(name)+r'".*?\|\s*([0-9A-Fa-f]{32})\s*\|',reports,re.S)
        assert m and m.group(1).upper()==uuid,(name,uuid)
        changes=[{'port':k,'bit':b,'parent_net':pp[k][b],'candidate_net':net} for k,v in p.items() for b,net in v.items() if pp[k][b]!=net]
        mapped[name]={'uuid':uuid,'parent_uuid':parent[name]['uuid'],'physical_port_widths':widths,
                      'physical_port_count':len(p),'total_bits':sum(map(len,p.values())),
                      'hardware_named_probe_count':len(c['pins']),'all_pins_data_trigger':True,
                      'bits':{str(k):v for k,v in p.items()},'net_name_differences_from_parent':changes}
    with zipfile.ZipFile(files['XSA']) as z:
        assert z.testzip() is None
        members=[n for n in z.namelist() if n.endswith('.bit')];assert len(members)==1
        embedded=z.read(members[0])
    _,external_payload=parent_helper.parse_bit(files['BIT'].read_bytes())
    _,embedded_payload=parent_helper.parse_bit(embedded)
    assert external_payload==embedded_payload,'XSA PL payload differs from external BIT'
    value={'status':'P3_BIT_LTX_XSA_EXPORT_PASS','artifacts':{k.lower():descriptor(v) for k,v in files.items()},
           'probe_mapping':mapped,'source_mapping_tcl':{'input':descriptor(HERE/'scripts/input_ila.tcl'),'frequency':descriptor(HERE/'scripts/frequency_ila.tcl')},
           'xsa_embedded_bit':{'member':members[0],'configuration_payload_sha256':hashlib.sha256(external_payload).hexdigest(),'payload_matches_external_bit':True},
           'ltx_generated_from_same_routed_design':True,'not_deployed':True}
    (ART/'ARTIFACT_VALIDATION.json').write_text(json.dumps(value,indent=2)+'\n')
    (ART/'BIT_LTX_XSA_EXPORT_PASS').write_text(value['status']+'\n')
    print(json.dumps({'status':value['status'],'ilas':{n:{k:c[k] for k in ['uuid','physical_port_count','total_bits','hardware_named_probe_count']} for n,c in mapped.items()}}))
if __name__=='__main__':main()
