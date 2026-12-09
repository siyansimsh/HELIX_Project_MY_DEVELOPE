`timescale 1ns/1ps
module a2_controls_tb;
    localparam T=123776;
    reg clk=0,epoch=0,rst=0,en=0,gate=0,c=0,iv=0,qv=0,idle=1,run=1;
    reg [1:0] kcode=0;
    wire p,fault;
    wire [1:0] state;
    wire [2:0] streak;
    wire [15:0] misses,losses,early,late;
    always #2 clk=~clk;
    a2_tracker dut(.clk(clk),.epoch_resetn(epoch),.packet_resetn(rst),.rx_enable(en),.tx_valid(gate),
        .enable(run),.k_minus_one(kcode),.candidate(c),.i_valid(iv),.q_valid(qv),.packet_idle(idle),
        .publish(p),.state(state),.streak(streak),.cadence_fault(fault),
        .misses(misses),.losses(losses),.early(early),.late(late));
    integer base=80,t,regain,hit;
    reg expected;
    initial begin
        repeat(12) @(negedge clk);
        for(integer k=1;k<=4;k++) begin
            epoch=0;gate=0;rst=0;en=0;repeat(4) @(negedge clk);
            epoch=1;gate=1;rst=1;en=1;kcode=k-1;hit=0;
            regain=base+(4+k)*T+16;
            for(t=0;t<regain+T+40;t++) begin
                c=(t==base || t==base+T-32 || t==base+T+32 || t==base+2*T+32 ||
                   t==base+3*T || t==base+3*T+8 || t==base+4*T-33 ||
                   (k>1 && t==base+4*T+33) || t==regain || t==regain+T);
                iv=(t%8==0 || c);qv=iv;
                expected=(t==base+32 || t==base+T+32 || t==base+2*T+32 ||
                          t==base+3*T+32 || t==regain+32 || t==regain+T+32);
                @(posedge clk);
                if(p!==expected) $fatal(1,"K=%0d t=%0d publish=%0d exp=%0d",k,t,p,expected);
                if(p) hit++;
                @(negedge clk);
            end
            if(hit!=6 || misses!=k || losses!=1 || early!=1 || late!=1 || fault || streak!=0)
                $fatal(1,"K=%0d counts %0d %0d %0d %0d fault=%0d",k,misses,losses,early,late,fault);
            // Soft reset may end a coherent epoch; the lifetime counters belong to the RF epoch.
            gate=0;rst=0;c=0;iv=0;qv=0;repeat(3) @(negedge clk);
            if(misses!=k || losses!=1 || early!=1 || late!=1) $fatal(1,"soft reset erased counters");
            run=0;@(negedge clk);if(state!==0 || p) $fatal(1,"OFF indication");run=1;
            $display("K_RESULT k=%0d published=%0d miss=%0d loss=%0d early=%0d late=%0d",k,hit,misses,losses,early,late);
        end
        // Four intervening IQ words are required for the +4 RAM address offset.
        // Drop either lane at each of the four advances, then verify the sticky bit clears next burst.
        for(integer hole=8;hole<=32;hole+=8) begin
            gate=0;rst=1;en=1;epoch=0;repeat(4) @(negedge clk);epoch=1;gate=1;
            for(t=0;t<=base+34;t++) begin
                c=(t==base);iv=(t%8==0);qv=iv && t!=base+hole;
                @(posedge clk);if(p) $fatal(1,"unpaired published");@(negedge clk);
            end
            if(!fault)$fatal(1,"unpaired event unreported");
            gate=0;@(negedge clk);gate=1;@(negedge clk);if(fault)$fatal(1,"stale fault");
        end
        $display("A2_CONTROLS_END K_cases=4 IQ_holes=4");$finish;
    end
endmodule
