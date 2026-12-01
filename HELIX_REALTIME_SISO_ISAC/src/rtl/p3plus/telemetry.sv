module p1_snapshot #(parameter W=32)(
 input wire sclk,dclk,input wire [W-1:0] value,output wire [W-1:0] view);
 reg [W-1:0] hold=0; reg send=0; wire ack;
 always @(posedge sclk) begin
   if(!send && !ack) begin hold<=value;send<=1;end
   else if(send && ack) send<=0;
 end
 xpm_cdc_handshake #(.DEST_EXT_HSK(0),.DEST_SYNC_FF(3),.SRC_SYNC_FF(3),
   .INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1),.WIDTH(W)) x(
   .src_clk(sclk),.src_in(hold),.src_send(send),.src_rcv(ack),
   .dest_clk(dclk),.dest_out(view),.dest_req(),.dest_ack(1'b0));
endmodule

module p1_rx_records #(parameter DEPTH=256)(
 input wire rf,axi,resetn,window_open,pop,
 output wire [31:0] status,seq,lo,hi,lost_axi);
 wire pushed; wire [63:0] stamp; wire [31:0] seq_rf;
 stamp_from_trigger timer(.clk(rf),.resetn(resetn),.trigger_out(window_open),
   .stamp(stamp),.seq(seq_rf),.pushed(pushed));
 wire full,empty,wr_busy,rd_busy;
 reg [31:0] lost=0;
 always @(posedge rf) begin
   if(!resetn) lost<=0;
   else if(pushed && (wr_busy||full)) lost<=lost+1'b1;
 end
 p1_snapshot losses(.sclk(rf),.dclk(axi),.value(lost),.view(lost_axi));
 wire [95:0] front;
 assign {seq,hi,lo}=empty||rd_busy ? 96'b0 : front;
 assign status={31'd0,!empty&&!rd_busy};
 xpm_fifo_async #(.FIFO_WRITE_DEPTH(DEPTH),.FIFO_MEMORY_TYPE("auto"),.READ_MODE("fwft"),
   .FIFO_READ_LATENCY(0),.WRITE_DATA_WIDTH(96),.READ_DATA_WIDTH(96),
   .ECC_MODE("no_ecc"),.CDC_SYNC_STAGES(3),.USE_ADV_FEATURES("0000"),
   .WR_DATA_COUNT_WIDTH(1),.RD_DATA_COUNT_WIDTH(1),.PROG_FULL_THRESH(10),.PROG_EMPTY_THRESH(10)) events(
   .rst(!resetn),.wr_clk(rf),.rd_clk(axi),.din({seq_rf,stamp}),
   .wr_en(pushed && !wr_busy && !full),.rd_en(pop && !rd_busy && !empty),
   .dout(front),.full(full),.empty(empty),.wr_rst_busy(wr_busy),.rd_rst_busy(rd_busy),
   .sleep(1'b0),.injectsbiterr(1'b0),.injectdbiterr(1'b0));
endmodule
