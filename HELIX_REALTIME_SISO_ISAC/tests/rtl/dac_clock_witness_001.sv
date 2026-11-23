`timescale 1ps/1ps
// Deferred simulation observer. No functional output or physical time claim.
module dac_clock_witness_001 #(
 parameter string OUTPUT_PATH="DAC_CLOCK_RLE.tsv",
 parameter longint unsigned MAX_SAMPLES=0,
 parameter longint unsigned MAX_ROWS=0
)(
 input wire clk, resetn, ctrl_resetn, observe_clock,
 input wire dac_valid, dac_ready,
 input wire [7:0] dac_keep,
 input wire dac_last, dac_trigger, starvation,
 input wire [31:0] status_rf,
 input wire [63:0] profile_version, dac_data
);
 // Sampling is explicitly before the edge, independent of active-region order.
 clocking sampled @(posedge clk);
  default input #1step;
  input resetn,ctrl_resetn,observe_clock,dac_valid,dac_ready,dac_keep;
  input dac_last,dac_trigger,starvation,status_rf,profile_version,dac_data;
 endclocking
 integer fd=0,ef=0;
 bit failed=0;
 longint unsigned samples=0,rows=0,span_count=0,span_first_cycle=0;
 longint unsigned span_first_ps=0,span_last_ps=0,span_period_ps=0,previous_ps=0;
 reg [175:0] span_value;
 reg [175:0] edge_value;
 longint unsigned edge_ps,delta_ps;

 task automatic fail_witness(input string reason);
  begin
   if(!failed)begin
    failed=1;
    ef=$fopen("DAC_CLOCK_WITNESS_FAILED.txt","w");
    if(ef!=0)begin $fdisplay(ef,"%s %0d %0d %0d",reason,samples,rows,$time);$fclose(ef);end
   end
   $fatal(1,"DAC clock witness %s",reason);
  end
 endtask

 task automatic flush_span;
  begin
   if(span_count!=0 && !failed)begin
    if(rows==MAX_ROWS)fail_witness("row_limit");
    // Binary preserves every known bit even in a partially unknown nibble.
    $fdisplay(fd,"%0d %0d %0d %0d %0d %b",span_first_cycle,span_count,
      span_first_ps,span_period_ps,span_last_ps,span_value);
    rows=rows+1;span_count=0;
   end
  end
 endtask

 task automatic begin_span(input reg [175:0] value,input longint unsigned now_ps);
  begin
   span_value=value;span_count=1;span_first_cycle=samples;
   span_first_ps=now_ps;span_last_ps=now_ps;span_period_ps=0;
  end
 endtask

 initial begin
  if(MAX_SAMPLES==0 || MAX_ROWS==0)fail_witness("explicit_limits_required");
  fd=$fopen(OUTPUT_PATH,"w");
  if(fd==0)fail_witness("output_open");
  $fdisplay(fd,"HELIX_DAC_CLOCK_RLE_V1 width176 clocking_input_1step time_unit_ps1");
 end

 always @(sampled)begin
  if(!failed)begin
   if(fd==0)fail_witness("edge_before_observer_ready");
   if(samples==MAX_SAMPLES)fail_witness("sample_limit");
   samples=samples+1;edge_ps=$time;
   edge_value={sampled.resetn,sampled.ctrl_resetn,sampled.observe_clock,
     sampled.dac_valid,sampled.dac_ready,sampled.dac_keep,
     sampled.dac_last,sampled.dac_trigger,sampled.starvation,
     sampled.status_rf,sampled.profile_version,sampled.dac_data};
   if(span_count==0)begin_span(edge_value,edge_ps);
   else begin
    if(edge_ps<=previous_ps)fail_witness("non_increasing_edge_time");
    delta_ps=edge_ps-previous_ps;
    if(edge_value!==span_value || (span_count>1 && delta_ps!=span_period_ps))begin
     flush_span();begin_span(edge_value,edge_ps);
    end else begin
     if(span_count==1)span_period_ps=delta_ps;
     span_count=span_count+1;span_last_ps=edge_ps;
    end
   end
   previous_ps=edge_ps;
  end
 end

 final begin
  if(fd!=0)begin
   if(!failed)begin
    flush_span();
    if(!failed)$fdisplay(fd,"END %0d %0d %0d",samples,rows,previous_ps);
   end
   $fflush(fd);$fclose(fd);
  end
 end
endmodule
