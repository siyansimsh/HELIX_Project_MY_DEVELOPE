library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.textio.all;
use std.env.all;

-- Host-only source-level discriminator for the BW_MODE_LOW SSB packet gate.
--
-- The full-slot stimulus is presented at the post-FILTER_DS 61.44 MS/s
-- branch point.  The production SSB HBF/PSS detector drives the production
-- packet_sync RTL.  packet_sync receives a monotonically increasing tag in
-- place of IQ data, so every emitted start can be mapped unambiguously back
-- to the source SSR=2 word.  This testbench is never a synthesis source.
entity bw_low_packet_sync_timing_tb is
    generic (
        STIMULUS_PATH : string := "full_slot_iq_s16.txt";
        MAX_STIMULUS_SAMPLES : positive := 130000;
        SSB_DELAY_WORDS : natural := 10447
    );
end entity;

architecture test of bw_low_packet_sync_timing_tb is
    constant CLOCK_PERIOD : time := 4 ns;
    constant SLOT_SAMPLES : natural := 30944;
    constant SLOT_WORDS : natural := SLOT_SAMPLES / 2;
    constant SLOT_LENGTH_REGISTER : natural := 15472;
    constant FLUSH_SAMPLES : natural := 40000;

    signal clk : std_logic := '0';
    signal reset : std_logic := '1';
    signal resetn : std_logic := '0';

    signal input_i : std_logic_vector(15 downto 0) := (others => '0');
    signal input_q : std_logic_vector(15 downto 0) := (others => '0');
    signal input_valid : std_logic := '0';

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
    signal packet_sync_trigger : std_logic := '0';

    signal first_sample_tag : std_logic_vector(15 downto 0) :=
        (others => '0');
    signal pair_pending : std_logic := '0';
    signal main_tag_data : std_logic_vector(31 downto 0) :=
        (others => '0');
    signal main_valid : std_logic := '0';
    signal generated_word_count : natural := 0;

    signal output_i : std_logic_vector(31 downto 0);
    signal output_q : std_logic_vector(31 downto 0);
    signal output_valid_i : std_logic;
    signal output_valid_q : std_logic;
    signal output_last_i : std_logic;
    signal output_last_q : std_logic;
    signal output_sync : std_logic;

    signal stimulus_finished : std_logic := '0';
    signal input_sample_count : natural := 0;
    signal detector_sample_count : natural := 0;
    signal detector_event_count : natural := 0;
    signal nid2_zero_event_count : natural := 0;
    signal packet_start_count : natural := 0;
    signal packet_last_count : natural := 0;
    signal packet_output_word_count : natural := 0;

    function encode_word_tag(word_index : natural)
        return std_logic_vector is
        variable encoded : natural;
    begin
        encoded := 2 * (word_index mod 16384);
        return std_logic_vector(to_unsigned(encoded, 16));
    end function;

    function decode_word_tag(value : std_logic_vector(15 downto 0))
        return natural is
    begin
        return to_integer(unsigned(value(15 downto 1)));
    end function;
begin
    assert SSB_DELAY_WORDS < 16384
        report "SSB_DELAY_WORDS exceeds packet_sync address width"
        severity failure;

    clk <= not clk after CLOCK_PERIOD / 2;
    resetn <= not reset;

    ssb_decimator : entity work.HBF_DS8
        port map (
            clk => clk,
            reset => reset,
            clk_enable => '1',
            dataIn_re => input_i,
            dataIn_im => input_q,
            validIn => input_valid,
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

    -- Match the registered pssenergyValidOut generation in SSB_TOP_v3.
    trigger_register : process(clk)
    begin
        if rising_edge(clk) then
            if reset = '1' then
                packet_sync_trigger <= '0';
            elsif cell_id_valid = '1' and threshold_valid = '1' then
                packet_sync_trigger <= '1';
            else
                packet_sync_trigger <= '0';
            end if;
        end if;
    end process;

    -- Match FILTER_DS_x8_v3's low-bandwidth SSR=1 -> SSR=2 ping-pong
    -- cadence, but use a tag instead of IQ so packet_sync alignment is
    -- directly observable without an analog or numerical tolerance.
    main_path_tagger : process(clk)
        variable word_index : natural := 0;
        variable current_tag : std_logic_vector(15 downto 0);
    begin
        if rising_edge(clk) then
            if reset = '1' then
                pair_pending <= '0';
                main_valid <= '0';
                first_sample_tag <= (others => '0');
                main_tag_data <= (others => '0');
                word_index := 0;
                generated_word_count <= 0;
            else
                main_valid <= '0';
                if input_valid = '1' then
                    if pair_pending = '0' then
                        first_sample_tag <= encode_word_tag(word_index);
                        pair_pending <= '1';
                    else
                        current_tag := encode_word_tag(word_index);
                        main_tag_data <= current_tag & current_tag;
                        main_valid <= '1';
                        pair_pending <= '0';
                        word_index := word_index + 1;
                        generated_word_count <= word_index;
                    end if;
                end if;
            end if;
        end if;
    end process;

    packet_gate : entity work.packet_sync
        port map (
            aclk => clk,
            aresetn => resetn,
            syncIn => packet_sync_trigger,
            delayIn => std_logic_vector(to_unsigned(SSB_DELAY_WORDS, 14)),
            syncOut => output_sync,
            slotLength => std_logic_vector(
                to_unsigned(SLOT_LENGTH_REGISTER, 16)),
            s00_axis_tready => open,
            s00_axis_tdata => main_tag_data,
            s00_axis_tkeep => (others => '1'),
            s00_axis_tlast => '0',
            s00_axis_tvalid => main_valid,
            s01_axis_tready => open,
            s01_axis_tdata => main_tag_data,
            s01_axis_tkeep => (others => '1'),
            s01_axis_tlast => '0',
            s01_axis_tvalid => main_valid,
            m00_axis_tvalid => output_valid_i,
            m00_axis_tdata => output_i,
            m00_axis_tkeep => open,
            m00_axis_tlast => output_last_i,
            m00_axis_tready => '1',
            m01_axis_tvalid => output_valid_q,
            m01_axis_tdata => output_q,
            m01_axis_tkeep => open,
            m01_axis_tlast => output_last_q,
            m01_axis_tready => '1'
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

        procedure drive_sample(
            constant sample_i : in integer;
            constant sample_q : in integer) is
        begin
            input_i <= std_logic_vector(to_signed(sample_i, 16));
            input_q <= std_logic_vector(to_signed(sample_q, 16));
            input_valid <= '1';
            wait until rising_edge(clk);
            input_valid <= '0';
            for idle_cycle in 1 to 3 loop
                wait until rising_edge(clk);
            end loop;
        end procedure;
    begin
        input_valid <= '0';
        wait until reset = '0';
        wait until rising_edge(clk);
        while not endfile(stimulus_file) and
                sample_count < MAX_STIMULUS_SAMPLES loop
            readline(stimulus_file, input_line);
            read(input_line, real_value);
            read(input_line, imag_value);
            drive_sample(real_value, imag_value);
            sample_count := sample_count + 1;
            input_sample_count <= sample_count;
        end loop;

        for flush_index in 1 to FLUSH_SAMPLES loop
            drive_sample(0, 0);
            sample_count := sample_count + 1;
            input_sample_count <= sample_count;
        end loop;
        input_i <= (others => '0');
        input_q <= (others => '0');
        input_valid <= '0';
        stimulus_finished <= '1';
        wait;
    end process;

    monitor_process : process(clk)
        variable start_count : natural := 0;
        variable last_count : natural := 0;
        variable output_count : natural := 0;
        variable first_tag : natural;
    begin
        if rising_edge(clk) then
            if reset = '1' then
                detector_sample_count <= 0;
                detector_event_count <= 0;
                nid2_zero_event_count <= 0;
                packet_start_count <= 0;
                packet_last_count <= 0;
                packet_output_word_count <= 0;
                start_count := 0;
                last_count := 0;
                output_count := 0;
            else
                if detector_valid = '1' then
                    detector_sample_count <= detector_sample_count + 1;
                end if;
                if cell_id_valid = '1' then
                    detector_event_count <= detector_event_count + 1;
                    if cell_id = "00" then
                        nid2_zero_event_count <=
                            nid2_zero_event_count + 1;
                    end if;
                end if;
                if output_valid_i = '1' then
                    output_count := output_count + 1;
                    packet_output_word_count <= output_count;
                    if output_sync = '1' then
                        start_count := start_count + 1;
                        packet_start_count <= start_count;
                        first_tag := decode_word_tag(
                            output_i(15 downto 0));
                        report "PACKET_START index=" &
                            integer'image(start_count) &
                            " source_word_tag=" &
                            integer'image(first_tag) &
                            " tag_mod_slot=" &
                            integer'image(first_tag mod SLOT_WORDS)
                            severity note;
                    end if;
                    if output_last_i = '1' then
                        last_count := last_count + 1;
                        packet_last_count <= last_count;
                        report "PACKET_LAST index=" &
                            integer'image(last_count) &
                            " cumulative_output_words=" &
                            integer'image(output_count)
                            severity note;
                    end if;
                end if;
            end if;
        end if;
    end process;

    completion_process : process
    begin
        wait until stimulus_finished = '1';
        wait for 100 * CLOCK_PERIOD;
        report "SUMMARY delay_words=" &
            integer'image(SSB_DELAY_WORDS) &
            " slot_words=" & integer'image(SLOT_WORDS) &
            " input_samples=" & integer'image(input_sample_count) &
            " generated_words=" & integer'image(generated_word_count) &
            " detector_samples=" & integer'image(detector_sample_count) &
            " detector_events=" & integer'image(detector_event_count) &
            " nid2_zero_events=" & integer'image(nid2_zero_event_count) &
            " packet_starts=" & integer'image(packet_start_count) &
            " packet_lasts=" & integer'image(packet_last_count) &
            " packet_output_words=" &
            integer'image(packet_output_word_count)
            severity note;
        assert detector_event_count > 0
            report "full-slot BW-low detector produced no PSS event"
            severity failure;
        assert nid2_zero_event_count = detector_event_count
            report "full-slot BW-low detector selected a non-zero NID2"
            severity failure;
        assert packet_start_count > 0
            report "packet_sync emitted no packet start"
            severity failure;
        assert packet_last_count > 0
            report "packet_sync emitted no complete packet"
            severity failure;
        stop;
        wait;
    end process;
end architecture;
