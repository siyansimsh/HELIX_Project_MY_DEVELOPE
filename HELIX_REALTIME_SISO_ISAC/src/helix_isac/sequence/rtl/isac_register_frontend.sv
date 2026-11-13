`timescale 1ns/1ps
// Symbolic 4KiB window only. No board base address or RF control registers.
module isac_register_frontend (
 input wire axi_clk,axi_resetn,
 input wire [11:0] s_awaddr,input wire s_awvalid,output wire s_awready,
 input wire [31:0] s_wdata,input wire [3:0] s_wstrb,input wire s_wvalid,output wire s_wready,
 output reg [1:0] s_bresp,output reg s_bvalid,input wire s_bready,
 input wire [11:0] s_araddr,input wire s_arvalid,output wire s_arready,
 output reg [31:0] s_rdata,output reg [1:0] s_rresp,output reg s_rvalid,input wire s_rready,
 input wire snapshot_ready,bank_valid,snapshot_fault,
 input wire [1023:0] bank_words,
 input wire bind_ready,bind_busy,bound_axi,bind_fault,
 input wire [63:0] nonce_axi,
 output wire latch_valid,release_valid,bind_valid,
 output wire [63:0] latch_cookie,release_cookie,bind_nonce
);
 localparam [31:0] F_DECODE=1,F_STROBE=2,F_STAGE=4,F_COMMAND=8,F_PORT=16,F_BIND=32,F_AXI_RESET=64,F_EXHAUST=128;
 reg aw_have=0,w_have=0;reg [11:0] aw_hold=0;reg [31:0] w_hold=0;reg [3:0] strb_hold=0;
 reg [63:0] cookie_stage=0,nonce_stage=0,last_cookie=0,bus_epoch=0,info_generation=0;
 reg [1:0] cookie_mask=0,nonce_mask=0;
 reg [31:0] faults=0;reg [31:0] new_faults;
 reg reset_seen=0,ever_up=0,info_held=0;
 reg [511:0] info_words=0;
 initial begin s_bvalid=0;s_bresp=0;s_rvalid=0;s_rresp=0;s_rdata=0;end
 assign s_awready=axi_resetn && !aw_have && !s_bvalid;
 assign s_wready=axi_resetn && !w_have && !s_bvalid;
 assign s_arready=axi_resetn && !s_rvalid;
 wire [31:0] live_faults=faults | (snapshot_fault ? F_PORT:0) | (bind_fault ? F_BIND:0);
 wire metadata_idle=snapshot_ready && !bank_valid && !bind_busy;
 wire host_ready=metadata_idle && bound_axi && !info_held && live_faults==0;
 wire [31:0] status={25'd0,metadata_idle,info_held,bind_busy,bound_axi,(live_faults!=0),bank_valid,host_ready};
 wire fire=axi_resetn && aw_have && w_have && !s_bvalid;
 wire full_command=fire && aw_hold==12'h020 && strb_hold==4'hf;
 wire snapshot_ok=cookie_mask==3 && cookie_stage>last_cookie && host_ready;
 wire release_ok=cookie_mask==3 && cookie_stage==last_cookie && bank_valid && !info_held && live_faults==0;
 wire binding_ok=nonce_mask==3 && nonce_stage!=0 && bind_ready && metadata_idle && !info_held && last_cookie==0 && live_faults==0;
 assign latch_valid=full_command && w_hold==4 && snapshot_ok;
 assign release_valid=full_command && w_hold==5 && release_ok;
 assign bind_valid=full_command && w_hold==3 && binding_ok;
 assign latch_cookie=cookie_stage;assign release_cookie=cookie_stage;assign bind_nonce=nonce_stage;
 always @(posedge axi_clk) begin
  new_faults=0;
  if(!axi_resetn)begin
   aw_have<=0;w_have<=0;s_bvalid<=0;s_rvalid<=0;cookie_mask<=0;nonce_mask<=0;
   if(!reset_seen)begin
    if(bus_epoch==64'hffffffffffffffff)new_faults=new_faults | F_EXHAUST;
    else bus_epoch<=bus_epoch+1'b1;
    if(ever_up)new_faults=new_faults | F_AXI_RESET | (bus_epoch==64'hffffffffffffffff ? F_EXHAUST:0);
   end
   reset_seen<=1;
  end else begin
   ever_up<=1;reset_seen<=0;
   if(s_bvalid && s_bready)s_bvalid<=0;
   if(s_rvalid && s_rready)s_rvalid<=0;
   if(s_awready && s_awvalid)begin aw_hold<=s_awaddr;aw_have<=1;end
   if(s_wready && s_wvalid)begin w_hold<=s_wdata;strb_hold<=s_wstrb;w_have<=1;end
   if(fire)begin
    aw_have<=0;w_have<=0;s_bvalid<=1;s_bresp<=0;
    if(strb_hold==0)begin end // AXI no-byte write is a no-op, never a command.
    else if(aw_hold[1:0]!=0)begin s_bresp<=2;new_faults=new_faults | F_DECODE;end
    else if(strb_hold!=4'hf)begin s_bresp<=2;new_faults=new_faults | F_STROBE;end
    else case(aw_hold)
     12'h010:begin cookie_stage[31:0]<=w_hold;cookie_mask[0]<=1;end
     12'h014:begin cookie_stage[63:32]<=w_hold;cookie_mask[1]<=1;end
     12'h018:begin nonce_stage[31:0]<=w_hold;nonce_mask[0]<=1;end
     12'h01c:begin nonce_stage[63:32]<=w_hold;nonce_mask[1]<=1;end
     12'h020:case(w_hold)
      1:begin
       if(info_held || cookie_mask!=0 || nonce_mask!=0 || info_generation==64'hffffffffffffffff)begin s_bresp<=2;new_faults=new_faults | ((cookie_mask!=0 || nonce_mask!=0) ? F_STAGE:(info_held ? F_COMMAND:F_EXHAUST));end
       else begin
        info_generation<=info_generation+1'b1;info_held<=1;info_words<=0;
        info_words[0*32+:32]<=32'h49535149;info_words[1*32+:32]<=32'h00010010;
        info_words[2*32+:32]<=status;info_words[3*32+:32]<=live_faults;
        info_words[4*32+:64]<=info_generation+1'b1;info_words[6*32+:64]<=last_cookie;
        info_words[8*32+:64]<=nonce_axi;info_words[10*32+:64]<=bus_epoch;
        info_words[12*32+:32]<=7;info_words[13*32+:32]<=32;
       end
      end
      2:begin
       if(cookie_mask!=3 || !info_held || cookie_stage!=info_generation)begin s_bresp<=2;new_faults=new_faults | (cookie_mask!=3 ? F_STAGE:F_COMMAND);end
       else begin info_held<=0;cookie_mask<=0;end
      end
      3:begin
       if(!binding_ok)begin s_bresp<=2;new_faults=new_faults | (nonce_mask!=3 ? F_STAGE:F_COMMAND);end
       else nonce_mask<=0;
      end
      4:begin
       if(!snapshot_ok)begin s_bresp<=2;new_faults=new_faults | (cookie_mask!=3 ? F_STAGE:F_COMMAND);end
       else begin cookie_mask<=0;last_cookie<=cookie_stage;end
      end
      5:begin
       if(!release_ok)begin s_bresp<=2;new_faults=new_faults | (cookie_mask!=3 ? F_STAGE:F_COMMAND);end
       else cookie_mask<=0;
      end
      default:begin s_bresp<=2;new_faults=new_faults | F_COMMAND;end
     endcase
     default:begin s_bresp<=2;new_faults=new_faults | F_DECODE;end
    endcase
   end
   if(s_arready && s_arvalid)begin
    s_rvalid<=1;s_rresp<=0;s_rdata<=0;
    if(s_araddr[1:0]!=0)begin s_rresp<=2;new_faults=new_faults | F_DECODE;end
    else if(s_araddr>=12'h040 && s_araddr<12'h080)begin
     if(info_held)s_rdata<=info_words[(s_araddr-12'h040)*8+:32];
     else begin s_rresp<=2;new_faults=new_faults | F_COMMAND;end
    end else if(s_araddr>=12'h100 && s_araddr<12'h180)begin
     if(bank_valid)s_rdata<=bank_words[(s_araddr-12'h100)*8+:32];
     else begin s_rresp<=2;new_faults=new_faults | F_COMMAND;end
    end else case(s_araddr)
     12'h000:s_rdata<=32'h49535152;
     12'h004:s_rdata<=32'h00010000;
     12'h008:s_rdata<=status;
     12'h00c:s_rdata<=live_faults;
     12'h024:s_rdata<={28'd0,nonce_mask,cookie_mask};
     default:begin s_rresp<=2;new_faults=new_faults | F_DECODE;end
    endcase
   end
  end
  faults<=live_faults | new_faults;
 end
endmodule
