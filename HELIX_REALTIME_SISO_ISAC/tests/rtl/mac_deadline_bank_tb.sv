`timescale 1ns/1fs
// Control-plane fault propagation only. XGMII is deliberately held idle;
// no original MAC, FFT, RF input or received payload is modeled here.
module mac_deadline_bank_fixture #(parameter ID=0)(output reg done,failed);
 initial begin done=0;failed=0;end
 localparam [63:0] NONCE=64'h123456789abcdef0;
 reg rf_clk=0,udp_clk=0,ctrl_clk=0;
 always #2.034505208 rf_clk=~rf_clk;always #3.2 udp_clk=~udp_clk;always #5.3 ctrl_clk=~ctrl_clk;
 reg rf_resetn=0,axis_resetn=0,udp_resetn=0,axi_resetn=0,bind_valid=1;
 wire [63:0] bind_nonce=NONCE,event_data=0;wire [7:0] event_keep=255;
 wire event_fire=0,event_sof=0,event_last=0;wire [31:0] source_faults=0;
 wire [11:0] s_awaddr,s_araddr;wire [31:0] s_wdata,s_rdata;wire [3:0] s_wstrb;
 wire s_awvalid,s_awready,s_wvalid,s_wready,s_bvalid,s_bready,s_arvalid,s_arready,s_rvalid,s_rready;wire [1:0] s_bresp,s_rresp;
 isq_register_bfm bus(.axi_clk(ctrl_clk),.*);
 reg [63:0] legacy_data=64'h101;wire [7:0] legacy_keep=255;
 reg legacy_valid=0,legacy_last=0;wire legacy_user=0;wire legacy_ready;
 wire [63:0] m_data,serialized_packets,mac_rx_enqueued,mac_rx_completed,mac_legacy_completed;
 wire [7:0] m_keep;wire m_valid,m_last,m_user,mac_rx_idle;wire m_ready=1;
 wire [63:0] xgmii_data=64'h0707070707070707;wire [7:0] xgmii_ctrl=255;
 wire mac_bad_frame=0,mac_overflow=0,mac_underflow=0;wire capture_running,capture_in_grid;
 wire [31:0] session_faults,serializer_faults,mac_faults;
 rxr1_mac_path_candidate #(.OWNER_BITS(1),.FRAME_DEADLINE_CYCLES(ID==0 ? 16:1024),.WIRE_DEADLINE_CYCLES(ID==1 ? 16:1024)) dut(.*);
 integer cycles=0,accepted_beats=0,accepted_frames=0;
 reg [1023:0] raw_bank;
 always @(posedge udp_clk)begin
  cycles=cycles+1;
  if(m_valid && m_ready)begin accepted_beats=accepted_beats+1;if(m_last)accepted_frames=accepted_frames+1;end
 end
 task check(input ok,input string why);begin if(ok!==1'b1)begin failed=1;$fatal(1,"deadline bank ID=%0d: %s",ID,why);end end endtask
 task automatic write(input [11:0] address,input [31:0] value);
  reg [1:0] resp;begin bus.write_reg(address,value,15,cycles%3,2,resp);check(resp==0,"AXI write");end
 endtask
 task automatic read(input [11:0] address,output [31:0] value);
  reg [1:0] resp;begin bus.read_reg(address,2,value,resp);check(resp==0,"AXI read");end
 endtask
 task automatic issue(input [31:0] op,input [63:0] cookie,ticket=0);
  reg [31:0] state;integer n;
  begin
   n=0;read(8,state);while(!(state&1))begin read(8,state);n=n+1;check(n<10000 && !(state&4),"command readiness");end
   write('h10,cookie[31:0]);write('h14,cookie[63:32]);write('h18,NONCE[31:0]);write('h1c,NONCE[63:32]);
   write('h20,ticket[31:0]);write('h24,ticket[63:32]);write('h28,op);
  end
 endtask
 task automatic bank(input [63:0] cookie,input healthy=1);
  reg [31:0] state,value;integer n,i,file;
  begin
   n=0;read(8,state);while(!(state&2))begin read(8,state);n=n+1;check(n<10000 && !(state&4),"bank deadline");end
   raw_bank=0;file=$fopen($sformatf("OWNER_TIMEOUT_BANK_%0d_%0d.hex",ID,cookie),"w");
   for(i=0;i<32;i=i+1)begin read('h100+4*i,value);raw_bank[i*32+:32]=value;$fdisplay(file,"%08h",value);end $fclose(file);
   check(raw_bank[8*32+:64]==cookie && raw_bank[4*32+:64]==NONCE,"bank identity");
   if(healthy)check(!raw_bank[3*32+6] && raw_bank[24*32+:160]==0,"healthy bank fault");
  end
 endtask
 task automatic release_bank(input [63:0] cookie);
  begin write('h10,cookie[31:0]);write('h14,cookie[63:32]);write('h28,5);end
 endtask
 integer i,file;
 initial begin
  repeat(32)@(negedge udp_clk);bind_valid=0;rf_resetn=1;axis_resetn=1;udp_resetn=1;axi_resetn=1;
  repeat(32)@(negedge udp_clk);issue(1,1);bank(1);check(raw_bank[3*32+:32]==32'h33,"PREPARE flags");release_bank(1);
  issue(2,2,1);bank(2);release_bank(2);
  if(ID==0)begin
   @(negedge udp_clk);legacy_valid=1;legacy_last=0;
   repeat(20)@(negedge udp_clk);legacy_valid=0;
  end else begin
   for(i=0;i<8;i=i+1)begin @(negedge udp_clk);legacy_valid=1;legacy_data=i;legacy_last=i==7;end
   @(negedge udp_clk);legacy_valid=0;legacy_last=0;repeat(20)@(negedge udp_clk);
  end
  check((mac_faults&(ID==0 ? 32'h100:32'h200))!=0,"watchdog did not fire");
  issue(3,3);bank(3,0);
  check(raw_bank[3*32+6] && !raw_bank[3*32+5] && raw_bank[22*32+:64]==0,"STOP fabricated healthy completion");
  check((raw_bank[27*32+:32]&(ID==0 ? 32'h01000000:32'h02000000))!=0,"deadline bit absent from frozen UDP bank");
  check(serialized_packets==0 && mac_rx_enqueued==0 && mac_rx_completed==0 && mac_legacy_completed==0 &&
        dut.receiver.session.observed_starts==0 && dut.receiver.session.observed_sent==0,"zero-RX denominator");
  check(!mac_rx_idle && !legacy_ready && !dut.rx_ready && dut.final_fault_level && dut.final_fault_sync[1],"retained final fault not visible");
  file=$fopen($sformatf("OWNER_TIMEOUT_COUNTS_%0d.json",ID),"w");
  $fdisplay(file,"{\"case\":%0d,\"accepted_beats\":%0d,\"accepted_frames\":%0d,\"mac_faults\":%0d,\"rx_completed\":%0d,\"legacy_completed\":%0d,\"selected_grids\":%0d,\"final_fault_level\":%0d,\"rf_fault_sync\":%0d}",ID,accepted_beats,accepted_frames,mac_faults,mac_rx_completed,mac_legacy_completed,dut.receiver.session.observed_starts,dut.final_fault_level,dut.final_fault_sync[1]);$fclose(file);
  done=1;$display("PASS mac_deadline_fatal_stop_bank_%0d",ID);
 end
endmodule
module mac_deadline_bank_tb;
 wire [1:0] completed,failures;wire done=&completed,failed=|failures;
 mac_deadline_bank_fixture #(.ID(0)) frame_case(.done(completed[0]),.failed(failures[0]));
 mac_deadline_bank_fixture #(.ID(1)) wire_case(.done(completed[1]),.failed(failures[1]));
 initial begin wait(done);$display("RESULT PASS mac_deadline_bank_tb");$finish;end
 initial begin #1000000;$fatal(1,"bounded deadline bank simulation");end
endmodule
