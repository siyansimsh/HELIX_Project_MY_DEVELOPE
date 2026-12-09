`timescale 1ps/1ps
// Short segments from the same ADC recording. Each lane uses the production
// IQ multiplier, the LOW filter and its two-sample repacker.
module a2_gain_front_tb;
    reg clk=0, rstn=0;
    always begin #2034 clk=1; #2035 clk=0; end
    reg [63:0] adc=0;
    reg [11:0] gain[5];
    wire valid[5];
    wire [31:0] wi[5], wq[5];
    for (genvar k=0;k<5;k++) begin: path
        wire [31:0] ai,aq;
        reg [31:0] ci=0,cq=0;
        automatic_gain_control_v1_0 agc(.aclk(clk),.aresetn(rstn),.axi_resetn(rstn),
            .slot_detected(1'b0),.slot_finished(1'b0),.s00_axis_tdata(adc[63:32]),
            .s01_axis_tdata(adc[31:0]),.m00_axis_tdata(ai),.m01_axis_tdata(aq));
        initial force agc.control=32'h80000320;
        wire [11:0] measured_gain = gain[k];
        initial force agc.gain_b1=measured_gain;
        always @(posedge clk) begin ci<=ai; cq<=aq; end
        agc_front front(.clk(clk),.rst(!rstn),.i(ci),.q(cq),.wi(wi[k]),.wq(wq[k]),.wv(valid[k]));
    end
    integer descriptor, stim, obs, id, first, last, keep, tick, rows=0;
    reg [63:0] sample;
    integer g0,g1,g2,g3,g4;
    initial begin
        descriptor=$fopen("segments.txt","r"); stim=$fopen("stim.txt","r"); obs=$fopen("pairs.tsv","w");
        if(!descriptor || !stim || !obs) $fatal(1,"front files");
        for(integer k=0;k<5;k++) gain[k]=256;
        while ($fscanf(descriptor,"%d %d %d %d",id,first,last,keep)==4) begin
            rstn=0; adc=0; repeat(32) @(negedge clk); rstn=1;
            for(tick=first;tick<=last;tick++) begin
                if($fscanf(stim,"%h %d %d %d %d %d",sample,g0,g1,g2,g3,g4)!=6) $fatal(1,"short front input");
                adc=sample;gain[0]=g0;gain[1]=g1;gain[2]=g2;gain[3]=g3;gain[4]=g4;
                @(posedge clk);
                if(tick>=keep) begin
                    for(integer k=0;k<5;k++) if(valid[k]!==valid[0]) $fatal(1,"different filter phase");
                    if(valid[0]) begin
                        for(integer k=0;k<5;k++) if((^{wi[k],wq[k]})===1'bx) $fatal(1,"unknown paired IQ");
                        $fdisplay(obs,"%0d %0d %08h%08h %08h%08h %08h%08h %08h%08h %08h%08h",id,tick,
                            wi[0],wq[0],wi[1],wq[1],wi[2],wq[2],wi[3],wq[3],wi[4],wq[4]);rows++;
                    end
                end
                @(negedge clk);
            end
        end
        $fclose(descriptor);$fclose(stim);$fclose(obs);
        $display("GAIN_FRONT_END pairs=%0d",rows);$finish;
    end
endmodule
