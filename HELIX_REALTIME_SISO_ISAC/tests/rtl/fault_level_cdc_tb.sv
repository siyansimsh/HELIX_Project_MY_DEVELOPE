`timescale 1ns/1ps
module fault_level_case #(parameter ID=0)(output reg done,failed);
 initial begin done=0;failed=0;end
 reg sc=0,mc=0,se=1,me=1;always #2.035 if(se)sc=~sc;
 initial begin #(ID*0.137+0.311);forever begin #3.2;if(me)mc=~mc;end end
 reg sr=1,mr=1,valid=0,last=0,user=0;wire ready,mvalid,mlast,muser;
 wire [63:0] data,committed,delivered;wire [7:0] keep;wire [31:0] sf,mf;
 integer peer_edges=0,file,stage=0;
 reg watch_m=0,sampled_m_rise=0;reg [31:0] sampled_m_faults=0;
 always @(posedge mc)begin
  #0.001;if(watch_m && dut.m_fault_level===1'b1 && !sampled_m_rise)begin sampled_m_rise=1;sampled_m_faults=mf;end
 end
 rxm1_datagram_cdc dut(.s_clk(sc),.s_reset(sr),.m_clk(mc),.m_reset(mr),
  .s_data(64'h1234),.s_keep(8'hff),.s_valid(valid),.s_last(last),.s_user(user),.s_ready(ready),
  .m_data(data),.m_keep(keep),.m_valid(mvalid),.m_last(mlast),.m_user(muser),.m_ready(1'b1),
  .s_faults(sf),.m_faults(mf),.s_committed(committed),.m_delivered(delivered));
 task check(input ok,input string reason);begin if(ok!==1'b1)begin failed=1;$fatal(1,"fault-level case %0d: %s",ID,reason);end end endtask
 task token;
  integer n;
  begin @(negedge sc);valid=1;last=1;user=ID==0 || ID==4;n=0;
   do begin @(posedge sc);n=n+1;check(n<1000,"token deadline");end while(!ready);
   @(negedge sc);valid=0;last=0;user=0;
  end
 endtask
 task observe_m;
  begin peer_edges=0;while(!(mf&32))begin @(posedge mc);#0.001;peer_edges=peer_edges+1;check(peer_edges<=3,"peer fault exceeded three destination edges");end end
 endtask
 task observe_s;
  begin peer_edges=0;while(!(sf&32))begin @(posedge sc);#0.001;peer_edges=peer_edges+1;check(peer_edges<=3,"peer fault exceeded three source edges");end end
 endtask
 initial begin
  repeat(16)@(negedge sc);sr=0;mr=0;repeat(16)@(negedge sc);stage=1;
  case(ID)
   0:begin
    fork token();begin @(posedge dut.s_fault_level);#0.001;check((sf&2)!=0,"normal fault level was not set on same local fault edge");observe_m();end join
    check(committed==0 && delivered==0,"bad packet committed");
   end
   1:begin
    // Constructed destination counter boundary; not a measured lifetime.
    check(dut.m_fault_level===1'b0,"unexpected fault before constructed boundary");watch_m=1;
    dut.m_delivered=64'hffffffffffffffff;
    fork begin token();stage=2;end begin wait(sampled_m_rise);stage=3;check((sampled_m_faults&8)!=0,"exhaustion level differs from vector edge");observe_s();end join
    check(delivered==64'hffffffffffffffff,"counter wrapped");
   end
   2:begin
    @(negedge sc);se=0;#0.3;sr=1;#0.3;sr=0;#0.001;
    check(dut.s_reset_event && dut.s_fault_level && sf==0,"short stopped-source reset export missing or fake local edge");
    observe_m();check(!se && !ready,"stopped source re-admitted after reset");se=1;
   end
   3:begin
    @(negedge mc);me=0;#0.3;mr=1;#0.3;mr=0;#0.001;
    check(dut.m_reset_event && dut.m_fault_level && mf==0,"short stopped-destination reset export missing or fake local edge");
    observe_s();check(!me && !ready,"source did not close while peer clock stopped");me=1;
   end
   4:begin
    @(negedge mc);me=0;token();repeat(20)@(negedge sc);
    check(dut.s_fault_level && mf==0,"stopped receiver invented peer sample");me=1;observe_m();
   end
  endcase
  repeat(10)@(negedge sc);
  check(sf!=0 && mf!=0 && dut.s_fault_level && dut.m_fault_level && !ready,"fault cleared or source auto-healed");
  file=$fopen($sformatf("LEVEL_%0d.json",ID),"w");
  $fdisplay(file,"{\"case\":%0d,\"s_faults\":%0d,\"m_faults\":%0d,\"s_level\":%0d,\"m_level\":%0d,\"peer_edges\":%0d,\"committed\":%0d,\"delivered\":%0d}",ID,sf,mf,dut.s_fault_level,dut.m_fault_level,peer_edges,committed,delivered);$fclose(file);
  done=1;$display("PASS registered_fault_level_%0d",ID);
 end
 initial begin
  #20000;
  if(!done)begin
   file=$fopen($sformatf("LEVEL_TIMEOUT_%0d.json",ID),"w");
   $fdisplay(file,"{\"case\":%0d,\"stage\":%0d,\"s_faults\":%0d,\"m_faults\":%0d,\"s_level\":%0d,\"m_level\":%0d,\"sready\":%0d,\"mvalid\":%0d,\"mlast\":%0d,\"committed\":%0d,\"delivered\":%0d}",ID,stage,sf,mf,dut.s_fault_level,dut.m_fault_level,ready,mvalid,mlast,committed,delivered);$fclose(file);
   check(0,"scenario stalled; diagnostic exported");
  end
 end
endmodule

module udp_level_case(output reg done,failed);
 initial begin done=0;failed=0;end
 reg cc=0,rc=0,uc=0,ue=1;always #5.3 cc=~cc;always #2.035 rc=~rc;always #3.2 if(ue)uc=~uc;
 reg command_valid=0,response_send=0;wire command_ready,bank_valid,command_fault,rf_request,response_received,peer;
 wire [199:0] request_words;wire [1023:0] bank_words;reg [1023:0] response_words=0;
 wire [31:0] udp_faults;integer edges=0,file;
 rxs1_status_port dut(.ctrl_clk(cc),.rf_clk(rc),.udp_clk(uc),.udp_resetn(1'b1),
  .command_valid(command_valid),.cancel_valid(1'b0),.command_op(8'd1),.command_cookie(64'd1),.command_nonce(64'd9),.ticket_cookie(64'd0),
  .command_ready(command_ready),.release_valid(1'b0),.release_cookie(64'd0),.bank_valid(bank_valid),.command_fault(command_fault),.bank_words(bank_words),
  .rf_request(rf_request),.rf_response_send(response_send),.rf_response_words(response_words),.rf_request_words(request_words),.rf_response_received(response_received),.rf_peer_fault(peer),
  .udp_cdc_faults(32'd0),.udp_delivered(64'd0),.egress_completed(64'd1),.udp_valid(1'b0),.egress_idle(1'b1),.udp_faults(udp_faults));
 task check(input ok,input string reason);begin if(ok!==1'b1)begin failed=1;$fatal(1,"UDP fault level: %s",reason);end end endtask
 initial begin
  repeat(20)@(negedge cc);command_valid=1;@(negedge cc);command_valid=0;wait(rf_request);
  // Constructed RF bank models the status port's public response contract;
  // actual producer integration is tested separately by RXS1/RXR1 runners.
  response_words[0+:32]=32'h31535852;response_words[32+:32]=1;response_words[64+:32]=32;
  response_words[3*32+:32]=51;response_words[4*32+:64]=9;response_words[6*32+:64]=1;
  response_words[8*32+:64]=1;response_words[10*32+:64]=1;response_words[29*32+:32]=1;response_words[30*32+:64]=1;
  @(negedge rc);response_send=1;
  fork
   begin wait(response_received);@(negedge rc);response_send=0;end
   begin
    @(posedge dut.udp_fault_level);#0.001;check(udp_faults==32'h20000,"UDP vector and level differ at source edge");
    @(negedge uc);ue=0;while(!peer)begin @(posedge rc);#0.001;edges=edges+1;check(edges<=2,"UDP level exceeded two RF synchronizer edges");end
    repeat(20)@(negedge rc);check(peer && dut.udp_fault_level && !ue,"UDP level vanished while source stopped");ue=1;
   end
  join
  wait(bank_valid);check(bank_words[3*32+6] && bank_words[28*32+17],"frozen bank hides UDP fatal");
  file=$fopen("UDP_LEVEL.json","w");$fdisplay(file,"{\"udp_faults\":%0d,\"level\":%0d,\"rf_peer_fault\":%0d,\"rf_edges_after_udp_stop\":%0d}",udp_faults,dut.udp_fault_level,peer,edges);$fclose(file);
  done=1;$display("PASS registered_udp_fault_level");
 end
endmodule

module fault_level_cdc_tb;
 wire [5:0] complete,failures;
 for(genvar i=0;i<5;i=i+1)begin:units fault_level_case #(.ID(i)) c(complete[i],failures[i]);end
 udp_level_case u(complete[5],failures[5]);
 wire done=&complete;wire failed=|failures;
 initial begin wait(done);$display("RESULT PASS fault_level_cdc_tb");$finish;end
endmodule
