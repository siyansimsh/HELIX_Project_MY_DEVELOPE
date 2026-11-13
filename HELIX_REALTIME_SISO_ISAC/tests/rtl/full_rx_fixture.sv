`timescale 1ns/1fs
module full_rx_fixture #(parameter ID=0);
 localparam [63:0] NONCE=64'h123456789abcdef0;
 localparam [31:0] CFG_CP=176|(144<<9)|(14<<18),CFG_BINS=153|(1894<<12);
 reg rf_clk=0,udp_clk=0,ctrl_clk=0;
 always #2.034505208 rf_clk=~rf_clk;always #3.2 udp_clk=~udp_clk;always #5.3 ctrl_clk=~ctrl_clk;
 reg rf_resetn=0,axis_resetn=0,udp_resetn=0,axi_resetn=0,fft_axi_resetn=0,bind_valid=1,global_start=1,profile_ok=0;
 reg [63:0] bind_nonce=NONCE;reg [31:0] din_re=0,din_im=0;reg din_valid=0,din_last=0;
 wire in_re_ready,in_im_ready;
 wire [11:0] f_awaddr,f_araddr;wire [31:0] f_wdata,f_rdata;wire [3:0] f_wstrb;
 wire f_awvalid,f_awready,f_wvalid,f_wready,f_bvalid,f_bready,f_arvalid,f_arready,f_rvalid,f_rready;wire [1:0] f_bresp,f_rresp;
 wire [11:0] s_awaddr,s_araddr;wire [31:0] s_wdata,s_rdata;wire [3:0] s_wstrb;
 wire s_awvalid,s_awready,s_wvalid,s_wready,s_bvalid,s_bready,s_arvalid,s_arready,s_rvalid,s_rready;wire [1:0] s_bresp,s_rresp;
 isq_register_bfm cfg(.axi_clk(rf_clk),.s_awaddr(f_awaddr),.s_awvalid(f_awvalid),.s_awready(f_awready),.s_wdata(f_wdata),.s_wstrb(f_wstrb),
  .s_wvalid(f_wvalid),.s_wready(f_wready),.s_bresp(f_bresp),.s_bvalid(f_bvalid),.s_bready(f_bready),.s_araddr(f_araddr),.s_arvalid(f_arvalid),
  .s_arready(f_arready),.s_rdata(f_rdata),.s_rresp(f_rresp),.s_rvalid(f_rvalid),.s_rready(f_rready));
 isq_register_bfm bus(.axi_clk(ctrl_clk),.*);
 wire [63:0] m_data,tap_starts,tap_complete,egress_completed;wire [7:0] m_keep;wire m_valid,m_last,m_user;
 wire capture_running,capture_in_grid,tap_active;wire [31:0] tap_faults,session_faults,egress_faults;
 integer phase=0,cycles=0,udp_cycles=0,ref_phase=0,ref_count=0,input_count=0,selected_words=0,wire_packets=0,wire_stalls=0;
 reg m_ready=0,hold_final=0;integer final_target=0;
 wire final_blocked=hold_final && m_valid && m_last && wire_packets+1==final_target;
 rx72_full_path_candidate dut(.configuration_faults(32'd0),.f_awaddr(f_awaddr[3:0]),.f_araddr(f_araddr[3:0]),.*);
 integer ref_file,input_file,eth_file,rxm_file;reg failed=0;
 reg held=0;reg [73:0] held_word;
 initial begin
  ref_file=$fopen($sformatf("FULL_REF_%0d.hex",ID),"w");input_file=$fopen($sformatf("FULL_INPUT_%0d.hex",ID),"w");
  eth_file=$fopen($sformatf("FULL_ETH_%0d.hex",ID),"w");rxm_file=$fopen($sformatf("FULL_RXM_%0d.hex",ID),"w");
 end
 task check(input ok,input string reason);begin if(ok!==1'b1)begin failed=1;$fatal(1,"full RX ID=%0d phase=%0d: %s",ID,phase,reason);end end endtask
 always @(negedge udp_clk)m_ready=udp_cycles%23>4 && !final_blocked;
 always @(posedge rf_clk)begin
  cycles=cycles+1;
  if(rf_resetn && din_valid)begin
   check(in_re_ready && in_im_ready,"reference input ready");input_count=input_count+1;
   $fdisplay(input_file,"%0d %0d %08h %08h %1h",phase,cycles,din_re,din_im,din_last);
  end
  if(rf_resetn && dut.event_fire)begin
   check(dut.count_sc==ref_phase%870+1 && dut.count_symbol==(ref_phase/870)%14+1,"source coordinates");
   $fdisplay(ref_file,"%0d %0d %0d %0d %016h %1h %1h %1h",phase,cycles,dut.count_sc,dut.count_symbol,dut.event_data,dut.event_last,dut.event_sof,dut.receiver.session.selected_fire);
   ref_phase=ref_phase+1;ref_count=ref_count+1;
  end
  if(dut.receiver.session.selected_fire)selected_words=selected_words+1;
 end
 always @(posedge udp_clk)begin
  udp_cycles=udp_cycles+1;
  if(held && udp_resetn)check(m_valid && {m_user,m_last,m_keep,m_data}===held_word,"unstable Ethernet output under backpressure");
  held=udp_resetn && m_valid && !m_ready;held_word={m_user,m_last,m_keep,m_data};if(held)wire_stalls=wire_stalls+1;
  if(dut.rx_valid && dut.rx_ready)$fdisplay(rxm_file,"%0d %016h %1h",phase,dut.rx_data,dut.rx_last);
  if(m_valid && m_ready)begin
   check(!m_user,"bad Ethernet frame flag");$fdisplay(eth_file,"%0d %016h %02h %1h %1h",phase,m_data,m_keep,m_last,m_user);
   if(m_last)wire_packets=wire_packets+1;
  end
 end
 task boot;
  reg [31:0] value;reg [1:0] resp;
  begin
   repeat(16)@(negedge rf_clk);bind_valid=0;axis_resetn=1;udp_resetn=1;axi_resetn=1;fft_axi_resetn=1;
   repeat(16)@(negedge rf_clk);
   cfg.write_reg(0,CFG_CP,15,1,2,resp);check(resp==0,"FFT config0 B");
   cfg.write_reg(4,CFG_BINS,15,2,2,resp);check(resp==0,"FFT config1 B");
   cfg.read_reg(0,3,value,resp);check(resp==0 && value==CFG_CP,"FFT config0 readback");
   cfg.read_reg(4,3,value,resp);check(resp==0 && value==CFG_BINS,"FFT config1 readback");
   profile_ok=1;rf_resetn=1;repeat(16)@(negedge rf_clk);
  end
 endtask
 task automatic write(input [11:0] address,input [31:0] value);
  reg [1:0] response;begin bus.write_reg(address,value,15,cycles%3,2,response);check(response==0,"control write response");end
 endtask
 task automatic read(input [11:0] address,output [31:0] value);
  reg [1:0] response;begin bus.read_reg(address,2,value,response);check(response==0,"control read response");end
 endtask
 task automatic cookie(input [63:0] value);begin write('h10,value[31:0]);write('h14,value[63:32]);end endtask
 task automatic issue(input [31:0] op,input [63:0] command_cookie,ticket=0);
  reg [31:0] state;integer n;
  begin n=0;read(8,state);while(!(state&1))begin read(8,state);n=n+1;check(n<10000 && !(state&4),"command ready deadline/fault");end
   cookie(command_cookie);write('h18,NONCE[31:0]);write('h1c,NONCE[63:32]);write('h20,ticket[31:0]);write('h24,ticket[63:32]);write('h28,op);
  end
 endtask
 task automatic bank(input string name,input [63:0] expected_cookie,input healthy=1);
  reg [31:0] state,value;reg [1023:0] raw;integer n,file,j;
  begin n=0;read(8,state);while(!(state&2))begin read(8,state);n=n+1;check(n<200000 && !(state&4),"bank deadline/control fault");end
   raw=0;file=$fopen(name,"w");for(j=0;j<32;j=j+1)begin read('h100+4*j,value);raw[j*32+:32]=value;$fdisplay(file,"%08h",value);end $fclose(file);
   check(raw[8*32+:64]==expected_cookie && raw[4*32+:64]==NONCE,"bank identity");
   if(healthy)check(!raw[3*32+6] && raw[24*32+:160]==0,"healthy bank contains fault");
  end
 endtask
 task automatic release_bank(input [63:0] value);begin cookie(value);write('h28,5);end endtask
 function automatic [31:0] sample_re(input integer index,p,input first);
  reg [15:0] a,b;begin a=(index*13+p*5000)&16'hfffe;b=(index*7+p*7777+100)&16'hfffe;sample_re={b[15:1],first,a[15:1],first};end
 endfunction
 function automatic [31:0] sample_im(input integer index,p);
  reg [15:0] a,b;begin a=index*19+p*10000+9;b=index*23+p*1234+88;sample_im={b,a};end
 endfunction
 task automatic input_slots(input integer p,slots);
  integer sent,k;
  begin sent=0;k=0;
   while(sent<slots*15360)begin
    @(negedge rf_clk);din_valid=0;din_last=0;din_re[0]=0;din_re[16]=0;
    if((k+p)%8==0)begin din_valid=1;din_re=sample_re(sent,p,sent%15360==0);din_im=sample_im(sent,p);din_last=sent%15360==15359;sent=sent+1;end
    k=k+1;
   end
   @(negedge rf_clk);din_valid=0;din_last=0;din_re[0]=0;din_re[16]=0;
  end
 endtask
 task finish;
  begin $fclose(ref_file);$fclose(input_file);$fclose(eth_file);$fclose(rxm_file);end
 endtask
endmodule
