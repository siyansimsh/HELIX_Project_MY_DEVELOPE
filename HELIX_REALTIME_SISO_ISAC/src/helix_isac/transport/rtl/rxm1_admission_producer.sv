`timescale 1ns/1ps
// Isolated, single-clock accepted-token tap. capture_ready is diagnostic only:
// it must not be wired as a replacement for the original source's TREADY.
module rxm1_admission_producer (
 input wire clk,rf_resetn,axis_resetn,
 input wire bind_valid,input wire [63:0] bind_nonce,
 input wire input_fire,input wire [63:0] input_data,
 input wire [7:0] input_keep,input wire input_sof,input wire input_last,
 input wire input_lost,input wire [31:0] source_faults,
 // Used only by RAM write qualification; source_faults still drives all ledgers.
 input wire write_admission_fault,
 input wire [31:0] meta_flags,
 input wire [63:0] meta_tick,meta_sync_epoch,meta_cfo_epoch,meta_cpe_epoch,meta_nco_epoch,meta_clock_epoch,
 input wire [31:0] meta_tick_num,meta_tick_den,meta_tick_domain,
 output wire capture_ready,
 output reg [63:0] m_data,output reg m_valid,output reg m_last,
 output wire [7:0] m_keep,input wire m_ready,
 output reg bound,output reg [63:0] bound_nonce,epoch,issued_sequence,
 output reg [31:0] faults,last_source_faults,
 output reg [63:0] last_fault_epoch,last_aborted_epoch,last_aborted_sequence,
 output reg [63:0] last_rejected_epoch,last_rejected_sequence,
 output reg sent_valid,output reg [63:0] sent_epoch,sent_sequence
);
 localparam [63:0] MAX64=64'hffffffffffffffff;
 localparam integer GRID_WORDS=12180;
 localparam [31:0] F_OVERFLOW=1,F_FRAME=2,F_META=4,F_BIND=8,F_SEQUENCE=16,
   F_EPOCH=32,F_AXIS_RESET=64,F_SOURCE=128,F_RESET_CAPTURE=256;
 localparam [1:0] FREE=0,CAPTURE=1,READY=2,SEND=3;
 localparam [1:0] IDLE=0,HEADER=1,PAYLOAD=2,DRAIN=3;
 (* ram_style="block" *) reg [63:0] memory [0:24359];
 reg [1:0] bank_state [0:1];
 reg [1023:0] bank_context [0:1];
 reg capturing=0,capture_bank=0,send_bank=0;
 reg [13:0] capture_word=0,send_word=0;
 reg [10:0] packet_word=0;
 reg [3:0] packet_index=0;
 reg [4:0] header_word=0;
 reg [1:0] send_state=IDLE;
 reg rf_in_reset=0,axis_ever_up=0;
 reg [31:0] new_faults;
 wire can_load=!m_valid || m_ready;
 wire freeing=axis_resetn && send_state==DRAIN && can_load;
 wire free0=bank_state[0]==FREE || (freeing && !send_bank);
 wire free1=bank_state[1]==FREE || (freeing && send_bank);
 wire selected_free=free0 ? 1'b0:1'b1;
 wire ready0=bank_state[0]==READY,ready1=bank_state[1]==READY;
 wire [63:0] epoch0=bank_context[0][24*8+:64],epoch1=bank_context[1][24*8+:64];
 wire [63:0] seq0=bank_context[0][32*8+:64],seq1=bank_context[1][32*8+:64];
 wire selected_ready=ready0 && (!ready1 || epoch0<epoch1 || (epoch0==epoch1 && seq0<seq1)) ? 1'b0:1'b1;
 wire meta_ok=(meta_flags & 32'hffffffe0)==0 &&
  (meta_flags[0] ? (meta_clock_epoch!=0 && meta_tick_num!=0 && meta_tick_den!=0 && meta_tick_domain==1):
   (meta_tick==0 && meta_clock_epoch==0 && meta_tick_num==0 && meta_tick_den==0 && meta_tick_domain==0)) &&
  (meta_flags[1]==(meta_sync_epoch!=0)) && (meta_flags[2]==(meta_cfo_epoch!=0)) &&
  (meta_flags[3]==(meta_cpe_epoch!=0)) && (meta_flags[4]==(meta_nco_epoch!=0));
 wire invalid_binding=bind_valid && ((!bound && (rf_resetn || bind_nonce==0)) || (bound && bind_nonce!=bound_nonce));
 wire valid_start=input_sof && !capturing && (free0 || free1) && bound && epoch!=0 &&
  meta_ok && input_keep==8'hff && !input_last && issued_sequence!=MAX64;
 wire valid_continuation=!input_sof && capturing && input_keep==8'hff && input_last==(capture_word==GRID_WORDS-1);
 wire ram_write=axis_resetn && rf_resetn && faults==0 && !invalid_binding && !input_lost && !write_admission_fault && input_fire && (valid_start || valid_continuation);
 wire [14:0] write_address=input_sof ? (selected_free ? 15'd12180:15'd0):((capture_bank ? 15'd12180:15'd0)+capture_word);
 wire ram_read=axis_resetn && can_load && ((send_state==HEADER && header_word==15) ||
  (send_state==PAYLOAD && packet_word<(packet_index==11 ? 915:1023)));
 wire [14:0] read_address=(send_bank ? 15'd12180:15'd0)+send_word+(send_state==PAYLOAD ? 15'd1:15'd0);
 reg [63:0] ram_data;
 // Dedicated synchronous ports; no array reset and no combinational RAM read.
 always @(posedge clk)if(ram_write)memory[write_address]<=input_data;
 always @(posedge clk)if(ram_read)ram_data<=memory[read_address];
 assign capture_ready=axis_resetn && rf_resetn && bound && epoch!=0 && faults==0 && !capturing && (free0 || free1);
 assign m_keep=8'hff;
 initial begin
  bank_state[0]=FREE;bank_state[1]=FREE;bank_context[0]=0;bank_context[1]=0;
  bound=0;bound_nonce=0;epoch=0;issued_sequence=0;faults=0;last_source_faults=0;
  last_fault_epoch=0;last_aborted_epoch=0;last_aborted_sequence=0;
  last_rejected_epoch=0;last_rejected_sequence=0;
  m_data=0;m_valid=0;m_last=0;sent_valid=0;sent_epoch=0;sent_sequence=0;
 end
 function automatic [1023:0] first_context(input [63:0] sequence_number);
  reg [1023:0] v;
  begin
   v=0;v[0+:32]=32'h31585248;v[4*8+:16]=1;v[6*8+:16]=128;
   v[8*8+:32]=meta_flags;v[12*8+:32]=1;
   v[16*8+:64]=bound_nonce;v[24*8+:64]=epoch;v[32*8+:64]=sequence_number;
   v[40*8+:64]=meta_tick;v[48*8+:64]=meta_sync_epoch;v[56*8+:64]=meta_cfo_epoch;
   v[64*8+:64]=meta_cpe_epoch;v[72*8+:64]=meta_nco_epoch;v[80*8+:64]=meta_clock_epoch;
   v[88*8+:32]=meta_tick_num;v[92*8+:32]=meta_tick_den;
   v[96*8+:32]=97440;v[108*8+:16]=12;v[110*8+:16]=1;v[112*8+:32]=meta_tick_domain;
   first_context=v;
  end
 endfunction
 function automatic [63:0] header_data(input [1023:0] context_words,input [3:0] packet_number,input [4:0] word_number);
  reg [1023:0] v;
  begin
   v=context_words;v[100*8+:32]={15'd0,packet_number,13'd0};
   v[104*8+:16]=packet_number==11 ? 16'd7328:16'd8192;
   v[106*8+:16]={12'd0,packet_number};header_data=v[word_number*64+:64];
  end
 endfunction
 always @(posedge clk) begin
  new_faults=0;sent_valid<=0;
  if(bind_valid)begin
   if(!bound && !rf_resetn && bind_nonce!=0)begin bound<=1;bound_nonce<=bind_nonce;end
   else if(!bound || bind_nonce!=bound_nonce)new_faults=new_faults | F_BIND;
  end
  if(!rf_resetn)begin
   if(!rf_in_reset)begin
    if(epoch==MAX64)new_faults=new_faults | F_EPOCH;
    else epoch<=epoch+1'b1;
   end
   rf_in_reset<=1;issued_sequence<=0;
  end else rf_in_reset<=0;
  if(!axis_resetn)begin
   if(axis_ever_up)new_faults=new_faults | F_AXIS_RESET;
   bank_state[0]<=FREE;bank_state[1]<=FREE;capturing<=0;
   if(capturing)begin last_aborted_epoch<=bank_context[capture_bank][24*8+:64];last_aborted_sequence<=bank_context[capture_bank][32*8+:64];end
   m_valid<=0;m_last<=0;send_state<=IDLE;
  end else begin
   axis_ever_up<=1;
   // Only fully captured banks enter this elastic output stage. Faults prevent
   // new capture; previously committed banks remain immutable and may drain.
   if(can_load)begin
    case(send_state)
     IDLE:begin
      m_valid<=0;m_last<=0;
      if(ready0 || ready1)begin
       send_bank<=selected_ready;bank_state[selected_ready]<=SEND;
       packet_index<=0;send_word<=0;packet_word<=0;header_word<=1;send_state<=HEADER;
       m_data<=header_data(bank_context[selected_ready],0,0);m_valid<=1;
      end
     end
     HEADER:begin
      m_data<=header_data(bank_context[send_bank],packet_index,header_word);m_valid<=1;m_last<=0;
      if(header_word==15)begin send_state<=PAYLOAD;packet_word<=0;end
      else header_word<=header_word+1'b1;
     end
     PAYLOAD:begin
      m_data<=ram_data;m_valid<=1;
      m_last<=packet_word==(packet_index==11 ? 915:1023);
      send_word<=send_word+1'b1;
      if(packet_word==(packet_index==11 ? 915:1023))begin
       if(packet_index==11)send_state<=DRAIN;
       else begin packet_index<=packet_index+1'b1;header_word<=0;send_state<=HEADER;end
      end else packet_word<=packet_word+1'b1;
     end
     DRAIN:begin
      // The final payload beat has just handshaken; a bank cannot be reused
      // while that beat is stalled in the output register.
      bank_state[send_bank]<=FREE;m_valid<=0;m_last<=0;send_state<=IDLE;
      sent_valid<=1;sent_epoch<=bank_context[send_bank][24*8+:64];sent_sequence<=bank_context[send_bank][32*8+:64];
     end
    endcase
   end
   if(input_lost || source_faults!=0)begin
    new_faults=new_faults | (input_lost ? F_OVERFLOW:0) | (source_faults!=0 ? F_SOURCE:0);
    if(source_faults!=0)last_source_faults<=last_source_faults | source_faults;
   end
   if(!rf_resetn || faults!=0 || new_faults!=0)begin
    if(capturing)begin
     bank_state[capture_bank]<=FREE;capturing<=0;
     last_aborted_epoch<=bank_context[capture_bank][24*8+:64];last_aborted_sequence<=bank_context[capture_bank][32*8+:64];
     if(!rf_resetn)new_faults=new_faults | F_RESET_CAPTURE;
    end
   end else if(input_fire)begin
    if(input_sof)begin
     if(issued_sequence==MAX64)new_faults=new_faults | F_SEQUENCE;
     else issued_sequence<=issued_sequence+1'b1;
     if(capturing)begin
      new_faults=new_faults | F_FRAME;bank_state[capture_bank]<=FREE;capturing<=0;
      last_aborted_epoch<=bank_context[capture_bank][24*8+:64];last_aborted_sequence<=bank_context[capture_bank][32*8+:64];
     end else if(!bound || epoch==0)new_faults=new_faults | F_BIND;
     else if(!free0 && !free1)new_faults=new_faults | F_OVERFLOW;
     else if(!meta_ok)new_faults=new_faults | F_META;
     else if(input_keep!=8'hff || input_last)new_faults=new_faults | F_FRAME;
     else if(issued_sequence!=MAX64)begin
      bank_context[selected_free]<=first_context(issued_sequence+1'b1);bank_state[selected_free]<=CAPTURE;
      capture_bank<=selected_free;capture_word<=1;capturing<=1;
     end
     if(new_faults!=0)begin last_rejected_epoch<=epoch;last_rejected_sequence<=issued_sequence==MAX64 ? MAX64:issued_sequence+1'b1;end
    end else if(!capturing)new_faults=new_faults | F_FRAME;
    else if(input_keep!=8'hff || input_last!=(capture_word==GRID_WORDS-1))begin
     new_faults=new_faults | F_FRAME;bank_state[capture_bank]<=FREE;capturing<=0;
     last_aborted_epoch<=bank_context[capture_bank][24*8+:64];last_aborted_sequence<=bank_context[capture_bank][32*8+:64];
    end else begin
     if(capture_word==GRID_WORDS-1)begin bank_state[capture_bank]<=READY;capturing<=0;end
     else capture_word<=capture_word+1'b1;
    end
   end
  end
  faults<=faults | new_faults;
  if(new_faults!=0)last_fault_epoch<=epoch;
 end
endmodule
