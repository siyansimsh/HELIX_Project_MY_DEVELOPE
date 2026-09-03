library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.env.all;

entity ldpc_3cb_handshake_tb is
end entity;

architecture test of ldpc_3cb_handshake_tb is
  constant CLK_PERIOD : time := 10 ns;

  signal clk              : std_logic := '0';
  signal core_clk         : std_logic := '0';
  signal rstn             : std_logic := '0';
  signal trigger_in       : std_logic := '0';
  signal data_out_hd      : std_logic_vector(63 downto 0);
  signal valid_out_hd     : std_logic;
  signal last_out_hd      : std_logic;
  signal status_data      : std_logic_vector(39 downto 0);
  signal status_valid     : std_logic;

  signal source_beats     : integer := 0;
  signal sink_cb0_beats   : integer := 0;
  signal sink_cb1_beats   : integer := 0;
  signal sink_cb2_beats   : integer := 0;
  signal status_count     : integer := 0;
begin
  clk <= not clk after CLK_PERIOD / 2;
  core_clk <= not core_clk after 750 ps;

  dut : entity work.LDPCdecoder_top_v2
    port map (
      clk => clk,
      rstn => rstn,
      core_clk => core_clk,
      dataInRe1 => (others => '0'),
      dataInRe2 => (others => '0'),
      dataInIm1 => (others => '0'),
      dataInIm2 => (others => '0'),
      validIn => "00",
      triggerIn => trigger_in,
      lastIn => '0',
      triggerOut => open,
      Kdm1 => std_logic_vector(to_unsigned(404, 11)),
      Em1_C0 => std_logic_vector(to_unsigned(455, 11)),
      Em1_C1 => std_logic_vector(to_unsigned(455, 11)),
      Em1_C2 => std_logic_vector(to_unsigned(455, 11)),
      Em1_C3 => (others => '0'),
      Em1_C4 => (others => '0'),
      Em1_C5 => (others => '0'),
      RuleFirst1 => std_logic_vector(to_unsigned(3439, 24)),
      RuleLast1 => std_logic_vector(to_unsigned(399, 24)),
      RuleFirst2 => std_logic_vector(to_unsigned(3439, 24)),
      RuleLast2 => std_logic_vector(to_unsigned(2584, 24)),
      JumpFirst1 => std_logic_vector(to_unsigned(4, 6)),
      JumpFirst2 => (others => '0'),
      Zc => std_logic_vector(to_unsigned(42, 7)),
      LastPunctured => std_logic_vector(to_unsigned(15, 4)),
      Fm1 => std_logic_vector(to_unsigned(33, 11)),
      LastFillers => std_logic_vector(to_unsigned(15, 4)),
      FZ_C0 => std_logic_vector(to_unsigned(506, 11)),
      FZ_C1 => std_logic_vector(to_unsigned(506, 11)),
      FZ_C2 => std_logic_vector(to_unsigned(506, 11)),
      FZ_C3 => (others => '0'),
      FZ_C4 => (others => '0'),
      FZ_C5 => (others => '0'),
      LastZeros => std_logic_vector(to_unsigned(3549, 24)),
      Cm1 => std_logic_vector(to_unsigned(2, 3)),
      LDPC_Ctrl => x"2E0029582D",
      F_R => '1',
      dataOutRateAdap => open,
      validOutRateAdap => open,
      dataOutHD => data_out_hd,
      validOutHD => valid_out_hd,
      lastOutHD => last_out_hd,
      -- The core-level test keeps the common downstream ready asserted.
      -- Asymmetric backpressure is exercised by the wrapper-level test.
      readyOutHD => '1',
      dataOutStatus => status_data,
      validOutStatus => status_valid,
      observability_status0 => open, observability_status1 => open,
      observability_status2 => open, observability_status3 => open,
      observability_status4 => open, observability_status5 => open,
      observability_status6 => open, observability_status7 => open,
      observability_status8 => open, observability_status9 => open
    );

  stimulus : process
  begin
    wait for 12 * CLK_PERIOD;
    rstn <= '1';
    wait for 5 * CLK_PERIOD;
    trigger_in <= '1';
    report "trigger asserted" severity note;
    wait for CLK_PERIOD;
    trigger_in <= '0';

    loop
      wait until rising_edge(clk);
      exit when last_out_hd = '1';
    end loop;
    wait for 5 * CLK_PERIOD;

    assert status_count = 3
      report "wrapper did not expose exactly three block status events"
      severity failure;
    assert sink_cb0_beats = 121 and sink_cb1_beats = 121 and
           sink_cb2_beats = 121
      report "one or more code blocks lost decoded output beats"
      severity failure;
    report "PASS: exact three-code-block input/status chain and 3 x 121 " &
           "decoded beats survived continuous output-ready flow; " &
           "valid cycles=" & integer'image(source_beats)
      severity note;
    stop;
    wait;
  end process;

  monitor : process(clk)
    variable frame_id : integer;
  begin
    if rising_edge(clk) then
      if rstn = '0' then
        source_beats <= 0;
        sink_cb0_beats <= 0;
        sink_cb1_beats <= 0;
        sink_cb2_beats <= 0;
        status_count <= 0;
      else
        if status_valid = '1' then
          report "wrapper status observed: " & integer'image(status_count + 1)
            severity note;
          status_count <= status_count + 1;
        end if;

        if valid_out_hd = '1' then
          source_beats <= source_beats + 1;
          frame_id := to_integer(unsigned(data_out_hd(63 downto 56)));
          if last_out_hd = '1' then
            report "wrapper final TLAST observed with frame id " &
                   integer'image(frame_id)
              severity note;
          end if;
          case frame_id is
            when 1 => sink_cb0_beats <= sink_cb0_beats + 1;
            when 2 => sink_cb1_beats <= sink_cb1_beats + 1;
            when 3 => sink_cb2_beats <= sink_cb2_beats + 1;
            when others =>
              assert false report "unexpected output code-block id"
                severity failure;
          end case;
        end if;
      end if;
    end if;
  end process;

  timeout : process
  begin
    wait for 500 us;
    assert false report "three-code-block handshake simulation timed out: " &
      "source=" & integer'image(source_beats) &
      " sink0=" & integer'image(sink_cb0_beats) &
      " sink1=" & integer'image(sink_cb1_beats) &
      " sink2=" & integer'image(sink_cb2_beats) &
      " status=" & integer'image(status_count)
      severity failure;
    stop;
    wait;
  end process;
end architecture;
