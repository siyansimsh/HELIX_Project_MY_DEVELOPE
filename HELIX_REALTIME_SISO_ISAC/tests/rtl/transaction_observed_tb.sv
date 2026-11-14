`timescale 1ns/1ps
// Same execution: original RX -> HRE -> C/HDS -> AXM real targets -> HWE/MAC.
// DMA/cache/PS bus transactors are explicit model seams, not target firmware.
module transaction_observed_agent #(parameter ID=0)(output reg done=0);
 reg clk=0,rx_clk=0,rf_clk=0,clock_on=1,resetn=0,rx_resetn=0,rf_resetn=0;
 always #3.2 if(clock_on)clk=~clk;
 always #4.1 if(clock_on)rx_clk=~rx_clk;
 always #5.0 if(clock_on)rf_clk=~rf_clk;
 integer cycle=0,trace,input_trace,target_trace,file,scan,seq=0,reqseq,kind,offset,value,strobe,mode,stalls,index,edges;
 integer job=0,hre_words=0,dma_beats=0;
 reg [63:0] hrt_data=0,x_rxd=64'h0707070707070707;reg [7:0] x_rxc=255;
 reg hrt_valid=0,hrt_last=0,rx_admit=0;wire hrt_ready;
 wire [63:0] x_txd,e_data,hrt_accepted,hrt_submitted,hrt_serialized,hrt_enqueued,hrt_completed;
 wire [63:0] validated,rejected,envelopes;wire [7:0] x_txc,e_keep;wire e_valid,e_last;
 wire lifetime_valid,lifetime_core_resetn,event_irq,event_attach_ready;wire [31:0] lifetime_faults,event_fatal;
 wire [11:0] s_awaddr,s_araddr;wire [31:0] s_wdata,s_rdata;wire [3:0] s_wstrb;
 wire s_awvalid,s_awready,s_wvalid,s_wready,s_bvalid,s_bready,s_arvalid,s_arready,s_rvalid,s_rready;wire [1:0] s_bresp,s_rresp;
 legacy_lifetime_observed_assembly dut(
  .clk(clk),.rx_clk(rx_clk),.rf_clk(rf_clk),.resetn(resetn),.rx_resetn(rx_resetn),.rf_resetn(rf_resetn),
  .session_cancel(1'b0),.side_info_completed(1'b0),.x_rxd(x_rxd),.x_rxc(x_rxc),.x_txd(x_txd),.x_txc(x_txc),
  .hrt_dma_data(hrt_data),.hrt_dma_valid(hrt_valid),.hrt_dma_last(hrt_last),.hrt_dma_ready(hrt_ready),
  .ps_reply_data(32'd0),.ps_reply_valid(1'b0),.return_input_data(64'd0),.return_input_valid(1'b0),.return_input_last(1'b0),
  .e_ready(rx_admit),.e_data(e_data),.e_keep(e_keep),.e_valid(e_valid),.e_last(e_last),.ps_ready(1'b1),.rf_ready(1'b1),
  .wdata(32'd0),.awaddr(5'd0),.araddr(5'd0),.wstrb(4'd0),.awvalid(1'b0),.wvalid(1'b0),.bready(1'b1),.arvalid(1'b0),.rready(1'b1),
  .hrt_accepted(hrt_accepted),.hrt_submitted(hrt_submitted),.hrt_serialized(hrt_serialized),.hrt_enqueued(hrt_enqueued),.hrt_completed(hrt_completed),
  .validated(validated),.rejected(rejected),.envelopes(envelopes),.lifetime_valid(lifetime_valid),.lifetime_faults(lifetime_faults),.lifetime_core_resetn(lifetime_core_resetn),
  .event_awaddr(s_awaddr),.event_awvalid(s_awvalid),.event_awready(s_awready),.event_wdata(s_wdata),.event_wstrb(s_wstrb),.event_wvalid(s_wvalid),.event_wready(s_wready),
  .event_bresp(s_bresp),.event_bvalid(s_bvalid),.event_bready(s_bready),.event_araddr(s_araddr),.event_arvalid(s_arvalid),.event_arready(s_arready),
  .event_rdata(s_rdata),.event_rresp(s_rresp),.event_rvalid(s_rvalid),.event_rready(s_rready),.event_irq(event_irq),.event_fatal(event_fatal),.event_attach_ready(event_attach_ready));
 isq_register_bfm bus(.axi_clk(clk),.*);
 wire [11:0] a_awaddr,a_araddr;wire [31:0] a_wdata,a_rdata;wire [3:0] a_wstrb;
 wire a_awvalid,a_awready,a_wvalid,a_wready,a_bvalid,a_bready,a_arvalid,a_arready,a_rvalid,a_rready;wire [1:0] a_bresp,a_rresp;
 wire [31:0] aw_count,w_count,ar_count,b_count,r_count,original_writes,original_reads;
 axm_fixture #(.ID(0)) axm(.clk(clk),.cfg_resetn(lifetime_core_resetn),.s_resetn(resetn && rx_resetn && rf_resetn),.stall_w(1'b0),
  .s_awaddr(a_awaddr),.s_awvalid(a_awvalid),.s_awready(a_awready),.s_wdata(a_wdata),.s_wstrb(a_wstrb),.s_wvalid(a_wvalid),.s_wready(a_wready),
  .s_bresp(a_bresp),.s_bvalid(a_bvalid),.s_bready(a_bready),.s_araddr(a_araddr),.s_arvalid(a_arvalid),.s_arready(a_arready),
  .s_rdata(a_rdata),.s_rresp(a_rresp),.s_rvalid(a_rvalid),.s_rready(a_rready),.aw_count(aw_count),.w_count(w_count),.ar_count(ar_count),.b_count(b_count),.r_count(r_count),.original_writes(original_writes),.original_reads(original_reads));
 isq_register_bfm #(.SINGLE_OUTSTANDING(0)) ab(.axi_clk(clk),
  .s_awaddr(a_awaddr),.s_awvalid(a_awvalid),.s_awready(a_awready),.s_wdata(a_wdata),.s_wstrb(a_wstrb),.s_wvalid(a_wvalid),.s_wready(a_wready),
  .s_bresp(a_bresp),.s_bvalid(a_bvalid),.s_bready(a_bready),.s_araddr(a_araddr),.s_arvalid(a_arvalid),.s_arready(a_arready),
  .s_rdata(a_rdata),.s_rresp(a_rresp),.s_rvalid(a_rvalid),.s_rready(a_rready));
 reg [63:0] packet[0:11],hre[0:11];reg [71:0] stimulus[0:63];reg [31:0] reply_data;reg [1:0] response;
 always @(posedge clk)begin
  cycle=cycle+1;
  if(resetn)$fdisplay(trace,"%0d %016h %02h",cycle,x_txd,x_txc);
  if(axm.m_bvalid && axm.m_bready)$fdisplay(target_trace,"B %0d %0d %0d %08h %0d",axm.dut.committed_tag,axm.m_window,axm.m_awaddr,axm.m_wdata,axm.m_bresp);
  if(axm.m_rvalid && axm.m_rready)$fdisplay(target_trace,"R %0d %0d %0d %08h %0d",axm.dut.committed_tag,axm.m_window,axm.m_araddr,axm.m_rdata,axm.m_rresp);
  if(hrt_valid && hrt_ready)begin dma_beats=dma_beats+1;$fdisplay(input_trace,"%0d %016h ff %1h",cycle,hrt_data,hrt_last);end
  if(e_valid && rx_admit)begin
   if(hre_words>=12 || e_keep!=255 || e_last!=(hre_words==11))$fatal(1,"invalid actual HRE geometry");
   hre[hre_words]=e_data;hre_words=hre_words+1;
  end
 end
 task wait_request(input string path);integer f;begin
  forever begin
   f=$fopen(path,"r");if(f)begin $fclose(f);break;end
   f=$fopen("BRIDGE_EXIT","r");if(f)$fatal(1,"joint bridge interrupted");#1000;
  end
 end endtask
 initial begin
  trace=$fopen($sformatf("JOINT_MAC_%0d.hex",ID),"w");target_trace=$fopen($sformatf("JOINT_TARGET_%0d.tsv",ID),"w");input_trace=0;
  repeat(24)@(negedge clk);rx_resetn=1;repeat(9)@(negedge clk);rf_resetn=1;repeat(7)@(negedge clk);resetn=1;
  repeat(256)@(negedge clk);if(!event_attach_ready || event_fatal || !lifetime_valid)$fatal(1,"joint cold start");
  clock_on=0;file=$fopen($sformatf("WE_READY_%0d",ID),"w");$fclose(file);
  while(!done)begin
   seq=seq+1;wait_request($sformatf("WE_REQ_%0d_%06d.hex",ID,seq));
   file=$fopen($sformatf("WE_REQ_%0d_%06d.hex",ID,seq),"r");scan=$fscanf(file,"%h %h %h %h %h %h %h",reqseq,kind,offset,value,strobe,mode,stalls);$fclose(file);
   if(scan!=7 || reqseq!=seq)$fatal(1,"joint request identity");clock_on=1;reply_data=0;response=0;
   case(kind)
    1:bus.read_reg(offset[11:0],stalls,reply_data,response);
    2:bus.write_reg(offset[11:0],value,strobe[3:0],mode,stalls,response);
    8:ab.read_reg(offset[11:0],stalls,reply_data,response);
    9:ab.write_reg(offset[11:0],value,strobe[3:0],mode,stalls,response);
    6:begin
     if(offset!=job+1 || value<1 || value>64)$fatal(1,"joint input frame identity");job=offset;
     if(input_trace)$fclose(input_trace);input_trace=$fopen($sformatf("JOINT_ACCEPT_%0d_%0d.hex",ID,job),"w");
     file=$fopen($sformatf("JOINT_ATTEMPT_%0d_%0d.hex",ID,job),"w");$fclose(file);
     hre_words=0;rx_admit=1;$readmemh($sformatf("JOINT_RX_%0d_%0d.hex",ID,job),stimulus,0,value-1);
     for(index=0;index<value;index=index+1)begin @(negedge rx_clk);x_rxd=stimulus[index][63:0];x_rxc=stimulus[index][71:64];end
     @(negedge rx_clk);x_rxd=64'h0707070707070707;x_rxc=255;repeat(256)@(negedge clk);rx_admit=0;
     file=$fopen($sformatf("JOINT_HRE_%0d_%0d.hex",ID,job),"w");for(index=0;index<hre_words;index=index+1)$fdisplay(file,"%016h",hre[index]);$fclose(file);
     if(hre_words!=0 && hre_words!=12)$fatal(1,"partial HRE output");reply_data=hre_words;
    end
    3:begin
     if(offset!=job || ID==1 || ID==3)$fatal(1,"joint HRT for wrong job");
     $readmemh($sformatf("JOINT_HRT_%0d_%0d.hex",ID,job),packet);
     if(ID==4)packet[11]=packet[11]^1;
     file=$fopen($sformatf("JOINT_ATTEMPT_%0d_%0d.hex",ID,job),"w");for(index=0;index<12;index=index+1)$fdisplay(file,"%016h",packet[index]);$fclose(file);
     for(index=0;index<12;index=index+1)begin
      @(negedge clk);hrt_data=packet[index];hrt_valid=1;hrt_last=index==11;edges=0;
      do begin @(posedge clk);edges=edges+1;if(ID==4 && event_fatal)break;if(edges>512)$fatal(1,"joint HRT stalled");end while(!hrt_ready);
      @(negedge clk);hrt_valid=0;hrt_last=0;if(ID==4 && event_fatal)break;
     end
     repeat(8)@(negedge clk);reply_data=dma_beats;
    end
    5:begin
     file=$fopen($sformatf("JOINT_COUNTS_%0d.json",ID),"w");
     $fdisplay(file,"{\"case\":%0d,\"jobs\":%0d,\"validated\":%0d,\"rejected\":%0d,\"envelopes\":%0d,\"accepted\":%0d,\"submitted\":%0d,\"serialized\":%0d,\"enqueued\":%0d,\"completed\":%0d,\"dma_beats\":%0d,\"retired\":%0d,\"fatal\":%0d,\"axm_accepted\":%0d,\"axm_aw\":%0d,\"axm_w\":%0d,\"axm_b\":%0d,\"axm_ar\":%0d,\"axm_r\":%0d,\"original_writes\":%0d,\"original_reads\":%0d,\"cp\":%0d,\"bins\":%0d,\"sealed\":%0d}",ID,job,validated,rejected,envelopes,hrt_accepted,hrt_submitted,hrt_serialized,hrt_enqueued,hrt_completed,dma_beats,dut.event_source.retired,event_fatal,axm.dut.accepted,aw_count,w_count,b_count,ar_count,r_count,original_writes,original_reads,axm.real_targets.r1,axm.real_targets.r2,axm.real_targets.sealed);$fclose(file);done=1;
    end
    default:$fatal(1,"unknown joint operation");
   endcase
   @(negedge clk);clock_on=0;
   file=$fopen($sformatf("WE_REPLY_%0d_%06d.hex",ID,seq),"w");$fdisplay(file,"%08h %08h %08h %08h %08h",seq,offset,response,reply_data,cycle);$fclose(file);
   file=$fopen($sformatf("WE_REPLY_%0d_%06d.ready",ID,seq),"w");$fclose(file);
  end
  if(input_trace)$fclose(input_trace);$fclose(trace);$fclose(target_trace);
 end
endmodule
module transaction_observed_tb;
 wire [4:0] done;
 for(genvar j=0;j<5;j=j+1)transaction_observed_agent #(.ID(j)) agent_j(.done(done[j]));
 initial begin wait(&done);#100;$display("RESULT PASS transaction_observed_tb");$finish;end
endmodule
