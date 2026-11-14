`timescale 1ps/1ps
module tx_chain_tb;
 reg clk=0,ctrl_clk=0,dma_clk=0,resetn=0;
 always begin #2034 clk=1;#2035 clk=0;end
 always #5000 ctrl_clk=~ctrl_clk;
 always #5000 dma_clk=~dma_clk;
 reg [6:0] cfg_addr=0;reg [31:0] cfg_data=0;reg [2:0] cfg_awvalid=0,cfg_wvalid=0;
 wire [2:0] awready,wready,bvalid;wire [1:0] bresp0,bresp1,bresp2;
 reg up_arvalid=0;wire up_arready,up_rvalid;wire [31:0] up_rdata;wire [1:0] up_rresp;
 reg [31:0] case_spec[0:0];reg grid_only=0,grid_enable=0;wire [3:0] grid_faults;wire [63:0] guard_input_words,guard_output_words,guard_frames;reg grid_sink_ready=0;wire buffer_ready;
 reg [94:0] gpio=0;reg profile_valid=0;wire profile_ready,profile_configured;
 reg [255:0] load_data=0;reg load_valid=0,load_last=0;wire load_ready;
 wire [63:0] ssb_data;wire [7:0] ssb_keep;wire ssb_valid,ssb_ready,ssb_last,ssb_trigger,ssb_stopped,ssb_wait;
 wire [3:0] sample_faults;wire [63:0] ssb_vectors,ssb_samples,ssb_frames,ssb_dma_lasts;
 wire ld,lp,st,dr,lr;
 helix_lbm_sample_path ssb_path(.dma_clk(dma_clk),.loop_clk(clk),.dma_resetn(resetn),.loop_resetn(resetn),.gpio(gpio),
 .cfg_valid(profile_valid),.cfg_control(32'h6007e),.cfg_storage_bytes(32'd4032),.cfg_ready(profile_ready),.configured(profile_configured),
 .s_data(load_data),.s_keep(32'hffffffff),.s_last(load_last),.s_valid(load_valid),.s_ready(load_ready),
 .m_data(ssb_data),.m_keep(ssb_keep),.m_last(ssb_last),.m_valid(ssb_valid),.m_ready(ssb_ready),.trigger(ssb_trigger),
 .faults(sample_faults),.stopped(ssb_stopped),.wait_input(ssb_wait),.vector_count(ssb_vectors),.sample_count(ssb_samples),.frame_count(ssb_frames),.dma_last_count(ssb_dma_lasts),
 .load_sync(ld),.loop_sync(lp),.start_sync(st),.dma_run_resetn(dr),.loop_run_resetn(lr));
 reg [63:0] pdsch_data=0;reg pdsch_valid=0,pdsch_last=0;wire pdsch_ready;
 wire [63:0] grid_data;wire [7:0] grid_keep,grid_strb;wire grid_last,grid_valid,grid_ready,grid_trigger,grid_busy;
 helix_tx_grid_frontend grid_dut(.profile_bound(grid_enable),.faults(grid_faults),.input_words(guard_input_words),.output_words(guard_output_words),.completed_frames(guard_frames),.ap_clk(clk),.ap_rst_n(resetn),
 .s_axi_BUS_A_AWADDR(cfg_addr),.s_axi_BUS_A_AWVALID(cfg_awvalid[0]),.s_axi_BUS_A_AWREADY(awready[0]),
 .s_axi_BUS_A_WDATA(cfg_data),.s_axi_BUS_A_WSTRB(4'hf),.s_axi_BUS_A_WVALID(cfg_wvalid[0]),.s_axi_BUS_A_WREADY(wready[0]),
 .s_axi_BUS_A_BRESP(bresp0),.s_axi_BUS_A_BVALID(bvalid[0]),.s_axi_BUS_A_BREADY(1'b1),
 .s_axi_BUS_A_ARADDR(7'd0),.s_axi_BUS_A_ARVALID(1'b0),.s_axi_BUS_A_ARREADY(),.s_axi_BUS_A_RDATA(),.s_axi_BUS_A_RRESP(),.s_axi_BUS_A_RVALID(),.s_axi_BUS_A_RREADY(1'b1),
 .pdschIn_TDATA(pdsch_data),.pdschIn_TKEEP(case_spec[0]==3?8'h00:pdsch_last?8'h33:8'hff),.pdschIn_TSTRB(case_spec[0]==3?8'h00:pdsch_last?8'h33:8'hff),.pdschIn_TLAST(pdsch_last),.pdschIn_TVALID(pdsch_valid),.pdschIn_TREADY(pdsch_ready),
 .ssbIn_TDATA(ssb_data),.ssbIn_TKEEP(case_spec[0]==8?8'h0f:ssb_keep),.ssbIn_TSTRB(ssb_keep),.ssbIn_TLAST(case_spec[0]==7?1'b1:ssb_last),.ssbIn_TVALID(ssb_valid),.ssbIn_TREADY(ssb_ready),
 .gridOut_TDATA(grid_data),.gridOut_TKEEP(grid_keep),.gridOut_TSTRB(grid_strb),.gridOut_TLAST(grid_last),.gridOut_TVALID(grid_valid),.gridOut_TREADY(grid_ready),.triggerOut(grid_trigger),.busyOut(grid_busy));
 wire [63:0] ofdm_data,dac_data,buffer_data;wire buffer_valid,buffer_last,ofdm_ready,buffer_empty;wire [7:0] ofdm_keep,dac_keep;
 wire ofdm_valid,ofdm_last,ofdm_trigger,ofdm_busy,up_ready,dac_valid,dac_last,dac_trigger,up_busy;
 wire p3_permit,p3_collecting,p3_commit,p3_release,p3_fault;wire [2:0] p3_fault_code;
 wire [63:0] admitted_data,admitted_frames;wire [7:0] admitted_keep;
 wire admitted_valid,admitted_last,admission_ready,admission_active,admission_aborted;
 helix_p3_grid_admission admission(.clk(clk),.resetn(resetn),.p3_busy(up_busy),.p3_permit(p3_permit),
 .s_data(grid_data),.s_keep(grid_keep),.s_valid(grid_valid&&!grid_only),.s_last(grid_last),.s_ready(admission_ready),
 .m_data(admitted_data),.m_keep(admitted_keep),.m_valid(admitted_valid),.m_last(admitted_last),.m_ready(buffer_ready),
 .frame_active(admission_active),.aborted(admission_aborted),.admitted_frames(admitted_frames));
 tx_buffer_top buffer_dut(.aclk(clk),.aresetn(resetn),.p3_permit(p3_permit),.p3_collecting(p3_collecting),.p3_commit(p3_commit),.p3_release(p3_release),.p3_frame_fault(p3_fault),.p3_fault_code(p3_fault_code),.prog_empty(buffer_empty),
 .s00_axis_tdata(admitted_data),.s00_axis_tlast(admitted_last),.s00_axis_tvalid(admitted_valid),.s00_axis_tready(buffer_ready),.m00_axis_tdata(buffer_data),.m00_axis_tlast(buffer_last),.m00_axis_tvalid(buffer_valid),.m00_axis_tready(ofdm_ready));
 OFDM_mod_top_wrp ofdm_dut(.aclk(clk),.aresetn(resetn),.s00_axi_aclk(ctrl_clk),.s00_axi_aresetn(resetn),
 .s00_axi_awaddr(cfg_addr[3:0]),.s00_axi_awprot(3'd0),.s00_axi_awvalid(cfg_awvalid[1]),.s00_axi_awready(awready[1]),
 .s00_axi_wdata(cfg_data),.s00_axi_wstrb(4'hf),.s00_axi_wvalid(cfg_wvalid[1]),.s00_axi_wready(wready[1]),
 .s00_axi_bresp(bresp1),.s00_axi_bvalid(bvalid[1]),.s00_axi_bready(1'b1),.s00_axi_araddr(4'd0),.s00_axi_arprot(3'd0),.s00_axi_arvalid(1'b0),.s00_axi_arready(),.s00_axi_rdata(),.s00_axi_rresp(),.s00_axi_rvalid(),.s00_axi_rready(1'b1),
 .triggerIn(1'b1),.s00_axis_tready(ofdm_ready),.s00_axis_tdata(buffer_data),.s00_axis_tkeep(8'hff),.s00_axis_tlast(buffer_last),.s00_axis_tvalid(buffer_valid),
 .triggerOut(ofdm_trigger),.busyOut(ofdm_busy),.m00_axis_tvalid(ofdm_valid),.m00_axis_tdata(ofdm_data),.m00_axis_tkeep(ofdm_keep),.m00_axis_tlast(ofdm_last),.m00_axis_tready(up_ready));
 TxUpsampleIFS_top_wrp up_dut(.aclk(clk),.aresetn(resetn),.s00_axi_aclk(ctrl_clk),.s00_axi_aresetn(resetn),
 .s00_axi_awaddr(cfg_addr[3:0]),.s00_axi_awvalid(cfg_awvalid[2]),.s00_axi_awready(awready[2]),.s00_axi_wdata(cfg_data),.s00_axi_wstrb(4'hf),.s00_axi_wvalid(cfg_wvalid[2]),.s00_axi_wready(wready[2]),
 .s00_axi_bresp(bresp2),.s00_axi_bvalid(bvalid[2]),.s00_axi_bready(1'b1),.s00_axi_araddr(4'hc),.s00_axi_arvalid(up_arvalid),.s00_axi_arready(up_arready),.s00_axi_rdata(up_rdata),.s00_axi_rresp(up_rresp),.s00_axi_rvalid(up_rvalid),.s00_axi_rready(1'b1),
 .triggerIn(ofdm_valid),.s00_axis_tready(up_ready),.s00_axis_tdata(ofdm_data),.s00_axis_tkeep(ofdm_keep),.s00_axis_tlast(ofdm_last),.s00_axis_tvalid(ofdm_valid),
 .triggerOut(dac_trigger),.busyOut(up_busy),.m00_axis_tvalid(dac_valid),.m00_axis_tdata(dac_data),.m00_axis_tkeep(dac_keep),.m00_axis_tlast(dac_last),.m00_axis_tready(1'b1),
 .p3_permit(p3_permit),.p3_collecting(p3_collecting),.p3_commit(p3_commit),.p3_release(p3_release),.p3_frame_fault(p3_fault),.p3_fault_code(p3_fault_code));
 integer sent=0,cycles=0,grid_words=0,ofdm_words=0,dac_words=0,ssb_pairs=0;
 assign grid_ready=grid_only?grid_sink_ready:admission_ready;
 always @(negedge clk)grid_sink_ready=cycles%7!=0&&cycles%11!=1;
 task check(input bit ok,input string what);integer ef;begin if(!ok)begin ef=$fopen("TX_SIM_FAILED.txt","w");$fdisplay(ef,"%s",what);$fclose(ef);$fatal(1,"TX chain %s cycle%0d grid%0d ofdm%0d dac%0d p3fault%0d/%0d",what,cycles,grid_words,ofdm_words,dac_words,p3_fault,p3_fault_code);end end endtask
 task cfg_write(input integer which,input [6:0] addr,input [31:0] value);integer guard;reg aw_done,w_done;begin
  if(which==0)@(negedge clk);else @(negedge ctrl_clk);
  cfg_addr=addr;cfg_data=value;cfg_awvalid=1<<which;cfg_wvalid=1<<which;guard=0;aw_done=0;w_done=0;
  while(!aw_done||!w_done)begin
   if(which==0)@(posedge clk);else @(posedge ctrl_clk);
   if(awready[which]&&cfg_awvalid[which])aw_done=1;
   if(wready[which]&&cfg_wvalid[which])w_done=1;
   guard=guard+1;check(guard<1000,$sformatf("bounded independent AXI AW/W which%0d addr%h",which,addr));
   if(which==0)@(negedge clk);else @(negedge ctrl_clk);
   if(aw_done)cfg_awvalid=0;if(w_done)cfg_wvalid=0;
  end
  guard=0;
  do begin if(which==0)@(posedge clk);else @(posedge ctrl_clk);guard=guard+1;check(guard<1000,"bounded AXI response");end while(!bvalid[which]);
  check(which==0?bresp0==0:which==1?bresp1==0:bresp2==0,"AXI write response");
 end endtask
 reg [255:0] ssb_words[0:125];reg [63:0] pdsch_words[0:21867];
 integer gf,of,df,sf,fi,fo,fs,cp,ldf,pf,ev;reg active=0,source_on=0,accepted=0;
 reg grid_held=0,ofdm_held=0;reg [72:0] grid_hold,ofdm_hold;
 initial begin
  ev=$fopen("TX_EVENTS.tsv","w");pf=$fopen("TX_PDSCH.tsv","w");gf=$fopen("TX_GRID.tsv","w");of=$fopen("TX_OFDM.tsv","w");df=$fopen("TX_DAC.tsv","w");sf=$fopen("TX_SSB.tsv","w");
  fi=$fopen("TX_IFFT_INPUT.tsv","w");fo=$fopen("TX_IFFT_OUTPUT.tsv","w");fs=$fopen("TX_SCALED.tsv","w");cp=$fopen("TX_CP.tsv","w");ldf=$fopen("TX_LOAD.tsv","w");
 end
 always @(posedge dma_clk)if(load_valid&&load_ready)$fdisplay(ldf,"%064h",load_data);
 always @(posedge clk)begin
  cycles=cycles+1;accepted=pdsch_valid&&pdsch_ready;
  if(accepted)begin sent=sent+1;$fdisplay(pf,"%016h %1h",pdsch_data,pdsch_last);$fflush(pf);end
  if(active)begin
   check(!p3_fault && !sample_faults && !admission_aborted && (!grid_faults||(case_spec[0]>=2&&case_spec[0]<=9)),"healthy source and P3 candidate");
   if(grid_held&&grid_enable&&!grid_faults&&!grid_dut.poison_input&&!grid_dut.output_bad)check(grid_valid&&{grid_last,grid_keep,grid_data}===grid_hold,"grid stable with backpressure");
   if(ofdm_held)check(ofdm_valid&&{ofdm_last,ofdm_keep,ofdm_data}===ofdm_hold,"OFDM stable with backpressure");
   grid_held=grid_valid&&!grid_ready&&grid_enable&&!grid_faults&&!grid_dut.poison_input&&!grid_dut.output_bad;grid_hold={grid_last,grid_keep,grid_data};ofdm_held=ofdm_valid&&!up_ready;ofdm_hold={ofdm_last,ofdm_keep,ofdm_data};
   if(ssb_valid&&ssb_ready)begin ssb_pairs=ssb_pairs+1;$fdisplay(sf,"%016h %02h %1h %1h",ssb_data,ssb_keep,ssb_last,ssb_trigger);end
   if(grid_valid&&grid_ready)begin grid_words=grid_words+1;$fdisplay(gf,"%016h %02h %1h %1h %0d",grid_data,grid_keep,grid_last,grid_trigger,cycles);$fflush(gf);check(!$isunknown({grid_data,grid_keep,grid_last}),"accepted grid contains unknown lanes");end
   if(ofdm_valid&&up_ready)begin ofdm_words=ofdm_words+1;$fdisplay(of,"%016h %02h %1h %1h %0d",ofdm_data,ofdm_keep,ofdm_last,ofdm_trigger,cycles);check(!$isunknown({ofdm_data,ofdm_keep,ofdm_last}),"accepted OFDM unknown lanes");end
   if(p3_commit)$fdisplay(ev,"%0d GRID_COMMIT %0d",cycles,guard_frames);
   if(p3_release)$fdisplay(ev,"%0d GRID_RELEASE %0d",cycles,guard_frames);
   if(dac_trigger)$fdisplay(ev,"%0d DAC_TRIGGER accepted_before_edge%0d valid%0d",cycles,dac_words,dac_valid);
   if(dac_last)$fdisplay(ev,"%0d DAC_LAST accepted_before_edge%0d valid%0d",cycles,dac_words,dac_valid);
   if(dac_valid)begin dac_words=dac_words+1;$fdisplay(df,"%016h %02h %1h %1h %0d",dac_data,dac_keep,dac_last,dac_trigger,cycles);check(!$isunknown({dac_data,dac_keep,dac_last}),"accepted DAC unknown lanes");end
   if(ofdm_dut.b2.b6_validOut)$fdisplay(fi,"%08h %08h",ofdm_dut.b2.b6_dataOut_re,ofdm_dut.b2.b6_dataOut_im);
   if(ofdm_dut.b2.fftOutValid)$fdisplay(fo,"%014h %014h",ofdm_dut.b2.fftOut_re,ofdm_dut.b2.fftOut_im);
   if(ofdm_dut.b2.b0_validOut)$fdisplay(fs,"%08h %08h",ofdm_dut.b2.b0_dataOut_re,ofdm_dut.b2.b0_dataOut_im);
   if(ofdm_dut.b2.b3_validOut)$fdisplay(cp,"%08h %08h %1h",ofdm_dut.b2.b3_dataOut_re,ofdm_dut.b2.b3_dataOut_im,ofdm_dut.b2.b3_last);
   check(cycles<900000,"bounded two-slot observation");
  end
 end
 always @(negedge clk)if(source_on)begin
  if(!pdsch_valid||accepted)begin
   if(sent<21868 && cycles%13!=3)begin pdsch_data=pdsch_words[sent];pdsch_last=(case_spec[0]==2)?1'b1:(case_spec[0]==5)?1'b0:sent%10934==10933;pdsch_valid=1;end
   else pdsch_valid=0;
  end
 end
 integer n,guard,file;reg [31:0] final_status;
 initial begin
  $readmemh("TX_CASE.hex",case_spec);grid_only=case_spec[0]!=0;$readmemh("SSB_INPUT.hex",ssb_words);$readmemh("PDSCH_INPUT.hex",pdsch_words);
  gpio[5]=1;repeat(30)@(negedge ctrl_clk);resetn=1;repeat(32)@(negedge clk);
  check(profile_ready,"profile ready");profile_valid=1;@(negedge clk);profile_valid=0;check(profile_configured,"profile bound");
  cfg_write(0,7'h68,0);cfg_write(0,7'h10,2);cfg_write(0,7'h18,2);cfg_write(0,7'h20,7);cfg_write(0,7'h28,12);
  cfg_write(0,7'h30,1736);cfg_write(0,7'h38,13);cfg_write(0,7'h40,2);cfg_write(0,7'h48,0);cfg_write(0,7'h50,0);cfg_write(0,7'h58,742);cfg_write(0,7'h60,996);cfg_write(0,7'h68,1);
  grid_enable=1;
  if(!grid_only)begin cfg_write(1,0,32'h003890c8);cfg_write(1,4,32'h00026b66);cfg_write(2,0,0);cfg_write(2,4,1);cfg_write(2,8,32'h50330001);end
  gpio[5]=0;gpio[3]=1;repeat(64)@(negedge dma_clk);
  for(n=0;n<126;n=n+1)begin
   load_data=ssb_words[n];load_last=n==125;load_valid=1;guard=0;
   do begin @(posedge dma_clk);guard=guard+1;check(guard<10000,"SSB DMA input acceptance");end while(!load_ready);
   @(negedge dma_clk);
  end
  load_valid=0;repeat(512)@(negedge clk);gpio[3]=0;gpio[4]=1;gpio[2]=1;
  active=1;source_on=1;
  if(case_spec[0]>=2&&case_spec[0]<=9)begin
   if(case_spec[0]==6)begin
    source_on=0;pdsch_valid=0;repeat(8)@(negedge clk);file=$fopen("STOP_TEST_READY.txt","w");$fdisplay(file,"clocks active after SSB load and config; before PDSCH admission");$fclose(file);wait(1'b0);
   end else if(case_spec[0]==4||case_spec[0]==9)begin
    if(case_spec[0]==9)wait(sent>=64&&grid_valid&&!grid_ready);else wait(sent>=64);@(negedge clk);grid_enable=0;repeat(4)@(negedge clk);grid_enable=1;repeat(8)@(negedge clk);
   end else begin wait(grid_faults!=0);repeat(8)@(negedge clk);end
   check(grid_faults==((case_spec[0]==4||case_spec[0]==9)?4:case_spec[0]>=7?8:1)&&!pdsch_ready&&!grid_valid&&guard_frames==0,"fault is terminal with no completed grid or warm restart");
   final_status=0;
  end else if(grid_only)begin
   wait(grid_words==24360);repeat(100)@(negedge clk);
   check(sent==21868&&ssb_pairs==1008&&ssb_frames==2&&guard_frames==2&&guard_input_words==21868&&guard_output_words==24360,"two complete guarded grids");
   final_status=0;
  end else begin
  wait(dac_words==247552);repeat(1000)@(negedge clk);
  check(sent==21868&&grid_words==24360&&ofdm_words==30944&&dac_words==247552&&ssb_pairs==1008&&ssb_frames==2,"exact two slots and SSB epochs");
  @(negedge ctrl_clk);up_arvalid=1;guard=0;
  do begin @(posedge ctrl_clk);guard=guard+1;check(guard<1000,"P3 status address");end while(!up_arready);
  @(negedge ctrl_clk);up_arvalid=0;guard=0;
  do begin @(posedge ctrl_clk);guard=guard+1;check(guard<1000,"P3 status response");end while(!up_rvalid);
  final_status=up_rdata;
  file=$fopen("TX_STATUS.json","w");$fdisplay(file,"{\"status\":%0d,\"response\":%0d}",up_rdata,up_rresp);$fclose(file);
  check(up_rresp==0&&up_rdata[31:24]==8'hd3&&up_rdata[23:18]==0&&!up_rdata[17]&&up_rdata[16]&&up_rdata[15:0]==16'h2222&&admitted_frames==2,"actual P3 two-frame status");
  end
  file=$fopen("TX_FINAL.json","w");$fdisplay(file,"{\"grid_faults\":%0d,\"guard_frames\":%0d,\"grid_words\":%0d,\"ofdm_words\":%0d,\"dac_words\":%0d,\"ssb_pairs\":%0d,\"ssb_frames\":%0d,\"sample_faults\":%0d,\"p3_fault\":%0d,\"p3_status\":%0d,\"cycles\":%0d}",grid_faults,guard_frames,grid_words,ofdm_words,dac_words,ssb_pairs,ssb_frames,sample_faults,p3_fault,final_status,cycles);$fclose(file);
  $fclose(ev);$fclose(pf);$fclose(gf);$fclose(of);$fclose(df);$fclose(sf);$fclose(fi);$fclose(fo);$fclose(fs);$fclose(cp);$fclose(ldf);
  file=$fopen("TX_SIM_DONE.txt","w");$fdisplay(file,"two-slot checks completed");$fclose(file);
  $display("RESULT PASS tx_chain_tb original IFFT P3 upsampler and candidate SSB path two slots");$finish;
 end
 initial begin #(64'd4000000000);check(0,"TX chain global timeout");end
endmodule
