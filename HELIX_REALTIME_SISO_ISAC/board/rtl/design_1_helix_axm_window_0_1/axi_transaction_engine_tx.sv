`timescale 1ns/1ps
// One owned AXI4-Lite operation and a frozen 24-word completion bank.
// Timeout never withdraws VALID or fabricates B/R. Outstanding channels drain
// with the original routing/payload. A poisoned lifetime cannot admit again.
// cfg_resetn is initial configuration reset/retained warm-reset notice; it
// MUST NOT be used as an unqualified downstream AXI reset or recovery command.
module axi_transaction_engine_tx #(
 parameter [31:0] MAX_CYCLES=4096,
 parameter [63:0] INITIAL_LAST_TAG=0,
 parameter [31:0] WINDOW_COUNT=3
)(
 input wire clk,cfg_resetn,
 input wire bind_valid,input wire [63:0] bind_nonce,output wire bind_ready,output reg bound,
 input wire req_valid,output wire req_ready,
 input wire [63:0] req_tag,input wire [31:0] req_op,req_window,req_offset,req_value,req_strobe,req_cycles,
 input wire release_valid,input wire [63:0] release_tag,
 output reg bank_valid,output reg [767:0] bank_words,
 output reg [31:0] faults,output wire draining,output reg exhausted,
 output reg [4:0] live_mask,output reg late_valid,output reg [1:0] late_response,output reg [31:0] late_data,
 output wire [31:0] m_window,output wire [11:0] m_awaddr,m_araddr,
 output wire [31:0] m_wdata,output wire [3:0] m_wstrb,
 output wire m_awvalid,input wire m_awready,output wire m_wvalid,input wire m_wready,
 input wire m_bvalid,input wire [1:0] m_bresp,output wire m_bready,
 output wire m_arvalid,input wire m_arready,input wire m_rvalid,
 input wire [31:0] m_rdata,input wire [1:0] m_rresp,output wire m_rready
);
 localparam IDLE=0,PREPARE=1,RUN=2;
 localparam [31:0] F_RESET=1,F_RELEASE=2,F_TAG=4,F_PROTOCOL=8,F_ARGUMENT=16,F_TIMEOUT=32,F_AXI=64,F_BIND=128;
 localparam COMPLETE=0,TIMEOUT=1,BAD_REQUEST=2,RESET_NOTICE=3,PROTOCOL=4;
 reg [1:0] state=IDLE;reg ever_up=0,reset_event=0,reported=0;
 reg [63:0] nonce=0,last_tag=INITIAL_LAST_TAG,tag=0;
 reg [31:0] op=0,window_id=0,offset=0,value=0,strobe=0,budget=0,age=0;
 reg [31:0] errors,flags_now;reg [4:0] mask_now;reg finish,protocol_bad;
 reg [1:0] response_now;reg [31:0] data_now;
 wire warm_reset=ever_up && !cfg_resetn;
 always @(posedge clk or posedge warm_reset)if(warm_reset)reset_event<=1;
 initial begin
  bound=0;bank_valid=0;bank_words=0;faults=0;exhausted=0;live_mask=0;late_valid=0;late_response=0;late_data=0;
  if(MAX_CYCLES<2)$fatal(1,"AXI transaction maximum cycle budget");
 end
 assign bind_ready=ever_up && cfg_resetn && !reset_event && !bound && state==IDLE && faults==0;
 assign req_ready=ever_up && cfg_resetn && !reset_event && bound && state==IDLE && !bank_valid && faults==0 && !exhausted;
 assign draining=state==RUN;
 assign m_window=window_id;assign m_awaddr=offset[11:0];assign m_araddr=offset[11:0];assign m_wdata=value;assign m_wstrb=strobe[3:0];
 // Deliberately independent of cfg_resetn/faults/bank release after launch.
 assign m_awvalid=state==RUN && op==2 && !live_mask[0];
 assign m_wvalid=state==RUN && op==2 && !live_mask[1];
 assign m_arvalid=state==RUN && op==1 && !live_mask[2];
 assign m_bready=state==RUN && op==2 && live_mask[0] && live_mask[1] && !live_mask[3];
 assign m_rready=state==RUN && op==1 && live_mask[2] && !live_mask[4];
 always @* begin
  mask_now=live_mask;
  if(m_awvalid && m_awready)mask_now[0]=1;
  if(m_wvalid && m_wready)mask_now[1]=1;
  if(m_arvalid && m_arready)mask_now[2]=1;
  if(m_bvalid && m_bready)mask_now[3]=1;
  if(m_rvalid && m_rready)mask_now[4]=1;
  finish=(m_bvalid && m_bready)||(m_rvalid && m_rready);
  response_now=op==2?m_bresp:m_rresp;data_now=op==1?m_rdata:0;
  protocol_bad=(m_bvalid && (state!=RUN || op!=2 || !live_mask[0] || !live_mask[1])) ||
               (m_rvalid && (state!=RUN || op!=1 || !live_mask[2]));
  flags_now=0;
  if(state==RUN)flags_now[0]=1;
  flags_now[5:1]=mask_now;
  if(state==RUN && op==2)flags_now[6]=1; // may execute, even if AW/W not yet accepted
  flags_now[7]=finish;
  flags_now[8]=m_rvalid && m_rready && m_rresp==0;
 end
 task publish(input [31:0] outcome,input [31:0] flags,input [31:0] elapsed,input [1:0] response,input [31:0] data);
  begin
   bank_words<=0;bank_words[0+:32]<=32'h31545841;bank_words[32+:32]<=32'h00010018;
   bank_words[2*32+:32]<=outcome;bank_words[3*32+:32]<=flags;
   bank_words[4*32+:64]<=nonce;bank_words[6*32+:64]<=tag;
   bank_words[8*32+:32]<=window_id;bank_words[9*32+:32]<=op;bank_words[10*32+:32]<=offset;
   bank_words[11*32+:32]<=value;bank_words[12*32+:32]<=strobe;bank_words[13*32+:32]<=budget;
   bank_words[14*32+:32]<=elapsed;bank_words[15*32+:32]<={30'd0,response};bank_words[16*32+:32]<=data;
   bank_words[17*32+:32]<={27'd0,mask_now};bank_valid<=1;reported<=1;
  end
 endtask
 always @(posedge clk)begin
  errors=0;
  if(!ever_up)begin
   if(cfg_resetn)ever_up<=1;
  end else begin
   if(reset_event)errors=errors|F_RESET;
   if(protocol_bad)errors=errors|F_PROTOCOL;
   if(bind_valid && bind_ready)begin
    if(bind_nonce==0)errors=errors|F_BIND;
    else begin bound<=1;nonce<=bind_nonce;end
   end
   if(release_valid)begin
    if(!bank_valid || release_tag!=bank_words[6*32+:64])errors=errors|F_RELEASE;
    else bank_valid<=0;
   end
   if(req_valid && req_ready)begin
    tag<=req_tag;op<=req_op;window_id<=req_window;offset<=req_offset;value<=req_value;strobe<=req_strobe;budget<=req_cycles;
    live_mask<=0;late_valid<=0;late_response<=0;late_data<=0;age<=0;reported<=0;state<=PREPARE;
   end
   if(state==PREPARE)begin
    if(reset_event)begin publish(RESET_NOTICE,32'h400,0,0,0);state<=IDLE;end
    else if(tag==0 || tag<=last_tag)begin publish(BAD_REQUEST,0,0,0,0);errors=errors|F_TAG;state<=IDLE;end
    else if((op!=1 && op!=2) || window_id<1 || window_id>WINDOW_COUNT || offset>=4096 || offset[1:0]!=0 ||
            budget<2 || budget>MAX_CYCLES || (op==1 && (value!=0 || strobe!=0)) || (op==2 && strobe!=15))begin
     publish(BAD_REQUEST,0,0,0,0);errors=errors|F_ARGUMENT;state<=IDLE;
    end else if(errors!=0 || faults!=0)begin publish(PROTOCOL,32'h800,0,0,0);state<=IDLE;end
    else begin state<=RUN;last_tag<=tag;if(tag==64'hffffffffffffffff)exhausted<=1;end
   end
   if(state==RUN)begin
    live_mask<=mask_now;
    if(finish && response_now!=0)begin
     errors=errors|F_AXI;if(response_now==1)errors=errors|F_PROTOCOL;
    end
    if(!reported)begin
     if(reset_event)publish(RESET_NOTICE,flags_now|32'h400,age+1,finish?response_now:0,finish?data_now:0);
     else if(protocol_bad || (finish && response_now==1))publish(PROTOCOL,flags_now|32'h800,age+1,finish?response_now:0,finish?data_now:0);
     else if(finish)publish(COMPLETE,flags_now,age+1,response_now,data_now);
     else if(age==budget-1)begin publish(TIMEOUT,flags_now|32'h200,age+1,0,0);errors=errors|F_TIMEOUT;end
    end else if(finish)begin late_valid<=1;late_response<=response_now;late_data<=data_now;end
    if(finish)state<=IDLE;
    else if(age<budget)age<=age+1'b1;
   end
  end
  faults<=faults|errors;
 end
endmodule
