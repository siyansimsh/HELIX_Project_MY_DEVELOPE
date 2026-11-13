"""Same-run return fault/cancel cases; digital model events only."""
import copy,difflib
from .legacy_return import prepare as return_prepare
from .legacy_duplex import replace_once
from ..storage import atomic_bytes,atomic_json,descriptor,checked,load

MODES=['RX_QUEUE_FAULT_WITH_MAC_STALL','MAC_BAD_ON_HRT_TERM',
       'MAC_BAD_ON_HRT_START_LATE_TERM','C_CANCEL_ON_FIRST_DMA_BEAT',
       'C_CANCEL_AFTER_MAC_INPUT_LAST']

FAULT_DECLARATIONS=r'''
 reg inject_bad=0,injection_sent=0,cancel_sent=0,owner_notified=0,late_notified=0;
 reg c_admission_closed=0;
 reg [7:0] c_failure_bytes[0:15];
 reg pending_owner_event,pending_cancel_event,pending_late_event;
 reg raw_hrt_start,raw_hrt_term;integer scan_lane;
 integer first_start_cycle=0,first_term_cycle=0,injection_cycle=0,cancel_cycle=0,first_fault_cycle=0;
 reg [31:0] first_owner_fault=0;
 // Inspect the actual queued owner and XGMII, never a nearby timestamp.
 always @(negedge clk)begin
  inject_bad=0;raw_hrt_start=0;raw_hrt_term=0;
  if(resetn && return_path.owner.count!=0 && !return_path.owner.owners[return_path.owner.rd])begin
   for(scan_lane=0;scan_lane<8;scan_lane=scan_lane+1)if(x_txc[scan_lane])begin
    if(x_txd[scan_lane*8+:8]==8'hfb)raw_hrt_start=1;
    if(x_txd[scan_lane*8+:8]==8'hfd)raw_hrt_term=1;
   end
   if(!injection_sent && ((ID==1 && raw_hrt_term)||(ID==2 && raw_hrt_start)))begin
    inject_bad=1;injection_sent=1;injection_cycle=cycle+1;
   end
  end
 end
'''


def diff_file(root,name,origin,target):
    path=root/name
    atomic_bytes(path,''.join(difflib.unified_diff(origin.read_text().splitlines(True),
        target.read_text().splitlines(True),fromfile=str(origin),tofile=str(target))).encode())
    return descriptor(path)


def prepare(root):
    return_prepare(root);work=root/'work'
    # Preserve every preimage before deriving the new case namespaces.
    base=load(root/'LEGACY_INPUT.json');rows=[];limits=[]
    for case,base_index in enumerate([1,0,0,0,0]):
        row=copy.deepcopy(base['cases'][base_index]);row['case']=case;row['mode']=MODES[case]
        row['derived_base_case']=base_index
        for index,frame in enumerate(row['frames']):
            source=checked(frame['body']);target=root/f'fault_inputs/CASE_{case}_{index}.bin'
            atomic_bytes(target,source.read_bytes());frame['body']=descriptor(target)
        for key,target in [('stimulus',work/f'FAULT_BURST_{case}.hex'),('rf_payload',root/f'fault_inputs/RF_{case}.bin')]:
            atomic_bytes(target,checked(row[key]).read_bytes());row[key]=descriptor(target)
        limits.append(f'`define LEGACY_WORDS_{case} {len(checked(row["stimulus"]).read_text().splitlines())}')
        rows.append(row)
    limits+=['`define LEGACY_CASES 5','`define LEGACY_FOLLOWUP 1','`define LEGACY_SM_MODULE stream_manager_cdc_candidate']
    target=work/'FAULT_FIXTURE.vh';atomic_bytes(target,('\n'.join(limits)+'\n').encode())
    base['cases']=rows;base['limits']=descriptor(target);base['clocks_ns']['rf_by_case']=[9.4,4.069,4.069,4.069,4.069]
    atomic_json(root/'LEGACY_RETURN_FAULT_INPUTS.json',base)
    origin=root/'legacy_return_tb.sv';text=origin.read_text()
    text=replace_once(text,'`include "LEGACY_FIXTURE.vh"','`include "FAULT_FIXTURE.vh"')
    text=text.replace('legacy_return_tb','legacy_return_faults_tb')
    text=replace_once(text,'always #(ID==0?2.0345:4.7)','always #(ID==0?4.7:2.0345)')
    text=replace_once(text,'wire stress=ID==1;','wire stress=ID==0;')
    # HRE admission and completion-pending are deliberately separate lifetimes.
    text=replace_once(text,'reg c_hct_busy=0;','reg c_hct_busy=0;reg c_admission_closed=0;')
    extra=FAULT_DECLARATIONS.replace(' reg c_admission_closed=0;\n','')
    text=replace_once(text,' integer return_mac_file,hrt_dma_file;',extra+' integer return_mac_file,hrt_dma_file;')
    text=replace_once(text,'assign e_ready=!stress && !c_hct_busy && cycle%4!=0;',
                      'assign e_ready=!stress && !c_hct_busy && !c_admission_closed && cycle%4!=0;')
    text=replace_once(text,'wait(hrt_dma_valid || stress);','wait(stress?arp_tx_valid:hrt_dma_valid);')
    text=replace_once(text,'if(ID==0)for(reply_index=1;reply_index<=2;',
                      'if(ID!=0)for(reply_index=1;reply_index<=1;')
    text=replace_once(text,'.mac_bad_frame(mac_bad),','.mac_bad_frame(mac_bad || inject_bad),')
    text=replace_once(text,'kind==1?c_ps_bytes[i]:kind==4?c_tx_bytes[i]:c_hre_bytes[i]',
        'kind==1?c_ps_bytes[i]:(kind==4 || kind==7)?c_tx_bytes[i]:(kind==5 || kind==6)?c_failure_bytes[i]:c_hre_bytes[i]')
    text=replace_once(text,'   if(hrt_faults || ps_faults || rf_faults || owner_faults)$fatal(1,"return path fault");',r'''
   pending_owner_event=0;pending_cancel_event=0;pending_late_event=0;
   if(hrt_faults || ps_faults || rf_faults)$fatal(1,"unexpected serializer fault");
   if(owner_faults && !(ID==1 || ID==2))$fatal(1,"unexpected owner fault");
   if(raw_hrt_start && !first_start_cycle)first_start_cycle=cycle;
   if(raw_hrt_term && !first_term_cycle)first_term_cycle=cycle;
   if(owner_faults && !owner_notified)begin
    pending_owner_event=1;owner_notified=1;first_fault_cycle=cycle;first_owner_fault=owner_faults;
   end
   if(!cancel_sent && ((ID==3 && hrt_dma_valid && hrt_dma_ready)||(ID==4 && hrt_enqueued==1)))begin
    pending_cancel_event=1;cancel_sent=1;cancel_cycle=cycle;
   end
   if(ID==2 && owner_notified && raw_hrt_term && !late_notified)begin pending_late_event=1;late_notified=1;end
   for(c_lane=0;c_lane<16;c_lane=c_lane+1)c_failure_bytes[c_lane]=0;
   c_failure_bytes[0]=1;
   for(c_lane=0;c_lane<4;c_lane=c_lane+1)c_failure_bytes[8+c_lane]=owner_faults[c_lane*8+:8];
   c_failure_bytes[12]=ID;
   if(pending_owner_event || pending_cancel_event) c_admission_closed=1;
''')
    text=replace_once(text,'if(tx_held && (!tx_valid',
                      'if(!(owner_faults || inject_bad) && tx_held && (!tx_valid')
    text=replace_once(text,'   if(c_pending_fault)c_deliver(3,0);',r'''
   if(pending_owner_event)begin c_deliver(5,16);c_hct_busy=0;end
   if(pending_cancel_event)c_deliver(6,16);
   if(pending_late_event)begin
    for(c_lane=0;c_lane<8;c_lane=c_lane+1)c_tx_bytes[c_lane]=0;
    c_tx_bytes[0]=1;c_deliver(7,8);
   end
   if(c_pending_fault)begin c_admission_closed=1;c_deliver(3,0);end''')
    text=replace_once(text,'if(c_pending_hre)begin c_hct_busy=1;',
                      'if(c_pending_hre)begin c_hct_busy=1;c_admission_closed=1;')
    text=replace_once(text,'beats=ID==0?`LEGACY_WORDS_0:`LEGACY_WORDS_1;',
        'case(ID) 0:beats=`LEGACY_WORDS_0;1:beats=`LEGACY_WORDS_1;2:beats=`LEGACY_WORDS_2;3:beats=`LEGACY_WORDS_3;4:beats=`LEGACY_WORDS_4;endcase\n  ')
    text=replace_once(text,'"BURST_%0d.hex"','"FAULT_BURST_%0d.hex"')
    assert text.count('if(`LEGACY_FOLLOWUP)begin')==2
    text=text.replace('if(`LEGACY_FOLLOWUP)begin','if(`LEGACY_FOLLOWUP && ID!=1 && ID!=2)begin')
    old='  if(hrt_completed!=(stress?0:2)'
    start=text.index(old);end=text.index('  out=$fopen($sformatf("RETURN_TX_COUNTS_',start)
    text=text[:start]+r'''
  if(!c_admission_closed || c_hct_busy)$fatal(1,"fault/cancel actor not closed");
  if(ID==1 || ID==2)begin
   if(!injection_sent || !owner_notified || first_owner_fault!=2 || hrt_completed!=0 || hrt_enqueued!=1)$fatal(1,"fault wrongly credited HRT");
   if(ID==2 && (!late_notified || first_term_cycle<=first_fault_cycle))$fatal(1,"late TERM absent or unordered");
  end else begin
   if(hrt_completed!=(stress?0:1) || hrt_accepted!=hrt_completed || ps_accepted!=3 || ps_serialized!=3 || rf_accepted!=29 || rf_serialized!=29 || !hrt_idle || !other_idle || !ps_idle || !rf_idle)$fatal(1,"non-MAC-fault drain");
   if(!stress && (!cancel_sent || cancel_cycle>=first_term_cycle))$fatal(1,"cancel not before physical TERM");
  end
  out=$fopen($sformatf("RETURN_FAULT_COUNTS_%0d.json",ID),"w");
  $fdisplay(out,"{\"mode\":%0d,\"first_start\":%0d,\"first_term\":%0d,\"injection\":%0d,\"cancel\":%0d,\"first_fault\":%0d,\"first_owner_fault\":%0d,\"final_owner_fault\":%0d,\"hrt_enqueued\":%0d,\"hrt_completed\":%0d,\"admission_closed\":%0d,\"late_notified\":%0d}",ID,first_start_cycle,first_term_cycle,injection_cycle,cancel_cycle,first_fault_cycle,first_owner_fault,owner_faults,hrt_enqueued,hrt_completed,c_admission_closed,late_notified);$fclose(out);
'''+text[end:]
    text=replace_once(text,'wire [1:0] mailbox_done;','wire [4:0] mailbox_done;')
    text=replace_once(text,'for(genvar m=0;m<2;','for(genvar m=0;m<5;')
    target=root/'legacy_return_faults_tb.sv';atomic_bytes(target,text.encode())
    fixture_diff=diff_file(root,'RETURN_FAULT_FIXTURE.diff',origin,target)
    origin=root/'source_archive/tests/rtl/axi_mailbox_tb.sv'
    text=replace_once(origin.read_text(),'axm_fixture #(.ID(ID)) f(.*);','axm_fixture #(.ID(0)) f(.*);')
    target=root/'fault_axi_mailbox_tb.sv';atomic_bytes(target,text.encode())
    mailbox_diff=diff_file(root,'RETURN_FAULT_MAILBOX.diff',origin,target)
    origin=root/'source_archive/tests/legacy_return_fault_checks.py';target=root/'legacy_return_fault_checks.py'
    atomic_bytes(target,origin.read_bytes())
    atomic_json(root/'LEGACY_RETURN_FAULT_INPUT.json',dict(schema='HELIX_LEGACY_RETURN_FAULT_INPUT_V1',
        modes=MODES,base=descriptor(root/'LEGACY_RETURN_INPUT.json'),cases=descriptor(root/'LEGACY_RETURN_FAULT_INPUTS.json'),
        fixture=descriptor(root/'legacy_return_faults_tb.sv'),fixture_diff=fixture_diff,
        mailbox=descriptor(root/'fault_axi_mailbox_tb.sv'),mailbox_diff=mailbox_diff,driver=descriptor(target),
        mac_failure='CONSTRUCTED_BAD_FRAME_FEEDBACK_NOT_A_PHYSICAL_MAC_FAILURE',
        c_cancel='C_ACTOR_ONLY_ALREADY_SUBMITTED_HRT_DRAINS_NOT_RF_STOP',
        actual_firmware_or_dma_integrated=False,hardware_accessed=False))


def analyze(root):
    from .legacy_return_fault_analysis import analyze as analyze_faults
    return analyze_faults(root)
