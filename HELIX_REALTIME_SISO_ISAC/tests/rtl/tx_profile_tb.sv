`timescale 1ns/1ps
module tx_profile_tb;
 localparam N=16;localparam [63:0] TOKEN=64'h00026b66003890c8;
 reg ctrl_clk=0,ctrl_on=1;reg [N-1:0] rf_clk=0,rf_on={N{1'b1}},cfg_ctrl_resetn=0,cfg_rf_resetn=0;
 initial begin #0.83;forever begin #5;if(ctrl_on)ctrl_clk=~ctrl_clk;end end
 integer gi;always begin #2.034;for(gi=0;gi<N;gi=gi+1)if(rf_on[gi])rf_clk[gi]=1;
  #2.035;for(gi=0;gi<N;gi=gi+1)if(rf_on[gi])rf_clk[gi]=0;end
 reg cmd_resetn=0;reg [N-1:0] activity_force=0,corrupt=0,slave_error=0;
 wire [N-1:0][11:0] c_awaddr,c_araddr;wire [N-1:0][31:0] c_wdata,c_rdata;wire [N-1:0][3:0] c_wstrb;
 wire [N-1:0] c_awvalid,c_awready,c_wvalid,c_wready,c_bvalid,c_bready,c_arvalid,c_arready,c_rvalid,c_rready;
 wire [N-1:0][1:0] c_bresp,c_rresp;wire [N-1:0] profile_ready,locked,sealed;
 wire [N-1:0][63:0] profile_version;wire [N-1:0][31:0] faults,ups_arm;
 reg [N-1:0] command_valid=0,release_valid=0;reg [N-1:0][7:0] command_op=0;
 reg [N-1:0][63:0] command_cookie=0,command_epoch=0,command_sequence=0,command_profile=0;reg [N-1:0][31:0] command_key=0;
 wire [N-1:0] command_ready,command_fault,bank_valid,permit,busy,s_ready;
 wire [N-1:0][1407:0] bank_words;reg [N-1:0] s_valid=0,s_last=0,grid_commit=0,grid_release=0,cp_valid=0,cp_last=0,out_valid=0;
 integer writes[0:N-1],reads[0:N-1];integer bank_file,bank_count=0,fd,i;
 genvar g;generate for(g=0;g<N;g=g+1)begin:cases
  wire [3:0] f_awaddr,f_araddr,f_wstrb;wire [31:0] f_wdata;wire [1:0] f_awvalid,f_awready,f_wvalid,f_wready,f_bvalid,f_bready,f_arvalid,f_arready,f_rvalid,f_rready;
  wire [3:0] raw_bresp,raw_rresp;wire [63:0] raw_rdata;
  wire [3:0] f_bresp=slave_error[g]?4'b1000:raw_bresp;wire [3:0] f_rresp=raw_rresp;
  wire [63:0] f_rdata=corrupt[g]?(raw_rdata^64'd1):raw_rdata;
  wire [31:0] ofdm_r0,ofdm_r1,ofdm_r2,up_r0,up_r1;
  OFDM_mod_AXI_LITE ofdm(.S_AXI_ACLK(rf_clk[g]),.S_AXI_ARESETN(cfg_rf_resetn[g]),.R1(ofdm_r0),.R2(ofdm_r1),.R3(ofdm_r2),
   .S_AXI_AWADDR(f_awaddr),.S_AXI_AWPROT(3'd0),.S_AXI_AWVALID(f_awvalid[0]),.S_AXI_AWREADY(f_awready[0]),.S_AXI_WDATA(f_wdata),.S_AXI_WSTRB(f_wstrb),.S_AXI_WVALID(f_wvalid[0]),.S_AXI_WREADY(f_wready[0]),
   .S_AXI_BRESP(raw_bresp[0+:2]),.S_AXI_BVALID(f_bvalid[0]),.S_AXI_BREADY(f_bready[0]),.S_AXI_ARADDR(f_araddr),.S_AXI_ARPROT(3'd0),.S_AXI_ARVALID(f_arvalid[0]),.S_AXI_ARREADY(f_arready[0]),
   .S_AXI_RDATA(raw_rdata[0+:32]),.S_AXI_RRESP(raw_rresp[0+:2]),.S_AXI_RVALID(f_rvalid[0]),.S_AXI_RREADY(f_rready[0]));
  TxUpsampleIFS_AXI_LITE up(.S_AXI_ACLK(rf_clk[g]),.S_AXI_ARESETN(cfg_rf_resetn[g]),.P3_STATUS(32'd0),.R1(up_r0),.R2(up_r1),.R3(ups_arm[g]),
   .S_AXI_AWADDR(f_awaddr),.S_AXI_AWVALID(f_awvalid[1]),.S_AXI_AWREADY(f_awready[1]),.S_AXI_WDATA(f_wdata),.S_AXI_WSTRB(f_wstrb),.S_AXI_WVALID(f_wvalid[1]),.S_AXI_WREADY(f_wready[1]),
   .S_AXI_BRESP(raw_bresp[2+:2]),.S_AXI_BVALID(f_bvalid[1]),.S_AXI_BREADY(f_bready[1]),.S_AXI_ARADDR(f_araddr),.S_AXI_ARVALID(f_arvalid[1]),.S_AXI_ARREADY(f_arready[1]),
   .S_AXI_RDATA(raw_rdata[32+:32]),.S_AXI_RRESP(raw_rresp[2+:2]),.S_AXI_RVALID(f_rvalid[1]),.S_AXI_RREADY(f_rready[1]));
  isq_register_bfm #(.SINGLE_OUTSTANDING(0))bus(.axi_clk(ctrl_clk),.s_awaddr(c_awaddr[g]),.s_araddr(c_araddr[g]),.s_awvalid(c_awvalid[g]),.s_awready(c_awready[g]),
   .s_wdata(c_wdata[g]),.s_wstrb(c_wstrb[g]),.s_wvalid(c_wvalid[g]),.s_wready(c_wready[g]),.s_bresp(c_bresp[g]),.s_bvalid(c_bvalid[g]),.s_bready(c_bready[g]),
   .s_arvalid(c_arvalid[g]),.s_arready(c_arready[g]),.s_rdata(c_rdata[g]),.s_rresp(c_rresp[g]),.s_rvalid(c_rvalid[g]),.s_rready(c_rready[g]));
  tx_profiled_owner #(.GRID_WORDS(4),.CP_WORDS(3),.DAC_WORDS(6))composed(.ctrl_clk(ctrl_clk),.rf_clk(rf_clk[g]),.ctrl_resetn(cmd_resetn),.rf_resetn(cmd_resetn),
   .cfg_ctrl_resetn(cfg_ctrl_resetn[g]),.cfg_rf_resetn(cfg_rf_resetn[g]),.datapath_busy(activity_force[g]),
   .c_awaddr(c_awaddr[g]),.c_araddr(c_araddr[g]),.c_awvalid(c_awvalid[g]),.c_awready(c_awready[g]),.c_wdata(c_wdata[g]),.c_wstrb(c_wstrb[g]),.c_wvalid(c_wvalid[g]),.c_wready(c_wready[g]),
   .c_bresp(c_bresp[g]),.c_bvalid(c_bvalid[g]),.c_bready(c_bready[g]),.c_arvalid(c_arvalid[g]),.c_arready(c_arready[g]),.c_rdata(c_rdata[g]),.c_rresp(c_rresp[g]),.c_rvalid(c_rvalid[g]),.c_rready(c_rready[g]),
   .f_awaddr(f_awaddr),.f_araddr(f_araddr),.f_wdata(f_wdata),.f_wstrb(f_wstrb),.f_awvalid(f_awvalid),.f_awready(f_awready),.f_wvalid(f_wvalid),.f_wready(f_wready),
   .f_bresp(f_bresp),.f_bvalid(f_bvalid),.f_bready(f_bready),.f_arvalid(f_arvalid),.f_arready(f_arready),.f_rdata(f_rdata),.f_rresp(f_rresp),.f_rvalid(f_rvalid),.f_rready(f_rready),
   .profile_ready(profile_ready[g]),.profile_version(profile_version[g]),.locked(locked[g]),.sealed(sealed[g]),.faults(faults[g]),.command_valid(command_valid[g]),.cancel_valid(1'b0),.command_op(command_op[g]),.command_key(command_key[g]),
   .command_cookie(command_cookie[g]),.command_nonce(64'h1122334400000000+g),.command_epoch(command_epoch[g]),.command_sequence(command_sequence[g]),.command_profile(command_profile[g]),
   .command_ready(command_ready[g]),.release_valid(release_valid[g]),.release_cookie(command_cookie[g]),.bank_valid(bank_valid[g]),.command_fault(command_fault[g]),.bank_words(bank_words[g]),
   .s_data(64'habcd),.s_keep(8'hff),.s_valid(s_valid[g]),.s_last(s_last[g]),.s_ready(s_ready[g]),.m_data(),.m_keep(),.m_valid(),.m_last(),.m_ready(1'b1),
   .grid_commit(grid_commit[g]),.grid_release(grid_release[g]),.frame_fault(1'b0),.starvation(1'b0),.cp_valid(cp_valid[g]),.cp_ready(1'b1),.cp_last(cp_last[g]),.out_valid(out_valid[g]),.out_ready(1'b1),.permit(permit[g]),.busy(busy[g]),.credits());
  initial begin writes[g]=0;reads[g]=0;end
  always @(posedge rf_clk[g])begin
   if((f_awvalid[0]&&f_awready[0])||(f_awvalid[1]&&f_awready[1]))writes[g]=writes[g]+1;
   if((f_arvalid[0]&&f_arready[0])||(f_arvalid[1]&&f_arready[1]))reads[g]=reads[g]+1;
   if(f_awvalid==3||f_arvalid==3)$fatal(1,"two original targets selected");
   if(cmd_resetn&&ups_arm[g]!==0)$fatal(1,"old P3 ARM register modified");
  end
 end endgenerate
 task check(input bit ok,input string why);if(!ok)$fatal(1,"TX profile %s",why);endtask
 task tick(input integer n);begin @(posedge rf_clk[n]);@(negedge rf_clk[n]);end endtask
 task request(input integer n,input [7:0] op,input [63:0] cookie,seq,input string label);integer t,w,f;begin
  t=0;while(!command_ready[n])begin @(negedge ctrl_clk);t++;if(t>1000)$fatal(1,"TCC ready timeout");end
  @(negedge ctrl_clk);command_op[n]=op;command_cookie[n]=cookie;command_epoch[n]=op==4?0:1;command_sequence[n]=seq;command_key[n]=op==1?32'h54434331:0;command_profile[n]=(op==1||op==2)?TOKEN:0;command_valid[n]=1;
  @(negedge ctrl_clk);command_valid[n]=0;t=0;
  while(!bank_valid[n])begin @(negedge ctrl_clk);t++;if(t>1000)$fatal(1,"TCC bank timeout");end
  check(bank_words[n][8*32+:64]==cookie&&!command_fault[n],"same bank request");
  f=$fopen($sformatf("BANK_%s.hex",label),"w");for(w=0;w<44;w++)$fdisplay(f,"%08h",bank_words[n][w*32+:32]);$fclose(f);
  if(bank_count!=0)$fdisplay(bank_file,",");
  $fdisplay(bank_file,"{\"label\":\"%s\",\"file\":\"BANK_%s.hex\",\"instance\":%0d,\"cookie\":%0d,\"nonce\":%0d,\"epoch\":%0d,\"op\":%0d}",label,label,n,cookie,64'h1122334400000000+n,command_epoch[n],op);bank_count++;
  @(negedge ctrl_clk);release_valid[n]=1;@(negedge ctrl_clk);release_valid[n]=0;
 end endtask
 task grid(input integer n);integer w;begin
  for(w=0;w<4;w++)begin @(negedge rf_clk[n]);s_valid[n]=1;s_last[n]=w==3;grid_commit[n]=w==3;#0.001;check(s_ready[n],"actual TCC admission");@(posedge rf_clk[n]);end
  @(negedge rf_clk[n]);s_valid[n]=0;s_last[n]=0;grid_commit[n]=0;grid_release[n]=1;tick(n);grid_release[n]=0;
  for(w=0;w<3;w++)begin cp_valid[n]=1;cp_last[n]=w==2;tick(n);end
  cp_valid[n]=0;cp_last[n]=0;
 end endtask
 // Hierarchical BFM calls require constant generate indices; these arrays of
 // events carry only a selected transaction to the independently bound BFM.
 reg [N-1:0] wr_go=0,rd_go=0;reg [N-1:0][11:0] addr=0;reg [N-1:0][31:0] value=0;reg [N-1:0][3:0] strobe=0;
 reg [N-1:0] done=0;reg [N-1:0][1:0] response=0;reg [N-1:0][31:0] read_value=0;
 generate for(g=0;g<N;g=g+1)begin:drivers
  always begin wait(wr_go[g]||rd_go[g]);done[g]=0;
   if(wr_go[g])cases[g].bus.write_reg(addr[g],value[g],strobe[g],g%3,3,response[g]);
   else cases[g].bus.read_reg(addr[g],3,read_value[g],response[g]);
   done[g]=1;wait(!wr_go[g]&&!rd_go[g]);done[g]=0;
  end
 end endgenerate
 task write(input integer n,input [11:0] a,input [31:0] v,input [3:0] s,input [1:0] r);begin
  @(negedge ctrl_clk);addr[n]=a;value[n]=v;strobe[n]=s;wr_go[n]=1;wait(done[n]);check(response[n]==r,"AXI write response");wr_go[n]=0;@(negedge ctrl_clk);
 end endtask
 task read(input integer n,input [11:0] a,input [31:0] v);begin
  @(negedge ctrl_clk);addr[n]=a;rd_go[n]=1;wait(done[n]);check(response[n]==0&&read_value[n]==v,"original slave readback");rd_go[n]=0;@(negedge ctrl_clk);
 end endtask
 task words(input integer n);begin write(n,0,32'h003890c8,15,0);write(n,4,32'h00026b66,15,0);write(n,12'h100,0,15,0);write(n,12'h104,1,15,0);end endtask
 task configure(input integer n);begin
  words(n);read(n,0,32'h003890c8);read(n,4,32'h00026b66);read(n,12'h100,0);read(n,12'h104,1);
  write(n,12'h200,1,15,0);check(profile_ready[n]&&profile_version[n]==TOKEN,"seal from actual four register responses");
  read(n,12'h204,127);read(n,0,32'h003890c8);read(n,4,32'h00026b66);read(n,12'h100,0);read(n,12'h104,1);
 end endtask
 reg finished=0;
 initial begin
  bank_file=$fopen("TX_PROFILE_BANKS.json","w");$fdisplay(bank_file,"[");
  #200;cmd_resetn=1;cfg_ctrl_resetn={N{1'b1}};cfg_rf_resetn={N{1'b1}};
  configure(0);write(0,12'h3ff,32'hdeadbeef,0,0);check(faults[0]==0,"zero strobe has no effects");
  request(0,4,1,0,"normal_bootstrap");request(0,1,2,0,"normal_arm");grid(0);grid(0);request(0,2,3,2,"normal_end");
  @(negedge rf_clk[0]);out_valid[0]=1;repeat(12)tick(0);out_valid[0]=0;request(0,4,4,0,"normal_final");
  write(0,0,32'h003890c8,15,2);repeat(10)tick(0);request(0,4,5,0,"locked_profile_fault");
  write(1,0,176|(144<<9)|(14<<18),15,2);
  write(2,0,32'h003890c8,3,2);write(3,12'h200,1,15,2);write(4,12'h108,32'h50330001,15,2);
  words(5);corrupt[5]=1;write(5,12'h200,1,15,2);corrupt[5]=0;request(5,1,51,0,"corrupt_profile_arm");
  write(6,0,32'h003890c8,15,0);write(6,4,32'h00026b66,15,0);write(6,12'h100,0,15,0);slave_error[6]=1;write(6,12'h104,1,15,2);slave_error[6]=0;
  configure(7);request(7,1,71,0,"rf_reset_arm");@(negedge rf_clk[7]);rf_on[7]=0;#0.5;cfg_rf_resetn[7]=0;#0.1;cfg_rf_resetn[7]=1;#10;check(!profile_ready[7],"RF reset retained while stopped");
  rf_on[7]=1;repeat(20)tick(7);request(7,4,72,0,"rf_reset_profile_fault");
  configure(8);request(8,1,81,0,"ctrl_reset_arm");@(negedge ctrl_clk);ctrl_on=0;#0.5;cfg_ctrl_resetn[8]=0;#0.1;cfg_ctrl_resetn[8]=1;#10;ctrl_on=1;
  repeat(20)@(negedge ctrl_clk);request(8,4,82,0,"ctrl_reset_profile_fault");
  configure(9);request(9,1,91,0,"postseal_arm");write(9,12'h104,1,15,2);repeat(20)tick(9);request(9,4,92,0,"postseal_profile_fault");
  words(10);@(negedge rf_clk[10]);rf_on[10]=0;
  fork begin write(10,12'h200,1,15,0);finished=1;end
   begin repeat(80)@(negedge ctrl_clk);check(!profile_ready[10]&&!finished,"stopped RF cannot seal or fabricate B");rf_on[10]=1;end join
  check(profile_ready[10]&&profile_version[10]==TOKEN,"same pending seal completes after RF resume");request(10,1,101,0,"clock_resume_arm");
  write(11,12'h400,32'h003890c8,15,2);activity_force[12]=1;write(12,0,32'h003890c8,15,2);
  @(negedge ctrl_clk);addr[13]=1;rd_go[13]=1;wait(done[13]);check(response[13]==2,"unaligned read rejected");rd_go[13]=0;@(negedge ctrl_clk);
  write(14,12'h104,0,15,2);request(15,1,151,0,"unsealed_arm");
  repeat(30)@(negedge ctrl_clk);check(bank_count==14,"all component banks exported");$fdisplay(bank_file,"]");$fclose(bank_file);
  fd=$fopen("TX_PROFILE_CASES.json","w");$fdisplay(fd,"[");
  for(i=0;i<N;i++)begin
   if(i!=0)$fdisplay(fd,",");$fdisplay(fd,"{\"case\":%0d,\"writes\":%0d,\"reads\":%0d,\"faults\":%0d,\"profile_ready\":%0d,\"ups_arm_word\":%0d}",i,writes[i],reads[i],faults[i],profile_ready[i],ups_arm[i]);
  end
  $fdisplay(fd,"]");$fclose(fd);$display("RESULT PASS tx_profile_tb");$finish;
 end
 initial begin #1000000;$fatal(1,"TX profile bounded simulation timeout");end
endmodule
