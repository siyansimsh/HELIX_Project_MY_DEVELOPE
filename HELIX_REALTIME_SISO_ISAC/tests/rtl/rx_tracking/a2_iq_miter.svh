  // Reference lane uses bd826f51c's already recorded M+5 output schedule.
  // Old and new A2 both read RAM with +4 words at the same physical edge.
  integer exp_file, ref_count, ref_index, old_ticks[256], keep[256], ord[256];
  integer window_index, ref_beats, ref_last;
  reg ref_request=0;
  wire ref_marker,ref_valid,ref_tlast;
  wire [31:0] ref_i,ref_q;
  packet_sync historical_ram(.aclk(rf),.aresetn(rst),.syncIn(ref_request),.delayIn(14'd10396),
    .slotLength(16'd15472),.syncOut(ref_marker),.s00_axis_tdata(di),.s01_axis_tdata(dq),
    .s00_axis_tvalid(iv),.s01_axis_tvalid(qv),.s00_axis_tkeep(4'hf),.s01_axis_tkeep(4'hf),
    .s00_axis_tlast(1'b0),.s01_axis_tlast(1'b0),.m00_axis_tready(1'b1),.m01_axis_tready(1'b1),
    .m00_axis_tdata(ref_i),.m01_axis_tdata(ref_q),.m00_axis_tvalid(ref_valid),.m00_axis_tlast(ref_tlast));
  task reference_case;
    if($fscanf(exp_file,"%d",ref_count)!=1) $fatal(1,"case schedule");
    for(integer j=0;j<ref_count;j++)
      if($fscanf(exp_file,"%d %d %d",old_ticks[j],keep[j],ord[j])!=3) $fatal(1,"old marker");
    ref_index=0;window_index=-1;ref_beats=0;ref_last=0;ref_request=0;
  endtask
  task reference_input;
    ref_request=(ref_index<ref_count && old_ticks[ref_index]==t+1);
    if(ref_request) ref_index++;
  endtask
  task finish_window;
    if(window_index>=0) begin
      $display("IQ_WINDOW id=%0d ordinal=%0d kept=%0d beats=%0d last=%0d",id,ord[window_index],
               keep[window_index],ref_beats,ref_last);
    end
  endtask
  task compare_word;
    if(ref_marker) begin
      finish_window();window_index++;ref_beats=0;ref_last=0;
      if(window_index>=ref_count || t!=old_ticks[window_index]+1) $fatal(1,"reference opening coordinate");
    end
    if(ref_valid) ref_beats++;
    if(ref_tlast) ref_last++;
    if(window_index>=0 && !keep[window_index]) begin
      if({marker,pv,pl}!==3'b000)$fatal(1,"unwanted retained word at id=%0d t=%0d",id,t);
    end else begin
      if({marker,pv,pl}!=={ref_marker,ref_valid,ref_tlast})$fatal(1,"frame control id=%0d t=%0d",id,t);
      if(pv && (((^{pi,pq,ref_i,ref_q})===1'bx) || {pi,pq}!=={ref_i,ref_q}))
        $fatal(1,"IQ data id=%0d t=%0d",id,t);
    end
  endtask
