`timescale 1ps/1ps
`include "TCC1_SAVED_INPUT.vh"
// Saved MODEL trace stimulus, not a new execution of IFFT/CP/FIR/MAC/SDK.
module tx_continuous_saved_tb;
 reg clk=0,resetn=0;
 always begin #2034;clk=1;#2035;clk=0;end
 reg arm_valid=0;reg [31:0] arm_key=32'h54434331;
 reg [63:0] arm_nonce=64'h53415645444d4f44,arm_epoch=0;
 reg end_valid=0;reg [63:0] end_sequence=2;reg cancel=0;
 reg [63:0] s_data=0;reg [7:0] s_keep=255;
 reg s_valid=0,s_last=0,m_ready=1;
 reg grid_commit=0,grid_release=0,frame_fault=0,starvation=0;
 reg cp_valid=0,cp_ready=1,cp_last=0,out_valid=0,out_ready=1;
 wire s_ready,m_valid,m_last,permit,busy,armed,collecting,finished;
 wire [63:0] m_data,nonce,epoch,begun,committed,released,cp_completed,started,completed;
 wire [7:0] m_keep;wire [1:0] credits;
 wire [31:0] faults,first_fault;
 wire [63:0] fault_epoch,fault_sequence,aborted_nonce,aborted_epoch,aborted_first,aborted_last;
 wire aborted_partial,begin_event,start_event,complete_event;
 helix_tx_continuous_owner dut(.*);
 reg [95:0] stimulus[0:`TCC1_LAST_CYCLE+2];
 reg [95:0] word;
 integer fd,variant,cycle,grids,cp_count,dac_count;
 reg [31:0] expected;
 task check(input bit ok,input string why);begin
  if(!ok)$fatal(1,"TCC1 saved variant%0d cycle%0d %s faults%08h begun%0d done%0d",variant,cycle,why,faults,begun,completed);
 end endtask
 task tick;begin @(posedge clk);@(negedge clk);end endtask
 task apply_word(input [95:0] w);begin
  s_data=w[63:0];s_valid=w[64];s_last=w[65];grid_commit=w[66];grid_release=w[67];
  cp_valid=w[68];cp_last=w[69];out_valid=w[70];end_valid=w[71];
 end endtask
 initial begin
  $readmemh("TCC1_SAVED_STIMULUS.hex",stimulus);
  fd=$fopen("TCC1_SAVED_CASES.jsonl","w");
  for(variant=0;variant<7;variant=variant+1)begin
   apply_word(0);resetn=0;repeat(3)tick();resetn=1;tick();
   arm_epoch=epoch;arm_valid=1;tick();arm_valid=0;
   check(armed&&!faults,"fresh explicit continuous arm");
   grids=0;cp_count=0;dac_count=0;cycle=0;
   while(cycle<=`TCC1_LAST_CYCLE+2&&!faults)begin
    word=stimulus[cycle];
    case(variant)
     1:if(cycle==`TCC1_SECOND_COMMIT)word[66]=0;
     2:begin
      if(cycle==`TCC1_FIRST_RELEASE)word[67]=0;
      if(cycle==`TCC1_FIRST_RELEASE-2)word[67]=1;
     end
     3:if(cycle==`TCC1_EARLY_CP)word[69]=1;
     4:if(cycle==`TCC1_FIRST_CP_LAST)word[69]=0;
     5:if(cycle==`TCC1_DAC_HOLE)word[70]=0;
     6:if(cycle==`TCC1_LAST_CYCLE+1)word[70]=1;
    endcase
    apply_word(word);
    #1;
    // Every original grid word was an actual upstream handshake. A valid
    // saved trace must therefore fit the new two-context admission owner.
    if(s_valid)check(s_ready&&m_valid&&m_data==s_data&&m_last==s_last,"saved accepted grid word admitted unchanged");
    if(s_valid&&s_ready)grids=grids+1;
    if(cp_valid&&cp_ready)cp_count=cp_count+1;
    if(out_valid&&out_ready)dac_count=dac_count+1;
    tick();cycle=cycle+1;
   end
   case(variant)
    0:expected=0;
    1,2:expected=2;
    3,4:expected=8;
    5:expected=32;
    6:expected=16;
   endcase
   if(variant==0)begin
    check(faults==0&&finished&&credits==2,"saved contiguous two-frame contract closes");
    check(begun==2&&committed==2&&released==2&&cp_completed==2&&started==2&&completed==2,"ordered default-length stages");
    check(grids==24360&&cp_count==30944&&dac_count==247552,"all saved data events evaluated");
   end else begin
    check((faults&expected)==expected&&!complete_event,"saved mutation is fatal");
    check(fault_sequence==(variant==1 ? 2 : variant==6 ? 0 : 1),"first offending stage retains correct frame identity");
    if(variant==1)check(committed==1,"missing commit witness cannot be counted");
    if(variant==4)check(cp_completed==0,"missing CP LAST cannot be counted complete");
    if(variant==6)check(started==2,"extra output cannot start an unadmitted frame");
    if(variant<6)check(completed==0,"no false completed prefix on early fault");
    else check(completed==2,"extra DAC keeps genuine completed prefix");
   end
   $fdisplay(fd,"{\"case\":%0d,\"faults\":%0d,\"begun\":%0d,\"committed\":%0d,\"released\":%0d,\"cp_completed\":%0d,\"started\":%0d,\"completed\":%0d,\"finished\":%0d,\"grid_words\":%0d,\"cp_words\":%0d,\"dac_words\":%0d,\"stopped_cycle\":%0d,\"fault_epoch\":%0d,\"fault_sequence\":%0d}",variant,faults,begun,committed,released,cp_completed,started,completed,finished,grids,cp_count,dac_count,cycle,fault_epoch,fault_sequence);
  end
  $fclose(fd);$display("RESULT PASS tx_continuous_saved_tb 7 saved-model variants");$finish;
 end
 initial begin #(64'd40000000000);$fatal(1,"TCC1 saved bounded timeout");end
endmodule
