`timescale 1ns/1ps
module legacy_domain_reset_unit(output reg done=0);
 reg [2:0] clocks=0,clock_on=7;
 reg permitn=0;
 wire [2:0] resetn;
 always #3.2 if(clock_on[0])clocks[0]=~clocks[0];
 always #3.1 if(clock_on[1])clocks[1]=~clocks[1];
 always #2.0345 if(clock_on[2])clocks[2]=~clocks[2];
 for(genvar d=0;d<3;d=d+1)begin:domains
  legacy_domain_reset_release dut(.clk(clocks[d]),.permitn(permitn),.resetn(resetn[d]));
 end
 integer edges[0:2];integer checks=0,out;
 for(genvar d=0;d<3;d=d+1)begin:monitors
  initial edges[d]=0;
  always @(negedge permitn)edges[d]=0;
  always @(posedge clocks[d])begin
   if(permitn)edges[d]=edges[d]+1;else edges[d]=0;
   #0.01;
   if(resetn[d] !== (permitn && edges[d]>=2))$fatal(1,"domain release edge mismatch domain%0d",d);
  end
 end
 initial begin
  #30;permitn=1;#60;
  if(resetn!=7)$fatal(1,"cold domain releases");checks=checks+1;
  for(integer d=0;d<3;d=d+1)begin
   @(negedge clocks[d]);clock_on[d]=0;
   #1.13;permitn=0;#0.01;
   if(resetn!=0)$fatal(1,"async invalidation with clock stopped");checks=checks+1;
   #11.71;permitn=1;#60;
   if(resetn[d]!=0)$fatal(1,"stopped domain released without edges");checks=checks+1;
   for(integer other=0;other<3;other=other+1)if(other!=d && !resetn[other])$fatal(1,"running domain did not release");
   clock_on[d]=1;#60;
   if(resetn!=7)$fatal(1,"resumed domain did not release after two edges");checks=checks+1;
  end
  for(integer n=0;n<12;n=n+1)begin
   #1.17;permitn=0;#0.01;
   if(resetn!=0)$fatal(1,"phase sweep async invalidation");checks=checks+1;
   #2.19;permitn=1;#21.37;
   if(resetn!=7)$fatal(1,"phase sweep release");checks=checks+1;
  end
  out=$fopen("DOMAIN_RESET_UNIT.json","w");
  $fdisplay(out,"{\"checks\":%0d,\"stopped_domains\":3,\"phase_sweeps\":12,\"release_edges\":2,\"async_assertion\":1}",checks);$fclose(out);
  done=1;clock_on=0;
 end
 initial begin #10000;if(!done)$fatal(1,"domain reset unit deadline");end
endmodule
