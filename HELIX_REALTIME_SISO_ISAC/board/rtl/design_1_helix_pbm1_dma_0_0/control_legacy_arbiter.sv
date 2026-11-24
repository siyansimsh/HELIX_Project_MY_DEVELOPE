`timescale 1ns/1ps
// Whole Ethernet frames: legacy + HRC -> existing non-RXM1 owner lane.
// The downstream rxm1_mac_boundary retains RXM1/non-RXM1 wire attribution.
// idle below is ingress-only, never XGMII drain or a remote reply ACK.
module control_legacy_arbiter(
 input wire clk,resetn,
 input wire [63:0] legacy_data,input wire [7:0] legacy_keep,
 input wire legacy_valid,legacy_last,legacy_user,output wire legacy_ready,
 input wire [63:0] control_data,input wire [7:0] control_keep,
 input wire control_valid,control_last,control_user,output wire control_ready,
 output wire [63:0] m_data,output wire [7:0] m_keep,
 output wire m_valid,m_last,m_user,input wire m_ready,
 output wire selected_control,output wire idle
);
 reg locked=0,owner=0,prefer_control=1;
 wire choose=locked?owner:control_valid && (!legacy_valid || prefer_control);
 assign selected_control=choose;
 assign m_data=choose?control_data:legacy_data;assign m_keep=choose?control_keep:legacy_keep;
 assign m_last=choose?control_last:legacy_last;assign m_user=choose?control_user:legacy_user;
 assign m_valid=resetn && (choose?control_valid:legacy_valid);
 assign control_ready=resetn && choose && m_ready;
 assign legacy_ready=resetn && !choose && m_ready;
 assign idle=resetn && !locked && !control_valid && !legacy_valid;
 always @(posedge clk)begin
  if(!resetn)begin locked<=0;owner<=0;prefer_control<=1;end
  else if(m_valid && m_ready && m_last)begin locked<=0;prefer_control<=!choose;end
  else if(m_valid)begin locked<=1;owner<=choose;end
 end
endmodule
