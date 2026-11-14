`timescale 1ns/1ps
module ps_control_unit #(parameter ID=0)(output reg done=0);
 reg ps_clk=0,ctrl_clk=0,rf_clk=0,ps_on=1,ctrl_on=1,ps_resetn=0,ctrl_resetn=0;
 always #5 if(ps_on)ps_clk=~ps_clk;
 always #3.2 if(ctrl_on)ctrl_clk=~ctrl_clk;
 always #7 rf_clk=~rf_clk;
 wire [15:0] s_awaddr,s_araddr;wire [31:0] s_wdata,s_rdata;wire [3:0] s_wstrb;
 wire s_awvalid,s_awready,s_wvalid,s_wready,s_bvalid,s_bready,s_arvalid,s_arready,s_rvalid,s_rready;
 wire [1:0] s_bresp,s_rresp;
 wire target_resetn;wire [23:0] m_awaddr,m_araddr;wire [63:0] m_wdata,m_rdata;wire [7:0] m_wstrb;
 wire [1:0] m_awvalid,m_awready,m_wvalid,m_wready,m_bvalid,m_bready,m_arvalid,m_arready,m_rvalid,m_rready;
 wire [3:0] m_bresp,m_rresp;wire irq_ps;wire [31:0] bridge_faults;
 reg event_irq_ctrl=0,stall_w=0,hold_b=0,hold_r=0;
 wire [63:0] actual_accepted;wire [31:0] actual_isq_faults;
 ps_control_fabric #(.MAX_PS_CYCLES(128)) dut(.*);
 ps_control_bfm bus(.*);
 integer aws[0:1],ws[0:1],ars[0:1],bs[0:1],rs[0:1],effects[0:1];
 integer source_b=0,source_r=0,i,j,n,file;reg [31:0] value;reg [1:0] response;
 reg b_wait=0,r_wait=0;reg [1:0] held_b=0,held_rresp=0;reg [31:0] held_rdata=0;
 initial for(integer x=0;x<2;x=x+1)begin aws[x]=0;ws[x]=0;ars[x]=0;bs[x]=0;rs[x]=0;effects[x]=0;end
 always @(posedge ps_clk)begin
  if(!dut.ps_bus_resetn)begin b_wait<=0;r_wait<=0;end
  else begin
   if(b_wait && (!s_bvalid || s_bresp!==held_b))$fatal(1,"unit%0d PS B unstable",ID);
   if(r_wait && (!s_rvalid || s_rresp!==held_rresp || s_rdata!==held_rdata))$fatal(1,"unit%0d PS R unstable",ID);
   b_wait<=s_bvalid&&!s_bready;r_wait<=s_rvalid&&!s_rready;held_b<=s_bresp;held_rresp<=s_rresp;held_rdata<=s_rdata;
  end
  if(s_bvalid&&s_bready)source_b=source_b+1;
  if(s_rvalid&&s_rready)source_r=source_r+1;
 end
 generate for(genvar k=0;k<2;k=k+1)begin:monitor
  reg aw_wait=0,w_wait=0,ar_wait=0;
  reg [11:0] saved_aw=0,saved_ar=0;reg [35:0] saved_w=0;
  always @(posedge ctrl_clk)begin
   if(target_resetn)begin
    if(aw_wait && (!m_awvalid[k] || m_awaddr[k*12+:12]!==saved_aw))$fatal(1,"unit%0d AW withdrawn",ID);
    if(w_wait && (!m_wvalid[k] || {m_wdata[k*32+:32],m_wstrb[k*4+:4]}!==saved_w))$fatal(1,"unit%0d W withdrawn",ID);
    if(ar_wait && (!m_arvalid[k] || m_araddr[k*12+:12]!==saved_ar))$fatal(1,"unit%0d AR withdrawn",ID);
    aw_wait<=m_awvalid[k]&&!m_awready[k];w_wait<=m_wvalid[k]&&!m_wready[k];ar_wait<=m_arvalid[k]&&!m_arready[k];
    saved_aw<=m_awaddr[k*12+:12];saved_w<={m_wdata[k*32+:32],m_wstrb[k*4+:4]};saved_ar<=m_araddr[k*12+:12];
   end else begin aw_wait<=0;w_wait<=0;ar_wait<=0;end
   if(m_awvalid[k]&&m_awready[k])aws[k]=aws[k]+1;
   if(m_wvalid[k]&&m_wready[k])ws[k]=ws[k]+1;
   if(m_arvalid[k]&&m_arready[k])ars[k]=ars[k]+1;
   if(m_bvalid[k]&&m_bready[k])bs[k]=bs[k]+1;
   if(m_rvalid[k]&&m_rready[k])rs[k]=rs[k]+1;
  end
 end endgenerate

 generate if(ID==0 || ID==2 || ID==11)begin:actual
  wire [31:0] m_window,t_wdata,t_rdata;wire [11:0] t_awaddr,t_araddr;wire [3:0] t_wstrb;
  wire t_awvalid,t_awready,t_wvalid,t_wready,t_bvalid,t_bready,t_arvalid,t_arready,t_rvalid,t_rready;
  wire [1:0] t_bresp,t_rresp;wire [31:0] hwe_fatal;
  assign actual_accepted=axm.accepted;assign actual_isq_faults=isq.registers.faults;
  axi_transaction_mailbox axm(.clk(ctrl_clk),.cfg_resetn(ctrl_resetn),.s_resetn(target_resetn),
   .s_awaddr(m_awaddr[0+:12]),.s_awvalid(m_awvalid[0]),.s_awready(m_awready[0]),.s_wdata(m_wdata[0+:32]),.s_wstrb(m_wstrb[0+:4]),.s_wvalid(m_wvalid[0]),.s_wready(m_wready[0]),
   .s_bresp(m_bresp[0+:2]),.s_bvalid(m_bvalid[0]),.s_bready(m_bready[0]),.s_araddr(m_araddr[0+:12]),.s_arvalid(m_arvalid[0]),.s_arready(m_arready[0]),.s_rdata(m_rdata[0+:32]),.s_rresp(m_rresp[0+:2]),.s_rvalid(m_rvalid[0]),.s_rready(m_rready[0]),
   .m_window(m_window),.m_awaddr(t_awaddr),.m_araddr(t_araddr),.m_wdata(t_wdata),.m_wstrb(t_wstrb),.m_awvalid(t_awvalid),.m_awready(t_awready),.m_wvalid(t_wvalid),.m_wready(t_wready),
   .m_bvalid(t_bvalid),.m_bresp(t_bresp),.m_bready(t_bready),.m_arvalid(t_arvalid),.m_arready(t_arready),.m_rvalid(t_rvalid),.m_rdata(t_rdata),.m_rresp(t_rresp),.m_rready(t_rready));
  // Window 3 is the actual ISQ1 register candidate, never stream-manager.
  isac_register_candidate isq(.rf_clk(rf_clk),.rf_resetn(1'b0),.axi_clk(ctrl_clk),.axi_resetn(target_resetn),
   .commit_event(1'b0),.release_event(1'b0),.start_event(1'b0),.complete_event(1'b0),.p3_status_rf(32'd0),
   .s_awaddr(t_awaddr),.s_awvalid(t_awvalid&&m_window==3),.s_awready(t_awready),.s_wdata(t_wdata),.s_wstrb(t_wstrb),.s_wvalid(t_wvalid&&m_window==3),.s_wready(t_wready),
   .s_bresp(t_bresp),.s_bvalid(t_bvalid),.s_bready(t_bready&&m_window==3),.s_araddr(t_araddr),.s_arvalid(t_arvalid&&m_window==3),.s_arready(t_arready),.s_rdata(t_rdata),.s_rresp(t_rresp),.s_rvalid(t_rvalid),.s_rready(t_rready&&m_window==3));
  hrt_wire_event_csr hwe(.clk(ctrl_clk),.resetn(target_resetn),.hrt_data(64'd0),.hrt_keep(8'hff),.hrt_valid(1'b0),.hrt_offer(1'b0),.hrt_ready(1'b0),.hrt_last(1'b0),.hrt_user(1'b0),
   .accepted(64'd0),.submitted(64'd0),.serialized(64'd0),.enqueued(64'd0),.completed(64'd0),.hrt_idle(1'b1),.source_faults(32'd0),.permit(),.irq(),.fatal(hwe_fatal),
   .s_awaddr(m_awaddr[12+:12]),.s_awvalid(m_awvalid[1]),.s_awready(m_awready[1]),.s_wdata(m_wdata[32+:32]),.s_wstrb(m_wstrb[4+:4]),.s_wvalid(m_wvalid[1]),.s_wready(m_wready[1]),
   .s_bresp(m_bresp[2+:2]),.s_bvalid(m_bvalid[1]),.s_bready(m_bready[1]),.s_araddr(m_araddr[12+:12]),.s_arvalid(m_arvalid[1]),.s_arready(m_arready[1]),.s_rdata(m_rdata[32+:32]),.s_rresp(m_rresp[2+:2]),.s_rvalid(m_rvalid[1]),.s_rready(m_rready[1]));
 end else begin:constructed
  assign actual_accepted=0;assign actual_isq_faults=0;
  for(genvar k=0;k<2;k=k+1)begin:target
   reg aw=0,w=0,bv=0,rv=0,committed=0;reg [31:0] rd=0;
   assign m_awready[k]=target_resetn&&!aw&&!bv;assign m_wready[k]=target_resetn&&!w&&!bv&&!stall_w;
   assign m_bvalid[k]=bv&&!hold_b;assign m_bresp[k*2+:2]=ID==12?2:0;
   assign m_arready[k]=target_resetn&&!rv;assign m_rvalid[k]=rv&&!hold_r;
   assign m_rdata[k*32+:32]=rd;assign m_rresp[k*2+:2]=0;
   always @(posedge ctrl_clk)begin
    if(!target_resetn)begin aw<=0;w<=0;bv<=0;rv<=0;committed<=0;end
    else begin
     if(m_awvalid[k]&&m_awready[k])aw<=1;if(m_wvalid[k]&&m_wready[k])w<=1;
     if(aw&&w&&!committed)begin effects[k]=effects[k]+1;committed<=1;bv<=1;end
     if(m_bvalid[k]&&m_bready[k])begin bv<=0;aw<=0;w<=0;committed<=0;end
     if(m_arvalid[k]&&m_arready[k])begin rv<=1;rd<=32'hca000000+(k<<16)+m_araddr[k*12+:12];end
     if(m_rvalid[k]&&m_rready[k])rv<=0;
    end
   end
  end
 end endgenerate

 task write(input [15:0] a,input [31:0] d,input [1:0] expected=0,input [3:0] strobe=15,input integer mode=0,stalls=0);begin
  bus.write_reg(a,d,strobe,mode,stalls,response);if(response!==expected)$fatal(1,"unit%0d write%h response%0d expected%0d",ID,a,response,expected);
 end endtask
 task read(input [15:0] a,input [1:0] expected=0,input integer stalls=0);begin
  bus.read_reg(a,stalls,value,response);if(response!==expected)$fatal(1,"unit%0d read%h response%0d expected%0d",ID,a,response,expected);
 end endtask
 task offer_read(input [15:0] a);reg accepted;begin
  @(negedge ps_clk);bus.s_araddr=a;bus.s_arvalid=1;accepted=0;
  while(!accepted)begin @(posedge ps_clk);accepted=s_arready;end
  @(negedge ps_clk);bus.s_arvalid=0;
 end endtask
 task take_read(input [1:0] expected);begin
  n=0;while(!s_rvalid)begin @(negedge ps_clk);n=n+1;if(n>160)$fatal(1,"bounded read did not complete");end
  if(s_rresp!==expected)$fatal(1,"unit%0d held read response",ID);
  @(negedge ps_clk);bus.s_rready=1;@(negedge ps_clk);bus.s_rready=0;
 end endtask
 initial begin
  if(ID==16 || ID==17)ctrl_on=0;
  repeat(5)@(negedge ps_clk);ps_resetn=1;ctrl_resetn=1;repeat(8)@(negedge ps_clk);
  case(ID)
   0:begin
    read('h0000,0,17);if(value!==32'h314d5841)$fatal(1,"AXM ID alias");
    read('h1000,0,13);if(value!==32'h31455748)$fatal(1,"HWE ID alias");
    write('h0040,101,0,15,1,15);write('h0044,0,0,15,2,9);write('h0020,1);
    write('h0040,101);write('h0044,0);write('h0048,1);write('h004c,0);write('h0050,1);write('h0054,3);
    write('h0058,0);write('h005c,0);write('h0060,0);write('h0064,128);write('h0020,2);
    n=0;read('h0008);while(!value[2])begin read('h0008);n=n+1;if(n>8)$fatal(1,"actual ISQ bank absent");end
    write('h0020,3);read('h0140);if(value!==32'h49535152)$fatal(1,"window3 is not ISQ1");
    read('h013c);if(value!==0)$fatal(1,"actual ISQ response not OKAY");
    write('h0048,1);write('h004c,0);write('h0020,4);
    write('h1040,777);write('h1044,0);write('h1020,1);read('h1028);if(value!==777)$fatal(1,"HWE bind misroute");
    if(bridge_faults || actual_accepted!=1 || actual_isq_faults!=0)$fatal(1,"healthy actual target fault");
   end
   1:begin
    read('hf000,3);write('h2000,88,3);read('h1001,2);write('h0003,88,2);
    if(aws[0]+aws[1]+ws[0]+ws[1]+ars[0]+ars[1]!=0)$fatal(1,"bad address touched slave");
    bus.address('h1004);fork
     begin bus.s_araddr=8;bus.s_arvalid=1;repeat(8)begin @(negedge ps_clk);if(s_arready)$fatal(1,"read overtook partial write");end bus.s_arvalid=0;end
     bus.data(123,15,3);
    join
    bus.take_b(15,response);if(response!=0)$fatal(1,"split write failed");
    read('h0008);if(value!==32'hca000008 || effects[1]!=1 || effects[0]!=0 || bridge_faults)$fatal(1,"route/actor confusion");
   end
   2:begin
    write('h1040,99,0,0);read('h1014);if(value!=0)$fatal(1,"zero strobe modified HWE");
    write('h1040,99,2,3);read('h100c);if(value!=2)$fatal(1,"partial strobe not forwarded");
    read('h000c);if(value!=0 || bridge_faults)$fatal(1,"HWE error leaked to AXM");
   end
   3:begin
    for(i=0;i<20;i=i+1)begin write(i[0]?16'h1004:16'h0008,i,0,15,i%3,7);read(i[0]?16'h100c:16'h0010,0,8);end
    if(effects[0]!=10 || effects[1]!=10 || bridge_faults)$fatal(1,"repeated CDC transfer");
   end
   4:begin
    bus.address('h0004);@(negedge ps_clk);ps_resetn=0;repeat(3)@(negedge ps_clk);ps_resetn=1;
    repeat(12)@(negedge ps_clk);write('h1004,44,2);read(0,2);
    if(bridge_faults!=1 || !irq_ps || effects[0]+effects[1]!=0)$fatal(1,"partial reset adopted write");
   end
   5:begin
    hold_r=1;offer_read(0);wait(ars[0]==1);@(negedge ctrl_clk);ctrl_on=0;
    ctrl_resetn=0;#30;ctrl_resetn=1;take_read(2);
    if(bridge_faults!=1 || !irq_ps)$fatal(1,"stopped ctrl reset lost");
    ctrl_on=1;repeat(20)@(negedge ps_clk);read(0,2);if(ars[0]!=1)$fatal(1,"reset read replay");
   end
   6:begin
    stall_w=1;fork bus.address(4);bus.data(77);join
    wait(aws[0]==1);@(negedge ps_clk);ps_on=0;ps_resetn=0;#40;ps_resetn=1;#30;ps_on=1;
    repeat(20)@(negedge ps_clk);write(4,88,2);
    if(bridge_faults!=1 || effects[0]!=0 || !irq_ps)$fatal(1,"stopped PS reset lost");
   end
   7:begin
    stall_w=1;fork bus.address(4);bus.data(77);join
    wait(aws[0]==1 && m_wvalid[0]);@(negedge ctrl_clk);ctrl_on=0;
    wait(s_bvalid);@(negedge ps_clk);
    if(s_bresp!=2 || bridge_faults!=2 || !m_wvalid[0])$fatal(1,"timeout state B%0d faults%0d W%0d",s_bresp,bridge_faults,m_wvalid[0]);
    ctrl_on=1;repeat(8)@(negedge ctrl_clk);if(!m_wvalid[0])$fatal(1,"timeout canceled active VALID");
    stall_w=0;repeat(40)@(negedge ps_clk);bus.take_b(4,response);
    if(response!=2 || effects[0]!=1 || bs[0]!=1)$fatal(1,"late target completion changed timeout");
    write(4,77,2);read(0,2);if(aws[0]!=1 || effects[0]!=1)$fatal(1,"timeout retried target");
   end
   8:begin
    offer_read(4);wait(s_rvalid);@(negedge ps_clk);value=s_rdata;
    if(s_rresp!=0 || value!==32'hca000004)$fatal(1,"initial held R incorrect: %h resp%0d",value,s_rresp);
    ctrl_resetn=0;#30;ctrl_resetn=1;
    repeat(16)begin @(negedge ps_clk);if(!s_rvalid || s_rresp!=0 || s_rdata!==value)$fatal(1,"held R changed on ctrl reset: %h expected%h resp%0d valid%0d",s_rdata,value,s_rresp,s_rvalid);end
    take_read(0);read(0,2);if(ars[0]!=1 || bridge_faults!=1)$fatal(1,"reset after R replay");
   end
   9:begin
    event_irq_ctrl=1;repeat(8)@(negedge ps_clk);if(!irq_ps || bridge_faults)$fatal(1,"idle IRQ missing");
    event_irq_ctrl=0;repeat(8)@(negedge ps_clk);if(irq_ps || ars[0]+ars[1]+aws[0]+aws[1]!=0)$fatal(1,"IRQ required MMIO");
   end
   10:begin
    @(negedge ctrl_clk);ctrl_on=0;offer_read('h1000);take_read(2);
    if(bridge_faults!=2)$fatal(1,"stopped clock not bounded");
    ctrl_on=1;repeat(40)@(negedge ps_clk);read(0,2);
    if(ars[0]+ars[1]!=0)$fatal(1,"timed out queued read executed later");
   end
   11:begin
    read('h1100,2,14);read('h0000);if(value!==32'h314d5841 || bridge_faults)$fatal(1,"target SLVERR became bridge fatal");
   end
   12:begin
    write('h1004,77,2,15,2,18);read('h0000);if(value!==32'hca000000 || effects[1]!=1 || bridge_faults)$fatal(1,"B SLVERR routing lost");
   end
   13:begin
    hold_b=1;fork bus.address(4);bus.data(77);join
    wait(effects[0]==1);ctrl_resetn=0;#30;ctrl_resetn=1;bus.take_b(8,response);
    if(response!=2 || effects[0]!=1 || bridge_faults!=1)$fatal(1,"completed effect reset semantics");
    write(4,77,2);if(aws[0]!=1 || effects[0]!=1)$fatal(1,"completed uncertain write retried");
   end
   14:begin
    offer_read(4);wait(s_rvalid);@(negedge ps_clk);ps_on=0;ps_resetn=0;
    #20;if(s_rvalid || s_bvalid || s_awready || s_arready)$fatal(1,"stopped PS reset exposed old response");
    ps_resetn=1;#30;ps_on=1;repeat(12)@(negedge ps_clk);
    if(s_rvalid || source_r || bridge_faults!=1)$fatal(1,"old R adopted after stopped PS reset");
    read(0,2);if(ars[0]!=1)$fatal(1,"old read replayed");
   end
   15:begin
    hold_r=1;offer_read('h1004);wait(ars[1]==1);take_read(2);
    if(bridge_faults!=2 || rs[1]!=0)$fatal(1,"held target R timeout semantics");
    hold_r=0;repeat(40)@(negedge ps_clk);read('h1004,2);
    if(ars[1]!=1 || rs[1]!=1 || source_r!=2)$fatal(1,"late R was replayed/adopted");
   end
   16,17:begin
    // Control has never clocked. Leave a request in the full-handshake CDC,
    // then pulse reset with PS stopped and restart only control first.
    offer_read(4);repeat(10)@(negedge ps_clk);ps_on=0;
    if(ID==16)ps_resetn=0;else ctrl_resetn=0;
    #30;ps_resetn=1;ctrl_resetn=1;ctrl_on=1;
    repeat(12)@(negedge ctrl_clk);
    if(ars[0]+ars[1]+aws[0]+aws[1]!=0 || bridge_faults!=1)$fatal(1,"queued reset request adopted with PS still stopped");
    ps_on=1;repeat(10)@(negedge ps_clk);
    if(ID==17)take_read(2);else if(s_rvalid)$fatal(1,"reset PS returned old R");
    read(0,2);if(ars[0]+ars[1]!=0)$fatal(1,"reset queued read replayed");
   end
  endcase
  repeat(10)@(negedge ps_clk);
  file=$fopen($sformatf("PS_CONTROL_%0d.json",ID),"w");
  $fdisplay(file,"{\"case\":%0d,\"faults\":%0d,\"source_b\":%0d,\"source_r\":%0d,\"lane0\":{\"aw\":%0d,\"w\":%0d,\"ar\":%0d,\"b\":%0d,\"r\":%0d,\"effects\":%0d},\"lane1\":{\"aw\":%0d,\"w\":%0d,\"ar\":%0d,\"b\":%0d,\"r\":%0d,\"effects\":%0d}}",ID,bridge_faults,source_b,source_r,aws[0],ws[0],ars[0],bs[0],rs[0],effects[0],aws[1],ws[1],ars[1],bs[1],rs[1],effects[1]);$fclose(file);
  $display("PASS ps_control_%0d",ID);done=1;
 end
endmodule

module ps_control_fabric_tb;
 wire [17:0] done;
 generate for(genvar i=0;i<18;i=i+1)begin:units ps_control_unit #(.ID(i)) unit0(done[i]);end endgenerate
 initial begin wait(&done);$display("RESULT PASS ps_control_fabric_tb");$finish;end
 initial begin #200000;$fatal(1,"PS control simulation watchdog");end
 integer stop_file;
 initial forever begin #1000;stop_file=$fopen("BRIDGE_EXIT","r");if(stop_file)begin $fclose(stop_file);$display("STOP_REQUEST PS control");$finish;end end
endmodule
