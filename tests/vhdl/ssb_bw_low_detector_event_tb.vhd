library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.textio.all;
use std.env.all;

entity ssb_bw_low_detector_event_tb is
    generic (
        STIMULUS_PATH : string := "ssb_iq_s16.txt";
        MAX_STIMULUS_SAMPLES : positive := 15000
    );
end entity;

architecture test of ssb_bw_low_detector_event_tb is
    constant CLOCK_PERIOD : time := 4 ns;
    signal clk : std_logic := '0';
    signal reset : std_logic := '1';
    signal input_i : std_logic_vector(15 downto 0) := (others => '0');
    signal input_q : std_logic_vector(15 downto 0) := (others => '0');
    signal input_valid : std_logic := '0';
    signal ddc_i : std_logic_vector(15 downto 0);
    signal ddc_q : std_logic_vector(15 downto 0);
    signal ddc_valid : std_logic;
    signal ddc_ce : std_logic;
    signal filtered_i : std_logic_vector(15 downto 0);
    signal filtered_q : std_logic_vector(15 downto 0);
    signal filtered_valid : std_logic;
    signal threshold : std_logic_vector(24 downto 0);
    signal threshold_valid : std_logic;
    signal cell_id : std_logic_vector(1 downto 0);
    signal cell_id_valid : std_logic;
    signal stimulus_finished : std_logic := '0';
    signal ddc_samples : natural := 0;
    signal threshold_samples : natural := 0;
    signal detected_events : natural := 0;
    signal nid2_zero_events : natural := 0;
    signal max_threshold : natural := 0;
begin
    clk <= not clk after CLOCK_PERIOD / 2;

    ddc : entity work.HBF_DS8
        port map (
            clk => clk,
            reset => reset,
            clk_enable => '1',
            dataIn_re => input_i,
            dataIn_im => input_q,
            validIn => input_valid,
            ce_out => ddc_ce,
            dataOut_re => ddc_i,
            dataOut_im => ddc_q,
            validOut => ddc_valid
        );

    detector : entity work.PSS_DETECTION_TOP
        port map (
            clk => clk,
            reset => reset,
            clk_enable => '1',
            dataIn_re => ddc_i,
            dataIn_im => ddc_q,
            validIn => ddc_valid,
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
        input_valid <= '0';
        wait until reset = '0';
        wait until rising_edge(clk);
        while not endfile(stimulus_file) and
                sample_count < MAX_STIMULUS_SAMPLES loop
            readline(stimulus_file, input_line);
            read(input_line, real_value);
            read(input_line, imag_value);
            input_i <= std_logic_vector(to_signed(real_value, 16));
            input_q <= std_logic_vector(to_signed(imag_value, 16));
            input_valid <= '1';
            wait until rising_edge(clk);
            input_valid <= '0';
            for idle_cycle in 1 to 3 loop
                wait until rising_edge(clk);
            end loop;
            sample_count := sample_count + 1;
        end loop;
        input_i <= (others => '0');
        input_q <= (others => '0');
        input_valid <= '0';
        stimulus_finished <= '1';
        wait;
    end process;

    monitor_process : process(clk)
    begin
        if rising_edge(clk) then
            if ddc_valid = '1' then
                ddc_samples <= ddc_samples + 1;
            end if;
            if threshold_valid = '1' then
                threshold_samples <= threshold_samples + 1;
                if to_integer(unsigned(threshold)) > max_threshold then
                    max_threshold <= to_integer(unsigned(threshold));
                end if;
            end if;
            if cell_id_valid = '1' then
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
        for drain_cycle in 1 to 2048 loop
            wait until rising_edge(clk);
        end loop;
        report "BW-low detector event diagnostic: ddc_samples=" &
            integer'image(ddc_samples) &
            " threshold_samples=" &
            integer'image(threshold_samples) &
            " max_threshold=" &
            integer'image(max_threshold) &
            " detected_events=" &
            integer'image(detected_events) &
            " nid2_zero_events=" &
            integer'image(nid2_zero_events)
            severity note;
        finish;
        wait;
    end process;
end architecture;
