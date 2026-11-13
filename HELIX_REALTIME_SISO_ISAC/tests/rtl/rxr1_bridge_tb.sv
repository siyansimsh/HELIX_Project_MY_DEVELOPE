`timescale 1ns/1fs
module rxr1_bridge_tb;
 localparam integer ID=80;
 localparam [63:0] NONCE=64'h123456789abcdef0;
 reg rf_clk=0,udp_clk=0,ctrl_clk=0,rf_clock_enabled=1,udp_clock_enabled=1;
 always #2.034505208 if(rf_clock_enabled)rf_clk=~rf_clk;
 initial begin #(ID*0.143);forever begin #3.2;if(udp_clock_enabled)udp_clk=~udp_clk;end end
 always #5.3 ctrl_clk=~ctrl_clk;
 reg rf_resetn=0,axis_resetn=0,udp_resetn=0,axi_resetn=0,bind_valid=1;
 reg failed=0;
 reg event_fire=0,event_sof=0,event_last=0;reg [63:0] event_data=0;reg [31:0] source_faults=0;
 wire [11:0] s_awaddr,s_araddr;wire [31:0] s_wdata,s_rdata;wire [3:0] s_wstrb;
 wire s_awvalid,s_awready,s_wvalid,s_wready,s_bvalid,s_bready,s_arvalid,s_arready,s_rvalid,s_rready;
 wire [1:0] s_bresp,s_rresp;wire capture_running,capture_in_grid;wire [31:0] session_faults;
 isq_register_bfm bus(.axi_clk(ctrl_clk),.*);
 wire [63:0] m_data;wire [7:0] m_keep;wire m_valid,m_last,m_user;
 reg m_ready=0,egress_enabled=1;reg [63:0] egress_completed=0;
 integer udp_cycles=0,accepted_words=0,wire_file,packet_file,packet_count=0;
 reg held=0;reg [73:0] held_word;
 reg [63:0] source_words [0:36539];
 rxs1_register_candidate dut(
  .rf_clk(rf_clk),.rf_resetn(rf_resetn),.axis_resetn(axis_resetn),.udp_clk(udp_clk),.udp_resetn(udp_resetn),.ctrl_clk(ctrl_clk),
  .bind_valid(bind_valid),.bind_nonce(NONCE),.event_fire(event_fire),.event_data(event_data),.event_keep(8'hff),.event_sof(event_sof),.event_last(event_last),.source_faults(source_faults),
  .meta_flags(32'd0),.meta_tick(64'd0),.meta_sync_epoch(64'd0),.meta_cfo_epoch(64'd0),.meta_cpe_epoch(64'd0),.meta_nco_epoch(64'd0),.meta_clock_epoch(64'd0),
  .meta_tick_num(32'd0),.meta_tick_den(32'd0),.meta_tick_domain(32'd0),.m_data(m_data),.m_keep(m_keep),.m_valid(m_valid),.m_last(m_last),.m_user(m_user),.m_ready(m_ready),
  .egress_completed(egress_completed),.egress_idle(!m_valid),.udp_path_faults(32'd0),.axi_resetn(axi_resetn),
  .s_awaddr(s_awaddr),.s_awvalid(s_awvalid),.s_awready(s_awready),.s_wdata(s_wdata),.s_wstrb(s_wstrb),.s_wvalid(s_wvalid),.s_wready(s_wready),
  .s_bresp(s_bresp),.s_bvalid(s_bvalid),.s_bready(s_bready),.s_araddr(s_araddr),.s_arvalid(s_arvalid),.s_arready(s_arready),
  .s_rdata(s_rdata),.s_rresp(s_rresp),.s_rvalid(s_rvalid),.s_rready(s_rready),
  .capture_running(capture_running),.capture_in_grid(capture_in_grid),.session_faults(session_faults));
 initial begin $readmemh("GRID_INPUT.hex",source_words);wire_file=$fopen($sformatf("WIRE_%0d.hex",ID),"w");end
 always @(negedge udp_clk)m_ready=egress_enabled && udp_cycles%19>3;
 reg marked=0,ever_after_mark=0;integer accepted_at_mark=0;
 always @(posedge capture_running)if(marked)ever_after_mark=1;
 always @(posedge rf_clk)if(dut.session.selected_fire)accepted_words=accepted_words+1;
 always @(posedge udp_clk)begin
  udp_cycles=udp_cycles+1;
  if(held && udp_resetn && (!m_valid || {m_user,m_last,m_keep,m_data}!==held_word))abort($sformatf("unstable session egress ID=%0d",ID));
  held=udp_resetn && m_valid && !m_ready;held_word={m_user,m_last,m_keep,m_data};
  if(m_valid && m_ready)begin
   if(m_keep!=255 || m_user)abort($sformatf("bad session egress ID=%0d",ID));
   $fdisplay(wire_file,"%016h %1h",m_data,m_last);
   if(packet_file==0)packet_file=$fopen($sformatf("LIVE_PACKET_%04d.hex",packet_count),"w");
   $fdisplay(packet_file,"%016h",m_data);
   if(m_last)begin
    $fclose(packet_file);packet_file=0;
    begin integer marker;marker=$fopen($sformatf("LIVE_PACKET_%04d.ready",packet_count),"w");$fclose(marker);end
    packet_count=packet_count+1;egress_completed<=egress_completed+1'b1;
   end
  end
 end
 task automatic boot;
  begin repeat(16)@(negedge rf_clk);bind_valid=0;axis_resetn=1;udp_resetn=1;rf_resetn=1;repeat(16)@(negedge rf_clk);end
 endtask
 task automatic token(input [63:0] data,input sof,last);
  begin @(negedge rf_clk);event_fire=1;event_data=data;event_sof=sof;event_last=last;@(negedge rf_clk);event_fire=0;event_sof=0;event_last=0;end
 endtask
 task automatic grid(input integer index);
  integer j;
  begin for(j=0;j<12180;j=j+1)begin token(source_words[index*12180+j],j==0,j==12179);repeat(6)@(negedge rf_clk);end end
 endtask
 task automatic finish;
  integer f;
  begin f=$fopen("BRIDGE_COUNTS.json","w");
   $fdisplay(f,"{\"accepted_words\":%0d,\"packets\":%0d,\"egress\":%0d,\"session_faults\":%0d,\"command_fault\":%0d,\"frontend_faults\":%0d,\"ever_after_mark\":%0d,\"new_accepted_after_mark\":%0d}",accepted_words,packet_count,egress_completed,session_faults,dut.command_fault,dut.registers.live_faults,ever_after_mark,accepted_words-accepted_at_mark);
   $fclose(f);$fclose(wire_file);
  end
 endtask
 task automatic abort(input string reason);
  begin if(!failed)begin failed=1;finish();end $fatal(1,"%s",reason);end
 endtask
 integer request=1,request_id,file,n,kind,offset,value,mode,stalls,strobe,scan;
 reg [31:0] reply_data;reg [1:0] reply_resp;
 initial begin
  packet_file=0;repeat(20)@(negedge ctrl_clk);axi_resetn=1;boot();
  file=$fopen("BRIDGE_READY","w");$fclose(file);
  forever begin
   // Preserve every accepted Host request across a callback deadline. CANCEL
   // must follow the outstanding request rather than overwrite its mailbox.
   file=$fopen($sformatf("REQUEST_%06d.hex",request),"r");
   if(file)begin
    scan=$fscanf(file,"%h %h %h %h %h %h %h",request_id,kind,offset,value,mode,stalls,strobe);$fclose(file);
    if(scan!=7)abort("invalid Host bridge request");
    if(request_id==request)begin
    reply_data=0;reply_resp=0;
    case(kind)
     1:bus.read_reg(offset[11:0],stalls,reply_data,reply_resp);
     2:bus.write_reg(offset[11:0],value,strobe[3:0],mode,stalls,reply_resp);
     3:case(offset)
      0:rf_clock_enabled=0;
      1:rf_clock_enabled=1;
      2:begin marked=1;ever_after_mark=0;accepted_at_mark=accepted_words;end
      3:begin axi_resetn=0;repeat(3)@(negedge ctrl_clk);axi_resetn=1;end
      4:source_faults=1;
      5:begin finish();end
      default:abort("invalid fixture stimulus");
     endcase
     default:abort("unknown Host bridge operation");
    endcase
    file=$fopen($sformatf("REPLY_%06d.hex",request),"w");$fdisplay(file,"%08h %08h %08h %08h",request,offset,reply_resp,reply_data);$fclose(file);
    file=$fopen($sformatf("REPLY_%06d.ready",request),"w");$fclose(file);request=request+1;
    end
   end
   repeat(16)@(negedge ctrl_clk);
  end
 end
 // Saved byte stimulus, never RX/FFT or RF acquisition. Wait before generating
 // grids so START acknowledgement can cross domains. Three grids in two windows.
 initial begin
  wait(capture_running);repeat(100)@(negedge rf_clk);grid(0);grid(1);
  wait(!capture_running);wait(capture_running);repeat(100)@(negedge rf_clk);grid(2);
 end
endmodule
