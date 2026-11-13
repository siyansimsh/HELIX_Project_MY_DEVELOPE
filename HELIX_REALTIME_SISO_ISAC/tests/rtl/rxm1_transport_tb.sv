`timescale 1ns/1fs
// Pinned repository FIFO/checksum/UDP/IP/Ethernet modules; no ARP, MAC/FCS, PHY.
module rxm1_transport_case #(parameter ID=0)(output reg done);
 initial done=0;
 wire  cs_s_udp_hdr_ready;
 wire  cs_m_udp_hdr_valid;
 wire [47:0] cs_m_eth_dest_mac;
 wire [47:0] cs_m_eth_src_mac;
 wire [15:0] cs_m_eth_type;
 wire [3:0] cs_m_ip_version;
 wire [3:0] cs_m_ip_ihl;
 wire [5:0] cs_m_ip_dscp;
 wire [1:0] cs_m_ip_ecn;
 wire [15:0] cs_m_ip_length;
 wire [15:0] cs_m_ip_identification;
 wire [2:0] cs_m_ip_flags;
 wire [12:0] cs_m_ip_fragment_offset;
 wire [7:0] cs_m_ip_ttl;
 wire [7:0] cs_m_ip_protocol;
 wire [15:0] cs_m_ip_header_checksum;
 wire [31:0] cs_m_ip_source_ip;
 wire [31:0] cs_m_ip_dest_ip;
 wire [15:0] cs_m_udp_source_port;
 wire [15:0] cs_m_udp_dest_port;
 wire [15:0] cs_m_udp_length;
 wire [15:0] cs_m_udp_checksum;
 wire [63:0] cs_m_udp_payload_axis_tdata;
 wire [7:0] cs_m_udp_payload_axis_tkeep;
 wire  cs_m_udp_payload_axis_tvalid;
 wire  cs_m_udp_payload_axis_tlast;
 wire  cs_m_udp_payload_axis_tuser;
 wire  cs_busy;
 wire  up_s_udp_hdr_ready;
 wire  up_s_udp_payload_axis_tready;
 wire  up_m_ip_hdr_valid;
 wire [47:0] up_m_eth_dest_mac;
 wire [47:0] up_m_eth_src_mac;
 wire [15:0] up_m_eth_type;
 wire [3:0] up_m_ip_version;
 wire [3:0] up_m_ip_ihl;
 wire [5:0] up_m_ip_dscp;
 wire [1:0] up_m_ip_ecn;
 wire [15:0] up_m_ip_length;
 wire [15:0] up_m_ip_identification;
 wire [2:0] up_m_ip_flags;
 wire [12:0] up_m_ip_fragment_offset;
 wire [7:0] up_m_ip_ttl;
 wire [7:0] up_m_ip_protocol;
 wire [15:0] up_m_ip_header_checksum;
 wire [31:0] up_m_ip_source_ip;
 wire [31:0] up_m_ip_dest_ip;
 wire [63:0] up_m_ip_payload_axis_tdata;
 wire [7:0] up_m_ip_payload_axis_tkeep;
 wire  up_m_ip_payload_axis_tvalid;
 wire  up_m_ip_payload_axis_tlast;
 wire  up_m_ip_payload_axis_tuser;
 wire  up_busy;
 wire  up_error_payload_early_termination;
 wire  ip_s_ip_hdr_ready;
 wire  ip_s_ip_payload_axis_tready;
 wire  ip_m_eth_hdr_valid;
 wire [47:0] ip_m_eth_dest_mac;
 wire [47:0] ip_m_eth_src_mac;
 wire [15:0] ip_m_eth_type;
 wire [63:0] ip_m_eth_payload_axis_tdata;
 wire [7:0] ip_m_eth_payload_axis_tkeep;
 wire  ip_m_eth_payload_axis_tvalid;
 wire  ip_m_eth_payload_axis_tlast;
 wire  ip_m_eth_payload_axis_tuser;
 wire  ip_busy;
 wire  ip_error_payload_early_termination;
 wire  et_s_eth_hdr_ready;
 wire  et_s_eth_payload_axis_tready;
 wire [64-1:0] et_m_axis_tdata;
 wire [8-1:0] et_m_axis_tkeep;
 wire  et_m_axis_tvalid;
 wire  et_m_axis_tlast;
 wire  et_m_axis_tuser;
 wire  et_busy;

 wire cs_s_udp_payload_axis_tready;
 reg sc=0,mc=0,clock_enable=1;
 localparam real S_HALF=ID==1 ? 3.2:2.034505208;
 localparam real M_HALF=ID==1 ? 2.034505208:ID==2 ? 4.111:3.2;
 always #(S_HALF)sc=~sc;
 initial begin #(0.713*ID);forever begin #(M_HALF);if(clock_enable)mc=~mc;end end
 initial if(ID==3)begin #50000;clock_enable=0;#50000;clock_enable=1;end
 reg sr=1,mr=1,sv=0,sl=0;reg [63:0] sd=0;
 wire ready,cv,cl,cu;wire [63:0] cd;wire [7:0] ck;
 wire [31:0] sf,mf;wire [63:0] committed,delivered;
 rxm1_datagram_cdc transport(.s_clk(sc),.s_reset(sr),.m_clk(mc),.m_reset(mr),
  .s_data(sd),.s_keep(8'hff),.s_valid(sv),.s_last(sl),.s_user(1'b0),.s_ready(ready),
  .m_data(cd),.m_keep(ck),.m_valid(cv),.m_last(cl),.m_user(cu),.m_ready(cs_s_udp_payload_axis_tready),
  .s_faults(sf),.m_faults(mf),.s_committed(committed),.m_delivered(delivered));
 reg wire_ready=0;integer cycles=0,frames=0,source_stalls=0,wire_stalls=0,words=0;
 integer eth_file,cdc_file,summary_file,i;reg [64:0] stimulus [0:37115];
 reg held=0;reg [73:0] held_word;
 always @(negedge mc)wire_ready=cycles>10000 && cycles%23>5 && cycles%71!=33;
 always @(posedge sc)begin
  if(sv && !ready)source_stalls=source_stalls+1;
  if(sv && ready)words=words+1;
  if(!sr && sf!=0)$fatal(1,"source fault case %0d %h",ID,sf);
 end
 always @(posedge mc)begin
  cycles=cycles+1;
  if(!mr && mf!=0)$fatal(1,"destination fault case %0d %h",ID,mf);
  if(held && !mr && (!et_m_axis_tvalid || {et_m_axis_tuser,et_m_axis_tlast,et_m_axis_tkeep,et_m_axis_tdata}!==held_word))$fatal(1,"unstable frame under stall");
  held=!mr && et_m_axis_tvalid && !wire_ready;
  held_word={et_m_axis_tuser,et_m_axis_tlast,et_m_axis_tkeep,et_m_axis_tdata};if(held)wire_stalls=wire_stalls+1;
  if(cv && cs_s_udp_payload_axis_tready)begin
   if(ck!=255 || cu)$fatal(1,"CDC changed byte mask/user");
   $fdisplay(cdc_file,"%016h %1h",cd,cl);
  end
  if(et_m_axis_tvalid && wire_ready)begin
   if(et_m_axis_tuser)$fatal(1,"wire bad frame");
   $fdisplay(eth_file,"%016h %02h %1h %1h",et_m_axis_tdata,et_m_axis_tkeep,et_m_axis_tlast,et_m_axis_tuser);
   if(et_m_axis_tlast)frames=frames+1;
  end
 end
 initial begin
  $readmemh("RXM1_INPUT.hex",stimulus);
  eth_file=$fopen($sformatf("ETH_%0d.hex",ID),"w");cdc_file=$fopen($sformatf("CDC_%0d.hex",ID),"w");
  repeat(16)@(negedge sc);sr=0;mr=0;repeat(16)@(negedge sc);
  for(i=0;i<37116;i=i+1)begin
   @(negedge sc);sv=1;sd=stimulus[i][63:0];sl=stimulus[i][64];
   do @(posedge sc);while(!ready);
   if(i%117==29)begin @(negedge sc);sv=0;repeat(3)@(negedge sc);end
  end
  @(negedge sc);sv=0;
  wait(frames==36);repeat(32)@(negedge sc);
  if(committed!=36 || delivered!=36 || words!=37116 || source_stalls==0 || wire_stalls==0 || sf || mf)$fatal(1,"transport denominator");
  summary_file=$fopen($sformatf("COUNTS_%0d.json",ID),"w");
  $fdisplay(summary_file,"{\"case\":%0d,\"input_beats\":%0d,\"committed\":%0d,\"delivered\":%0d,\"ethernet_frames\":%0d,\"source_stalls\":%0d,\"wire_stalls\":%0d,\"s_faults\":%0d,\"m_faults\":%0d}",ID,words,committed,delivered,frames,source_stalls,wire_stalls,sf,mf);
  $fclose(summary_file);$fclose(eth_file);$fclose(cdc_file);done=1;
  $display("PASS metadata_transport_clock_case_%0d",ID);
 end
 udp_checksum_gen_64 #(.PAYLOAD_FIFO_DEPTH(9000),.HEADER_FIFO_DEPTH(8)) cs (
 .clk(mc),
 .rst(mr),
 .s_udp_hdr_valid(cv),
 .s_udp_hdr_ready(cs_s_udp_hdr_ready),
 .s_eth_dest_mac(48'h020000000002),
 .s_eth_src_mac(48'h020000000001),
 .s_eth_type(16'h0800),
 .s_ip_version(4'd4),
 .s_ip_ihl(4'd5),
 .s_ip_dscp(6'd0),
 .s_ip_ecn(2'd0),
 .s_ip_identification(16'd0),
 .s_ip_flags(3'd2),
 .s_ip_fragment_offset(13'd0),
 .s_ip_ttl(8'd64),
 .s_ip_header_checksum(16'd0),
 .s_ip_source_ip(32'hc0000201),
 .s_ip_dest_ip(32'hc6336402),
 .s_udp_source_port(16'd10001),
 .s_udp_dest_port(16'd10001),
 .s_udp_payload_axis_tdata(cd),
 .s_udp_payload_axis_tkeep(ck),
 .s_udp_payload_axis_tvalid(cv),
 .s_udp_payload_axis_tready(cs_s_udp_payload_axis_tready),
 .s_udp_payload_axis_tlast(cl),
 .s_udp_payload_axis_tuser(cu),
 .m_udp_hdr_valid(cs_m_udp_hdr_valid),
 .m_udp_hdr_ready(up_s_udp_hdr_ready),
 .m_eth_dest_mac(cs_m_eth_dest_mac),
 .m_eth_src_mac(cs_m_eth_src_mac),
 .m_eth_type(cs_m_eth_type),
 .m_ip_version(cs_m_ip_version),
 .m_ip_ihl(cs_m_ip_ihl),
 .m_ip_dscp(cs_m_ip_dscp),
 .m_ip_ecn(cs_m_ip_ecn),
 .m_ip_length(cs_m_ip_length),
 .m_ip_identification(cs_m_ip_identification),
 .m_ip_flags(cs_m_ip_flags),
 .m_ip_fragment_offset(cs_m_ip_fragment_offset),
 .m_ip_ttl(cs_m_ip_ttl),
 .m_ip_protocol(cs_m_ip_protocol),
 .m_ip_header_checksum(cs_m_ip_header_checksum),
 .m_ip_source_ip(cs_m_ip_source_ip),
 .m_ip_dest_ip(cs_m_ip_dest_ip),
 .m_udp_source_port(cs_m_udp_source_port),
 .m_udp_dest_port(cs_m_udp_dest_port),
 .m_udp_length(cs_m_udp_length),
 .m_udp_checksum(cs_m_udp_checksum),
 .m_udp_payload_axis_tdata(cs_m_udp_payload_axis_tdata),
 .m_udp_payload_axis_tkeep(cs_m_udp_payload_axis_tkeep),
 .m_udp_payload_axis_tvalid(cs_m_udp_payload_axis_tvalid),
 .m_udp_payload_axis_tready(up_s_udp_payload_axis_tready),
 .m_udp_payload_axis_tlast(cs_m_udp_payload_axis_tlast),
 .m_udp_payload_axis_tuser(cs_m_udp_payload_axis_tuser),
 .busy(cs_busy)
 );
 udp_ip_tx_64 up (
 .clk(mc),
 .rst(mr),
 .s_udp_hdr_valid(cs_m_udp_hdr_valid),
 .s_udp_hdr_ready(up_s_udp_hdr_ready),
 .s_eth_dest_mac(cs_m_eth_dest_mac),
 .s_eth_src_mac(cs_m_eth_src_mac),
 .s_eth_type(cs_m_eth_type),
 .s_ip_version(cs_m_ip_version),
 .s_ip_ihl(cs_m_ip_ihl),
 .s_ip_dscp(cs_m_ip_dscp),
 .s_ip_ecn(cs_m_ip_ecn),
 .s_ip_identification(cs_m_ip_identification),
 .s_ip_flags(cs_m_ip_flags),
 .s_ip_fragment_offset(cs_m_ip_fragment_offset),
 .s_ip_ttl(cs_m_ip_ttl),
 .s_ip_protocol(cs_m_ip_protocol),
 .s_ip_header_checksum(cs_m_ip_header_checksum),
 .s_ip_source_ip(cs_m_ip_source_ip),
 .s_ip_dest_ip(cs_m_ip_dest_ip),
 .s_udp_source_port(cs_m_udp_source_port),
 .s_udp_dest_port(cs_m_udp_dest_port),
 .s_udp_length(cs_m_udp_length),
 .s_udp_checksum(cs_m_udp_checksum),
 .s_udp_payload_axis_tdata(cs_m_udp_payload_axis_tdata),
 .s_udp_payload_axis_tkeep(cs_m_udp_payload_axis_tkeep),
 .s_udp_payload_axis_tvalid(cs_m_udp_payload_axis_tvalid),
 .s_udp_payload_axis_tready(up_s_udp_payload_axis_tready),
 .s_udp_payload_axis_tlast(cs_m_udp_payload_axis_tlast),
 .s_udp_payload_axis_tuser(cs_m_udp_payload_axis_tuser),
 .m_ip_hdr_valid(up_m_ip_hdr_valid),
 .m_ip_hdr_ready(ip_s_ip_hdr_ready),
 .m_eth_dest_mac(up_m_eth_dest_mac),
 .m_eth_src_mac(up_m_eth_src_mac),
 .m_eth_type(up_m_eth_type),
 .m_ip_version(up_m_ip_version),
 .m_ip_ihl(up_m_ip_ihl),
 .m_ip_dscp(up_m_ip_dscp),
 .m_ip_ecn(up_m_ip_ecn),
 .m_ip_length(up_m_ip_length),
 .m_ip_identification(up_m_ip_identification),
 .m_ip_flags(up_m_ip_flags),
 .m_ip_fragment_offset(up_m_ip_fragment_offset),
 .m_ip_ttl(up_m_ip_ttl),
 .m_ip_protocol(up_m_ip_protocol),
 .m_ip_header_checksum(up_m_ip_header_checksum),
 .m_ip_source_ip(up_m_ip_source_ip),
 .m_ip_dest_ip(up_m_ip_dest_ip),
 .m_ip_payload_axis_tdata(up_m_ip_payload_axis_tdata),
 .m_ip_payload_axis_tkeep(up_m_ip_payload_axis_tkeep),
 .m_ip_payload_axis_tvalid(up_m_ip_payload_axis_tvalid),
 .m_ip_payload_axis_tready(ip_s_ip_payload_axis_tready),
 .m_ip_payload_axis_tlast(up_m_ip_payload_axis_tlast),
 .m_ip_payload_axis_tuser(up_m_ip_payload_axis_tuser),
 .busy(up_busy),
 .error_payload_early_termination(up_error_payload_early_termination)
 );
 ip_eth_tx_64 ip (
 .clk(mc),
 .rst(mr),
 .s_ip_hdr_valid(up_m_ip_hdr_valid),
 .s_ip_hdr_ready(ip_s_ip_hdr_ready),
 .s_eth_dest_mac(up_m_eth_dest_mac),
 .s_eth_src_mac(up_m_eth_src_mac),
 .s_eth_type(up_m_eth_type),
 .s_ip_dscp(up_m_ip_dscp),
 .s_ip_ecn(up_m_ip_ecn),
 .s_ip_length(up_m_ip_length),
 .s_ip_identification(up_m_ip_identification),
 .s_ip_flags(up_m_ip_flags),
 .s_ip_fragment_offset(up_m_ip_fragment_offset),
 .s_ip_ttl(up_m_ip_ttl),
 .s_ip_protocol(up_m_ip_protocol),
 .s_ip_source_ip(up_m_ip_source_ip),
 .s_ip_dest_ip(up_m_ip_dest_ip),
 .s_ip_payload_axis_tdata(up_m_ip_payload_axis_tdata),
 .s_ip_payload_axis_tkeep(up_m_ip_payload_axis_tkeep),
 .s_ip_payload_axis_tvalid(up_m_ip_payload_axis_tvalid),
 .s_ip_payload_axis_tready(ip_s_ip_payload_axis_tready),
 .s_ip_payload_axis_tlast(up_m_ip_payload_axis_tlast),
 .s_ip_payload_axis_tuser(up_m_ip_payload_axis_tuser),
 .m_eth_hdr_valid(ip_m_eth_hdr_valid),
 .m_eth_hdr_ready(et_s_eth_hdr_ready),
 .m_eth_dest_mac(ip_m_eth_dest_mac),
 .m_eth_src_mac(ip_m_eth_src_mac),
 .m_eth_type(ip_m_eth_type),
 .m_eth_payload_axis_tdata(ip_m_eth_payload_axis_tdata),
 .m_eth_payload_axis_tkeep(ip_m_eth_payload_axis_tkeep),
 .m_eth_payload_axis_tvalid(ip_m_eth_payload_axis_tvalid),
 .m_eth_payload_axis_tready(et_s_eth_payload_axis_tready),
 .m_eth_payload_axis_tlast(ip_m_eth_payload_axis_tlast),
 .m_eth_payload_axis_tuser(ip_m_eth_payload_axis_tuser),
 .busy(ip_busy),
 .error_payload_early_termination(ip_error_payload_early_termination)
 );
 eth_axis_tx #(.DATA_WIDTH(64),.KEEP_ENABLE(1),.KEEP_WIDTH(8)) et (
 .clk(mc),
 .rst(mr),
 .s_eth_hdr_valid(ip_m_eth_hdr_valid),
 .s_eth_hdr_ready(et_s_eth_hdr_ready),
 .s_eth_dest_mac(ip_m_eth_dest_mac),
 .s_eth_src_mac(ip_m_eth_src_mac),
 .s_eth_type(ip_m_eth_type),
 .s_eth_payload_axis_tdata(ip_m_eth_payload_axis_tdata),
 .s_eth_payload_axis_tkeep(ip_m_eth_payload_axis_tkeep),
 .s_eth_payload_axis_tvalid(ip_m_eth_payload_axis_tvalid),
 .s_eth_payload_axis_tready(et_s_eth_payload_axis_tready),
 .s_eth_payload_axis_tlast(ip_m_eth_payload_axis_tlast),
 .s_eth_payload_axis_tuser(ip_m_eth_payload_axis_tuser),
 .m_axis_tdata(et_m_axis_tdata),
 .m_axis_tkeep(et_m_axis_tkeep),
 .m_axis_tvalid(et_m_axis_tvalid),
 .m_axis_tready(wire_ready),
 .m_axis_tlast(et_m_axis_tlast),
 .m_axis_tuser(et_m_axis_tuser),
 .busy(et_busy)
 );
endmodule
module rxm1_transport_tb;
 wire [3:0] complete;genvar n;reg done=0;
 generate for(n=0;n<4;n=n+1)begin
  rxm1_transport_case #(.ID(n)) unit(.done(complete[n]));
 end endgenerate
 initial begin wait(&complete);done=1;$display("RESULT PASS rxm1_transport_tb");$finish;end
 initial begin #30000000;$fatal(1,"transport deadline");end
endmodule
