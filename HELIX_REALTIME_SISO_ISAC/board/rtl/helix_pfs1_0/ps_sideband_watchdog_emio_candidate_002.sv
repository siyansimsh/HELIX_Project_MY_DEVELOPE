`timescale 1ns/1ps
// Logical sideband only; no GPIO bit, physical clock or wall-time budget bound.
// Explicitly choose TIMEOUT_CYCLES in each future qualified integration.
// Unarmed is an inhibit, NOT a sticky fault into the DHC emergency input.
module ps_sideband_watchdog_emio_candidate_002 #(
 parameter [31:0] TIMEOUT_CYCLES=0
)(
 input wire monitor_clk,cfg_monitor_resetn,ps_resetn,
 input wire fault_request_async,arm_level_async,heartbeat_toggle_async,arm_source_enabled_async,
 output wire permit,emergency_fault,
 output reg armed=0,arm_low_seen=0,
 output wire [31:0] faults,
 output reg [31:0] age_cycles=0,
 output reg [63:0] heartbeat_count=0
);
 localparam [31:0] F_MONITOR_RESET=32'd1,F_PS_RESET=32'd2,F_REQUEST=32'd4,
  F_STALE_ARM=32'd8,F_ARM_DROP=32'd16,F_TIMEOUT=32'd32,F_COUNT=32'd64;
 initial if(TIMEOUT_CYCLES<32'd8)$fatal(1,"watchdog requires explicit TIMEOUT_CYCLES >=8");
 // The startup witness initializes with the same GSR as the warm captures.
 wire monitor_ever_up,ps_ever_up;
 FDRE #(.INIT(1'b0)) monitor_ever_up_reg (
    .C(monitor_clk),.R(1'b0),.CE(cfg_monitor_resetn),.D(1'b1),.Q(monitor_ever_up));
 FDRE #(.INIT(1'b0)) ps_ever_up_reg (
    .C(monitor_clk),.R(1'b0),.CE(cfg_monitor_resetn&&ps_resetn),.D(1'b1),.Q(ps_ever_up));
 wire monitor_reset_now=monitor_ever_up && !cfg_monitor_resetn;
 wire ps_reset_now=ps_ever_up && !ps_resetn;
 wire monitor_reset_event,ps_reset_event;
 (* DONT_TOUCH="TRUE" *) FDPE #(.INIT(1'b0)) monitor_reset_event_reg (
    .C(1'b0),.CE(1'b0),.D(1'b0),.PRE(monitor_reset_now),.Q(monitor_reset_event));
 (* DONT_TOUCH="TRUE" *) FDPE #(.INIT(1'b0)) ps_reset_event_reg (
    .C(1'b0),.CE(1'b0),.D(1'b0),.PRE(ps_reset_now),.Q(ps_reset_event));
 reg request_event=0;
 // Retain even a complete request pulse while monitor_clk is stopped.
 always @(posedge monitor_clk or posedge fault_request_async)
  if(fault_request_async)request_event<=1'b1;
 // Immediate permit and emergency still use the retained request. Only
 // monitor-clock bookkeeping waits for the sampled copy of that request.
 (* ASYNC_REG="TRUE", SHREG_EXTRACT="NO" *) reg [2:0] request_accounting=0;
 always @(posedge monitor_clk)
  request_accounting<={request_accounting[1:0],request_event};
 wire monitor_warm=monitor_reset_now || monitor_reset_event;
 wire ps_warm=ps_reset_now || ps_reset_event;
 reg [31:0] sticky_faults=0;
 assign faults=sticky_faults|(monitor_warm?F_MONITOR_RESET:32'd0)|
  (ps_warm?F_PS_RESET:32'd0)|((fault_request_async||request_event)?F_REQUEST:32'd0);
 assign emergency_fault=faults!=0;
 assign permit=armed&&monitor_ever_up&&ps_ever_up&&cfg_monitor_resetn&&ps_resetn&&faults==0;
 (* ASYNC_REG="TRUE" *) reg [2:0] arm_sync=0,heartbeat_sync=0,arm_source_enabled_sync=0;
 always @(posedge monitor_clk)begin
  arm_sync<={arm_sync[1:0],arm_level_async};
  arm_source_enabled_sync<={arm_source_enabled_sync[1:0],arm_source_enabled_async};
  heartbeat_sync<={heartbeat_sync[1:0],heartbeat_toggle_async};
 end
 reg [2:0] startup_edges=0;
 reg heartbeat_seen=0;
 reg [31:0] errors;
 always @(posedge monitor_clk)begin
  errors=32'd0;
  if(monitor_warm)errors=errors|F_MONITOR_RESET;
  if(ps_warm)errors=errors|F_PS_RESET;
  if(request_accounting[2])errors=errors|F_REQUEST;
  if(monitor_ever_up&&ps_ever_up&&cfg_monitor_resetn&&ps_resetn&&!monitor_warm&&!ps_warm&&sticky_faults==0&&!request_accounting[2])begin
   // Initial synchronizer zeros cannot count as an observed low arm. Wait
   // beyond the complete 3-stage input latency before authorizing this lifetime.
   if(!armed && !arm_source_enabled_sync[2])begin
    startup_edges<=3'd0;
    arm_low_seen<=1'b0;
   end else if(startup_edges<3'd4)startup_edges<=startup_edges+3'd1;
   else if(!armed)begin
    if(!arm_sync[2])arm_low_seen<=1'b1;
    else if(!arm_low_seen)errors=errors|F_STALE_ARM;
    else begin
     armed<=1'b1;age_cycles<=32'd0;heartbeat_seen<=heartbeat_sync[2];
    end
   end else if(!arm_sync[2])errors=errors|F_ARM_DROP;
   else if(heartbeat_sync[2]!=heartbeat_seen)begin
    // A fresh heartbeat wins over timeout on the exact boundary edge.
    heartbeat_seen<=heartbeat_sync[2];age_cycles<=32'd0;
    if(heartbeat_count==64'hffffffffffffffff)errors=errors|F_COUNT;
    else heartbeat_count<=heartbeat_count+64'd1;
   end else if(age_cycles==TIMEOUT_CYCLES-32'd1)begin age_cycles<=TIMEOUT_CYCLES;errors=errors|F_TIMEOUT;end
   else age_cycles<=age_cycles+32'd1;
  end
  sticky_faults<=sticky_faults|errors;
 end
endmodule
