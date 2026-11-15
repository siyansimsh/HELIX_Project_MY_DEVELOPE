`timescale 1ns/1ps
// Two complete grids in RF-clock storage. A committed bank can drain while
// the other bank collects; no output word is visible before whole-grid commit.
// This is a new continuous-path candidate, not the shared historical P3 FIFO.
module tx_continuous_grid_buffer #(
 parameter integer FRAME_WORDS=12180,
 parameter integer COLLECT_TIMEOUT_CYCLES=1048576
)(
 input wire clk,resetn,permit,
 input wire [63:0] s_data,input wire [7:0] s_keep,
 input wire s_valid,s_last,output wire s_ready,
 output wire [63:0] m_data,output wire m_valid,m_last,input wire m_ready,
 output wire collecting,grid_commit,grid_release,
 output reg frame_fault=0,output reg [2:0] fault_code=0,
 output wire [1:0] committed_banks
);
 localparam integer COUNT_BITS=FRAME_WORDS<2?1:$clog2(FRAME_WORDS+1);
 localparam integer AGE_BITS=COLLECT_TIMEOUT_CYCLES<2?1:$clog2(COLLECT_TIMEOUT_CYCLES+1);
 (* ram_style="block" *) reg [64:0] bank0[0:FRAME_WORDS-1];
 (* ram_style="block" *) reg [64:0] bank1[0:FRAME_WORDS-1];
 reg [1:0] published=0;
 reg write_bank=0,read_bank=0;
 reg [COUNT_BITS-1:0] write_count=0,read_count=0;
 reg [AGE_BITS-1:0] collect_age=0;
 reg [64:0] output_word=0;
 reg output_valid=0;
 wire take=s_valid&&s_ready;
 wire send=m_valid&&m_ready;
 wire late=write_count!=0&&collect_age>=COLLECT_TIMEOUT_CYCLES-1;
 wire correct_last=s_last==(write_count==FRAME_WORDS-1);
 assign s_ready=resetn&&permit&&!frame_fault&&!late&&!published[write_bank];
 assign m_valid=resetn&&!frame_fault&&output_valid;
 assign m_data=output_word[63:0];
 assign m_last=output_word[64];
 assign collecting=write_count!=0;
 assign grid_commit=take&&s_keep==8'hff&&s_last&&write_count==FRAME_WORDS-1;
 assign grid_release=send&&read_count==0;
 assign committed_banks={1'b0,published[0]}+{1'b0,published[1]};

 always @(posedge clk)begin
  if(!resetn)begin
   published<=0;write_bank<=0;read_bank<=0;
   write_count<=0;read_count<=0;collect_age<=0;
   output_word<=0;output_valid<=0;frame_fault<=0;fault_code<=0;
  end else if(!frame_fault)begin
   // A total collection bound also ages producer gaps and lost permit.
   // Full committed banks do not start a new collection timeout.
   if(write_count!=0)begin
    if(late)begin frame_fault<=1;fault_code<=3;end
    else collect_age<=collect_age+1'b1;
   end
   if(take)begin
    if(write_bank==0)bank0[write_count]<={s_last,s_data};
    else bank1[write_count]<={s_last,s_data};
    if(s_keep!=8'hff)begin frame_fault<=1;fault_code<=5;write_count<=write_count+1'b1;end
    else if(!correct_last)begin
     frame_fault<=1;fault_code<=s_last?1:2;write_count<=write_count+1'b1;
    end else if(s_last)begin
     published[write_bank]<=1;write_bank<=!write_bank;
     write_count<=0;collect_age<=0;
    end else begin
     write_count<=write_count+1'b1;
     if(write_count==0)collect_age<=0;
    end
   end
   // Synchronous bank read into an elastic register. Storage is not reset;
   // published flags fence every unwritten/stale RAM word after reset.
   if(send)begin
    if(output_word[64]!=(read_count==FRAME_WORDS-1))begin
     frame_fault<=1;fault_code<=4;
    end else if(output_word[64])begin
     published[read_bank]<=0;read_bank<=!read_bank;
     read_count<=0;output_valid<=0;
    end else begin
     if(read_bank==0)output_word<=bank0[read_count+1'b1];
     else output_word<=bank1[read_count+1'b1];
     read_count<=read_count+1'b1;
    end
   end else if(!output_valid&&published[read_bank])begin
    if(read_bank==0)output_word<=bank0[0];else output_word<=bank1[0];
    read_count<=0;output_valid<=1;
   end
  end
 end
 // synthesis translate_off
 initial if(FRAME_WORDS<1||FRAME_WORDS>16384||COLLECT_TIMEOUT_CYCLES<2)
  $fatal(1,"continuous grid buffer requires explicit bounded full-grid storage");
 // synthesis translate_on
endmodule
