"""Same-run return TX and C completion, reusing the mixed legacy/C fixture."""
import difflib,zlib
from .legacy_control import prepare as control_prepare
from .legacy_duplex import replace_once,analyze as duplex_analyze
from .shared_control_rx import udp_body
from .control_rx_ingress import xgmii
from .register_rpc import WIRE
from ..storage import atomic_bytes,atomic_json,descriptor,checked,load

RETURN_DECLARATIONS=r'''
 reg c_hct_busy=0,c_pending_tx=0;
 reg [7:0] c_tx_bytes[0:7];reg [63:0] c_seen_tx=0;
 reg [63:0] hrt_dma_data=0;reg hrt_dma_valid=0,hrt_dma_last=0;wire hrt_dma_ready;
 reg [31:0] ps_reply_data=0;reg ps_reply_valid=0;wire ps_reply_ready;
 wire [63:0] arp_tx_data;wire [7:0] arp_tx_keep;wire arp_tx_valid,arp_tx_last,arp_tx_user,arp_tx_ready;
 wire [63:0] hrt_accepted,hrt_submitted,hrt_serialized,hrt_enqueued,hrt_completed,other_enqueued,other_completed;
 wire [63:0] ps_accepted,ps_serialized,rf_accepted,rf_serialized;
 wire [31:0] hrt_faults,ps_faults,rf_faults,owner_faults;
 wire hrt_idle,other_idle,ps_idle,rf_idle,selected_other,mac_tx_ready;
 reg tx_allow=0;integer tx_hold_cycles=0;reg tx_held=0;reg [73:0] tx_held_word;
 integer return_mac_file,hrt_dma_file;
 assign tx_ready=mac_tx_ready && tx_allow;
 initial begin wait(resetn);wait(hrt_dma_valid || stress);repeat(80)@(negedge clk);tx_allow=1;end
 task automatic return_wait_file(input string path);integer file;begin
  forever begin
   file=$fopen(path,"r");if(file)begin $fclose(file);break;end
   file=$fopen("BRIDGE_EXIT","r");if(file)$fatal(1,"return source interrupted");
   #1000;
  end
 end endtask
 initial begin:hrt_sender
  reg [63:0] words[0:11];integer reply_index,j;
  if(ID==0)for(reply_index=1;reply_index<=2;reply_index=reply_index+1)begin
   return_wait_file($sformatf("C_HRT_%0d_%0d.ready",ID,reply_index));
   $readmemh($sformatf("C_HRT_%0d_%0d.hex",ID,reply_index),words,0,11);
   for(j=0;j<12;j=j+1)begin
    @(negedge clk);hrt_dma_data=words[j];hrt_dma_last=j==11;hrt_dma_valid=1;
    do @(posedge clk);while(hrt_dma_ready!==1'b1);
    @(negedge clk);hrt_dma_valid=0;hrt_dma_last=0;
   end
  end
 end
 initial begin:ps_sender
  integer index,file,scan;reg [31:0] reply;
  for(index=0;index<3;index=index+1)begin
   return_wait_file($sformatf("C_PS_REPLY_%0d_%0d.ready",ID,index));
   file=$fopen($sformatf("C_PS_REPLY_%0d_%0d.hex",ID,index),"r");scan=$fscanf(file,"%h",reply);$fclose(file);
   if(scan!=1)$fatal(1,"PS reply file geometry");
   @(negedge clk);ps_reply_data=reply;ps_reply_valid=1;
   do @(posedge clk);while(ps_reply_ready!==1'b1);
   @(negedge clk);ps_reply_valid=0;
  end
 end
'''

RETURN_INSTANCE=r'''
 legacy_return_mac_candidate return_path(
  .clk(clk),.resetn(resetn),.hrt_data(hrt_dma_data),.hrt_keep(8'hff),.hrt_valid(hrt_dma_valid),.hrt_last(hrt_dma_last),.hrt_ready(hrt_dma_ready),
  .arp_data(arp_tx_data),.arp_keep(arp_tx_keep),.arp_valid(arp_tx_valid),.arp_last(arp_tx_last),.arp_user(arp_tx_user),.arp_ready(arp_tx_ready),
  .ps_reply(ps_reply_data),.ps_valid(ps_reply_valid),.ps_ready(ps_reply_ready),
  .rf_data(return_output_data),.rf_valid(return_output_valid && return_allow),.rf_last(return_output_last),.rf_ready(rf_return_ready),
  .m_data(tx_data),.m_keep(tx_keep),.m_valid(tx_valid),.m_last(tx_last),.m_user(tx_user),.m_ready(tx_ready),
  .xgmii_data(x_txd),.xgmii_ctrl(x_txc),.mac_bad_frame(mac_bad),.mac_overflow(mac_over),.mac_underflow(mac_under),
  .hrt_accepted(hrt_accepted),.hrt_submitted(hrt_submitted),.hrt_serialized(hrt_serialized),.hrt_enqueued(hrt_enqueued),.hrt_completed(hrt_completed),
  .other_enqueued(other_enqueued),.other_completed(other_completed),.ps_accepted(ps_accepted),.ps_serialized(ps_serialized),.rf_accepted(rf_accepted),.rf_serialized(rf_serialized),
  .hrt_faults(hrt_faults),.ps_faults(ps_faults),.rf_faults(rf_faults),.mac_faults(owner_faults),
  .hrt_idle(hrt_idle),.other_idle(other_idle),.ps_idle(ps_idle),.rf_idle(rf_idle),.selected_other(selected_other));
'''


def prepare(root):
    control_prepare(root);archive=root/'source_archive';work=root/'work'
    binding=load(root/'LEGACY_INPUT.json');changes=[]
    for case in binding['cases']:
        stimulus=[];transaction=0
        for item in case['frames']:
            path=checked(item['body']);body=path.read_bytes()
            if item['kind']=='CONTROL':
                backup=root/'input_control_before'/path.name;atomic_bytes(backup,body);before=descriptor(backup)
                fields=list(WIRE.unpack(body[42:]));transaction+=1;fields[5]=transaction
                body=udp_body(WIRE.pack(*fields),10000);atomic_bytes(path,body);item['body']=descriptor(path)
                changes.append(dict(before=before,after=item['body'],transaction=transaction))
            encoded=xgmii(body+zlib.crc32(body).to_bytes(4,'little'));begin=len(stimulus)
            stimulus.extend(encoded[1:-4]);stimulus.extend(encoded[-2:])
            assert begin==item['first_stimulus_word']and len(stimulus)-3==item['last_stimulus_word']
        path=checked(case['stimulus']);atomic_bytes(path,''.join(f'{ctrl:02x}{data:016x}\n'for data,ctrl in stimulus).encode());case['stimulus']=descriptor(path)
    atomic_json(root/'LEGACY_INPUT.json',binding)
    # These two preparation bindings now point to the updated fresh stimulus.
    d=load(root/'DUPLEX_INPUT.json');d['upload_input']=descriptor(root/'LEGACY_INPUT.json');atomic_json(root/'DUPLEX_INPUT.json',d)
    c=load(root/'LEGACY_CONTROL_INPUT.json');c['duplex']=descriptor(root/'DUPLEX_INPUT.json');atomic_json(root/'LEGACY_CONTROL_INPUT.json',c)
    from .control_reply import stage_reply_egress
    glue=stage_reply_egress(root);source=checked(glue['generated']);ps=source.read_text()
    ps=replace_once(ps,'module control_reply_eth_egress #(','module legacy_ps_eth_egress #(')
    old="if(s_keep!=8'hff)current_error=current_error|F_KEEP;"
    new="if((!s_last && s_keep!=8'hff) || (s_last && (s_keep==0 || (s_keep & (s_keep+8'd1))!=0)))current_error=current_error|F_KEEP;"
    ps=replace_once(ps,old,new);ps_path=root/'legacy_ps_eth_egress.sv';atomic_bytes(ps_path,ps.encode())
    atomic_bytes(root/'PS_PARTIAL_LAST.diff',''.join(difflib.unified_diff(source.read_text().splitlines(True),ps.splitlines(True),fromfile=str(source),tofile=str(ps_path))).encode())
    origin=root/'legacy_control_tb.sv';text=origin.read_text()
    text=replace_once(text,'module legacy_control_tb;','module legacy_return_tb;')
    text=replace_once(text,'RESULT PASS legacy_control_tb','RESULT PASS legacy_return_tb')
    # Declarations precede assignments/instances; SV tools reject forward refs.
    anchor=' eth_mac_10g_fifo #('
    text=replace_once(text,anchor,RETURN_DECLARATIONS+RETURN_INSTANCE+anchor)
    text=replace_once(text,'assign e_ready=!stress && cycle%4!=0;','assign e_ready=!stress && !c_hct_busy && cycle%4!=0;')
    # c_hct_busy is read by e_ready above the main instance block.
    text=replace_once(text,'reg clock_on=1;','reg clock_on=1;reg c_hct_busy=0;')
    text=replace_once(text,'wire return_input_ready,return_output_valid,return_output_last,return_output_user;',
        'wire return_input_ready,return_output_valid,return_output_last,return_output_user,rf_return_ready;')
    text=replace_once(text,' reg c_hct_busy=0,c_pending_tx=0;',' reg c_pending_tx=0;')
    text=replace_once(text,'.tx_axis_tvalid(tx_valid),.tx_axis_tready(tx_ready)',
        '.tx_axis_tvalid(tx_valid && tx_allow),.tx_axis_tready(mac_tx_ready)')
    anchor='.mac_tx_axis_tdata(tx_data),.mac_tx_axis_tkeep(tx_keep),.mac_tx_axis_tvalid(tx_valid),.mac_tx_axis_tready(tx_ready),.mac_tx_axis_tlast(tx_last),.mac_tx_axis_tuser(tx_user),'
    text=replace_once(text,anchor,'.mac_tx_axis_tdata(arp_tx_data),.mac_tx_axis_tkeep(arp_tx_keep),.mac_tx_axis_tvalid(arp_tx_valid),.mac_tx_axis_tready(arp_tx_ready),.mac_tx_axis_tlast(arp_tx_last),.mac_tx_axis_tuser(arp_tx_user),')
    text=replace_once(text,'always @(negedge clk)return_ready=return_allow && cycle%9!=0;','always @* return_ready=return_allow && rf_return_ready;')
    text=replace_once(text,'kind==1?c_ps_bytes[i]:c_hre_bytes[i]','kind==1?c_ps_bytes[i]:kind==4?c_tx_bytes[i]:c_hre_bytes[i]')
    text=replace_once(text,'if(c_pending_hre)c_deliver(2,c_hre_done);','if(c_pending_hre)begin c_hct_busy=1;c_deliver(2,c_hre_done);end\n   if(c_pending_tx)begin c_deliver(4,8);c_hct_busy=0;end')
    anchor='   c_pending_fault=endpoint_fault && !old_fault;c_pending_ps=0;c_pending_hre=0;'
    text=replace_once(text,anchor,anchor+r'''
   if(hrt_faults || ps_faults || rf_faults || owner_faults)$fatal(1,"return path fault");
   if(tx_held && (!tx_valid || {tx_user,tx_last,tx_keep,tx_data}!==tx_held_word))$fatal(1,"return TX held word changed");
   tx_held=tx_valid&&!tx_ready;tx_held_word={tx_user,tx_last,tx_keep,tx_data};if(tx_held)tx_hold_cycles=tx_hold_cycles+1;
   if(tx_valid&&tx_ready)$fdisplay(return_mac_file,"%0d %0d %016h %02h %1h %1h",cycle,selected_other,tx_data,tx_keep,tx_last,tx_user);
   if(hrt_dma_valid&&hrt_dma_ready)$fdisplay(hrt_dma_file,"%016h %02h %1h 0",hrt_dma_data,8'hff,hrt_dma_last);
   c_pending_tx=0;
   if(hrt_completed!=c_seen_tx)begin
    if(hrt_completed!=c_seen_tx+1 || !c_hct_busy)$fatal(1,"unmatched HRT wire completion");
    for(c_lane=0;c_lane<8;c_lane=c_lane+1)c_tx_bytes[c_lane]=hrt_completed[c_lane*8+:8];
    c_pending_tx=1;c_seen_tx=hrt_completed;
   end
''')
    anchor='  raw_file=$fopen'
    text=replace_once(text,anchor,'  return_mac_file=$fopen($sformatf("RETURN_MAC_%0d.hex",ID),"w");hrt_dma_file=$fopen($sformatf("RETURN_HRT_%0d.hex",ID),"w");\n'+anchor)
    anchor='c_file=$fopen($sformatf("C_DONE_%0d.ready",ID),"w");'
    text=replace_once(text,anchor,r'''
  if(hrt_completed!=(stress?0:2) || hrt_accepted!=hrt_completed || ps_accepted!=3 || ps_serialized!=3 || rf_accepted!=29 || rf_serialized!=29 || !hrt_idle || !other_idle || !ps_idle || !rf_idle || c_hct_busy)$fatal(1,"return drain or accounting");
  out=$fopen($sformatf("RETURN_TX_COUNTS_%0d.json",ID),"w");
  $fdisplay(out,"{\"hrt\":%0d,\"other\":%0d,\"ps\":%0d,\"rf\":%0d,\"hold_cycles\":%0d}",hrt_completed,other_completed,ps_serialized,rf_serialized,tx_hold_cycles);$fclose(out);
  $fclose(return_mac_file);$fclose(hrt_dma_file);
'''+anchor)
    target=root/'legacy_return_tb.sv';atomic_bytes(target,text.encode())
    atomic_bytes(root/'RETURN_FIXTURE.diff',''.join(difflib.unified_diff(origin.read_text().splitlines(True),text.splitlines(True),fromfile=str(origin),tofile=str(target))).encode())
    driver=stage_driver(root)
    atomic_json(root/'LEGACY_RETURN_INPUT.json',dict(schema='HELIX_LEGACY_RETURN_INPUT_V1',base=descriptor(root/'LEGACY_CONTROL_INPUT.json'),
        original=descriptor(origin),generated=descriptor(target),fixture_diff=descriptor(root/'RETURN_FIXTURE.diff'),control_egress=glue,
        ps_egress=descriptor(ps_path),ps_partial_last_diff=descriptor(root/'PS_PARTIAL_LAST.diff'),driver=driver,request_changes=changes,
        hrt_owner_lane='DEDICATED_LEGACY_MAC_OWNER; OTHER=ARP_PS_RF',tx_completion='FAULT_FREE_DIGITAL_XGMII_TERM_COUNT_MATCHED_TO_HRT_SEQUENCE',
        ps_reply_peer='EXPLICIT_192.0.2.1_PORT42000_NOT_LAST_RX',sm_return_port=10001,actual_firmware_or_dma_integrated=False,hardware_accessed=False))


def stage_driver(root):
    origin=root/'source_archive/tests/legacy_control_checks.py';text=origin.read_text()
    anchor='    lib.hct_external_fault.argtypes=[C.c_void_p]'
    text=replace_once(text,anchor,anchor+'\n    lib.hct_tx_complete.argtypes=[C.c_void_p,C.c_uint64,C.c_int]')
    text=replace_once(text,'sequence=1;ps=hre=faults=packed=ps_after_fault=0;events=[];post_fault_rejected=False',
        'sequence=1;ps=hre=faults=packed=ps_after_fault=0;events=[];post_fault_rejected=False;tx_completions=0;pending_sequence=None')
    anchor='                    ps+=1;ps_after_fault+=int(faults>0)'
    text=replace_once(text,anchor,'''                    atomic_bytes(work/f'C_PS_REPLY_{case}_{ps}.hex',f'{value.value:08x}\\n'.encode())
                    atomic_bytes(work/f'C_PS_REPLY_{case}_{ps}.ready',b'reply bytes available\\n')
'''+anchor)
    start=text.index('                    if hre==1:');end=text.index('                elif kind==3:',start)
    text=text[:start]+'''                    assert code==96 and capture.value==hre and pending_sequence is None and not bridge.errors
                    assert before==dict(faulted=0,pending=0,sequence=hre-1)
                    assert rpc.WIRE.unpack(out.raw[32:])[8:12]==(0,0,0,3)
                    target=root/f'events/HRT_{case}_{hre}.bin';atomic_bytes(target,out.raw);row['pending_hrt']=descriptor(target)
                    atomic_bytes(work/f'C_HRT_{case}_{hre}.hex',''.join(f'{int.from_bytes(out.raw[n:n+8],"little"):016x}\\n'for n in range(0,96,8)).encode())
                    atomic_bytes(work/f'C_HRT_{case}_{hre}.ready',b'pending HRT bytes available\\n')
                    packed+=1;pending_sequence=hre
                    if hre==1:first_envelope=payload
'''+text[end:]
    anchor="                else:raise AssertionError('unknown event kind')"
    text=replace_once(text,anchor,'''                elif kind==4:
                    assert case==0 and length==8
                    completed_sequence=int.from_bytes(payload,'little')
                    assert completed_sequence==pending_sequence==tx_completions+1
                    assert before==dict(faulted=0,pending=1,sequence=completed_sequence)
                    assert lib.hct_tx_complete(state,completed_sequence,1)==0 and len(bridge.rows)==calls_before
                    tx_completions+=1;pending_sequence=None;row['completed_sequence']=completed_sequence
'''+anchor)
    text=replace_once(text,'assert final==dict(faulted=1,pending=int(case==0),sequence=int(case==0))',
        'assert final==dict(faulted=int(case==1),pending=0,sequence=2 if case==0 else 0)\n            assert tx_completions==(2 if case==0 else 0)and pending_sequence is None')
    text=replace_once(text,'explicit_tx_completions=0','explicit_tx_completions=tx_completions')
    text=text.replace('LEGACY_CONTROL_NATIVE_QA.json','LEGACY_RETURN_NATIVE_QA.json').replace('HELIX_LEGACY_CONTROL_NATIVE_QA_V1','HELIX_LEGACY_RETURN_NATIVE_QA_V1')
    text=replace_once(text,"print('PASS same-run C actor:6PS/2HRE/1pendingHRT/1routerfault;0TX completion')",
        "print('PASS same-run return C actor:6PS/2HRE/2HRT/2digitalTX completions/1routerfault')")
    target=root/'legacy_return_checks.py';atomic_bytes(target,text.encode())
    diff=root/'RETURN_DRIVER.diff';atomic_bytes(diff,''.join(difflib.unified_diff(origin.read_text().splitlines(True),text.splitlines(True),fromfile=str(origin),tofile=str(target))).encode())
    return dict(original=descriptor(origin),generated=descriptor(target),diff=descriptor(diff))


def analyze(root,*,output=None):
    # Saved analysis never rewrites a completed execution root. Its already
    # generated base counters/traces are checked below via pinned descriptors.
    if output is None:
        duplex_analyze(root,return_tx=True);output=root
    else:
        output=output.resolve();output.mkdir(parents=True,exist_ok=False)
        assert output!=root.resolve()
    from .platform_mac import decode_xgmii
    from .full_path import sum16
    native=load(root/'LEGACY_RETURN_NATIVE_QA.json');cases=[]
    for case in native['cases']:
        i=case['case'];work=root/'work';counts=load(work/f'RETURN_TX_COUNTS_{i}.json')
        wire,starts,terms=decode_xgmii((work/f'TX_XGMII_{i}.hex').read_text().splitlines())
        payloads=dict(PS=[],RF=[],HRT=[]);arp=0;frames=[]
        for index,data in enumerate(wire):
            assert data[-4:]==zlib.crc32(data[:-4]).to_bytes(4,'little')
            if data[12:14]==bytes.fromhex('0806'):arp+=1;kind='ARP'
            else:
                assert data[:14]==bytes.fromhex('0200000000020200000000010800')
                ip=data[14:];length=int.from_bytes(ip[2:4],'big');assert ip[0]==0x45 and sum16(ip[:20])==65535
                assert ip[12:20]==bytes.fromhex('c6336402c0000201')and ip[9]==17
                udp=ip[20:length];n=int.from_bytes(udp[4:6],'big');assert n==len(udp)and n>=8 and udp[6:8]!=b'\0\0'
                assert sum16(ip[12:20]+b'\0\x11'+udp[4:6]+udp)==65535
                assert not any(data[14+length:-4])and len(data)==max(60,14+length)+4
                ports=(int.from_bytes(udp[:2],'big'),int.from_bytes(udp[2:4],'big'))
                if ports==(10001,10001):kind='RF'
                else:
                    assert ports==(10000,42000);kind='PS'if n==12 else'HRT';assert n in [12,72]
                payloads[kind].append(udp[8:])
            target=output/f'frames/RETURN_{i}_{index}.bin';atomic_bytes(target,data)
            frames.append(dict(kind=kind,wire=descriptor(target),start=starts[index],term=terms[index]))
        expected_ps=[e['ascii']['value'].to_bytes(4,'little')for e in case['events']if e['kind']==1]
        expected_hrt=[checked(e['pending_hrt']).read_bytes()[32:]for e in case['events']if e['kind']==2]
        expected_rf=[];part=bytearray()
        for line in(work/f'RETURN_OUT_{i}.hex').read_text().splitlines():
            d,last,user=[int(v,16)for v in line.split()];assert user==1;part.extend(d.to_bytes(8,'little'))
            if last:expected_rf.append(bytes(part));part.clear()
        assert not part and payloads==dict(PS=expected_ps,RF=expected_rf,HRT=expected_hrt)and arp==1
        assert len(wire)==(35 if i==0 else 33)and counts['ps']==3 and counts['rf']==29 and counts['other']==33
        assert counts['hrt']==case['explicit_tx_completions']==(2 if i==0 else 0)
        # Only case0 delays MAC admission until after HRT is offered. Case1
        # tests RX-router pressure; it does not claim a MAC-stall combination.
        if i==0:assert counts['hold_cycles']>0
        cases.append(dict(case=i,counts=counts,frames=frames,ps_payloads=3,rf_payloads=29,hrt_payloads=len(expected_hrt),arp_frames=arp,
            mac_stall_exercised=counts['hold_cycles']>0))
    atomic_json(output/'LEGACY_RETURN_QA.json',dict(schema='HELIX_LEGACY_RETURN_QA_V1',status='PASS_SAME_RUN_RETURN_MAC_AND_C_TX_COMPLETION',
        input=descriptor(root/'LEGACY_RETURN_INPUT.json'),native_qa=descriptor(root/'LEGACY_RETURN_NATIVE_QA.json'),duplex_qa=descriptor(root/'LEGACY_DUPLEX_QA.json'),cases=cases,
        execution_root=str(root.resolve()),analysis_method=descriptor(__import__('pathlib').Path(__file__)),
        saved_analysis_only=output!=root,execution_receipt=descriptor(root/'LEGACY_RX_RECEIPT.json')if output!=root else None,
        router_fault_plus_mac_stall_combination_qualified=False,
        wire_frames_with_fcs=68,ps_wire_replies=6,sm_return_packets=58,hrt_wire_replies=2,matching_c_tx_completions=2,
        actual_c_actor_executed=True,actual_ascii_candidate_executed=True,router_fault_delivery='OFFLINE_MODEL_EVENT_IPC_ONLY',
        original_readreg_device_functions_are_host_stubs=True,actual_firmware_or_dma_integrated=False,
        return_transport_scope='CONSTRUCTED_XGMII_AND_DIGITAL_MAC_NOT_PHY_OR_PEER_ACK',physical_clock_reset_timing_or_25ms_qualified=False,
        continuous_throughput_qualified=False,adc_or_decoder_executed=False,new_fft_runs=0,new_cb_tb_crc_evaluations=0,new_synthesis_runs=0,
        p3_dcp_opened=False,hardware_accessed=False,rf_operations=0))
