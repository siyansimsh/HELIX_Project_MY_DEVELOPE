`timescale 1ns/1ps
module ps_bulk_agent #(parameter ID=0)(output reg done);
 reg clk=0,on=1,resetn=0;always #3.2 if(on)clk=~clk;
 reg header_valid=0;reg [15:0] udp_length=0;
 reg [63:0] s_data=0,e_data=0;reg [7:0] s_keep=0,e_keep=255;
 reg s_valid=0,s_last=0,s_user=0,e_valid=0,e_last=0,m_ready=0;
 wire s_ready,e_ready,m_valid,m_last;wire [63:0] m_data;wire [7:0] m_keep;
 wire bulk_active,bound,fatal,enter_ready,leave_ready,deferred_header;
 wire [63:0] lifetime,upload,ps_admitted,ps_completed,ps_rejected,fifo_accepted,fifo_delivered;
 wire [31:0] total,remaining_in,remaining_out,local_faults,path_faults;
 reg [11:0] s_awaddr=0,s_araddr=0;reg [31:0] s_wdata=0;reg [3:0] s_wstrb=0;
 reg s_awvalid=0,s_wvalid=0,s_bready=0,s_arvalid=0,s_rready=0;
 wire s_awready,s_wready,s_bvalid,s_arready,s_rvalid;wire [1:0] s_bresp,s_rresp;wire [31:0] s_rdata;
 ps_bulk_rx_path #(.IDLE_CYCLES(32)) dut(.*);
 integer fd,qa,csr_fd,out_frames=0,out_bytes=0,stalled=0,n,expect_fault,publish_wait=0;
 reg stalled_valid=0;reg [72:0] held_word;
 initial done=0;
 reg [7:0] canonical[0:4031];string command="readReg 0x00000006\n";
 initial $readmemh("CANONICAL.hex",canonical);
 task check(input ok,input string why);if(ok!==1'b1)$fatal(1,"bulk unit%0d %s",ID,why);endtask
 function automatic [7:0] value_byte(input integer offset,input integer kind);
  if(kind==0)value_byte=canonical[offset];
  else if(kind==1)value_byte=(offset*73+offset/256)%256;
  else if(kind==2)value_byte=command[offset];
  else if(offset<4)case(offset)0:value_byte="H";1:value_byte="R";2:value_byte="E";3:value_byte="1";endcase
  else value_byte=(offset+128)%256;
 endfunction
 task write_reg(input [11:0] a,input [31:0] d,input [3:0] strobe,input integer bad);integer n;begin
  @(negedge clk);s_awaddr=a;s_awvalid=1;n=0;
  do begin @(posedge clk);n=n+1;check(n<64,"AW bound");end while(!s_awready);
  @(negedge clk);s_awvalid=0;repeat(ID%3)@(negedge clk);s_wdata=d;s_wstrb=strobe;s_wvalid=1;
  do @(posedge clk);while(!s_wready);
  @(negedge clk);s_wvalid=0;wait(s_bvalid);check(s_bresp==(bad?2:0),"write response");
  $fdisplay(csr_fd,"W %03h %08h %x %x",a,d,strobe,s_bresp);$fflush(csr_fd);
  repeat(2)@(negedge clk);s_bready=1;@(posedge clk);@(negedge clk);s_bready=0;
 end endtask
 reg [31:0] read_data;
 task read_reg(input [11:0] a,input integer bad);begin
  @(negedge clk);s_araddr=a;s_arvalid=1;do @(posedge clk);while(!s_arready);
  @(negedge clk);s_arvalid=0;wait(s_rvalid);check(s_rresp==(bad?2:0),"read response");read_data=s_rdata;
  $fdisplay(csr_fd,"R %03h %08h %x",a,read_data,s_rresp);$fflush(csr_fd);
  repeat(2)@(negedge clk);s_rready=1;@(posedge clk);@(negedge clk);s_rready=0;
 end endtask
 task stage_mode(input integer bytes,input [63:0] life,input [63:0] id);begin
  write_reg('h40,life[31:0],15,0);write_reg('h44,life[63:32],15,0);
  write_reg('h48,id[31:0],15,0);write_reg('h4c,id[63:32],15,0);write_reg('h50,bytes,15,0);
 end endtask
 task enter_mode(input integer bytes,input [63:0] id);begin
  check(enter_ready,"enter boundary");stage_mode(bytes,777,id);write_reg('h38,1,15,0);
  check(bulk_active && bound && lifetime==777 && upload==id && total==bytes,"atomic mode binding");
  read_reg('h10,0);check(read_data==777,"lifetime readback");read_reg('h18,0);check(read_data==id,"upload readback");
  read_reg('h20,0);check(read_data==bytes,"total readback");read_reg('h30,0);check(read_data==8192,"bulk capacity");
  read_reg('h34,0);check(read_data==32768,"FIFO byte geometry");
 end endtask
 task header(input integer bytes);begin
  @(negedge clk);udp_length=bytes+8;header_valid=1;@(posedge clk);@(negedge clk);header_valid=0;
 end endtask
 task payload(input integer bytes,input integer offset,input integer kind,input integer error_mode);integer p,b,n,count;reg [63:0] word;begin
  for(p=0;p<bytes;p=p+8)begin
   word=0;count=bytes-p<8?bytes-p:8;for(b=0;b<count;b=b+1)word[b*8+:8]=value_byte(offset+p+b,kind);
   @(negedge clk);s_data=word;s_keep=(1<<count)-1;s_valid=1;s_last=p+count==bytes;s_user=error_mode==2 && s_last;
   if(error_mode==1 && p==0)s_keep=15;if(error_mode==3)s_last=0;
   n=0;do begin @(posedge clk);n=n+1;if(!s_ready)stalled=stalled+1;check(n<20000,"source ready bound");end while(!s_ready);
  end
  @(negedge clk);s_valid=0;s_last=0;s_user=0;
 end endtask
 task packet(input integer bytes,input integer offset,input integer kind);begin header(bytes);payload(bytes,offset,kind,0);end endtask
 task send_hre;integer p,n;reg [63:0] word;begin
  for(p=0;p<96;p=p+8)begin
   for(n=0;n<8;n=n+1)word[n*8+:8]=value_byte(p+n,3);
   @(negedge clk);e_data=word;e_valid=1;e_last=p==88;
   do @(posedge clk);while(!e_ready);
  end
  @(negedge clk);e_valid=0;e_last=0;
 end endtask
 task drain;integer n;begin
  @(negedge clk);m_ready=1;n=0;
  while(!leave_ready)begin @(negedge clk);n=n+1;check(n<30000 && !fatal,"drain boundary bound");end
  check(remaining_in==0 && remaining_out==0,"both byte budgets drained");
 end endtask
 task leave_mode;begin check(leave_ready,"leave boundary");write_reg('h38,2,15,0);check(!bulk_active && bound,"leave retained lifetime");end endtask
 task wait_frames(input integer frames);integer n;begin n=0;while(out_frames<frames)begin @(negedge clk);n=n+1;check(n<30000,"output frame bound");end repeat(5)@(negedge clk);end endtask
 initial fd=$fopen($sformatf("DMA_%0d.hex",ID),"w");
 initial csr_fd=$fopen($sformatf("CSR_%0d.tsv",ID),"w");
 always @(posedge clk)begin
  if(resetn && !fatal)begin
   if(stalled_valid)check(m_valid && {m_data,m_keep,m_last}===held_word,"stable elastic output");
   stalled_valid<=m_valid && !m_ready;if(m_valid && !m_ready)held_word<={m_data,m_keep,m_last};
   if(m_valid && m_ready)begin
    $fdisplay(fd,"%016h %02h %0d %0d %0d",m_data,m_keep,m_last,bulk_active,upload);$fflush(fd);
    for(integer k=0;k<8;k=k+1)if(m_keep[k])out_bytes=out_bytes+1;
    if(m_last)out_frames=out_frames+1;
   end
  end else stalled_valid<=0;
 end
 initial begin
  repeat(8)@(negedge clk);resetn=1;repeat(5)@(negedge clk);expect_fault=0;
  check(dut.rx_fifo.fifo.ADDR_WIDTH==12,"32768 bytes gives4096 beats, not512 bytes");
  read_reg(0,0);check(read_data==32'h314d4250,"PBM1 identity");read_reg(4,0);check(read_data==32'h10000,"version");
  case(ID)
   0:begin
    write_reg('h40,99,0,0);read_reg('h2c,0);check(read_data==0,"WSTRB zero noop");
    enter_mode(4032,9);header(4032);
    // Hold the last beat: whole-frame admission must not publish any prefix.
    for(n=0;n<503;n=n+1)begin
     @(negedge clk);for(integer b=0;b<8;b=b+1)s_data[b*8+:8]=canonical[n*8+b];s_keep=255;s_valid=1;s_last=0;
     do @(posedge clk);while(!s_ready);check(!m_valid,"no pre-LAST data");
    end
    @(negedge clk);s_valid=0;repeat(4)@(negedge clk);check(!m_valid,"held LAST no data");
    payload(8,4024,0,0);
    while(!m_valid)begin @(negedge clk);publish_wait=publish_wait+1;check(publish_wait<4096 && !fatal,"bounded admission to frame FIFO publication");end
    check(remaining_out==4032,"4032 fits FIFO while DMA held");
    drain();leave_mode();packet(19,0,2);wait_frames(2);send_hre();wait_frames(3);
    check(out_bytes==4032+19+96 && !fatal,"canonical+ASCII+HRE through one sized FIFO");
   end
   1:begin
    enter_mode(16400,9);packet(8192,0,1);packet(8192,8192,1);packet(16,16384,1);
    header(19);repeat(5)@(negedge clk);check(deferred_header && !s_ready,"next command header deferred");
    drain();
    read_reg(8,0);check(read_data[4] && read_data[3],"held header permits LEAVE");
    leave_mode();payload(19,0,2,0);wait_frames(4);check(!deferred_header && out_bytes==16419 && !fatal,"queued next command replayed after LEAVE");
   end
   2:begin
    m_ready=1;packet(127,0,1);wait_frames(1);packet(128,0,1);repeat(8)@(negedge clk);
    check(ps_rejected==1 && out_frames==1 && !fatal,"ASCII128 drop retains127 limit");packet(19,0,2);wait_frames(2);
   end
   3:begin packet(19,0,2);repeat(8)@(negedge clk);check(m_valid && !enter_ready,"pending output blocks enter");stage_mode(16,777,9);write_reg('h38,1,15,1);expect_fault=1;check(!bound,"busy commit did not bind");end
   4:begin write_reg('h40,777,3,1);expect_fault=1;end
   5:begin write_reg('h40,777,15,0);write_reg('h38,1,15,1);expect_fault=1;end
   6,7:begin
    enter_mode(16,9);packet(16,0,1);drain();leave_mode();
    stage_mode(16,ID==6?778:777,ID==6?10:9);write_reg('h38,1,15,1);expect_fault=1;
    check(lifetime==777 && upload==9,"no adopted changed lifetime/replayed upload");
   end
   8:begin enter_mode(16,9);write_reg('h38,2,15,1);expect_fault=1;end
   9:begin enter_mode(16,9);packet(24,0,1);repeat(5)@(negedge clk);expect_fault=1;check(ps_rejected==1 && out_frames==0,"wrong bulk header no publication");end
   10,11:begin enter_mode(16,9);header(16);payload(16,0,1,ID==10?1:2);repeat(5)@(negedge clk);expect_fault=1;check(out_frames==0,"bad KEEP/USER no publication");end
   12:begin
    enter_mode(16,9);@(negedge clk);on=0;#9;resetn=0;#7;resetn=1;#9;
    check(fatal && lifetime==777 && bulk_active,"warm reset while clock stopped retained fault and mode");on=1;repeat(5)@(negedge clk);expect_fault=1;
   end
   13:begin
    @(negedge clk);e_valid=1;e_last=0;e_data=64'h0000000031455248;repeat(4)@(negedge clk);
    check(!enter_ready,"in-frame HRE blocks mode");stage_mode(16,777,9);write_reg('h38,1,15,1);expect_fault=1;check(!bound,"HRE busy no bind");
   end
   14:begin enter_mode(16,9);header(16);payload(16,0,1,3);repeat(50)@(negedge clk);expect_fault=1;check(out_frames==0,"missing LAST no publication");end
   15:begin
    enter_mode(57344,9);
    fork
     begin for(integer j=0;j<7;j=j+1)packet(8192,j*8192,1);end
     begin repeat(8000)@(negedge clk);m_ready=1;end
    join
    drain();check(stalled>0,"bounded capacity causes real backpressure");leave_mode();enter_mode(16,10);packet(16,57344,1);drain();leave_mode();
    check(out_frames==8 && out_bytes==57360 && !fatal,"multiple uploads monotonic same lifetime");
   end
  endcase
  repeat(6)@(negedge clk);
  check(fatal==expect_fault,"expected terminal fault class");
  if(expect_fault)check(!s_ready && !m_valid && !e_ready,"sticky fault fences all channels");
  qa=$fopen($sformatf("BULK_%0d.json",ID),"w");
  $fdisplay(qa,"{\"case\":%0d,\"fatal\":%0d,\"bulk\":%0d,\"bound\":%0d,\"lifetime\":%0d,\"upload\":%0d,\"local_faults\":%0d,\"path_faults\":%0d,\"remaining_in\":%0d,\"remaining_out\":%0d,\"admitted\":%0d,\"rejected\":%0d,\"fifo_accepted\":%0d,\"fifo_delivered\":%0d,\"frames\":%0d,\"bytes\":%0d,\"stalled\":%0d,\"publish_wait\":%0d}",ID,fatal,bulk_active,bound,lifetime,upload,local_faults,path_faults,remaining_in,remaining_out,ps_admitted,ps_rejected,fifo_accepted,fifo_delivered,out_frames,out_bytes,stalled,publish_wait);
  $fclose(qa);$fclose(fd);$fclose(csr_fd);done=1;on=0;
 end
endmodule
module ps_bulk_units;
 wire [15:0] done;
 for(genvar k=0;k<16;k=k+1)ps_bulk_agent #(.ID(k)) agent(done[k]);
 initial begin wait(&done);$display("RESULT PASS ps_bulk_units");$finish;end
 initial begin #10000000;$fatal(1,"bulk global bound");end
endmodule
