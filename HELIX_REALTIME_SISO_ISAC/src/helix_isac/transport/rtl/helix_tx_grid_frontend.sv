// Fixed canonical 1740x14 / QPSK / DMRS2 / SSB8..11 / PTRS24 profile.
// The reference HLS emits an undefined high lane at the odd PDSCH tail and
// may accept next-frame data before its frame boundary. This frontend owns
// exactly one frame, keeps START stable until handshake, and constructs the
// final high lane exclusively from the actual accepted last PDSCH element.
// profile_bound is a loop-domain attestation, not a physical CSR mapping.
module helix_tx_grid_frontend(
 input wire ap_clk,ap_rst_n,profile_bound,
 input wire [6:0] s_axi_BUS_A_AWADDR,input wire s_axi_BUS_A_AWVALID,output wire s_axi_BUS_A_AWREADY,
 input wire [31:0] s_axi_BUS_A_WDATA,input wire [3:0] s_axi_BUS_A_WSTRB,input wire s_axi_BUS_A_WVALID,output wire s_axi_BUS_A_WREADY,
 output wire [1:0] s_axi_BUS_A_BRESP,output wire s_axi_BUS_A_BVALID,input wire s_axi_BUS_A_BREADY,
 input wire [6:0] s_axi_BUS_A_ARADDR,input wire s_axi_BUS_A_ARVALID,output wire s_axi_BUS_A_ARREADY,
 output wire [31:0] s_axi_BUS_A_RDATA,output wire [1:0] s_axi_BUS_A_RRESP,output wire s_axi_BUS_A_RVALID,input wire s_axi_BUS_A_RREADY,
 input wire [63:0] pdschIn_TDATA,input wire [7:0] pdschIn_TKEEP,pdschIn_TSTRB,input wire pdschIn_TLAST,pdschIn_TVALID,output wire pdschIn_TREADY,
 input wire [63:0] ssbIn_TDATA,input wire [7:0] ssbIn_TKEEP,ssbIn_TSTRB,input wire ssbIn_TLAST,ssbIn_TVALID,output wire ssbIn_TREADY,
 output wire [63:0] gridOut_TDATA,output wire [7:0] gridOut_TKEEP,gridOut_TSTRB,output wire gridOut_TLAST,gridOut_TVALID,input wire gridOut_TREADY,
 output wire triggerOut,busyOut,output reg [3:0] faults=0,
 output reg [63:0] input_words=0,output_words=0,completed_frames=0
);
 localparam integer PDSCH_WORDS=10934,GRID_WORDS=12180;
 reg [13:0] in_count=0,out_count=0;reg [8:0] ssb_count=0;reg tail_valid=0;reg [15:0] tail_i=0,tail_q=0;
 wire healthy=ap_rst_n&&profile_bound&&!faults;
 wire last_input=in_count==PDSCH_WORDS-1;
 wire [7:0] required_keep=last_input?8'h33:8'hff;
 wire input_bad=pdschIn_TLAST!=last_input || (pdschIn_TKEEP&required_keep)!=required_keep || (pdschIn_TSTRB&required_keep)!=required_keep;
 wire hready,hvalid,hlast,oready;wire [71:0] hdata;wire [8:0] hkeep,hstrb;
 wire admit=healthy&&in_count<PDSCH_WORDS;
 assign pdschIn_TREADY=admit&&hready;
 wire accept_input=pdschIn_TVALID&&pdschIn_TREADY;
 wire ssb_admit=healthy&&in_count!=0&&ssb_count<504;
 wire ssb_bad=ssbIn_TLAST!=(ssb_count==503)||ssbIn_TKEEP!=8'hff||ssbIn_TSTRB!=8'hff;
 wire take_ssb=ssbIn_TVALID&&ssbIn_TREADY;
 wire poison_ssb=take_ssb&&ssb_bad;
 wire poison_input=(accept_input&&input_bad)||poison_ssb;
 wire last_output=out_count==GRID_WORDS-1;
// The pinned HLS hardwires STRB=0. This fixed full-data profile exports
 // STRB=KEEP instead; any other HLS STRB value is outside this contract.
 wire output_bad=hvalid&&(hlast!=last_output || hkeep[7:0]!=8'hff || hstrb[7:0]!=8'h00);
 wire have_tail=!last_output||(tail_valid&&in_count==PDSCH_WORDS&&ssb_count==504);
 assign gridOut_TVALID=healthy&&hvalid&&have_tail&&!output_bad&&!poison_input;
 assign oready=healthy&&gridOut_TREADY&&have_tail&&!output_bad&&!poison_input;
 assign gridOut_TDATA=last_output?{tail_q,hdata[47:32],tail_i,hdata[15:0]}:hdata[63:0];
 assign gridOut_TKEEP=hkeep[7:0];assign gridOut_TSTRB=8'hff;assign gridOut_TLAST=hlast;
 assign triggerOut=gridOut_TVALID&&out_count==0;
 assign busyOut=in_count!=0||out_count!=0||tail_valid;
 wire [63:0] input_data=last_input?(pdschIn_TDATA&64'h0000ffff0000ffff):pdschIn_TDATA;
 wire core_ssb_ready;
 assign ssbIn_TREADY=ssb_admit&&core_ssb_ready&&!(accept_input&&input_bad);
 txBuildGrid core(
 .ap_clk(ap_clk),.ap_rst_n(ap_rst_n),
 .s_axi_BUS_A_AWADDR(s_axi_BUS_A_AWADDR),.s_axi_BUS_A_AWVALID(s_axi_BUS_A_AWVALID),.s_axi_BUS_A_AWREADY(s_axi_BUS_A_AWREADY),
 .s_axi_BUS_A_WDATA(s_axi_BUS_A_WDATA),.s_axi_BUS_A_WSTRB(s_axi_BUS_A_WSTRB),.s_axi_BUS_A_WVALID(s_axi_BUS_A_WVALID),.s_axi_BUS_A_WREADY(s_axi_BUS_A_WREADY),
 .s_axi_BUS_A_BRESP(s_axi_BUS_A_BRESP),.s_axi_BUS_A_BVALID(s_axi_BUS_A_BVALID),.s_axi_BUS_A_BREADY(s_axi_BUS_A_BREADY),
 .s_axi_BUS_A_ARADDR(s_axi_BUS_A_ARADDR),.s_axi_BUS_A_ARVALID(s_axi_BUS_A_ARVALID),.s_axi_BUS_A_ARREADY(s_axi_BUS_A_ARREADY),
 .s_axi_BUS_A_RDATA(s_axi_BUS_A_RDATA),.s_axi_BUS_A_RRESP(s_axi_BUS_A_RRESP),.s_axi_BUS_A_RVALID(s_axi_BUS_A_RVALID),.s_axi_BUS_A_RREADY(s_axi_BUS_A_RREADY),
 .pdschIn_TDATA({7'd0,in_count==0,input_data}),.pdschIn_TKEEP(9'h1ff),.pdschIn_TSTRB(9'h1ff),.pdschIn_TLAST(pdschIn_TLAST),
 .pdschIn_TVALID(pdschIn_TVALID&&admit&&!input_bad),.pdschIn_TREADY(hready),
 .ssbIn_TDATA(ssbIn_TDATA),.ssbIn_TKEEP(ssbIn_TKEEP),.ssbIn_TSTRB(ssbIn_TSTRB),.ssbIn_TLAST(ssbIn_TLAST),.ssbIn_TVALID(ssbIn_TVALID&&ssb_admit&&!ssb_bad&&!(accept_input&&input_bad)),.ssbIn_TREADY(core_ssb_ready),
 .gridOut_TDATA(hdata),.gridOut_TKEEP(hkeep),.gridOut_TSTRB(hstrb),.gridOut_TLAST(hlast),.gridOut_TVALID(hvalid),.gridOut_TREADY(oready));
 always @(posedge ap_clk)begin
  if(!ap_rst_n)begin in_count<=0;out_count<=0;ssb_count<=0;tail_valid<=0;tail_i<=0;tail_q<=0;faults<=0;input_words<=0;output_words<=0;completed_frames<=0;end
  else begin
   if(accept_input&&input_bad)faults[0]<=1;
   if(poison_ssb)faults[3]<=1;
   if(take_ssb&&!ssb_bad)ssb_count<=ssb_count+1;
   if(healthy&&output_bad)faults[1]<=1;
   if(busyOut&&!profile_bound)faults[2]<=1;
   if(accept_input&&!input_bad)begin
    in_count<=in_count+1;input_words<=input_words+1;
    if(last_input)begin tail_valid<=1;tail_i<=pdschIn_TDATA[15:0];tail_q<=pdschIn_TDATA[47:32];end
   end
   if(gridOut_TVALID&&gridOut_TREADY)begin
    output_words<=output_words+1;
    if(last_output)begin out_count<=0;in_count<=0;ssb_count<=0;tail_valid<=0;completed_frames<=completed_frames+1;end
    else out_count<=out_count+1;
   end
  end
 end
endmodule
