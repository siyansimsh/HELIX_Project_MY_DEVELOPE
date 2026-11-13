`timescale 1ns/1fs
module rx72_boundary_tb;
 reg clk=0;always #2.034505208 clk=~clk;
 reg rf_resetn=0,axi_resetn=0,axis_resetn=0,global_start=1,profile_ok=0;
 reg bind_valid=1;
 reg [31:0] din_re=0,din_im=0;reg din_valid=0,din_last=0;
 wire in_re_ready,in_im_ready;
 wire [11:0] count_sc;wire [4:0] count_symbol;
 wire fifo_error,marker,rv,iv,rl,il;wire [31:0] re_data,im_data;wire [3:0] rk,ik;
 wire [11:0] awaddr,araddr;wire awvalid,awready,wvalid,wready,bvalid,bready,arvalid,arready,rvalid,rready;
 wire [31:0] wdata,rdata;wire [3:0] wstrb;wire [1:0] bresp,rresp;
 OFDM_demod_TOP_v3_wrp reference (
  .GlobalStart(global_start),.countSCOut(count_sc),.countOFDMOut(count_symbol),.fifoErrorOut(fifo_error),.triggerOut(marker),
  .s00_axi_aclk(clk),.s00_axi_aresetn(axi_resetn),.s00_axi_awaddr(awaddr[3:0]),.s00_axi_awprot(3'd0),.s00_axi_awvalid(awvalid),.s00_axi_awready(awready),
  .s00_axi_wdata(wdata),.s00_axi_wstrb(wstrb),.s00_axi_wvalid(wvalid),.s00_axi_wready(wready),.s00_axi_bresp(bresp),.s00_axi_bvalid(bvalid),.s00_axi_bready(bready),
  .s00_axi_araddr(araddr[3:0]),.s00_axi_arprot(3'd0),.s00_axi_arvalid(arvalid),.s00_axi_arready(arready),.s00_axi_rdata(rdata),.s00_axi_rresp(rresp),.s00_axi_rvalid(rvalid),.s00_axi_rready(rready),
  .s00_axis_aclk(clk),.s00_axis_aresetn(rf_resetn),.s00_axis_tready(in_re_ready),.s00_axis_tdata(din_re),.s00_axis_tkeep(4'hf),.s00_axis_tlast(din_last),.s00_axis_tvalid(din_valid),
  .s01_axis_aclk(clk),.s01_axis_aresetn(rf_resetn),.s01_axis_tready(in_im_ready),.s01_axis_tdata(din_im),.s01_axis_tkeep(4'hf),.s01_axis_tlast(din_last),.s01_axis_tvalid(din_valid),
  .m00_axis_aclk(clk),.m00_axis_aresetn(rf_resetn),.m00_axis_tvalid(rv),.m00_axis_tdata(re_data),.m00_axis_tkeep(rk),.m00_axis_tlast(rl),.m00_axis_tready(1'b1),
  .m01_axis_aclk(clk),.m01_axis_aresetn(rf_resetn),.m01_axis_tvalid(iv),.m01_axis_tdata(im_data),.m01_axis_tkeep(ik),.m01_axis_tlast(il),.m01_axis_tready(1'b1));
 isq_register_bfm bus(.axi_clk(clk),.s_awaddr(awaddr),.s_awvalid(awvalid),.s_awready(awready),.s_wdata(wdata),.s_wstrb(wstrb),.s_wvalid(wvalid),.s_wready(wready),
  .s_bresp(bresp),.s_bvalid(bvalid),.s_bready(bready),.s_araddr(araddr),.s_arvalid(arvalid),.s_arready(arready),.s_rdata(rdata),.s_rresp(rresp),.s_rvalid(rvalid),.s_rready(rready));
 wire fire,sof,last;wire [63:0] event_data;wire [7:0] keep;wire [31:0] tap_faults,source_faults;
 wire [63:0] starts,complete;wire active;
 rx72_grid_tap tap(.clk(clk),.resetn(rf_resetn),.enable(1'b1),.profile_ok(profile_ok),.re_data(re_data),.im_data(im_data),.re_valid(rv),.im_valid(iv),
  .re_ready(1'b1),.im_ready(1'b1),.re_last(rl),.im_last(il),.re_keep(rk),.im_keep(ik),.count_sc(count_sc),.count_symbol(count_symbol),.marker(marker),.fifo_error(fifo_error),
  .event_fire(fire),.event_data(event_data),.event_keep(keep),.event_sof(sof),.event_last(last),.source_faults(source_faults),.faults(tap_faults),.observed_starts(starts),.observed_complete(complete),.active(active));
 wire [63:0] out_data;wire out_valid,out_last;wire [7:0] out_keep;reg out_ready=0;wire [31:0] producer_faults;
 wire sent_valid;wire [63:0] sent_epoch,sent_sequence,producer_epoch,issued;
 rxm1_producer producer(.clk(clk),.rf_resetn(rf_resetn),.axis_resetn(axis_resetn),.bind_valid(bind_valid),.bind_nonce(64'h123456789abcdef0),
  .input_fire(fire),.input_data(event_data),.input_keep(keep),.input_sof(sof),.input_last(last),.input_lost(1'b0),.source_faults(source_faults),
  .meta_flags(32'd0),.meta_tick(64'd0),.meta_sync_epoch(64'd0),.meta_cfo_epoch(64'd0),.meta_cpe_epoch(64'd0),.meta_nco_epoch(64'd0),.meta_clock_epoch(64'd0),
  .meta_tick_num(32'd0),.meta_tick_den(32'd0),.meta_tick_domain(32'd0),.faults(producer_faults),.epoch(producer_epoch),.issued_sequence(issued),
  .m_data(out_data),.m_valid(out_valid),.m_last(out_last),.m_keep(out_keep),.m_ready(out_ready),.sent_valid(sent_valid),.sent_epoch(sent_epoch),.sent_sequence(sent_sequence));
 integer ref_file,wire_file,sent_file,summary_file,input_file;
 integer cycles=0,phase=0,input_count=0,ref_count=0,packet_count=0,sent_count=0,stalls=0,phase_ref=0;
 integer k,n,sent,word_index;reg [31:0] value;reg [1:0] response;reg done=0;
 reg held=0;reg [63:0] held_data;reg held_last;
 function automatic [31:0] input_re(input integer sample_index,input integer p,input is_first);
  reg [15:0] a,b;
  begin a=(sample_index*13+p*5000)&16'hfffe;b=(sample_index*7+p*7777+100)&16'hfffe;input_re={b[15:1],is_first,a[15:1],is_first};end
 endfunction
 function automatic [31:0] input_im(input integer sample_index,input integer p);
  reg [15:0] a,b;
  begin a=sample_index*19+p*10000+9;b=sample_index*23+p*1234+88;input_im={b,a};end
 endfunction
 always @(negedge clk)out_ready=(cycles%19>3 && cycles%71!=18);
 always @(posedge clk)begin
  cycles=cycles+1;
  if(rf_resetn && (fifo_error || tap_faults!=0 || producer_faults!=0))$fatal(1,"reference/tap/producer fault phase=%0d ref=%0d sc=%0d symbol=%0d f=%h/%h/%h",phase,phase_ref,count_sc,count_symbol,fifo_error,tap_faults,producer_faults);
  if(din_valid && rf_resetn)begin
   if(!in_re_ready || !in_im_ready)$fatal(1,"reference input backpressure changed");
   $fdisplay(input_file,"%0d %0d %08x %08x %1x",phase,cycles,din_re,din_im,din_last);input_count=input_count+1;
  end
  if(rv && rf_resetn)begin
   if(!iv || rk!=15 || ik!=15 || count_sc!=phase_ref%870+1 || count_symbol!=(phase_ref/870)%14+1 || marker!=(phase_ref%12180==0) || rl!=(phase_ref%12180==12179) || il!=rl)
    $fatal(1,"reference boundary disagrees phase=%0d word=%0d sc=%0d sym=%0d marker=%h last=%h/%h",phase,phase_ref,count_sc,count_symbol,marker,rl,il);
   if(!fire || event_data!={im_data,re_data} || sof!=marker || last!=rl)$fatal(1,"tap changed an accepted reference token");
   $fdisplay(ref_file,"%0d %0d %0d %0d %016x %1x %1x",phase,cycles,count_sc,count_symbol,{im_data,re_data},rl,marker);
   phase_ref=phase_ref+1;ref_count=ref_count+1;
  end
  if(held && axis_resetn && (!out_valid || out_data!==held_data || out_last!==held_last || out_keep!=255))$fatal(1,"output changed under stall");
  held=axis_resetn && out_valid && !out_ready;held_data=out_data;held_last=out_last;if(held)stalls=stalls+1;
  if(out_valid && out_ready)begin $fdisplay(wire_file,"%016x %1x",out_data,out_last);if(out_last)packet_count=packet_count+1;end
  if(sent_valid)begin $fdisplay(sent_file,"%016x %016x",sent_epoch,sent_sequence);sent_count=sent_count+1;end
 end
 initial begin
  ref_file=$fopen("REFERENCE_EVENTS.hex","w");wire_file=$fopen("WIRE.hex","w");sent_file=$fopen("SENT.hex","w");input_file=$fopen("INPUT.hex","w");
  repeat(12)@(negedge clk);bind_valid=0;axi_resetn=1;axis_resetn=1;
  bus.write_reg(0,176|(144<<9)|(14<<18),15,0,0,response);if(response!=0)$fatal(1,"CP config rejected");
  bus.write_reg(4,153|(1894<<12),15,0,0,response);if(response!=0)$fatal(1,"null config rejected");
  bus.read_reg(0,0,value,response);if(response!=0 || value!=(176|(144<<9)|(14<<18)))$fatal(1,"CP readback mismatch");
  bus.read_reg(4,0,value,response);if(response!=0 || value!=(153|(1894<<12)))$fatal(1,"null readback mismatch");
  profile_ok=1;repeat(16)@(negedge clk);
  $display("PASS original_reference_wrapper_axi_configuration_readback");
  for(phase=0;phase<8;phase=phase+1)begin
   if(phase>0)begin rf_resetn=0;repeat(16)@(negedge clk);end
   phase_ref=0;rf_resetn=1;sent=0;k=0;
   while(sent<46080)begin
    @(negedge clk);din_valid=0;din_last=0;din_re[0]=0;din_re[16]=0;
    if((k+phase)%8==0)begin
     din_valid=1;din_re=input_re(sent,phase,sent%15360==0);din_im=input_im(sent,phase);din_last=sent%15360==15359;sent=sent+1;
    end
    k=k+1;
   end
   @(negedge clk);din_valid=0;din_last=0;din_re[0]=0;din_re[16]=0;
   n=0;while(sent_count<(phase+1)*3)begin @(negedge clk);n=n+1;if(n>200000)$fatal(1,"missing reference output phase=%0d words=%0d sent=%0d tap=%h",phase,phase_ref,sent_count,tap_faults);end
   repeat(100)@(negedge clk);
   if(phase_ref!=36540 || producer_epoch!=phase+1 || issued!=3 || tap_faults!=0 || producer_faults!=0)$fatal(1,"phase denominator");
   $display("PASS sparse_phase_%0d_three_grids_without_intergrid_reset",phase);
  end
  if(ref_count!=292320 || packet_count!=288 || sent_count!=24 || input_count!=368640 || starts!=24 || complete!=24 || stalls==0)$fatal(1,"final denominator");
  summary_file=$fopen("COUNTS.json","w");
  $fdisplay(summary_file,"{\"reference_beats\":%0d,\"input_beats\":%0d,\"packets\":%0d,\"sent_grids\":%0d,\"stalls\":%0d,\"tap_faults\":%0d,\"producer_faults\":%0d}",ref_count,input_count,packet_count,sent_count,stalls,tap_faults,producer_faults);
  $fclose(summary_file);$fclose(ref_file);$fclose(wire_file);$fclose(sent_file);$fclose(input_file);
  done=1;$display("RESULT PASS rx72_boundary_tb");$finish;
 end
 initial begin #30000000;$fatal(1,"reference boundary simulation deadline");end
endmodule
