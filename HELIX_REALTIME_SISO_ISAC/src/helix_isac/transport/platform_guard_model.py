"""PS-clock fault CSR and IRQ-first C guard on the retained mixed full top."""
from pathlib import Path
import ast,difflib,zlib
from ..storage import PROJECT,load,checked,descriptor,atomic_json,atomic_bytes
from .legacy_duplex import replace_once

PORTS=r'''
 wire [11:0] pf_awaddr,pf_araddr;wire [31:0] pf_wdata,pf_rdata,pf_local_faults;wire [3:0] pf_wstrb;
 wire pf_awvalid,pf_awready,pf_wvalid,pf_wready,pf_bvalid,pf_bready,pf_arvalid,pf_arready,pf_rvalid,pf_rready,pf_irq_ps;
 wire [1:0] pf_bresp,pf_rresp;
 integer pf_ps_cycles=0;
 always @(posedge ps_clk)pf_ps_cycles<=pf_ps_cycles+1;
 isq_register_bfm #(.SINGLE_OUTSTANDING(0)) pf_bus(
  .axi_clk(ps_clk),.s_awaddr(pf_awaddr),.s_awvalid(pf_awvalid),.s_awready(pf_awready),
  .s_wdata(pf_wdata),.s_wstrb(pf_wstrb),.s_wvalid(pf_wvalid),.s_wready(pf_wready),
  .s_bresp(pf_bresp),.s_bvalid(pf_bvalid),.s_bready(pf_bready),.s_araddr(pf_araddr),.s_arvalid(pf_arvalid),.s_arready(pf_arready),
  .s_rdata(pf_rdata),.s_rresp(pf_rresp),.s_rvalid(pf_rvalid),.s_rready(pf_rready));
 task pf_access;begin
  if(kind==44)pf_bus.read_reg(offset,2,reply_data,reply_response);
  else pf_bus.write_reg(offset,data,15,mode,stalls,reply_response);
 end endtask
'''

FAULT=r'''
 localparam GUARD_CASE=__CASE__;
 reg [191:0] guard_frozen_enqueued,guard_frozen_completed;
 reg [447:0] guard_frozen_bank;
 integer guard_dma_beats=0,guard_term_visible=0;
 task guard_fault_operation;integer n,fd;reg saw_term;begin
  case(kind)
   49:begin
    $fflush(axis_file);$fflush(wire_file);$fflush(tap_file);$fflush(owner_file);$fflush(ps_file);$fflush(target_file);$fflush(hrt_file);
   end
   46:begin
    check(offset==GUARD_CASE && data==2,"guard fault identity");
    check(owner_completed[0+:64]==1 && owner_completed[64+:64]==0 && owner_completed[128+:64]==0,"normal MAC prefix");
    if(GUARD_CASE==3)begin
     dma_send(64'h00000000cafe0005,15,1);guard_dma_beats=1;wait(owner_enqueued[64+:64]==1);@(negedge udp_clk);
    end else if(GUARD_CASE==6)begin
     $readmemh("NATIVE_HRT_2.hex",packet);
     for(n=0;n<12;n=n+1)dma_send(packet[n],255,n==11);
     guard_dma_beats=12;wait(owner_enqueued[0+:64]==2);saw_term=0;
     while(!saw_term)begin @(negedge udp_clk);for(n=0;n<8;n=n+1)if(xgmii_ctrl[n] && xgmii_data[n*8+:8]==8'hfd)saw_term=1;end
     guard_term_visible=1;
    end else if(GUARD_CASE!=2)begin $readmemh("NATIVE_HRT_2.hex",packet);dma_send(packet[0],255,0);guard_dma_beats=1;end
    check(owner_completed=={64'd0,64'd0,64'd1},"pending frame not credited before fault");
    guard_frozen_completed=owner_completed;
    case(GUARD_CASE)
     1,2:begin mac_rx_resetn=0;#19;mac_rx_resetn=1;end
     3:begin cfg_rf_resetn=0;#19;cfg_rf_resetn=1;end
     4:begin @(negedge udp_clk);udp_on=0;#13;mac_rx_resetn=0;#19;mac_rx_resetn=1;repeat(12)@(negedge ps_clk);check(pf_irq_ps && !snapshot_valid_ps,"early PS IRQ without UDP bank");end
     5:begin @(negedge rf_clk);rf_on=0;cfg_rf_resetn=0;#19;cfg_rf_resetn=1;end
     6:begin udp_resetn=0;#19;udp_resetn=1;end
     7:begin ps_resetn=0;#19;ps_resetn=1;end
     8:begin protocol_injection_active=1;extra_send(6,__BAD_WORDS__);end
     9:begin @(negedge ps_clk);ps_on=0;mac_rx_resetn=0;#19;mac_rx_resetn=1;repeat(32)@(negedge udp_clk);check(!snapshot_valid_ps,"stopped PS cannot publish");ps_on=1;end
    endcase
    repeat(16)@(negedge ps_clk);check(pf_irq_ps,"fault IRQ in PS domain");
    fd=$fopen("PFS_INJECTION.json","w");$fdisplay(fd,"{\"case\":%0d,\"pf_irq\":%0d,\"parent_irq\":%0d,\"snapshot_valid\":%0d,\"udp_stopped\":%0d,\"dma_beats\":%0d,\"term_visible\":%0d}",GUARD_CASE,pf_irq_ps,fault_irq_ps,snapshot_valid_ps,!udp_on,guard_dma_beats,guard_term_visible);$fclose(fd);
   end
   47:begin
    udp_on=1;rf_on=1;ps_on=1;wait(snapshot_valid_ps && dut.pf_status.captured);repeat(8)@(negedge ps_clk);
    check(!run_udp_resetn && !run_rf_resetn && owner_completed===guard_frozen_completed,"fenced pending completion prefix");
    guard_frozen_enqueued=owner_enqueued;guard_frozen_bank=snapshot_ps;
    fd=$fopen("PFS_FENCED_BANK.json","w");
    $fdisplay(fd,"{\"causes\":%0d,\"raw_reset\":%0d,\"enqueued\":[%0d,%0d,%0d],\"completed\":[%0d,%0d,%0d]}",snapshot_ps[447:416],snapshot_ps[415:384],snapshot_ps[192+:64],snapshot_ps[256+:64],snapshot_ps[320+:64],snapshot_ps[0+:64],snapshot_ps[64+:64],snapshot_ps[128+:64]);$fclose(fd);
   end
   48:begin
    repeat(16)@(negedge ps_clk);check(!dma_tx_ready && !dma_rx_valid && !in_re_ready && !return_input_ready,"post-fault data gates");
    udp_resetn=0;#19;udp_resetn=1;repeat(16)@(negedge ps_clk);
    check(snapshot_ps===guard_frozen_bank && owner_completed===guard_frozen_completed && owner_enqueued===guard_frozen_enqueued,"immutable bank and completion prefix");
    check(dut.pf_status.nonce==777 && dut.pf_status.bank===guard_frozen_bank && !run_udp_resetn && !run_rf_resetn,"no reset adoption");
    $fflush(axis_file);$fflush(wire_file);$fflush(owner_file);$fflush(hrt_file);
    fd=$fopen("PFS_FINAL.json","w");$fdisplay(fd,"{\"case\":%0d,\"prefix_preserved\":true,\"bank_immutable\":true,\"reset_rearmed\":false,\"inputs\":%0d}",GUARD_CASE,inputs);$fclose(fd);finished=1;
   end
  endcase
 end endtask
'''


def prepare_guard(root,pins,inputs,case):
    from .ps_mixed_model import prepare_mixed
    assert 0<=case<=9
    original,_=prepare_mixed(root,pins,inputs);text=original.read_text().replace('ps_mixed_tb','platform_guard_tb').replace('ps_dma_completion_island #(','ps_platform_status_island #(')
    bad_words=len((root/'work/EXTRA_RX_6.hex').read_text().splitlines())
    extra=PORTS+FAULT.replace('__CASE__',str(case)).replace('__BAD_WORDS__',str(bad_words))
    text=replace_once(text,' ps_platform_status_island #(',extra+'\n ps_platform_status_island #(')
    text=replace_once(text,'    42,43:lwe_operation();','    42,43:lwe_operation();\n    44,45:pf_access();\n    46,47,48,49:guard_fault_operation();')
    text=replace_once(text,'   @(negedge udp_clk);io_clock=0;','   @(negedge ps_clk);io_clock=0;')
    text=replace_once(text,'serial,offset,reply_response,reply_data,udp_cycles);','serial,offset,reply_response,reply_data,(pf_ps_cycles*25)/16);')
    if case==8:
        text=replace_once(text,'    repeat(16)@(negedge ps_clk);check(pf_irq_ps,"fault IRQ in PS domain");',r'''    n=0;
    while(!pf_irq_ps && n<1024)begin @(negedge ps_clk);n=n+1;end
    fd=$fopen("PFS_IRQ_OBSERVATION.json","w");$fdisplay(fd,"{\"ps_edges_waited\":%0d,\"pf_irq\":%0d,\"bound_ps_edges\":1024}",n,pf_irq_ps);$fclose(fd);
    check(pf_irq_ps,"bounded payload fault IRQ in PS domain");''')
    fixture=root/'platform_guard_tb.sv';atomic_bytes(fixture,text.encode());diff=root/'PLATFORM_GUARD_FIXTURE.diff';atomic_bytes(diff,''.join(difflib.unified_diff(original.read_text().splitlines(True),text.splitlines(True))).encode())
    b=load(PROJECT/'results/platform_guard_validation_001/ACCEPTED_NATIVE.json');r=load(checked(b['receipt']));native=load(checked(b['input']))
    for pin in [r['binary'],native['retained_actor_binary']]:checked(pin);pins.append(pin)
    for name in ['platform_fault_guard.c','platform_fault_guard.h']:
        rel='src/helix_isac/transport/native/'+name
        assert (Path(b['receipt']['path']).parent/'source_archive'/rel).read_bytes()==(root/'source_archive'/rel).read_bytes()
    atomic_json(root/'GUARD_NATIVE_INPUT.json',dict(binary=r['binary'],receipt=b['receipt'],retained_actor_binary=native['retained_actor_binary'],preparation_prefix_binaries_are_not_the_guard_actor=True,saved_csr_or_control_replay_used=False))
    origin=root/'source_archive/tests/ps_mixed_native_checks.py';actor=origin.read_text().replace("root/'MIXED_NATIVE_INPUT.json'","root/'GUARD_NATIVE_INPUT.json'")
    actor=replace_once(actor,'    configure_hwe(lib)','    lib.hpr_host_info.argtypes=[C.c_void_p,C.c_uint32];lib.hpr_host_info.restype=C.c_uint64\n    configure_hwe(lib)')
    actor=actor.replace('lib.hms_arm(s)','guard.arm()').replace('lib.hms_step(s)','guard.step()')
    anchor="        assert lib.hmw_ops(mixed,C.byref(ops))==0 and lib.hms_attach_wire(s,C.byref(ops),bridge.cycle*64//10000+25000)==0"
    actor=replace_once(actor,anchor,anchor+'\n        from platform_guard_checks import PlatformGuard\n        guard=PlatformGuard(root,bridge,lib,s)')
    actor=replace_once(actor,'def control_job(op,window,offset,value=0,expected=None):','def control_job(op,window,offset,value=0,expected=None,complete_reply=True):')
    anchor='            bridge.tx_started=True;bridge.access(3,job);complete(packet_id)'
    pending="""            if not complete_reply:
                return dict(job=job,request=descriptor(rp),ethernet=descriptor(wp),envelope=descriptor(ep),packed=descriptor(pp),actual_hre_words=descriptor(hp),backend=diag)
"""
    actor=replace_once(actor,anchor,pending+anchor)
    if case:
        start=actor.index('        cp=176');end=actor.index('    finally:',start)
        actor=actor[:start]+'''        control_job(1,1,20,expected=0x46434731)
        from platform_guard_checks import run_fault
        run_fault(root,bridge,lib,f,s,control,legacy,guard,lambda *a,**k:control_job(*a,**{('complete_reply' if n=='complete' else n):v for n,v in k.items()}),receive,jobs,owner_prefixes)
        print('PASS fresh platform IRQ/PS CSR/C guard stop with pending mixed reply')
'''+actor[end:]
    else:
        anchor="        print('PASS fresh mixed supervisor:9HPR/HMS/HDTX/HMW,8HWE+1LWE,one full FFT/one MAC')"
        actor=replace_once(actor,anchor,"        atomic_json(root/'PLATFORM_GUARD_QA.json',dict(status='PASS_CLEAN_PLATFORM_GUARD_FRESH_MIXED_FULL_TOP',guard_final=guard.diagnostic(),ps_csr_source_rows=[v for v in bridge.rows if v['kind'] in [44,45]],hardware_accessed=False))\n"+anchor)
    ast.parse(actor)
    entry=root/'platform_guard_actor.py';atomic_bytes(entry,actor.encode());adiff=root/'PLATFORM_GUARD_ACTOR.diff';atomic_bytes(adiff,''.join(difflib.unified_diff(origin.read_text().splitlines(True),actor.splitlines(True))).encode())
    atomic_json(root/'PLATFORM_GUARD_INPUT.json',dict(case=case,profiles=['NORMAL_FULL_GRID','HRT_PARTIAL_MAC_RESET','ASCII_BEFORE_MM2S_MAC_RESET','ASCII_QUEUED_RF_RESET','HRT_PARTIAL_UDP_STOP_MAC_RESET','HRT_PARTIAL_RF_STOP_RF_RESET','HRT_VISIBLE_TERM_UDP_RESET','HRT_PS_WARM_RESET','HRT_PENDING_UDP_PAYLOAD_ERROR','HRT_PENDING_PS_STOP_MAC_RESET'],
        model_time_source='PS_MODEL_EDGES_SCALED_TO_6P4NS_UNITS',no_actual_irq_gic_or_dma_quiescence=True))
    pins.append(b['receipt']);inputs.extend(descriptor(p) for p in [fixture,diff,entry,adiff,root/'GUARD_NATIVE_INPUT.json',root/'PLATFORM_GUARD_INPUT.json',root/'source_archive/tests/platform_guard_checks.py'])
    return fixture,entry


def analyze_guard(root):
    case=load(root/'PLATFORM_GUARD_INPUT.json')['case'];g=load(root/'PLATFORM_GUARD_QA.json')
    if not case:
        from .ps_mixed_model import analyze_mixed
        analyze_mixed(root);q=load(root/'QA.json');d=g['guard_final']
        assert g['status']=='PASS_CLEAN_PLATFORM_GUARD_FRESH_MIXED_FULL_TOP' and not d['stopped'] and not d['monitor_fault'] and not d['bank_valid'] and d['lifetime']==777
        q.update(status='PASS_PS_FAULT_GUARD_NORMAL_FRESH_DMA_FFT_MAC',platform_guard=descriptor(root/'PLATFORM_GUARD_QA.json'),ps_fault_csr_integrated=True,ps_model_clock_independent_of_udp=True)
    else:
        from .platform_mac import decode_xgmii
        prefix=root/'normal_work';wire,_,_=decode_xgmii((prefix/'XGMII.hex').read_text().splitlines());assert len(wire)==1 and wire[0][-4:]==zlib.crc32(wire[0][:-4]).to_bytes(4,'little')
        n=load(root/'NATIVE_QA.json');assert wire[0][42:-4]==checked(n['jobs'][0]['packed']).read_bytes()[32:]
        d=g['guard_final'];bank=load(root/'work/PFS_FENCED_BANK.json');f=load(root/'work/PFS_FINAL.json')
        assert g['status']=='PASS_FRESH_IRQ_FIRST_MIXED_ACTOR_STOP_THEN_ATOMIC_PS_BANK' and d['monitor_fault']==0 and d['stopped']==d['bank_valid']==1
        assert d['bank'][13]==bank['causes'] and d['bank'][12]==bank['raw_reset'] and bank['completed']==[1,0,0]
        assert g['hms_final'][:12]==[5,6,4,8,1,0,1,2,2,2,1,int(case not in [2,3])]
        assert f['prefix_preserved'] and f['bank_immutable'] and not f['reset_rearmed'] and f['inputs']==0
        assert case!=4 or g['udp_stopped_did_not_block_ps_csr'] and g['guard_initial']['bank_valid']==0
        assert case!=6 or g['injection']['term_visible']==1
        for row in g['source_rows']:
            for key in ['request','reply','model_observation']:checked(row[key])
        q=dict(status='PASS_PS_FAULT_GUARD_IRQ_FIRST_PENDING_MIXED_REPLY',case=case,platform_guard=descriptor(root/'PLATFORM_GUARD_QA.json'),bank=bank,final=f,
            native=descriptor(root/'NATIVE_QA.json'),normal_fcs_prefix=1,normal_owner_completed=[1,0,0],pending_reply_not_retired=True,ps_model_clock_independent_of_udp=True,
            new_fft_grids=0,physical_irq_gic_or_dma_quiescence_qualified=False,new_top_ooc_cdc_or_pnr_qualified=False,hardware_accessed=False,rf_operations=0)
    atomic_json(root/'QA.json',q)
