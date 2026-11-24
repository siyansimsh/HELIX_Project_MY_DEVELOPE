`timescale 1ns/1ps
// TGP1: RF-domain guard for the pinned TX OFDM and P3 upsample register slaves.
// Only digital profile words are permitted; the old P3 ARM address is denied.
module tx_profile_guard(
 input wire rf_clk,cfg_rf_resetn,ctrl_clk,cfg_ctrl_resetn,tx_active,
 input wire [11:0] s_awaddr,s_araddr,input wire s_awvalid,s_wvalid,s_arvalid,
 output wire s_awready,s_wready,s_arready,input wire [31:0] s_wdata,input wire [3:0] s_wstrb,
 output reg [1:0] s_bresp=0,s_rresp=0,output reg s_bvalid=0,s_rvalid=0,
 output reg [31:0] s_rdata=0,input wire s_bready,s_rready,
 output wire m_target,output wire [3:0] m_awaddr,m_araddr,
 output wire m_awvalid,m_wvalid,m_bready,m_arvalid,m_rready,
 output wire [31:0] m_wdata,output wire [3:0] m_wstrb,
 input wire m_awready,m_wready,m_bvalid,m_arready,m_rvalid,
 input wire [1:0] m_bresp,m_rresp,input wire [31:0] m_rdata,
 output wire profile_ready,output wire [63:0] profile_version,
 output reg locked=0,sealed=0,output reg [31:0] faults=0
);
 localparam [31:0] F_ADDRESS=1,F_STROBE=2,F_VALUE=4,F_ORDER=8,F_LOCKED=16,F_RESET=32,F_SLAVE=64,F_READBACK=128;
 localparam IDLE=0,WRITE=1,WRITE_B=2,B_RESPONSE=3,READ_AR=4,READ_R=5,R_RESPONSE=6,SEAL_AR=7,SEAL_R=8,SETTLE=9;
 reg [3:0] state=0;reg aw_have=0,w_have=0,aw_done=0,w_done=0;
 reg [11:0] wa=0,ra=0;reg [31:0] wd=0;reg [3:0] ws=0,seen=0;
 reg [1:0] seal_index=0;reg [2:0] settle=0;reg [31:0] observed[0:3];
 reg ctrl_ever=0,rf_ever=0,ctrl_event=0,rf_event=0,ctrl_poison=0;
 always @(posedge ctrl_clk or negedge cfg_ctrl_resetn)
  if(!cfg_ctrl_resetn)ctrl_event<=1;else if(!ctrl_ever)ctrl_event<=0;
 always @(posedge rf_clk or negedge cfg_rf_resetn)
  if(!cfg_rf_resetn)rf_event<=1;else if(!rf_ever)rf_event<=0;
 always @(posedge ctrl_clk)begin
  if(cfg_ctrl_resetn)ctrl_ever<=1;
  if(ctrl_ever&&(!cfg_ctrl_resetn||ctrl_event))ctrl_poison<=1;
 end
 (* ASYNC_REG="TRUE" *) reg [2:0] ctrl_sync=0;
 always @(posedge rf_clk)begin
  if(cfg_rf_resetn)rf_ever<=1;
  ctrl_sync<={ctrl_sync[1:0],ctrl_poison};
 end
 wire [31:0] retained=faults|((ctrl_sync[2]||(rf_ever&&(!cfg_rf_resetn||rf_event)))?F_RESET:32'd0);
 assign profile_ready=sealed&&(retained&~F_READBACK)==0&&cfg_rf_resetn;
 assign profile_version=profile_ready?{observed[1],observed[0]}:64'd0;
 function automatic [2:0] index_of(input [11:0] address);
  case(address)12'h000:index_of=0;12'h004:index_of=1;12'h100:index_of=2;12'h104:index_of=3;default:index_of=7;endcase
 endfunction
 function automatic [31:0] expected(input [1:0] index);
  case(index)0:expected=32'h003890c8;1:expected=32'h00026b66;2:expected=0;3:expected=1;endcase
 endfunction
 wire sealing=state==SEAL_AR||state==SEAL_R;
 assign m_target=sealing?seal_index[1]:(state==READ_AR||state==READ_R)?ra[8]:wa[8];
 assign m_awaddr=wa[3:0];assign m_wdata=wd;assign m_wstrb=15;
 assign m_awvalid=cfg_rf_resetn&&state==WRITE&&!aw_done;
 assign m_wvalid=cfg_rf_resetn&&state==WRITE&&!w_done;
 assign m_bready=cfg_rf_resetn&&state==WRITE_B;
 assign m_araddr=sealing?{1'b0,seal_index[0],2'b00}:ra[3:0];
 assign m_arvalid=cfg_rf_resetn&&(state==READ_AR||state==SEAL_AR);
 assign m_rready=cfg_rf_resetn&&(state==READ_R||state==SEAL_R);
 assign s_awready=cfg_rf_resetn&&state==IDLE&&!aw_have;
 assign s_wready=cfg_rf_resetn&&state==IDLE&&!w_have;
 assign s_arready=cfg_rf_resetn&&state==IDLE&&!aw_have&&!w_have&&!s_awvalid&&!s_wvalid;
 reg [31:0] errors;integer i;
 initial for(i=0;i<4;i=i+1)observed[i]=0;
 always @(posedge rf_clk)begin
  errors=0;
  if(!cfg_rf_resetn)begin state<=IDLE;aw_have<=0;w_have<=0;aw_done<=0;w_done<=0;s_bvalid<=0;s_rvalid<=0;end
  else begin
   if(s_awvalid&&s_awready)begin wa<=s_awaddr;aw_have<=1;end
   if(s_wvalid&&s_wready)begin wd<=s_wdata;ws<=s_wstrb;w_have<=1;end
   case(state)
    IDLE:begin
     if(aw_have&&w_have)begin
      aw_have<=0;w_have<=0;s_bresp<=2;s_bvalid<=1;state<=B_RESPONSE;
      if(ws==0)s_bresp<=0;
      else if(ws!=15)errors=F_STROBE;
      else if(retained!=0)begin end
      else if(locked)errors=F_LOCKED;
      else if(tx_active)errors=F_ORDER;
      else if(index_of(wa)!=7)begin
       if(wd!=expected(index_of(wa)))errors=F_VALUE;
       else begin aw_done<=0;w_done<=0;s_bvalid<=0;state<=WRITE;end
      end else if(wa==12'h200)begin
       locked<=1;
       if(wd!=1)errors=F_VALUE;
       else if(seen!=15)errors=F_ORDER;
       else begin seal_index<=0;s_bvalid<=0;state<=SEAL_AR;end
      end else errors=F_ADDRESS;
     end else if(s_arvalid&&s_arready)begin
      ra<=s_araddr;s_rdata<=0;s_rresp<=0;s_rvalid<=1;state<=R_RESPONSE;
      if(index_of(s_araddr)!=7)begin s_rvalid<=0;state<=READ_AR;end
      else case(s_araddr)
       12'h200:s_rdata<={31'd0,locked};
       12'h204:s_rdata<={23'd0,retained!=0,state!=IDLE,sealed,seen,locked,profile_ready};
       12'h208:s_rdata<=retained;
       12'h20c:s_rdata<=32'h31504754;
       12'h210:s_rdata<=1;
       default:begin s_rresp<=2;errors=F_ADDRESS;end
      endcase
     end
    end
    WRITE:begin
     if(m_awvalid&&m_awready)aw_done<=1;
     if(m_wvalid&&m_wready)w_done<=1;
     if((aw_done||m_awready)&&(w_done||m_wready))state<=WRITE_B;
    end
    WRITE_B:if(m_bvalid)begin
     s_bvalid<=1;s_bresp<=m_bresp;state<=B_RESPONSE;
     if(m_bresp!=0)errors=F_SLAVE;else seen[index_of(wa)]<=1;
    end
    B_RESPONSE:if(s_bvalid&&s_bready)begin s_bvalid<=0;state<=IDLE;end
    READ_AR:if(m_arready)state<=READ_R;
    READ_R:if(m_rvalid)begin
     s_rvalid<=1;s_rresp<=m_rresp;s_rdata<=m_rdata;state<=R_RESPONSE;
     if(m_rresp!=0)errors=F_SLAVE;
    end
    R_RESPONSE:if(s_rvalid&&s_rready)begin s_rvalid<=0;state<=IDLE;end
    SEAL_AR:if(m_arready)state<=SEAL_R;
    SEAL_R:if(m_rvalid)begin
     if(m_rresp!=0||m_rdata!=expected(seal_index))begin
      errors=F_READBACK|(m_rresp!=0?F_SLAVE:0);s_bresp<=2;s_bvalid<=1;state<=B_RESPONSE;
     end else begin
      observed[seal_index]<=m_rdata;
      if(seal_index==3)begin settle<=0;state<=SETTLE;end
      else begin seal_index<=seal_index+1'b1;state<=SEAL_AR;end
     end
    end
    SETTLE:if(settle==3)begin
     if(retained==0)sealed<=1;
     s_bresp<=retained==0?0:2;s_bvalid<=1;state<=B_RESPONSE;
    end else settle<=settle+1'b1;
    default:begin errors=F_ORDER;state<=IDLE;end
   endcase
  end
  faults<=retained|errors;
 end
endmodule
