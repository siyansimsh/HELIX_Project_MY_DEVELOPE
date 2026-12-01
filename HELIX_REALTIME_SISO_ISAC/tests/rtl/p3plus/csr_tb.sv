`timescale 1ns/1ps
module csr_tb;
 reg axi=0,rf=0,rst=0,win=0;
 always #5 axi=~axi;always #2.0345 rf=~rf;
 reg [11:0] address=0;reg [31:0] data=0;reg [3:0] strobe=4'hf;
 reg [1:0] aw=0,w=0,ar=0; wire [1:0] awr,wr,b,arr,r;
 wire [31:0] rd[0:1];wire [1:0] br[0:1],rr[0:1];
 wire [31:0] req_n,applied,echo,done_shadow;
 p1_snapshot forward_count(.sclk(axi),.dclk(rf),.value(req_n),.view(applied));
 p1_snapshot echo_count(.sclk(rf),.dclk(axi),.value(applied),.view(echo));
 reg [31:0] done_rf=0;
 p1_snapshot result_count(.sclk(rf),.dclk(axi),.value(done_rf),.view(done_shadow));
 `define BUS(k) .s_axi_aclk(axi),.s_axi_aresetn(rst),.s_axi_awaddr(address),.s_axi_awvalid(aw[k]),.s_axi_awready(awr[k]),.s_axi_wdata(data),.s_axi_wstrb(strobe),.s_axi_wvalid(w[k]),.s_axi_wready(wr[k]),.s_axi_bvalid(b[k]),.s_axi_bready(1'b1),.s_axi_bresp(br[k]),.s_axi_araddr(address),.s_axi_arvalid(ar[k]),.s_axi_arready(arr[k]),.s_axi_rdata(rd[k]),.s_axi_rvalid(r[k]),.s_axi_rready(1'b1),.s_axi_rresp(rr[k])
 TxUpsampleIFS_AXI_LITE tx(`BUS(0),.p3_status(32'hd3014444),.requested_n(req_n),.applied_n(echo),.done32(done_shadow));
 wire pop;wire [31:0] status,seq,lo,hi,lost;
 SSB_AXI_LITE rx(`BUS(1),.s_axi_awprot(3'd0),.s_axi_arprot(3'd0),.meta_status(status),.head_seq(seq),
   .head_lo(lo),.head_hi(hi),.lost32(lost),.pop(pop));
 reg trigger_out=0;
 always @(posedge rf) trigger_out <= rst && win;
 p1_rx_records fifo(.rf(rf),.axi(axi),.resetn(rst),.window_open(trigger_out),.pop(pop),
   .status(status),.seq(seq),.lo(lo),.hi(hi),.lost_axi(lost));
 integer events=0,pops=0;
 reg [63:0] model_tick=0;reg [63:0] stored[0:301];
 always @(posedge rf) begin
   if(!rst) model_tick=0;
   else begin if(win) begin stored[events]=model_tick;events=events+1;end model_tick=model_tick+1;end
 end
 always @(posedge axi) if(pop) pops=pops+1;
 task write_word(input int sel,input int addr,input int v,input reg [3:0] lanes);
   @(negedge axi);address=addr;data=v;strobe=lanes;aw[sel]=1;w[sel]=1;
   do @(posedge axi);while(!awr[sel] || !wr[sel]);
   @(negedge axi);aw=0;w=0;
   do @(posedge axi);while(!b[sel]);
   if(br[sel]!==0) $fatal(1,"P1_FAIL BRESP");
 endtask
 task read_word(input int sel,input int addr,output reg [31:0] v);
   @(negedge axi);address=addr;ar[sel]=1;
   do @(posedge axi);while(!arr[sel]);
   @(negedge axi);ar=0;
   do @(posedge axi);while(!r[sel]);
   if(rr[sel]!==0) $fatal(1,"P1_FAIL RRESP");
   v=rd[sel];
 endtask
 task expect_word(input int sel,input int addr,input reg [31:0] expected);
   reg [31:0] got;read_word(sel,addr,got);
   if(got!==expected) $fatal(1,"P1_FAIL csr sel=%0d addr=%h got=%h expected=%h",sel,addr,got,expected);
 endtask
 integer i,kept;reg [31:0] lost_seen;
 initial begin
   repeat(24) @(negedge axi);rst=1;repeat(80) @(negedge axi);
   expect_word(0,'h10,0);expect_word(0,'h18,0);expect_word(0,'hc,32'hd3014444);
   write_word(0,'h4,1,15);write_word(0,'h8,32'h50330001,15);expect_word(0,'h4,1);expect_word(0,'h8,32'h50330001);
   write_word(0,'h110,99,15);expect_word(0,'h10,0);expect_word(0,'h110,0);
   write_word(0,'h10,32'h00001203,3);write_word(0,'h10,32'h00000002,1);
   repeat(100) @(negedge axi);expect_word(0,'h18,32'h1202);expect_word(0,'h10,32'h1202);
   done_rf=32'h00010003;repeat(80) @(negedge axi);expect_word(0,'h14,32'h00010003);
   write_word(1,0,10392,15);write_word(1,4,30945,15);expect_word(1,0,10392);expect_word(1,4,30945);
   expect_word(1,'h10,0);expect_word(1,'h14,0);
   repeat(300) begin @(negedge rf);win=1;@(negedge rf);win=0;end
   repeat(100) @(negedge axi);read_word(1,'h24,lost_seen);kept=300-lost_seen;
   if(kept<255 || kept>258 || lost_seen==0) $fatal(1,"P1_FAIL FIFO overflow %0d",lost_seen);
   expect_word(1,'h10,1);write_word(1,'h120,1,15);write_word(1,'h20,1,2);expect_word(1,'h14,1);
   for(i=0;i<kept;i=i+1) begin
     expect_word(1,'h14,i+1);expect_word(1,'h18,stored[i][31:0]);expect_word(1,'h1c,stored[i][63:32]);
     expect_word(1,'h14,i+1);write_word(1,'h20,1,1);
   end
   expect_word(1,'h10,0);
   @(negedge rf);win=1;@(negedge rf);win=0;repeat(40) @(negedge axi);
   expect_word(1,'h14,301);expect_word(1,'h18,stored[300][31:0]);
   if(pops!=kept) $fatal(1,"P1_FAIL pop side effect");
   $display("P1_CSR_PASS register_decode=12bits legacy=ok byte_strobes=ok applied_echo=0x1202 done_read=0x10003 queued=%0d lost=%0d recovered_seq=301",kept,lost_seen);$finish;
 end
 initial begin #250000; $fatal(1,"P1_FAIL AXI timeout");end
endmodule
