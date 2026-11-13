"""Same-execution mixed MAC/SM streams, event delivery and a live C actor."""
import difflib
from .legacy_duplex import prepare as duplex_prepare,analyze as duplex_analyze,replace_once
from ..storage import atomic_bytes,atomic_json,descriptor,load,checked

EVENT_SUPPORT=r'''
 integer c_sequence=0,c_ps_length=0,c_hre_length=0,c_lane,c_file,c_scan,c_rid,c_rseq,c_kind,c_ok;
 integer c_model_cycle,c_ps_done,c_hre_done;
 reg c_pending_fault,c_pending_ps,c_pending_hre;
 reg [31:0] c_fault_mask;reg [63:0] c_enqueued,c_completed,c_dropped;
 reg [7:0] c_ps_bytes[0:127],c_hre_bytes[0:127];
 task c_wait_start;integer file;begin
  clock_on=0;
  forever begin
   file=$fopen($sformatf("C_START_%0d.ready",ID),"r");
   if(file)begin $fclose(file);break;end
   file=$fopen("BRIDGE_EXIT","r");if(file)$fatal(1,"C start interrupted");
   #1000;
  end
  clock_on=1;
 end endtask
 task c_deliver(input integer kind,input integer length);integer file,i;begin
  // Pause all three LEGACY model clocks while C receives this immutable event.
  // The independent AXM mailbox model can run for real backend callbacks.
  clock_on=0;c_sequence=c_sequence+1;
  file=$fopen($sformatf("C_PAYLOAD_%0d_%06d.hex",ID,c_sequence),"w");
  for(i=0;i<length;i=i+1)$fdisplay(file,"%02h",kind==1?c_ps_bytes[i]:c_hre_bytes[i]);$fclose(file);
  file=$fopen($sformatf("C_EVENT_%0d_%06d.hex",ID,c_sequence),"w");
  $fdisplay(file,"%08h %08h %08h %08h %08h %08h %016h %016h %016h",ID,c_sequence,kind,c_model_cycle,length,
    c_fault_mask,c_enqueued,c_completed,c_dropped);$fclose(file);
  file=$fopen($sformatf("C_EVENT_%0d_%06d.ready",ID,c_sequence),"w");$fclose(file);
  forever begin
   file=$fopen($sformatf("C_ACK_%0d_%06d.hex",ID,c_sequence),"r");
   if(file)begin
    c_scan=$fscanf(file,"%h %h %h %h",c_rid,c_rseq,c_kind,c_ok);$fclose(file);
    if(c_scan!=4 || c_rid!=ID || c_rseq!=c_sequence || c_kind!=kind || c_ok!=1)$fatal(1,"C event identity or delivery failed");
    break;
   end
   file=$fopen("BRIDGE_EXIT","r");if(file)$fatal(1,"C delivery interrupted");
   #1000;
  end
  clock_on=1;
 end endtask
'''


def prepare(root):
    duplex_prepare(root);origin=root/'legacy_duplex_tb.sv';text=origin.read_text()
    text=replace_once(text,'module legacy_duplex_tb;','module legacy_control_tb;')
    text=replace_once(text,'RESULT PASS legacy_duplex_tb','RESULT PASS legacy_control_tb')
    text=replace_once(text,' reg clk=0,rx_clk=0,rf_clk=0,resetn=0;',' reg clk=0,rx_clk=0,rf_clk=0,resetn=0;reg clock_on=1;')
    text=replace_once(text,' reg old_fault=0;integer i;',' reg old_fault=0;integer i;\n'+EVENT_SUPPORT)
    text=replace_once(text,'always #3.2 clk=~clk;','always #3.2 if(clock_on)clk=~clk;')
    text=replace_once(text,'forever #3.2 rx_clk=~rx_clk;','forever #3.2 if(clock_on)rx_clk=~rx_clk;')
    text=replace_once(text,'always #(ID==0?2.0345:4.7) rf_clk=~rf_clk;','always #(ID==0?2.0345:4.7) if(clock_on)rf_clk=~rf_clk;')
    anchor='  if(resetn)begin\n   if(rx_over'
    text=replace_once(text,anchor,'''  if(resetn)begin
   c_pending_fault=endpoint_fault && !old_fault;c_pending_ps=0;c_pending_hre=0;
   c_model_cycle=cycle;c_fault_mask={29'd0,counter_fault,ingress_fault,route_fault};
   c_enqueued=route_enqueued;c_completed=route_completed;c_dropped=route_dropped;
   if(rx_over''')
    anchor='   if(ps_valid&&ps_ready)begin $fdisplay'
    replacement='''   if(ps_valid&&ps_ready)begin
    if(ps_user || $isunknown({ps_keep,ps_last}))$fatal(1,"C PS sidebands");
    for(c_lane=0;c_lane<8;c_lane=c_lane+1)if(ps_keep[c_lane])begin
     if(c_ps_length>=127)$fatal(1,"C PS input bound");
     c_ps_bytes[c_ps_length]=ps_data[c_lane*8+:8];c_ps_length=c_ps_length+1;
    end
    if(ps_last)begin c_pending_ps=1;c_ps_done=c_ps_length;c_ps_length=0;end
   end
'''
    text=replace_once(text,anchor,replacement+anchor)
    anchor='   if(e_valid&&e_ready)$fdisplay'
    replacement='''   if(e_valid&&e_ready)begin
    if(e_keep!==255)$fatal(1,"C HRE keep");
    for(c_lane=0;c_lane<8;c_lane=c_lane+1)begin
     if(c_hre_length>=96)$fatal(1,"C HRE length bound");
     c_hre_bytes[c_hre_length]=e_data[c_lane*8+:8];c_hre_length=c_hre_length+1;
    end
    if(e_last)begin
     if(c_hre_length!=96)$fatal(1,"C HRE frame length");
     c_pending_hre=1;c_hre_done=c_hre_length;c_hre_length=0;
    end
   end
'''
    text=replace_once(text,anchor,replacement+anchor)
    # Complete every sampled transfer/hold check before a task yields time.
    # Otherwise NBA updates during file IPC can change what the monitor logs.
    anchor='   held_e=e_valid&&!e_ready;e_word={e_last,e_keep,e_data};'
    text=replace_once(text,anchor,anchor+'''
   if(c_pending_fault)c_deliver(3,0);
   if(c_pending_ps)c_deliver(1,c_ps_done);
   if(c_pending_hre)c_deliver(2,c_hre_done);
''')
    anchor='repeat(64)@(negedge clk);resetn=1;repeat(32)@(negedge clk);'
    text=replace_once(text,anchor,anchor+'c_wait_start();')
    text=replace_once(text,'done=1;','c_file=$fopen($sformatf("C_DONE_%0d.ready",ID),"w");$fclose(c_file);done=1;')
    start=text.index(' initial begin #2000000;');end=text.index('\nendmodule',start)
    text=text[:start]+''' initial begin repeat(400000)@(posedge clk);if(!done)$fatal(1,"legacy C model cycle bound");end'''+text[end:]
    text=replace_once(text,' wire [`LEGACY_CASES-1:0] done;',
        ' wire [`LEGACY_CASES-1:0] done;wire [1:0] mailbox_done;\n for(genvar m=0;m<2;m=m+1)begin:mailboxes axm_bridge #(.ID(m)) backend(mailbox_done[m]);end')
    text=replace_once(text,'wait(&done);','wait(&done && &mailbox_done);')
    target=root/'legacy_control_tb.sv';atomic_bytes(target,text.encode())
    diff=''.join(difflib.unified_diff(origin.read_text().splitlines(True),text.splitlines(True),fromfile=str(origin),tofile=str(target)))
    atomic_bytes(root/'CONTROL_FIXTURE.diff',diff.encode())
    atomic_json(root/'LEGACY_CONTROL_INPUT.json',dict(schema='HELIX_LEGACY_CONTROL_INPUT_V1',duplex=descriptor(root/'DUPLEX_INPUT.json'),
        original=descriptor(origin),generated=descriptor(target),diff=descriptor(root/'CONTROL_FIXTURE.diff'),
        event_kinds=dict(PS=1,HRE=2,ROUTER_FAULT=3),event_identity='case plus monotonic event sequence, kind, model cycle, exact byte length',
        legacy_model_clocks_pause_during_event_ipc=True,independent_axi_mailbox_models=True,
        case0='first HRE produces pending HRT; second denied without TX completion',case1='HRE sink blocked, router queue fault delivered before C acknowledgement',
        actual_firmware_or_dma_integrated=False,hardware_accessed=False))


def analyze(root):
    duplex_analyze(root);native=load(root/'LEGACY_CONTROL_NATIVE_QA.json');base=load(root/'LEGACY_DUPLEX_QA.json')
    upload=load(checked(base['upload_qa']));rows=native['cases'];assert len(rows)==2
    assert [r['ps_consumers']for r in rows]==[3,3]and [r['fault_notifications']for r in rows]==[0,1]
    assert [r['hre_events']for r in rows]==[2,0]and [r['packed_hrt']for r in rows]==[1,0]
    assert rows[0]['final']==dict(faulted=1,pending=1,sequence=1)
    assert rows[1]['final']==dict(faulted=1,pending=0,sequence=0)
    assert rows[1]['ps_after_fault']>=1 and rows[1]['post_fault_rejected_without_io']
    assert [len(r['mailbox_requests'])for r in rows]==[101,26]
    mb=[load(root/f'work/MB_{i}_COUNTS.json')for i in range(2)]
    assert [(r['aw'],r['w'],r['b'],r['accepted'])for r in mb]==[(1,1,1,1),(0,0,0,0)]
    assert all(not r['front_faults']and not r['engine_faults']for r in mb)
    assert all(r['counts']['rf_inputs']==r['counts']['rf_outputs']==1553 for r in upload['cases'])
    for case in rows:
        for event in case['events']:
            for key in ['event','payload_words','ack']:checked(event[key])
    atomic_json(root/'LEGACY_CONTROL_QA.json',dict(schema='HELIX_LEGACY_CONTROL_QA_V1',status='PASS_SAME_RUN_MAC_ASCII_AND_C_ROUTER_FAULT',
        input=descriptor(root/'LEGACY_CONTROL_INPUT.json'),legacy_stream_qa=descriptor(root/'LEGACY_DUPLEX_QA.json'),
        native_qa=descriptor(root/'LEGACY_CONTROL_NATIVE_QA.json'),mailbox_counts=mb,
        mailbox_count_files=[descriptor(root/f'work/MB_{i}_COUNTS.json')for i in range(2)],
        fresh_ps_payloads=6,fresh_hre_events=2,router_fault_notifications=1,fresh_hrt_packings=1,
        explicit_hrt_tx_completions=0,pending_hrt_preserved=True,post_fault_ps_continuation=True,
        actual_c_actor_executed=True,actual_ascii_candidate_executed=True,actual_router_fault_delivery_bound='OFFLINE_MODEL_EVENT_IPC_ONLY',
        original_readreg_body_uses_host_stubs=True,actual_firmware_or_dma_integrated=False,
        actual_hrt_return_network_integrated=False,constructed_return_not_adc_or_decoder=True,continuous_throughput_qualified=False,
        saved_mailbox_or_ps_replay=False,full_fft_included=False,register_only_fcg1_target_executed=True,
        new_fft_runs=0,new_cb_tb_crc_evaluations=0,new_synthesis_runs=0,p3_dcp_opened=False,
        physical_clock_reset_timing_or_25ms_qualified=False,hardware_accessed=False,rf_operations=0))
