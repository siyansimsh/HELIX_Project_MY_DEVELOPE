// Serialize grids against the pinned P3 single-frame DAC contract.
// A single RF-clock owner feeds this port. The downstream buffer validates
// length/LAST. Finish the admitted grid while busy rises, then wait for idle.
module helix_p3_grid_admission(
 input wire clk,resetn,p3_busy,p3_permit,
 input wire [63:0] s_data,input wire [7:0] s_keep,
 input wire s_valid,s_last,output wire s_ready,
 output wire [63:0] m_data,output wire [7:0] m_keep,
 output wire m_valid,m_last,input wire m_ready,
 output reg frame_active=0,aborted=0,
 output reg [63:0] admitted_frames=0
);
 wire admit=resetn&&p3_permit&&!aborted&&(frame_active||!p3_busy);
 assign m_data=s_data;assign m_keep=s_keep;assign m_last=s_last;
 assign m_valid=s_valid&&admit;assign s_ready=m_ready&&admit;
 always @(posedge clk)begin
  if(!resetn)begin frame_active<=0;aborted<=0;admitted_frames<=0;end
  else begin
   if(frame_active&&!p3_permit)aborted<=1;
   if(s_valid&&s_ready)begin
    frame_active<=!s_last;
    if(s_last)admitted_frames<=admitted_frames+1;
   end
  end
 end
endmodule
