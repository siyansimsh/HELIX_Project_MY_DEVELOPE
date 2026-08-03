library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.textio.all;
use std.env.all;
use work.HBF_x8_pkg.all;

-- Host-only digital-loop discriminator for BW_MODE_LOW.
--
-- The stimulus is the 61.44 MS/s time-domain SSB waveform produced by
-- audit_bw_low_ssb_pss_chain.m.  This test exercises the actual production
-- rate-change blocks in the same order used by the bitstream:
--
--   TX FIR x8 (61.44 -> 491.52 MS/s)
--     -> RX FILTER_DS HBF x8 (491.52 -> 61.44 MS/s)
--     -> SSB HBF_DS8 (61.44 -> 7.68 MS/s)
--     -> production PSS detector.
--
-- It deliberately excludes RFDC/analog gain and never controls hardware.
entity bw_low_tx_rx_detector_loop_tb is
    generic (
        STIMULUS_PATH : string := "ssb_iq_s16.txt";
        MAX_STIMULUS_SAMPLES : positive := 26000
    );
end entity;

architecture test of bw_low_tx_rx_detector_loop_tb is
    constant CLOCK_PERIOD : time := 4 ns;

    signal clk : std_logic := '0';
    signal reset : std_logic := '1';

    signal tx_in_i : std_logic_vector(15 downto 0) := (others => '0');
    signal tx_in_q : std_logic_vector(15 downto 0) := (others => '0');
    signal tx_in_valid : std_logic := '0';
    signal tx_i_ready : std_logic;
    signal tx_q_ready : std_logic;
    signal tx_i_packed : std_logic_vector(47 downto 0);
    signal tx_q_packed : std_logic_vector(47 downto 0);
    signal tx_i_valid : std_logic;
    signal tx_q_valid : std_logic;

    signal rx_parallel_i : vector_of_std_logic_vector16(0 to 1);
    signal rx_parallel_q : vector_of_std_logic_vector16(0 to 1);
    signal rx_first_i : std_logic_vector(15 downto 0);
    signal rx_first_q : std_logic_vector(15 downto 0);
    signal rx_first_valid : std_logic;
    signal rx_first_ce : std_logic;

    signal detector_i : std_logic_vector(15 downto 0);
    signal detector_q : std_logic_vector(15 downto 0);
    signal detector_valid : std_logic;
    signal detector_ce : std_logic;
    signal filtered_i : std_logic_vector(15 downto 0);
    signal filtered_q : std_logic_vector(15 downto 0);
    signal filtered_valid : std_logic;
    signal threshold : std_logic_vector(24 downto 0);
    signal threshold_valid : std_logic;
    signal cell_id : std_logic_vector(1 downto 0);
    signal cell_id_valid : std_logic;

    signal stimulus_finished : std_logic := '0';
    signal stimulus_samples : natural := 0;
    signal tx_packed_cycles : natural := 0;
    signal rx_first_samples : natural := 0;
    signal detector_samples : natural := 0;
    signal threshold_samples : natural := 0;
    signal detected_events : natural := 0;
    signal nid2_zero_events : natural := 0;
    signal first_event_rx_samples : natural := 0;
    signal last_event_rx_samples : natural := 0;
    signal first_event_detector_samples : natural := 0;
    signal last_event_detector_samples : natural := 0;
    signal max_tx_abs : natural := 0;
    signal max_rx_first_abs : natural := 0;
    signal max_detector_abs : natural := 0;
    signal max_threshold : natural := 0;

    function magnitude(value : std_logic_vector(15 downto 0))
        return natural is
        variable signed_value : integer;
    begin
        signed_value := to_integer(signed(value));
        if signed_value < 0 then
            return natural(-signed_value);
        end if;
        return natural(signed_value);
    end function;
begin
    clk <= not clk after CLOCK_PERIOD / 2;

    tx_interpolator_i : entity work.FIR_UPSAMPLE_X8
        port map (
            aclk => clk,
            s_axis_data_tvalid => tx_in_valid,
            s_axis_data_tready => tx_i_ready,
            s_axis_data_tdata => tx_in_i,
            m_axis_data_tvalid => tx_i_valid,
            m_axis_data_tready => '1',
            m_axis_data_tdata => tx_i_packed
        );

    tx_interpolator_q : entity work.FIR_UPSAMPLE_X8
        port map (
            aclk => clk,
            s_axis_data_tvalid => tx_in_valid,
            s_axis_data_tready => tx_q_ready,
            s_axis_data_tdata => tx_in_q,
            m_axis_data_tvalid => tx_q_valid,
            m_axis_data_tready => '1',
            m_axis_data_tdata => tx_q_packed
        );

    -- Match TxUpsampleIFS_top.vhd bit cropping and lane order exactly.
    rx_parallel_i(0) <= tx_i_packed(15 downto 0);
    rx_parallel_i(1) <= tx_i_packed(39 downto 24);
    rx_parallel_q(0) <= tx_q_packed(15 downto 0);
    rx_parallel_q(1) <= tx_q_packed(39 downto 24);

    rx_first_decimator : entity work.HBF_x8
        port map (
            clk => clk,
            reset => reset,
            clk_enable => '1',
            hdl_in_re => rx_parallel_i,
            hdl_in_im => rx_parallel_q,
            valid_in => tx_i_valid and tx_q_valid,
            ce_out => rx_first_ce,
            Out1_re => rx_first_i,
            Out1_im => rx_first_q,
            Out2 => rx_first_valid
        );

    ssb_decimator : entity work.HBF_DS8
        port map (
            clk => clk,
            reset => reset,
            clk_enable => '1',
            dataIn_re => rx_first_i,
            dataIn_im => rx_first_q,
            validIn => rx_first_valid,
            ce_out => detector_ce,
            dataOut_re => detector_i,
            dataOut_im => detector_q,
            validOut => detector_valid
        );

    detector : entity work.PSS_DETECTION_TOP
        port map (
            clk => clk,
            reset => reset,
            clk_enable => '1',
            dataIn_re => detector_i,
            dataIn_im => detector_q,
            validIn => detector_valid,
            tempOut_re => filtered_i,
            tempOut_im => filtered_q,
            tempValidOut => filtered_valid,
            dataOut_TH => threshold,
            validOut_TH => threshold_valid,
            psscellidOut => cell_id,
            psscellidValidOut => cell_id_valid
        );

    reset_process : process
    begin
        reset <= '1';
        wait for 20 * CLOCK_PERIOD;
        wait until rising_edge(clk);
        reset <= '0';
        wait;
    end process;

    stimulus_process : process
        file stimulus_file : text open read_mode is STIMULUS_PATH;
        variable input_line : line;
        variable real_value : integer;
        variable imag_value : integer;
        variable sample_count : natural := 0;
    begin
        tx_in_valid <= '0';
        wait until reset = '0';
        wait until rising_edge(clk);
        while not endfile(stimulus_file) and
                sample_count < MAX_STIMULUS_SAMPLES loop
            readline(stimulus_file, input_line);
            read(input_line, real_value);
            read(input_line, imag_value);
            tx_in_i <= std_logic_vector(to_signed(real_value, 16));
            tx_in_q <= std_logic_vector(to_signed(imag_value, 16));
            tx_in_valid <= '1';
            loop
                wait until rising_edge(clk);
                exit when tx_i_ready = '1' and tx_q_ready = '1';
            end loop;
            tx_in_valid <= '0';
            -- Production low-BW input cadence is one 61.44 MS/s sample per
            -- four 245.76 MHz clocks.
            for idle_cycle in 1 to 3 loop
                wait until rising_edge(clk);
            end loop;
            sample_count := sample_count + 1;
            stimulus_samples <= sample_count;
        end loop;
        tx_in_i <= (others => '0');
        tx_in_q <= (others => '0');
        tx_in_valid <= '0';
        stimulus_finished <= '1';
        wait;
    end process;

    monitor_process : process(clk)
        variable current_max : natural;
    begin
        if rising_edge(clk) then
            if tx_i_valid = '1' and tx_q_valid = '1' then
                tx_packed_cycles <= tx_packed_cycles + 1;
                current_max := magnitude(tx_i_packed(15 downto 0));
                if magnitude(tx_i_packed(39 downto 24)) > current_max then
                    current_max := magnitude(tx_i_packed(39 downto 24));
                end if;
                if magnitude(tx_q_packed(15 downto 0)) > current_max then
                    current_max := magnitude(tx_q_packed(15 downto 0));
                end if;
                if magnitude(tx_q_packed(39 downto 24)) > current_max then
                    current_max := magnitude(tx_q_packed(39 downto 24));
                end if;
                if current_max > max_tx_abs then
                    max_tx_abs <= current_max;
                end if;
            end if;
            if rx_first_valid = '1' then
                rx_first_samples <= rx_first_samples + 1;
                current_max := magnitude(rx_first_i);
                if magnitude(rx_first_q) > current_max then
                    current_max := magnitude(rx_first_q);
                end if;
                if current_max > max_rx_first_abs then
                    max_rx_first_abs <= current_max;
                end if;
            end if;
            if detector_valid = '1' then
                detector_samples <= detector_samples + 1;
                current_max := magnitude(detector_i);
                if magnitude(detector_q) > current_max then
                    current_max := magnitude(detector_q);
                end if;
                if current_max > max_detector_abs then
                    max_detector_abs <= current_max;
                end if;
            end if;
            if threshold_valid = '1' then
                threshold_samples <= threshold_samples + 1;
                if to_integer(unsigned(threshold)) > max_threshold then
                    max_threshold <= to_integer(unsigned(threshold));
                end if;
            end if;
            if cell_id_valid = '1' then
                if detected_events = 0 then
                    first_event_rx_samples <= rx_first_samples;
                    first_event_detector_samples <= detector_samples;
                end if;
                last_event_rx_samples <= rx_first_samples;
                last_event_detector_samples <= detector_samples;
                detected_events <= detected_events + 1;
                if cell_id = "00" then
                    nid2_zero_events <= nid2_zero_events + 1;
                end if;
            end if;
        end if;
    end process;

    completion_process : process
    begin
        wait until stimulus_finished = '1';
        -- Drain both rate-change filters and all correlator pipelines.
        for drain_cycle in 1 to 8192 loop
            wait until rising_edge(clk);
        end loop;
        report "BW-low TX/RX detector loop: stimulus_samples=" &
            integer'image(stimulus_samples) &
            " tx_packed_cycles=" & integer'image(tx_packed_cycles) &
            " rx_first_samples=" & integer'image(rx_first_samples) &
            " detector_samples=" & integer'image(detector_samples) &
            " threshold_samples=" & integer'image(threshold_samples) &
            " max_tx_abs=" & integer'image(max_tx_abs) &
            " max_rx_first_abs=" & integer'image(max_rx_first_abs) &
            " max_detector_abs=" & integer'image(max_detector_abs) &
            " max_threshold=" & integer'image(max_threshold) &
            " detected_events=" & integer'image(detected_events) &
            " nid2_zero_events=" & integer'image(nid2_zero_events) &
            " first_event_rx_samples=" & integer'image(first_event_rx_samples) &
            " last_event_rx_samples=" & integer'image(last_event_rx_samples) &
            " first_event_detector_samples=" &
                integer'image(first_event_detector_samples) &
            " last_event_detector_samples=" &
                integer'image(last_event_detector_samples)
            severity note;
        finish;
        wait;
    end process;
end architecture;
