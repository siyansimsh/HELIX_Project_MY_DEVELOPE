"""Original MAC legacy-origin ledger and C LWE bank consumer in one top."""
import difflib
from pathlib import Path
from ..storage import PROJECT,load,checked,descriptor,atomic_json,atomic_bytes
from .legacy_duplex import replace_once

LWE=r'''
 wire legacy_origin_ps,legacy_ps_idle,lwe_irq_udp;
 wire [31:0] lwe_fatal,legacy_tracker_faults;wire [63:0] legacy_ps_enqueued,legacy_ps_completed,legacy_ps_completed_ticket;
 wire [11:0] lwe_awaddr,lwe_araddr;wire [31:0] lwe_wdata,lwe_rdata;wire [3:0] lwe_wstrb;
 wire lwe_awvalid,lwe_awready,lwe_wvalid,lwe_wready,lwe_bvalid,lwe_bready,lwe_arvalid,lwe_arready,lwe_rvalid,lwe_rready;
 wire [1:0] lwe_bresp,lwe_rresp;
 isq_register_bfm #(.SINGLE_OUTSTANDING(0)) lwe_bus(
  .axi_clk(udp_clk),.s_awaddr(lwe_awaddr),.s_awvalid(lwe_awvalid),.s_awready(lwe_awready),
  .s_wdata(lwe_wdata),.s_wstrb(lwe_wstrb),.s_wvalid(lwe_wvalid),.s_wready(lwe_wready),
  .s_bresp(lwe_bresp),.s_bvalid(lwe_bvalid),.s_bready(lwe_bready),.s_araddr(lwe_araddr),.s_arvalid(lwe_arvalid),.s_arready(lwe_arready),
  .s_rdata(lwe_rdata),.s_rresp(lwe_rresp),.s_rvalid(lwe_rvalid),.s_rready(lwe_rready));
 integer legacy_tag_file;
 initial legacy_tag_file=$fopen("LEGACY_ORIGIN.tsv","w");
 always @(posedge udp_clk)if(run_udp_resetn)begin
  if(legacy_valid && legacy_ready && legacy_last)$fdisplay(legacy_tag_file,"Q %0d %0d %0d",owner_enqueued[64+:64]+1,legacy_origin_ps,dut.lwe_ticket);
  if(dut.origin_queue.pop)$fdisplay(legacy_tag_file,"C %0d %0d %0d",owner_completed[64+:64],dut.origin_queue.tickets[dut.origin_queue.rd],legacy_ps_completed);
 end
 task lwe_operation;begin
  if(kind==42)lwe_bus.read_reg(offset,2,reply_data,reply_response);
  else lwe_bus.write_reg(offset,data,15,mode,stalls,reply_response);
 end endtask
'''


def prepare_legacy_event(root,pins,inputs):
    from .ps_dma_model import prepare_dma
    original,_=prepare_dma(root,pins,inputs)
    text=original.read_text().replace('ps_dma_tb','legacy_completion_tb').replace('ps_dma_fault_island #(','ps_dma_completion_island #(')
    text=replace_once(text,' ps_dma_completion_island #(',LWE+'\n ps_dma_completion_island #(')
    text=replace_once(text,'    default:$fatal(1,"unknown native operation");','    42,43:lwe_operation();\n    default:$fatal(1,"unknown native operation");')
    text=replace_once(text,'    5:begin\n',r'''    5:begin
     check(lwe_fatal==0 && legacy_tracker_faults==0 && legacy_ps_enqueued==1 && legacy_ps_completed==1 && legacy_ps_completed_ticket==6 && dut.lwe.retired==1,"LWE exact legacy PS completion");
     file=$fopen("LWE_COUNTS.json","w");
     $fdisplay(file,"{\"enqueued\":%0d,\"completed\":%0d,\"ticket\":%0d,\"retired\":%0d,\"fatal\":%0d,\"tracker_faults\":%0d,\"lane_completed\":%0d}",legacy_ps_enqueued,legacy_ps_completed,legacy_ps_completed_ticket,dut.lwe.retired,lwe_fatal,legacy_tracker_faults,owner_completed[64+:64]);$fclose(file);$fflush(legacy_tag_file);
''')
    fixture=root/'legacy_completion_tb.sv';atomic_bytes(fixture,text.encode());atomic_bytes(root/'LWE_FIXTURE.diff',''.join(difflib.unified_diff(original.read_text().splitlines(True),text.splitlines(True))).encode())
    entry=root/'source_archive/tests/ps_dma_native_checks.py';actor=entry.read_text()
    actor=replace_once(actor,'from test_dma_rx_owner import NativeDmaRxOwnerTests','from test_dma_rx_owner import NativeDmaRxOwnerTests\nfrom legacy_completion_tail import LegacyWireSource')
    actor=replace_once(actor,'        cp=176|','        lwe=LegacyWireSource(root,bridge)\n        cp=176|')
    actor=replace_once(actor,"        bridge.access(14);binding=load(root/'LEGACY_INPUT.json');", "        lwe.bind();bridge.access(14);binding=load(root/'LEGACY_INPUT.json');")
    actor=replace_once(actor,"        bridge.access(18,0,int.from_bytes(output,'little'));bridge.access(19);assert lib.hpr_finish(actor,C.byref(lease),1)==0",
        "        bridge.tx_started=False;lwe.begin(lease.transfer,lease.transfer,output);bridge.tx_started=True\n        bridge.access(18,0,int.from_bytes(output,'little'));bridge.access(19);lwe.complete(lease.transfer,lease.transfer)\n        assert lib.hpr_finish(actor,C.byref(lease),1)==0;lwe.ack(lease.transfer,lease.transfer)")
    actor_path=root/'legacy_completion_checks.py';atomic_bytes(actor_path,actor.encode());atomic_bytes(root/'LWE_ACTOR.diff',''.join(difflib.unified_diff(entry.read_text().splitlines(True),actor.splitlines(True))).encode())
    b=load(PROJECT/'results/legacy_completion_validation_001/ACCEPTED_NATIVE.json');r=load(checked(b['receipt']));checked(r['binary']);pins.extend([b['receipt'],r['binary']])
    for name in ['legacy_wire_source.c','legacy_wire_source.h']:
        rel='src/helix_isac/transport/native/'+name
        assert (Path(r['source_archive']['path']).parent/'source_archive'/rel).read_bytes()==(root/'source_archive'/rel).read_bytes()
    atomic_json(root/'LWE_NATIVE_INPUT.json',dict(binary=r['binary'],receipt=b['receipt'],csr_base_assigned=False,gic_installed=False))
    inputs.extend(descriptor(p) for p in [fixture,actor_path,root/'LWE_FIXTURE.diff',root/'LWE_ACTOR.diff',root/'LWE_NATIVE_INPUT.json',root/'source_archive/tests/legacy_completion_tail.py'])
    return fixture,actor_path


def analyze_legacy_event(root):
    from .ps_dma_model import analyze_dma
    analyze_dma(root);q=load(root/'QA.json');c=load(root/'LEGACY_WIRE_C_QA.json');counts=load(root/'work/LWE_COUNTS.json')
    assert c['status']=='PASS_FRESH_LWE_ORIGIN_TICKET_BANK_BEFORE_HPR_ACK' and not c['timestamps_used_to_join']
    assert c['ticket']==c['tx_sequence']==6 and c['source_final']['retired']==1 and c['source_final']['fault']==0
    bank=c['bank_before_ack']['bank'];assert bank[:4]==[0x3145574c,0x10000,21,0] and bank[6:10]==[6,0,6,0] and bank[10:12]==[0xcafe0005,1]
    assert [bank[i:i+2] for i in [12,14,16,18]]==[[1,0]]*4 and bank[20:24]==[6,0,0,0]
    assert counts==dict(enqueued=1,completed=1,ticket=6,retired=1,fatal=0,tracker_faults=0,lane_completed=4)
    tags=[line.split() for line in (root/'work/LEGACY_ORIGIN.tsv').read_text().splitlines()];queued=[v for v in tags if v[0]=='Q'];done=[v for v in tags if v[0]=='C']
    assert [int(v[1]) for v in queued]==list(range(1,5)) and [int(v[1]) for v in done]==list(range(1,5))
    assert sum(int(v[2]) for v in queued)==1 and [int(v[2]) for v in done].count(6)==1
    ordinal=next(int(v[1]) for v in queued if v[2]=='1');assert done[ordinal-1][2]=='6'
    for row in c['source_rows']:
        for key in ['request','reply','model_observation']:checked(row[key])
    q.update(status='PASS_LWE_EXACT_ORIGIN_C_SINGLE_DMA_FULL_FFT_MAC',legacy_wire_c=descriptor(root/'LEGACY_WIRE_C_QA.json'),legacy_origin_trace=descriptor(root/'work/LEGACY_ORIGIN.tsv'),legacy_completion_counts=counts,
        legacy_completion_is_same_lane_ordered_mac_term=True,legacy_completion_uses_time_join=False,legacy_csr_base_assigned=False,legacy_gic_installed=False,mixed_supervisor_integrated=False)
    atomic_json(root/'QA.json',q)
