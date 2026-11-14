`timescale 1ns/1ps
module ps_axi128_unit #(parameter ID=0)(output reg done=0);
 localparam [39:0] TEST_BASE=40'h00b0020000; // synthetic fixture mapping only
 reg ps_clk=0,ctrl_clk=0,ps_on=1,ctrl_on=1,ps_resetn=0,ctrl_resetn=0;
 always #5 if(ps_on)ps_clk=~ps_clk;always #3.2 if(ctrl_on)ctrl_clk=~ctrl_clk;
 wire [15:0] s_axi_awid;
 wire [39:0] s_axi_awaddr;
 wire [7:0] s_axi_awlen;
 wire [2:0] s_axi_awsize;
 wire [1:0] s_axi_awburst;
 wire [0:0] s_axi_awlock;
 wire [3:0] s_axi_awcache;
 wire [2:0] s_axi_awprot;
 wire [3:0] s_axi_awregion;
 wire [3:0] s_axi_awqos;
 wire s_axi_awvalid;
 wire s_axi_awready;
 wire [127:0] s_axi_wdata;
 wire [15:0] s_axi_wstrb;
 wire s_axi_wlast;
 wire s_axi_wvalid;
 wire s_axi_wready;
 wire [15:0] s_axi_bid;
 wire [1:0] s_axi_bresp;
 wire s_axi_bvalid;
 wire s_axi_bready;
 wire [15:0] s_axi_arid;
 wire [39:0] s_axi_araddr;
 wire [7:0] s_axi_arlen;
 wire [2:0] s_axi_arsize;
 wire [1:0] s_axi_arburst;
 wire [0:0] s_axi_arlock;
 wire [3:0] s_axi_arcache;
 wire [2:0] s_axi_arprot;
 wire [3:0] s_axi_arregion;
 wire [3:0] s_axi_arqos;
 wire s_axi_arvalid;
 wire s_axi_arready;
 wire [15:0] s_axi_rid;
 wire [127:0] s_axi_rdata;
 wire [1:0] s_axi_rresp;
 wire s_axi_rlast;
 wire s_axi_rvalid;
 wire s_axi_rready;
 wire target_resetn,irq_ps;wire [31:0] bridge_faults;
 wire [23:0] m_awaddr,m_araddr;wire [63:0] m_wdata,m_rdata;wire [7:0] m_wstrb;
 wire [1:0] m_awvalid,m_awready,m_wvalid,m_wready,m_bvalid,m_bready,m_arvalid,m_arready,m_rvalid,m_rready;
 wire [3:0] m_bresp,m_rresp;wire event_irq_ctrl;
 ps_axi128_entry #(.BASE_VALID(1),.BASE_ADDR(TEST_BASE)) dut(.*);
 ps_axi128_bfm bus(.*);
 axi_transaction_mailbox axm(.clk(ctrl_clk),.cfg_resetn(ctrl_resetn),.s_resetn(target_resetn),
  .s_awaddr(m_awaddr[0+:12]),.s_awvalid(m_awvalid[0]),.s_awready(m_awready[0]),.s_wdata(m_wdata[0+:32]),.s_wstrb(m_wstrb[0+:4]),.s_wvalid(m_wvalid[0]),.s_wready(m_wready[0]),
  .s_bresp(m_bresp[0+:2]),.s_bvalid(m_bvalid[0]),.s_bready(m_bready[0]),.s_araddr(m_araddr[0+:12]),.s_arvalid(m_arvalid[0]),.s_arready(m_arready[0]),.s_rdata(m_rdata[0+:32]),.s_rresp(m_rresp[0+:2]),.s_rvalid(m_rvalid[0]),.s_rready(m_rready[0]),
  .m_window(),.m_awaddr(),.m_araddr(),.m_wdata(),.m_wstrb(),.m_awvalid(),.m_awready(1'b0),.m_wvalid(),.m_wready(1'b0),.m_bvalid(1'b0),.m_bresp(2'd0),.m_bready(),
  .m_arvalid(),.m_arready(1'b0),.m_rvalid(1'b0),.m_rdata(32'd0),.m_rresp(2'd0),.m_rready());
 wire [31:0] hwe_fatal;
 hrt_wire_event_csr hwe(.clk(ctrl_clk),.resetn(target_resetn),.hrt_data(64'd0),.hrt_keep(8'hff),.hrt_valid(1'b0),.hrt_offer(1'b0),.hrt_ready(1'b0),.hrt_last(1'b0),.hrt_user(1'b0),
  .accepted(64'd0),.submitted(64'd0),.serialized(64'd0),.enqueued(64'd0),.completed(64'd0),.hrt_idle(1'b1),.source_faults(32'd0),.permit(),.irq(event_irq_ctrl),.fatal(hwe_fatal),
  .s_awaddr(m_awaddr[12+:12]),.s_awvalid(m_awvalid[1]),.s_awready(m_awready[1]),.s_wdata(m_wdata[32+:32]),.s_wstrb(m_wstrb[4+:4]),.s_wvalid(m_wvalid[1]),.s_wready(m_wready[1]),
  .s_bresp(m_bresp[2+:2]),.s_bvalid(m_bvalid[1]),.s_bready(m_bready[1]),.s_araddr(m_araddr[12+:12]),.s_arvalid(m_arvalid[1]),.s_arready(m_arready[1]),.s_rdata(m_rdata[32+:32]),.s_rresp(m_rresp[2+:2]),.s_rvalid(m_rvalid[1]),.s_rready(m_rready[1]));
 integer job=0,trace,file,i;integer writes[0:1],reads[0:1],nonzero[0:1];
 reg [31:0] value;reg [1:0] response;reg [127:0] wide;
 initial for(integer k=0;k<2;k=k+1)begin writes[k]=0;reads[k]=0;nonzero[k]=0;end
 always @(posedge ps_clk)begin
  if(s_axi_awvalid&&s_axi_awready)$fdisplay(trace,"P %0d AW %010h 0 %h %04h",job,s_axi_awaddr,{s_axi_awlen,s_axi_awsize},s_axi_awid);
  if(s_axi_wvalid&&s_axi_wready)$fdisplay(trace,"P %0d W 0 %032h %04h 0",job,s_axi_wdata,s_axi_wstrb);
  if(s_axi_bvalid&&s_axi_bready)$fdisplay(trace,"P %0d B 0 0 %h %04h",job,s_axi_bresp,s_axi_bid);
  if(s_axi_arvalid&&s_axi_arready)$fdisplay(trace,"P %0d AR %010h 0 %h %04h",job,s_axi_araddr,{s_axi_arlen,s_axi_arsize},s_axi_arid);
  if(s_axi_rvalid&&s_axi_rready)$fdisplay(trace,"P %0d R 0 %032h %h %04h",job,s_axi_rdata,{s_axi_rlast,s_axi_rresp},s_axi_rid);
  if(dut.l_awvalid&&dut.l_awready)$fdisplay(trace,"L %0d AW %010h 0 0 0",job,dut.l_awaddr);
  if(dut.l_wvalid&&dut.l_wready)$fdisplay(trace,"L %0d W 0 %032h %h 0",job,dut.l_wdata,dut.l_wstrb);
  if(dut.l_bvalid&&dut.l_bready)$fdisplay(trace,"L %0d B 0 0 %h 0",job,dut.l_bresp);
  if(dut.l_arvalid&&dut.l_arready)$fdisplay(trace,"L %0d AR %010h 0 0 0",job,dut.l_araddr);
  if(dut.l_rvalid&&dut.l_rready)$fdisplay(trace,"L %0d R 0 %032h %h 0",job,dut.l_rdata,dut.l_rresp);
 end
 for(genvar k=0;k<2;k=k+1)begin:target_trace
  always @(posedge ctrl_clk)begin
   if(m_awvalid[k]&&m_awready[k])begin writes[k]=writes[k]+1;$fdisplay(trace,"T%0d %0d AW %010h 0 0 0",k,job,m_awaddr[k*12+:12]);end
   if(m_wvalid[k]&&m_wready[k])begin if(m_wstrb[k*4+:4]!=0)nonzero[k]=nonzero[k]+1;$fdisplay(trace,"T%0d %0d W 0 %032h %h 0",k,job,m_wdata[k*32+:32],m_wstrb[k*4+:4]);end
   if(m_bvalid[k]&&m_bready[k])$fdisplay(trace,"T%0d %0d B 0 0 %h 0",k,job,m_bresp[k*2+:2]);
   if(m_arvalid[k]&&m_arready[k])begin reads[k]=reads[k]+1;$fdisplay(trace,"T%0d %0d AR %010h 0 0 0",k,job,m_araddr[k*12+:12]);end
   if(m_rvalid[k]&&m_rready[k])$fdisplay(trace,"T%0d %0d R 0 %032h %h 0",k,job,m_rdata[k*32+:32],m_rresp[k*2+:2]);
  end
 end
 task read32(input [39:0] a,input [15:0] id,input [31:0] expected,input [1:0] resp=0);begin
  job=job+1;bus.read32(a,id,7,value,response);
  if(response!==resp || (resp==0 && value!==expected))$fatal(1,"case%0d job%0d read a%h data%h expected%h resp%0d expected%0d",ID,job,a,value,expected,response,resp);
 end endtask
 task write32(input [39:0] a,input [31:0] d,input [15:0] id,input [1:0] resp=0,input [3:0] strb=15);begin
  job=job+1;bus.write32(a,d,id,strb,job%3,9,response);
  if(response!==resp)$fatal(1,"case%0d job%0d write resp%0d expected%0d",ID,job,response,resp);
 end endtask
 initial begin
  trace=$fopen($sformatf("AXI128_%0d.tsv",ID),"w");repeat(5)@(negedge ps_clk);ps_resetn=1;ctrl_resetn=1;repeat(32)@(negedge ps_clk);
  case(ID)
   0:begin
    read32(TEST_BASE,16'hf100,32'h314d5841);read32(TEST_BASE+4,16'hf101,32'h10000);read32(TEST_BASE+8,16'hf102,0);read32(TEST_BASE+12,16'hf103,0);
    write32(TEST_BASE+'h1040,32'h89abcdef,16'hf110);write32(TEST_BASE+'h1044,32'h12345678,16'hf111);write32(TEST_BASE+'h1020,1,16'hf112);
    read32(TEST_BASE+'h1028,16'hf120,32'h89abcdef);read32(TEST_BASE+'h102c,16'hf121,32'h12345678);
    write32(TEST_BASE+'h40,101,16'hf130);write32(TEST_BASE+'h44,0,16'hf131);write32(TEST_BASE+'h20,1,16'hf132);
    write32(TEST_BASE+'h48,32'h76543210,16'hf133);write32(TEST_BASE+'h4c,32'hfedcba98,16'hf134);
    read32(TEST_BASE+'h14,16'hf140,12);read32(TEST_BASE+'h28,16'hf141,101);
    if(nonzero[0]!=5 || nonzero[1]!=3 || axm.masks!=12 || hwe.nonce!=64'h1234567889abcdef || hwe_fatal || bridge_faults)$fatal(1,"narrow DWORD touched adjacent registers");
   end
   1:begin
    job=job+1;bus.send_ar(TEST_BASE,16'hffff,1,4);bus.receive_read(16'hffff,2,11);
    if(bus.beats[0]!==128'h000000000000000000010000314d5841 || bus.beats[1]!==0 || bus.responses[0]!=0 || bus.responses[1]!=0)$fatal(1,"wide burst assembly incorrect");
    job=job+1;bus.send_ar(TEST_BASE,16'haaaa,3,2);bus.receive_read(16'haaaa,4,6);
    if(bus.beats[0][0+:32]!==32'h314d5841 || bus.beats[1][32+:32]!==32'h10000 || bus.beats[2][64+:32]!==0 || bus.beats[3][96+:32]!==0)$fatal(1,"narrow burst lane/length incorrect");
    for(i=0;i<4;i=i+1)if(bus.responses[i]!=0)$fatal(1,"narrow burst error");
    job=job+1;bus.write128(TEST_BASE+'h1040,128'h00000000000000001234567889abcdef,16'hcafe,16'h00ff,response);
    if(response!=0)$fatal(1,"wide write error");
    write32(TEST_BASE+'h1020,1,16'hcaff);read32(TEST_BASE+'h1028,16'hca00,32'h89abcdef);read32(TEST_BASE+'h102c,16'hca01,32'h12345678);
    if(nonzero[0]!=0 || nonzero[1]!=3 || hwe_fatal || bridge_faults)$fatal(1,"wide masked write affected other words");
   end
   2:begin
    read32(TEST_BASE^40'h0100000000,16'hb001,0,3);read32(TEST_BASE+'h2000,16'hb002,0,3);
    write32(TEST_BASE-4,32'hffffffff,16'hb003,3);
    job=job+1;bus.send_ar(TEST_BASE+40'h0100000000,16'hb004,0,4);bus.receive_read(16'hb004,1,5);
    if(bus.responses[0]!=3 || reads[0]+reads[1]+writes[0]+writes[1]!=0)$fatal(1,"out-of-range address aliased into CSR");
    read32(TEST_BASE,16'hb005,32'h314d5841);if(reads[0]!=1 || bridge_faults)$fatal(1,"decode error poisoned healthy route");
   end
   3:begin
    write32(TEST_BASE+'h1040,32'hffffffff,16'h8001,2,5);read32(TEST_BASE,16'h8002,32'h314d5841);
    repeat(10)@(negedge ps_clk);if(hwe_fatal!=2 || hwe.masks!=0 || bridge_faults || !irq_ps)$fatal(1,"partial strobe/fault routing incorrect");
   end
   4:begin
    @(negedge ctrl_clk);ctrl_on=0;job=job+1;bus.send_ar(TEST_BASE,16'h9111,0,2);repeat(8)@(negedge ps_clk);
    ctrl_resetn=0;#30;ctrl_resetn=1;bus.receive_read(16'h9111,1,9);
    if(bus.responses[0]!=2 || bridge_faults!=1)$fatal(1,"warm control reset lost in converter");
    ctrl_on=1;repeat(16)@(negedge ps_clk);read32(TEST_BASE,16'h9222,0,2);
    if(reads[0]+reads[1]+writes[0]+writes[1]!=0)$fatal(1,"warm request adopted target");
   end
   5:begin
    @(negedge ctrl_clk);ctrl_on=0;job=job+1;bus.send_ar(TEST_BASE,16'h9333,0,2);repeat(8)@(negedge ps_clk);ps_on=0;ps_resetn=0;
    #20;ps_resetn=1;ctrl_on=1;repeat(16)@(negedge ctrl_clk);ps_on=1;repeat(24)@(negedge ps_clk);
    if(s_axi_rvalid || s_axi_bvalid || bridge_faults!=1)$fatal(1,"old converter response adopted after stopped PS reset");
    read32(TEST_BASE,16'h9444,0,2);if(reads[0]+reads[1]+writes[0]+writes[1]!=0)$fatal(1,"reset converter request replayed");
   end
  endcase
  repeat(12)@(negedge ps_clk);
  file=$fopen($sformatf("AXI128_%0d.json",ID),"w");
  $fdisplay(file,"{\"case\":%0d,\"jobs\":%0d,\"bridge_faults\":%0d,\"hwe_fatal\":%0d,\"irq_ps\":%0d,\"writes\":[%0d,%0d],\"reads\":[%0d,%0d],\"nonzero_writes\":[%0d,%0d]}",ID,job,bridge_faults,hwe_fatal,irq_ps,writes[0],writes[1],reads[0],reads[1],nonzero[0],nonzero[1]);$fclose(file);$fclose(trace);
  $display("PASS ps_axi128_%0d",ID);done=1;
 end
endmodule
module ps_axi128_tb;
 wire [5:0] done;
 for(genvar i=0;i<6;i=i+1)ps_axi128_unit #(.ID(i)) unit0(done[i]);
 initial begin wait(&done);$display("RESULT PASS ps_axi128_tb");$finish;end
 initial begin #1000000;$fatal(1,"AXI128 model watchdog");end
 integer stop_file;
 initial forever begin #1000;stop_file=$fopen("BRIDGE_EXIT","r");if(stop_file)begin $fclose(stop_file);$display("STOP_REQUEST AXI128");$finish;end end
endmodule
