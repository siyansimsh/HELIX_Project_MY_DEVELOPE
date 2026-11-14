`timescale 1ns/1ps
module wire_mac_agent #(parameter ID=0)(output reg done=0);
 reg clk=0,clock_on=1,resetn=0;always #3.2 if(clock_on)clk=~clk;
 integer cycle=0,trace,input_trace,progress,file,index,attempt,wait_edges,scan,kind,offset,value,strobe,mode,stalls,seq=0,reqseq;
 reg [63:0] hrt_data=0;reg [7:0] hrt_keep=255;reg hrt_valid=0,hrt_last=0;wire hrt_ready;
 wire [63:0] m_data,xgmii_data;wire [7:0] m_keep,xgmii_ctrl;wire m_valid,m_last,m_user,mac_ready;
 reg mac_admit=0,inject_term_fault=0;wire m_ready=mac_ready && mac_admit;
 reg [31:0] ps_reply=32'hcafefeed;reg ps_valid=0;wire ps_ready;
 wire [63:0] hrt_accepted,hrt_submitted,hrt_serialized,hrt_enqueued,hrt_completed,other_enqueued,other_completed,ps_accepted,ps_serialized,rf_accepted,rf_serialized;
 wire [31:0] hrt_faults,ps_faults,rf_faults,mac_faults;wire hrt_idle,other_idle,ps_idle,rf_idle,selected_other;
 wire actual_bad,mac_overflow,mac_underflow;reg term_now;integer lane;
 always @* begin term_now=0;for(integer k=0;k<8;k=k+1)if(xgmii_ctrl[k] && xgmii_data[k*8+:8]==8'hfd)term_now=1;end
 wire mac_bad_frame=actual_bad || (inject_term_fault && term_now);
 wire [11:0] s_awaddr,s_araddr;wire [31:0] s_wdata,s_rdata;wire [3:0] s_wstrb;
 wire s_awvalid,s_awready,s_wvalid,s_wready,s_bvalid,s_bready,s_arvalid,s_arready,s_rvalid,s_rready;wire [1:0] s_bresp,s_rresp;
 wire event_irq;wire [31:0] event_fatal;
 legacy_return_mac_observed dut(
  .clk(clk),.resetn(resetn),.hrt_data(hrt_data),.hrt_keep(hrt_keep),.hrt_valid(hrt_valid),.hrt_last(hrt_last),.hrt_ready(hrt_ready),
  .arp_data(64'd0),.arp_keep(8'hff),.arp_valid(1'b0),.arp_last(1'b0),.arp_user(1'b0),.arp_ready(),
  .ps_reply(ps_reply),.ps_valid(ps_valid),.ps_ready(ps_ready),.rf_data(64'd0),.rf_valid(1'b0),.rf_last(1'b0),.rf_ready(),
  .m_data(m_data),.m_keep(m_keep),.m_valid(m_valid),.m_last(m_last),.m_user(m_user),.m_ready(m_ready),
  .xgmii_data(xgmii_data),.xgmii_ctrl(xgmii_ctrl),.mac_bad_frame(mac_bad_frame),.mac_overflow(mac_overflow),.mac_underflow(mac_underflow),
  .hrt_accepted(hrt_accepted),.hrt_submitted(hrt_submitted),.hrt_serialized(hrt_serialized),.hrt_enqueued(hrt_enqueued),.hrt_completed(hrt_completed),
  .other_enqueued(other_enqueued),.other_completed(other_completed),.ps_accepted(ps_accepted),.ps_serialized(ps_serialized),.rf_accepted(rf_accepted),.rf_serialized(rf_serialized),
  .hrt_faults(hrt_faults),.ps_faults(ps_faults),.rf_faults(rf_faults),.mac_faults(mac_faults),.hrt_idle(hrt_idle),.other_idle(other_idle),.ps_idle(ps_idle),.rf_idle(rf_idle),.selected_other(selected_other),
  .event_awaddr(s_awaddr),.event_awvalid(s_awvalid),.event_awready(s_awready),.event_wdata(s_wdata),.event_wstrb(s_wstrb),.event_wvalid(s_wvalid),.event_wready(s_wready),
  .event_bresp(s_bresp),.event_bvalid(s_bvalid),.event_bready(s_bready),.event_araddr(s_araddr),.event_arvalid(s_arvalid),.event_arready(s_arready),
  .event_rdata(s_rdata),.event_rresp(s_rresp),.event_rvalid(s_rvalid),.event_rready(s_rready),.event_irq(event_irq),.event_fatal(event_fatal));
 eth_mac_10g_fifo #(.ENABLE_PADDING(1),.ENABLE_DIC(1),.MIN_FRAME_LENGTH(64),.TX_FIFO_DEPTH(9000),.TX_FRAME_FIFO(1),.RX_FIFO_DEPTH(9000),.RX_FRAME_FIFO(1)) mac(
  .rx_clk(clk),.rx_rst(!resetn),.tx_clk(clk),.tx_rst(!resetn),.logic_clk(clk),.logic_rst(!resetn),.ptp_sample_clk(1'b0),
  .tx_axis_tdata(m_data),.tx_axis_tkeep(m_keep),.tx_axis_tvalid(m_valid && mac_admit),.tx_axis_tready(mac_ready),.tx_axis_tlast(m_last),.tx_axis_tuser(m_user),
  .m_axis_tx_ptp_ts_ready(1'b1),.rx_axis_tready(1'b1),.xgmii_rxd(64'h0707070707070707),.xgmii_rxc(8'hff),.xgmii_txd(xgmii_data),.xgmii_txc(xgmii_ctrl),
  .tx_error_underflow(mac_underflow),.tx_fifo_overflow(mac_overflow),.tx_fifo_bad_frame(actual_bad),.tx_fifo_good_frame(),
  .ptp_ts_96(96'd0),.ptp_ts_step(1'b0),.ifg_delay(8'd12));
 isq_register_bfm bus(.axi_clk(clk),.*);
 reg [31:0] reply_data;reg [1:0] response;reg [63:0] packet[0:11];
 always @(posedge clk)begin
  cycle=cycle+1;
  if(resetn)begin
   $fdisplay(trace,"%0d %016h %02h",cycle,xgmii_data,xgmii_ctrl);
   $fdisplay(progress,"%0d %0d %0d %0d %0d %0d",cycle,other_completed,hrt_completed,dut.event_source.phase,event_irq,event_fatal);
   if(hrt_valid && hrt_ready)$fdisplay(input_trace,"%0d %016h %02h %1h",cycle,hrt_data,hrt_keep,hrt_last);
  end
 end
 task wait_request(input string path);integer f;begin
  forever begin
   f=$fopen(path,"r");if(f)begin $fclose(f);break;end
   f=$fopen("BRIDGE_EXIT","r");if(f)$fatal(1,"wire bridge interrupted");#1000;
  end
 end endtask
 initial begin
  trace=$fopen($sformatf("WIRE_MAC_%0d.hex",ID),"w");input_trace=$fopen($sformatf("WIRE_HRT_%0d.hex",ID),"w");progress=$fopen($sformatf("WIRE_EVENT_PROGRESS_%0d.tsv",ID),"w");
  repeat(32)@(negedge clk);resetn=1;repeat(64)@(negedge clk);clock_on=0;
  file=$fopen($sformatf("WE_READY_%0d",ID),"w");$fclose(file);
  while(!done)begin
   seq=seq+1;wait_request($sformatf("WE_REQ_%0d_%06d.hex",ID,seq));
   file=$fopen($sformatf("WE_REQ_%0d_%06d.hex",ID,seq),"r");
   scan=$fscanf(file,"%h %h %h %h %h %h %h",reqseq,kind,offset,value,strobe,mode,stalls);$fclose(file);
   if(scan!=7 || reqseq!=seq)$fatal(1,"wire bridge identity");clock_on=1;reply_data=0;response=0;
   case(kind)
    1:bus.read_reg(offset[11:0],stalls,reply_data,response);
    2:bus.write_reg(offset[11:0],value,strobe[3:0],mode,stalls,response);
    3:begin
     $readmemh($sformatf("WE_HRT_%0d.hex",ID),packet);
     if(ID==2)packet[11]=packet[11]^1;
     attempt=$fopen($sformatf("WIRE_ATTEMPTED_%0d.hex",ID),"w");for(index=0;index<12;index=index+1)$fdisplay(attempt,"%016h",packet[index]);$fclose(attempt);
     if(ID==0)begin @(negedge clk);ps_valid=1;do @(posedge clk);while(!ps_ready);@(negedge clk);ps_valid=0;end
     for(index=0;index<12;index=index+1)begin
      @(negedge clk);hrt_data=packet[index];hrt_valid=1;hrt_last=index==11;
      wait_edges=0;
      do begin @(posedge clk);wait_edges=wait_edges+1;if(ID==2 && event_fatal)break;if(wait_edges>512)$fatal(1,"HRT admission stalled");end while(!hrt_ready);
      @(negedge clk);hrt_valid=0;hrt_last=0;if(ID==2 && event_fatal)break;
     end
     repeat(8)@(negedge clk);reply_data=hrt_accepted;
    end
    4:begin @(negedge clk);inject_term_fault=ID==1;mac_admit=1;repeat(128)@(negedge clk);reply_data=hrt_completed;end
    5:begin
     file=$fopen($sformatf("WIRE_MAC_COUNTS_%0d.json",ID),"w");
     $fdisplay(file,"{\"case\":%0d,\"accepted\":%0d,\"submitted\":%0d,\"serialized\":%0d,\"enqueued\":%0d,\"completed\":%0d,\"other_completed\":%0d,\"fatal\":%0d,\"retired\":%0d,\"irq\":%0d,\"tap_words\":%0d}",ID,hrt_accepted,hrt_submitted,hrt_serialized,hrt_enqueued,hrt_completed,other_completed,event_fatal,dut.event_source.retired,event_irq,dut.event_source.words);$fclose(file);done=1;
    end
    default:$fatal(1,"unknown wire bridge operation");
   endcase
   @(negedge clk);clock_on=0;
   file=$fopen($sformatf("WE_REPLY_%0d_%06d.hex",ID,seq),"w");$fdisplay(file,"%08h %08h %08h %08h %08h",seq,offset,response,reply_data,cycle);$fclose(file);
   file=$fopen($sformatf("WE_REPLY_%0d_%06d.ready",ID,seq),"w");$fclose(file);
  end
  $fclose(trace);$fclose(input_trace);$fclose(progress);
 end
endmodule

module wire_event_mac_tb;
 wire [13:0] units;wire [2:0] agents;
 for(genvar i=0;i<14;i=i+1)hrt_wire_event_unit #(.ID(i)) unit_i(.done(units[i]));
 for(genvar j=0;j<3;j=j+1)wire_mac_agent #(.ID(j)) agent_j(.done(agents[j]));
 initial begin wait((&units) && (&agents));#100;$display("RESULT PASS wire_event_mac_tb");$finish;end
endmodule
