// Diagnostic only. Shorter CP frames exercise the production serializer and FIR
// elastic interface. Each signed half of each FIFO word carries its own ordinal.
`timescale 1ns/1ps
module ups_handshake_tb;
    reg clk=0, rstn=0;
    always #2 clk=~clk;
    integer words, accepted=0, cycle=0, beats=0;
    wire ready, valid_out, starved;
    wire input_valid=rstn && accepted<64*words;
    wire last_in=input_valid && accepted%words==words-1;
    wire [15:0] low=2*accepted, high=2*accepted+1;
    TxUpsampleIFS_top dut(.clk(clk),.rstn(rstn),.dataIn_re({high,low}),.dataIn_im({high,low}^{2{16'h5aa5}}),
        .validIn(input_valid),.readyIn(ready),.lastIn(last_in),.triggerIn(1'b1),
        .ic_BW_SEL(1'b1),.ic_TIMER(32'd0),.readyOut(1'b1),.validOut(valid_out),.p3_starvation(starved));
    always @(posedge clk) begin
        cycle<=cycle+1;
        if(input_valid && ready) accepted<=accepted+1;
        if(valid_out) beats<=beats+1;
        if(starved) $fatal(1,"unexpected input starvation");
    end
    initial begin
        if(!$value$plusargs("WORDS=%d",words)) words=128;
        repeat(40) @(negedge clk);
        rstn=1;
        repeat(64*words*($test$plusargs("DIRECTED") ? 24 : 8)+4000) @(negedge clk);
        $display("UPS_TRACE words=%0d accepted=%0d dac_valid=%0d expected=%0d",words,accepted,beats,64*words*8);
        $finish;
    end
endmodule
