`timescale 1ns/1ps
// Constructed MAC completion/clock/fault unit stimuli; no actual MAC or RF.
module three_owner_case #(parameter ID=0)(output reg done=0);
 reg clk=0,clock_on=1,resetn=0;always #3.2 if(clock_on)clk=~clk;
 reg [191:0] s_data={64'h302,64'h201,64'h100};reg [23:0] s_keep=24'hffffff;
 reg [2:0] s_valid=0,s_last=7,s_user=0;wire [2:0] s_ready,idle;
 wire [63:0] m_data;wire [7:0] m_keep;wire m_valid,m_last,m_user,fatal_level;reg m_ready=1;
 reg [63:0] xgmii_data=64'h0707070707070707;reg [7:0] xgmii_ctrl=255;
 reg mac_bad_frame=0,mac_overflow=0,mac_underflow=0;
 wire [191:0] enqueued,completed;wire [31:0] faults;wire [1:0] selected_owner,pending_frames;
 localparam FRAME_LIMIT=ID==6?16:1048576,WIRE_LIMIT=ID==7?16:1048576;
 three_stream_mac_owner #(.OWNER_BITS(1),.FRAME_DEADLINE_CYCLES(FRAME_LIMIT),.WIRE_DEADLINE_CYCLES(WIRE_LIMIT)) dut(.*);
 integer accepted=0,terms=0,cycles=0,trace,file;
 always @(posedge clk)begin
  cycles=cycles+1;
  if(m_valid && m_ready)begin accepted=accepted+1;$fdisplay(trace,"A %0d %0d %016h %02h %0d",cycles,selected_owner,m_data,m_keep,m_last);end
  if(xgmii_ctrl[0] && xgmii_data[7:0]==8'hfd)terms=terms+1;
 end
 task check(input ok,input string why);begin if(ok!==1'b1)$fatal(1,"three owner case%0d: %s",ID,why);end endtask
 task enqueue(input integer lane);
  begin @(negedge clk);s_valid=1<<lane;@(posedge clk);check(m_valid && m_ready && selected_owner==lane,"enqueue");@(negedge clk);s_valid=0;end
 endtask
 task retire;
  begin @(negedge clk);xgmii_data=64'h55555555555555fb;xgmii_ctrl=1;
   @(negedge clk);xgmii_data=0;xgmii_ctrl=0;
   @(negedge clk);xgmii_data=64'h07070707070707fd;xgmii_ctrl=255;
   @(negedge clk);xgmii_data=64'h0707070707070707;xgmii_ctrl=255;
  end
 endtask
 initial begin
  trace=$fopen($sformatf("THREE_OWNER_%0d.tsv",ID),"w");
  repeat(10)@(negedge clk);resetn=1;repeat(8)@(negedge clk);
  if(ID==0)begin
   // All valid: stable grant on stall; a valid hole cannot interleave lanes.
   m_ready=0;s_valid=7;s_last[0]=0;
   repeat(4)begin @(negedge clk);check(m_valid && selected_owner==0 && m_data==64'h100,"stalled round-robin grant");end
   m_ready=1;@(negedge clk);s_valid[0]=0;
   repeat(4)begin @(negedge clk);check(!m_valid && s_ready[2:1]==0,"valid hole interleaved a frame");end
   s_valid[0]=1;s_last[0]=1;@(negedge clk);s_valid[0]=0;
   @(negedge clk);s_valid[1]=0;check(pending_frames==2,"two-frame queue fill");
   repeat(4)begin @(negedge clk);check(!m_valid && s_ready==0,"full queue did not backpressure third lane");end
   fork retire();begin wait(s_ready[2]);@(posedge clk);@(negedge clk);s_valid[2]=0;end join
   retire();retire();repeat(4)@(negedge clk);
   check(enqueued=={64'd1,64'd1,64'd1} && completed==enqueued && idle==7 && faults==0,"per-lane completion prefix");
   // Simultaneous enqueue/TERM retires the old owner, not the new grant.
   enqueue(2);
   @(negedge clk);xgmii_data=64'h55555555555555fb;xgmii_ctrl=1;
   @(negedge clk);xgmii_data=0;xgmii_ctrl=0;
   @(negedge clk);xgmii_data=64'h07070707070707fd;xgmii_ctrl=255;s_valid=1;
   @(negedge clk);xgmii_data=64'h0707070707070707;s_valid=0;
   retire();repeat(4)@(negedge clk);check(completed=={64'd2,64'd1,64'd2} && pending_frames==0 && faults==0,"simultaneous push/TERM attribution");
  end else begin
   enqueue(2);retire();check(completed[128+:64]==1,"prefix before fault");
   case(ID)
    1:begin enqueue(0);@(negedge clk);mac_bad_frame=1;@(negedge clk);mac_bad_frame=0;end
    2:begin @(negedge clk);s_valid=2;s_keep[8+:8]=8'h05;@(negedge clk);s_valid=0;end
    3:begin @(negedge clk);clock_on=0;#1;resetn=0;#1;resetn=1;#20;clock_on=1;end
    4:begin @(negedge clk);xgmii_data=64'h07070707070707fd;xgmii_ctrl=255;@(negedge clk);xgmii_data=64'h0707070707070707;end
    5:begin @(negedge clk);dut.enqueued[64+:64]=64'hffffffffffffffff;s_valid=2;@(negedge clk);s_valid=0;end
    6:begin @(negedge clk);s_valid=1;s_last=6;m_ready=0;repeat(20)@(negedge clk);s_valid=0;end
    7:begin enqueue(1);repeat(20)@(negedge clk);end
    8:begin enqueue(0);@(negedge clk);xgmii_data=64'h55555555555555fb;xgmii_ctrl=1;@(negedge clk);xgmii_data=0;xgmii_ctrl=0;
      @(negedge clk);xgmii_data=64'h07070707070707fd;xgmii_ctrl=255;mac_overflow=1;@(negedge clk);xgmii_data=64'h0707070707070707;mac_overflow=0;end
    9:begin @(negedge clk);s_valid=4;s_user=4;@(negedge clk);s_valid=0;end
   endcase
   repeat(8)@(negedge clk);check(fatal_level && faults!=0 && completed=={64'd1,128'd0},"fault changed completed prefix");
   s_valid=7;repeat(4)begin @(negedge clk);check(!m_valid && s_ready==0 && idle==0,"fault did not fence every lane");end
  end
  file=$fopen($sformatf("THREE_OWNER_%0d.json",ID),"w");
  $fdisplay(file,"{\"case\":%0d,\"accepted_beats\":%0d,\"term_stimuli\":%0d,\"enqueued\":[%0d,%0d,%0d],\"completed\":[%0d,%0d,%0d],\"faults\":%0d,\"pending\":%0d}",ID,accepted,terms,enqueued[0+:64],enqueued[64+:64],enqueued[128+:64],completed[0+:64],completed[64+:64],completed[128+:64],faults,pending_frames);$fclose(file);$fclose(trace);done=1;
 end
endmodule
module three_stream_owner_tb;
 wire [9:0] done;
 for(genvar k=0;k<10;k=k+1)begin:cases three_owner_case #(.ID(k)) c(.done(done[k]));end
 initial begin wait(&done);$display("RESULT PASS three_stream_owner_tb cases10");$finish;end
 initial begin #1000000;$fatal(1,"three owner fixture deadline");end
endmodule
