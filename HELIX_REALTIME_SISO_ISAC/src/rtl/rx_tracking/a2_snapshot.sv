// Frame one coherent diagnostic snapshot on the original 32-bit XPM loss
// channel. Every frame contains the command credit; no extra ACK crossing.
module a2_snapshot (
    input wire rf, axi, input wire [31:0] lost_rf, count_rf, offset_rf,
    input wire [8:0] state_rf, input wire credit_rf,
    output reg [31:0] lost_axi=0, count_axi=0, offset_axi=0,
    output reg [8:0] state_axi=2, output reg credit_axi=0,
    output reg credit_sample=0
);
    reg [31:0] lost=0, count=0, offsets=0;
    reg [8:0] status=2;
    reg [2:0] word_id=0;
    reg [31:0] hold=0;
    reg send=0;
    wire acknowledged, valid;
    wire [31:0] word_in;
    always @(posedge rf) begin
        if(!send && !acknowledged) begin
            send<=1;
            hold[31:28]<={credit_rf,word_id};
            hold[27:16]<=0;
            case(word_id)
                0: begin
                    lost<=lost_rf;count<=count_rf;offsets<=offset_rf;status<=state_rf;
                    hold[15:0]<=lost_rf[15:0];
                end
                1: hold[15:0]<=lost[31:16];
                2: hold[15:0]<={7'b0,status};
                3: hold[15:0]<=count[15:0];
                4: hold[15:0]<=count[31:16];
                5: hold[15:0]<=offsets[15:0];
                6: hold[15:0]<=offsets[31:16];
                default: hold[15:0]<=0;
            endcase
        end else if(send && acknowledged) begin
            send<=0;
            word_id<=word_id==6 ? 0 : word_id+1'b1;
        end
    end
    // The handshake primitive, width, and pipeline depths are the same as
    // p1_snapshot. The destination pulse serves only the local unpacker.
    xpm_cdc_handshake #(.DEST_EXT_HSK(0),.DEST_SYNC_FF(3),.SRC_SYNC_FF(3),
        .INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1),.WIDTH(32)) x(
        .src_clk(rf),.src_in(hold),.src_send(send),.src_rcv(acknowledged),
        .dest_clk(axi),.dest_out(word_in),.dest_req(valid),.dest_ack(1'b0));
    reg [31:0] next_lost=0,next_count=0;
    reg [15:0] next_early=0;
    reg [8:0] next_status=2;
    always @(posedge axi) credit_sample<=valid;
    always @(posedge axi) if(valid) begin
        credit_axi<=word_in[31];
        case(word_in[30:28])
            0: next_lost[15:0]<=word_in[15:0];
            1: next_lost[31:16]<=word_in[15:0];
            2: next_status<=word_in[8:0];
            3: next_count[15:0]<=word_in[15:0];
            4: next_count[31:16]<=word_in[15:0];
            5: next_early<=word_in[15:0];
            6: begin
                lost_axi<=next_lost;count_axi<=next_count;state_axi<=next_status;
                offset_axi<={word_in[15:0],next_early};
            end
        endcase
    end
endmodule
