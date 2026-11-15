`timescale 1ns/1ps
module tx_continuous_tb;
 reg clk=0,resetn=0;always #5 clk=~clk;
 reg arm_valid=0;reg [31:0] arm_key=32'h54434331;
 reg [63:0] arm_nonce=64'h11223344,arm_epoch=0;
 reg end_valid=0;reg [63:0] end_sequence=0;reg cancel=0;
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
 helix_tx_continuous_owner #(.GRID_WORDS(4),.CP_WORDS(3),.DAC_WORDS(6),.COLLECT_TIMEOUT_CYCLES(20))dut(.*);
 integer fd,testcase=0,j,k,f,i;reg [63:0] old_epoch;reg [31:0] first_saved;
 task check(input bit ok,input string why);begin
  if(!ok)$fatal(1,"TCC1 case%0d %s faults%08h begin%0d commit%0d release%0d cp%0d start%0d done%0d",testcase,why,faults,begun,committed,released,cp_completed,started,completed);
 end endtask
 task tick;begin @(posedge clk);@(negedge clk);end endtask
 task quiet;begin
  arm_valid=0;end_valid=0;cancel=0;s_valid=0;s_last=0;s_keep=255;m_ready=1;
  grid_commit=0;grid_release=0;frame_fault=0;starvation=0;cp_valid=0;cp_ready=1;cp_last=0;out_valid=0;out_ready=1;
 end endtask
 task fresh;begin
  quiet();resetn=0;repeat(2)tick();resetn=1;tick();
  arm_key=32'h54434331;arm_epoch=epoch;arm_valid=1;tick();arm_valid=0;
  check(armed&&!faults&&credits==2,"fresh RF-domain arm");
 end endtask
 task grid;integer n;begin
  for(n=0;n<4;n=n+1)begin
   s_valid=1;s_data=(begun<<8)|n;s_last=n==3;grid_commit=n==3;
   #1;check(s_ready&&m_valid&&m_data==s_data&&m_keep==s_keep&&m_last==s_last,"whole grid forwarded");tick();
  end
  s_valid=0;s_last=0;grid_commit=0;
 end endtask
 task release_cp;integer n;begin
  grid_release=1;tick();grid_release=0;
  for(n=0;n<3;n=n+1)begin cp_valid=1;cp_last=n==2;tick();end
  cp_valid=0;cp_last=0;
 end endtask
 task two_ready;begin fresh();grid();release_cp();grid();release_cp();check(credits==0&&begun==2&&cp_completed==2,"two contexts before first DAC");end endtask
 task close_burst;begin end_sequence=begun;end_valid=1;tick();end_valid=0;end endtask
 task dac(input integer n);integer b;begin out_valid=1;for(b=0;b<n;b=b+1)tick();out_valid=0;end endtask
 task bad(input [31:0] mask);begin
  check((faults&mask)==mask,"expected fatal category");
  first_saved=first_fault;quiet();repeat(2)tick();
  check(!permit&&!s_ready&&first_fault==first_saved,"sticky fence and first cause");
 end endtask
 task record_case;begin
  $fdisplay(fd,"{\"case\":%0d,\"faults\":%0d,\"begun\":%0d,\"completed\":%0d,\"finished\":%0d,\"epoch\":%0d}",testcase,faults,begun,completed,finished,epoch);
  testcase=testcase+1;
 end endtask
 initial begin
  fd=$fopen("TCC1_CASES.jsonl","w");
  // 0: two credits permit a second whole grid before the first DAC begins.
  two_ready();close_burst();dac(12);tick();
  check(!faults&&finished&&completed==2&&started==2&&credits==2,"two truly adjacent frames");record_case();
  // 1: twenty frames in one burst, with concurrent upstream/CP/DAC stages.
  two_ready();
  for(k=0;k<120;k=k+1)begin
   quiet();out_valid=1;f=k/6;i=k%6;
   if(f>=1&&f<19)begin
    if(i<4)begin s_valid=1;s_data=(f<<8)|i;s_last=i==3;grid_commit=i==3;end
    if(i==4)grid_release=1;
    if(i>=4)cp_valid=1;
   end
   if(f>=2&&i==0)begin cp_valid=1;cp_last=1;end
   if(f==18&&i==4)begin end_valid=1;end_sequence=20;end
   tick();check(!faults,"twenty-frame pipelined burst");
  end
  quiet();tick();check(finished&&begun==20&&committed==20&&released==20&&cp_completed==20&&started==20&&completed==20,"wide sequences cross nibble16");record_case();
  // 2: a partial second grid already consumes the second credit.
  fresh();grid();s_valid=1;s_last=0;tick();s_valid=0;
  check(begun==2&&collecting&&credits==0,"reserve on actual first word");
  for(j=1;j<4;j=j+1)begin s_valid=1;s_last=j==3;grid_commit=j==3;tick();end
  s_last=0;grid_commit=0;repeat(3)begin #1;check(!s_ready&&!m_valid,"third context backpressured");tick();end
  check(begun==2&&!faults,"third grid not fabricated");record_case();
  // 3: return one credit and reserve a partial third grid on the same edge.
  two_ready();out_valid=1;repeat(5)tick();s_valid=1;s_last=0;
  #1;check(s_ready,"same-edge retirement supplies credit");tick();s_valid=0;out_valid=0;
  check(completed==1&&begun==3&&collecting&&credits==0&&complete_event,"credit turnover");record_case();
  // 4..8: release/order, commit witness and grid shape.
  fresh();grid_release=1;tick();bad(2);record_case();
  fresh();for(j=0;j<4;j=j+1)begin s_valid=1;s_last=j==3;tick();end bad(2);record_case();
  fresh();s_valid=1;s_last=1;tick();bad(4);record_case();
  fresh();s_valid=1;repeat(4)tick();bad(4);record_case();
  fresh();s_valid=1;s_keep=8'h7f;tick();bad(4);record_case();
  // 9..11: early/missing LAST and CP before release.
  fresh();grid();grid_release=1;tick();grid_release=0;cp_valid=1;cp_last=1;tick();bad(8);record_case();
  fresh();grid();grid_release=1;tick();grid_release=0;cp_valid=1;repeat(3)tick();bad(8);record_case();
  fresh();grid();cp_valid=1;tick();bad(8);record_case();
  // 12..16: unqualified completion, backpressure, holes and extra output.
  fresh();grid();grid_release=1;tick();grid_release=0;close_burst();dac(6);
  check(completed==0&&!complete_event,"incomplete CP never retires DAC frame");bad(16);record_case();
  fresh();grid();release_cp();out_valid=1;out_ready=0;tick();bad(16);record_case();
  two_ready();out_valid=1;tick();out_valid=0;tick();bad(32);record_case();
  two_ready();dac(6);tick();check(completed==1,"retain completed prefix on interframe hole");bad(32);record_case();
  fresh();grid();release_cp();close_burst();dac(6);out_valid=1;tick();bad(16);record_case();
  // 17: terminal cancel keeps the partial context identity.
  fresh();s_valid=1;tick();s_valid=0;cancel=1;tick();
  check(aborted_nonce==nonce&&aborted_epoch==epoch&&aborted_first==1&&aborted_last==1&&aborted_partial,"cancel partial identity");bad(256);record_case();
  // 18: reset increments epoch once and retains old partial ownership.
  fresh();s_valid=1;tick();s_valid=0;old_epoch=epoch;resetn=0;repeat(4)tick();
  check(epoch==old_epoch+1&&aborted_epoch==old_epoch&&aborted_partial&&aborted_first==1&&aborted_last==1,"reset retains old epoch context");
  resetn=1;tick();check(!armed&&!faults&&begun==0,"reset cannot warm restart");record_case();
  // 19..21: original P3 key, stale epoch and unbound END are rejected.
  fresh();quiet();resetn=0;tick();resetn=1;tick();arm_valid=1;arm_epoch=epoch;arm_key=32'h50330001;tick();bad(1);record_case();
  fresh();quiet();resetn=0;tick();resetn=1;tick();arm_valid=1;arm_epoch=epoch-1;tick();bad(1);record_case();
  fresh();grid();end_valid=1;end_sequence=2;tick();bad(512);record_case();
  // 22: total collection deadline, independent of progress gaps.
  fresh();s_valid=1;tick();s_valid=0;repeat(20)tick();bad(4096);record_case();
  // 23: constructed MAX64 boundary cannot wrap into a new valid context.
  fresh();force dut.begun=64'hffffffffffffffff;force dut.committed=64'hffffffffffffffff;
  force dut.released=64'hffffffffffffffff;force dut.cp_completed=64'hffffffffffffffff;
  force dut.started=64'hffffffffffffffff;force dut.completed=64'hffffffffffffffff;
  s_valid=1;tick();check(begun==64'hffffffffffffffff&&!s_ready,"MAX64 saturates");bad(1024);record_case();
  release dut.begun;release dut.committed;release dut.released;release dut.cp_completed;release dut.started;release dut.completed;
  // 24..27: empty END, source faults and no implicit rearm.
  fresh();end_valid=1;end_sequence=0;tick();end_valid=0;check(finished&&!faults&&completed==0,"empty burst closes without output");record_case();
  fresh();frame_fault=1;tick();bad(64);record_case();
  fresh();starvation=1;tick();bad(128);record_case();
  fresh();arm_valid=1;tick();bad(1);record_case();
  // 28: input stalls do not reserve a context until the real handshake.
  fresh();s_valid=1;s_data=64'h123;m_ready=0;repeat(4)begin tick();check(begun==0&&m_valid&&m_data==64'h123,"held first word");end
  m_ready=1;tick();s_valid=0;check(begun==1&&collecting,"actual first accepted word");record_case();
  // 29: CP may stall before a burst without corrupting accepted-word count.
  fresh();grid();grid_release=1;tick();grid_release=0;cp_valid=1;cp_ready=0;repeat(3)tick();check(cp_completed==0,"CP stalled");
  cp_ready=1;cp_last=0;repeat(2)tick();cp_last=1;tick();cp_valid=0;cp_last=0;close_burst();dac(6);tick();check(finished&&!faults&&completed==1,"CP accepted words only");record_case();
  // 30: simultaneous final CP and final DAC is a qualified completion.
  fresh();grid();grid_release=1;tick();grid_release=0;close_burst();out_valid=1;cp_valid=1;repeat(2)tick();cp_valid=0;repeat(3)tick();
  cp_valid=1;cp_last=1;tick();cp_valid=0;cp_last=0;out_valid=0;
  check(!faults&&completed==1&&complete_event,"same-edge CP/DAC completion");tick();check(finished,"final idle");record_case();
  // 31: a same-edge fatal outranks a potential completion.
  fresh();grid();release_cp();close_burst();out_valid=1;repeat(5)tick();frame_fault=1;tick();
  check(completed==0&&!complete_event,"fault priority over final DAC");bad(64);record_case();
  // 32..33: a same-edge fatal cannot speculatively admit a third context.
  two_ready();out_valid=1;repeat(5)tick();s_valid=1;frame_fault=1;
  #1;check(!s_ready,"external fault fences speculative credit");tick();
  check(begun==2&&completed==0&&!complete_event,"external fatal retains two-context bound");bad(64);record_case();
  two_ready();out_valid=1;repeat(5)tick();s_valid=1;cp_valid=1;
  #1;check(!s_ready,"malformed concurrent CP fences speculative credit");tick();
  check(begun==2&&completed==0&&!complete_event,"CP fatal retains two-context bound");bad(8);record_case();
  // 34: constructed epoch exhaustion never wraps or permits rearm.
  fresh();force dut.epoch=64'hffffffffffffffff;resetn=0;tick();release dut.epoch;
  repeat(3)tick();check(epoch==64'hffffffffffffffff&&(faults&1024)&&first_fault==1024,"epoch saturation survives held reset");
  resetn=1;tick();check(!armed&&!permit,"exhausted epoch cannot run");record_case();
  check(testcase==35,"all distinct cases ran");$fclose(fd);
  $display("RESULT PASS tx_continuous_tb 35 cases");$finish;
 end
 initial begin #100000;$fatal(1,"TCC1 bounded test timeout");end
endmodule
