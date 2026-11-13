`timescale 1ns/1ps
// Two complete Ethernet AXI streams -> original store-and-forward MAC FIFO.
// All ports, MAC status and XGMII MUST use one clock/reset lifetime. This
// module does not cross clock domains. Completion means digital XGMII TERM,
// not PHY output, successful remote reception, or CB/TB CRC.
module rxm1_mac_boundary #(
 parameter OWNER_BITS=6,
 parameter [31:0] FRAME_DEADLINE_CYCLES=32'd1048576,WIRE_DEADLINE_CYCLES=32'd1048576
)(
 input wire clk,resetn,
 input wire [63:0] legacy_data,input wire [7:0] legacy_keep,
 input wire legacy_valid,legacy_last,legacy_user,output wire legacy_ready,
 input wire [63:0] rx_data,input wire [7:0] rx_keep,
 input wire rx_valid,rx_last,rx_user,output wire rx_ready,
 output wire [63:0] m_data,output wire [7:0] m_keep,
 output wire m_valid,m_last,m_user,input wire m_ready,
 input wire [63:0] xgmii_data,input wire [7:0] xgmii_ctrl,
 input wire mac_bad_frame,mac_overflow,mac_underflow,
 output reg [63:0] legacy_enqueued=0,rx_enqueued=0,
 output reg [63:0] legacy_completed=0,rx_completed=0,
 output wire legacy_idle,rx_idle,output reg [31:0] faults=0,
 output reg fatal_level=0,output wire selected_owner,
 output wire [OWNER_BITS:0] pending_frames
);
 localparam DEPTH=1<<OWNER_BITS;
 initial if(OWNER_BITS<1 || OWNER_BITS>8)$fatal(1,"bounded owner queue bits must be 1..8");
 initial if(FRAME_DEADLINE_CYCLES<2 || WIRE_DEADLINE_CYCLES<2)$fatal(1,"deadline budgets must be at least two UDP clock edges");
 reg armed=0,reset_event=0;
 always @(posedge clk)if(resetn)armed<=1;
 // Ignore only the initial startup reset. Any later pulse is retained even
 // with clk stopped; soft reset never clears a fault or adopts old owners.
 always @(posedge clk or negedge resetn)
  if(!resetn)reset_event<=1;else if(!armed)reset_event<=0;
 reg locked=0,owner=0,prefer_rx=1,in_wire=0;
 reg owners[0:DEPTH-1];reg [OWNER_BITS-1:0] wr=0,rd=0;
 reg [OWNER_BITS:0] count=0,pending_legacy=0,pending_rx=0;
 // Clock-edge budgets, not wall-time measurements. A stalled first offer,
 // valid holes and continuous non-LAST beats all spend the frame budget.
 // Only TERM renews the queue-head budget; START/data/new enqueues do not.
 reg [31:0] frame_age=0,wire_age=0;
 wire choose=locked ? owner : rx_valid && (!legacy_valid || prefer_rx);
 wire have=choose ? rx_valid : legacy_valid;
 wire enabled=armed && resetn && !reset_event && faults==0;
 wire room=locked || count<DEPTH;
 assign selected_owner=choose;assign pending_frames=count;
 assign m_data=choose ? rx_data:legacy_data;assign m_keep=choose ? rx_keep:legacy_keep;
 assign m_last=choose ? rx_last:legacy_last;assign m_user=choose ? rx_user:legacy_user;
 assign m_valid=enabled && room && have;
 assign legacy_ready=enabled && room && !choose && m_ready;
 assign rx_ready=enabled && room && choose && m_ready;
 wire fire=m_valid && m_ready,push=fire && m_last;
 reg [31:0] error_mask;
 reg next_in_wire,term;integer lane;reg [7:0] octet;
 always @* begin
  error_mask=0;term=0;next_in_wire=in_wire;octet=0;
  if(armed && reset_event)error_mask=error_mask|32'h1;
  if(armed && resetn && !reset_event)begin
   if(mac_bad_frame)error_mask=error_mask|32'h2;
   if(mac_overflow)error_mask=error_mask|32'h4;
   if(mac_underflow)error_mask=error_mask|32'h8;
   if(fire && (m_user || m_keep==0 || (!m_last && m_keep!=8'hff) ||
      (m_last && (m_keep & (m_keep+8'd1))!=0)))error_mask=error_mask|32'h10;
   if(push && count==DEPTH)error_mask=error_mask|32'h20;
   if(!locked && have && (choose ? rx_enqueued:legacy_enqueued)==64'hffffffffffffffff)
    error_mask=error_mask|32'h40;
   for(lane=0;lane<8;lane=lane+1)begin
    octet=xgmii_data[lane*8+:8];
    if(xgmii_ctrl[lane])begin
     if(octet==8'hfb)begin
      if(next_in_wire || (lane!=0 && lane!=4) || count==0 || term)error_mask=error_mask|32'h80;
      next_in_wire=1;
     end else if(octet==8'hfd)begin
      if(!next_in_wire || count==0 || term)error_mask=error_mask|32'h80;
      next_in_wire=0;term=1;
     end else if(octet!=8'h07 || next_in_wire)error_mask=error_mask|32'h80;
    end else if(!next_in_wire)error_mask=error_mask|32'h80;
   end
   if(term && count!=0 && (owners[rd] ? rx_completed:legacy_completed)==64'hffffffffffffffff)
    error_mask=error_mask|32'h40;
   // LAST/TERM on the final allowed edge is accepted. An already expired
   // age is never redeemed by a late completion, including constructed MAX.
   if(locked && (frame_age>=FRAME_DEADLINE_CYCLES ||
      frame_age==FRAME_DEADLINE_CYCLES-1 && !push))error_mask=error_mask|32'h100;
   if(count!=0 && (wire_age>=WIRE_DEADLINE_CYCLES ||
      wire_age==WIRE_DEADLINE_CYCLES-1 && !term))error_mask=error_mask|32'h200;
  end
 end
 assign legacy_idle=enabled && error_mask==0 && pending_legacy==0 && !(locked && !owner) && !legacy_valid;
 assign rx_idle=enabled && error_mask==0 && pending_rx==0 && !(locked && owner) && !rx_valid;
 always @(posedge clk)begin
  faults<=faults|error_mask;
  fatal_level<=fatal_level || (faults|error_mask)!=0;
  // A drop and TERM on the same edge invalidate attribution immediately.
  // Keep only the previously established completed prefix. Fatal fences BOTH
  // inputs, including legacy control, until a fresh instance/lifetime exists.
  if(enabled && error_mask==0)begin
   if(push || !locked && !m_valid)frame_age<=0;
   else if(locked)frame_age<=frame_age+1'b1;
   else frame_age<=1;
   if(term || count==0)wire_age<=0;else wire_age<=wire_age+1'b1;
   in_wire<=next_in_wire;
   if(m_valid)begin
    locked<=1;owner<=choose;
    if(push)begin locked<=0;prefer_rx<=!choose;end
   end
   case({push,term})2'b10:count<=count+1'b1;2'b01:count<=count-1'b1;default:begin end endcase
   if(push)begin
    owners[wr]<=choose;wr<=wr+1'b1;
    if(choose)rx_enqueued<=rx_enqueued+1'b1;else legacy_enqueued<=legacy_enqueued+1'b1;
   end
   if(term)begin
    rd<=rd+1'b1;
    if(owners[rd])rx_completed<=rx_completed+1'b1;else legacy_completed<=legacy_completed+1'b1;
   end
   case({push && !choose,term && !owners[rd]})
    2'b10:pending_legacy<=pending_legacy+1'b1;2'b01:pending_legacy<=pending_legacy-1'b1;default:begin end
   endcase
   case({push && choose,term && owners[rd]})
    2'b10:pending_rx<=pending_rx+1'b1;2'b01:pending_rx<=pending_rx-1'b1;default:begin end
   endcase
  end
 end
endmodule
