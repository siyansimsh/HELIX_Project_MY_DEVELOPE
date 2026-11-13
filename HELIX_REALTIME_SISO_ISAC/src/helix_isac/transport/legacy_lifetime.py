"""Retained domain reset fence, full MAC/C lifecycle cases and guard units."""
import copy
from .legacy_assembly_behavior import prepare as behavior_prepare,difference
from .legacy_duplex import replace_once
from ..storage import PROJECT,atomic_bytes,atomic_json,descriptor,checked,load

LIFETIME_MONITOR=r'''
 wire lifetime_armed,lifetime_fatal,lifetime_valid,lifetime_core_resetn;wire [31:0] lifetime_faults;
 reg lifetime_notified=0,injection_sent=0;integer injection_cycle=0,fault_cycle=0;
 integer dma_beats=0;reg pending_lifetime_event;reg [7:0] c_lifetime_bytes[0:15];
 integer lifetime_wire_file;
 always @(negedge clk)begin:lifetime_injection
  integer lane;reg term;
  term=0;
  if(ID>=2 && !injection_sent && rf_allow)begin
   if(ID==2 && dma_beats>=1)begin rx_resetn=0;injection_sent=1;injection_cycle=cycle+1;end
   if(ID==3 && hrt_enqueued==1)begin rf_resetn=0;injection_sent=1;injection_cycle=cycle+1;end
   if(ID==4 && assembly.core.return_path.owner.count!=0 && !assembly.core.return_path.owner.owners[assembly.core.return_path.owner.rd])begin
    for(lane=0;lane<8;lane=lane+1)if(x_txc[lane] && x_txd[lane*8+:8]==8'hfd)term=1;
    if(term)begin resetn=0;injection_sent=1;injection_cycle=cycle+1;end
   end
  end
 end
 initial begin
  if(ID>=2)begin
   wait(injection_sent);repeat(8)@(negedge clk);
   if(ID==2)rx_resetn=1;else if(ID==3)rf_resetn=1;else resetn=1;
  end
 end
'''


def prepare(root):
    # Reuse generator code, not an old executed job. Its three already-complete
    # old reset probes remain skipped; this variant runs new guard units.
    prefix=PROJECT/'results/legacy_assembly_behavior_validation_001/RESET_PREFIX_QA.json'
    behavior_prepare(root,reset_probe_source=prefix);archive=root/'source_archive';work=root/'work'
    base=load(root/'LEGACY_INPUT.json');cases=[];limits=[]
    for case,index in enumerate([0,1,0,0,0]):
        row=copy.deepcopy(base['cases'][index]);row['case']=case;row['base_case']=index
        for ordinal,frame in enumerate(row['frames']):
            p=root/f'lifetime_inputs/CASE_{case}_{ordinal}.bin';atomic_bytes(p,checked(frame['body']).read_bytes());frame['body']=descriptor(p)
        for key,p in [('stimulus',work/f'LIFETIME_BURST_{case}.hex'),('rf_payload',root/f'lifetime_inputs/RF_{case}.bin')]:
            atomic_bytes(p,checked(row[key]).read_bytes());row[key]=descriptor(p)
        limits.append(f'`define LEGACY_WORDS_{case} {len(checked(row["stimulus"]).read_text().splitlines())}')
        cases.append(row)
    limits+=['`define LEGACY_CASES 5','`define LEGACY_FOLLOWUP 1','`define LEGACY_SM_MODULE stream_manager_cdc_candidate']
    limit=work/'LIFETIME_FIXTURE.vh';atomic_bytes(limit,('\n'.join(limits)+'\n').encode());base['cases']=cases;base['limits']=descriptor(limit)
    atomic_json(root/'LEGACY_LIFETIME_INPUTS.json',base)
    origin=root/'legacy_assembly_behavior_tb.sv';text=origin.read_text()
    text=replace_once(text,'`include "LEGACY_FIXTURE.vh"','`include "LIFETIME_FIXTURE.vh"')
    text=text.replace('legacy_assembly_behavior_tb','legacy_lifetime_tb')
    text=text.replace('assembly.','assembly.core.')
    text=replace_once(text,' legacy_return_assembly_candidate assembly(',LIFETIME_MONITOR+' legacy_lifetime_fenced_assembly assembly(')
    text=replace_once(text,'.selected_other(selected_other));',
        '.selected_other(selected_other),.lifetime_armed(lifetime_armed),.lifetime_faults(lifetime_faults),.lifetime_fatal(lifetime_fatal),.lifetime_valid(lifetime_valid),.lifetime_core_resetn(lifetime_core_resetn));')
    text=replace_once(text,'if(ID==0)for(reply_index=1;reply_index<=2;',
        'if(ID!=1)for(reply_index=1;reply_index<=(ID==0?2:1);')
    text=replace_once(text,'   for(j=0;j<12;j=j+1)begin','   if(ID>=2)wait(rf_allow);\n   for(j=0;j<12;j=j+1)begin')
    text=replace_once(text,'kind==1?c_ps_bytes[i]:kind==4?c_tx_bytes[i]:c_hre_bytes[i]',
        'kind==1?c_ps_bytes[i]:kind==4?c_tx_bytes[i]:kind==5?c_lifetime_bytes[i]:c_hre_bytes[i]')
    text=replace_once(text,'  if(resetn)begin\n   c_pending_fault=', '  if(resetn || lifetime_armed)begin\n   c_pending_fault=')
    text=replace_once(text,'   if(hrt_faults || ps_faults || rf_faults || owner_faults)$fatal(1,"return path fault");',r'''
   if(!lifetime_fatal && (hrt_faults || ps_faults || rf_faults || owner_faults))$fatal(1,"healthy lifetime datapath fault");
   $fdisplay(lifetime_wire_file,"%0d %0d %016h %02h",cycle,lifetime_fatal,x_txd,x_txc);
   if(hrt_dma_valid && hrt_dma_ready)dma_beats=dma_beats+1;
   pending_lifetime_event=lifetime_fatal && !lifetime_notified;
   if(pending_lifetime_event)begin
    lifetime_notified=1;fault_cycle=cycle;
    for(c_lane=0;c_lane<16;c_lane=c_lane+1)c_lifetime_bytes[c_lane]=0;
    c_lifetime_bytes[0]=1;
    for(c_lane=0;c_lane<4;c_lane=c_lane+1)c_lifetime_bytes[8+c_lane]=lifetime_faults[c_lane*8+:8];
    c_lifetime_bytes[12]=ID;
   end
''')
    for token in ['if(tx_held &&','if(return_hold &&','if(held_ps &&','if(held_e &&','if(held_rf &&']:
        text=replace_once(text,token,token.replace('if(','if(!lifetime_fatal && '))
    text=replace_once(text,'if(rx_over || rx_bad || rx_bad_fcs || rx_fifo_bad || mac_bad || mac_over || mac_under || ingress_fault || counter_fault || |errors)',
        'if(!lifetime_fatal && (rx_over || rx_bad || rx_bad_fcs || rx_fifo_bad || mac_bad || mac_over || mac_under || ingress_fault || counter_fault || |errors))')
    text=replace_once(text,'   if(c_pending_fault)c_deliver(3,0);',
        '   if(pending_lifetime_event)begin c_deliver(5,16);c_hct_busy=0;end\n   if(c_pending_fault)c_deliver(3,0);')
    text=replace_once(text,'beats=ID==0?`LEGACY_WORDS_0:`LEGACY_WORDS_1;',
        'case(ID) 0:beats=`LEGACY_WORDS_0;1:beats=`LEGACY_WORDS_1;2:beats=`LEGACY_WORDS_2;3:beats=`LEGACY_WORDS_3;4:beats=`LEGACY_WORDS_4;endcase\n  ')
    text=replace_once(text,'"BURST_%0d.hex"','"LIFETIME_BURST_%0d.hex"')
    assert text.count('if(`LEGACY_FOLLOWUP)begin')==2
    text=text.replace('if(`LEGACY_FOLLOWUP)begin','if(`LEGACY_FOLLOWUP && ID<2)begin')
    anchor='  return_mac_file=$fopen'
    text=replace_once(text,anchor,'  lifetime_wire_file=$fopen($sformatf("LIFETIME_WIRE_%0d.hex",ID),"w");\n'+anchor)
    old='  if(hrt_completed!=(stress?0:2)'
    a=text.index(old);b=text.index('  out=$fopen($sformatf("RETURN_TX_COUNTS_',a)
    healthy=text[a:b]
    text=text[:a]+'  if(ID<2)begin\n'+healthy+'  end else begin\n'+r'''
   if(!lifetime_fatal || lifetime_valid || lifetime_core_resetn || lifetime_faults!=(ID==2?2:ID==3?4:1) || !lifetime_notified || c_hct_busy || hrt_completed!=0)$fatal(1,"lifetime fence or C closure failed");
  end
  out=$fopen($sformatf("LIFETIME_COUNTS_%0d.json",ID),"w");
  $fdisplay(out,"{\"case\":%0d,\"flags\":%0d,\"fatal\":%0d,\"valid\":%0d,\"injection_cycle\":%0d,\"fault_cycle\":%0d,\"hrt_dma_beats\":%0d,\"hrt_enqueued\":%0d,\"hrt_completed\":%0d,\"core_owner_faults\":%0d}",ID,lifetime_faults,lifetime_fatal,lifetime_valid,injection_cycle,fault_cycle,dma_beats,hrt_enqueued,hrt_completed,owner_faults);$fclose(out);
  $fclose(lifetime_wire_file);
'''+text[b:]
    text=replace_once(text,'wire [1:0] mailbox_done;', 'wire [4:0] mailbox_done;wire [6:0] lifetime_unit_done;')
    text=replace_once(text,'for(genvar m=0;m<2;','for(genvar m=0;m<5;')
    anchor=' initial begin wait(&done && &mailbox_done && &reset_done);'
    text=replace_once(text,anchor,
        ' for(genvar l=0;l<7;l=l+1)begin:lifetime_units legacy_lifetime_unit #(.ID(l)) unit_test(lifetime_unit_done[l]);end\n'+
        ' initial begin wait(&done && &mailbox_done && &reset_done && &lifetime_unit_done);')
    target=root/'legacy_lifetime_tb.sv';atomic_bytes(target,text.encode());diff=difference(root,'LIFETIME_FIXTURE.diff',origin,target)
    driver=root/'legacy_lifetime_checks.py';atomic_bytes(driver,(archive/'tests/legacy_lifetime_checks.py').read_bytes())
    atomic_json(root/'LEGACY_LIFETIME_INPUT.json',dict(schema='HELIX_LEGACY_LIFETIME_INPUT_V1',
        base=descriptor(root/'LEGACY_ASSEMBLY_BEHAVIOR_INPUT.json'),cases=descriptor(root/'LEGACY_LIFETIME_INPUTS.json'),fixture=descriptor(target),fixture_diff=diff,
        driver=descriptor(driver),wrapper=descriptor(archive/'src/helix_isac/transport/rtl/legacy_lifetime_fenced_assembly.sv'),
        guard=descriptor(archive/'src/helix_isac/transport/rtl/legacy_reset_lifetime.sv'),units=descriptor(archive/'tests/rtl/legacy_lifetime_units.sv'),
        expected_lifetime_causes=[0,0,2,4,1],cold_reuse_of_old_reset_probes=True,new_old_reset_probes_executed=False,
        scope='five new fenced full MAC/C cases and seven new guard units; digital fault abort, actual DMA quiescence and RF_STOP unqualified',hardware_accessed=False))


def analyze(root):
    from .legacy_lifetime_analysis import analyze as analyze_lifetime
    return analyze_lifetime(root)
