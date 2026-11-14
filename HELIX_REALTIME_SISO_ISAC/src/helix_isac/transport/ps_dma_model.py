"""One PS DMA pair around the retained fault/legacy/full FFT/MAC core."""
import difflib,importlib.util
from pathlib import Path
from ..storage import PROJECT,load,checked,descriptor,atomic_json,atomic_bytes
from .legacy_duplex import replace_once

DMA=r'''
 wire dma_axis_clk=udp_clk;
 integer dma_packets=0,dma_rx_words=0,dma_file=0,dma_start_packets=0,ps_cycles=0;
 wire [63:0] dma_rx_data;wire [7:0] dma_rx_keep;wire dma_rx_valid,dma_rx_last;
 reg dma_rx_ready=0;
 always @(negedge dma_axis_clk)dma_rx_ready=udp_resetn && ps_cycles%7!=0;
 reg [63:0] dma_tx_data=0;reg [7:0] dma_tx_keep=0;reg dma_tx_valid=0,dma_tx_last=0;wire dma_tx_ready;
 wire [31:0] dma_udp_faults,dma_ps_faults;
 wire [63:0] rx_committed,rx_delivered,tx_committed,tx_delivered,hrt_routed,reply_routed;
 always @(posedge dma_axis_clk)begin
  ps_cycles<=ps_cycles+1;
  if(dma_rx_valid && dma_rx_ready)begin
   if(dma_rx_words==0)dma_file=$fopen($sformatf("PS_DMA_RX_%0d.hex",dma_packets+1),"w");
   $fdisplay(dma_file,"%016h %02h %1h",dma_rx_data,dma_rx_keep,dma_rx_last);
   dma_rx_words=dma_rx_words+1;
   if(dma_rx_last)begin $fclose(dma_file);dma_packets=dma_packets+1;dma_rx_words=0;end
  end
 end
 task dma_send(input [63:0] value,input [7:0] keep,input last);integer q;begin
  @(negedge dma_axis_clk);dma_tx_data=value;dma_tx_keep=keep;dma_tx_last=last;dma_tx_valid=1;q=0;
  do begin @(posedge dma_axis_clk);q=q+1;check(q<4096 && dma_ps_faults==0,"PS MM2S ready");end while(!dma_tx_ready);
  @(negedge dma_axis_clk);dma_tx_valid=0;dma_tx_last=0;
 end endtask
'''


def prepare_dma(root,pins,inputs):
    from .frame_admission_model import prepare_admission
    original,_=prepare_admission(root,pins,inputs,19)
    text=original.read_text().replace('frame_admission_tb','ps_dma_tb').replace('ps_admitted_fault_island #(','ps_dma_fault_island #(')
    text=replace_once(text,' wire core_irq_ps;', ' wire core_irq_ps;') if ' wire core_irq_ps;' in text else text
    text=replace_once(text,' reg [63:0] hrt_dma_data;',DMA+'\n reg [63:0] hrt_dma_data;')
    text=text.replace('e_valid && e_ready','e_valid && dut.e_ready').replace('ps_valid && ps_ready','ps_valid && dut.ps_ready').replace('!ps_ready','!dut.ps_ready')
    text=text.replace('hrt_dma_valid && hrt_dma_ready','dut.hrt_dma_valid && dut.hrt_dma_ready')
    text=text.replace('hrt_dma_data,hrt_dma_last','dut.hrt_dma_data,dut.hrt_dma_last')
    # Existing observations remain read-only; all actual consumer bytes below
    # are captured after the PS-side S2MM handshake and KEEP/LAST.
    start=text.index('    6:begin');end=text.index('    3:begin',start)
    text=text[:start]+r'''
    6:begin
     job=offset;hre_words=0;dma_start_packets=dma_packets;
     $readmemh($sformatf("NATIVE_RX_%0d.hex",job),hrc,0,data-1);
     for(j=0;j<data;j=j+1)begin @(negedge mac_rx_clk);xgmii_rx_data=hrc[j][63:0];xgmii_rx_ctrl=hrc[j][71:64];end
     @(negedge mac_rx_clk);xgmii_rx_data=64'h0707070707070707;xgmii_rx_ctrl=255;
     wait(dma_packets==dma_start_packets+1);repeat(8)@(negedge dma_axis_clk);reply_data=dma_packets;
    end
'''+text[end:]
    start=text.index('    3:begin',start);end=text.index('    13:begin',start)
    text=text[:start]+r'''
    3:begin
     check(offset==job,"HRT job");$readmemh($sformatf("NATIVE_HRT_%0d.hex",job),packet);
     for(j=0;j<12;j=j+1)dma_send(packet[j],255,j==11);
     repeat(8)@(negedge udp_clk);reply_data=12;
    end
'''+text[end:]
    start=text.index('   18:begin');end=text.index('   19:begin',start)
    text=text[:start]+'''   18:begin check(ps_words==3,"fresh PS complete");dma_send({32'd0,data},15,1);end
'''+text[end:]
    text=replace_once(text,'    5:begin\n     check(inputs==15360',r'''    5:begin
     check(dma_udp_faults==0 && dma_ps_faults==0 && rx_committed==9 && rx_delivered==9 && tx_committed==9 && tx_delivered==9 && hrt_routed==8 && reply_routed==1,"one DMA pair counters");
     file=$fopen("PS_DMA_COUNTS.json","w");
     $fdisplay(file,"{\"rx_committed\":%0d,\"rx_delivered\":%0d,\"tx_committed\":%0d,\"tx_delivered\":%0d,\"hrt_routed\":%0d,\"reply_routed\":%0d,\"udp_faults\":%0d,\"ps_faults\":%0d}",rx_committed,rx_delivered,tx_committed,tx_delivered,hrt_routed,reply_routed,dma_udp_faults,dma_ps_faults);$fclose(file);
     check(inputs==15360''')
    text=replace_once(text,'$fflush(target_file);$fflush(hrt_file);\n    end', '$fflush(target_file);$fflush(hrt_file);finished=1;\n    end')
    fixture=root/'ps_dma_tb.sv';atomic_bytes(fixture,text.encode());atomic_bytes(root/'PS_DMA_FIXTURE.diff',''.join(difflib.unified_diff(original.read_text().splitlines(True),text.splitlines(True))).encode())
    source=root/'source_archive/src/helix_isac/transport/ps_data_native.py'
    common=(root/'legacy_common_analysis.py').read_text()
    common=replace_once(common,"native['supervisor']","native['dispatcher_control_summary']")
    common=replace_once(common,"all(row['owner_state_before_access']==[2,job['job']-1,1] for row in reads)","all(row['dispatcher_phase']==4 and not row['tx_started'] for row in reads)")
    common=replace_once(common,"ack[0]['ack_owner_state']==[1,job['job']-1,0]","ack[0]['dispatcher_phase']==1 and ack[0]['control_completed']==job['job']")
    atomic_bytes(root/'dma_common_analysis.py',common.encode())
    # Keep legacy frame/FCS/RF/tap analysis unchanged apart from selecting the
    # new common owner observations above.
    legacy=(root/'source_archive/src/helix_isac/transport/ps_legacy_stream.py').read_text()
    assert legacy.count("root/'legacy_common_analysis.py'")==2
    legacy=legacy.replace("root/'legacy_common_analysis.py'","root/'dma_common_analysis.py'")
    atomic_bytes(root/'dma_legacy_analysis.py',legacy.encode())
    prior=load(root/'NATIVE_INPUT.json');hpr=load(PROJECT/'results/ps_rx_dispatch_validation_001/ACCEPTED_NATIVE.json');r=load(checked(hpr['receipt']))
    for pin in r['pins']:checked(pin)
    for name in ['ps_rx_dispatch.c','ps_rx_dispatch.h','dma_rx_owner.c','control_transaction.c','control_transaction_fault.c','legacy_ascii_candidate.c','legacy_ascii_dispatch.c']:
        rel='src/helix_isac/transport/native/'+name
        assert (Path(r['source_archive']['path']).parent/'source_archive'/rel).read_bytes()==(root/'source_archive'/rel).read_bytes()
    hpr_input=load(Path(hpr['receipt']['path']).parent/'NATIVE_INPUT.json')
    binding=dict(hpr_input,binary=r['binary'],control_replay=None,control_replay_used=False,ascii19=None,ascii127=None)
    atomic_json(root/'DMA_NATIVE_INPUT.json',binding)
    atomic_json(root/'c_input/NATIVE_INPUT.json',binding)
    atomic_json(root/'DMA_BINARIES.json',dict(hpr=r['binary'],hpr_receipt=hpr['receipt'],hwe=prior['binary'],hwe_receipt=prior['retained_current_c_receipt'],shared_private_state_between_libraries=False))
    pins.extend([r['binary'],hpr['receipt'],prior['binary']])
    entry=root/'source_archive/tests/ps_dma_native_checks.py'
    inputs.extend(descriptor(f) for f in [fixture,entry,root/'PS_DMA_FIXTURE.diff',root/'dma_common_analysis.py',root/'dma_legacy_analysis.py',root/'DMA_NATIVE_INPUT.json',root/'c_input/NATIVE_INPUT.json',root/'DMA_BINARIES.json'])
    return fixture,entry


def analyze_dma(root):
    spec=importlib.util.spec_from_file_location('helix_isac.transport._dma_legacy_analysis',root/'dma_legacy_analysis.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);module.analyze_legacy(root)
    q=load(root/'QA.json');c=load(root/'DMA_C_QA.json');counts=load(root/'work/PS_DMA_COUNTS.json')
    assert counts==dict(rx_committed=9,rx_delivered=9,tx_committed=9,tx_delivered=9,hrt_routed=8,reply_routed=1,udp_faults=0,ps_faults=0)
    assert c['single_rx_owner'] and len(c['transfers'])==9
    assert [v['actual_length'] for v in c['transfers']]==[96]*5+[19]+[96]*3
    assert [v['rx_transfer'] for v in c['transfers']]==list(range(1,10))
    assert c['reply_completed']==9 and c['control_completed']==8 and c['ascii_completed']==1
    for v in c['transfers']:
        raw=checked(v['received']).read_bytes();observed=checked(v['ps_dma_words']).read_text().splitlines();payload=b''.join(int(row.split()[0],16).to_bytes(8,'little')[:int(row.split()[1],16).bit_count()] for row in observed)
        assert payload==raw and len(raw)==v['actual_length'];checked(v['reply'])
    q.update(status='PASS_SINGLE_PS_DMA_C_HRE_ASCII_FULL_FFT_ONE_MAC',dma_c=descriptor(root/'DMA_C_QA.json'),dma_counts=counts,
        one_ps_dma_pair=True,dma_clocks_crossed=False,dma_axis_clock_binding='REFERENCE_UDP_PHY_TX',ps_axi_clock_separate=True,hds_supervisor_used=False,tx_rx_dma_cache_hooks_are_fakes=True,physical_or_25ms_qualified=False,new_top_ooc_cdc_or_pnr_qualified=False)
    atomic_json(root/'QA.json',q)
