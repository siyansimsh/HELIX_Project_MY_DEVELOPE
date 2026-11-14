`timescale 1ns/1ps
module platform_status_agent #(parameter ID=0)(output reg done=0);
 reg clk=0,on=1,resetn=0,fault_irq_ps=0,snapshot_valid_ps=0;
 always #5 if(on)clk=~clk;
 reg [447:0] snapshot_ps=0;wire irq;wire [31:0] local_faults;
 reg [11:0] s_awaddr=0,s_araddr=0;reg [31:0] s_wdata=0;reg [3:0] s_wstrb=0;
 reg s_awvalid=0,s_wvalid=0,s_bready=0,s_arvalid=0,s_rready=0;
 wire s_awready,s_wready,s_bvalid,s_arready,s_rvalid;wire [1:0] s_bresp,s_rresp;wire [31:0] s_rdata;
 platform_status_csr csr(.*);
 task check(input ok,input string why);if(ok!==1'b1)$fatal(1,"PFS unit%0d %s",ID,why);endtask
 task write_reg(input [11:0] a,input [31:0] d,input [3:0] strobe,input integer bad);integer n;begin
  @(negedge clk);s_awaddr=a;s_awvalid=1;n=0;
  do begin @(posedge clk);n=n+1;check(n<32,"AW bound");end while(!s_awready);
  @(negedge clk);s_awvalid=0;repeat(ID%3)@(negedge clk);s_wdata=d;s_wstrb=strobe;s_wvalid=1;
  do @(posedge clk);while(!s_wready);
  @(negedge clk);s_wvalid=0;wait(s_bvalid);check(s_bresp==(bad?2:0),"write response");
  repeat(2)@(negedge clk);s_bready=1;@(posedge clk);@(negedge clk);s_bready=0;
 end endtask
 reg [31:0] read_data;
 task read_reg(input [11:0] a,input integer bad);begin
  @(negedge clk);s_araddr=a;s_arvalid=1;do @(posedge clk);while(!s_arready);
  @(negedge clk);s_arvalid=0;wait(s_rvalid);check(s_rresp==(bad?2:0),"read response");read_data=s_rdata;
  repeat(2)@(negedge clk);s_rready=1;@(posedge clk);@(negedge clk);s_rready=0;
 end endtask
 task bind_source;begin write_reg('h28,777,15,0);write_reg('h2c,0,15,0);write_reg('h20,1,15,0);end endtask
 task publish_bank;begin
  @(negedge clk);fault_irq_ps=1;repeat(4)@(negedge clk);
  snapshot_ps={32'd2,32'd2,64'd13,64'd3,64'd4,64'd12,64'd2,64'd3};snapshot_valid_ps=1;repeat(3)@(negedge clk);
 end endtask
 integer j,fd;reg [447:0] held;reg [31:0] expected,status;
 initial begin
  repeat(8)@(negedge clk);resetn=1;repeat(4)@(negedge clk);expected=0;
  if(ID==2)begin write_reg('h28,777,3,1);expected=2;end
  else if(ID==5)begin write_reg('h28,0,15,0);write_reg('h2c,0,15,0);write_reg('h20,1,15,1);expected=4;end
  else if(ID==6)begin write_reg('h28,777,15,0);write_reg('h28,777,15,1);expected=4;end
  else begin
   bind_source();read_reg('h8,0);check(read_data==1,"bound clean");read_reg('h10,0);check(read_data==777,"immutable nonce");
   case(ID)
    0:begin
     @(negedge clk);fault_irq_ps=1;repeat(4)@(negedge clk);read_reg('h8,0);check(read_data==3,"IRQ before snapshot");
     check(!csr.captured,"no fabricated early bank");publish_bank();read_reg('h8,0);check(read_data==7,"bank valid");
     held=csr.bank;for(j=0;j<14;j=j+1)begin read_reg('h100+j*4,0);check(read_data==held[j*32+:32],"bank map");end
     fd=$fopen("PFS_BANK.hex","w");for(j=0;j<14;j=j+1)$fdisplay(fd,"%08h",held[j*32+:32]);$fclose(fd);
     repeat(8)@(negedge clk);check(csr.bank===held,"bank immutable");
    end
    1:begin read_reg('h100,1);expected=2;end
    3:begin @(negedge clk);on=0;#13;resetn=0;#19;resetn=1;#13;check(irq && local_faults[0],"stopped PS reset retained");on=1;expected=1;end
    4:begin write_reg('h20,1,15,1);expected=4;end
    7:begin write_reg('h10,1,15,1);expected=4;end
    8:begin snapshot_valid_ps=1;snapshot_ps[447:416]=2;repeat(3)@(negedge clk);expected=8;end
    9:begin publish_bank();held=csr.bank;snapshot_ps[31:0]=99;repeat(4)@(negedge clk);check(csr.bank===held,"input changed held bank");expected=8;end
    10:begin publish_bank();held=csr.bank;snapshot_valid_ps=0;repeat(4)@(negedge clk);check(csr.bank===held,"input deassert cleared bank");expected=8;end
    11:begin read_reg('h101,1);expected=2;end
   endcase
  end
  repeat(5)@(negedge clk);read_reg('h8,0);status=read_data;
  if(ID==0)check(local_faults==0 && status==7,"normal platform snapshot");
  else check((local_faults&expected)!=0 && irq,"sticky local error");
  if(ID==3)begin read_reg('h10,0);check(read_data==777,"warm reset cleared lifetime");end
  fd=$fopen($sformatf("PFS_UNIT_%0d.json",ID),"w");$fdisplay(fd,"{\"case\":%0d,\"status\":%0d,\"local_faults\":%0d,\"irq\":%0d,\"captured\":%0d,\"nonce\":%0d}",ID,status,local_faults,irq,csr.captured,csr.nonce);$fclose(fd);
  done=1;on=0;
 end
endmodule
module platform_status_units;
 wire [11:0] done;
 for(genvar k=0;k<12;k=k+1)platform_status_agent #(.ID(k)) a(done[k]);
 initial begin wait(&done);$display("RESULT PASS platform_status_units");$finish;end
 initial begin #200000;$fatal(1,"PFS global bound");end
endmodule
