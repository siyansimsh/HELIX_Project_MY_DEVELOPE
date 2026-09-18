-- Sweep harness for the end-of-demapper boundary in LDPCdecoder_top_v2.
-- NORMAL_INPUT_CYCLES=0 keeps non-zero demapper samples active throughout.
-- A non-zero setting pulses lastIn after that number of normal sample cycles;
-- the DUT then supplies its own b3_extraRe zero samples.

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.textio.all;
use std.env.all;

entity ldpc_3cb_lastin_timing_tb is
  generic (
    NORMAL_INPUT_CYCLES : natural := 0
  );
end entity;

architecture test of ldpc_3cb_lastin_timing_tb is
  constant CLK_PERIOD : time := 10 ns;
  signal clk : std_logic := '0';
  signal core_clk : std_logic := '0';
  signal rstn : std_logic := '0';
  signal trigger_in : std_logic := '0';
  signal valid_in : std_logic_vector(1 downto 0) := "00";
  signal last_in : std_logic := '0';
  signal valid_out_hd : std_logic;
  signal last_out_hd : std_logic;
  signal status_valid : std_logic;
  signal status_count : natural range 0 to 3 := 0;
  -- These are the existing DUT "TEMP OUTPUTS" driven only when the same
  -- b5_ready gate accepts a rate-adapter word for the SD-FEC input.
  signal rate_data : std_logic_vector(127 downto 0);
  signal rate_bytes : std_logic_vector(7 downto 0);
  -- A file receipt makes the batch test independently observable when a
  -- simulator launcher suppresses VHDL report messages.  It is testbench-only.
  file result_receipt : text open write_mode is "lastin_audit_result.txt";
begin
  clk <= not clk after CLK_PERIOD / 2;
  core_clk <= not core_clk after 750 ps;

  dut : entity work.LDPCdecoder_top_v2
    port map (
      clk => clk, rstn => rstn, core_clk => core_clk,
      dataInRe1 => x"1000", dataInRe2 => x"1000",
      dataInIm1 => x"2000", dataInIm2 => x"2000",
      validIn => valid_in, triggerIn => trigger_in, lastIn => last_in,
      triggerOut => open,
      Kdm1 => std_logic_vector(to_unsigned(404, 11)),
      Em1_C0 => std_logic_vector(to_unsigned(455, 11)),
      Em1_C1 => std_logic_vector(to_unsigned(455, 11)),
      Em1_C2 => std_logic_vector(to_unsigned(455, 11)),
      Em1_C3 => (others => '0'), Em1_C4 => (others => '0'),
      Em1_C5 => (others => '0'),
      RuleFirst1 => std_logic_vector(to_unsigned(3439, 24)),
      RuleLast1 => std_logic_vector(to_unsigned(399, 24)),
      RuleFirst2 => std_logic_vector(to_unsigned(3439, 24)),
      RuleLast2 => std_logic_vector(to_unsigned(2584, 24)),
      JumpFirst1 => std_logic_vector(to_unsigned(4, 6)),
      JumpFirst2 => (others => '0'), Zc => std_logic_vector(to_unsigned(42, 7)),
      LastPunctured => std_logic_vector(to_unsigned(15, 4)),
      Fm1 => std_logic_vector(to_unsigned(33, 11)),
      LastFillers => std_logic_vector(to_unsigned(15, 4)),
      FZ_C0 => std_logic_vector(to_unsigned(506, 11)),
      FZ_C1 => std_logic_vector(to_unsigned(506, 11)),
      FZ_C2 => std_logic_vector(to_unsigned(506, 11)),
      FZ_C3 => (others => '0'), FZ_C4 => (others => '0'),
      FZ_C5 => (others => '0'),
      LastZeros => std_logic_vector(to_unsigned(3549, 24)),
      Cm1 => std_logic_vector(to_unsigned(2, 3)), LDPC_Ctrl => x"2E0029582D",
      F_R => '1', dataOutRateAdap => rate_data,
      validOutRateAdap => rate_bytes,
      dataOutHD => open, validOutHD => valid_out_hd, lastOutHD => last_out_hd,
      readyOutHD => '1', dataOutStatus => open, validOutStatus => status_valid
      , observability_status0 => open, observability_status1 => open,
      observability_status2 => open, observability_status3 => open,
      observability_status4 => open, observability_status5 => open,
      observability_status6 => open, observability_status7 => open,
      observability_status8 => open, observability_status9 => open
    );

  stimulus : process
  begin
    wait for 12 * CLK_PERIOD;
    rstn <= '1';
    wait until rising_edge(clk);
    trigger_in <= '1';
    valid_in <= "11";
    wait until rising_edge(clk);
    trigger_in <= '0';
    if NORMAL_INPUT_CYCLES = 0 then
      wait;
    else
      for index in 1 to NORMAL_INPUT_CYCLES loop
        wait until rising_edge(clk);
      end loop;
      last_in <= '1';
      wait until rising_edge(clk);
      last_in <= '0';
      valid_in <= "00";
      wait;
    end if;
  end process;

  monitor : process(clk)
  begin
    if rising_edge(clk) then
      if rstn = '0' then
        status_count <= 0;
      elsif status_valid = '1' then
        status_count <= status_count + 1;
      end if;
    end if;
  end process;

  -- Record what crossed the existing rate-adapter-to-SD-FEC handoff.  The
  -- 8-bit sideband is an accepted byte count, not a bit mask.  A whole-zero
  -- 128-bit word is an unambiguous injected/tail-zero word; this deliberately
  -- avoids guessing byte alignment for partial valid words.
  rate_handoff_monitor : process(clk)
    constant CB_INPUT_BYTES : natural := 23936;
    variable cb_index : natural := 0;
    variable bytes_in_cb : natural := 0;
    variable zero_bytes_in_cb : natural := 0;
    variable nonzero_bytes_in_cb : natural := 0;
    variable accepted_bytes : natural;
    variable receipt_line : line;
  begin
    if rising_edge(clk) then
      if rstn = '0' then
        cb_index := 0;
        bytes_in_cb := 0;
        zero_bytes_in_cb := 0;
        nonzero_bytes_in_cb := 0;
      elsif rate_bytes /= x"00" then
        accepted_bytes := to_integer(unsigned(rate_bytes));
        assert accepted_bytes <= 16
          report "rate-adapter sideband is not a legal byte count"
          severity failure;
        bytes_in_cb := bytes_in_cb + accepted_bytes;
        if rate_data = (rate_data'range => '0') then
          zero_bytes_in_cb := zero_bytes_in_cb + accepted_bytes;
        else
          nonzero_bytes_in_cb := nonzero_bytes_in_cb + accepted_bytes;
        end if;
        assert bytes_in_cb <= CB_INPUT_BYTES
          report "rate-adapter payload crossed a code-block boundary without TLAST"
          severity failure;
        if bytes_in_cb = CB_INPUT_BYTES then
          report "LASTIN_RATE CB=" & integer'image(cb_index) &
                 " bytes=" & integer'image(bytes_in_cb) &
                 " zero_word_bytes=" & integer'image(zero_bytes_in_cb) &
                 " nonzero_word_bytes=" & integer'image(nonzero_bytes_in_cb)
            severity note;
          write(receipt_line, string'("LASTIN_RATE CB="));
          write(receipt_line, cb_index);
          write(receipt_line, string'(" bytes="));
          write(receipt_line, bytes_in_cb);
          write(receipt_line, string'(" zero_word_bytes="));
          write(receipt_line, zero_bytes_in_cb);
          write(receipt_line, string'(" nonzero_word_bytes="));
          write(receipt_line, nonzero_bytes_in_cb);
          writeline(result_receipt, receipt_line);
          cb_index := cb_index + 1;
          bytes_in_cb := 0;
          zero_bytes_in_cb := 0;
          nonzero_bytes_in_cb := 0;
        end if;
      end if;
    end if;
  end process;

  completion : process
    variable receipt_line : line;
  begin
    wait until status_count = 3;
    wait for 10 * CLK_PERIOD;
    assert last_out_hd = '0' or valid_out_hd = '1'
      report "final output marker was not carried with a valid output beat"
      severity failure;
    report "PASS: LASTIN_AUDIT completed three code blocks; normal_input_cycles=" &
           integer'image(NORMAL_INPUT_CYCLES)
      severity note;
    write(receipt_line,
          string'("PASS: LASTIN_AUDIT completed three code blocks; normal_input_cycles="));
    write(receipt_line, NORMAL_INPUT_CYCLES);
    writeline(result_receipt, receipt_line);
    stop;
    wait;
  end process;

  timeout : process
    variable receipt_line : line;
  begin
    wait for 600 us;
    write(receipt_line,
          string'("INCOMPLETE: LASTIN_AUDIT timed out before three status events; normal_input_cycles="));
    write(receipt_line, NORMAL_INPUT_CYCLES);
    writeline(result_receipt, receipt_line);
    assert false report "LASTIN_AUDIT timed out before three status events; normal_input_cycles=" &
      integer'image(NORMAL_INPUT_CYCLES) severity failure;
    stop;
    wait;
  end process;
end architecture;
