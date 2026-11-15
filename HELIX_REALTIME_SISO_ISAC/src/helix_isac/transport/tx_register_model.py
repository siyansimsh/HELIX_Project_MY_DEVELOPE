"""TCR1 AXI + actual Host actor + original TX slaves + TCC1 model binding."""
import difflib,re
from ..storage import load,checked,descriptor,atomic_bytes,atomic_json
from . import tx_profile_model
from .tx_continuous_bank import Bank


def prepare(root,pins,inputs):
    hdl,sv,libraries=tx_profile_model.prepare(root,pins,inputs)
    tb=root/'source_archive/tests/rtl';rtl=root/'source_archive/src/helix_isac/transport/rtl'
    original=tb/'tx_profile_tb.sv';template=tb/'tx_register_extra.vh';text=original.read_text()
    text=text.replace('module tx_profile_tb;','module tx_register_tb;').replace('localparam N=16;','localparam N=27;')
    start=text.index(' reg [N-1:0] wr_go=');end=text.index(' generate for(g=',start)
    driver_declarations=text[start:end];text=text[:start]+text[end:]
    text=text.replace(' genvar g;generate',driver_declarations+template.read_text()+'\n genvar g;generate',1)
    # Serialize shared data-stimulus tasks after the independent fault matrix.
    # All RF clocks keep running. This avoids reentrant static task arguments
    # without automatic-variable event controls in the XSim elaborator.
    text=text.replace('0:begin grid(16);grid(16);end','0:begin wait(rtl_done);grid(16);grid(16);end',1)
    text=text.replace('tx_profiled_owner #','tx_register_candidate #').replace('.rf_resetn(cmd_resetn)','.rf_resetn(owner_resetn[g])')
    start=text.index('.command_valid(command_valid[g])');end=text.index('   .s_data(',start)
    connections=['.axi_resetn(axi_resetn[g])','.frontend_faults(frontend_faults[g])',
                 '.bank_valid(bank_valid[g])','.command_fault(command_fault[g])','.bank_words(bank_words[g])']
    connections+=['.t_'+name+'(t_'+name+'[g])'for name in ['awaddr','araddr','awvalid','awready','wdata','wstrb','wvalid','wready','bresp','bvalid','bready','arvalid','arready','rdata','rresp','rvalid','rready']]
    text=text[:start]+','.join(connections)+',\n'+text[end:]
    request=r''' task request(input integer n,input [7:0] op,input [63:0] cookie,seq,input string label);integer w,f;reg [1407:0] observed;begin
  wait_state(n,1,1);stage_request(n,op,cookie,seq);tw(n,64,1,15,0);wait_state(n,2,2);read_bank(n,observed);
  check(observed===bank_words[n]&&observed[8*32+:64]==cookie&&!command_fault[n],"AXI reads of same frozen RF bank");
  f=$fopen($sformatf("BANK_%s.hex",label),"w");for(w=0;w<44;w++)$fdisplay(f,"%08h",observed[w*32+:32]);$fclose(f);
  if(bank_count!=0)$fdisplay(bank_file,",");
  $fdisplay(bank_file,"{\"label\":\"%s\",\"file\":\"BANK_%s.hex\",\"instance\":%0d,\"cookie\":%0d,\"nonce\":%0d,\"epoch\":%0d,\"op\":%0d}",label,label,n,cookie,64'h1122334400000000+n,op==4?0:1,op);bank_count++;
  release_tcr(n,cookie,0);wait_state(n,10,0);
 end endtask'''
    text,count=re.subn(r' task request\(.*? end endtask',lambda m:request,text,count=1,flags=re.S);assert count==1
    text=text.replace('#200;cmd_resetn=1;','#200;cmd_resetn=1;axi_resetn={N{1\'b1}};owner_resetn={N{1\'b1}};')
    assert text.count('for(i=0;i<N;i++)')==1;text=text.replace('for(i=0;i<N;i++)','for(i=0;i<16;i++)')
    ending=r'''frontend_matrix();rtl_done=1;wait(host_done);
  fd=$fopen("TX_REGISTER_HOST_COUNTS.json","w");
  $fdisplay(fd,"{\"writes\":%0d,\"reads\":%0d,\"faults\":%0d,\"profile_ready\":%0d,\"frontend_faults\":%0d,\"submitted\":%0d,\"bank_valid\":%0d,\"bus_epoch\":%0d}",writes[16],reads[16],faults[16],profile_ready[16],frontend_faults[16],submitted[16],bank_valid[16],frontend_bus_epoch[16]);$fclose(fd);
  fd=$fopen("TX_REGISTER_EXTRA_COUNTS.json","w");$fdisplay(fd,"{\"writes\":%0d,\"reads\":%0d}",writes[25],reads[25]);$fclose(fd);
  $display("RESULT PASS tx_register_tb");$finish;'''
    assert '$display("RESULT PASS tx_profile_tb");$finish;'in text
    text=text.replace('$display("RESULT PASS tx_profile_tb");$finish;',ending).replace('#1000000;','#1000000000;')
    generated=root/'tx_register_tb.sv';atomic_bytes(generated,text.encode())
    diff=''.join(difflib.unified_diff(original.read_text().splitlines(True),text.splitlines(True),fromfile='archived/tx_profile_tb.sv',tofile='generated/tx_register_tb.sv'))
    atomic_bytes(root/'TX_REGISTER_FIXTURE.diff',diff.encode())
    sv=sv[:-1]+[rtl/'tx_register_frontend.sv',rtl/'tx_register_candidate.sv',generated]
    atomic_json(root/'TX_REGISTER_INPUT.json',dict(schema='HELIX_TX_REGISTER_INPUT_V1',
        original_fixture=descriptor(original),extra_fixture=descriptor(template),generated_fixture=descriptor(generated),
        fixture_diff=descriptor(root/'TX_REGISTER_FIXTURE.diff'),profile_input=descriptor(root/'TX_PROFILE_INPUT.json'),
        actual_host_actor=descriptor(root/'source_archive/tests/tx_register_host_checks.py'),
        instances=27,profile_cases=16,frontend_cases=10,host_case=16,
        dimensions=dict(grid=4,cp=3,dac=6),full_dsp_connected=False,physical_or_rf_qualified=False))
    inputs.append(descriptor(root/'TX_REGISTER_INPUT.json'))
    return hdl,sv,libraries


def analyze(root):
    work=root/'work';profile_dir=root/'profile_analysis';profile_dir.mkdir()
    tx_profile_model.analyze(root,output_root=profile_dir);profile=load(profile_dir/'QA.json')
    cases=load(work/'TX_FRONTEND_CASES.json');assert [r['case']for r in cases]==list(range(17,27))
    assert [r['faults']for r in cases]==[20,24,24,24,0,80,24,25,48,0]
    assert [r['submitted']for r in cases]==[0,0,1,1,0,1,1,0,1,1]
    assert [r['bank_valid']for r in cases]==[0,0,1,0,0,1,1,0,1,1]
    assert [r['bus_epoch']for r in cases]==[1,1,1,1,1,2,1,1,1,1]
    assert [r['rf_epoch']for r in cases]==[1]*9+[2]
    raw=[]
    for index in [19,22,26]:
        a=work/f'FRONT_{index}_before.hex';b=work/f'FRONT_{index}_after.hex';assert a.read_bytes()==b.read_bytes()
        bank=Bank(tuple(int(s,16)for s in b.read_text().splitlines()));assert bank.cookie==(0x100000001 if index==19 else index)and bank.epoch==1
        raw.append(dict(case=index,before=descriptor(a),after=descriptor(b)))
    bank=Bank(tuple(int(s,16)for s in (work/'FRONT_23_after.hex').read_text().splitlines()));assert bank.u64(38)==0x1122334400000017
    bank=Bank(tuple(int(s,16)for s in (work/'FRONT_25_after.hex').read_text().splitlines()));assert not bank.flags&258
    counts=load(work/'TX_REGISTER_HOST_COUNTS.json');assert counts==dict(writes=4,reads=12,faults=0,profile_ready=1,frontend_faults=0,submitted=5,bank_valid=0,bus_epoch=1)
    extra=load(work/'TX_REGISTER_EXTRA_COUNTS.json');assert extra==dict(writes=4,reads=12)
    host=load(root/'HOST_TX_QA.json');assert host['status']=='PASS_ACTUAL_HOST_TCR1_AXI_TCC1'and host['first_error']is None
    assert len(host['banks'])==5 and len(host['terminal_attempts'])==7
    for pin in host['terminal_attempts']:
        attempt=load(checked(pin));assert attempt['status']=='PASS'and attempt['phase']=='terminal'
    prepared=host['prepared_end'];prepared_attempt=load(checked(prepared['barrier']))
    assert(prepared_attempt['operation'],prepared_attempt['disposition'])==('PREPARE_END','END_STAGED_NOT_SUBMITTED')
    assert len(prepared_attempt['io'])==prepared['staging_transactions']==16
    assert prepared['no_submit_during_prepare']and prepared['original_deadline_preserved']and prepared['rf_effect_not_claimed_by_prepare']
    end_attempt=next(load(checked(pin))for pin in host['terminal_attempts']if load(checked(pin))['operation']=='END')
    assert end_attempt['deadline_us']==prepared_attempt['deadline_us']
    assert(end_attempt['io'][0]['kind'],end_attempt['io'][0]['offset'],end_attempt['io'][0]['value'])==('W',64,1)
    banks=[Bank(tuple(int(s,16)for s in checked(pin).read_text().splitlines()))for pin in host['banks']]
    for b,op,cookie in zip(banks,[4,1,4,2,4],range(1,6)):
        b.verify(cookie=cookie,nonce=host['nonce'],epoch=0 if cookie==1 else 1,operation=op,transport_fault=False,profile=tx_profile_model.TOKEN if op in [1,2]else None,context_epoch=1)
    assert banks[0].stages==(0,0,0,0,0,0)and banks[2].stages==(2,2,2,2,0,0)
    assert banks[-1].stages==(2,2,2,2,2,2)and banks[-1].flags&8
    atomic_json(root/'QA.json',dict(status='PASS_HOST_TCR1_AXI_ORIGINAL_PROFILE_TCC1_COMPOSITION',
        input=descriptor(root/'TX_REGISTER_INPUT.json'),profile_qa=descriptor(profile_dir/'QA.json'),profile_cases=16,profile_banks=14,
        frontend_cases=cases,frozen_bank_comparisons=raw,host_qa=descriptor(root/'HOST_TX_QA.json'),host_counts=counts,extra_counts=extra,
        original_tx_slave_writes=sum(c['writes']for c in profile['cases'])+counts['writes']+extra['writes'],
        original_tx_slave_reads=sum(c['reads']for c in profile['cases'])+counts['reads']+extra['reads'],
        actual_host_backend=True,actual_axi_frontend=True,actual_original_slaves=True,actual_tcc1=True,
        prepared_end_staging_and_submit_verified=True,
        fixture_transport='immutable local files to real AXI BFM; software association is not device-echoed address',
        deadline_scope='Host operation allows 10s for fsync/file IPC; no 25ms qualification',
        historical_bank_cannot_prove_current_epoch=True,full_sdk_or_dsp_continuous_qualified=False,
        new_composition_timing_qualified=False,physical_or_rf_qualified=False,hardware_accessed=False,rf_operations=0))
