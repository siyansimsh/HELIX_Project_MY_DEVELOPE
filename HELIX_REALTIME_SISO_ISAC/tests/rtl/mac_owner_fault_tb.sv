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
 localparam [31:0] FRAME_LIMIT=(ID==14 || ID==15 || ID==16 || ID==19 || ID==21) ? 16:1048576;
 localparam [31:0] WIRE_LIMIT=(ID==17 || ID==18 || ID==20 || ID==22 || ID==23 || ID==24) ? 16:1048576;
 rxm1_mac_boundary #(.OWNER_BITS(1),.FRAME_DEADLINE_CYCLES(FRAME_LIMIT),.WIRE_DEADLINE_CYCLES(WIRE_LIMIT)) dut(.*);
 integer cycles=0,accepted_beats=0,accepted_frames=0,first_offer_cycle=0,first_enqueue_cycle=0,last_term_cycle=0,file;
 always @(posedge clk)begin
  cycles=cycles+1;
  if(m_valid && first_offer_cycle==0)first_offer_cycle=cycles;
  if(m_valid && m_ready)begin
   accepted_beats=accepted_beats+1;
   if(m_last)begin accepted_frames=accepted_frames+1;if(first_enqueue_cycle==0)first_enqueue_cycle=cycles;end
  end
  if(xgmii_ctrl[0] && xgmii_data[7:0]==8'hfd)last_term_cycle=cycles;
 end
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
  end else if(ID==19)begin
   // Sixteen offered/accepted edges; LAST uses the final permitted edge.
   @(negedge clk);rx_valid=1;rx_last=0;repeat(15)@(posedge clk);
   @(negedge clk);rx_last=1;@(posedge clk);@(negedge clk);rx_valid=0;
   check(accepted_beats==16 && accepted_frames==1 && faults==0,"on-time LAST rejected");
   start_frame();term_frame();#1;check(rx_completed==1 && rx_idle && !fatal_level,"on-time frame did not drain");
  end else if(ID==20)begin
   enqueue(1);start_frame();repeat(13)@(posedge clk);term_frame();#1;
   check(last_term_cycle-first_enqueue_cycle==16 && rx_completed==1 && rx_idle && !fatal_level,"on-time TERM rejected");
  end else begin
   if(ID!=8 && ID!=14 && ID!=15 && ID!=16 && ID!=21)enqueue(1);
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
    14:begin @(negedge clk);m_ready=0;rx_valid=1;rx_last=0;repeat(20)@(negedge clk);rx_valid=0;end
    15:begin @(negedge clk);rx_valid=1;rx_last=0;@(negedge clk);rx_valid=0;repeat(20)@(negedge clk);end
    16:begin @(negedge clk);rx_valid=1;rx_last=0;repeat(20)@(negedge clk);rx_valid=0;end
    17:begin repeat(20)@(negedge clk);end
    18:begin start_frame();repeat(20)@(negedge clk);end
    21:begin
     @(negedge clk);rx_valid=1;rx_last=0;repeat(20)@(negedge clk);rx_last=1;
     repeat(4)@(negedge clk);rx_valid=0;check(accepted_frames==0,"late LAST redeemed expired frame");
    end
    22:begin repeat(20)@(negedge clk);start_frame();term_frame();end
    23:begin @(negedge clk);dut.wire_age=32'hffffffff;repeat(4)@(negedge clk);check(dut.wire_age==32'hffffffff,"constructed age wrapped");end
    24:begin enqueue(0);repeat(20)@(negedge clk);end
   endcase
   repeat(8)@(negedge clk);
   check(fatal_level && faults!=0 && !rx_idle && !legacy_idle,"missing sticky fatal fence");
   check(rx_completed==(ID==7 ? 64'hffffffffffffffff:64'd0) && legacy_completed==0,"fault edge falsely credited TERM");
   if(ID==14 || ID==15 || ID==16 || ID==21)check((faults&32'h100)!=0,"frame deadline absent");
   if(ID==17 || ID==18 || ID==22 || ID==23 || ID==24)check((faults&32'h200)!=0,"wire deadline absent");
   mac_bad_frame=0;mac_overflow=0;mac_underflow=0;legacy_valid=1;rx_valid=1;
   repeat(8)@(negedge clk);check(!m_valid && !legacy_ready && !rx_ready && fatal_level,"fault autohealed or unfenced input");
  end
  file=$fopen($sformatf("OWNER_UNIT_%0d.json",ID),"w");
  $fdisplay(file,"{\"case\":%0d,\"frame_limit\":%0d,\"wire_limit\":%0d,\"faults\":%0d,\"fatal\":%0d,\"accepted_beats\":%0d,\"accepted_frames\":%0d,\"rx_completed\":%0d,\"legacy_completed\":%0d,\"pending\":%0d,\"frame_age\":%0d,\"wire_age\":%0d,\"first_offer_cycle\":%0d,\"first_enqueue_cycle\":%0d,\"last_term_cycle\":%0d}",ID,FRAME_LIMIT,WIRE_LIMIT,faults,fatal_level,accepted_beats,accepted_frames,rx_completed,legacy_completed,pending_frames,dut.frame_age,dut.wire_age,first_offer_cycle,first_enqueue_cycle,last_term_cycle);$fclose(file);
  $display("PASS mac_owner_unit_%0d",ID);done=1;
 end
endmodule
module mac_owner_fault_tb;
 wire [24:0] completed,failures;wire done=&completed,failed=|failures;
 genvar n;generate for(n=0;n<25;n=n+1)begin:cases
  mac_owner_fixture #(.ID(n)) f(.done(completed[n]),.failed(failures[n]));
 end endgenerate
 initial begin wait(done);$display("RESULT PASS mac_owner_fault_tb");$finish;end
 initial begin #100000;$fatal(1,"bounded owner unit deadline");end
endmodule
