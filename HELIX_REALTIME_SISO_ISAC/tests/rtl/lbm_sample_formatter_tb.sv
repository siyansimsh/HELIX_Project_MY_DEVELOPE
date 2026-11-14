`timescale 1ns/1ps
module lbm_sample_formatter_tb;
 reg clk=0;always #5 clk=~clk;
 reg resetn=0,fifo_resetn=1,run=0,cfg_valid=0;reg [31:0] cfg_control=0,cfg_storage_bytes=0;
 wire cfg_ready,configured;reg [255:0] s_data=0;reg [31:0] s_keep=0;reg s_last=0,s_valid=0;wire s_ready;
 wire [63:0] m_data;wire [7:0] m_keep;wire m_last,m_valid,trigger;reg m_ready=0;wire [3:0] faults;wire stopped,wait_input;
 wire [63:0] vector_count,sample_count,frame_count,dma_last_count;
 lbm_sample_formatter dut(.*);
 reg [31:0] spec[0:2];reg [255:0] input_words[0:8191];reg [63:0] expected[0:32767];
 integer current=0,groups=0,pairs=0,sent=0,received=0,cycles=0,fd,scan,limit,i,j;reg active=0,accepted=0,held=0;
 reg [72:0] held_word;reg [31:0] keep_mask;
 task check(input bit ok,input string what);if(!ok)$fatal(1,"sample case%0d %s cycle%0d sent%0d out%0d faults%h",current,what,cycles,sent,received,faults);endtask
 task reset_case;begin
  active=0;resetn=0;run=0;fifo_resetn=1;cfg_valid=0;s_valid=0;m_ready=0;accepted=0;held=0;
  repeat(4)@(negedge clk);resetn=1;repeat(2)@(negedge clk);
 end endtask
 task configure(input [31:0] ctrl,input [31:0] bytes);begin
  check(cfg_ready,"fresh configuration ready");cfg_control=ctrl;cfg_storage_bytes=bytes;cfg_valid=1;
  @(negedge clk);cfg_valid=0;
 end endtask
 always @(posedge clk)begin
  accepted=s_valid && s_ready;
  if(active)begin
   cycles=cycles+1;
   if(held)check(m_valid && {m_last,m_keep,m_data}===held_word,"output stable under backpressure");
   held=m_valid && !m_ready;held_word={m_last,m_keep,m_data};
   if(accepted)sent=sent+1;
   if(m_valid && m_ready)begin
    check(m_keep==255 && m_data===expected[received%pairs],"signed lane/output bytes");
    check(m_last==(received%pairs==pairs-1),"payload TLAST independent of DMA TLAST");
    check(trigger==(received%pairs==0),"trigger aligned with accepted first pair");
    $fdisplay(fd,"%016h %02h %1h %1h",m_data,m_keep,m_last,trigger);received=received+1;
   end
   check(!faults,"positive case remains healthy");
  end
 end
 always @(negedge clk)if(active)begin
  m_ready=cycles%7!=0 && cycles%11!=1;
  if(!s_valid || accepted)begin
   if(sent<2*groups && cycles%5!=2)begin
    s_data=input_words[sent%groups];s_keep=32'hffffffff;
    // Only last-vector active I/Q bytes need to be known for partial payload.
    if(sent%groups==groups-1)begin
     case(cfg_control[18:17])
      0:s_keep=32'hf000f000;
      1:s_keep=32'hff00ff00;
      2:s_keep=32'hfff0fff0;
      default:s_keep=32'hffffffff;
     endcase
     for(j=0;j<32;j=j+1)if(!s_keep[j])s_data[j*8+:8]=8'hxx;
    end
    s_last=sent%17==3 || sent%groups==groups-1;s_valid=1;
   end else s_valid=0;
  end
 end
 initial begin
  for(current=0;current<10;current=current+1)begin
   reset_case();$readmemh($sformatf("FORMAT_SPEC_%0d.hex",current),spec);
   groups=spec[1]/32;pairs=spec[2]/2;
   $readmemh($sformatf("FORMAT_INPUT_%0d.hex",current),input_words,0,groups-1);
   $readmemh($sformatf("FORMAT_EXPECTED_%0d.hex",current),expected,0,pairs-1);
   configure(spec[0],spec[1]);check(configured && !faults,"valid profile accepted");
   sent=0;received=0;cycles=0;held=0;accepted=0;fd=$fopen($sformatf("FORMAT_OUTPUT_%0d.tsv",current),"w");run=1;active=1;
   limit=20*pairs+1000;
   while(received<2*pairs && cycles<limit)@(negedge clk);
   active=0;s_valid=0;m_ready=0;held=0;
   check(received==2*pairs && sent==2*groups && sample_count==4*pairs && frame_count==2,"exact two payload frames");$fclose(fd);
   fd=$fopen($sformatf("FORMAT_UNIT_%0d.json",current),"w");
   $fdisplay(fd,"{\"case\":%0d,\"vectors\":%0d,\"pairs\":%0d,\"samples\":%0d,\"frames\":%0d,\"faults\":%0d}",current,sent,received,sample_count,frame_count,faults);$fclose(fd);
  end
  for(i=0;i<6;i=i+1)begin
   current=10+i;reset_case();case(i)
    0:configure(0,32);
    1:configure(32'h10001,32);
    2:configure(32'h80001,32);
    3:configure(32'h60001,16);
    4:configure(32'h60002,32);
    5:configure(32'h62001,262176);
   endcase
   run=1;repeat(4)@(negedge clk);check(faults[0] && !configured && !m_valid && !s_ready,"invalid configuration fails closed");
  end
  current=16;reset_case();configure(32'h60001,32);run=1;s_data=0;s_keep=32'h0000ffff;s_valid=1;
  @(negedge clk);s_valid=0;repeat(2)@(negedge clk);check(faults[1] && sample_count==0 && !m_valid,"missing I/Q KEEP fails before output");
  current=17;reset_case();configure(32'h60001,32);run=1;s_data=0;s_keep='1;s_valid=1;
  @(negedge clk);s_valid=0;check(m_valid,"held pair available");run=0;
  repeat(2)@(negedge clk);run=1;repeat(4)@(negedge clk);check(stopped && faults[2] && !m_valid && frame_count==0,"cancelled held beat cannot warm restart");
  current=18;reset_case();configure(32'h60001,32);run=1;s_data=0;s_keep='1;s_valid=1;m_ready=1;
  @(negedge clk);s_valid=0;@(negedge clk);m_ready=0;fifo_resetn=0;
  repeat(2)@(negedge clk);fifo_resetn=1;repeat(3)@(negedge clk);check(configured && stopped && faults[2] && sample_count==2 && frame_count==0 && !m_valid,"data reset retains profile but fences active frame");
  fd=$fopen("FORMAT_NEGATIVE.json","w");$fdisplay(fd,"{\"configuration_rejections\":6,\"bad_keep\":1,\"cancel_held\":1,\"reset_mid_frame\":1}");$fclose(fd);
  $display("RESULT PASS lbm_sample_formatter_tb signed lanes/lengths/KEEP/stalls/two epochs and nine negative cases");$finish;
 end
endmodule
