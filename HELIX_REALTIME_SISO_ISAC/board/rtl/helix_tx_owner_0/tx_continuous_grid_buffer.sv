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
 output wire bank_write, bank_final_slot, bank_commit_receipt,
 output wire seal_valid,seal_bank,
 input wire publish_valid,publish_bank,
 output wire [1:0] committed_banks
);
 localparam integer COUNT_BITS=FRAME_WORDS<2?1:$clog2(FRAME_WORDS+1);
 localparam integer ADDRESS_BITS=FRAME_WORDS<2?1:$clog2(FRAME_WORDS);
 localparam integer AGE_BITS=COLLECT_TIMEOUT_CYCLES<2?1:$clog2(COLLECT_TIMEOUT_CYCLES+1);
 reg [1:0] published=0,sealed=0;
 reg write_bank=0,read_bank=0;
 reg [COUNT_BITS-1:0] write_count=0,read_count=0;
 reg [COUNT_BITS-1:0] reads_issued=0;
 reg [AGE_BITS-1:0] collect_age=0;
 wire [64:0] bank0_output,bank1_output;
 // One reserved BRAM response and one published output form an elastic read pipeline.
 reg response_valid=0,response_bank=0,response_is_head=0;
 reg selected_output_bank=0,output_word_loaded=0;
 wire [64:0] output_word=output_word_loaded ?
     (selected_output_bank ? bank1_output : bank0_output) : 65'd0;
 reg output_is_head=0;
 reg output_valid=0;
 wire take=s_valid&&s_ready;
 wire [1:0] write_enable = {take && write_bank, take && !write_bank};
 assign bank_write = |write_enable;
 assign bank_final_slot = write_count==FRAME_WORDS-1;
 // Use the actual BRAM write enables and record the legal terminal transfer on that edge.
 reg committed_write=1'b0;
 always @(posedge clk)
  committed_write <= grid_commit;
 assign bank_commit_receipt=committed_write;
 wire send=m_valid&&m_ready;
 wire late=write_count!=0&&collect_age>=COLLECT_TIMEOUT_CYCLES-1;
 wire correct_last=s_last==(write_count==FRAME_WORDS-1);
 wire output_space=!output_valid||send;
 wire capture_response=resetn&&!frame_fault&&output_space&&response_valid;
 wire issue_read=resetn&&!frame_fault&&published[read_bank]&&(reads_issued!=FRAME_WORDS)&&
                 (!response_valid||output_space);
 wire [ADDRESS_BITS-1:0] memory_read_address=ADDRESS_BITS'(reads_issued);
 wire [ADDRESS_BITS-1:0] memory_write_address=ADDRESS_BITS'(write_count);

 // Preserve each bank's cascade lanes, and capture its response before the bank mux.
 wire [64:0] write_word={s_last,s_data};
 for(genvar lane=0;lane<4;lane++)begin: ram_lane
  localparam integer LOW = lane==0 ? 0 : lane==1 ? 36 : lane==2 ? 54 : 63;
  localparam integer WIDTH = lane==0 ? 36 : lane==1 ? 18 : lane==2 ? 9 : 2;
  (* ram_style="block" *) reg [WIDTH-1:0] bank0[0:FRAME_WORDS-1];
  (* ram_style="block" *) reg [WIDTH-1:0] bank1[0:FRAME_WORDS-1];
  reg [WIDTH-1:0] bank0_word,bank1_word;
  (* keep = "true" *) reg [WIDTH-1:0] bank0_captured,bank1_captured;
  always @(posedge clk) begin
   if(write_enable[0]) bank0[memory_write_address]<=write_word[LOW+:WIDTH];
   if(issue_read&&!read_bank) bank0_word<=bank0[memory_read_address];
   if(capture_response&&!response_bank) bank0_captured<=bank0_word;
  end
  always @(posedge clk) begin
   if(write_enable[1]) bank1[memory_write_address]<=write_word[LOW+:WIDTH];
   if(issue_read&&read_bank) bank1_word<=bank1[memory_read_address];
   if(capture_response&&response_bank) bank1_captured<=bank1_word;
  end
  assign bank0_output[LOW+:WIDTH]=bank0_captured;
  assign bank1_output[LOW+:WIDTH]=bank1_captured;
 end
 assign s_ready=resetn&&permit&&!frame_fault&&!late&&!published[write_bank]&&!sealed[write_bank];
 assign m_valid=resetn&&!frame_fault&&output_valid;
 assign m_data=output_word[63:0];
 assign m_last=output_word[64];
 assign collecting=write_count!=0;
 assign seal_valid=bank_write&&s_keep==8'hff&&s_last&&bank_final_slot;
 assign seal_bank=write_bank;
 assign grid_commit=resetn&&permit&&!frame_fault&&publish_valid&&sealed[publish_bank];
 assign grid_release=send&&output_is_head;
 assign committed_banks={1'b0,published[0]}+{1'b0,published[1]};

 always @(posedge clk)begin
  if(!resetn)begin
   published<=0;sealed<=0;write_bank<=0;read_bank<=0;
   write_count<=0;read_count<=0;reads_issued<=0;collect_age<=0;
   response_valid<=0;response_bank<=0;response_is_head<=0;
   selected_output_bank<=0;output_word_loaded<=0;output_is_head<=0;output_valid<=0;frame_fault<=0;fault_code<=0;
  end else if(!frame_fault)begin
   if(capture_response||issue_read)response_valid<=issue_read;
   if(issue_read)begin
    response_bank<=read_bank;response_is_head<=reads_issued==0;
    reads_issued<=reads_issued+1'b1;
   end
   if(output_space)output_valid<=response_valid;
   if(capture_response)begin
    selected_output_bank<=response_bank;output_word_loaded<=1;output_is_head<=response_is_head;
   end
   // A total collection bound also ages producer gaps and lost permit.
   // Full committed banks do not start a new collection timeout.
   if(write_count!=0)begin
    if(late)begin frame_fault<=1;fault_code<=3;end
    else collect_age<=collect_age+1'b1;
   end
   if(take)begin
    if(s_keep!=8'hff)begin frame_fault<=1;fault_code<=5;write_count<=write_count+1'b1;end
    else if(!correct_last)begin
     frame_fault<=1;fault_code<=s_last?1:2;write_count<=write_count+1'b1;
    end else if(s_last)begin
     sealed[write_bank]<=1;write_bank<=!write_bank;
     write_count<=0;collect_age<=0;
    end else begin
     write_count<=write_count+1'b1;
     if(write_count==0)collect_age<=0;
    end
   end
   if(grid_commit)begin
    sealed[publish_bank]<=0;published[publish_bank]<=1;
   end
   // Retirement belongs to the actual outgoing handshake. Until its LAST,
   // publication owns both read slots and keeps the memory bank unwritable.
   if(send)begin
    if(output_word[64]!=(read_count==FRAME_WORDS-1))begin
     frame_fault<=1;fault_code<=4;
    end else if(output_word[64])begin
     published[read_bank]<=0;read_bank<=!read_bank;
     read_count<=0;reads_issued<=0;
    end else begin
     read_count<=read_count+1'b1;
    end
   end
  end
 end
 // synthesis translate_off
 initial if(FRAME_WORDS<1||FRAME_WORDS>16384||COLLECT_TIMEOUT_CYCLES<2)
  $fatal(1,"continuous grid buffer requires explicit bounded full-grid storage");
 // synthesis translate_on
endmodule
