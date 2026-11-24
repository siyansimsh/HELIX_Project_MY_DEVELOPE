`timescale 1ns/1ps
// One store-and-forward MAC, three independent frame-completion owners.
// Lane0 HRT, lane1 legacy Ethernet, lane2 RXR1. All ports use udp_clk.
// Digital TERM retires one queued frame; no PHY/remote/RF completion claim.
module three_stream_mac_owner #(
 parameter OWNER_BITS=3,
 parameter [31:0] FRAME_DEADLINE_CYCLES=1048576,WIRE_DEADLINE_CYCLES=1048576
)(
 input wire clk,resetn,
 input wire [191:0] s_data,input wire [23:0] s_keep,
 input wire [2:0] s_valid,s_last,s_user,output wire [2:0] s_ready,
 output wire [63:0] m_data,output wire [7:0] m_keep,
 output wire m_valid,m_last,m_user,input wire m_ready,
 input wire [63:0] xgmii_data,input wire [7:0] xgmii_ctrl,
 input wire mac_bad_frame,mac_overflow,mac_underflow,
 output reg [191:0] enqueued=0,completed=0,
 output wire [2:0] idle,output reg [31:0] faults=0,
 output reg fatal_level=0,output wire [1:0] selected_owner,
 output wire [OWNER_BITS:0] pending_frames
);
 localparam DEPTH=1<<OWNER_BITS;
 initial if(OWNER_BITS<1 || OWNER_BITS>8)$fatal(1,"owner queue bits must be1..8");
 initial if(FRAME_DEADLINE_CYCLES<2 || WIRE_DEADLINE_CYCLES<2)$fatal(1,"owner budgets must be at least2 edges");
 reg armed=0,reset_event=0,locked=0,in_wire=0;
 reg [1:0] owner=0,prefer=0;reg [1:0] owners[0:DEPTH-1];
 reg [OWNER_BITS-1:0] wr=0,rd=0;
 reg [OWNER_BITS:0] count=0,pending[0:2];
 reg [31:0] frame_age=0,wire_age=0;
 reg [31:0] error_mask;reg next_in_wire,term;integer lane;reg [7:0] octet;
 initial for(integer k=0;k<3;k=k+1)pending[k]=0;
 always @(posedge clk)if(resetn)armed<=1;
 always @(posedge clk or negedge resetn)
  if(!resetn)reset_event<=1;else if(!armed)reset_event<=0;
 reg [1:0] choose;reg found;integer offset,index;
 always @* begin
  choose=owner;found=locked;
  if(!locked)begin
   choose=prefer;
   for(offset=0;offset<3;offset=offset+1)begin
    index=prefer+offset;if(index>=3)index=index-3;
    if(!found && s_valid[index])begin choose=index;found=1;end
   end
  end
 end
 wire enabled=armed && resetn && !reset_event && faults==0;
 wire room=locked || count<DEPTH;
 assign selected_owner=choose;assign pending_frames=count;
 assign m_data=s_data[choose*64+:64];assign m_keep=s_keep[choose*8+:8];
 assign m_last=s_last[choose];assign m_user=s_user[choose];
 assign m_valid=enabled && room && found && s_valid[choose];
 for(genvar k=0;k<3;k=k+1)begin:ports
  assign s_ready[k]=enabled && room && choose==k && m_ready;
  assign idle[k]=enabled && error_mask==0 && pending[k]==0 && !(locked && owner==k) && !s_valid[k];
 end
 wire fire=m_valid && m_ready,push=fire && m_last;
 always @* begin
  error_mask=0;next_in_wire=in_wire;term=0;octet=0;
  if(armed && reset_event)error_mask=error_mask|32'h1;
  if(armed && resetn && !reset_event)begin
   if(mac_bad_frame)error_mask=error_mask|32'h2;
   if(mac_overflow)error_mask=error_mask|32'h4;
   if(mac_underflow)error_mask=error_mask|32'h8;
   if(fire && (m_user || m_keep==0 || (!m_last && m_keep!=255) ||
      (m_last && (m_keep & (m_keep+8'd1))!=0)))error_mask=error_mask|32'h10;
   if(push && count==DEPTH)error_mask=error_mask|32'h20;
   if(!locked && found && enqueued[choose*64+:64]==64'hffffffffffffffff)error_mask=error_mask|32'h40;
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
   if(term && count!=0 && completed[owners[rd]*64+:64]==64'hffffffffffffffff)error_mask=error_mask|32'h40;
   if(locked && (frame_age>=FRAME_DEADLINE_CYCLES || frame_age==FRAME_DEADLINE_CYCLES-1 && !push))error_mask=error_mask|32'h100;
   if(count!=0 && (wire_age>=WIRE_DEADLINE_CYCLES || wire_age==WIRE_DEADLINE_CYCLES-1 && !term))error_mask=error_mask|32'h200;
  end
 end
 always @(posedge clk)begin
  faults<=faults|error_mask;fatal_level<=fatal_level || (faults|error_mask)!=0;
  if(enabled && error_mask==0)begin
   if(push || !locked && !m_valid)frame_age<=0;else if(locked)frame_age<=frame_age+1'b1;else frame_age<=1;
   if(term || count==0)wire_age<=0;else wire_age<=wire_age+1'b1;
   in_wire<=next_in_wire;
   if(m_valid)begin
    locked<=1;owner<=choose;
    if(push)begin locked<=0;prefer<=choose==2?0:choose+1'b1;end
   end
   case({push,term})2'b10:count<=count+1'b1;2'b01:count<=count-1'b1;default:begin end endcase
   if(push)begin owners[wr]<=choose;wr<=wr+1'b1;enqueued[choose*64+:64]<=enqueued[choose*64+:64]+1'b1;end
   if(term)begin rd<=rd+1'b1;completed[owners[rd]*64+:64]<=completed[owners[rd]*64+:64]+1'b1;end
   for(integer k=0;k<3;k=k+1)begin
    case({push && choose==k,term && owners[rd]==k})
     2'b10:pending[k]<=pending[k]+1'b1;2'b01:pending[k]<=pending[k]-1'b1;default:begin end
    endcase
   end
  end
 end
endmodule
