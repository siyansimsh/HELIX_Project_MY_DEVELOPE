`timescale 1ns/1ps
// File bridge gates its model clock while idle. No Host wall-time qualification.
module axm_fixture #(parameter ID=0)(
 input wire clk,cfg_resetn,s_resetn,stall_w,
 input wire [11:0] s_awaddr,input wire s_awvalid,output wire s_awready,
 input wire [31:0] s_wdata,input wire [3:0] s_wstrb,input wire s_wvalid,output wire s_wready,
 output wire [1:0] s_bresp,output wire s_bvalid,input wire s_bready,
 input wire [11:0] s_araddr,input wire s_arvalid,output wire s_arready,
 output wire [31:0] s_rdata,output wire [1:0] s_rresp,output wire s_rvalid,input wire s_rready,
 output integer aw_count,w_count,ar_count,b_count,r_count,
 output integer original_writes,original_reads
);
 initial begin aw_count=0;w_count=0;ar_count=0;b_count=0;r_count=0;original_writes=0;original_reads=0;end
 wire [31:0] m_window,m_wdata,m_rdata;wire [11:0] m_awaddr,m_araddr;wire [3:0] m_wstrb;
 wire m_awvalid,m_awready,m_wvalid,m_wready,m_bvalid,m_bready,m_arvalid,m_arready,m_rvalid,m_rready;
 wire [1:0] m_bresp,m_rresp;
 axi_transaction_mailbox dut(.*);
 always @(posedge clk)begin
  if(m_awvalid&&m_awready)aw_count=aw_count+1;if(m_wvalid&&m_wready)w_count=w_count+1;
  if(m_arvalid&&m_arready)ar_count=ar_count+1;if(m_bvalid&&m_bready)b_count=b_count+1;if(m_rvalid&&m_rready)r_count=r_count+1;
 end
 generate if(ID==0)begin:real_targets
 wire sel1=m_window==1,sel2=m_window==2;
 wire a_awready,a_wready,a_bvalid,a_arready,a_rvalid;wire [1:0] a_bresp,a_rresp;wire [31:0] a_rdata;
 wire b_awready,b_wready,b_bvalid,b_arready,b_rvalid;wire [1:0] b_bresp,b_rresp;wire [31:0] b_rdata;
 assign m_awready=sel1?a_awready:sel2?b_awready:0;assign m_wready=sel1?a_wready:sel2?b_wready:0;
 assign m_bvalid=sel1?a_bvalid:sel2?b_bvalid:0;assign m_bresp=sel1?a_bresp:b_bresp;
 assign m_arready=sel1?a_arready:sel2?b_arready:0;assign m_rvalid=sel1?a_rvalid:sel2?b_rvalid:0;
 assign m_rdata=sel1?a_rdata:b_rdata;assign m_rresp=sel1?a_rresp:b_rresp;
 wire [3:0] f_awaddr,f_araddr,f_wstrb;wire [31:0] f_wdata,f_rdata,r1,r2,r3;
 wire f_awvalid,f_awready,f_wvalid,f_wready,f_bvalid,f_bready,f_arvalid,f_arready,f_rvalid,f_rready;
 wire [1:0] f_bresp,f_rresp;wire profile_ready,locked,sealed;wire [31:0] config_faults;
 fft_config_guard guard(.rf_clk(clk),.ctrl_clk(clk),.cfg_rf_resetn(cfg_resetn),.cfg_ctrl_resetn(cfg_resetn),.data_release_request(1'b0),
  .s_awaddr(m_awaddr),.s_araddr(m_araddr),.s_awvalid(m_awvalid&&sel1),.s_awready(a_awready),.s_wdata(m_wdata),.s_wstrb(m_wstrb),.s_wvalid(m_wvalid&&sel1),.s_wready(a_wready),
  .s_bresp(a_bresp),.s_bvalid(a_bvalid),.s_bready(m_bready&&sel1),.s_arvalid(m_arvalid&&sel1),.s_arready(a_arready),.s_rdata(a_rdata),.s_rresp(a_rresp),.s_rvalid(a_rvalid),.s_rready(m_rready&&sel1),
  .m_awaddr(f_awaddr),.m_araddr(f_araddr),.m_awvalid(f_awvalid),.m_awready(f_awready),.m_wdata(f_wdata),.m_wstrb(f_wstrb),.m_wvalid(f_wvalid),.m_wready(f_wready),
  .m_bresp(f_bresp),.m_bvalid(f_bvalid),.m_bready(f_bready),.m_arvalid(f_arvalid),.m_arready(f_arready),.m_rdata(f_rdata),.m_rresp(f_rresp),.m_rvalid(f_rvalid),.m_rready(f_rready),
  .profile_ready(profile_ready),.locked(locked),.sealed(sealed),.faults(config_faults));
 OFDM_DEMOD_AXI_LITE target(.R1(r1),.R2(r2),.R3(r3),.S_AXI_ACLK(clk),.S_AXI_ARESETN(cfg_resetn),
  .S_AXI_AWADDR(f_awaddr),.S_AXI_AWPROT(3'd0),.S_AXI_AWVALID(f_awvalid),.S_AXI_AWREADY(f_awready),.S_AXI_WDATA(f_wdata),.S_AXI_WSTRB(f_wstrb),.S_AXI_WVALID(f_wvalid),.S_AXI_WREADY(f_wready),
  .S_AXI_BRESP(f_bresp),.S_AXI_BVALID(f_bvalid),.S_AXI_BREADY(f_bready),.S_AXI_ARADDR(f_araddr),.S_AXI_ARPROT(3'd0),.S_AXI_ARVALID(f_arvalid),.S_AXI_ARREADY(f_arready),
  .S_AXI_RDATA(f_rdata),.S_AXI_RRESP(f_rresp),.S_AXI_RVALID(f_rvalid),.S_AXI_RREADY(f_rready));
 rxs1_register_frontend receiver(.axi_clk(clk),.axi_resetn(cfg_resetn),
  .s_awaddr(m_awaddr),.s_araddr(m_araddr),.s_awvalid(m_awvalid&&sel2),.s_awready(b_awready),.s_wdata(m_wdata),.s_wstrb(m_wstrb),.s_wvalid(m_wvalid&&sel2),.s_wready(b_wready),
  .s_bresp(b_bresp),.s_bvalid(b_bvalid),.s_bready(m_bready&&sel2),.s_arvalid(m_arvalid&&sel2),.s_arready(b_arready),.s_rdata(b_rdata),.s_rresp(b_rresp),.s_rvalid(b_rvalid),.s_rready(m_rready&&sel2),
  .command_ready(1'b1),.bank_valid(1'b0),.command_fault(1'b0),.bank_words(1024'd0),
  .command_valid(),.cancel_valid(),.release_valid(),.command_op(),.command_cookie(),.command_nonce(),.ticket_cookie(),.release_cookie());
 always @(posedge clk)begin if(f_awvalid&&f_awready)original_writes=original_writes+1;if(f_rvalid&&f_rready)original_reads=original_reads+1;end

 end else begin:constructed_target
  reg aw=0,w=0,bvalid=0,rvalid=0;integer age=0;
  assign m_awready=!aw && !bvalid;assign m_wready=!stall_w && !w && !bvalid;
  assign m_arready=!rvalid;assign m_bvalid=bvalid;assign m_bresp=ID==1?2:0;
  assign m_rvalid=rvalid;assign m_rresp=0;assign m_rdata=32'h12340000+ID;
  always @(posedge clk)begin
   if(m_awvalid&&m_awready)aw<=1;if(m_wvalid&&m_wready)w<=1;
   if(aw&&w&&!bvalid)begin if(ID==1 && age<150)age<=age+1;else bvalid<=1;end
   if(bvalid&&m_bready)begin bvalid<=0;aw<=0;w<=0;age<=0;end
   if(m_arvalid&&m_arready)rvalid<=1;if(rvalid&&m_rready)rvalid<=0;
  end
 end endgenerate
endmodule

module axm_unit #(parameter ID=0)(output reg done);
 initial done=0;
 reg clk=0,clock_on=1,cfg_resetn=0,s_resetn=0,stall_w=0;always #5 if(clock_on)clk=~clk;
 wire [11:0] s_awaddr,s_araddr;wire [31:0] s_wdata,s_rdata;wire [3:0] s_wstrb;
 wire s_awvalid,s_awready,s_wvalid,s_wready,s_bvalid,s_bready,s_arvalid,s_arready,s_rvalid,s_rready;wire [1:0] s_bresp,s_rresp;
 wire [31:0] aw_count,w_count,ar_count,b_count,r_count,original_writes,original_reads;
 axm_fixture #(.ID(ID+10)) f(.*);
 isq_register_bfm #(.SINGLE_OUTSTANDING(0)) bus(.axi_clk(clk),.*);
 reg [31:0] data;reg [1:0] resp;reg [767:0] frozen;integer i,file;
 task write(input [11:0] a,input [31:0] d,input [1:0] expected=0,input [3:0] strobe=15,input integer mode=0,stalls=0);
  begin bus.write_reg(a,d,strobe,mode,stalls,resp);if(resp!==expected)$fatal(1,"axm unit%0d write %h resp%0d expected%0d",ID,a,resp,expected);end
 endtask
 task read(input [11:0] a,input [1:0] expected=0,input integer stalls=0);
  begin bus.read_reg(a,stalls,data,resp);if(resp!==expected)$fatal(1,"axm unit%0d read%h resp%0d",ID,a,resp);end
 endtask
 task bind0;begin write('h40,101);write('h44,0);write('h20,1);end endtask
 task stage0(input [31:0] offset=0,input [31:0] op=1);begin
  write('h40,101);write('h44,0);write('h48,1);write('h4c,0);write('h50,op);write('h54,3);
  write('h58,offset);write('h5c,op==2?42:0);write('h60,op==2?15:0);write('h64,128);
 end endtask
 task complete0;begin
  bind0();stage0();write('h20,2,0,15,1,7);
  while(!f.dut.bank_valid)@(negedge clk);write('h20,3);frozen=f.dut.view_words;
 end endtask
 initial begin
  repeat(4)@(negedge clk);cfg_resetn=1;s_resetn=1;repeat(3)@(negedge clk);
  case(ID)
   0:begin
    bind0();stage0();write('h20,2,0,15,2,9);while(!f.dut.bank_valid)@(negedge clk);
    if(ar_count!=1 || f.dut.accepted!=1)$fatal(1,"submit repeated under B backpressure");
    write('h20,3);frozen=f.dut.view_words;
    for(i=0;i<24;i=i+1)begin read('h100+4*i,0,3);if(data!==frozen[i*32+:32])$fatal(1,"held view changed");end
    write('h48,1);write('h4c,0);write('h20,4);if(f.dut.pending || f.dut.view_held || f.dut.bank_valid)$fatal(1,"matching release");
   end
   1:write('h20,2,2);
   2:begin write('h20,2,0,0);write('h40,1,2,1);end
   3:read('h100,2);
   4:begin write('h40,101);write('h40,101,2);end
   5:begin write('h40,0);write('h44,0);write('h20,1,2);end
   6:begin complete0();write('h48,2);write('h4c,0);write('h20,4,2);if(!f.dut.view_held || f.dut.view_words!==frozen)$fatal(1,"wrong release changed view");end
   7:begin bind0();stage0();fork
    write('h20,2,2);
    begin wait(f.dut.fire);bus.read_reg('hfff,0,data,resp);if(resp!=2)$fatal(1,"concurrent malformed read");end
    join
   end
   8:begin
    bind0();stage0(0,2);stall_w=1;
    write('h20,2);while(f.dut.engine.live_mask!=1)@(negedge clk);
    clock_on=0;#1;s_resetn=0;#2;s_resetn=1;#2;
    if(!f.dut.warm_reset || !f.m_wvalid)$fatal(1,"PS reset withdrew target VALID");
    clock_on=1;repeat(3)@(negedge clk);if(f.dut.front_faults!=16 || !f.m_wvalid)$fatal(1,"PS reset not retained");
    stall_w=0;while(!f.dut.bank_valid)@(negedge clk);
    if(f.dut.engine_faults!=0 || b_count!=1)$fatal(1,"PS reset incorrectly reset downstream engine");
   end
   9:begin complete0();write('h40,101,2);if(f.dut.view_words!==frozen)$fatal(1,"pending staging mutation");end
   10:begin bind0();write('h40,202);write('h44,0);write('h20,1,2);end
   11:write('h41,1,2);
   12:begin complete0();write('h20,3,2);if(f.dut.view_words!==frozen)$fatal(1,"second latch changed view");end
   13:begin bind0();write('h40,101);write('h44,0);write('h20,2,2);end
   14:begin bind0();stage0(32'hb0007000);write('h20,2);while(!f.dut.bank_valid)@(negedge clk);if(f.dut.bank_words[2*32+:32]!=2)$fatal(1,"physical offset accepted");end
  endcase
  if($isunknown({aw_count,w_count,ar_count,b_count,r_count,f.dut.front_faults,f.dut.engine_faults,f.dut.accepted}))$fatal(1,"unknown mailbox unit counts id%0d",ID);
  if(ID==1 || ID==2 || ID==3 || ID==4 || ID==5 || ID==7 || ID==10 || ID==11 || ID==13 || ID==14)
   if(aw_count || w_count || ar_count || b_count || r_count)$fatal(1,"negative PS case issued target I/O id%0d",ID);
  file=$fopen($sformatf("MB_UNIT_%0d.json",ID),"w");
  $fdisplay(file,"{\"aw\":%0d,\"w\":%0d,\"ar\":%0d,\"b\":%0d,\"r\":%0d,\"accepted\":%0d,\"front_faults\":%0d,\"engine_faults\":%0d}",aw_count,w_count,ar_count,b_count,r_count,f.dut.accepted,f.dut.front_faults,f.dut.engine_faults);$fclose(file);
  $display("PASS axm_unit_%0d",ID);done=1;
 end
endmodule

module axm_bridge #(parameter ID=0)(output reg done);
 initial done=0;
 reg clk=0,clock_on=1,cfg_resetn=0,s_resetn=0,stall_w=0;always #5 if(clock_on)clk=~clk;
 wire [11:0] s_awaddr,s_araddr;wire [31:0] s_wdata,s_rdata;wire [3:0] s_wstrb;
 wire s_awvalid,s_awready,s_wvalid,s_wready,s_bvalid,s_bready,s_arvalid,s_arready,s_rvalid,s_rready;wire [1:0] s_bresp,s_rresp;
 wire [31:0] aw_count,w_count,ar_count,b_count,r_count,original_writes,original_reads;
 axm_fixture #(.ID(ID)) f(.*);isq_register_bfm #(.SINGLE_OUTSTANDING(0)) bus(.axi_clk(clk),.*);
 integer cycles=0,request=1,rid,kind,offset,value,strobe,mode,stalls,file,scan,n;
 reg [31:0] data;reg [1:0] resp;
 always @(posedge clk)cycles=cycles+1;
 task counts;integer out;begin
  out=$fopen($sformatf("MB_%0d_COUNTS.json",ID),"w");
  $fdisplay(out,"{\"aw\":%0d,\"w\":%0d,\"ar\":%0d,\"b\":%0d,\"r\":%0d,\"accepted\":%0d,\"front_faults\":%0d,\"engine_faults\":%0d,\"view_held\":%0d,\"pending\":%0d,\"late_valid\":%0d,\"original_writes\":%0d,\"original_reads\":%0d,\"cycles\":%0d}",
   aw_count,w_count,ar_count,b_count,r_count,f.dut.accepted,f.dut.front_faults,f.dut.engine_faults,f.dut.view_held,f.dut.pending,f.dut.late_valid,original_writes,original_reads,cycles);$fclose(out);
  out=$fopen($sformatf("MB_%0d_FINAL_BANK.hex",ID),"w");for(n=0;n<24;n=n+1)$fdisplay(out,"%08h",f.dut.bank_words[n*32+:32]);$fclose(out);
 end endtask
 initial begin
  repeat(5)@(negedge clk);cfg_resetn=1;s_resetn=1;repeat(4)@(negedge clk);clock_on=0;
  file=$fopen($sformatf("MB_%0d_READY",ID),"w");$fclose(file);
  forever begin
   file=$fopen("BRIDGE_EXIT","r");if(file)begin $fclose(file);counts();done=1;wait(0);end
   file=$fopen($sformatf("MB_%0d_REQUEST_%06d.hex",ID,request),"r");
   if(file)begin
    scan=$fscanf(file,"%h %h %h %h %h %h %h",rid,kind,offset,value,strobe,mode,stalls);$fclose(file);
    if(scan!=7 || rid!=request)$fatal(1,"invalid immutable mailbox fixture request");
    clock_on=1;repeat(2)@(negedge clk);data=0;resp=0;
    case(kind)
     1:bus.read_reg(offset[11:0],stalls,data,resp);
     2:bus.write_reg(offset[11:0],value,strobe[3:0],mode,stalls,resp);
     3:case(offset)
      0:begin s_resetn=0;repeat(2)@(negedge clk);s_resetn=1;repeat(3)@(negedge clk);end
      1:repeat(value)@(negedge clk);
      default:$fatal(1,"unknown fixture-only control");
     endcase
     default:$fatal(1,"unknown PS fixture operation");
    endcase
    repeat(3)@(negedge clk);clock_on=0;
    file=$fopen($sformatf("MB_%0d_REPLY_%06d.hex",ID,request),"w");$fdisplay(file,"%08h %08h %08h %08h %08h",request,offset,resp,data,cycles);$fclose(file);
    file=$fopen($sformatf("MB_%0d_REPLY_%06d.ready",ID,request),"w");$fclose(file);request=request+1;
   end
   #1000;
  end
 end
endmodule

module axi_mailbox_tb;
 wire [14:0] units_done;wire [6:0] bridges_done;
 for(genvar i=0;i<15;i=i+1)begin:units axm_unit #(.ID(i)) u(units_done[i]);end
 for(genvar i=0;i<7;i=i+1)begin:bridges axm_bridge #(.ID(i)) b(bridges_done[i]);end
 initial begin wait((&units_done)&&(&bridges_done));$display("RESULT PASS axi_mailbox_tb");$finish;end
endmodule
