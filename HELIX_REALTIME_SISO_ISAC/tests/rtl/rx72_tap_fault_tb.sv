`timescale 1ns/1ps
module rx72_tap_fault_tb;
 localparam N=16;
 reg clk=0;always #5 clk=~clk;
 reg [N-1:0] resetn=0,enable={N{1'b1}},profile_ok={N{1'b1}},rv=0,iv=0,rr={N{1'b1}},ir={N{1'b1}},rl=0,il=0,marker={N{1'b1}},fifo_error=0;
 reg [N-1:0][31:0] re_data,im_data=0;reg [N-1:0][3:0] rk,ik;
 reg [N-1:0][11:0] sc;reg [N-1:0][4:0] sym;
 wire [N-1:0] fire,sof,last,active;wire [N-1:0][63:0] data,starts,complete;wire [N-1:0][7:0] keep;
 wire [N-1:0][31:0] faults,source_faults;
 integer j,f;reg done=0;
 genvar g;
 generate for(g=0;g<N;g=g+1)begin:units
  rx72_grid_tap dut(.clk(clk),.resetn(resetn[g]),.enable(enable[g]),.profile_ok(profile_ok[g]),.re_data(re_data[g]),.im_data(im_data[g]),
   .re_valid(rv[g]),.im_valid(iv[g]),.re_ready(rr[g]),.im_ready(ir[g]),.re_last(rl[g]),.im_last(il[g]),.re_keep(rk[g]),.im_keep(ik[g]),
   .count_sc(sc[g]),.count_symbol(sym[g]),.marker(marker[g]),.fifo_error(fifo_error[g]),.event_fire(fire[g]),.event_data(data[g]),.event_keep(keep[g]),
   .event_sof(sof[g]),.event_last(last[g]),.source_faults(source_faults[g]),.faults(faults[g]),.observed_starts(starts[g]),.observed_complete(complete[g]),.active(active[g]));
 end endgenerate
 wire out_valid;wire [31:0] producer_faults;wire [63:0] aborted;
 reg axis_resetn=0,bind_valid=1;
 rxm1_producer producer(.clk(clk),.rf_resetn(resetn[0]),.axis_resetn(axis_resetn),.bind_valid(bind_valid),.bind_nonce(64'h123456789abcdef0),
  .input_fire(fire[0]),.input_data(data[0]),.input_keep(keep[0]),.input_sof(sof[0]),.input_last(last[0]),.input_lost(1'b0),.source_faults(source_faults[0]),
  .meta_flags(32'd0),.meta_tick(64'd0),.meta_sync_epoch(64'd0),.meta_cfo_epoch(64'd0),.meta_cpe_epoch(64'd0),.meta_nco_epoch(64'd0),.meta_clock_epoch(64'd0),
  .meta_tick_num(32'd0),.meta_tick_den(32'd0),.meta_tick_domain(32'd0),.faults(producer_faults),.last_aborted_sequence(aborted),.m_valid(out_valid),.m_ready(1'b1));
 task good(input integer u);begin @(negedge clk);rv[u]=1;iv[u]=1;end endtask
 task stop_valid(input integer u);begin @(negedge clk);rv[u]=0;iv[u]=0;end endtask
 task expect_error(input integer u,input [31:0] mask);begin
  #1;if(source_faults[u]!=mask || fire[u])$fatal(1,"same-edge fault missing u=%0d got=%h expected=%h",u,source_faults[u],mask);
  @(negedge clk);rv[u]=0;iv[u]=0;if(faults[u]!=mask)$fatal(1,"fault not retained unit %0d",u);
 end endtask
 always @(posedge clk)if(out_valid)$fatal(1,"bad reference tail emitted a supposedly complete bank");
 initial begin
  for(j=0;j<N;j=j+1)begin re_data[j]=32'h00010001;rk[j]=15;ik[j]=15;sc[j]=1;sym[j]=1;end
  repeat(5)@(negedge clk);axis_resetn=1;bind_valid=0;resetn={N{1'b1}};
  good(1);iv[1]=0;expect_error(1,2);$display("PASS paired_valid_mismatch_is_not_joined");
  good(2);ir[2]=0;expect_error(2,4);$display("PASS asymmetric_ready_is_unqualified_without_loss_count_guess");
  good(3);rk[3]=7;expect_error(3,8);$display("PASS partial_lane_keep_rejects_word");
  good(4);sc[4]=2;marker[4]=0;re_data[4]=0;expect_error(4,16);$display("PASS midgrid_first_observation_is_not_adopted");
  good(5);marker[5]=0;re_data[5]=0;expect_error(5,32);$display("PASS counter_start_requires_reference_marker");
  good(6);re_data[6]=1;expect_error(6,32);$display("PASS both_real_lane_marker_bits_are_checked");
  good(7);rl[7]=1;expect_error(7,64);$display("PASS early_whole_grid_last_is_rejected");
  @(negedge clk);fifo_error[8]=1;expect_error(8,128);$display("PASS fifo_fault_without_valid_aborts_qualification");
  good(9);stop_valid(9);resetn[9]=0;expect_error(9,256);resetn[9]=1;
  if(faults[9]!=256 || active[9])$fatal(1,"reset cleared fault");$display("PASS reset_during_observation_is_not_auto_recovered");
  @(negedge clk);units[10].dut.observed_starts=64'hffffffffffffffff;rv[10]=1;iv[10]=1;expect_error(10,512);
  $display("PASS constructed_observation_counter_exhaustion_never_wraps");
  good(11);stop_valid(11);good(11);expect_error(11,16);$display("PASS repeated_coordinate_cannot_start_a_new_grid");
  good(12);stop_valid(12);enable[12]=0;expect_error(12,256);$display("PASS disabling_midgrid_keeps_fatal_state");
  good(13);profile_ok[13]=0;expect_error(13,1);$display("PASS wrong_profile_cannot_emit_first_word");
  @(negedge clk);sc[14]=0;sym[14]=0;marker[14]=0;re_data[14]=0;repeat(4)@(negedge clk);
  if(faults[14]!=0)$fatal(1,"valid hole interpreted as data");sc[14]=1;sym[14]=1;marker[14]=1;re_data[14]=32'h00010001;
  good(14);#1;if(!fire[14] || data[14]!={im_data[14],re_data[14]} || keep[14]!=255)$fatal(1,"legal first word changed");stop_valid(14);
  $display("PASS invalid_coordinate_during_valid_hole_does_not_advance");
  good(15);stop_valid(15);profile_ok[15]=0;expect_error(15,1);$display("PASS profile_change_between_valid_tokens_is_fatal");
  for(j=0;j<12180;j=j+1)begin
   @(negedge clk);rv[0]=1;iv[0]=1;sc[0]=j%870+1;sym[0]=j/870+1;marker[0]=j==0;re_data[0]=j==0 ? 32'h00010001:32'h8000fffe;im_data[0]=j;
   rl[0]=0;il[0]=0;
   #1;
   if(j<12179 && !fire[0])$fatal(1,"valid reference prefix rejected");
   if(j==12179 && (fire[0] || source_faults[0]!=64))$fatal(1,"bad last word escaped same-edge fence");
  end
  stop_valid(0);repeat(3)@(negedge clk);
  if(faults[0]!=64 || producer_faults!=128 || aborted!=1 || complete[0]!=0)$fatal(1,"fault did not abort producer before commit");
  $display("PASS bad_reference_last_reaches_producer_before_capture_commit");
  f=$fopen("FAULTS.json","w");$fwrite(f,"{\"faults\":[");for(j=0;j<N;j=j+1)begin if(j>0)$fwrite(f,",");$fwrite(f,"%0d",faults[j]);end
  $fdisplay(f,"],\"producer_faults\":%0d,\"producer_aborted_sequence\":%0d,\"complete_grids\":%0d}",producer_faults,aborted,complete[0]);$fclose(f);
  done=1;$display("RESULT PASS rx72_tap_fault_tb");$finish;
 end
 initial begin #5000000;$fatal(1,"tap fault test timeout");end
endmodule
