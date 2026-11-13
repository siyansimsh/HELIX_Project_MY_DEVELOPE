`timescale 1ns/1ps
// Constructed boundary unit stimuli, not a MAC/PHY model or RF source.
module mac_owner_fixture #(parameter ID=0)(output reg done,failed);
 initial begin done=0;failed=0;end
 reg clk=0,clock_enabled=1,resetn=0;always #3.2 if(clock_enabled)clk=~clk;
 reg [63:0] legacy_data=64'h101,rx_data=64'h202;reg [7:0] legacy_keep=255,rx_keep=255;
 reg legacy_valid=0,legacy_last=1,legacy_user=0,rx_valid=0,rx_last=1,rx_user=0,m_ready=1;
 wire legacy_ready,rx_ready,m_valid,m_last,m_user,legacy_idle,rx_idle,fatal_level,selected_owner;
 wire [63:0] m_data,legacy_enqueued,rx_enqueued,legacy_completed,rx_completed;wire [7:0] m_keep;
 wire [31:0] faults;wire [1:0] pending_frames;
 reg [63:0] xgmii_data=64'h0707070707070707;reg [7:0] xgmii_ctrl=255;
 reg mac_bad_frame=0,mac_overflow=0,mac_underflow=0;
 rxm1_mac_boundary #(.OWNER_BITS(1)) dut(.*);
 task check(input ok,input string why);begin if(ok!==1'b1)begin failed=1;$fatal(1,"owner unit ID=%0d: %s",ID,why);end end endtask
 task idle;begin @(negedge clk);xgmii_data=64'h0707070707070707;xgmii_ctrl=255;end endtask
 task enqueue(input owner_bit);
  begin
   @(negedge clk);rx_valid=owner_bit;legacy_valid=!owner_bit;
   @(posedge clk);check(m_valid && m_ready && selected_owner==owner_bit,"unit enqueue");
   @(negedge clk);rx_valid=0;legacy_valid=0;
  end
 endtask
 task start_frame;
  begin @(negedge clk);xgmii_data=64'h55555555555555fb;xgmii_ctrl=1;@(posedge clk);@(negedge clk);xgmii_data=0;xgmii_ctrl=0;end
 endtask
 task term_frame;
  begin @(negedge clk);xgmii_data=64'h07070707070707fd;xgmii_ctrl=255;@(posedge clk);idle();end
 endtask
 initial begin
  repeat(12)@(negedge clk);resetn=1;repeat(8)@(negedge clk);
  if(ID==0)begin
   // Lock before first handshake, then retain the grant over a valid hole.
   m_ready=0;rx_valid=1;rx_last=0;
   repeat(3)@(negedge clk);legacy_valid=1;
   repeat(3)begin @(negedge clk);check(m_valid && m_data==64'h202 && selected_owner,"stalled grant changed");end
   m_ready=1;@(negedge clk);rx_valid=0;
   repeat(3)begin @(negedge clk);check(!m_valid && !legacy_ready,"interleaved legacy beat inside RX frame");end
   rx_valid=1;rx_last=1;@(negedge clk);rx_valid=0;
   check(m_valid && !selected_owner,"round robin did not select pending legacy frame");
   @(negedge clk);legacy_valid=0;check(pending_frames==2,"owner queue did not fill");
   rx_valid=1;repeat(4)begin @(negedge clk);check(!m_valid && !rx_ready && faults==0,"full owner queue did not backpressure admission");end
   rx_valid=0;start_frame();term_frame();check(rx_completed==1 && legacy_completed==0,"first owner mismatch");
   enqueue(1);check(pending_frames==2,"capacity not reclaimed");start_frame();term_frame();check(legacy_completed==1,"legacy owner mismatch");
   start_frame();term_frame();#1;check(rx_completed==2 && pending_frames==0 && rx_idle && legacy_idle,"queue wrap/drain mismatch");
   check(faults==0,"healthy unit fault");
  end else if(ID==9)begin
   enqueue(1);@(negedge clk);xgmii_data=64'h555555fb07070707;xgmii_ctrl=8'h1f;
   @(negedge clk);xgmii_data=64'h070707fd11223344;xgmii_ctrl=8'hf0;
   @(posedge clk);idle();#1;check(rx_completed==1 && faults==0 && rx_idle,"constructed lane4 parser boundary");
  end else if(ID==12)begin
   enqueue(0);start_frame();
   @(negedge clk);rx_valid=1;xgmii_data=64'h07070707070707fd;xgmii_ctrl=255;
   @(negedge clk);rx_valid=0;xgmii_data=64'h0707070707070707;
   check(legacy_completed==1 && pending_frames==1 && rx_enqueued==1,"simultaneous enqueue/pop");
   start_frame();term_frame();check(rx_completed==1 && faults==0 && pending_frames==0,"simultaneous owner identity");
  end else begin
   if(ID!=8)enqueue(1);
   case(ID)
    1,2,3:begin
     start_frame();@(negedge clk);xgmii_data=64'h07070707070707fd;xgmii_ctrl=255;
     mac_bad_frame=ID==1;mac_overflow=ID==2;mac_underflow=ID==3;@(posedge clk);idle();
    end
    4:begin @(negedge clk);legacy_valid=1;legacy_keep=8'h05;@(negedge clk);legacy_valid=0;end
    5:begin @(negedge clk);clock_enabled=0;#1;resetn=0;#1;resetn=1;#20;clock_enabled=1;end
    6:begin @(negedge clk);xgmii_data=64'h07070707070707fd;xgmii_ctrl=255;@(posedge clk);idle();end
    7:begin dut.rx_completed=64'hffffffffffffffff;start_frame();term_frame();end
    8:begin @(negedge clk);dut.rx_enqueued=64'hffffffffffffffff;rx_valid=1;@(negedge clk);rx_valid=0;end
    10:begin start_frame();@(negedge clk);xgmii_data=64'h55555555555555fb;xgmii_ctrl=1;@(posedge clk);idle();end
    11:begin @(negedge clk);legacy_valid=1;legacy_user=1;@(negedge clk);legacy_valid=0;end
    13:begin @(negedge clk);xgmii_data=64'h07070707070707fe;xgmii_ctrl=255;@(posedge clk);idle();end
   endcase
   repeat(8)@(negedge clk);
   check(fatal_level && faults!=0 && !rx_idle && !legacy_idle,"missing sticky fatal fence");
   check(rx_completed==(ID==7 ? 64'hffffffffffffffff:64'd0) && legacy_completed==0,"fault edge falsely credited TERM");
   mac_bad_frame=0;mac_overflow=0;mac_underflow=0;legacy_valid=1;rx_valid=1;
   repeat(8)@(negedge clk);check(!m_valid && !legacy_ready && !rx_ready && fatal_level,"fault autohealed or unfenced input");
  end
  $display("PASS mac_owner_unit_%0d",ID);done=1;
 end
endmodule
module mac_owner_fault_tb;
 wire [13:0] completed,failures;wire done=&completed,failed=|failures;
 genvar n;generate for(n=0;n<14;n=n+1)begin:cases
  mac_owner_fixture #(.ID(n)) f(.done(completed[n]),.failed(failures[n]));
 end endgenerate
 initial begin wait(done);$display("RESULT PASS mac_owner_fault_tb");$finish;end
 initial begin #100000;$fatal(1,"bounded owner unit deadline");end
endmodule
