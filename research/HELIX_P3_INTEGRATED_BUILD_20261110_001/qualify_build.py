#!/usr/bin/env python3
"""Qualify this isolated implementation against its pinned dual-ILA parent."""
from __future__ import annotations
import collections
import importlib.util
import json
import re
from pathlib import Path

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'HELIX_RX72_PSS_RESET_UNCACHED_BUILD_001'
ORIGINAL=HERE.parent/'HELIX_OFDM_LIVE_INPUT_REPLAY_001'
BUILD=HERE/'build'
REC=HERE/'receipts'

def load(path):
    spec=importlib.util.spec_from_file_location(path.stem, path)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod

helpers=load(ORIGINAL/'qualify_build.py')
sha=helpers.sha
facts=helpers.facts

def cdc(path):
    text=path.read_text(errors='replace')
    summary={m[0]:{'severity':m[1],'count':int(m[2])} for m in re.findall(r'^(CDC-\d+)\s+(Critical|Warning|Info)\s+(\d+)\s+.+$',text,re.M)}
    rows=[]
    source=dest=None
    for line in text.splitlines():
        if line.startswith('Source Clock: '): source=line.split(': ',1)[1]
        if line.startswith('Destination Clock: '): dest=line.split(': ',1)[1]
        if not re.match(r'^\s*\d+\s+CDC-\d+\s+',line):continue
        cols=re.split(r'\s{2,}',line.strip())
        assert len(cols)==8,(path,cols)
        _,rule,severity,description,depth,exception,src,dst=cols
        rows.append((rule,severity,source,dest,description,depth,exception,src,dst))
    count=collections.Counter(row[0] for row in rows)
    assert dict(count)=={key:value['count'] for key,value in summary.items()},(count,summary)
    return summary,rows

def resource(path):
    text=path.read_text(errors='replace')
    return {key:helpers.scalar_utilization(text,name) for key,name in {
        'clb_luts':'CLB LUTs','clb_registers':'CLB Registers',
        'block_ram_tiles':'Block RAM Tile','uram':'URAM','dsps':'DSPs'}.items()}

def main():
    assert (BUILD/'BUILD_EXECUTION_COMPLETE').is_file(),'route completion gate missing'
    b=facts(BUILD/'BUILD_FACTS.tsv')
    assert b['VIVADO_VERSION']=='2022.2'
    assert b['OFDM_IDLE_CONDITION_CHANGED']=='0' and b['P3_TX_PRELOAD_AND_STATUS_INTEGRATED']=='1'
    for key in ['FIRMWARE_MODIFIED','FUNCTIONAL_BD_REGENERATED','EVENT_ORIGIN_OBSERVER_INCLUDED']:
        assert b[key]=='0',key
    assert b['OTHER_FUNCTIONAL_RTL_CHANGES']=='1' and b['PSS_CANDIDATE_002_INCLUDED']=='1'
    assert b['OFDM_CORE_SOURCE_SHA256']=='3ce217e82ea76557950335e2ce6cd2f1b3470f246508c6eecfe1ae1ccfeb31e0'
    assert b['NEW_FUNCTIONAL_SYNTH_DCP_SHA256']==sha(Path(b['NEW_FUNCTIONAL_SYNTH_DCP']))
    t=helpers.timing_summary((BUILD/'route_timing_summary.rpt').read_text(errors='replace'))
    pt=helpers.timing_summary((PARENT/'build/route_timing_summary.rpt').read_text(errors='replace'))
    for key in ['wns_ns','whs_ns','wpws_ns']:assert t[key]>=0,(key,t[key])
    for key in ['setup_failing_endpoints','hold_failing_endpoints','pulse_width_failing_endpoints']:assert t[key]==0,(key,t[key])
    for key in ['NEGATIVE_SETUP_PATHS','NEGATIVE_HOLD_PATHS']:assert b[key]=='0',key
    text=(BUILD/'route_check_timing.rpt').read_text(errors='replace')
    checks={key:int(value) for key,value in re.findall(r'checking ([a-z_]+) \((\d+)\)',text)}
    ptext=(PARENT/'build/route_check_timing.rpt').read_text(errors='replace')
    pchecks={key:int(value) for key,value in re.findall(r'checking ([a-z_]+) \((\d+)\)',ptext)}
    assert checks==pchecks,(checks,pchecks)
    assert checks['no_output_delay']==2
    assert 'GPIO_0_tri_o[0]' in text and 'GPIO_0_tri_o[1]' in text
    assert all(value==0 for key,value in checks.items() if key!='no_output_delay'),checks
    route=(BUILD/'route_status.rpt').read_text(errors='replace')
    nets={key:int(re.search(pattern,route).group(1)) for key,pattern in {
        'routable':r'# of routable nets.*?:\s*(\d+)',
        'fully_routed':r'# of fully routed nets.*?:\s*(\d+)',
        'routing_errors':r'# of nets with routing errors.*?:\s*(\d+)'}.items()}
    assert nets['routable']==nets['fully_routed'] and nets['routing_errors']==0,nets
    drc=(BUILD/'route_drc.rpt').read_text(errors='replace')
    assert not re.findall(r'^\|\s*[^|]+\|\s*(Error|Critical Warning)\s*\|',drc,re.M),'blocking DRC'
    def drc_summary(text):
        return {rule:{'severity':severity,'count':int(count)} for rule,severity,count in re.findall(r'^\|\s*([A-Z][A-Z0-9]+-\d+)\s*\|\s*(Warning|Advisory|Error|Critical Warning)\s*\|.*?\|\s*(\d+)\s*\|$',text,re.M)}
    drc_rows=drc_summary(drc);parent_drc_rows=drc_summary((PARENT/'build/route_drc.rpt').read_text(errors='replace'))
    assert drc_rows and parent_drc_rows
    drc_comparison={'candidate':drc_rows,'parent':parent_drc_rows,'count_delta':{key:drc_rows.get(key,{'count':0})['count']-parent_drc_rows.get(key,{'count':0})['count'] for key in sorted(set(drc_rows)|set(parent_drc_rows))}}
    (REC/'DRC_COMPARISON.json').write_text(json.dumps(drc_comparison,indent=2)+'\n')
    for key in ['POST_ROUTE_CDR_OVERRIDES','POST_ROUTE_WAIVERS']:assert b[key]=='0',key
    c,rows=cdc(BUILD/'route_cdc.rpt');pc,prows=cdc(PARENT/'build/route_cdc.rpt')
    # Same FIFO primitive; BD wrapper deliberately retains U0 (old buffer used inst).
    prows=[tuple(v.replace('/tx_buffer_top_0/inst/uut/','/tx_buffer_top_0/U0/uut/') if isinstance(v,str) else v for v in row) for row in prows]
    added=sorted(set(rows)-set(prows));removed=sorted(set(prows)-set(rows))
    cdc_comparison={'summary':c,'parent_summary':pc,'added':added,'removed':removed,
                    'matching_compares':['rule','severity','source_clock','destination_clock','description','depth','exception','source_pin','destination_pin'],
                    'existing_critical_findings':[r for r in rows if r[1]=='Critical']}
    (REC/'CDC_COMPARISON.json').write_text(json.dumps(cdc_comparison,indent=2)+'\n')
    assert not [r for r in added if r[1] in ('Critical','Warning')],'new unsafe CDC endpoints; inspect CDC_COMPARISON.json'
    assert all('/p3_events/' in r[-1] or '/p3_events/' in r[-2] for r in added),'unexpected added CDC scope'
    report=(BUILD/'route_debug_core.rpt').read_text(errors='replace')
    cfg={}
    for name,depth,width,ports,qualified in [('u_ila_ofdm_input',131072,98,19,False),('u_ila_rx72_s02s03',16384,80,12,True)]:
        assert f'{name}: (labtools_ila_v6, implemented, inserted)' in report
        section=helpers.core_section(report,name)
        assert helpers.parameter(section,'C_DATA_DEPTH')==str(depth)
        assert helpers.parameter(section,'C_EN_STRG_QUAL').lower()==str(qualified).lower()
        assert helpers.parameter(section,'C_INPUT_PIPE_STAGES')=='1'
        assert helpers.parameter(section,'ALL_PROBE_SAME_MU_CNT')=='2'
        cfg[name]={'depth':depth,'width':width,'physical_ports':ports,'storage_qualification':qualified,'pipeline_stages':1,'match_units':2}
    total=resource(BUILD/'route_utilization.rpt');parent=resource(PARENT/'build/route_utilization.rpt')
    assert total['block_ram_tiles']==parent['block_ram_tiles']==857.5
    assert total['uram']==parent['uram'] and total['dsps']==parent['dsps']
    hierarchy=(BUILD/'route_utilization_hierarchical.rpt').read_text(errors='replace')
    for name in cfg:cfg[name]['resources']=helpers.utilization_row(hierarchy,name)
    result={'status':'P3_INTEGRATED_PHYSICAL_QUALIFICATION_PASS','timing':t,'parent_timing':pt,
            'constraint_coverage':checks,'known_unconstrained_gpio_outputs':['GPIO_0_tri_o[0]','GPIO_0_tri_o[1]'],
            'route':nets,'blocking_drc':0,'waivers':0,'clock_dedicated_route_overrides':0,
            'cdc':cdc_comparison,'drc_comparison':drc_comparison,'total_resources':total,'parent_resources':parent,
            'resource_delta':{key:total[key]-parent[key] for key in total},'debug':cfg,
            'identities':{'functional_synth_dcp':sha(Path(b['NEW_FUNCTIONAL_SYNTH_DCP'])),'routed_dcp':sha(BUILD/'candidate_routed.dcp')},
            'scope':['NOT_DEPLOYED','LIVE_EFFECT_UNVERIFIED','NO_BOARD','NO_RF']}
    (REC/'BUILD_QUALIFICATION.json').write_text(json.dumps(result,indent=2)+'\n')
    (REC/'BUILD_QUALIFICATION_PASS').write_text(result['status']+'\n')
    print(json.dumps({key:result[key] for key in ['status','timing','total_resources','resource_delta']}))
if __name__=='__main__': main()
