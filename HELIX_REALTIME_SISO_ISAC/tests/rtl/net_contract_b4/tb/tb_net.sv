`timescale 1ps/1ps
// Network control path co-verification for bitstream B (2026-12-01).
// Real RTL: udp_stack_64b_v1_0 (MAC + legacy UDP + ISAC raw mode 2, GT PHY replaced by eth_10g_0 stub),
// helix_ethernet_axis_0, helix_network_control_0 (NET1, LWE, HRC), helix_pbm1_dma_0, helix_hpm1_control_0
// (rebuild-A F2 bridge). Wiring generated from the B hwh (gen/nets.svh, gen/insts.svh).
// Modelled: PS clocks/resets, run_udp_resetn, AXI masters, ETH DMA S2MM sink / MM2S source, XGMII.
// Plusargs: MODE=b4|nobind|early|rx8|rx8stall, OUT=<results.tsv>
module tb;
  // ---------------- clocks / PHY ----------------
  reg udp_clk = 0, phy_rst = 1;
  reg [63:0] xgmii_rxd = {8{8'h07}};
  reg [7:0]  xgmii_rxc = 8'hff;
  always #3200 udp_clk = ~udp_clk;                       // 156.25 MHz

`include "../gen/nets.svh"

  always #5000 zynq_ultra_ps_e_0_pl_clk0 = ~zynq_ultra_ps_e_0_pl_clk0;  // 100 MHz
  always #4000 zynq_ultra_ps_e_0_pl_clk1 = ~zynq_ultra_ps_e_0_pl_clk1;  // 125 MHz
  always @* helix_rx_route_cause_or_0_Res = helix_network_control_0_udp_causes;  // | rxr route (idle)

`include "../gen/insts.svh"

  wire ps_clk = zynq_ultra_ps_e_0_pl_clk0;
  string MODE, OUT;
  integer fd, errors = 0;
  realtime t_lmk = 100us;

  task automatic note(input string k, input string v);
    $display("RESULT %s %s", k, v);
    $fwrite(fd, "%s\t%s\t%s\t%0t\n", MODE, k, v, $realtime);
  endtask
  task automatic check(input string k, input bit ok, input string v);
    note(k, {ok ? "PASS " : "FAIL ", v});
    if (!ok) errors++;
  endtask

  // ---------------- fault monitors ----------------
  reg [31:0] first_udp_causes = 0, first_ps_causes = 0; realtime t_udp_causes = 0, t_ps_causes = 0;
  reg pbm_fatal_seen = 0;
  always @(posedge udp_clk) begin
    if (helix_ethernet_axis_0_udp_causes != 0 && first_udp_causes == 0) begin
      first_udp_causes <= helix_ethernet_axis_0_udp_causes; t_udp_causes <= $realtime; end
    if (helix_pbm1_dma_0_pbm_fatal) pbm_fatal_seen <= 1;
  end
  always @(posedge ps_clk)
    if (helix_hpm1_control_0_combined_ps_causes != 0 && first_ps_causes == 0) begin
      first_ps_causes <= helix_hpm1_control_0_combined_ps_causes; t_ps_causes <= $realtime; end
  realtime t_target_up = 0;
  always @(posedge helix_hpm1_control_0_target_resetn) if (t_target_up == 0) t_target_up = $realtime;

  // ---------------- AXI-lite masters ----------------
  // M01: udp_stack S00 (pl_clk0). M26: HPM1 ctrl (pl_clk0, 14-bit). M28: NET1 (udp_clk, 12-bit).
`define AXI_TASKS(P, CLK, NAME) \
  task automatic NAME``_wr(input [39:0] a, input [31:0] d, output [1:0] resp, output realtime waited); \
    realtime t0; t0 = $realtime; \
    @(posedge CLK); P``_awaddr <= a; P``_awvalid <= 1; P``_wdata <= d; P``_wstrb <= 4'hf; P``_wvalid <= 1; P``_bready <= 1; \
    fork \
      begin do @(posedge CLK); while (!P``_awready); P``_awvalid <= 0; end \
      begin do @(posedge CLK); while (!P``_wready); P``_wvalid <= 0; end \
    join \
    while (!P``_bvalid) @(posedge CLK); \
    resp = P``_bresp_value(); @(posedge CLK); P``_bready <= 0; waited = $realtime - t0; \
  endtask \
  task automatic NAME``_rd(input [39:0] a, output [31:0] d, output [1:0] resp, output realtime waited); \
    realtime t0; t0 = $realtime; \
    @(posedge CLK); P``_araddr <= a; P``_arvalid <= 1; P``_rready <= 1; \
    do @(posedge CLK); while (!P``_arready); P``_arvalid <= 0; \
    while (!P``_rvalid) @(posedge CLK); \
    d = P``_rdata; resp = P``_rresp_value(); @(posedge CLK); P``_rready <= 0; waited = $realtime - t0; \
  endtask

  function automatic [1:0] axi_interconnect_7_M01_AXI_bresp_value(); return 2'b00; endfunction
  function automatic [1:0] axi_interconnect_7_M01_AXI_rresp_value(); return 2'b00; endfunction
  function automatic [1:0] axi_interconnect_7_M26_AXI_bresp_value(); return axi_interconnect_7_M26_AXI_bresp; endfunction
  function automatic [1:0] axi_interconnect_7_M26_AXI_rresp_value(); return axi_interconnect_7_M26_AXI_rresp; endfunction
  function automatic [1:0] axi_interconnect_7_M28_AXI_bresp_value(); return axi_interconnect_7_M28_AXI_bresp; endfunction
  function automatic [1:0] axi_interconnect_7_M28_AXI_rresp_value(); return axi_interconnect_7_M28_AXI_rresp; endfunction
  `AXI_TASKS(axi_interconnect_7_M01_AXI, ps_clk, udp)
  `AXI_TASKS(axi_interconnect_7_M26_AXI, ps_clk, hpm1)
  `AXI_TASKS(axi_interconnect_7_M28_AXI, udp_clk, net1)

  // B4 register helpers (same offsets/values as HELIX_fw/b2_ws/b4/src/net1_lwe.c)
  localparam [31:0] LOCAL_IP = 32'hC0A80580, PEER_IP = 32'hC0A80501, MAC_LO = 32'hBAED09E8,
                    MAC_HI = 32'h90E2, LEGACY_PORT = 10000, HRC_PORT = 10002;
  localparam [39:0] LWE = 40'h2000;   // HPM1 page 2
  reg [63:0] nonce = 64'h0000_0123_4567_89AB | 64'd1;
  task automatic n1w(input [11:0] o, input [31:0] d); reg [1:0] r; realtime w;
    net1_wr(o, d, r, w); if (r != 0) begin errors++; note("net1_wr_resp", $sformatf("%03h resp=%0d", o, r)); end endtask
  task automatic n1r(input [11:0] o, output [31:0] d); reg [1:0] r; realtime w;
    net1_rd(o, d, r, w); if (r != 0) begin errors++; note("net1_rd_resp", $sformatf("%03h resp=%0d", o, r)); end endtask
  task automatic lw(input [11:0] o, input [31:0] d); reg [1:0] r; realtime w;
    hpm1_wr(LWE + o, d, r, w); if (r != 0) begin errors++; note("lwe_wr_resp", $sformatf("%03h resp=%0d", o, r)); end endtask
  task automatic lr(input [11:0] o, output [31:0] d); reg [1:0] r; realtime w;
    hpm1_rd(LWE + o, d, r, w); if (r != 0) begin errors++; note("lwe_rd_resp", $sformatf("%03h resp=%0d", o, r)); end endtask

  // ---------------- XGMII RX (host -> board) ----------------
  function automatic [31:0] crc32(input byte unsigned b[$]);
    reg [31:0] c; c = 32'hffffffff;
    foreach (b[i]) begin c ^= b[i]; repeat (8) c = c[0] ? (c >> 1) ^ 32'hEDB88320 : (c >> 1); end
    return ~c;
  endfunction
  task automatic xgmii_send(input byte unsigned f_in[$]);
    byte unsigned f[$], s[$]; bit cs[$]; reg [31:0] fcs; int i;
    f = f_in; while (f.size() < 60) f.push_back(8'h00);
    fcs = crc32(f);
    s.push_back(8'hFB); cs.push_back(1); repeat (6) begin s.push_back(8'h55); cs.push_back(0); end
    s.push_back(8'hD5); cs.push_back(0);
    foreach (f[k]) begin s.push_back(f[k]); cs.push_back(0); end
    for (i = 0; i < 4; i++) begin s.push_back(fcs[8*i+:8]); cs.push_back(0); end
    s.push_back(8'hFD); cs.push_back(1);
    while (s.size() % 8) begin s.push_back(8'h07); cs.push_back(1); end
    for (i = 0; i < s.size(); i += 8) begin
      @(posedge udp_clk);
      for (int l = 0; l < 8; l++) begin xgmii_rxd[8*l+:8] <= s[i+l]; xgmii_rxc[l] <= cs[i+l]; end
    end
    @(posedge udp_clk); xgmii_rxd <= {8{8'h07}}; xgmii_rxc <= 8'hff;
    repeat (16) @(posedge udp_clk);
  endtask
  task automatic load_hex(input string fn, output byte unsigned f[$]);
    int h; int v; f = {}; h = $fopen(fn, "r");
    while ($fscanf(h, "%h", v) == 1) f.push_back(v[7:0]);
    $fclose(h);
  endtask

  // ---------------- XGMII TX (board -> host) decoder ----------------
  wire [63:0] txd = udp_stack_0.eth_10g_0_inst.phy_xgmii_txd;
  wire [7:0]  txc = udp_stack_0.eth_10g_0_inst.phy_xgmii_txc;
  byte unsigned txq[$][$]; byte unsigned cur[$]; bit in_frame = 0;
  always @(posedge udp_clk) begin
    for (int l = 0; l < 8; l++) begin
      byte unsigned b; bit c; b = txd[8*l+:8]; c = txc[l];
      if (!in_frame) begin if (c && b == 8'hFB) begin in_frame = 1; cur = {}; end end
      else if (c) begin
        if (b == 8'hFD) txq.push_back(cur);
        in_frame = 0;
      end else cur.push_back(b);
    end
  end
  function automatic bit qeq(input byte unsigned a[$], input byte unsigned b[$]);
    if (a.size() != b.size()) return 0;
    foreach (a[i]) if (a[i] != b[i]) return 0;
    return 1;
  endfunction
  function automatic string hexs(input byte unsigned f[$]);
    string s; s = ""; foreach (f[i]) s = {s, $sformatf("%02x", f[i])}; return s;
  endfunction
  task automatic tx_wait(output byte unsigned f[$], output bit got, input realtime tmax);
    realtime t0; t0 = $realtime; got = 0;
    while (txq.size() == 0 && $realtime - t0 < tmax) @(posedge udp_clk);
    if (txq.size()) begin
      byte unsigned raw[$]; raw = txq.pop_front();
      // raw = 6x55 D5 frame FCS
      f = raw[7:$]; got = 1;
    end
  endtask
  function automatic bit fcs_ok(input byte unsigned f[$]);
    byte unsigned d[$]; reg [31:0] c;
    if (f.size() < 64) return 0;
    d = f[0:f.size()-5]; c = crc32(d);
    return {f[f.size()-1], f[f.size()-2], f[f.size()-3], f[f.size()-4]} == c;
  endfunction

  // ---------------- ETH DMA models ----------------
  byte unsigned s2mm[$][$]; byte unsigned s2cur[$];
  always @(posedge udp_clk)
    if (eth_dma_internal_axis_data_fifo_0_s_axis_tvalid && eth_dma_internal_axis_data_fifo_0_s_axis_tready) begin
      for (int l = 0; l < 8; l++) if (eth_dma_internal_axis_data_fifo_0_s_axis_tkeep[l])
        s2cur.push_back(eth_dma_internal_axis_data_fifo_0_s_axis_tdata[8*l+:8]);
      if (eth_dma_internal_axis_data_fifo_0_s_axis_tlast) begin s2mm.push_back(s2cur); s2cur = {}; end
    end
  // One 4-byte MM2S beat. accepted=0 when TREADY never came within tmax (offer withdrawn, as a
  // DMA that never completes would leave it; the RTL latches foreign_dma on VALID alone).
  task automatic mm2s_reply_t(input [31:0] v, input realtime tmax, output bit accepted);
    realtime t0; accepted = 0;
    @(posedge udp_clk);
    eth_dma_internal_axis_register_slice_2_m_axis_tdata <= {32'd0, v};
    eth_dma_internal_axis_register_slice_2_m_axis_tkeep <= 8'h0f;
    eth_dma_internal_axis_register_slice_2_m_axis_tlast <= 1;
    eth_dma_internal_axis_register_slice_2_m_axis_tvalid <= 1;
    t0 = $realtime;
    do begin @(posedge udp_clk); accepted = eth_dma_internal_axis_register_slice_2_m_axis_tready; end
    while (!accepted && $realtime - t0 < tmax);
    eth_dma_internal_axis_register_slice_2_m_axis_tvalid <= 0;
  endtask
  task automatic mm2s_reply(input [31:0] v);
    bit a; mm2s_reply_t(v, 100us, a);
    if (!a) begin errors++; note("mm2s_not_accepted", $sformatf("v=%08h", v)); end
  endtask

  // ---------------- scenario pieces ----------------
  task automatic udp10g_init();   // UDP10G_init(): IP, GW, IFG/8, PKT/8
    reg [1:0] r; realtime w;
    udp_wr(40'h0, LOCAL_IP, r, w); udp_wr(40'h4, 32'hC0A805FF, r, w);
    udp_wr(40'h8, 4096/8, r, w); udp_wr(40'hC, 8192/8, r, w);
  endtask
  task automatic b4_bringup();
    reg [31:0] v0, v1, v2, v3; reg [1:0] r; realtime w;
    udp_rd(40'h0, v0, r, w); check("b4_udp_ip", v0 == LOCAL_IP, $sformatf("%08h", v0));
    n1r(12'h000, v0); n1r(12'h004, v1); n1r(12'h008, v2); n1r(12'h00C, v3);
    check("b4_net1_id", v0 == 32'h3154454E && v1 == 32'h10000 && v2 == 0 && v3 == 0,
          $sformatf("id=%08h ver=%08h st=%08h flt=%08h", v0, v1, v2, v3));
    n1r(12'h02C, v0); check("b4_net1_live_ip", v0 == LOCAL_IP, $sformatf("%08h", v0));
    n1w(12'h040, nonce[31:0]); n1w(12'h044, nonce[63:32]); n1w(12'h048, LOCAL_IP); n1w(12'h04C, PEER_IP);
    n1w(12'h050, MAC_LO); n1w(12'h054, (HRC_PORT << 16) | MAC_HI); n1w(12'h058, LEGACY_PORT); n1w(12'h030, 1);
    n1r(12'h008, v2); n1r(12'h00C, v3); n1r(12'h034, v1);
    check("b4_net1_bound", v2 == 3 && v3 == 0, $sformatf("st=%08h flt=%08h written=%08h", v2, v3, v1));
    lr(12'h000, v0); lr(12'h004, v1); lr(12'h008, v2); lr(12'h00C, v3);
    check("b4_lwe_id", v0 == 32'h3145574C && v1 == 32'h10000 && v2 == 0 && v3 == 0,
          $sformatf("id=%08h ver=%08h st=%08h fatal=%08h", v0, v1, v2, v3));
    lw(12'h040, nonce[31:0]); lw(12'h044, nonce[63:32]); lw(12'h020, 1);
    lr(12'h008, v2); lr(12'h00C, v3);
    check("b4_lwe_bound", v2 == 32'h21 && v3 == 0, $sformatf("st=%08h fatal=%08h", v2, v3));
  endtask
  task automatic expect_s2mm(input string tag, input byte unsigned want[$], input realtime tmax);
    realtime t0; byte unsigned g[$]; t0 = $realtime;
    while (s2mm.size() == 0 && $realtime - t0 < tmax) @(posedge udp_clk);
    if (s2mm.size()) begin g = s2mm.pop_front(); check(tag, qeq(g, want), $sformatf("len=%0d %s", g.size(), hexs(g))); end
    else check(tag, 0, "no S2MM frame");
  endtask
  task automatic lwe_reply(input string tag, input [63:0] ticket, input [31:0] value);
    reg [31:0] st, ft; byte unsigned f[$]; bit got; realtime t0;
    lw(12'h048, ticket[31:0]); lw(12'h04C, ticket[63:32]); lw(12'h050, ticket[31:0]); lw(12'h054, ticket[63:32]);
    lw(12'h058, value); lw(12'h020, 2); lr(12'h008, st);
    check({tag, "_active"}, st == 32'h03, $sformatf("st=%08h", st));
    mm2s_reply(value);
    tx_wait_ps(f, got, 200us);
    if (got) begin
      bit ok; ok = fcs_ok(f) && f.size() >= 46 + 4 &&
        {f[0],f[1],f[2],f[3],f[4],f[5]} == 48'h90e2baed09e8 && {f[6],f[7],f[8],f[9],f[10],f[11]} == 48'h020000000000 &&
        f[12] == 8'h08 && f[13] == 8'h00 && f[23] == 17 &&
        {f[26],f[27],f[28],f[29]} == LOCAL_IP && {f[30],f[31],f[32],f[33]} == PEER_IP &&
        {f[34],f[35]} == 16'd10000 && {f[36],f[37]} == LEGACY_PORT && {f[38],f[39]} == 16'd12 &&
        {f[45],f[44],f[43],f[42]} == value;
      check({tag, "_tx_frame"}, ok, $sformatf("len=%0d %s", f.size(), hexs(f)));
    end else check({tag, "_tx_frame"}, 0, "no TX frame");
    t0 = $realtime;
    do lr(12'h008, st); while (!(st & 32'h0c) && $realtime - t0 < 5ms);
    lr(12'h00C, ft);
    check({tag, "_done"}, st == 32'h05 && ft == 0, $sformatf("st=%08h fatal=%08h after %0t", st, ft, $realtime - t0));
    lw(12'h020, 5); lr(12'h008, st);
    check({tag, "_retired"}, st == 32'h21, $sformatf("st=%08h", st));
  endtask
  task automatic arp_check(input string tag);
    byte unsigned arp[$], f[$]; bit got;
    load_hex("frame_arp_req.hex", arp); xgmii_send(arp); tx_wait(f, got, 100us);
    check(tag, got && fcs_ok(f) && f[12] == 8'h08 && f[13] == 8'h06 && f[21] == 2,
          got ? $sformatf("len=%0d %s", f.size(), hexs(f)) : "no ARP reply");
  endtask

  // ---------------- (i) RX8 legacy RF lane: sid1_udp_aggregate m_axis -> udp_stack s00_axis ----------------
  // Frames that are not the PS reply are kept in other_tx (RF lane frames, ARP requests).
  byte unsigned other_tx[$][$];
  function automatic bit is_udp(input byte unsigned f[$], input int sport);
    return f.size() >= 42 && f[12] == 8'h08 && f[13] == 8'h00 && f[23] == 17 && {f[34], f[35]} == sport;
  endfunction
  task automatic tx_wait_ps(output byte unsigned f[$], output bit got, input realtime tmax);
    realtime t0; t0 = $realtime; got = 0;
    while (!got && $realtime - t0 < tmax) begin
      if (txq.size()) begin
        byte unsigned raw[$], g[$]; raw = txq.pop_front(); g = raw[7:$];
        if (is_udp(g, 10000)) begin f = g; got = 1; end else other_tx.push_back(g);
      end else @(posedge udp_clk);
    end
  endtask
  function automatic string classify(input byte unsigned f[$]);
    if (f.size() >= 42 && f[12] == 8'h08 && f[13] == 8'h06)
      return $sformatf("arp op=%0d tpa=%02x%02x%02x%02x dmac=%02x%02x%02x%02x%02x%02x", f[21], f[38], f[39], f[40], f[41],
                       f[0], f[1], f[2], f[3], f[4], f[5]);
    if (f.size() >= 42 && f[12] == 8'h08 && f[13] == 8'h00 && f[23] == 17)
      return $sformatf("udp dmac=%02x%02x%02x%02x%02x%02x dip=%02x%02x%02x%02x sport=%0d dport=%0d ulen=%0d fcs=%0d",
                       f[0], f[1], f[2], f[3], f[4], f[5], f[30], f[31], f[32], f[33], {f[34], f[35]}, {f[36], f[37]},
                       {f[38], f[39]}, fcs_ok(f));
    return $sformatf("other len=%0d type=%02x%02x", f.size(), f[12], f[13]);
  endfunction
  // one legacy RF payload frame on s00_axis (tuser 01 -> UDP port 10001), byte k = seed + k
  task automatic rf_frame(input int n, input byte unsigned seed, input realtime tmax, output bit sent);
    int i; realtime t0; t0 = $realtime; sent = 0;
    @(posedge udp_clk);
    for (i = 0; i < n; i += 8) begin
      // beat presented right after a rising edge; TREADY sampled mid-cycle (stable); transfer at the next edge
      for (int l = 0; l < 8; l++) sid1_udp_aggregate_0_m_axis_tdata[8*l+:8] <= seed + i + l;
      sid1_udp_aggregate_0_m_axis_tkeep <= (n - i >= 8) ? 8'hff : (8'hff >> (8 - (n - i)));
      sid1_udp_aggregate_0_m_axis_tlast <= (i + 8 >= n);
      sid1_udp_aggregate_0_m_axis_tuser <= 2'b01;
      sid1_udp_aggregate_0_m_axis_tvalid <= 1;
      do begin
        @(negedge udp_clk);
        if (!sid1_udp_aggregate_0_m_axis_tready && $realtime - t0 >= tmax) begin   // never accepted: withdraw
          @(posedge udp_clk); sid1_udp_aggregate_0_m_axis_tvalid <= 0; sid1_udp_aggregate_0_m_axis_tlast <= 0; return;
        end
      end while (!sid1_udp_aggregate_0_m_axis_tready);
      @(posedge udp_clk);
    end
    sid1_udp_aggregate_0_m_axis_tvalid <= 0; sid1_udp_aggregate_0_m_axis_tlast <= 0;
    sent = 1;
  endtask
  function automatic bit rf_payload_ok(input byte unsigned f[$], input int n, input byte unsigned seed);
    if (f.size() < 42 + n + 4) return 0;
    for (int k = 0; k < n; k++) if (f[42 + k] != byte'(seed + k)) return 0;
    return 1;
  endfunction
  // drain every TX frame for tmax; count UDP/10001 frames to PEER_IP with the expected payload
  task automatic rf_collect(input string tag, input realtime tmax, input int n, input byte unsigned seed,
                            output int to_peer, output int total, output int arp255);
    realtime t0; string s; t0 = $realtime; to_peer = 0; total = 0; arp255 = 0; s = "";
    while ($realtime - t0 < tmax) begin
      while (other_tx.size() || txq.size()) begin
        byte unsigned g[$];
        if (other_tx.size()) g = other_tx.pop_front(); else begin byte unsigned raw[$]; raw = txq.pop_front(); g = raw[7:$]; end
        total++; s = {s, (s == "") ? "" : " | ", classify(g)};
        if (g.size() >= 42 && g[12] == 8'h08 && g[13] == 8'h06 && g[21] == 1 && {g[38], g[39], g[40], g[41]} == 32'hC0A805FF) arp255++;
        if (is_udp(g, 10001) && {g[30], g[31], g[32], g[33]} == PEER_IP && {g[0], g[1], g[2], g[3], g[4], g[5]} == 48'h90e2baed09e8
            && {g[36], g[37]} == 16'd10001 && {g[38], g[39]} == n + 8 && fcs_ok(g) && rf_payload_ok(g, n, seed)) to_peer++;
      end
      @(posedge udp_clk);
    end
    note({tag, "_tx"}, $sformatf("frames=%0d to_peer_10001=%0d arp255=%0d %s", total, to_peer, arp255, s));
  endtask

  // ---------------- main ----------------
  initial begin
    byte unsigned rr[$], payload[$];
    reg [31:0] v; reg [1:0] r; realtime w;
    if (!$value$plusargs("MODE=%s", MODE)) MODE = "b4";
    if (!$value$plusargs("OUT=%s", OUT)) OUT = "results.tsv";
    fd = $fopen(OUT, "a");
    eth_dma_internal_axis_data_fifo_0_s_axis_tready = 1;
    helix_ethernet_axis_0_m_rf_payload_tready = 1;
    axis_interconnect_0_xbar_s_axis_tready = 3'b111;
    load_hex("frame_readreg.hex", rr);
    payload = rr[42:63];   // 22-byte ASCII payload ("readReg 0xB0030000  \n\0")
    // power-up: PHY first, then the FSBL release-only (F1) PL reset
    reset_block_rst_ddr4_0_333M1_peripheral_reset = 1;
    #1us phy_rst = 0;
    #1us zynq_ultra_ps_e_0_pl_resetn0 = 1;
    #200ns reset_block_rst_ps8_0_96M_peripheral_aresetn = 1;
    reset_block_rst_ddr4_0_333M1_peripheral_reset = 0;
    // LMK set up at t_lmk; the fence then releases run_udp_resetn (tap 1.68 ms after the RF reset)
    #(t_lmk - $realtime);
    udp10g_init();
    fork
      begin #1700us helix_pfs1_0_run_udp_resetn = 1; end
    join_none
    if (MODE == "early") begin
      // (ii) access below target_resetn before release, and HPM1 before startup_armed
      fork
        begin #500us; n1r_timed(); end
        begin #(1700us + 1000us); hpm1_rd_timed(); end
      join
      // AXM page (0) with a target that never answers: HPM1 bridge timeout fault (contract C7)
      hpm1_rd(40'h0000, v, r, w);
      check("early_axm_no_answer_resp_error", r != 0, $sformatf("resp=%0d waited=%0t", r, w));
      #2us check("early_axm_timeout_fault", first_ps_causes != 0,
                 $sformatf("combined_ps_causes=%08h at %0t", first_ps_causes, t_ps_causes));
    end else begin
      #(t_lmk + 20ms - $realtime);   // B4 (a)
      check("target_released_before_b4_access", t_target_up != 0 && t_target_up < $realtime,
            $sformatf("target_resetn up at %0t", t_target_up));
      if (MODE == "b4") begin
        b4_bringup();
        arp_check("b4_arp_reply");
        xgmii_send(rr); expect_s2mm("b4_readreg_reaches_s2mm", payload, 100us);
        lwe_reply("b4_reply1", 1, 32'h31534650);
        xgmii_send(rr); expect_s2mm("b4_readreg2_reaches_s2mm", payload, 100us);
        lwe_reply("b4_reply2", 2, 32'hC0A80580);
      end else if (MODE == "rx8" || MODE == "rx8stall") begin
        // (i) legacy RF lane (RX8 data) before and after the NET1 bind.
        // rx8: realistic order (RF only after an accepted command). rx8stall: an RF frame before any
        // accepted command (destination IP still 0) to document the legacy ARP behaviour.
        bit s; int tp, tot, a255;
        arp_check("rx8_arp_reply");                                   // host MAC enters the ARP cache
        if (MODE == "rx8stall") begin
          rf_frame(1024, 8'h10, 50us, s);
          note("rx8stall_nocmd_s00", $sformatf("accepted=%0d", s));
          rf_collect("rx8stall_nocmd", 200us, 1024, 8'h10, tp, tot, a255);
          check("rx8stall_nocmd_arp_for_gateway_255", tp == 0 && a255 == 1, $sformatf("to_peer=%0d frames=%0d arp255=%0d", tp, tot, a255));
        end
        xgmii_send(rr); #20us;                                         // legacy command before bind: dropped
        check("rx8_prebind_cmd_dropped", s2mm.size() == 0, $sformatf("s2mm frames=%0d", s2mm.size()));
        b4_bringup();
        xgmii_send(rr); expect_s2mm("rx8_readreg_reaches_s2mm", payload, 100us);
        rf_frame(1024, 8'h30, 50us, s);
        note("rx8_bound_s00", $sformatf("accepted=%0d", s));
        rf_collect("rx8_bound", 300us, 1024, 8'h30, tp, tot, a255);
        if (MODE == "rx8")
          check("rx8_bound_rf_to_peer", s && tp == 1, $sformatf("to_peer=%0d frames=%0d", tp, tot));
        else
          check("rx8stall_bound_rf_still_blocked", tp == 0, $sformatf("to_peer=%0d frames=%0d (ARP retry 1.6 s x3 + 24 s)", tp, tot));
        fork   // PS reply registered in LWE while RF frames compete for the MAC
          begin bit s2; int k; k = 0; repeat (MODE == "rx8" ? 4 : 1) begin rf_frame(4096, 8'h40, 200us, s2); k += s2; end
            note("rx8_burst_s00", $sformatf("accepted=%0d", k)); end
          begin #3us lwe_reply("rx8_reply_under_rf", 1, 32'h31534650); end
        join
        rf_collect("rx8_burst", 300us, 4096, 8'h40, tp, tot, a255);
        if (MODE == "rx8")
          check("rx8_burst_rf_to_peer", tp == 4, $sformatf("to_peer=%0d frames=%0d", tp, tot));
      end else begin   // nobind: tonight's B3 state
        arp_check("nobind_arp_reply");
        xgmii_send(rr); #100us;
        check("nobind_readreg_dropped", s2mm.size() == 0, $sformatf("s2mm frames=%0d", s2mm.size()));
        n1r(12'h008, v); check("nobind_profile_not_ready", v == 0, $sformatf("net1 st=%08h", v));
        check("nobind_no_udp_causes", first_udp_causes == 0, $sformatf("%08h", first_udp_causes));
        // contract C10: an MM2S reply before NET1 is bound latches foreign_dma
        begin bit a; mm2s_reply_t(32'h00000010, 10us, a);
          #5us;
          check("nobind_mm2s_latches_foreign_dma", (first_udp_causes & 32'h01000000) != 0 && !a,
                $sformatf("accepted=%0d udp_causes=%08h at %0t", a, first_udp_causes, t_udp_causes));
        end
      end
    end
    if (MODE != "nobind")
      check("final_no_udp_causes", first_udp_causes == 0, $sformatf("%08h at %0t", first_udp_causes, t_udp_causes));
    if (MODE == "b4" || MODE == "rx8" || MODE == "rx8stall")
      check("final_no_ps_causes", first_ps_causes == 0, $sformatf("%08h at %0t", first_ps_causes, t_ps_causes));
    check("final_no_pbm_fatal", !pbm_fatal_seen, "");
    if (errors == 0) note("DONE", "PASS"); else note("DONE", $sformatf("FAIL errors=%0d", errors));
    $fclose(fd);
    $finish;
  end

  task automatic n1r_timed();
    reg [31:0] v; reg [1:0] r; realtime w, t0; t0 = $realtime;
    net1_rd(12'h000, v, r, w);
    check("early_net1_read_stalls_until_target_release",
          v == 32'h3154454E && r == 0 && $realtime >= t_target_up && t_target_up > t0,
          $sformatf("issued %0t completed %0t waited %0t target_up %0t", t0, $realtime, w, t_target_up));
  endtask
  task automatic hpm1_rd_timed();
    reg [31:0] v; reg [1:0] r; realtime w, t0; t0 = $realtime;
    hpm1_rd(LWE + 12'h000, v, r, w);
    check("early_hpm1_read_stalls_until_startup_armed_no_fault",
          v == 32'h3145574C && r == 0 && first_ps_causes == 0,
          $sformatf("issued %0t waited %0t (run_udp+%0t) ps_causes=%08h", t0, w, $realtime - t_target_up, first_ps_causes));
  endtask
endmodule
