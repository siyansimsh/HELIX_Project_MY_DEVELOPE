`timescale 1ps/1ps
// Observational harness: a commit-time snapshot travels in ONE handshake
// launched by the rising DAC valid. Ten independent sampling phases observe it.
module compare_cdc_tb;
  localparam integer T=123776, PERIOD=4069;
  reg src=0, commit=0, level=0, near_fall=0, request_token=0, previous=0, token=0;
  reg [31:0] config_n=0, frozen_n=0;
  wire [9:0] ack;
  integer id=0, ccycle=0;
  always begin #2034 src=1; #2035 src=0; end
  always @(posedge src) begin
    ccycle=ccycle+1;
    previous<=level;
    if(commit) begin
      if(ack !== {10{request_token}} || level) $fatal(1,"overlapping fixture");
      frozen_n<=config_n>1 ? config_n : 1;
      token<=!token;
      $display("COMMIT id=%0d proposed=%0d cycle=%0d",id,config_n,ccycle);
    end
    if(level && !previous) request_token<=token;
  end
  for(genvar p=0;p<10;p=p+1) begin: view
    reg clk=0, seen_level=0, seen_gate=0;
    longint edge_index=0, target_ps, offset;
    initial forever begin
      if(p<8) offset=p*PERIOD/8;
      else if(p==8) offset=near_fall ? -1 : 1;
      else offset=near_fall ? 1 : -1;
      target_ps=2034+edge_index*PERIOD+offset;
      #(target_ps-$time) clk=1; #2034 clk=0; edge_index=edge_index+1;
    end
    wire gate, req_rx;
    reg accepted=0, received_token=0;
    reg [32:0] bundle=0;
    xpm_cdc_single #(.SRC_INPUT_REG(1),.DEST_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1))
      envelope(.src_clk(src),.src_in(level),.dest_clk(clk),.dest_out(gate));
    // One outstanding commit; TX holds the bundle until the acknowledgement
    // returns. Each view is a separate experiment with its own reverse path.
    xpm_cdc_single #(.SRC_INPUT_REG(0),.DEST_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1))
      request(.src_clk(src),.src_in(request_token),.dest_clk(clk),.dest_out(req_rx));
    always @(posedge clk) begin
      accepted<=req_rx!=received_token;
      if(req_rx!=received_token) begin
        bundle<={token,frozen_n};
        received_token<=req_rx;
      end
    end
    xpm_cdc_single #(.SRC_INPUT_REG(0),.DEST_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1))
      acknowledge(.src_clk(clk),.src_in(received_token),.dest_clk(src),.dest_out(ack[p]));
    integer tick=0, start_tick, end_tick, rise, desc_tick, n_seen, token_seen, events=0;
    always @(negedge clk) begin
      tick=tick+1;
      // Direct source observation is only written in the scoreboard ledger.
      if(level && !seen_level) begin start_tick=tick; events=0; end
      if(!level && seen_level) end_tick=tick;
      if(gate && !seen_gate) rise=tick;
      if(accepted) begin
        desc_tick=tick; n_seen=bundle[31:0]; token_seen=bundle[32]; events=events+1;
      end
      if(!gate && seen_gate) begin
        if(events!=1 || n_seen!=frozen_n || token_seen!=token) $fatal(1,"torn or repeated descriptor");
        $display("CDC id=%0d phase=%0d n=%0d token=%0d s=%0d endtick=%0d r=%0d fall=%0d d=%0d",
                 id,p,n_seen,token_seen,start_tick,end_tick,rise,tick,desc_tick);
      end
      seen_level=level; seen_gate=gate;
    end
  end
  task automatic burst(input integer requested,input integer lead);
    integer effective;
    effective=requested>1 ? requested : 1;
    @(negedge src); config_n=requested; commit=1;
    @(negedge src); commit=0; config_n=32'h80010005;
    repeat(lead) @(posedge src);
    level<=1;
    $display("START id=%0d at_ps=%0t",id,$time);
    repeat(effective*T-8) @(posedge src); near_fall<=1;
    repeat(8) @(posedge src); level<=0;
    $display("END id=%0d at_ps=%0t",id,$time);
    repeat(24) @(posedge src); near_fall=0;
    if(ack !== {10{request_token}}) $fatal(1,"handshake failed to return idle");
    id=id+1;
  endtask
  initial begin
    repeat(120) @(posedge src);
    burst(0,1); burst(2,73); burst(16,128); burst(64,13);
    burst(16,5); burst(2,1); burst(16,91); burst(1,7);
    $display("CDC_COMPARISON_END"); $finish;
  end
endmodule
