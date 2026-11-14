`timescale 1ns/1ps
module legacy_completion_agent #(parameter ID=0)(output reg done);
 reg clk=0,on=1,resetn=0;
 wire permit,irq;
 always #3.2 if(on)clk=~clk;
 reg [31:0] reply_data=0;reg reply_offer=0;wire reply_valid=reply_offer && permit;reg reply_ready=1;
 reg valid=0,ready=1,last=0,user=0,origin_ps=0;
 reg [63:0] lane_enqueued=0,lane_completed=0,accepted=0,serialized=0;
 wire [63:0] enqueued,completed,completed_ticket,ticket;wire tapped;wire [31:0] track_faults,fatal;wire [3:0] pending;
 reg override_ticket=0;wire [63:0] ps_ticket=override_ticket?ticket+1:ticket;
 legacy_frame_tracker tracker(.clk(clk),.resetn(resetn),.valid(valid),.ready(ready),.last(last),.user(user),.origin_ps(origin_ps),
  .ps_ticket(ps_ticket),.ps_tapped(tapped),.lane_enqueued(lane_enqueued),.lane_completed(lane_completed),.ps_enqueued(enqueued),.ps_completed(completed),.completed_ticket(completed_ticket),.faults(track_faults),.pending(pending));
 wire reply_idle=1;wire [31:0] source_faults=track_faults;
 reg [11:0] s_awaddr=0,s_araddr=0;reg [31:0] s_wdata=0;reg [3:0] s_wstrb=0;
 reg s_awvalid=0,s_wvalid=0,s_bready=0,s_arvalid=0,s_rready=0;
 wire s_awready,s_wready,s_bvalid,s_arready,s_rvalid;wire [1:0] s_bresp,s_rresp;wire [31:0] s_rdata;
 legacy_wire_event_csr #(.MAX_CYCLES(512)) csr(.*);
 task check(input ok,input string why);if(ok!==1'b1)$fatal(1,"LWE unit%0d %s",ID,why);endtask
 task write_reg(input [11:0] a,input [31:0] d,input [3:0] mask,input integer bad);integer n;begin
  @(negedge clk);s_awaddr=a;s_awvalid=1;n=0;
  do begin @(posedge clk);n=n+1;check(n<32,"AW bound");end while(!s_awready);
  @(negedge clk);s_awvalid=0;repeat(ID%3)@(negedge clk);s_wdata=d;s_wstrb=mask;s_wvalid=1;
  do @(posedge clk);while(!s_wready);
  @(negedge clk);s_wvalid=0;wait(s_bvalid);check(s_bresp==(bad?2:0),"write response");
  repeat(2)@(negedge clk);s_bready=1;@(posedge clk);@(negedge clk);s_bready=0;
 end endtask
 reg [31:0] read_data;
 task read_reg(input [11:0] a,input integer bad);begin
  @(negedge clk);s_araddr=a;s_arvalid=1;do @(posedge clk);while(!s_arready);
  @(negedge clk);s_arvalid=0;wait(s_rvalid);check(s_rresp==(bad?2:0),"read response");read_data=s_rdata;
  repeat(2)@(negedge clk);s_rready=1;@(posedge clk);@(negedge clk);s_rready=0;
 end endtask
 task bind_source;begin write_reg('h40,777,15,0);write_reg('h44,0,15,0);write_reg('h20,1,15,0);end endtask
 task begin_reply(input [63:0] rx,input [63:0] tx);begin
  write_reg('h48,rx[31:0],15,0);write_reg('h4c,rx[63:32],15,0);write_reg('h50,tx[31:0],15,0);write_reg('h54,tx[63:32],15,0);write_reg('h58,32'hcafe0005,15,0);write_reg('h20,2,15,0);
 end endtask
 task tap_reply;begin
  @(negedge clk);reply_data=32'hcafe0005;reply_offer=1;@(posedge clk);check(permit,"raw PS permitted");accepted<=accepted+1'b1;
  @(negedge clk);reply_offer=0;
 end endtask
 task frame(input integer ps);begin
  @(negedge clk);valid=1;last=1;origin_ps=ps;@(posedge clk);lane_enqueued<=lane_enqueued+1'b1;if(ps)serialized<=serialized+1'b1;
  @(negedge clk);valid=0;last=0;repeat(2)@(negedge clk);
 end endtask
 task term;begin @(negedge clk);lane_completed=lane_completed+1;repeat(3)@(negedge clk);end endtask
 reg [1023:0] frozen,second;integer j,fd,negative;reg [31:0] expected;
 initial begin
  done=0;repeat(8)@(negedge clk);resetn=1;repeat(4)@(negedge clk);negative=ID!=0 && ID!=10;
  if(ID==14)begin write_reg('h40,777,3,1);expected=2;end
  else if(ID==15)begin bind_source();read_reg('h100,1);expected=1;end
  else begin
   bind_source();expected=0;
   if(ID!=2 && ID!=6 && ID!=7 && ID!=9)begin_reply(6,6);
   case(ID)
    0,10:begin
     tap_reply();frame(0);frame(1);frame(0);term();read_reg('h8,0);check(!(read_data&4) && completed==0,"ARP TERM cannot complete PS");
     term();repeat(3)@(negedge clk);read_reg('h8,0);check(read_data&4 && completed_ticket==6,"PS TERM exact ticket");
     write_reg('h20,3,15,0);for(j=0;j<32;j=j+1)begin read_reg('h100+j*4,0);frozen[j*32+:32]=read_data;end
     term();for(j=0;j<32;j=j+1)begin read_reg('h100+j*4,0);check(read_data===frozen[j*32+:32],"held bank changed on RF TERM");end
     write_reg('h20,4,15,0);write_reg('h20,5,15,0);
     if(ID==0)begin
      begin_reply(9,8);tap_reply();frame(1);term();repeat(3)@(negedge clk);
      write_reg('h20,3,15,0);for(j=0;j<32;j=j+1)begin read_reg('h100+j*4,0);second[j*32+:32]=read_data;end
      write_reg('h20,4,15,0);write_reg('h20,5,15,0);
      read_reg('h7c,0);check(read_data==8,"global TX sequence lost at ACK");read_reg('h80,0);check(read_data==0,"TX high word");
     end
    end
    1:begin @(negedge clk);reply_data=32'hcafe0006;reply_offer=1;repeat(3)@(negedge clk);check(!permit && accepted==0,"wrong payload not fenced");reply_offer=0;expected=64;end
    2:begin @(negedge clk);reply_offer=1;reply_data=5;repeat(3)@(negedge clk);reply_offer=0;expected=64;end
    3:begin write_reg('h20,5,15,1);expected=8;end
    4:begin tap_reply();override_ticket=1;frame(1);term();expected=128;end
    5:begin tap_reply();@(negedge clk);reply_offer=1;reply_data=32'hcafe0005;repeat(3)@(negedge clk);reply_offer=0;expected=64;end
    6:begin @(negedge clk);lane_completed=2;repeat(3)@(negedge clk);expected=32;end
    7:begin term();expected=32;end
    8:begin tap_reply();@(negedge clk);valid=1;last=0;origin_ps=1;@(negedge clk);origin_ps=0;last=1;lane_enqueued=1;@(negedge clk);valid=0;expected=32;end
    9:begin for(j=0;j<9;j=j+1)frame(0);expected=32;end
    11:begin repeat(520)@(negedge clk);expected=256;end
    12:begin tap_reply();resetn=0;#19;resetn=1;expected=16;end
    13:begin tap_reply();@(negedge clk);on=0;#17;resetn=0;#19;resetn=1;#13;check(irq && fatal[4],"stopped-clock reset lost");on=1;expected=16;end
   endcase
  end
  repeat(8)@(negedge clk);
  if(negative)check(fatal&expected && irq && !permit && csr.retired==0,"fatal or failed retirement");
  else begin check(fatal==0 && track_faults==0 && csr.retired==(ID==0?2:1),"normal retire prefix");check(completed==csr.retired,"nonPS counted as PS");end
  fd=$fopen($sformatf("LWE_UNIT_%0d.json",ID),"w");
  $fdisplay(fd,"{\"case\":%0d,\"retired\":%0d,\"ps_enqueued\":%0d,\"ps_completed\":%0d,\"completed_ticket\":%0d,\"lane_enqueued\":%0d,\"lane_completed\":%0d,\"fatal\":%0d,\"tracker_faults\":%0d}",ID,csr.retired,enqueued,completed,completed_ticket,lane_enqueued,lane_completed,fatal,track_faults);$fclose(fd);
  if(ID==0)begin
   fd=$fopen("LWE_BANK_FIRST.hex","w");for(j=0;j<32;j=j+1)$fdisplay(fd,"%08h",frozen[j*32+:32]);$fclose(fd);
   fd=$fopen("LWE_BANK_SECOND.hex","w");for(j=0;j<32;j=j+1)$fdisplay(fd,"%08h",second[j*32+:32]);$fclose(fd);
  end
  done=1;on=0;
 end
endmodule
module legacy_completion_units;
 wire [15:0] done;
 for(genvar k=0;k<16;k=k+1)legacy_completion_agent #(.ID(k)) agent(done[k]);
 initial begin wait(&done);$display("RESULT PASS legacy_completion_units");$finish;end
 initial begin #500000;$fatal(1,"LWE global bound");end
endmodule
