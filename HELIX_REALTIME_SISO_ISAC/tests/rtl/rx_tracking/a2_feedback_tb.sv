`timescale 1ps/1ps
module a2_feedback_tb;
    reg clk=0,rst=0;
    always begin #2034 clk=1; #2035 clk=0; end
    reg [31:0] di=0,dq=0,control=800;
    wire [31:0] oi[2],oq[2];
    reg [1:0] started=0,ended=0;
    wire [11:0] gain[2],pending[2];
    for(genvar j=0;j<2;j++) begin: paths
        automatic_gain_control_v1_0 agc(.aclk(clk),.aresetn(rst),.axi_resetn(rst),
            .slot_detected(started[j]),.slot_finished(ended[j]),
            .s00_axis_tdata(di),.s01_axis_tdata(dq),.m00_axis_tdata(oi[j]),.m01_axis_tdata(oq[j]));
        assign gain[j]=agc.gain_b1;
        assign pending[j]=agc.gain_b0;
    end
    integer adc,events,trace,changes,cycles,t,e[2][4],first_gain=-1,first_iq=-1,n_gain=0,n_iq=0;
    reg [63:0] sample;
    reg [11:0] previous[2],applied;
    initial begin
        if(!$value$plusargs("CYCLES=%d",cycles)) $fatal(1,"missing count");
        adc=$fopen("adc.bin","rb");events=$fopen("feedback.txt","r");trace=$fopen("gains.tsv","w");
        changes=$fopen("changes.tsv","w");
        if(!adc||!events||!trace||!changes) $fatal(1,"missing file");
        $fdisplay(changes,"first_used_tick\tlane\told_q8\tnew_q8");
        for(integer j=0;j<2;j++) for(integer k=0;k<4;k++)
            if($fscanf(events,"%d",e[j][k])!=1) $fatal(1,"feedback schedule");
        force paths[0].agc.control=control;
        force paths[1].agc.control=control;
        repeat(32) @(negedge clk);rst=1;previous[0]=256;previous[1]=256;
        for(t=0;t<cycles;t++) begin
            if($fread(sample,adc)!=8) $fatal(1,"short adc");
            {di,dq}=sample;
            if(t==256) control=32'h80000320;
            for(integer j=0;j<2;j++) begin
                started[j]=(t==e[j][0] || t==e[j][2]);
                ended[j]=(t==e[j][1] || t==e[j][3]);
            end
            @(posedge clk);
            // agc.data_out_* samples data_in * this pre-NBA gain_b1 on
            // this edge. gain_b0 is pending; it is never the multiplier gain.
            for(integer j=0;j<2;j++) begin
                applied=control[31] ? gain[j] : 12'd256;
                if((^applied)===1'bx) $fatal(1,"unknown multiplier code at %0d",t);
                if(applied!=previous[j])
                    $fdisplay(changes,"%0d\t%0d\t%0d\t%0d",t,j,previous[j],applied);
                previous[j]=applied;
            end
            if(started || ended) $fdisplay(trace,"%0d %0d %0d %0d %0d %0d %0d",t,started,ended,
                                            pending[0],gain[0],pending[1],gain[1]);
            if(gain[0]!==gain[1]) begin if(first_gain<0) first_gain=t;n_gain++;end
            if({oi[0],oq[0]}!=={oi[1],oq[1]}) begin if(first_iq<0) first_iq=t;n_iq++;end
            @(negedge clk);
        end
        $fclose(trace);$fclose(changes);
        $display("FEEDBACK_END first_gain=%0d first_iq=%0d different_gain_ticks=%0d different_iq_ticks=%0d",first_gain,first_iq,n_gain,n_iq);
        $finish;
    end
endmodule
