library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.env.all;

entity ldpc_wrapper_counter_tb is
end entity;

architecture test of ldpc_wrapper_counter_tb is
  constant AXIS_PERIOD : time := 10 ns;
  constant AXI_PERIOD  : time := 14 ns;

  type register_words_t is array (0 to 10) of std_logic_vector(31 downto 0);
  constant REGISTER_WORDS : register_words_t := (
    x"71CE3994", x"0000038E", x"01ADE000", x"E00031E0",
    x"430001AD", x"54008001", x"8FD7821F", x"0003F47E",
    x"BBA00000", x"582D4001", x"012E0029"
  );

  signal axis_clk : std_logic := '0';
  signal axi_clk  : std_logic := '0';
  signal core_clk : std_logic := '0';
  signal axis_rstn : std_logic := '0';
  signal axi_rstn  : std_logic := '0';
  signal trigger_in : std_logic := '0';

  signal awaddr  : std_logic_vector(6 downto 0) := (others => '0');
  signal awvalid : std_logic := '0';
  signal awready : std_logic;
  signal wdata   : std_logic_vector(31 downto 0) := (others => '0');
  signal wvalid  : std_logic := '0';
  signal wready  : std_logic;
  signal bvalid  : std_logic;
  signal bready  : std_logic := '0';
  signal araddr  : std_logic_vector(6 downto 0) := (others => '0');
  signal arvalid : std_logic := '0';
  signal arready : std_logic;
  signal rdata   : std_logic_vector(31 downto 0);
  signal rvalid  : std_logic;
  signal rready  : std_logic := '0';

  signal m00_tvalid : std_logic;
  signal m00_tdata  : std_logic_vector(31 downto 0);
  signal m00_tlast  : std_logic;
  signal m00_tready : std_logic := '1';
  signal m01_tvalid : std_logic;
  signal m01_tdata  : std_logic_vector(31 downto 0);
  signal m01_tlast  : std_logic;
  signal m01_tready : std_logic := '1';

  signal m00_transfers : integer := 0;
  signal m01_transfers : integer := 0;
  signal m00_tlasts : integer := 0;
  signal m01_tlasts : integer := 0;
  signal stall_cycles : integer range 0 to 5 := 0;
  signal stall_phase : integer range 0 to 2 := 0;
  signal stall_events : integer range 0 to 2 := 0;
  signal stall_done : std_logic := '0';
begin
  axis_clk <= not axis_clk after AXIS_PERIOD / 2;
  axi_clk <= not axi_clk after AXI_PERIOD / 2;
  core_clk <= not core_clk after 750 ps;

  dut : entity work.LDPCdecoder_top_v2_wrp
    port map (
      coreClk => core_clk,
      triggerIn => trigger_in,
      triggerOut => open,
      s00_axi_aclk => axi_clk,
      s00_axi_aresetn => axi_rstn,
      s00_axi_awaddr => awaddr,
      s00_axi_awprot => (others => '0'),
      s00_axi_awvalid => awvalid,
      s00_axi_awready => awready,
      s00_axi_wdata => wdata,
      s00_axi_wstrb => (others => '1'),
      s00_axi_wvalid => wvalid,
      s00_axi_wready => wready,
      s00_axi_bresp => open,
      s00_axi_bvalid => bvalid,
      s00_axi_bready => bready,
      s00_axi_araddr => araddr,
      s00_axi_arprot => (others => '0'),
      s00_axi_arvalid => arvalid,
      s00_axi_arready => arready,
      s00_axi_rdata => rdata,
      s00_axi_rresp => open,
      s00_axi_rvalid => rvalid,
      s00_axi_rready => rready,
      s00_axis_aclk => axis_clk,
      s00_axis_aresetn => axis_rstn,
      s00_axis_tready => open,
      s00_axis_tdata => (others => '0'),
      s00_axis_tkeep => (others => '1'),
      s00_axis_tlast => '0',
      s00_axis_tvalid => '0',
      s01_axis_aclk => axis_clk,
      s01_axis_aresetn => axis_rstn,
      s01_axis_tready => open,
      s01_axis_tdata => (others => '0'),
      s01_axis_tkeep => (others => '1'),
      s01_axis_tlast => '0',
      s01_axis_tvalid => '0',
      m00_axis_aclk => axis_clk,
      m00_axis_aresetn => axis_rstn,
      m00_axis_tvalid => m00_tvalid,
      m00_axis_tdata => m00_tdata,
      m00_axis_tkeep => open,
      m00_axis_tlast => m00_tlast,
      m00_axis_tready => m00_tready,
      m01_axis_aclk => axis_clk,
      m01_axis_aresetn => axis_rstn,
      m01_axis_tvalid => m01_tvalid,
      m01_axis_tdata => m01_tdata,
      m01_axis_tkeep => open,
      m01_axis_tlast => m01_tlast,
      m01_axis_tready => m01_tready
    );

  stimulus : process
    procedure axi_write(constant address : natural;
                        constant value : std_logic_vector(31 downto 0)) is
    begin
      awaddr <= std_logic_vector(to_unsigned(address, awaddr'length));
      wdata <= value;
      awvalid <= '1';
      wvalid <= '1';
      loop
        wait until rising_edge(axi_clk);
        wait for 1 ns;
        exit when awready = '1' and wready = '1';
      end loop;
      -- This legacy AXI-Lite slave qualifies its register write with the
      -- registered READY values on the following edge.
      wait until rising_edge(axi_clk);
      wait for 1 ns;
      awvalid <= '0';
      wvalid <= '0';
      loop
        wait until rising_edge(axi_clk);
        wait for 1 ns;
        exit when bvalid = '1';
      end loop;
      bready <= '1';
      wait until rising_edge(axi_clk);
      bready <= '0';
    end procedure;

    procedure axi_read(constant address : natural;
                       variable value : out std_logic_vector(31 downto 0)) is
    begin
      araddr <= std_logic_vector(to_unsigned(address, araddr'length));
      arvalid <= '1';
      loop
        wait until rising_edge(axi_clk);
        wait for 1 ns;
        exit when arready = '1';
      end loop;
      -- Keep ARVALID through the edge on which the registered ARREADY is
      -- consumed by the legacy slave's read-data process.
      wait until rising_edge(axi_clk);
      wait for 1 ns;
      arvalid <= '0';
      loop
        wait until rising_edge(axi_clk);
        wait for 1 ns;
        exit when rvalid = '1';
      end loop;
      value := rdata;
      rready <= '1';
      wait until rising_edge(axi_clk);
      rready <= '0';
    end procedure;

  begin
    wait for 12 * AXIS_PERIOD;
    axis_rstn <= '1';
    axi_rstn <= '1';

    for index in REGISTER_WORDS'range loop
      axi_write(index * 4, REGISTER_WORDS(index));
    end loop;
    wait for 8 * AXIS_PERIOD;

    trigger_in <= '1';
    wait for AXIS_PERIOD;
    trigger_in <= '0';

    loop
      wait until rising_edge(axis_clk);
      exit when m00_tlasts = 1 and m01_tlasts = 1;
    end loop;

    assert m00_transfers = 363 and m01_transfers = 363
      report "the two 32-bit RX6 branches did not each receive 363 beats: " &
             "m00=" & integer'image(m00_transfers) &
             " m01=" & integer'image(m01_transfers) &
             " tlast00=" & integer'image(m00_tlasts) &
             " tlast01=" & integer'image(m01_tlasts)
      severity failure;
    assert m00_tlasts = 1 and m01_tlasts = 1
      report "the two RX6 branches did not each receive exactly one TLAST"
      severity failure;
    assert stall_events = 2 and stall_done = '1'
      report "the two controlled five-cycle asymmetric stalls did not execute"
      severity failure;

    report "PASS: atomic 64-to-2x32 fork preserved both branches under " &
           "two controlled five-cycle asymmetric stalls (including final-beat " &
           "region); m00=m01=363, TLAST=1/1"
      severity note;
    stop;
    wait;
  end process;

  monitor : process(axis_clk)
    variable expected_m00 : integer := 0;
    variable expected_m01 : integer := 0;
  begin
    if rising_edge(axis_clk) then
      if axis_rstn = '0' then
        m00_transfers <= 0;
        m01_transfers <= 0;
        m00_tlasts <= 0;
        m01_tlasts <= 0;
        expected_m00 := 0;
        expected_m01 := 0;
      else
        if m00_tready /= m01_tready then
          assert m00_tvalid = '0' and m01_tvalid = '0'
            report "atomic fork exposed VALID while one downstream branch was stalled"
            severity failure;
        end if;
        if m00_tvalid = '1' and m00_tready = '1' then
          assert to_integer(unsigned(m00_tdata(15 downto 0))) =
                 (((expected_m00 / 121) + 1) * 256 + (expected_m00 mod 121))
            report "lower RX6 branch duplicated, skipped, or reordered a beat"
            severity failure;
          expected_m00 := expected_m00 + 1;
          m00_transfers <= m00_transfers + 1;
          if m00_tlast = '1' then
            m00_tlasts <= m00_tlasts + 1;
          end if;
        end if;
        if m01_tvalid = '1' and m01_tready = '1' then
          assert to_integer(unsigned(m01_tdata(31 downto 16))) =
                 (((expected_m01 / 121) + 1) * 256 + (expected_m01 mod 121))
            report "upper RX6 branch duplicated, skipped, or reordered a beat: " &
                   "expected=" & integer'image(((expected_m01 / 121) + 1) * 256 +
                                                  (expected_m01 mod 121)) &
                   " actual=" & integer'image(to_integer(unsigned(m01_tdata(31 downto 16)))) &
                   " index=" & integer'image(expected_m01)
            severity failure;
          expected_m01 := expected_m01 + 1;
          m01_transfers <= m01_transfers + 1;
          if m01_tlast = '1' then
            m01_tlasts <= m01_tlasts + 1;
          end if;
        end if;
      end if;
    end if;
  end process;

  staller : process(axis_clk)
  begin
    if rising_edge(axis_clk) then
      if axis_rstn = '0' then
        m00_tready <= '1';
        stall_cycles <= 0;
        stall_phase <= 0;
        stall_events <= 0;
        stall_done <= '0';
      elsif stall_phase = 0 and stall_cycles = 0 and
            m00_transfers = 250 then
        m00_tready <= '0';
        stall_cycles <= 5;
        stall_phase <= 1;
        stall_events <= stall_events + 1;
        report "controlled m00 asymmetric stall #1 started after beat 250"
          severity note;
      elsif stall_phase = 1 and stall_cycles = 0 and
            m00_transfers = 360 then
        m00_tready <= '0';
        stall_cycles <= 5;
        stall_phase <= 2;
        stall_events <= stall_events + 1;
        report "controlled m00 asymmetric stall #2 started in final-beat region"
          severity note;
      elsif stall_cycles > 0 then
        stall_cycles <= stall_cycles - 1;
        if stall_cycles = 1 then
          m00_tready <= '1';
          if stall_phase = 2 then
            stall_done <= '1';
          end if;
        end if;
      end if;
    end if;
  end process;

  timeout : process
  begin
    wait for 500 us;
    assert false report "LDPC wrapper/counter simulation timed out" severity failure;
    stop;
    wait;
  end process;
end architecture;
