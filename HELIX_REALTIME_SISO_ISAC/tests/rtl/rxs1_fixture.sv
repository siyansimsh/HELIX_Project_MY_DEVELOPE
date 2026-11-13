`timescale 1ns/1fs
module rxs1_fixture #(parameter ID=0);
 localparam [63:0] NONCE=64'h123456789abcdef0;
 reg rf_clk=0,udp_clk=0,ctrl_clk=0,rf_clock_enabled=1,udp_clock_enabled=1;
 always #2.034505208 if(rf_clock_enabled)rf_clk=~rf_clk;
 initial begin #(ID*0.143);forever begin #3.2;if(udp_clock_enabled)udp_clk=~udp_clk;end end
 always #5.3 ctrl_clk=~ctrl_clk;
 reg rf_resetn=0,axis_resetn=0,udp_resetn=0,bind_valid=1;
 reg failed=0;
 reg event_fire=0,event_sof=0,event_last=0;reg [63:0] event_data=0;reg [31:0] source_faults=0;
 reg command_valid=0,release_valid=0,cancel_valid=0,ever_running=0;reg [7:0] command_op=0;
 reg [63:0] command_cookie=0,command_nonce=NONCE,ticket_cookie=0,release_cookie=0;
 wire command_ready,bank_valid,command_fault,capture_running,capture_in_grid;
 wire [1023:0] bank_words;wire [31:0] session_faults;
 wire [63:0] m_data;wire [7:0] m_keep;wire m_valid,m_last,m_user;
 reg m_ready=0,egress_enabled=1;reg [63:0] egress_completed=0;
 integer udp_cycles=0,accepted_words=0,wire_file;
 reg held=0;reg [73:0] held_word;
 reg [63:0] source_words [0:36539];
 rxs1_session_candidate dut(
  .rf_clk(rf_clk),.rf_resetn(rf_resetn),.axis_resetn(axis_resetn),.udp_clk(udp_clk),.udp_resetn(udp_resetn),.ctrl_clk(ctrl_clk),
  .bind_valid(bind_valid),.bind_nonce(NONCE),.event_fire(event_fire),.event_data(event_data),.event_keep(8'hff),.event_sof(event_sof),.event_last(event_last),.source_faults(source_faults),
  .meta_flags(32'd0),.meta_tick(64'd0),.meta_sync_epoch(64'd0),.meta_cfo_epoch(64'd0),.meta_cpe_epoch(64'd0),.meta_nco_epoch(64'd0),.meta_clock_epoch(64'd0),
  .meta_tick_num(32'd0),.meta_tick_den(32'd0),.meta_tick_domain(32'd0),.m_data(m_data),.m_keep(m_keep),.m_valid(m_valid),.m_last(m_last),.m_user(m_user),.m_ready(m_ready),
  .egress_completed(egress_completed),.egress_idle(!m_valid),.udp_path_faults(32'd0),.command_valid(command_valid),.command_op(command_op),.command_cookie(command_cookie),.command_nonce(command_nonce),
  .ticket_cookie(ticket_cookie),.cancel_valid(cancel_valid),.command_ready(command_ready),.release_valid(release_valid),.release_cookie(release_cookie),.bank_valid(bank_valid),.command_fault(command_fault),
  .bank_words(bank_words),.capture_running(capture_running),.capture_in_grid(capture_in_grid),.session_faults(session_faults));
 initial begin $readmemh("GRID_INPUT.hex",source_words);wire_file=$fopen($sformatf("WIRE_%0d.hex",ID),"w");end
 always @(negedge udp_clk)m_ready=egress_enabled && udp_cycles%19>3;
 always @(posedge capture_running)ever_running=1;
 always @(posedge rf_clk)if(dut.selected_fire)accepted_words=accepted_words+1;
 always @(posedge udp_clk)begin
  udp_cycles=udp_cycles+1;
  if(held && udp_resetn && (!m_valid || {m_user,m_last,m_keep,m_data}!==held_word))abort($sformatf("unstable session egress ID=%0d",ID));
  held=udp_resetn && m_valid && !m_ready;held_word={m_user,m_last,m_keep,m_data};
  if(m_valid && m_ready)begin
   if(m_keep!=255 || m_user)abort($sformatf("bad session egress ID=%0d",ID));
   $fdisplay(wire_file,"%016h %1h",m_data,m_last);if(m_last)egress_completed<=egress_completed+1'b1;
  end
 end
 task automatic boot;
  begin repeat(16)@(negedge rf_clk);bind_valid=0;axis_resetn=1;udp_resetn=1;rf_resetn=1;repeat(16)@(negedge rf_clk);end
 endtask
 task automatic issue(input [7:0] op,input [63:0] cookie,ticket,input [63:0] nonce=NONCE);
  integer n;
  begin
   n=0;while(!command_ready)begin @(negedge ctrl_clk);n=n+1;if(n>10000)abort($sformatf("command ready timeout ID=%0d",ID));end
   @(negedge ctrl_clk);command_op=op;command_cookie=cookie;ticket_cookie=ticket;command_nonce=nonce;command_valid=1;
   @(negedge ctrl_clk);command_valid=0;
  end
 endtask
 task automatic await_bank(input [63:0] cookie);
  integer n;
  begin n=0;while(!bank_valid)begin @(negedge ctrl_clk);n=n+1;if(command_fault || n>200000)abort($sformatf("bank timeout/fault ID=%0d cookie=%0d",ID,cookie));end
   if(bank_words[8*32+:64]!=cookie)abort($sformatf("bank cookie mismatch"));
  end
 endtask
 task automatic dump(input string filename);
  integer file,j;
  begin file=$fopen(filename,"w");for(j=0;j<32;j=j+1)$fdisplay(file,"%08h",bank_words[j*32+:32]);$fclose(file);end
 endtask
 task automatic release_bank(input [63:0] cookie);
  begin @(negedge ctrl_clk);release_cookie=cookie;release_valid=1;@(negedge ctrl_clk);release_valid=0;end
 endtask
 task automatic token(input [63:0] data,input sof,last);
  begin @(negedge rf_clk);event_fire=1;event_data=data;event_sof=sof;event_last=last;@(negedge rf_clk);event_fire=0;event_sof=0;event_last=0;end
 endtask
 task automatic grid(input integer index);
  integer j;
  begin for(j=0;j<12180;j=j+1)begin token(source_words[index*12180+j],j==0,j==12179);repeat(6)@(negedge rf_clk);end end
 endtask
 task automatic finish;
  integer file;
  begin
   file=$fopen($sformatf("COUNTS_%0d.json",ID),"w");
   $fdisplay(file,"{\"case\":%0d,\"command_fault\":%0d,\"session_faults\":%0d,\"producer_faults\":%0d,\"source_cdc_faults\":%0d,\"dest_cdc_faults\":%0d,\"grid_starts\":%0d,\"grid_sent\":%0d,\"source_packets\":%0d,\"udp_packets\":%0d,\"egress_packets\":%0d,\"accepted_words\":%0d,\"ever_running\":%0d}",
    ID,command_fault,session_faults,dut.producer_faults,dut.cdc_source_faults,dut.cdc_dest_faults,dut.observed_starts,dut.observed_sent,dut.source_committed,dut.dest_delivered,egress_completed,accepted_words,ever_running);
   $fclose(file);$fclose(wire_file);
  end
 endtask
 task automatic abort(input string reason);
  begin
   if(!failed)begin failed=1;finish();end
   $fatal(1,"%s",reason);
  end
 endtask
endmodule
