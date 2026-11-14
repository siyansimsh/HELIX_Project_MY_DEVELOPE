`timescale 1ns/1ps
// Two packet slots, one held incoming header, one registered output word.
// No consumer VALID before accepted LAST and whole-frame validation.
// Reset invalidates the configuration lifetime, never silently rearms it.
module ps_bulk_packet_store #(
 parameter integer MAX_BYTES=8192,ALLOW_PARTIAL_LAST=1,FATAL_ON_REJECT=0,
 parameter [31:0] IDLE_CYCLES=1048576,DRAIN_WORD_LIMIT=8192
)(
 input wire clk,resetn,header_valid,input wire [15:0] udp_length,
 input wire [63:0] s_data,input wire [7:0] s_keep,input wire s_valid,s_last,s_user,output wire s_ready,
 output wire [63:0] m_data,output wire [7:0] m_keep,output wire m_valid,m_last,
 output wire [15:0] m_length,input wire m_ready,
 output reg [63:0] admitted,completed,rejected,
 output reg [31:0] packet_errors,fatal_faults,output wire fatal,
 output wire [1:0] queued,output wire collecting
);
 localparam WORDS=(MAX_BYTES+7)/8,WB=$clog2(WORDS+1);
 localparam [31:0] E_USER=1,E_KEEP=2,E_LENGTH=4,E_SIZE=8,E_ALIGN=16,
  F_HEADER=32,F_IDLE=64,F_RESET=128,F_COUNT=256,F_WORD=512;
 localparam [63:0] MAX64=64'hffffffffffffffff;
 (* ram_style="block" *) reg [71:0] data_mem[0:2*WORDS-1];
 reg [WB-1:0] packet_words[0:1];reg [15:0] packet_bytes[0:1];
 reg [1:0] published=0;reg write_slot=0,read_slot=0;
 reg have_header=0,filling=0,draining=0;
 reg [15:0] expected_bytes=0,received_bytes=0;reg [WB-1:0] stored_words=0;
 reg [31:0] current_errors=0,idle_age=0,received_words=0,events;
 reg armed=0,reset_event=0;
 always @(posedge clk)if(resetn)armed<=1;
 always @(posedge clk or negedge resetn)
  if(!resetn)reset_event<=1;else if(!armed)reset_event<=0;
 assign fatal=(fatal_faults!=0) || (armed && reset_event);
 wire enabled=resetn && !fatal;
 assign s_ready=enabled && have_header && (filling || draining);
 assign queued={1'b0,published[0]}+{1'b0,published[1]};
 assign collecting=have_header;
 reg out_valid=0,out_last=0;reg [71:0] out_word;
 reg [WB-1:0] out_position=0;
 assign m_valid=enabled && out_valid;assign m_last=out_last;
 assign m_data=out_word[63:0];assign m_keep=out_word[71:64];
 assign m_length=packet_bytes[read_slot];
 function automatic [3:0] byte_count(input [7:0] keep);
  integer b;begin byte_count=0;for(b=0;b<8;b=b+1)byte_count=byte_count+keep[b];end
 endfunction
 reg [31:0] beat_errors,header_errors;reg [16:0] total_bytes;
 localparam ADDR_BITS=$clog2(2*WORDS);
 wire load_next=out_valid && m_ready && !out_last;
 wire load_first=!out_valid && published[read_slot];
 wire [WB-1:0] next_position=out_position+1'b1;
 wire [ADDR_BITS-1:0] read_address=load_next?{read_slot,next_position[ADDR_BITS-2:0]}:{read_slot,{(ADDR_BITS-1){1'b0}}};
 wire [ADDR_BITS-1:0] write_address={write_slot,stored_words[ADDR_BITS-2:0]};
 wire write_enable=enabled && s_valid && s_ready && filling && beat_errors==0;
 // One memory write port, one synchronous read port, no output-data reset.
 // VALID remains initialized low; data is never visible before accepted LAST.
 always @(posedge clk)begin
  if(write_enable)data_mem[write_address]<={s_keep,s_data};
  if(enabled && (load_next || load_first))out_word<=data_mem[read_address];
 end
 initial begin admitted=0;completed=0;rejected=0;packet_errors=0;fatal_faults=0;end

 always @* begin
  header_errors=0;
  if(udp_length<=8)header_errors=header_errors|E_LENGTH;
  else if(udp_length-8>MAX_BYTES)header_errors=header_errors|E_SIZE;
  if(!ALLOW_PARTIAL_LAST && udp_length[2:0]!=0)header_errors=header_errors|E_ALIGN;
  total_bytes={1'b0,received_bytes}+byte_count(s_keep);
  beat_errors=current_errors;
  if(s_user)beat_errors=beat_errors|E_USER;
  if(s_keep==0 || (!s_last && s_keep!=8'hff) || (s_last && (s_keep&(s_keep+8'd1))!=0))beat_errors=beat_errors|E_KEEP;
  if(!ALLOW_PARTIAL_LAST && s_keep!=8'hff)beat_errors=beat_errors|E_ALIGN;
  if(total_bytes>MAX_BYTES || (!draining && stored_words>=WORDS))beat_errors=beat_errors|E_SIZE;
  if(total_bytes>expected_bytes || (s_last && total_bytes!=expected_bytes))beat_errors=beat_errors|E_LENGTH;
 end
 initial if(WORDS<2 || (WORDS&(WORDS-1))!=0 || MAX_BYTES<1 || MAX_BYTES>65527 || IDLE_CYCLES<2 || DRAIN_WORD_LIMIT<WORDS)$fatal(1,"explicit frame admission geometry required");
 always @(posedge clk)begin
  events=0;
  if(armed && reset_event)events=events|F_RESET;
  if(enabled)begin
   // An upstream header may wait here even when both published slots are full.
   // Its payload remains backpressured; output stalls do not age that wait.
   if(header_valid)begin
    if(have_header)events=events|F_HEADER;
    else begin
     have_header<=1;expected_bytes<=udp_length-8;received_bytes<=0;received_words<=0;stored_words<=0;idle_age<=0;
     current_errors<=header_errors;draining<=header_errors!=0;filling<=0;
    end
   end
   if(have_header && !filling && !draining && !published[write_slot])begin filling<=1;stored_words<=0;received_bytes<=0;end
   if(s_valid && s_ready)begin
    received_words<=received_words+1'b1;
    if(received_words==DRAIN_WORD_LIMIT-1 && !s_last)events=events|F_WORD;
    idle_age<=0;current_errors<=beat_errors;
    if(total_bytes>65535)received_bytes<=16'hffff;else received_bytes<=total_bytes[15:0];
    if(filling && beat_errors==0)begin
     stored_words<=stored_words+1'b1;
    end
    if(beat_errors!=0)begin draining<=1;filling<=0;end
    if(s_last)begin
     have_header<=0;filling<=0;draining<=0;
     if(beat_errors!=0)begin
      packet_errors<=packet_errors|beat_errors;
      if(rejected==MAX64)events=events|F_COUNT;
      else rejected<=rejected+1'b1;
      if(FATAL_ON_REJECT)events=events|beat_errors;
     end else if(admitted==MAX64)events=events|F_COUNT;
     else begin
      packet_words[write_slot]<=stored_words+1'b1;packet_bytes[write_slot]<=total_bytes[15:0];
      published[write_slot]<=1;write_slot<=!write_slot;admitted<=admitted+1'b1;
     end
    end
   end else if(have_header && s_ready && !s_valid)begin
    if(idle_age==IDLE_CYCLES-1)events=events|F_IDLE;
    else idle_age<=idle_age+1'b1;
   end
   // Synchronous RAM read into an elastic output register; payload/KEEP/LAST
   // and the committed byte length remain stable during consumer backpressure.
   if(out_valid && m_ready)begin
    if(out_last)begin
     out_valid<=0;out_position<=0;published[read_slot]<=0;read_slot<=!read_slot;
     if(completed==MAX64)events=events|F_COUNT;
     else completed<=completed+1'b1;
    end else begin
     out_position<=out_position+1'b1;
     out_last<=(out_position+1'b1==packet_words[read_slot]-1'b1);
    end
   end else if(!out_valid && published[read_slot])begin
    out_last<=packet_words[read_slot]==1;out_position<=0;out_valid<=1;
   end
  end
  fatal_faults<=fatal_faults|events;
 end
endmodule
