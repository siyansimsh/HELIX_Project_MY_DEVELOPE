`timescale 1ns/1ps
module hrt_wire_event_unit #(parameter ID=0)(output reg done=0);
 reg clk=0,clock_on=1,resetn=0;always #3.2 if(clock_on)clk=~clk;
 reg [63:0] hrt_data=0;reg [7:0] hrt_keep=255;reg hrt_valid=0,hrt_last=0,hrt_user=0;
 wire hrt_ready,permit,irq;wire [31:0] fatal;
 wire hrt_offer=hrt_valid;
 assign hrt_ready=permit;
 reg [63:0] accepted=0,submitted=0,serialized=0,enqueued=0,completed=0;
 reg hrt_idle=1;reg [31:0] source_faults=0;
 wire [11:0] s_awaddr,s_araddr;wire [31:0] s_wdata,s_rdata;wire [3:0] s_wstrb;
 wire s_awvalid,s_awready,s_wvalid,s_wready,s_bvalid,s_bready,s_arvalid,s_arready,s_rvalid,s_rready;wire [1:0] s_bresp,s_rresp;
 hrt_wire_event_csr #(.MAX_CYCLES(4096)) dut(.*);
 isq_register_bfm bus(.axi_clk(clk),.*);
 reg [31:0] data;reg [1:0] response;reg [1023:0] saved;integer i,file;
 task write(input [11:0] addr,input [31:0] value,input [1:0] expected=0,input [3:0] strobe=15,input integer mode=0,stalls=0);begin
  bus.write_reg(addr,value,strobe,mode,stalls,response);if(response!==expected)$fatal(1,"wire unit%0d write%h resp%0d expected%0d",ID,addr,response,expected);
 end endtask
 task read(input [11:0] addr,input [1:0] expected=0,input integer stalls=0);begin
  bus.read_reg(addr,stalls,data,response);if(response!==expected)$fatal(1,"wire unit%0d read%h resp%0d",ID,addr,response);
 end endtask
 task bind0;begin write('h40,777,0,15,1,5);write('h44,0,0,15,2,3);write('h20,1);end endtask
 task stage_seq(input [63:0] seq);begin write('h48,seq[31:0]);write('h4c,seq[63:32]);end endtask
 function automatic [63:0] word_value(input integer n,input [63:0] seq);begin
  case(n)0:word_value=64'h0001000131545248;1:word_value=seq;2:word_value={16'd10000,16'd42000,32'hc0000201};3:word_value=64;4:word_value=64'h0001000131415248;default:word_value=1;endcase
 end endfunction
 task stage_packet(input [63:0] seq=1);reg [63:0] value;begin
  for(integer j=0;j<24;j=j+1)begin value=word_value(j/2,seq);write('h80+4*j,j%2?value[63:32]:value[31:0]);end
 end endtask
 task begin0;begin bind0();stage_packet();write('h20,2);end endtask
 task packet(input [63:0] seq=1,input corrupt_last=0);reg [63:0] value;begin
  for(i=0;i<12;i=i+1)begin
   value=word_value(i,seq);if(corrupt_last && i==11)value=value^1;
   @(negedge clk);hrt_valid=1;hrt_data=value;hrt_last=i==11;
   @(posedge clk);
   if(!hrt_ready)begin
    if(!((seq!=1 && i==1) || (corrupt_last && i==11)))$fatal(1,"wire unit no ready");
    repeat(2)@(negedge clk);if(!(fatal&64))$fatal(1,"mismatch not fenced");hrt_valid=0;break;
   end
   @(negedge clk);hrt_valid=0;
  end
 end endtask
 task finish_counts;begin
  @(negedge clk);accepted=1;submitted=1;serialized=1;enqueued=1;completed=1;hrt_idle=1;
  repeat(3)@(negedge clk);
 end endtask
 initial begin
  repeat(4)@(negedge clk);resetn=1;repeat(4)@(negedge clk);
  case(ID)
   0:begin
    begin0();packet();finish_counts();if(dut.phase!=2 || !irq || permit || fatal)$fatal(1,"valid record missing");
    write('h20,3,0,15,1,9);saved=dut.bank;
    for(i=0;i<32;i=i+1)begin read('h100+4*i,0,3);if(data!==saved[i*32+:32])$fatal(1,"snapshot not frozen");end
    write('h20,4);stage_seq(1);write('h20,5);if(dut.retired!=1 || irq || permit)$fatal(1,"ACK did not retire exact record");
   end
   1:begin bind0();write('h40,777,2);end
   2:begin bind0();stage_packet(2);write('h20,2,2);end
   3:read('h100,2);
   4:begin begin0();packet(2);repeat(2)@(negedge clk);if(!(fatal&64))$fatal(1,"wrong tap sequence accepted");end
   5:begin begin0();@(negedge clk);accepted=2;repeat(2)@(negedge clk);if(!(fatal&128))$fatal(1,"jumped counter accepted");end
   6:begin
    begin0();packet();@(negedge clk);source_faults=1;accepted=1;submitted=1;serialized=1;enqueued=1;completed=1;
    repeat(3)@(negedge clk);if(dut.phase==2 || !(fatal&32))$fatal(1,"fault on completion credited");
   end
   7:begin bind0();@(negedge clk);clock_on=0;#1;resetn=0;#1;resetn=1;#1;
    if(!(fatal&16))$fatal(1,"clock stopped reset lost");clock_on=1;repeat(3)@(negedge clk);read('h28);if(data!=777)$fatal(1,"warm reset erased lifetime");
   end
   8:begin begin0();repeat(4100)@(negedge clk);if(!(fatal&256))$fatal(1,"missing timeout");end
   9:begin
    begin0();packet();finish_counts();write('h20,3);saved=dut.bank;
    @(negedge clk);source_faults=7;repeat(3)@(negedge clk);
    for(i=0;i<32;i=i+1)begin read('h100+4*i);if(data!==saved[i*32+:32])$fatal(1,"late fault rewrote frozen bank");end
   end
   10:begin begin0();packet();finish_counts();stage_seq(2);write('h20,5,2);if(dut.retired!=0)$fatal(1,"wrong ACK retired record");end
   11:begin write('h40,777);write('h44,0);@(negedge clk);hrt_valid=1;write('h20,1,2);end
   12:begin bind0();stage_packet();@(negedge clk);hrt_valid=1;write('h20,2,2);end
   13:begin begin0();packet(1,1);if(dut.words!=11 || !(fatal&64))$fatal(1,"payload mismatch accepted");end
  endcase
  if(ID!=0 && fatal==0)$fatal(1,"negative wire unit missing sticky fault");
  if(ID!=0 && permit)$fatal(1,"fault reopened HRT admission");
  file=$fopen($sformatf("WIRE_UNIT_%0d.json",ID),"w");
  $fdisplay(file,"{\"case\":%0d,\"fatal\":%0d,\"retired\":%0d,\"phase\":%0d,\"irq\":%0d,\"words\":%0d}",ID,fatal,dut.retired,dut.phase,irq,dut.words);$fclose(file);
  $display("PASS hrt_wire_event_unit_%0d",ID);done=1;
 end
endmodule
