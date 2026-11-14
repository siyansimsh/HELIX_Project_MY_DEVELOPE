"""New scheduler actor on retained PFS full top plus explicit test-only DMA CSR."""
import ast,difflib
from pathlib import Path
from ..storage import PROJECT,load,checked,descriptor,atomic_json,atomic_bytes
from .legacy_duplex import replace_once

DMA_MODEL=r'''
 // TEST MODEL ONLY: simple DMA CR/SR, not the vendor AXI DMA/datamover IP.
 reg [31:0] dmq_tx_cr=32'h10001,dmq_rx_cr=32'h20001;
 reg [31:0] dmq_tx_sr=2,dmq_rx_sr=2;
 integer dmq_tx_delay=0,dmq_rx_delay=0,dmq_file;
 initial dmq_file=$fopen("DMA_STOP_MODEL.tsv","w");
 always @(posedge ps_clk)begin
  if(dmq_tx_delay>0)begin dmq_tx_delay<=dmq_tx_delay-1;if(dmq_tx_delay==1)dmq_tx_sr<=1;end
  if(dmq_rx_delay>0)begin dmq_rx_delay<=dmq_rx_delay-1;if(dmq_rx_delay==1)dmq_rx_sr<=1;end
 end
 task dma_stop_access;begin
  @(negedge ps_clk);
  if(kind==50)begin
   case(offset)
    0:reply_data=dmq_tx_cr;4:reply_data=dmq_tx_sr;
    'h30:reply_data=dmq_rx_cr;'h34:reply_data=dmq_rx_sr;
    default:reply_response=2;
   endcase
  end else begin
   check(!(data&32'h701d),"stop only safe CR value");
   case(offset)
    0:begin dmq_tx_cr=data;dmq_tx_delay=3;end
    'h30:begin dmq_rx_cr=data;dmq_rx_delay=5;end
    default:reply_response=2;
   endcase
  end
  $fdisplay(dmq_file,"%0d %0d %0h %08h %08h %08h %08h %08h %0d %0d",serial,kind,offset,data,dmq_tx_cr,dmq_tx_sr,dmq_rx_cr,dmq_rx_sr,udp_on,ps_on);
  $fflush(dmq_file);
 end endtask
'''

def prepare_scheduler(root,pins,inputs,case):
    from .platform_guard_model import prepare_guard
    original,old_actor=prepare_guard(root,pins,inputs,case)
    text=original.read_text().replace('platform_guard_tb','fault_scheduler_tb')
    text=replace_once(text,' ps_platform_status_island #(',DMA_MODEL+'\n ps_platform_status_island #(')
    text=replace_once(text,'    44,45:pf_access();','    44,45:pf_access();\n    50,51:dma_stop_access();')
    fixture=root/'fault_scheduler_tb.sv';atomic_bytes(fixture,text.encode())
    binding=load(PROJECT/'results/fault_scheduler_validation_001/ACCEPTED_NATIVE.json');r=load(checked(binding['receipt']));native=load(checked(binding['input']))
    for key in ['binary','retained_actor_binary','quarantine_binary','guard_binary']:checked(native[key]);pins.append(native[key])
    for name in ['ps_fault_scheduler.c','ps_fault_scheduler.h','dma_quarantine_xaxidma.c','dma_quarantine_xaxidma.h']:
        rel='src/helix_isac/transport/native/'+name
        assert (Path(binding['receipt']['path']).parent/'source_archive'/rel).read_bytes()==(root/'source_archive'/rel).read_bytes()
    atomic_json(root/'SCHEDULER_NATIVE_INPUT.json',dict(**{key:native[key] for key in ['binary','retained_actor_binary','retained_actor_receipt','quarantine_binary','guard_binary']},receipt=binding['receipt'],normal_dma_cache_device_hooks_are_fakes=True,stop_backend_xil_io_redirected_to_rtl_csr_model=True,stop_backend_hms_context_bridge_test_only=True,saved_csr_or_control_replay_used=False))
    actor=old_actor.read_text().replace("root/'GUARD_NATIVE_INPUT.json'","root/'SCHEDULER_NATIVE_INPUT.json'")
    actor=replace_once(actor,"Path(binding['receipt']['path']).parent","Path(binding['retained_actor_receipt']['path']).parent")
    actor=replace_once(actor,"==binding['binary']","==binding['retained_actor_binary']")
    actor=replace_once(actor,'from platform_guard_checks import PlatformGuard','from fault_scheduler_checks import FaultScheduler as PlatformGuard')
    if case:actor=replace_once(actor,'from platform_guard_checks import run_fault','from fault_scheduler_checks import run_fault')
    else:actor=replace_once(actor,"        print('PASS fresh mixed supervisor:","        guard.save()\n        print('PASS fresh mixed supervisor:")
    entry=root/'fault_scheduler_actor.py';ast.parse(actor);atomic_bytes(entry,actor.encode())
    sequence=(root/'source_archive/tests/platform_guard_checks.py').read_text()
    sequence=replace_once(sequence,"v['kind']!=44","v['kind'] not in [44,50,51]")
    sequence=replace_once(sequence,'lib.hpf_stop(guard.state)','guard.stop()')
    seq=root/'scheduler_fault_sequence.py';ast.parse(sequence);atomic_bytes(seq,sequence.encode())
    for name,before,after in [('SCHEDULER_FIXTURE',original.read_text(),text),('SCHEDULER_ACTOR',old_actor.read_text(),actor),('SCHEDULER_SEQUENCE',(root/'source_archive/tests/platform_guard_checks.py').read_text(),sequence)]:
        path=root/(name+'.diff');atomic_bytes(path,''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True))).encode());inputs.append(descriptor(path))
    inputs.extend(descriptor(p) for p in [fixture,entry,seq,root/'SCHEDULER_NATIVE_INPUT.json',root/'source_archive/tests/fault_scheduler_checks.py']);pins.append(binding['receipt'])
    return fixture,entry

def analyze_scheduler(root):
    from .platform_guard_model import analyze_guard
    analyze_guard(root);q=load(root/'QA.json');d=load(root/'SCHEDULER_QA.json');case=load(root/'PLATFORM_GUARD_INPUT.json')['case']
    assert d['dma_csr_model_not_vendor_dma_ip'] and d['normal_dma_cache_device_hooks_are_fakes'] and d['test_only_hms_context_bridge'] and not d['buffer_reclaimed']
    if case:
        assert d['scheduler']['stopped']==1 and d['scheduler']['errors']==0 and d['scheduler']['stop_requests']==1
        assert d['guard']['bank_valid']==1 and d['dma']['phase']==3 and d['dma']['isolated']==1 and d['dma']['stop_written']==3
        rows=d['rows'];irq=next(i for i,v in enumerate(rows) if v['kind']==44 and v['offset']==8 and v['data']&2)
        assert [(v['kind'],v['offset']) for v in rows[irq+1:irq+5]]==[(50,0),(51,0),(50,48),(51,48)]
        assert all(v['mixed_owner_before_access'][:2]==[6,4] for v in rows[irq+1:])
        assert d['hms'][:12]==[5,6,4,8,1,0,1,2,2,2,1,int(case not in [2,3])]
    else:
        assert d['scheduler']['errors']==d['scheduler']['stopped']==0 and d['dma']['phase']==1 and d['hms'][4]==9
        assert not any(v['kind'] in [50,51] for v in d['rows'])
    q.update(status='PASS_FRESH_IRQ_DMA_FAULT_SCHEDULER_FULL_TOP_MODEL',scheduler=descriptor(root/'SCHEDULER_QA.json'),real_stop_backend_xil_io_redirected=True,dma_register_model_not_vendor_dma=True,physical_halt_or_rf_stop_qualified=False)
    atomic_json(root/'QA.json',q)
