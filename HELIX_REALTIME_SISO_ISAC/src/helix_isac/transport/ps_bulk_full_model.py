"""Bulk RX on the retained parser/full FFT/one MAC/PFS scheduler model."""
import ast, difflib
from ..storage import PROJECT, atomic_bytes, atomic_json, descriptor, load, checked
from .legacy_duplex import replace_once as rep

PORTS=r'''
 wire [11:0] bm_awaddr,bm_araddr;wire [31:0] bm_wdata,bm_rdata;wire [3:0] bm_wstrb;
 wire bm_awvalid,bm_awready,bm_wvalid,bm_wready,bm_bvalid,bm_bready,bm_arvalid,bm_arready,bm_rvalid,bm_rready;
 wire [1:0] bm_bresp,bm_rresp;
 wire bm_bulk,bm_bound,bm_fatal,bm_enter_ready,bm_leave_ready,bm_deferred;
 wire [63:0] bm_lifetime,bm_upload;
 wire [31:0] bm_total,bm_remaining_in,bm_remaining_out,bm_local_faults,bm_path_faults;
 reg [71:0] bulk_stim[0:4095];integer bulk_fd,bulk_n,bulk_wait,bulk_frame=10;
 isq_register_bfm #(.SINGLE_OUTSTANDING(0)) bm_bus(
  .axi_clk(udp_clk),.s_awaddr(bm_awaddr),.s_awvalid(bm_awvalid),.s_awready(bm_awready),
  .s_wdata(bm_wdata),.s_wstrb(bm_wstrb),.s_wvalid(bm_wvalid),.s_wready(bm_wready),
  .s_bresp(bm_bresp),.s_bvalid(bm_bvalid),.s_bready(bm_bready),.s_araddr(bm_araddr),.s_arvalid(bm_arvalid),.s_arready(bm_arready),
  .s_rdata(bm_rdata),.s_rresp(bm_rresp),.s_rvalid(bm_rvalid),.s_rready(bm_rready));
 initial bulk_fd=$fopen("BULK_DMA_TRACE.tsv","w");
 // Own a frame ordinal here instead of racing the inherited DMA observer's
 // blocking LAST increment in another always block.
 always @(posedge udp_clk)if(bulk_capture && dma_rx_valid && dma_rx_ready)begin
  $fdisplay(bulk_fd,"%0d %016h %02h %0d %0d %0d",bulk_frame,dma_rx_data,dma_rx_keep,dma_rx_last,bm_bulk,bm_upload);
  if(dma_rx_last)bulk_frame=bulk_frame+1;
 end
 task bulk_operation;begin
  case(kind)
   60:bm_bus.read_reg(offset,2,reply_data,reply_response);
   61:bm_bus.write_reg(offset,data,15,mode,stalls,reply_response);
   62:begin
    check(data>0 && data<=4096,"bulk wire stimulus bound");
    $readmemh($sformatf("BULK_WIRE_%0d.hex",offset),bulk_stim,0,data-1);
    for(bulk_n=0;bulk_n<data;bulk_n=bulk_n+1)begin
     @(negedge mac_rx_clk);xgmii_rx_data=bulk_stim[bulk_n][63:0];xgmii_rx_ctrl=bulk_stim[bulk_n][71:64];
    end
    @(negedge mac_rx_clk);xgmii_rx_data=64'h0707070707070707;xgmii_rx_ctrl=255;
    repeat(64)@(negedge udp_clk);reply_data=dma_packets;
   end
   63:begin bulk_hold=data!=0;repeat(8)@(negedge udp_clk);reply_data=dma_packets;end
   64:begin
    bulk_wait=0;
    while(dma_packets<offset && bulk_wait<131072 && !fault_irq_ps)begin @(negedge udp_clk);bulk_wait=bulk_wait+1;end
    check(dma_packets==offset && !fault_irq_ps,"bounded bulk DMA packet delivery");
    repeat(8)@(negedge udp_clk);reply_data=dma_packets;$fflush(bulk_fd);
   end
   66:begin
    bulk_wait=0;
    while((offset==0?bm_remaining_in!=0:offset==1?!bm_deferred:!bm_leave_ready) && bulk_wait<131072 && !fault_irq_ps)
     begin @(negedge udp_clk);bulk_wait=bulk_wait+1;end
    check(!fault_irq_ps && (offset==0?bm_remaining_in==0:offset==1?bm_deferred:bm_leave_ready),"bounded bulk boundary");
    reply_data=dma_packets;
   end
   65:begin
    check(!bm_fatal && !bm_bulk && bm_lifetime==777 && bm_upload==11 && bm_remaining_in==0 && bm_remaining_out==0,"final bulk identity");
    check(bm_local_faults==0 && bm_path_faults==0 && !pf_irq_ps && !fault_irq_ps && dma_udp_faults==0 && dma_ps_faults==0,"final bulk platform faults");
    check(ps_dropped==1 && ps_admitted==ps_delivered && rx_committed==rx_delivered && dma_packets==data,"bulk stream counters");
    file=$fopen("BULK_FULL_COUNTS.json","w");
    $fdisplay(file,"{\"packets\":%0d,\"rx_committed\":%0d,\"rx_delivered\":%0d,\"ps_admitted\":%0d,\"ps_delivered\":%0d,\"ps_dropped\":%0d,\"bulk\":%0d,\"life\":%0d,\"upload\":%0d,\"local_faults\":%0d,\"path_faults\":%0d}",dma_packets,rx_committed,rx_delivered,ps_admitted,ps_delivered,ps_dropped,bm_bulk,bm_lifetime,bm_upload,bm_local_faults,bm_path_faults);$fclose(file);
    $fflush(bulk_fd);finished=1;
   end
  endcase
 end endtask
'''

def prepare_bulk_full(root,pins,inputs,case=0):
    from .fault_scheduler_model import prepare_scheduler
    assert case in [0,4]
    original,old_actor=prepare_scheduler(root,pins,inputs,case)
    text=original.read_text().replace('fault_scheduler_tb','ps_bulk_full_tb').replace('ps_platform_status_island #(','ps_bulk_platform_island #(')
    text=rep(text,' ps_bulk_platform_island #(',PORTS+'\n ps_bulk_platform_island #(')
    text=rep(text,' reg dma_rx_ready=0;',' reg bulk_hold=0,bulk_capture=0;reg dma_rx_ready=0;')
    text=rep(text,'dma_rx_ready=udp_resetn && ps_cycles%7!=0;','dma_rx_ready=udp_resetn && !bulk_hold && ps_cycles%7!=0;')
    # Both inherited PS observers describe only the frozen legacy prefix.
    assert text.count('if(ps_valid && dut.ps_ready)begin')==2
    text=text.replace('if(ps_valid && dut.ps_ready)begin','if(ps_valid && dut.ps_ready && !bulk_capture)begin')
    # Baseline FINISH still verifies/publishes the complete original grid and
    # nine C transactions; the new tail then exercises bulk on this same top.
    text=rep(text,'$fflush(hrt_file);finished=1;','$fflush(hrt_file);bulk_capture=1;')
    text=rep(text,'    50,51:dma_stop_access();','    50,51:dma_stop_access();\n    60,61,62,63,64,65,66:bulk_operation();')
    # Old admission-only probes are unreachable in this normal-prefix fixture.
    # Keep their trace declarations but make their absent raw-mode counters
    # explicit, never a claimed admission measurement.
    text=rep(text,'wire [15:0] ps_admitted_length,rf_admitted_length;','wire [15:0] ps_admitted_length=0;wire [15:0] rf_admitted_length;')
    text=rep(text,'wire [31:0] ps_admission_errors,rf_admission_errors,admission_faults;','wire [31:0] ps_admission_errors=0;wire [31:0] rf_admission_errors,admission_faults;')
    fixture=root/'ps_bulk_full_tb.sv';atomic_bytes(fixture,text.encode())
    actor=old_actor.read_text()
    if case==0:
        anchor="        print('PASS fresh mixed supervisor:"
        assert actor.count(anchor)==1
        actor=actor.replace(anchor,"        from ps_bulk_full_tail import run_bulk_tail\n        run_bulk_tail(root,bridge,guard)\n"+anchor,1)
    ast.parse(actor);entry=root/'ps_bulk_full_actor.py';atomic_bytes(entry,actor.encode())
    for name,before,after in [('BULK_FULL_FIXTURE',original.read_text(),text),('BULK_FULL_ACTOR',old_actor.read_text(),actor)]:
        path=root/(name+'.diff');atomic_bytes(path,''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True))).encode());inputs.append(descriptor(path))
    ssb=load(PROJECT/'results/ssb_upload_validation_001/ACCEPTED_NATIVE.json')
    native=load(checked(ssb['input']));checked(native['binary'])
    atomic_json(root/'BULK_FULL_INPUT.json',dict(case=case,ssb_binary=native['binary'],ssb_input=ssb['input'],canonical_binary=native['canonical_binary'],
        original_top=descriptor(root/'source_archive/src/helix_isac/transport/rtl/ps_platform_status_island.sv'),
        candidate_top=descriptor(root/'source_archive/src/helix_isac/transport/rtl/ps_bulk_platform_island.sv'),
        logical_bm_clock='REFERENCE_UDP_COMMON_ETH_DMA_STREAM',physical_base_or_ps_bus_cdc=False,
        actual_vendor_dma_or_reserved_ddr=False,ordinary_hms_rx_owner_controls_bulk=False))
    inputs.extend(descriptor(f) for f in [fixture,entry,root/'BULK_FULL_INPUT.json',root/'source_archive/tests/ps_bulk_full_tail.py'])
    pins.extend([native['binary'],ssb['input'],native['canonical_binary']])
    return fixture,entry

def analyze_bulk_full(root):
    from .fault_scheduler_model import analyze_scheduler
    analyze_scheduler(root)
    if load(root/'BULK_FULL_INPUT.json')['case']==4:
        q=load(root/'QA.json')
        q.update(status='PASS_NEW_BULK_TOP_UDP_STOP_PFS_SCHEDULER_QUARANTINE_MODEL',
            bulk_mode_was_entered=False,bulk_upload_in_flight=False,
            udp_stopped_early_ps_irq_and_dual_dma_stop=True,hardware_accessed=False,rf_operations=0)
        atomic_json(root/'QA.json',q)
        return
    q=load(root/'QA.json');b=load(root/'BULK_FULL_C_QA.json');counts=load(root/'work/BULK_FULL_COUNTS.json')
    assert b['status']=='PASS_FRESH_FULL_TOP_RAW_BULK_HSU_AND_DEFERRED_ASCII'
    assert [r['bytes'] for r in b['sessions']]==[4032,16400,57344]
    assert [r['datagrams'] for r in b['sessions']]==[[4032],[8192,8192,16],[8192]*7]
    for row in b['sessions']:
        assert checked(row['received']).read_bytes()==checked(row['expected']).read_bytes()
        assert row['phase']==5 and row['mode_entered'] and row['mode_left'] and row['loader_pending_kept_bulk']
        assert row['next_command_held_before_leave'] and row['next_command_after_leave']==b'readReg 0x00000006\n'.hex()
        for pin in row['wire_inputs']+row['dma_packets']:checked(pin)
    assert counts['ps_dropped']==1 and counts['ps_admitted']==counts['ps_delivered'] and counts['rx_delivered']==counts['rx_committed']==counts['packets']
    assert counts['upload']==11 and counts['life']==777 and counts['bulk']==counts['local_faults']==counts['path_faults']==0
    assert b['actual_ps_csr_bfm'] and b['concurrent_hsu_rtl_actor'] and not b['physical_or_25ms_qualified']
    runtime=load(checked(b['runtime_library']));checked(runtime['binary']);assert runtime['matching_mappings']
    assert 'WARNING: File descriptor' not in (root/'simulate/stdout').read_text()
    for pin in b['source_rows']:
        for key in ['request','reply','model_observation']:checked(pin[key])
    q.update(status='PASS_FULL_TOP_BULK_RX_PARSER_FFT_MAC_CONCURRENT_HSU_MODEL',bulk=descriptor(root/'BULK_FULL_C_QA.json'),bulk_counts=counts,
        original_legacy_udp_parser_and_full_fft_top_integrated=True,bulk_fifo_bytes=32768,bulk_datagram_max=8192,
        concurrent_hsu_rtl_actor=True,hsu_mode_callback_uses_actual_fresh_csr=True,hsu_ack_and_loader_hooks_constructed=True,
        ordinary_hms_rx_owner_controls_bulk=False,reserved_ddr_or_actual_dma_backend_integrated=False,
        new_top_ooc_cdc_or_pnr_qualified=False,hardware_accessed=False,rf_operations=0)
    atomic_json(root/'QA.json',q)
