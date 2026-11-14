`timescale 1ns/1ps
`include "LIFETIME_OBSERVED.vh"
module lifetime_observed_agent #(parameter ID=0)(output reg done=0);
 reg clk=0,rx_clk=0,rf_clk=0,clock_on=1,resetn=0,rx_resetn=0,rf_resetn=0;
 always #3.2 if(clock_on)clk=~clk;
 always #4.1 if(clock_on)rx_clk=~rx_clk;
 always #5.0 if(clock_on)rf_clk=~rf_clk;
 integer cycle=0,trace,input_trace,ps_trace,file,scan,seq=0,reqseq,kind,offset,value,strobe,mode,stalls,index,edges;
 integer dma_beats=0,ps_words=0,pulse_seen=0,stopped_cycle=0;
 reg [63:0] hrt_data=0,x_rxd=64'h0707070707070707;reg [7:0] x_rxc=255;
 reg hrt_valid=0,hrt_last=0,ps_reply_valid=0;wire hrt_ready,ps_reply_ready;
 wire [63:0] x_txd,ps_data,hrt_accepted,hrt_submitted,hrt_serialized,hrt_enqueued,hrt_completed,other_completed;
 wire [7:0] x_txc,ps_keep;wire ps_valid,ps_last;
 wire lifetime_armed,lifetime_fatal,lifetime_valid,lifetime_core_resetn,event_irq,event_attach_ready;
 wire [31:0] lifetime_faults,event_fatal;
 wire [11:0] s_awaddr,s_araddr;wire [31:0] s_wdata,s_rdata;wire [3:0] s_wstrb;
 wire s_awvalid,s_awready,s_wvalid,s_wready,s_bvalid,s_bready,s_arvalid,s_arready,s_rvalid,s_rready;wire [1:0] s_bresp,s_rresp;
 legacy_lifetime_observed_assembly dut(
  .clk(clk),.rx_clk(rx_clk),.rf_clk(rf_clk),.resetn(resetn),.rx_resetn(rx_resetn),.rf_resetn(rf_resetn),
  .session_cancel(1'b0),.side_info_completed(1'b0),.x_rxd(x_rxd),.x_rxc(x_rxc),.x_txd(x_txd),.x_txc(x_txc),
  .hrt_dma_data(hrt_data),.hrt_dma_valid(hrt_valid),.hrt_dma_last(hrt_last),.hrt_dma_ready(hrt_ready),
  .ps_reply_data(32'hcafefeed),.ps_reply_valid(ps_reply_valid),.ps_reply_ready(ps_reply_ready),
  .return_input_data(64'd0),.return_input_valid(1'b0),.return_input_last(1'b0),
  .e_ready(1'b1),.ps_ready(1'b1),.rf_ready(1'b1),.ps_data(ps_data),.ps_keep(ps_keep),.ps_valid(ps_valid),.ps_last(ps_last),
  .wdata(32'd0),.awaddr(5'd0),.araddr(5'd0),.wstrb(4'd0),.awvalid(1'b0),.wvalid(1'b0),.bready(1'b1),.arvalid(1'b0),.rready(1'b1),
  .hrt_accepted(hrt_accepted),.hrt_submitted(hrt_submitted),.hrt_serialized(hrt_serialized),.hrt_enqueued(hrt_enqueued),.hrt_completed(hrt_completed),.other_completed(other_completed),
  .lifetime_armed(lifetime_armed),.lifetime_fatal(lifetime_fatal),.lifetime_valid(lifetime_valid),.lifetime_faults(lifetime_faults),.lifetime_core_resetn(lifetime_core_resetn),
  .event_awaddr(s_awaddr),.event_awvalid(s_awvalid),.event_awready(s_awready),.event_wdata(s_wdata),.event_wstrb(s_wstrb),.event_wvalid(s_wvalid),.event_wready(s_wready),
  .event_bresp(s_bresp),.event_bvalid(s_bvalid),.event_bready(s_bready),.event_araddr(s_araddr),.event_arvalid(s_arvalid),.event_arready(s_arready),
  .event_rdata(s_rdata),.event_rresp(s_rresp),.event_rvalid(s_rvalid),.event_rready(s_rready),.event_irq(event_irq),.event_fatal(event_fatal),.event_attach_ready(event_attach_ready));
 isq_register_bfm bus(.axi_clk(clk),.*);
 reg [63:0] packet[0:11];reg [71:0] background[0:`LIFETIME_PS_WORDS-1];reg [31:0] reply_data;reg [1:0] response;
 always @(posedge clk)begin
  cycle=cycle+1;
  if(resetn)$fdisplay(trace,"%0d %016h %02h",cycle,x_txd,x_txc);
  if(hrt_valid && hrt_ready)begin dma_beats=dma_beats+1;$fdisplay(input_trace,"%0d %016h ff %1h",cycle,hrt_data,hrt_last);end
  if(ps_valid)begin ps_words=ps_words+1;$fdisplay(ps_trace,"%016h %02h %1h",ps_data,ps_keep,ps_last);end
 end
 task wait_request(input string path);integer f;begin
  forever begin
   f=$fopen(path,"r");if(f)begin $fclose(f);break;end
   f=$fopen("BRIDGE_EXIT","r");if(f)$fatal(1,"lifetime bridge interrupted");#1000;
  end
 end endtask
 task stopped_reset;integer before_beats;begin
  @(negedge clk);clock_on=0;stopped_cycle=cycle;before_beats=dma_beats;
  hrt_valid=1;hrt_last=0;hrt_data=ID==5?packet[0]:packet[3];
  #2;if(ID==1)resetn=0;else if(ID==2)rx_resetn=0;else rf_resetn=0;
  #9;
  if(cycle!=stopped_cycle || !(event_fatal&16) || !event_irq || hrt_ready || !lifetime_fatal || lifetime_core_resetn)$fatal(1,"stopped reset did not fence");
  if(dut.event_source.nonce!=777 || dut.event_source.retired!=(ID==5?1:0))$fatal(1,"reset adopted a new identity");
  if(lifetime_faults!=(ID==1?1:ID==2?2:4))$fatal(1,"wrong retained reset cause");
  if(ID==1)resetn=1;else if(ID==2)rx_resetn=1;else rf_resetn=1;
  #11;if(cycle!=stopped_cycle || !(event_fatal&16) || hrt_ready || lifetime_valid)$fatal(1,"reset release rearmed stopped lifetime");
  pulse_seen=1;clock_on=1;repeat(32)@(negedge clk);
  if(dma_beats!=before_beats || hrt_ready || lifetime_core_resetn)$fatal(1,"post-reset HRT escaped fence");
  hrt_valid=0;
 end endtask
 initial begin
  trace=$fopen($sformatf("FULL_MAC_%0d.hex",ID),"w");input_trace=$fopen($sformatf("FULL_HRT_%0d.hex",ID),"w");ps_trace=$fopen($sformatf("FULL_PS_%0d.hex",ID),"w");
  repeat(24)@(negedge clk);rx_resetn=1;repeat(9)@(negedge clk);rf_resetn=1;repeat(7)@(negedge clk);resetn=1;
  repeat(256)@(negedge clk);
  if(!event_attach_ready || event_fatal || !lifetime_valid)$fatal(1,"full lifetime not ready after cold startup");
  clock_on=0;file=$fopen($sformatf("WE_READY_%0d",ID),"w");$fclose(file);
  while(!done)begin
   seq=seq+1;wait_request($sformatf("WE_REQ_%0d_%06d.hex",ID,seq));
   file=$fopen($sformatf("WE_REQ_%0d_%06d.hex",ID,seq),"r");scan=$fscanf(file,"%h %h %h %h %h %h %h",reqseq,kind,offset,value,strobe,mode,stalls);$fclose(file);
   if(scan!=7 || reqseq!=seq)$fatal(1,"lifetime request identity");clock_on=1;reply_data=0;response=0;
   case(kind)
    1:bus.read_reg(offset[11:0],stalls,reply_data,response);
    2:bus.write_reg(offset[11:0],value,strobe[3:0],mode,stalls,response);
    3:begin
     $readmemh($sformatf("WE_HRT_%0d.hex",ID),packet);
     if(ID==0)begin @(negedge clk);ps_reply_valid=1;do @(posedge clk);while(!ps_reply_ready);@(negedge clk);ps_reply_valid=0;end
     for(index=0;index<((ID>=1 && ID<=3)?3:12);index=index+1)begin
      @(negedge clk);hrt_data=packet[index];hrt_valid=1;hrt_last=index==11;edges=0;
      do begin @(posedge clk);edges=edges+1;if(edges>512)$fatal(1,"full HRT admission stalled");end while(!hrt_ready);
      @(negedge clk);hrt_valid=0;hrt_last=0;
     end
     if(ID>=1 && ID<=3)stopped_reset();
     reply_data=dma_beats;
    end
    4:begin if(ID!=5)$fatal(1,"unexpected postACK reset case");stopped_reset();end
    5:begin
     file=$fopen($sformatf("FULL_COUNTS_%0d.json",ID),"w");
     $fdisplay(file,"{\"case\":%0d,\"accepted\":%0d,\"submitted\":%0d,\"serialized\":%0d,\"enqueued\":%0d,\"completed\":%0d,\"other_completed\":%0d,\"fatal\":%0d,\"retired\":%0d,\"nonce\":%0d,\"tap_words\":%0d,\"dma_beats\":%0d,\"lifetime_faults\":%0d,\"pulse_seen\":%0d,\"ps_words\":%0d}",ID,hrt_accepted,hrt_submitted,hrt_serialized,hrt_enqueued,hrt_completed,other_completed,event_fatal,dut.event_source.retired,dut.event_source.nonce,dut.event_source.words,dma_beats,lifetime_faults,pulse_seen,ps_words);$fclose(file);done=1;
    end
    6:begin
     if(ID!=0)$fatal(1,"unexpected background ingress");$readmemh("BACKGROUND_PS.hex",background);
     for(index=0;index<`LIFETIME_PS_WORDS;index=index+1)begin @(negedge rx_clk);x_rxd=background[index][63:0];x_rxc=background[index][71:64];end
     @(negedge rx_clk);x_rxd=64'h0707070707070707;x_rxc=255;repeat(256)@(negedge clk);
     if(ps_words!=8)$fatal(1,"legacy PS did not cross full RX assembly");
    end
    7:begin if(ID!=4)$fatal(1,"unexpected preoffer");@(negedge clk);hrt_data=64'h0001000131545248;hrt_valid=1;repeat(3)@(negedge clk);if(hrt_ready || dma_beats)$fatal(1,"preoffer accepted without BEGIN");end
    default:$fatal(1,"unknown lifetime operation");
   endcase
   @(negedge clk);clock_on=0;
   file=$fopen($sformatf("WE_REPLY_%0d_%06d.hex",ID,seq),"w");$fdisplay(file,"%08h %08h %08h %08h %08h",seq,offset,response,reply_data,cycle);$fclose(file);
   file=$fopen($sformatf("WE_REPLY_%0d_%06d.ready",ID,seq),"w");$fclose(file);
  end
  $fclose(trace);$fclose(input_trace);$fclose(ps_trace);
 end
endmodule
module lifetime_observed_tb;
 wire [5:0] done;
 for(genvar j=0;j<6;j=j+1)lifetime_observed_agent #(.ID(j)) agent_j(.done(done[j]));
 initial begin wait(&done);#100;$display("RESULT PASS lifetime_observed_tb");$finish;end
endmodule
