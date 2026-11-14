// Candidate stream serializer, same lane/control encoding as reference LBM.
// Logical payload is explicit; storage must contain complete vector8 I/Q16.
// DMA TLAST is diagnostic only. Payload TLAST comes from the bound profile.
module lbm_sample_formatter(
 input wire clk,resetn,fifo_resetn,run,
 input wire cfg_valid,input wire [31:0] cfg_control,cfg_storage_bytes,
 output wire cfg_ready,output reg configured=0,
 input wire [255:0] s_data,input wire [31:0] s_keep,
 input wire s_last,s_valid,output wire s_ready,
 output wire [63:0] m_data,output wire [7:0] m_keep,
 output wire m_last,m_valid,input wire m_ready,output wire trigger,
 output reg [3:0] faults=0,output reg stopped=0,output wire wait_input,
 output reg [63:0] vector_count=0,sample_count=0,frame_count=0,dma_last_count=0
);
 reg [255:0] words[0:1];reg rp=0,wp=0;reg [1:0] count=0,pair_index=0,last_pair=0;
 reg [15:0] groups=0,in_group=0,out_group=0;reg started=0;
 wire healthy=configured && !faults && !stopped && fifo_resetn && run;
 assign cfg_ready=!configured && !faults && !stopped && !run;
 assign m_valid=healthy && count!=0;
 wire final_vector=out_group==groups-1;
 wire end_vector=pair_index==(final_vector?last_pair:2'd3);
 wire take_out=m_valid && m_ready;
 wire pop=take_out && end_vector;
 assign s_ready=healthy && (count<2 || pop);
 wire take_in=s_valid && s_ready;
 reg [31:0] required_keep;
 always @*begin
  required_keep=32'hffffffff;
  if(in_group==groups-1)case(last_pair)
   0:required_keep=32'hf000f000;
   1:required_keep=32'hff00ff00;
   2:required_keep=32'hfff0fff0;
   default:required_keep=32'hffffffff;
  endcase
 end
 wire keep_ok=(s_keep & required_keep)==required_keep;
 wire push=take_in && keep_ok;
 wire [255:0] head=words[rp];
 wire [15:0] i0=head[(7-2*pair_index)*16+:16],i1=head[(6-2*pair_index)*16+:16];
 wire [15:0] q0=head[128+(7-2*pair_index)*16+:16],q1=head[128+(6-2*pair_index)*16+:16];
 assign m_data=m_valid?{q1,q0,i1,i0}:64'd0;
 assign m_keep=m_valid?8'hff:8'd0;
 assign m_last=m_valid && final_vector && end_vector;
 assign trigger=take_out && out_group==0 && pair_index==0;
 assign wait_input=healthy && count==0;
 always @(posedge clk)begin
  if(!resetn)begin
   configured<=0;faults<=0;stopped<=0;started<=0;groups<=0;last_pair<=0;
   rp<=0;wp<=0;count<=0;pair_index<=0;in_group<=0;out_group<=0;
   vector_count<=0;sample_count<=0;frame_count<=0;dma_last_count<=0;
  end else begin
   if(cfg_valid && cfg_ready)begin
    if(cfg_control[31:19]!=0 || cfg_control[16] || cfg_control[15:0]==0 || cfg_control[15:0]>8192 ||
       cfg_storage_bytes<32 || cfg_storage_bytes>262144 || cfg_storage_bytes[4:0]!=0 ||
       {16'd0,cfg_control[15:0]}!=(cfg_storage_bytes>>5))faults[0]<=1;
    else begin configured<=1;groups<=cfg_control[15:0];last_pair<=cfg_control[18:17];end
   end
   // The LBM FIFO reset does not erase the control register's configuration.
   // A reset after streaming starts is terminal, never a warm restart.
   if(!fifo_resetn)begin
    rp<=0;wp<=0;count<=0;pair_index<=0;in_group<=0;out_group<=0;
    if(started)begin faults[2]<=1;stopped<=1;end
   end else if(healthy)begin
    started<=1;
    if(take_in && !keep_ok)faults[1]<=1;
    if(push)begin
     words[wp]<=s_data;wp<=~wp;vector_count<=vector_count+1;
     if(s_last)dma_last_count<=dma_last_count+1;
     in_group<=in_group==groups-1?16'd0:in_group+1;
    end
    if(take_out)begin
     sample_count<=sample_count+2;
     if(end_vector)begin
      rp<=~rp;pair_index<=0;
      if(final_vector)begin out_group<=0;frame_count<=frame_count+1;end
      else out_group<=out_group+1;
     end else pair_index<=pair_index+1;
    end
    case({push,pop})
     2'b10:count<=count+1;
     2'b01:count<=count-1;
     default:count<=count;
    endcase
   end
   if(started && !run)begin faults[2]<=1;stopped<=1;end
  end
 end
endmodule
