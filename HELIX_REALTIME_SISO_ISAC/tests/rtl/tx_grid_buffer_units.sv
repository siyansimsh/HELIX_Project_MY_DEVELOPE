`timescale 1ns/1ps
// Constructed RF-domain unit stimuli. No MAC, RF, CDC or physical timing claim.
module tx_grid_buffer_agent #(parameter ID=0)(output reg done=0);
 localparam N=(ID<2)?12180:(ID==12?1:(ID==13?16384:8));
 localparam LIMIT=(ID<2||ID==13)?1048576:32;
 reg clk=0,clock_on=1,resetn=0,permit=1,s_valid=0,s_last=0,m_ready=0;
 reg [63:0] s_data=0;reg [7:0] s_keep=255;
 wire s_ready,m_valid,m_last,collecting,grid_commit,grid_release,frame_fault;
 wire [63:0] m_data;wire [2:0] fault_code;wire [1:0] committed_banks;
 tx_continuous_grid_buffer #(.FRAME_WORDS(N),.COLLECT_TIMEOUT_CYCLES(LIMIT)) dut(.*);
 always #2 if(clock_on)clk=~clk;
 integer cycles=0,input_words=0,output_words=0,commits=0,releases=0;
 integer output_frames=0,output_index=0,overlap=0,input_stalls=0,output_stalls=0;
 integer first_accept=-1,seed=0,reset_purges=0,fault_expected=0;
 reg held=0,corrupt_output=0;reg [64:0] held_word;reg random_ready=0;
 reg [15:0] random_state=16'h4a91;
 function automatic [63:0] payload(input integer frame,input integer word_index);
  payload=64'h9a37d50c00000000 ^ (64'h0102040810204081*frame) ^
          (64'h8040201008040201*word_index);
 endfunction
 task check(input ok,input string why);
  if(ok!==1'b1)$fatal(1,"grid-buffer case%0d cycle%0d: %s",ID,cycles,why);
 endtask
 always @(negedge clk)if(random_ready)begin
  random_state={random_state[14:0],random_state[15]^random_state[13]^random_state[12]^random_state[10]};
  m_ready=random_state[0]||random_state[3];
 end
 always @(posedge clk)begin
  cycles=cycles+1;
  if(!resetn)begin
   input_words=0;output_words=0;commits=0;releases=0;
   output_frames=0;output_index=0;overlap=0;input_stalls=0;output_stalls=0;
   first_accept=-1;held=0;
  end else begin
   check(committed_banks<=2,"more than two published banks");
   if(s_valid&&!s_ready)input_stalls++;
   if(m_valid&&!m_ready)output_stalls++;
   if(s_valid&&s_ready)begin
    if(first_accept<0)first_accept=cycles;
    input_words++;
   end
   if(grid_commit)commits++;
   if(grid_release)releases++;
   if(s_valid&&s_ready&&m_valid&&m_ready)overlap++;
   if(!frame_fault&&!corrupt_output)begin
    if(held)check(m_valid&&{m_last,m_data}===held_word,"output changed during backpressure");
    held=m_valid&&!m_ready;held_word={m_last,m_data};
    if(m_valid)begin
     check(output_frames<commits,"output before complete grid publication");
     check(m_data===payload(seed+output_frames,output_index),"payload/order/stale-RAM scoreboard");
     check(m_last===(output_index==N-1),"output LAST location");
     check(grid_release===(m_ready&&output_index==0),"one release at first accepted output");
     if(m_ready)begin
      output_words++;
      if(output_index==N-1)begin output_index=0;output_frames++;end
      else output_index++;
     end
    end else check(!grid_release,"release without valid");
   end else held=0;
   if(frame_fault)check(!s_ready&&!m_valid&&!grid_commit&&!grid_release,"sticky fault fence");
  end
 end
 task word(input [63:0] value,input [7:0] keep,input last);
  integer tries;begin
   @(negedge clk);s_data=value;s_keep=keep;s_last=last;s_valid=1;tries=0;
   do begin @(posedge clk);tries++;check(tries<4*N+100,"input progress bound");end while(!s_ready);
   @(negedge clk);s_valid=0;s_last=0;s_keep=255;
  end
 endtask
 task frame(input integer f);integer k;begin
  for(k=0;k<N;k++)word(payload(seed+f,k),255,k==N-1);
 end endtask
 task drain(input integer frames);integer tries;begin
  if(!random_ready)m_ready=1;
  tries=0;
  while(output_frames<frames)begin
   @(negedge clk);tries++;check(tries<8*N*frames+100,"output progress bound");
  end
  repeat(4)@(negedge clk);
  check(commits==frames&&releases==frames&&output_words==N*frames&&!frame_fault,
        "whole frame counts/fault");
 end endtask
 task reset_buffer(input integer fresh_seed);begin
  @(negedge clk);resetn=0;s_valid=0;m_ready=0;random_ready=0;permit=1;
  seed=fresh_seed;reset_purges++;corrupt_output=0;
  repeat(4)@(negedge clk);check(!m_valid&&!s_ready,"reset interface fence");resetn=1;
  repeat(2)@(negedge clk);check(!frame_fault&&commits==0&&output_words==0&&!m_valid,"reset metadata/stale bank fence");
 end endtask
 integer k,file_id,tries;
 initial begin
  seed=ID*100;
  repeat(6)@(negedge clk);resetn=1;
  repeat(2)@(negedge clk);
  case(ID)
   0:begin
    frame(0);frame(1);
    check(committed_banks==2&&commits==2&&output_words==0,"two full-size grids retained without a drain");
    fork
     frame(2);
     begin
      repeat(64)@(negedge clk);
      check(!frame_fault&&commits==2&&output_words==0&&!s_ready,"full-bank backpressure without overwrite");
      m_ready=1;
     end
    join
    drain(3);check(input_stalls>=60&&output_stalls>0,"full capacity and held output exercised");
   end
   1:begin
    random_ready=1;
    for(k=0;k<6;k++)frame(k);
    drain(6);check(overlap>1000&&output_stalls>1000,"parallel collection/drain and random stalls exercised");
   end
   2:begin word(payload(seed,0),255,0);word(payload(seed,1),255,1);fault_expected=1;end
   3:begin for(k=0;k<N;k++)word(payload(seed,k),255,0);fault_expected=2;end
   4:begin word(payload(seed,0),8'h7f,0);fault_expected=5;end
   5:begin
    word(payload(seed,0),255,0);permit=0;
    repeat(LIMIT+2)@(negedge clk);fault_expected=3;
   end
   6:begin
    word(payload(seed,0),255,0);
    k=1;
    while(!frame_fault)begin
     repeat(10)@(negedge clk);
     if(!frame_fault)begin
      s_valid=1;s_data=payload(seed,k);s_last=0;
      @(negedge clk);s_valid=0;k++;
     end
    end
    check(input_words>1,"total timeout with intervening progress exercised");fault_expected=3;
   end
   7:begin
    for(k=0;k<3;k++)word(payload(seed,k),255,0);
    check(collecting&&!m_valid,"partial grid hidden");
    reset_buffer(10000+ID);frame(0);drain(1);
   end
   8:begin
    frame(0);frame(1);check(committed_banks==2&&m_valid,"reset with published/stalled output exercised");
    reset_buffer(10000+ID);frame(0);drain(1);
   end
   9:begin
    permit=0;
    fork
     frame(0);
     begin
      repeat(2*LIMIT)@(negedge clk);
      check(input_words==0&&!frame_fault&&!s_ready&&!m_valid,"no timeout before first accepted word");permit=1;
     end
    join
    permit=0;drain(1);check(input_stalls>=2*LIMIT-2,"permit gating exercised");
   end
   10:begin
    frame(0);word(payload(seed+1,0),255,1);fault_expected=1;
    check(commits==1&&output_words==0,"fault with an older bank held, no partial output accepted");
   end
   11,15:begin
    for(k=0;k<N-1;k++)word(payload(seed,k),255,0);
    // Final input at +31 is permitted; +32 reaches the 32-cycle bound.
    while(cycles<first_accept+LIMIT-(ID==11?1:2))@(negedge clk);
    s_data=payload(seed,N-1);s_last=1;s_valid=1;
    @(negedge clk);s_valid=0;s_last=0;
    if(ID==11)begin
     fault_expected=3;check(commits==0&&input_words==N-1,"late final word rejected before publication");
    end else begin check(commits==1,"last legal final word accepted");drain(1);end
   end
   12,13:begin frame(0);frame(1);check(committed_banks==2,"parameter capacity");drain(2);end
   14:begin
    frame(0);wait(m_valid);@(negedge clk);corrupt_output=1;
    // Unit-only storage fault injection covers the independent output guard.
    force dut.output_word[64]=1'b1;m_ready=1;
    @(negedge clk);release dut.output_word[64];m_ready=0;fault_expected=4;
   end
  endcase
  repeat(3)@(negedge clk);
  if(fault_expected)begin
   check(frame_fault&&fault_code==fault_expected,"expected sticky first fault code");
   s_valid=1;m_ready=1;permit=1;
   repeat(4)@(negedge clk);
   check(frame_fault&&fault_code==fault_expected&&!s_ready&&!m_valid,"fault remains fenced until reset");
   s_valid=0;reset_buffer(10000+ID);frame(0);drain(1);
  end
  file_id=$fopen($sformatf("TX_GRID_BUFFER_%0d.json",ID),"w");
  $fdisplay(file_id,"{\"case\":%0d,\"frame_words\":%0d,\"input_words\":%0d,\"output_words\":%0d,\"commits\":%0d,\"releases\":%0d,\"overlap_cycles\":%0d,\"input_stalls\":%0d,\"output_stalls\":%0d,\"checked_fault_code\":%0d,\"reset_purges\":%0d,\"passed\":true}",
   ID,N,input_words,output_words,commits,releases,overlap,input_stalls,output_stalls,fault_expected,reset_purges);
  $fclose(file_id);done=1;clock_on=0;
 end
 initial begin #2000000;if(!done)$fatal(1,"grid-buffer case%0d unit wall-clock bound",ID);end
endmodule
module tx_grid_buffer_units;
 wire [15:0] done;
 for(genvar k=0;k<16;k++)begin:agents tx_grid_buffer_agent #(.ID(k)) a(done[k]);end
 initial begin wait(&done);$display("RESULT PASS tx_grid_buffer_units");$finish;end
endmodule
