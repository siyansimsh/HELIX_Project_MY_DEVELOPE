`timescale 1ns/1ps
// RF-domain transaction guard for the pinned OFDM_DEMOD_AXI_LITE slave.
// One configuration lifetime; reset clears bus handshakes, never qualification
// history. No physical address, carrier, RF time or phase qualification here.
module fft_config_guard_cp400_001 (
 input wire rf_clk,cfg_rf_resetn,ctrl_clk,cfg_ctrl_resetn,data_release_request,
 input wire [11:0] s_awaddr,s_araddr,
 input wire s_awvalid,output wire s_awready,input wire [31:0] s_wdata,input wire [3:0] s_wstrb,
 input wire s_wvalid,output wire s_wready,output reg [1:0] s_bresp=0,output reg s_bvalid=0,input wire s_bready,
 input wire s_arvalid,output wire s_arready,output reg [31:0] s_rdata=0,output reg [1:0] s_rresp=0,output reg s_rvalid=0,input wire s_rready,
 output wire [3:0] m_awaddr,m_araddr,
 output wire m_awvalid,input wire m_awready,output wire [31:0] m_wdata,output wire [3:0] m_wstrb,
 output wire m_wvalid,input wire m_wready,input wire [1:0] m_bresp,input wire m_bvalid,output wire m_bready,
 output wire m_arvalid,input wire m_arready,input wire [31:0] m_rdata,input wire [1:0] m_rresp,input wire m_rvalid,output wire m_rready,
 output wire profile_ready,output reg locked=0,sealed=0,output reg [31:0] faults=0
);
 localparam [31:0] CP=400|(144<<9)|(14<<18), BINS=153|(1894<<12);
 localparam [31:0] F_ADDRESS=1,F_STROBE=2,F_VALUE=4,F_ORDER=8,F_LOCKED=16,F_RESET=32,F_SLAVE=64,F_READBACK=128;
 localparam IDLE=0,WRITE=1,WRITE_B=2,B_RESPONSE=3,READ_AR=4,READ_R=5,R_RESPONSE=6,
  SEAL_AR0=7,SEAL_R0=8,SEAL_AR1=9,SEAL_R1=10,SETTLE=11;
 reg [3:0] state=IDLE;reg aw_have=0,w_have=0,aw_done=0,w_done=0;
 reg [11:0] write_address=0,read_address=0;reg [31:0] write_data=0;reg [3:0] write_strobe=0;
 reg seen_cp=0,seen_bins=0;reg [2:0] settle_cycles=0;
 // Async preset retains even a complete short warm reset with its clock stopped.
 // Initial reset is allowed; 'ever_up' is retained for the entire instance.
 reg ctrl_ever_up=0,rf_ever_up=0,ctrl_reset_event=0,rf_reset_event=0;
 wire ctrl_runtime_reset=ctrl_ever_up && !cfg_ctrl_resetn;
 wire rf_runtime_reset=rf_ever_up && !cfg_rf_resetn;
 always @(posedge ctrl_clk)if(cfg_ctrl_resetn)ctrl_ever_up<=1;
 always @(posedge rf_clk)if(cfg_rf_resetn)rf_ever_up<=1;
 always @(posedge ctrl_clk or posedge ctrl_runtime_reset)if(ctrl_runtime_reset)ctrl_reset_event<=1;
 always @(posedge rf_clk or posedge rf_runtime_reset)if(rf_runtime_reset)rf_reset_event<=1;
 (* ASYNC_REG="TRUE" *) reg [2:0] ctrl_reset_sync=0;
 always @(posedge rf_clk)ctrl_reset_sync<={ctrl_reset_sync[1:0],ctrl_reset_event};
 wire runtime_invalidation=ctrl_reset_sync[2] || rf_reset_event || rf_runtime_reset;
 wire [31:0] retained_faults=faults | (runtime_invalidation ? F_RESET:32'd0);
 // Update the sticky qualifier with the same errors that update the vector.
 // The live reset terms still invalidate admission before the next RF edge.
 reg retained_fault_seen=0;
 assign profile_ready=sealed && !retained_fault_seen && !runtime_invalidation && cfg_rf_resetn;
 assign s_awready=cfg_rf_resetn && state==IDLE && !aw_have;
 assign s_wready=cfg_rf_resetn && state==IDLE && !w_have;
 // Reserve the original read slave until its single response is consumed.
 // Writes take priority; an incomplete AW/W pair cannot be bypassed by AR.
 assign s_arready=cfg_rf_resetn && state==IDLE && !aw_have && !w_have && !s_awvalid && !s_wvalid;
 assign m_awaddr=write_address[3:0];assign m_wdata=write_data;assign m_wstrb=4'hf;
 assign m_awvalid=cfg_rf_resetn && state==WRITE && !aw_done;
 assign m_wvalid=cfg_rf_resetn && state==WRITE && !w_done;
 assign m_bready=cfg_rf_resetn && state==WRITE_B;
 assign m_araddr=state==SEAL_AR1 ? 4'd4 : state==SEAL_AR0 ? 4'd0 : read_address[3:0];
 assign m_arvalid=cfg_rf_resetn && (state==READ_AR || state==SEAL_AR0 || state==SEAL_AR1);
 assign m_rready=cfg_rf_resetn && (state==READ_R || state==SEAL_R0 || state==SEAL_R1);
 reg [31:0] errors;
 always @(posedge rf_clk)begin
  errors=0;
  if(!cfg_rf_resetn)begin
   state<=IDLE;aw_have<=0;w_have<=0;aw_done<=0;w_done<=0;s_bvalid<=0;s_rvalid<=0;
  end else begin
   if(s_awvalid && s_awready)begin write_address<=s_awaddr;aw_have<=1;end
   if(s_wvalid && s_wready)begin write_data<=s_wdata;write_strobe<=s_wstrb;w_have<=1;end
   case(state)
    IDLE:begin
     if(aw_have && w_have)begin
      aw_have<=0;w_have<=0;s_bresp<=2;s_bvalid<=1;state<=B_RESPONSE;
      // AXI zero-strobe is a no-op, including after seal/fault.
      if(write_strobe==0)s_bresp<=0;
      else if(write_strobe!=15)errors=errors|F_STROBE;
      else if(retained_faults!=0)begin end
      else if(locked)errors=errors|F_LOCKED;
      else if(data_release_request)errors=errors|F_ORDER;
      else if(write_address==0 || write_address==4)begin
       if(write_data!=(write_address==0 ? CP:BINS))errors=errors|F_VALUE;
       else begin aw_done<=0;w_done<=0;s_bvalid<=0;state<=WRITE;end
      end else if(write_address==8)begin
       locked<=1;
       if(write_data!=1)errors=errors|F_VALUE;
       else if(!seen_cp || !seen_bins)errors=errors|F_ORDER;
       else begin s_bvalid<=0;state<=SEAL_AR0;end
      end else errors=errors|F_ADDRESS;
     end else if(s_arvalid && s_arready)begin
      read_address<=s_araddr;s_rresp<=0;s_rdata<=0;s_rvalid<=1;state<=R_RESPONSE;
      case(s_araddr)
       0,4:begin s_rvalid<=0;state<=READ_AR;end
       8:s_rdata<={31'd0,locked};
       12:s_rdata<={25'd0,retained_faults!=0,state!=IDLE,sealed,seen_bins,seen_cp,locked,profile_ready};
       16:s_rdata<=retained_faults;
       20:s_rdata<=32'h46434731; // FCG1, symbolic ABI only
       24:s_rdata<=1;
       default:begin s_rresp<=2;errors=errors|F_ADDRESS;end
      endcase
     end
    end
    WRITE:begin
     if(m_awvalid && m_awready)aw_done<=1;
     if(m_wvalid && m_wready)w_done<=1;
     if((aw_done || m_awready) && (w_done || m_wready))state<=WRITE_B;
    end
    WRITE_B:if(m_bvalid)begin
     s_bvalid<=1;s_bresp<=m_bresp;state<=B_RESPONSE;
     if(m_bresp!=0)errors=errors|F_SLAVE;
     else if(write_address==0)seen_cp<=1;else seen_bins<=1;
    end
    B_RESPONSE:if(s_bvalid && s_bready)begin s_bvalid<=0;state<=IDLE;end
    READ_AR:if(m_arready)state<=READ_R;
    READ_R:if(m_rvalid)begin
     s_rvalid<=1;s_rdata<=m_rdata;s_rresp<=m_rresp;state<=R_RESPONSE;
     if(m_rresp!=0)errors=errors|F_SLAVE;
    end
    R_RESPONSE:if(s_rvalid && s_rready)begin s_rvalid<=0;state<=IDLE;end
    SEAL_AR0:if(m_arready)state<=SEAL_R0;
    SEAL_AR1:if(m_arready)state<=SEAL_R1;
    SEAL_R0,SEAL_R1:if(m_rvalid)begin
     if(m_rresp!=0 || m_rdata!=(state==SEAL_R0 ? CP:BINS))begin
      errors=errors|F_READBACK|(m_rresp!=0 ? F_SLAVE:32'd0);s_bresp<=2;s_bvalid<=1;state<=B_RESPONSE;
     end else if(state==SEAL_R0)state<=SEAL_AR1;
     else begin settle_cycles<=0;state<=SETTLE;end
    end
    SETTLE:begin
     if(settle_cycles==3)begin
      if(retained_faults==0)sealed<=1;
      s_bresp<=retained_faults==0 ? 0:2;s_bvalid<=1;state<=B_RESPONSE;
     end else settle_cycles<=settle_cycles+1;
    end
    default:begin errors=errors|F_ORDER;state<=IDLE;end
   endcase
  end
  faults<=retained_faults|errors;
  retained_fault_seen<=retained_fault_seen || runtime_invalidation || errors!=0;
 end
endmodule
