 // Actual command-window BFM. The same tasks serve the matrix and Host IPC.
 wire [N-1:0][11:0] t_awaddr,t_araddr;wire [N-1:0][31:0] t_wdata,t_rdata;wire [N-1:0][3:0] t_wstrb;
 wire [N-1:0] t_awvalid,t_awready,t_wvalid,t_wready,t_bvalid,t_bready,t_arvalid,t_arready,t_rvalid,t_rready;
 wire [N-1:0][1:0] t_bresp,t_rresp;wire [N-1:0][31:0] frontend_faults;
 reg [N-1:0] axi_resetn=0,owner_resetn=0,t_wr_go=0,t_rd_go=0,t_done=0;
 reg [N-1:0][11:0] t_addr=0;reg [N-1:0][31:0] t_value=0,t_result=0;reg [N-1:0][3:0] t_strobe=0;
 reg [N-1:0][1:0] t_response=0;
 integer submitted[0:N-1];wire [N-1:0][63:0] frontend_bus_epoch,observed_rf_epoch;
 generate for(genvar tr=0;tr<N;tr=tr+1)begin:t_buses
  isq_register_bfm #(.SINGLE_OUTSTANDING(1))tbus(.axi_clk(ctrl_clk),.s_awaddr(t_awaddr[tr]),.s_araddr(t_araddr[tr]),.s_awvalid(t_awvalid[tr]),.s_awready(t_awready[tr]),
   .s_wdata(t_wdata[tr]),.s_wstrb(t_wstrb[tr]),.s_wvalid(t_wvalid[tr]),.s_wready(t_wready[tr]),.s_bresp(t_bresp[tr]),.s_bvalid(t_bvalid[tr]),.s_bready(t_bready[tr]),
   .s_arvalid(t_arvalid[tr]),.s_arready(t_arready[tr]),.s_rdata(t_rdata[tr]),.s_rresp(t_rresp[tr]),.s_rvalid(t_rvalid[tr]),.s_rready(t_rready[tr]));
  initial submitted[tr]=0;
  assign frontend_bus_epoch[tr]=cases[tr].composed.frontend.bus_epoch;
  assign observed_rf_epoch[tr]=cases[tr].composed.owner.owner.epoch;
  always @(posedge ctrl_clk)if(cases[tr].composed.command_valid)submitted[tr]=submitted[tr]+1;
  always begin wait(t_wr_go[tr]||t_rd_go[tr]);t_done[tr]=0;
   if(t_wr_go[tr])tbus.write_reg(t_addr[tr],t_value[tr],t_strobe[tr],tr%3,3,t_response[tr]);
   else tbus.read_reg(t_addr[tr],3,t_result[tr],t_response[tr]);
   t_done[tr]=1;wait(!t_wr_go[tr]&&!t_rd_go[tr]);t_done[tr]=0;
  end
 end endgenerate
 task tw(input integer n,input [11:0] a,input [31:0] v,input [3:0] s,input [1:0] expected);begin
  @(negedge ctrl_clk);t_addr[n]=a;t_value[n]=v;t_strobe[n]=s;t_wr_go[n]=1;wait(t_done[n]);check(t_response[n]==expected,"TCR1 write response");t_wr_go[n]=0;@(negedge ctrl_clk);
 end endtask
 task traw(input integer n,input [11:0] a,output [31:0] value);begin
  @(negedge ctrl_clk);t_addr[n]=a;t_rd_go[n]=1;wait(t_done[n]);check(t_response[n]==0,"TCR1 read response");value=t_result[n];t_rd_go[n]=0;@(negedge ctrl_clk);
 end endtask
 task wait_state(input integer n,input [31:0] mask,input [31:0] expected);integer t;reg [31:0] value;begin
  t=0;traw(n,8,value);while((value&mask)!=expected)begin t++;if(t>1000)$fatal(1,"TCR1 state timeout");traw(n,8,value);end
 end endtask
 task stage_request(input integer n,input [7:0] op,input [63:0] cookie,seq);integer w;reg [383:0] v;begin
  v=0;v[0+:64]=cookie;v[64+:64]=64'h1122334400000000+n;v[128+:64]=op==4?0:1;v[192+:64]=seq;
  v[256+:64]=(op==1||op==2)?TOKEN:0;v[320+:32]=op==1?32'h54434331:0;v[352+:32]=op;
  for(w=0;w<12;w++)tw(n,12'h010+4*w,v[32*w+:32],15,0);
 end endtask
 task release_tcr(input integer n,input [63:0] cookie,input [1:0] expected);begin
  tw(n,16,cookie[31:0],15,0);tw(n,20,cookie[63:32],15,0);tw(n,64,2,15,expected);
 end endtask
 task read_bank(input integer n,output [1407:0] v);integer w;reg [31:0] value;begin
  for(w=0;w<44;w++)begin traw(n,12'h100+4*w,value);v[32*w+:32]=value;end
 end endtask
 task save_front_bank(input integer n,input string label,input [1407:0] v);integer f,w;begin
  f=$fopen($sformatf("FRONT_%0d_%s.hex",n,label),"w");for(w=0;w<44;w++)$fdisplay(f,"%08h",v[32*w+:32]);$fclose(f);
 end endtask
 reg rtl_done=0,host_done=0;integer front_fd,fi;reg [1407:0] before_bank,after_bank;reg [31:0] temp_word;
 task frontend_matrix;begin
  tw(17,16,1,15,0);tw(17,20,0,15,0);tw(17,64,1,15,2);
  stage_request(18,4,18,0);tw(18,60,32'h01000004,15,0);tw(18,64,1,15,2);
  stage_request(19,4,64'h100000001,0);tw(19,64,1,15,0);wait_state(19,2,2);read_bank(19,before_bank);
  save_front_bank(19,"before",before_bank);
  release_tcr(19,64'h100000002,2);read_bank(19,after_bank);check(after_bank===before_bank,"wrong release cannot alter frozen bank");
  save_front_bank(19,"after",after_bank);
  stage_request(20,4,20,0);tw(20,64,1,15,0);wait_state(20,2,2);release_tcr(20,20,0);wait_state(20,10,0);
  stage_request(20,4,20,0);tw(20,64,1,15,2);
  tw(21,12'h777,32'habcdef,0,0);check(frontend_faults[21]==0,"zero strobe is a no-op");
  stage_request(22,4,22,0);tw(22,64,1,15,0);wait_state(22,2,2);read_bank(22,before_bank);
  save_front_bank(22,"before",before_bank);
  @(negedge ctrl_clk);ctrl_on=0;#0.5;axi_resetn[22]=0;#0.1;axi_resetn[22]=1;#10;ctrl_on=1;
  repeat(30)@(negedge ctrl_clk);read_bank(22,after_bank);check(before_bank===after_bank&&(frontend_faults[22]&64)!=0,"stopped-clock bus reset preserves bank and poisons lifetime");
  save_front_bank(22,"after",after_bank);
  @(negedge rf_clk[23]);rf_on[23]=0;stage_request(23,4,23,0);tw(23,64,1,15,0);tw(23,24,999,15,2);rf_on[23]=1;wait_state(23,2,2);
  read_bank(23,after_bank);check(after_bank[38*32+:64]==64'h1122334400000000+23,"pending request immutable after forbidden staging");
  save_front_bank(23,"after",after_bank);
  stage_request(24,4,24,0);
  fork
   tw(24,64,1,15,2);
   begin
    wait(cases[24].composed.frontend.fire);@(negedge ctrl_clk);t_buses[24].tbus.s_araddr=1;t_buses[24].tbus.s_arvalid=1;
    @(posedge ctrl_clk);@(negedge ctrl_clk);t_buses[24].tbus.s_arvalid=0;
    wait(t_rvalid[24]);check(t_rresp[24]==2,"concurrent malformed read error");t_buses[24].tbus.s_rready=1;@(posedge ctrl_clk);@(negedge ctrl_clk);t_buses[24].tbus.s_rready=0;
   end
  join
  check(submitted[24]==0,"same-edge invalid read suppresses submit");
  configure(25);@(negedge rf_clk[25]);rf_on[25]=0;stage_request(25,1,25,0);tw(25,64,1,15,0);tw(25,68,1,15,0);
  repeat(20)@(negedge ctrl_clk);check(!bank_valid[25],"cancel cannot create a stopped-clock bank");rf_on[25]=1;wait_state(25,2,2);
  read_bank(25,after_bank);check(!after_bank[3*32+1]&&!after_bank[3*32+8],"cancel reaches RF before queued ARM");
  save_front_bank(25,"after",after_bank);
  stage_request(26,4,26,0);tw(26,64,1,15,0);wait_state(26,2,2);read_bank(26,before_bank);
  save_front_bank(26,"before",before_bank);
  fork
   begin t_buses[26].tbus.read_reg(12'h11c,20,temp_word,t_response[26]);end
   begin wait(t_rvalid[26]);@(negedge rf_clk[26]);owner_resetn[26]=0;repeat(4)tick(26);owner_resetn[26]=1;end
  join
  read_bank(26,after_bank);check(before_bank===after_bank&&after_bank[6*32+:64]==1,"RF reset leaves historical observation frozen");
  save_front_bank(26,"after",after_bank);
  repeat(40)@(negedge ctrl_clk);front_fd=$fopen("TX_FRONTEND_CASES.json","w");$fdisplay(front_fd,"[");
  for(fi=17;fi<27;fi++)begin
   if(fi!=17)$fdisplay(front_fd,",");
   $fdisplay(front_fd,"{\"case\":%0d,\"faults\":%0d,\"submitted\":%0d,\"bank_valid\":%0d,\"bus_epoch\":%0d,\"rf_epoch\":%0d}",fi,frontend_faults[fi],submitted[fi],bank_valid[fi],frontend_bus_epoch[fi],observed_rf_epoch[fi]);
  end
  $fdisplay(front_fd,"]");$fclose(front_fd);
 end endtask

 // Immutable file IPC is fixture transport, not physical SDK/MMIO evidence.
 integer hf,hs,seq=1,rseq,window,kind,offset,hvalue,hmode,hstalls,hstrobe,probe;
 reg [31:0] reply_data;reg [1:0] reply_response;
 initial begin
  wait(cmd_resetn);repeat(40)@(negedge ctrl_clk);hf=$fopen("TX_REGISTER_READY","w");$fclose(hf);
  forever begin
   probe=$fopen("BRIDGE_EXIT","r");if(probe)begin $fclose(probe);$fatal(1,"TX register cooperative group exit");end
   hf=$fopen($sformatf("TX_REQUEST_%06d.hex",seq),"r");
   if(hf)begin
    hs=$fscanf(hf,"%h %h %h %h %h %h %h %h",rseq,window,kind,offset,hvalue,hmode,hstalls,hstrobe);$fclose(hf);
    check(hs==8&&rseq==seq,"immutable file request identity");reply_data=0;reply_response=0;
    if(window==0)begin
     @(negedge ctrl_clk);addr[16]=offset;value[16]=hvalue;strobe[16]=hstrobe;
     if(kind==1)rd_go[16]=1;else wr_go[16]=1;
     wait(done[16]);reply_response=response[16];reply_data=kind==1?read_value[16]:0;rd_go[16]=0;wr_go[16]=0;@(negedge ctrl_clk);
    end else if(window==1)begin
     @(negedge ctrl_clk);t_addr[16]=offset;t_value[16]=hvalue;t_strobe[16]=hstrobe;
     if(kind==1)t_rd_go[16]=1;else t_wr_go[16]=1;
     wait(t_done[16]);reply_response=t_response[16];reply_data=kind==1?t_result[16]:0;t_rd_go[16]=0;t_wr_go[16]=0;@(negedge ctrl_clk);
    end else if(window==2&&kind==3)case(offset)
     0:begin grid(16);grid(16);end
     1:begin @(negedge rf_clk[16]);out_valid[16]=1;repeat(12)tick(16);out_valid[16]=0;tick(16);end
     default:$fatal(1,"unknown fixture action");
    endcase
    else $fatal(1,"unknown file window/kind");
    hf=$fopen($sformatf("TX_REPLY_%06d.hex",seq),"w");$fdisplay(hf,"%08h %08h %08h %08h %08h",seq,window,offset,reply_response,reply_data);$fclose(hf);
    hf=$fopen($sformatf("TX_REPLY_%06d.ready",seq),"w");$fclose(hf);seq++;
   end
   probe=$fopen("HOST_DONE","r");if(probe)begin $fclose(probe);host_done=1;end
   repeat(16)@(negedge ctrl_clk);
  end
 end
