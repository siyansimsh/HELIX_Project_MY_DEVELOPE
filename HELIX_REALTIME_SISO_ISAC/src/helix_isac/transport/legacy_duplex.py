"""Full legacy MAC upload plus constructed RF-return AXIS, no ADC/RF claim."""
import difflib
from .legacy_rx import prepare as legacy_prepare,analyze as legacy_analyze
from ..storage import atomic_bytes,atomic_json,descriptor,load


def replace_once(text,old,new):
    assert text.count(old)==1,(old,text.count(old))
    return text.replace(old,new,1)


def prepare(root):
    legacy_prepare(root,original=False);work=root/'work';archive=root/'source_archive'
    limits=work/'LEGACY_FIXTURE.vh';limits.write_text(limits.read_text().replace('stream_manager_candidate','stream_manager_cdc_candidate'))
    binding=load(root/'LEGACY_INPUT.json');binding['limits']=descriptor(limits)
    binding['clocks_ns']['rf_by_case']=[4.069,9.4]
    binding['stream_manager_kind']='stream_manager_cdc_candidate'
    atomic_json(root/'LEGACY_INPUT.json',binding)
    original=archive/'tests/rtl/legacy_rx_tb.sv';text=original.read_text()
    text=replace_once(text,'module legacy_rx_tb;','module legacy_duplex_tb;')
    text=replace_once(text,'RESULT PASS legacy_rx_tb','RESULT PASS legacy_duplex_tb')
    text=replace_once(text,'always #2.0345 rf_clk=~rf_clk;','always #(ID==0?2.0345:4.7) rf_clk=~rf_clk;')
    anchor=' eth_mac_10g_fifo #('
    declarations='''
 reg [63:0] return_input_data=64'ha17e000000000000;reg return_input_valid=1,return_input_last=0;
 wire return_input_ready,return_output_valid,return_output_last,return_output_user;
 wire [63:0] return_output_data;reg return_allow=0,return_ready=0;
 integer return_inputs=0,return_outputs=0,return_hidden=0,return_input_file,return_output_file,return_index;
 reg return_hold=0;reg [65:0] return_held;
 always @(negedge clk)return_ready=return_allow && cycle%9!=0;
 initial begin
  for(return_index=0;return_index<113;return_index=return_index+1)begin
   @(negedge rf_clk);return_input_data=64'ha17e000000000000+return_index;return_input_last=return_index%7==6;
   do begin @(posedge rf_clk);end while(return_input_ready!==1'b1);
  end
  @(negedge rf_clk);return_input_valid=0;
 end
'''
    text=replace_once(text,anchor,declarations+anchor)
    text=replace_once(text,".s01_rf_axis_tdata(64'd0),.s01_rf_axis_tlast(1'b0),.s01_rf_axis_tvalid(1'b0),",
        '.s01_rf_axis_tdata(return_input_data),.s01_rf_axis_tlast(return_input_last),.s01_rf_axis_tvalid(return_input_valid),.s01_rf_axis_tready(return_input_ready),')
    text=replace_once(text,".m00_udp_axis_tready(1'b1),",'.m00_udp_axis_tdata(return_output_data),.m00_udp_axis_tvalid(return_output_valid),.m00_udp_axis_tlast(return_output_last),.m00_udp_axis_tuser(return_output_user),.m00_udp_axis_tready(return_ready),')
    anchor='   if(rx_good)good=good+1;'
    checks='''
   if(return_hold && (!return_output_valid || {return_output_user,return_output_last,return_output_data}!==return_held))$fatal(1,"return held output changed");
   return_hold=return_output_valid&&!return_ready;return_held={return_output_user,return_output_last,return_output_data};
   if(return_output_valid&&return_ready)begin
    if(return_output_user!==1'b1)$fatal(1,"return source tag changed");
    $fdisplay(return_output_file,"%016h %1h %1h",return_output_data,return_output_last,return_output_user);return_outputs=return_outputs+1;
   end
   if(sm.packet_fragmentation_RX.axis_register_slice_0.s_axis_tvalid && sm.packet_fragmentation_RX.axis_register_slice_0.s_axis_tready && !sm.rx2udp_tready)return_hidden=return_hidden+1;
'''
    text=replace_once(text,anchor,anchor+checks)
    anchor='  rf_cycle=rf_cycle+1;'
    checks='''
  if(!resetn && return_input_ready)$fatal(1,"return input READY during cold reset");
  if(return_input_valid&&return_input_ready)begin
   if(!sm.rx_init_pipe[1] || !resetn)$fatal(1,"return acceptance before synchronized arm");
   $fdisplay(return_input_file,"%016h %1h",return_input_data,return_input_last);return_inputs=return_inputs+1;
  end
'''
    text=replace_once(text,anchor,anchor+checks)
    anchor='  raw_file=$fopen'
    text=replace_once(text,anchor,'  return_input_file=$fopen($sformatf("RETURN_IN_%0d.hex",ID),"w");return_output_file=$fopen($sformatf("RETURN_OUT_%0d.hex",ID),"w");\n'+anchor)
    anchor='  repeat(1024)@(negedge clk);'
    text=replace_once(text,anchor,'''  bus.write_reg(4,8,15,0,2,response);if(response)$fatal(1,"return MSS response");
  bus.write_reg(8,4,15,0,2,response);if(response)$fatal(1,"return IFG response");
  bus.write_reg(12,96,15,0,2,response);if(response)$fatal(1,"return TS response");
'''+anchor)
    text=text.replace("32'h40000000","32'hc0000000")
    anchor='    repeat(150)@(negedge clk);rf_allow=1;'
    text=replace_once(text,anchor,'''    bus.write_reg(4,7,15,0,2,response);if(response)$fatal(1,"active return MSS response");
    bus.write_reg(8,9,15,0,2,response);if(response)$fatal(1,"active return IFG response");
    bus.write_reg(12,11,15,0,2,response);if(response)$fatal(1,"active return TS response");
    repeat(150)@(negedge clk);rf_allow=1;return_allow=1;''')
    text=replace_once(text,'wait(rf_outputs>=1536);','wait(rf_outputs>=1536 && return_outputs>=96);')
    text=replace_once(text,'if(rf_outputs!=1536)','if(rf_outputs!=1536 || return_outputs!=96)')
    text=replace_once(text,'wait(rf_outputs>=1552);','wait(rf_outputs>=1552 && return_outputs>=112);')
    text=replace_once(text,'if(rf_outputs!=1552)','if(rf_outputs!=1552 || return_outputs!=112)')
    anchor='     bus.write_reg(24,16,15,0,2,response);'
    text=replace_once(text,anchor,'''     bus.write_reg(4,1,15,0,2,response);if(response)$fatal(1,"second return MSS response");
     bus.write_reg(8,2,15,0,2,response);if(response)$fatal(1,"second return IFG response");
     bus.write_reg(12,16,15,0,2,response);if(response)$fatal(1,"second return TS response");
'''+anchor)
    anchor='     bus.write_reg(24,1,15,0,2,response);'
    text=replace_once(text,anchor,'     bus.write_reg(12,1,15,0,2,response);if(response)$fatal(1,"third return TS response");\n'+anchor)
    anchor='$fclose(header_file);done=1;'
    text=replace_once(text,anchor,'''$fclose(header_file);
  $fclose(return_input_file);$fclose(return_output_file);
  out=$fopen($sformatf("RETURN_COUNTS_%0d.json",ID),"w");
  $fdisplay(out,"{\\"input_words\\":%0d,\\"output_words\\":%0d,\\"hidden_captures\\":%0d}",return_inputs,return_outputs,return_hidden);$fclose(out);done=1;''')
    text=replace_once(text,'initial begin #2000000;if(!done)$fatal(1,"legacy model bound");end','''initial begin #2000000;if(!done)begin
   $display("RETURN_DEBUG id%0d trigger%b arst%b fsm%0d init%b launch%b pipe%b valid%b ready%b fifo_ready%b fifo_reset%b activeN%0d inputN%0d retin%0d retout%0d",ID,sm.packet_fragmentation_RX.trigger,sm.packet_fragmentation_RX.arst,sm.packet_fragmentation_RX.state_w,rx_init,sm.rx_init_launch,sm.rx_init_pipe,return_input_valid,return_input_ready,sm.rf_tready,sm.rx_arst_in_s,sm.packet_fragmentation_RX.transfer_active,sm.packet_fragmentation_RX.input_accepted,return_inputs,return_outputs);
   $fatal(1,"legacy model bound");end end''')
    generated=root/'legacy_duplex_tb.sv';atomic_bytes(generated,text.encode())
    diff=''.join(difflib.unified_diff(original.read_text().splitlines(True),text.splitlines(True),fromfile=str(original),tofile=str(generated)))
    atomic_bytes(root/'DUPLEX_FIXTURE.diff',diff.encode())
    atomic_json(root/'DUPLEX_INPUT.json',dict(original=descriptor(original),generated=descriptor(generated),diff=descriptor(root/'DUPLEX_FIXTURE.diff'),
        upload_input=descriptor(root/'LEGACY_INPUT.json'),limits=descriptor(limits),rf_return_kind='CONSTRUCTED_AXIS_WORDS_NOT_ADC_OR_DECODER',
        return_transfers=[96,16,1],return_mss=[8,1,1],rf_clock_ns=[4.069,9.4],
        slower_clock_case_is_stress_not_physical_binding=True,hardware_accessed=False))


def analyze(root,*,return_tx=False):
    legacy_analyze(root,return_tx=return_tx);base=load(root/'LEGACY_RX_QA.json');rows=[]
    for case in [0,1]:
        work=root/'work';counts=load(work/f'RETURN_COUNTS_{case}.json')
        expected=[0xa17e000000000000+i for i in range(113)]
        inp=[tuple(int(s,16)for s in line.split())for line in(work/f'RETURN_IN_{case}.hex').read_text().splitlines()]
        out=[tuple(int(s,16)for s in line.split())for line in(work/f'RETURN_OUT_{case}.hex').read_text().splitlines()]
        assert [r[0]for r in inp]==[r[0]for r in out]==expected
        assert [r[1]for r in out]==[int(i>=96 or i%8==7)for i in range(113)]
        assert all(r[2]==1 for r in out)
        assert counts==dict(input_words=113,output_words=113,hidden_captures=0)
        rows.append(dict(case=case,counts=counts,input=descriptor(work/f'RETURN_IN_{case}.hex'),
            output=descriptor(work/f'RETURN_OUT_{case}.hex'),counter_file=descriptor(work/f'RETURN_COUNTS_{case}.json')))
    atomic_json(root/'LEGACY_DUPLEX_QA.json',dict(status='PASS_DUPLEX_CONSTRUCTED_RF_RETURN_AND_MAC_UPLOAD',
        input=descriptor(root/'DUPLEX_INPUT.json'),upload_qa=descriptor(root/'LEGACY_RX_QA.json'),returns=rows,
        constructed_return_words=226,adc_or_decoder_executed=False,actual_c_actor_executed=return_tx,
        physical_reset_or_cdc_or_25ms_qualified=False,hardware_accessed=False,rf_operations=0))
