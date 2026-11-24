`timescale 1ns/1ps
// Isolated, single-clock accepted-token tap. capture_ready is diagnostic only:
// it must not be wired as a replacement for the original source's TREADY.
module rxm1_pfs_producer_001 (
 input wire clk,rf_resetn,axis_resetn,
 input wire bind_valid,input wire [63:0] bind_nonce,
 input wire input_fire,input_offer,input wire [63:0] input_data,
 input wire [7:0] input_keep,input wire input_sof,input wire input_last,
 input wire input_lost,input wire [31:0] source_faults,
 // Used only by RAM write qualification; source_faults still drives all ledgers.
 input wire write_admission_fault,
 output wire rx_commit_last_rf,accepted_sof_rf,recorded_sof_rf,recorded_last_rf,
 input wire transport_lifetime_open,
 output wire publication_valid,publication_bank,
 output wire [191:0] publication_identity,
 input wire resolution_valid,resolution_allow,resolution_bank,
 input wire [191:0] resolution_identity,
 input wire [31:0] meta_flags,
 input wire [63:0] meta_tick,meta_sync_epoch,meta_cfo_epoch,meta_cpe_epoch,meta_nco_epoch,meta_clock_epoch,
 input wire [31:0] meta_tick_num,meta_tick_den,meta_tick_domain,
 output wire capture_ready,
 output reg [63:0] m_data,output reg m_valid,output reg m_last,
 output wire [7:0] m_keep,input wire m_ready,
 output reg bound,output reg [63:0] bound_nonce,epoch,output wire [63:0] issued_sequence,
 output wire [63:0] next_idle_sequence,output wire sequence_full,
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
 localparam integer SEGMENT_ADDRESS_BITS=11;
 localparam integer SEGMENT_WORDS=1<<SEGMENT_ADDRESS_BITS;
 localparam integer RAM_WORDS=2*GRID_WORDS;
 localparam integer SEGMENT_COUNT=(RAM_WORDS+SEGMENT_WORDS-1)/SEGMENT_WORDS;
 wire [1:0] bank_state [0:1];
 reg [1023:0] bank_context [0:1];
 reg capturing=0,capture_bank=0,send_bank=0;
 reg [13:0] capture_word=0,send_word=0;
 reg capture_advance_pending=0,capture_sof_sample=0;
 // This is the index in effect immediately after the accepted edge.
 // Retirement may lag it by one cycle; consecutive accepts use the
 // forwarded index and cannot advance twice on one beat.
 wire [13:0] active_capture_word=capture_advance_pending
     ? (capture_sof_sample ? 14'd1 : capture_word+14'd1) : capture_word;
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
 // READY is private until CTRL grants the frozen identity. One grant
 // waits locally while the current bank drains; approval never rereads RAM.
 reg publication_granted=0,granted_bank=0;
 wire resolution_matches=bank_state[resolution_bank]==READY &&
   bank_context[resolution_bank][16*8+:192]==resolution_identity;
 assign publication_valid=axis_resetn && transport_lifetime_open && (ready0 || ready1) && !publication_granted;
 assign publication_bank=selected_ready;
 assign publication_identity=bank_context[selected_ready][16*8+:192];
 wire meta_ok=(meta_flags & 32'hffffffe0)==0 &&
  (meta_flags[0] ? (meta_clock_epoch!=0 && meta_tick_num!=0 && meta_tick_den!=0 && meta_tick_domain==1):
   (meta_tick==0 && meta_clock_epoch==0 && meta_tick_num==0 && meta_tick_den==0 && meta_tick_domain==0)) &&
  (meta_flags[1]==(meta_sync_epoch!=0)) && (meta_flags[2]==(meta_cfo_epoch!=0)) &&
  (meta_flags[3]==(meta_cpe_epoch!=0)) && (meta_flags[4]==(meta_nco_epoch!=0));
 wire invalid_binding=bind_valid && ((!bound && (rf_resetn || bind_nonce==0)) || (bound && bind_nonce!=bound_nonce));
 // Retire only admitted SOF attempts. Rejected bank/format attempts still
 // consume a number, while input or binding faults ahead of admission do not.
 reg [63:0] sequence_retired=0,sequence_ahead=64'd1;
 reg issue_pending=0;
 wire [63:0] ahead_increment=sequence_ahead+64'd1;
 assign sequence_full=(&sequence_retired[63:1]) && (sequence_retired[0] || issue_pending);
 assign issued_sequence=issue_pending ? sequence_ahead:sequence_retired;
 assign next_idle_sequence=sequence_ahead;
 wire [63:0] attempt_sequence=sequence_full ? MAX64 : (issue_pending ? ahead_increment:sequence_ahead);
 wire issue_attempt=axis_resetn && rf_resetn && faults==0 && !invalid_binding &&
   !input_lost && source_faults==0 && input_fire && input_sof;
 always @(posedge clk)begin
  if(!rf_resetn)begin sequence_retired<=0;sequence_ahead<=1;issue_pending<=0;end
  else begin
   if(issue_pending)begin
    sequence_retired<=sequence_ahead;
    sequence_ahead<=ahead_increment;
   end
   issue_pending<=issue_attempt && !sequence_full;
  end
 end
 wire valid_start=input_sof && !capturing && (free0 || free1) && bound && epoch!=0 &&
  meta_ok && input_keep==8'hff && !input_last && !sequence_full;
 wire valid_continuation=!input_sof && capturing && input_keep==8'hff && input_last==(active_capture_word==GRID_WORDS-1);
 wire ram_write=axis_resetn && rf_resetn && faults==0 && !invalid_binding && !input_lost && !write_admission_fault && input_fire && (valid_start || valid_continuation);
 // Only the already-qualified write may start or finish capture. The
 // detailed source fault vector retains its historical priority over
 // bookkeeping; the actual memory write still uses ram_write.
 wire capture_accept=ram_write && source_faults==0;
 always @(posedge clk) begin
  capture_word<=active_capture_word;
  capture_advance_pending<=capture_accept && !input_last;
  capture_sof_sample<=input_sof;
 end
 assign rx_commit_last_rf=ram_write && input_last;
 assign accepted_sof_rf=ram_write && input_sof;
 reg context_pending=0,last_pending=0;
 assign recorded_sof_rf=context_pending;
 assign recorded_last_rf=last_pending;
 wire [127:0] abort_identity=bank_context[capture_bank][24*8+:128];
 wire [14:0] write_address=input_sof ? (selected_free ? 15'd12180:15'd0):((capture_bank ? 15'd12180:15'd0)+active_capture_word);
 wire ram_read=axis_resetn && can_load && ((send_state==HEADER && header_word==15) ||
  (send_state==PAYLOAD && packet_word<(packet_index==11 ? 915:1023)));
 wire [14:0] read_address=(send_bank ? 15'd12180:15'd0)+send_word+(send_state==PAYLOAD ? 15'd1:15'd0);
 wire [63:0] segment_data [0:SEGMENT_COUNT-1];
 reg [14-SEGMENT_ADDRESS_BITS:0] read_segment_q=0;
 wire [63:0] ram_data=segment_data[read_segment_q];
 // Dedicated synchronous ports; no array reset and no combinational RAM read.
 // Once admitted, a pending write belongs to the already accepted beat.
 // A committed bank starts reading after the header, leaving the queued
 // write one edge to retire even if RF reset closes the source meanwhile.
 reg ram_write_pending=0;
 reg [14:0] ram_write_address_q=0;
 reg [63:0] ram_write_data_q=0;
 always @(posedge clk)begin
  ram_write_pending<=ram_write;
  // Address is consumed only when the previous edge admitted a write.
  ram_write_address_q<=write_address;
  // Only ram_write_pending exposes this private sample to BRAM.
  ram_write_data_q<=input_data;
 end
 // Select the same address segment as the registered BRAM output.
 // A serializer stall holds both the selector and its output.
 wire [14-SEGMENT_ADDRESS_BITS:0] read_segment=read_address[14:SEGMENT_ADDRESS_BITS];
 wire [14-SEGMENT_ADDRESS_BITS:0] write_segment=ram_write_address_q[14:SEGMENT_ADDRESS_BITS];
 always @(posedge clk)if(ram_read)read_segment_q<=read_segment;
 for(genvar segment=0;segment<SEGMENT_COUNT;segment=segment+1)begin: serializer_segment
  localparam integer WORDS_LEFT=RAM_WORDS-(segment*SEGMENT_WORDS);
  localparam integer WORDS=WORDS_LEFT<SEGMENT_WORDS ? WORDS_LEFT : SEGMENT_WORDS;
  localparam logic [14-SEGMENT_ADDRESS_BITS:0] ID=segment;
  (* ram_style="block" *) reg [63:0] words [0:WORDS-1];
  reg [63:0] read_data;
  always @(posedge clk)begin
   if(ram_write_pending && write_segment==ID)
    words[ram_write_address_q[SEGMENT_ADDRESS_BITS-1:0]]<=ram_write_data_q;
   if(ram_read && read_segment==ID)
    read_data<=words[read_address[SEGMENT_ADDRESS_BITS-1:0]];
  end
  assign segment_data[segment]=read_data;
 end
 // Stage the raw SOF in an available bank. Only ram_write may make
 // this bank live. In the DRAIN reuse case the outgoing identity is
 // read on this same edge, before the new context becomes visible.
 wire context_offer=input_offer && input_sof && !capturing;
 always @(posedge clk)begin
  if(context_offer && free0)bank_context[0]<=first_context(attempt_sequence);
  if(context_offer && !free0 && free1)bank_context[1]<=first_context(attempt_sequence);
  context_pending<=accepted_sof_rf;
  last_pending<=rx_commit_last_rf;
 end
 // synthesis translate_off
 always @(posedge clk)
  if(accepted_sof_rf)assert(input_offer)else $fatal(1,"RXR accepted SOF without raw offer");
 // synthesis translate_on
 assign capture_ready=axis_resetn && rf_resetn && bound && epoch!=0 && faults==0 && !capturing && (free0 || free1);
 assign m_keep=8'hff;
 initial begin
  bank_context[0]=0;bank_context[1]=0;
  bound=0;bound_nonce=0;epoch=0;faults=0;last_source_faults=0;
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
 // RAM acceptance and the capturing cursor keep their original cycle.
 // Each bank consumes only the events addressed to that bank.
 wire resolve_drop = resolution_valid && resolution_matches &&
                     !(resolution_allow && transport_lifetime_open);
 wire end_send = (send_state!=IDLE && !transport_lifetime_open) ||
                 (send_state==DRAIN && can_load);
 wire start_send = transport_lifetime_open && can_load &&
                   send_state==IDLE && publication_granted;
 wire abort_capture = capturing &&
     (!rf_resetn || faults!=0 || invalid_binding || input_lost || source_faults!=0 ||
      (input_fire && (input_sof || input_keep!=8'hff ||
       input_last!=(active_capture_word==GRID_WORDS-1) || !ram_write)));
 for(genvar bank=0;bank<2;bank=bank+1)begin: bank_events
  localparam BANK=bank[0];
  reg [1:0] retired_bank_state=FREE;
  reg capture_first_q=0,capture_last_q=0,release_q=0,send_q=0,deny_q=0;
  always @(posedge clk)begin
   retired_bank_state<=bank_state[bank];
   capture_first_q<=capture_accept && input_sof && selected_free==BANK;
   capture_last_q<=capture_accept && !input_sof && input_last && capture_bank==BANK;
   release_q<=!axis_resetn || (abort_capture && capture_bank==BANK) ||
              (end_send && send_bank==BANK);
   send_q<=start_send && granted_bank==BANK;
   deny_q<=resolve_drop && resolution_bank==BANK;
  end
  // The event registers expose the same state immediately after each edge.
  assign bank_state[bank]=capture_first_q ? CAPTURE :
                          capture_last_q ? READY :
                          release_q ? FREE :
                          send_q ? SEND :
                          deny_q ? FREE : retired_bank_state;
 end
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
   rf_in_reset<=1;
  end else rf_in_reset<=0;
  if(!axis_resetn)begin
   if(axis_ever_up)new_faults=new_faults | F_AXIS_RESET;
   capturing<=0;publication_granted<=0;
   if(capturing)begin {last_aborted_sequence,last_aborted_epoch}<=abort_identity;end
   m_valid<=0;m_last<=0;send_state<=IDLE;
  end else begin
   axis_ever_up<=1;
   // A destructive AXIS reset invalidates any queued approval. A later
   // response still needs the exact identity in a READY bank.
   if(resolution_valid && resolution_matches)begin
    if(resolution_allow && transport_lifetime_open)begin
     publication_granted<=1;
     granted_bank<=resolution_bank;
    end else begin
     last_aborted_epoch<=resolution_identity[127:64];
     last_aborted_sequence<=resolution_identity[191:128];
    end
   end
   // Once published, drain the original immutable bank on the established
   // serializer handshakes, including when a later CTRL cancel closes capture.
   if(!transport_lifetime_open)begin
    // No ready/valid transfer can continue after a terminal FIFO fault.
    // Terminate the output state without making FIFO backpressure part of
    // the ADC capture, RAM write, or sequence update cones.
    publication_granted<=0;
    m_valid<=0;
    m_last<=0;
    send_state<=IDLE;
   end else if(can_load)begin
    case(send_state)
     IDLE:begin
      m_valid<=0;m_last<=0;
      if(publication_granted)begin
       publication_granted<=0;
       send_bank<=granted_bank;
       packet_index<=0;send_word<=0;packet_word<=0;header_word<=1;send_state<=HEADER;
       m_data<=header_data(bank_context[granted_bank],0,0);m_valid<=1;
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
      m_valid<=0;m_last<=0;send_state<=IDLE;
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
     capturing<=0;
     {last_aborted_sequence,last_aborted_epoch}<=abort_identity;
     if(!rf_resetn)new_faults=new_faults | F_RESET_CAPTURE;
    end
   end else if(input_fire)begin
    if(input_sof)begin
     if(sequence_full)new_faults=new_faults | F_SEQUENCE;
     if(capturing)begin
      new_faults=new_faults | F_FRAME;capturing<=0;
      {last_aborted_sequence,last_aborted_epoch}<=abort_identity;
     end else if(!bound || epoch==0)new_faults=new_faults | F_BIND;
     else if(!free0 && !free1)new_faults=new_faults | F_OVERFLOW;
     else if(!meta_ok)new_faults=new_faults | F_META;
     else if(input_keep!=8'hff || input_last)new_faults=new_faults | F_FRAME;
     else if(!sequence_full && !ram_write)new_faults=new_faults | F_SOURCE;
     if(new_faults!=0)begin last_rejected_epoch<=epoch;last_rejected_sequence<=attempt_sequence;end
    end else if(!capturing)new_faults=new_faults | F_FRAME;
    else if(input_keep!=8'hff || input_last!=(active_capture_word==GRID_WORDS-1))begin
     new_faults=new_faults | F_FRAME;capturing<=0;
     {last_aborted_sequence,last_aborted_epoch}<=abort_identity;
    end else if(!ram_write)begin
     new_faults=new_faults | F_SOURCE;capturing<=0;
     {last_aborted_sequence,last_aborted_epoch}<=abort_identity;
    end
   end
  end
  // Keep the original ordering against serializer retirement and bank
  // resolution. A newly accepted SOF may reuse the bank freed on this edge.
  if(capture_accept)begin
   if(input_sof)begin
    capture_bank<=selected_free;
    capturing<=1;
   end else if(input_last)begin
    capturing<=0;
   end
  end
  faults<=faults | new_faults;
  if(new_faults!=0)last_fault_epoch<=epoch;
 end
endmodule
