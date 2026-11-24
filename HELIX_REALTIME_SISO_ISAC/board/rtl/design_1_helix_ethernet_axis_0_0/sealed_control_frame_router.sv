`timescale 1ns/1ps
// Raw 64-bit MAC RX frames (FCS already checked/removed) to legacy or HRC.
// Cold lifetime reset only. No clock crossing, PHY, DMA or register binding.
module sealed_control_frame_router #(
 parameter integer CONTROL_WORDS=32, INPUT_WORDS=1536, IDLE_CYCLES=256
)(
 input wire clk,resetn,control_cancel,profile_ready,
 input wire [63:0] s_data,input wire [7:0] s_keep,input wire s_valid,s_last,s_user,output wire s_ready,
 output wire [63:0] l_data,output wire [7:0] l_keep,output wire l_valid,l_last,l_user,input wire l_ready,
 output wire [63:0] c_data,output wire [7:0] c_keep,output wire c_valid,c_last,c_user,input wire c_ready,
 output reg control_fault,ingress_fault,counter_exhausted,
 output reg [63:0] control_enqueued,control_completed,control_dropped,legacy_completed,
 output wire [1:0] queued
);
 localparam PREFIX=0,DECIDE=1,LEGACY_PREFIX=2,LEGACY_BODY=3,COPY=4,CAPTURE=5,DRAIN=6,HALTED=7;
 reg [2:0] state=PREFIX;
 reg [73:0] prefix[0:5];reg [2:0] prefix_count=0,prefix_length=0,cursor=0;
 reg prefix_last=0,frame_open=0,profile_on_first=0;
 reg [73:0] memory[0:2*CONTROL_WORDS-1];
 localparam CW=$clog2(CONTROL_WORDS+1);
 reg [CW-1:0] write_index=0,read_index=0;
 reg write_bank=0,read_bank=0,presented=0;reg [1:0] used=0;
 reg [31:0] idle_age=0,input_count=0;
 reg enqueue_now;
 wire [73:0] source_word={s_user,s_last,s_keep,s_data};
 wire [73:0] legacy_word=state==LEGACY_PREFIX ? prefix[cursor] : source_word;
 wire [73:0] control_word=memory[read_bank*CONTROL_WORDS+read_index];
 wire control_poison=control_fault || control_cancel;
 wire classify_ps=prefix_length==6 && prefix[0][71:64]==255 && prefix[1][71:64]==255 &&
  prefix[2][71:64]==255 && prefix[3][71:64]==255 && prefix[4][71:64]==255 &&
  (prefix[5][71:64]&8'h3f)==8'h3f && prefix[1][47:32]==16'h0008 && prefix[1][55:48]==8'h45 &&
  prefix[2][63:56]==8'd17 && prefix[4][47:32]==16'h1027;
 wire classify_control=classify_ps && prefix[5][47:16]==32'h31435248;
 assign s_ready=resetn && !ingress_fault &&
  (state==PREFIX || state==CAPTURE || state==DRAIN || (state==LEGACY_BODY && l_ready));
 assign l_valid=resetn && (state==LEGACY_PREFIX || (state==LEGACY_BODY && s_valid));
 assign {l_user,l_last,l_keep,l_data}=legacy_word;
 // VALID is owned by this register. A new fault cannot withdraw an offered
 // frame, including a first word stalled before its first handshake.
 assign c_valid=resetn && presented;
 assign {c_user,c_last,c_keep,c_data}=control_word;
 assign queued=used;
 wire control_pop=c_valid && c_ready && c_last;
 wire source_fire=s_valid && s_ready;
 wire input_limit=source_fire && !s_last && input_count==INPUT_WORDS-1;
 wire input_timeout=frame_open && s_ready && !s_valid && idle_age==IDLE_CYCLES-1;
 wire drop_now=(state==DECIDE && classify_control && profile_on_first && (control_poison || (used==2 && !control_pop))) ||
  (state==CAPTURE && source_fire && (control_poison || write_index==CONTROL_WORDS));
 wire poison_now=control_poison || ingress_fault || input_limit || input_timeout || drop_now;
 initial begin
  control_fault=0;ingress_fault=0;counter_exhausted=0;
  control_enqueued=0;control_completed=0;control_dropped=0;legacy_completed=0;
  if(CONTROL_WORDS<6 || INPUT_WORDS<CONTROL_WORDS || IDLE_CYCLES<2)$fatal(1,"router bounds");
 end
 task drop_control;begin
  control_fault<=1;
  if(control_dropped==64'hffffffffffffffff)counter_exhausted<=1;
  else control_dropped<=control_dropped+1'b1;
 end endtask
 task finish_input;begin state<=PREFIX;prefix_count<=0;cursor<=0;end endtask
 always @(posedge clk)begin
  if(!resetn)begin
   state<=PREFIX;prefix_count<=0;prefix_length<=0;cursor<=0;prefix_last<=0;frame_open<=0;
   write_index<=0;read_index<=0;write_bank<=0;read_bank<=0;presented<=0;used<=0;
   idle_age<=0;input_count<=0;control_fault<=0;ingress_fault<=0;counter_exhausted<=0;
   control_enqueued<=0;control_completed<=0;control_dropped<=0;legacy_completed<=0;
  end else begin
   enqueue_now=0;
   if(control_cancel)control_fault<=1;
   if(!presented && used!=0 && !poison_now)begin presented<=1;read_index<=0;end
   if(c_valid && c_ready)begin
    if(c_last)begin
     presented<=0;read_index<=0;read_bank<=!read_bank;
     if(control_completed==64'hffffffffffffffff)counter_exhausted<=1;
     else control_completed<=control_completed+1'b1;
    end else read_index<=read_index+1'b1;
   end
   if(source_fire)begin
    idle_age<=0;
    if(s_last)begin frame_open<=0;input_count<=0;end
    else begin frame_open<=1;input_count<=input_count+1'b1;end
   end else if(frame_open && s_ready)idle_age<=idle_age+1'b1;
   case(state)
    PREFIX:if(source_fire)begin
     if(prefix_count==0)profile_on_first<=profile_ready;
     prefix[prefix_count]<=source_word;
     if(s_last || prefix_count==5)begin prefix_length<=prefix_count+1'b1;prefix_last<=s_last;state<=DECIDE;end
     else prefix_count<=prefix_count+1'b1;
    end
    DECIDE:begin
     cursor<=0;
     if(classify_ps && !profile_on_first)begin if(prefix_last)finish_input();else state<=DRAIN;end
     else if(!classify_control)state<=LEGACY_PREFIX;
     else if(control_poison || (used==2 && !control_pop))begin
      drop_control();if(prefix_last)finish_input();else state<=DRAIN;
     end else begin write_index<=0;state<=COPY;end
    end
    LEGACY_PREFIX:if(l_valid && l_ready)begin
     if(cursor==prefix_length-1'b1)begin
      if(prefix_last)begin
       finish_input();
       if(legacy_completed==64'hffffffffffffffff)counter_exhausted<=1;
       else legacy_completed<=legacy_completed+1'b1;
      end else state<=LEGACY_BODY;
     end else cursor<=cursor+1'b1;
    end
    LEGACY_BODY:if(source_fire && s_last)begin
     finish_input();
     if(legacy_completed==64'hffffffffffffffff)counter_exhausted<=1;
     else legacy_completed<=legacy_completed+1'b1;
    end
    COPY:begin
     memory[write_bank*CONTROL_WORDS+cursor]<=prefix[cursor];
     if(cursor==prefix_length-1'b1)begin
      if(control_poison)begin drop_control();if(prefix_last)finish_input();else state<=DRAIN;end
      else if(prefix_last)begin enqueue_now=1;finish_input();end
      else begin write_index<=prefix_length;state<=CAPTURE;end
     end else cursor<=cursor+1'b1;
    end
    CAPTURE:if(source_fire)begin
     if(control_poison || write_index==CONTROL_WORDS)begin
      drop_control();if(s_last)finish_input();else state<=DRAIN;
     end else begin
      memory[write_bank*CONTROL_WORDS+write_index]<=source_word;
      if(s_last)begin enqueue_now=1;finish_input();end
      else write_index<=write_index+1'b1;
     end
    end
    DRAIN:if(source_fire && s_last)finish_input();
    default:begin end
   endcase
   // Count only accepted input words or idle cycles in which input could
   // advance. Legitimate output backpressure never ages this watchdog.
   if(input_limit || input_timeout)begin
    ingress_fault<=1;control_fault<=1;state<=HALTED;
   end
   if(enqueue_now)begin
    write_bank<=!write_bank;
    if(control_enqueued==64'hffffffffffffffff)counter_exhausted<=1;
    else control_enqueued<=control_enqueued+1'b1;
   end
   case({enqueue_now,control_pop})
    2'b10:used<=used+1'b1;
    2'b01:used<=used-1'b1;
    default:begin end
   endcase
  end
 end
endmodule
