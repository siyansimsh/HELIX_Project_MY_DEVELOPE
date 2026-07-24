`timescale 1ns/1ps

module xsim_smoke_tb;
    initial begin
        #10;
        $display("XSIM_SMOKE_PASS");
        $finish;
    end
endmodule
