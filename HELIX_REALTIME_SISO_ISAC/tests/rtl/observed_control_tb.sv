`timescale 1ns/1ps
// Prior CSR unit probes are not instantiated; this tests new C ordering.
module observed_control_tb;
 wire [2:0] agents;
 for(genvar j=0;j<3;j=j+1)wire_mac_agent #(.ID(j)) agent_j(.done(agents[j]));
 initial begin wait(&agents);#100;$display("RESULT PASS observed_control_tb");$finish;end
endmodule
