library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.textio.all;
use std.env.all;

entity ssb_bw_low_pss_tb is
    generic (
        STIMULUS_PATH : string := "ssb_iq_s16.txt";
        MAX_STIMULUS_SAMPLES : natural := 0;
        DRAIN_CYCLES : positive := 8192
    );
end entity;

architecture test of ssb_bw_low_pss_tb is
    constant CLOCK_PERIOD : time := 4 ns;
    type diagnostic_delay_array is array (0 to 126) of
        std_logic_vector(15 downto 0);

    signal clk : std_logic := '0';
    signal reset : std_logic := '1';
    signal data_in_re : std_logic_vector(15 downto 0) := (others => '0');
    signal data_in_im : std_logic_vector(15 downto 0) := (others => '0');
    signal valid_in : std_logic := '0';

    signal ddc_re : std_logic_vector(15 downto 0);
    signal ddc_im : std_logic_vector(15 downto 0);
    signal ddc_valid : std_logic;
    signal ddc_ce : std_logic;

    signal filtered_re : std_logic_vector(15 downto 0);
    signal filtered_im : std_logic_vector(15 downto 0);
    signal filtered_valid : std_logic;
    signal threshold : std_logic_vector(24 downto 0);
    signal threshold_valid : std_logic;
    signal cell_id : std_logic_vector(1 downto 0);
    signal cell_id_valid : std_logic;

    signal diagnostic_prefilter_re_full : std_logic_vector(39 downto 0);
    signal diagnostic_prefilter_im_full : std_logic_vector(39 downto 0);
    signal diagnostic_prefilter_re : std_logic_vector(15 downto 0);
    signal diagnostic_prefilter_im : std_logic_vector(15 downto 0);
    signal diagnostic_prefilter_valid : std_logic;
    signal diagnostic_correlation : std_logic_vector(15 downto 0);
    signal diagnostic_correlation_valid : std_logic;
    signal diagnostic_correlation_valid_d1 : std_logic := '0';
    signal diagnostic_part_a_re_full : std_logic_vector(39 downto 0);
    signal diagnostic_part_a_im_full : std_logic_vector(39 downto 0);
    signal diagnostic_part_a_valid : std_logic;
    signal diagnostic_delay_re : diagnostic_delay_array :=
        (others => (others => '0'));
    signal diagnostic_delay_im : diagnostic_delay_array :=
        (others => (others => '0'));
    signal diagnostic_part_b_re_full : std_logic_vector(39 downto 0);
    signal diagnostic_part_b_im_full : std_logic_vector(39 downto 0);
    signal diagnostic_part_b_valid : std_logic;
    signal diagnostic_reconstructed_correlation_re :
        std_logic_vector(15 downto 0);
    signal diagnostic_reconstructed_correlation_im :
        std_logic_vector(15 downto 0);
    signal diagnostic_reconstructed_square_re : signed(31 downto 0);
    signal diagnostic_reconstructed_square_im : signed(31 downto 0);
    signal diagnostic_reconstructed_power : std_logic_vector(31 downto 0);
    signal diagnostic_threshold : std_logic_vector(24 downto 0);
    signal diagnostic_threshold_slice : std_logic_vector(15 downto 0);
    signal diagnostic_threshold_valid : std_logic;
    signal diagnostic_compare_pss : std_logic_vector(15 downto 0);
    signal diagnostic_compare_event : std_logic;
    signal diagnostic_compare_index : std_logic_vector(1 downto 0);
    signal diagnostic_compare_valid : std_logic;

    signal stimulus_finished : std_logic := '0';
    signal detected_events : natural := 0;
    signal detected_nid2_0_events : natural := 0;
    signal diagnostic_prefilter_samples : natural := 0;
    signal diagnostic_ddc_samples : natural := 0;
    signal diagnostic_max_ddc_abs : natural := 0;
    signal diagnostic_max_prefilter_abs : natural := 0;
    signal diagnostic_max_part_a_crop_abs : natural := 0;
    signal diagnostic_max_part_b_crop_abs : natural := 0;
    signal diagnostic_max_reconstructed_correlation_abs : natural := 0;
    signal diagnostic_meta_correlation_samples : natural := 0;
    signal diagnostic_output_meta_samples : natural := 0;
    signal diagnostic_output_nonzero_samples : natural := 0;
    signal diagnostic_output_nonzero_any_cycle : natural := 0;
    signal diagnostic_output_nonzero_while_invalid : natural := 0;
    signal diagnostic_delayed_valid_samples : natural := 0;
    signal diagnostic_delayed_valid_nonzero_samples : natural := 0;
    signal diagnostic_delayed_valid_unsigned_crossings : natural := 0;
    signal diagnostic_max_delayed_valid_correlation : natural := 0;
    signal diagnostic_max_reconstructed_power_top16 : natural := 0;
    signal diagnostic_correlation_samples : natural := 0;
    signal diagnostic_compare_events : natural := 0;
    signal diagnostic_unsigned_crossings : natural := 0;
    signal diagnostic_signed_crossings : natural := 0;
    signal diagnostic_correlation_msb_samples : natural := 0;
    signal diagnostic_max_correlation : natural := 0;
    signal diagnostic_max_threshold_slice : natural := 0;
    signal diagnostic_max_threshold_full : natural := 0;
begin
    clk <= not clk after CLOCK_PERIOD / 2;

    diagnostic_valid_delay_process : process(clk)
    begin
        if rising_edge(clk) then
            if reset = '1' then
                diagnostic_correlation_valid_d1 <= '0';
            else
                diagnostic_correlation_valid_d1 <=
                    diagnostic_correlation_valid;
            end if;
        end if;
    end process;

    ddc_inst : entity work.HBF_DS8
        port map (
            clk => clk,
            reset => reset,
            clk_enable => '1',
            dataIn_re => data_in_re,
            dataIn_im => data_in_im,
            validIn => valid_in,
            ce_out => ddc_ce,
            dataOut_re => ddc_re,
            dataOut_im => ddc_im,
            validOut => ddc_valid
        );

    detector_inst : entity work.PSS_DETECTION_TOP
        port map (
            clk => clk,
            reset => reset,
            clk_enable => '1',
            dataIn_re => ddc_re,
            dataIn_im => ddc_im,
            validIn => ddc_valid,
            tempOut_re => filtered_re,
            tempOut_im => filtered_im,
            tempValidOut => filtered_valid,
            dataOut_TH => threshold,
            validOut_TH => threshold_valid,
            psscellidOut => cell_id,
            psscellidValidOut => cell_id_valid
        );

    diagnostic_prefilter_re_instance : entity work.PSSPrefilter
        port map (
            aclk => clk,
            s_axis_data_tvalid => ddc_valid,
            s_axis_data_tready => open,
            s_axis_data_tdata => ddc_re,
            m_axis_data_tvalid => diagnostic_prefilter_valid,
            m_axis_data_tdata => diagnostic_prefilter_re_full
        );

    diagnostic_prefilter_im_instance : entity work.PSSPrefilter
        port map (
            aclk => clk,
            s_axis_data_tvalid => ddc_valid,
            s_axis_data_tready => open,
            s_axis_data_tdata => ddc_im,
            m_axis_data_tvalid => open,
            m_axis_data_tdata => diagnostic_prefilter_im_full
        );

    diagnostic_prefilter_re <= diagnostic_prefilter_re_full(30 downto 15);
    diagnostic_prefilter_im <= diagnostic_prefilter_im_full(30 downto 15);

    diagnostic_correlator_instance : entity work.PSS0_CORRELATOR
        port map (
            clk => clk,
            rst_n => not reset,
            data_in_i => diagnostic_prefilter_re,
            data_in_q => diagnostic_prefilter_im,
            data_valid_i => diagnostic_prefilter_valid,
            data_valid_q => diagnostic_prefilter_valid,
            data_out => diagnostic_correlation,
            data_out_valid => diagnostic_correlation_valid
        );

    diagnostic_part_a_instance : entity work.PSS0_A
        port map (
            clk => clk,
            rst_n => not reset,
            data_in_i => diagnostic_prefilter_re,
            data_in_q => diagnostic_prefilter_im,
            data_valid_i => diagnostic_prefilter_valid,
            data_valid_q => diagnostic_prefilter_valid,
            data_out_i => diagnostic_part_a_re_full,
            data_out_valid_i => diagnostic_part_a_valid,
            data_out_q => diagnostic_part_a_im_full,
            data_out_valid_q => open
        );

    diagnostic_delay_process : process(clk)
    begin
        if rising_edge(clk) then
            if diagnostic_prefilter_valid = '1' then
                diagnostic_delay_re(1 to 126) <=
                    diagnostic_delay_re(0 to 125);
                diagnostic_delay_im(1 to 126) <=
                    diagnostic_delay_im(0 to 125);
                diagnostic_delay_re(0) <= diagnostic_prefilter_re;
                diagnostic_delay_im(0) <= diagnostic_prefilter_im;
            end if;
        end if;
    end process;

    diagnostic_part_b_instance : entity work.PSS0_B
        port map (
            clk => clk,
            rst_n => not reset,
            data_in_i => diagnostic_delay_re(126),
            data_in_q => diagnostic_delay_im(126),
            data_valid_i => diagnostic_prefilter_valid,
            data_valid_q => diagnostic_prefilter_valid,
            data_out_i => diagnostic_part_b_re_full,
            data_out_valid_i => diagnostic_part_b_valid,
            data_out_q => diagnostic_part_b_im_full,
            data_out_valid_q => open
        );

    diagnostic_reconstructed_correlation_re <= std_logic_vector(
        signed(diagnostic_part_a_re_full(32 downto 17)) +
        signed(diagnostic_part_b_re_full(32 downto 17)));
    diagnostic_reconstructed_correlation_im <= std_logic_vector(
        signed(diagnostic_part_a_im_full(32 downto 17)) +
        signed(diagnostic_part_b_im_full(32 downto 17)));
    diagnostic_reconstructed_square_re <=
        signed(diagnostic_reconstructed_correlation_re) *
        signed(diagnostic_reconstructed_correlation_re);
    diagnostic_reconstructed_square_im <=
        signed(diagnostic_reconstructed_correlation_im) *
        signed(diagnostic_reconstructed_correlation_im);
    diagnostic_reconstructed_power <= std_logic_vector(
        diagnostic_reconstructed_square_re +
        diagnostic_reconstructed_square_im);

    diagnostic_threshold_instance : entity work.PSS_THRESHOLD
        port map (
            clk => clk,
            rst_n => not reset,
            data_in_i => diagnostic_prefilter_re,
            data_in_q => diagnostic_prefilter_im,
            data_in_valid => diagnostic_prefilter_valid,
            data_out => diagnostic_threshold,
            data_out_valid => diagnostic_threshold_valid
        );

    diagnostic_threshold_slice <= diagnostic_threshold(20 downto 5);

    diagnostic_compare_instance : entity work.PSS_TH_COMPARE
        port map (
            clk => clk,
            rst_n => not reset,
            PSS_in => diagnostic_correlation,
            PSS_valid_in => diagnostic_correlation_valid,
            TH_in => diagnostic_threshold_slice,
            TH_valid_in => diagnostic_threshold_valid,
            PSS_out => diagnostic_compare_pss,
            TH_out => diagnostic_compare_event,
            TH_ind_out => diagnostic_compare_index,
            PSS_valid => diagnostic_compare_valid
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
        valid_in <= '0';
        wait until reset = '0';
        wait until rising_edge(clk);

        while not endfile(stimulus_file) loop
            exit when MAX_STIMULUS_SAMPLES /= 0 and
                sample_count >= MAX_STIMULUS_SAMPLES;
            readline(stimulus_file, input_line);
            read(input_line, real_value);
            read(input_line, imag_value);
            assert real_value >= -32768 and real_value <= 32767
                report "real stimulus outside int16 range"
                severity failure;
            assert imag_value >= -32768 and imag_value <= 32767
                report "imaginary stimulus outside int16 range"
                severity failure;

            data_in_re <= std_logic_vector(to_signed(real_value, 16));
            data_in_im <= std_logic_vector(to_signed(imag_value, 16));
            valid_in <= '1';
            wait until rising_edge(clk);

            valid_in <= '0';
            for idle_cycle in 1 to 3 loop
                wait until rising_edge(clk);
            end loop;
            sample_count := sample_count + 1;
        end loop;

        valid_in <= '0';
        data_in_re <= (others => '0');
        data_in_im <= (others => '0');
        stimulus_finished <= '1';
        wait;
    end process;

    monitor_process : process(clk)
    begin
        if rising_edge(clk) then
            if cell_id_valid = '1' then
                detected_events <= detected_events + 1;
                if cell_id = "00" then
                    detected_nid2_0_events <= detected_nid2_0_events + 1;
                end if;
                report "PSS event: NID2=" &
                    integer'image(to_integer(unsigned(cell_id))) &
                    " threshold=" &
                    integer'image(to_integer(unsigned(threshold)));
            end if;

            if diagnostic_prefilter_valid = '1' then
                diagnostic_prefilter_samples <=
                    diagnostic_prefilter_samples + 1;
                if abs(to_integer(signed(diagnostic_prefilter_re))) >
                        diagnostic_max_prefilter_abs then
                    diagnostic_max_prefilter_abs <=
                        abs(to_integer(signed(diagnostic_prefilter_re)));
                end if;
                if abs(to_integer(signed(diagnostic_prefilter_im))) >
                        diagnostic_max_prefilter_abs then
                    diagnostic_max_prefilter_abs <=
                        abs(to_integer(signed(diagnostic_prefilter_im)));
                end if;
            end if;

            if ddc_valid = '1' then
                diagnostic_ddc_samples <= diagnostic_ddc_samples + 1;
                if abs(to_integer(signed(ddc_re))) >
                        diagnostic_max_ddc_abs then
                    diagnostic_max_ddc_abs <=
                        abs(to_integer(signed(ddc_re)));
                end if;
                if abs(to_integer(signed(ddc_im))) >
                        diagnostic_max_ddc_abs then
                    diagnostic_max_ddc_abs <=
                        abs(to_integer(signed(ddc_im)));
                end if;
            end if;

            if diagnostic_correlation_valid = '1' then
                diagnostic_correlation_samples <=
                    diagnostic_correlation_samples + 1;
                if is_x(diagnostic_correlation) then
                    diagnostic_output_meta_samples <=
                        diagnostic_output_meta_samples + 1;
                else
                    if unsigned(diagnostic_correlation) /= 0 then
                        diagnostic_output_nonzero_samples <=
                            diagnostic_output_nonzero_samples + 1;
                    end if;
                    if diagnostic_correlation(15) = '1' then
                        diagnostic_correlation_msb_samples <=
                            diagnostic_correlation_msb_samples + 1;
                    end if;
                    if to_integer(unsigned(diagnostic_correlation)) >
                            diagnostic_max_correlation then
                        diagnostic_max_correlation <=
                            to_integer(unsigned(diagnostic_correlation));
                    end if;
                    if to_integer(unsigned(diagnostic_threshold_slice)) >
                            diagnostic_max_threshold_slice then
                        diagnostic_max_threshold_slice <=
                            to_integer(unsigned(diagnostic_threshold_slice));
                    end if;
                    if unsigned(diagnostic_correlation) >
                            unsigned(diagnostic_threshold_slice) then
                        diagnostic_unsigned_crossings <=
                            diagnostic_unsigned_crossings + 1;
                    end if;
                    if signed(diagnostic_correlation) >
                            signed(diagnostic_threshold_slice) then
                        diagnostic_signed_crossings <=
                            diagnostic_signed_crossings + 1;
                    end if;
                end if;
            end if;

            if not is_x(diagnostic_correlation) and
                    unsigned(diagnostic_correlation) /= 0 then
                diagnostic_output_nonzero_any_cycle <=
                    diagnostic_output_nonzero_any_cycle + 1;
                if diagnostic_correlation_valid = '0' then
                    diagnostic_output_nonzero_while_invalid <=
                        diagnostic_output_nonzero_while_invalid + 1;
                end if;
            end if;

            if diagnostic_correlation_valid_d1 = '1' then
                diagnostic_delayed_valid_samples <=
                    diagnostic_delayed_valid_samples + 1;
                if not is_x(diagnostic_correlation) then
                    if unsigned(diagnostic_correlation) /= 0 then
                        diagnostic_delayed_valid_nonzero_samples <=
                            diagnostic_delayed_valid_nonzero_samples + 1;
                    end if;
                    if to_integer(unsigned(diagnostic_correlation)) >
                            diagnostic_max_delayed_valid_correlation then
                        diagnostic_max_delayed_valid_correlation <=
                            to_integer(unsigned(diagnostic_correlation));
                    end if;
                    if unsigned(diagnostic_correlation) >
                            unsigned(diagnostic_threshold_slice) then
                        diagnostic_delayed_valid_unsigned_crossings <=
                            diagnostic_delayed_valid_unsigned_crossings + 1;
                    end if;
                end if;
            end if;

            if diagnostic_part_a_valid = '1' then
                if abs(to_integer(signed(
                        diagnostic_part_a_re_full(32 downto 17)))) >
                        diagnostic_max_part_a_crop_abs then
                    diagnostic_max_part_a_crop_abs <= abs(to_integer(signed(
                        diagnostic_part_a_re_full(32 downto 17))));
                end if;
                if abs(to_integer(signed(
                        diagnostic_part_a_im_full(32 downto 17)))) >
                        diagnostic_max_part_a_crop_abs then
                    diagnostic_max_part_a_crop_abs <= abs(to_integer(signed(
                        diagnostic_part_a_im_full(32 downto 17))));
                end if;
            end if;

            if diagnostic_part_b_valid = '1' then
                if abs(to_integer(signed(
                        diagnostic_part_b_re_full(32 downto 17)))) >
                        diagnostic_max_part_b_crop_abs then
                    diagnostic_max_part_b_crop_abs <= abs(to_integer(signed(
                        diagnostic_part_b_re_full(32 downto 17))));
                end if;
                if abs(to_integer(signed(
                        diagnostic_part_b_im_full(32 downto 17)))) >
                        diagnostic_max_part_b_crop_abs then
                    diagnostic_max_part_b_crop_abs <= abs(to_integer(signed(
                        diagnostic_part_b_im_full(32 downto 17))));
                end if;

                if is_x(diagnostic_reconstructed_correlation_re) or
                        is_x(diagnostic_reconstructed_correlation_im) then
                    diagnostic_meta_correlation_samples <=
                        diagnostic_meta_correlation_samples + 1;
                else
                    if abs(to_integer(signed(
                            diagnostic_reconstructed_correlation_re))) >
                            diagnostic_max_reconstructed_correlation_abs then
                        diagnostic_max_reconstructed_correlation_abs <=
                            abs(to_integer(signed(
                            diagnostic_reconstructed_correlation_re)));
                    end if;
                    if abs(to_integer(signed(
                            diagnostic_reconstructed_correlation_im))) >
                            diagnostic_max_reconstructed_correlation_abs then
                        diagnostic_max_reconstructed_correlation_abs <=
                            abs(to_integer(signed(
                            diagnostic_reconstructed_correlation_im)));
                    end if;
                    if to_integer(unsigned(
                            diagnostic_reconstructed_power(31 downto 16))) >
                            diagnostic_max_reconstructed_power_top16 then
                        diagnostic_max_reconstructed_power_top16 <=
                            to_integer(unsigned(
                            diagnostic_reconstructed_power(31 downto 16)));
                    end if;
                end if;
            end if;

            if diagnostic_threshold_valid = '1' then
                if to_integer(unsigned(diagnostic_threshold)) >
                        diagnostic_max_threshold_full then
                    diagnostic_max_threshold_full <=
                        to_integer(unsigned(diagnostic_threshold));
                end if;
            end if;

            if diagnostic_compare_event = '1' then
                diagnostic_compare_events <= diagnostic_compare_events + 1;
            end if;
        end if;
    end process;

    completion_process : process
    begin
        wait until stimulus_finished = '1';
        for drain_cycle in 1 to DRAIN_CYCLES loop
            wait until rising_edge(clk);
        end loop;

        report "BW-low fixed-point diagnostic: ddc_samples=" &
            integer'image(diagnostic_ddc_samples) &
            " max_ddc_abs=" &
            integer'image(diagnostic_max_ddc_abs) &
            " prefilter_samples=" &
            integer'image(diagnostic_prefilter_samples) &
            " max_prefilter_abs=" &
            integer'image(diagnostic_max_prefilter_abs) &
            " max_part_a_crop_abs=" &
            integer'image(diagnostic_max_part_a_crop_abs) &
            " max_part_b_crop_abs=" &
            integer'image(diagnostic_max_part_b_crop_abs) &
            " max_reconstructed_corr_abs=" &
            integer'image(diagnostic_max_reconstructed_correlation_abs) &
            " max_reconstructed_power_top16=" &
            integer'image(diagnostic_max_reconstructed_power_top16) &
            " meta_corr_samples=" &
            integer'image(diagnostic_meta_correlation_samples) &
            " correlation_samples=" &
            integer'image(diagnostic_correlation_samples) &
            " output_meta_samples=" &
            integer'image(diagnostic_output_meta_samples) &
            " output_nonzero_samples=" &
            integer'image(diagnostic_output_nonzero_samples) &
            " output_nonzero_any_cycle=" &
            integer'image(diagnostic_output_nonzero_any_cycle) &
            " output_nonzero_while_invalid=" &
            integer'image(diagnostic_output_nonzero_while_invalid) &
            " delayed_valid_samples=" &
            integer'image(diagnostic_delayed_valid_samples) &
            " delayed_valid_nonzero_samples=" &
            integer'image(diagnostic_delayed_valid_nonzero_samples) &
            " max_delayed_valid_correlation=" &
            integer'image(diagnostic_max_delayed_valid_correlation) &
            " delayed_valid_unsigned_crossings=" &
            integer'image(diagnostic_delayed_valid_unsigned_crossings) &
            " max_correlation_unsigned=" &
            integer'image(diagnostic_max_correlation) &
            " max_threshold_slice_unsigned=" &
            integer'image(diagnostic_max_threshold_slice) &
            " max_threshold_full_unsigned=" &
            integer'image(diagnostic_max_threshold_full) &
            " correlation_msb_samples=" &
            integer'image(diagnostic_correlation_msb_samples) &
            " unsigned_crossings=" &
            integer'image(diagnostic_unsigned_crossings) &
            " signed_crossings=" &
            integer'image(diagnostic_signed_crossings) &
            " compare_events=" &
            integer'image(diagnostic_compare_events)
            severity note;

        if detected_events = 0 then
            report "BW-low fixed-point RTL emitted no PSS event"
                severity error;
        elsif detected_nid2_0_events /= detected_events then
            report "BW-low fixed-point RTL emitted a nonzero NID2"
                severity error;
        else
            report "BW-low fixed-point RTL PSS PASS: events=" &
                integer'image(detected_events)
                severity note;
        end if;
        finish;
        wait;
    end process;
end architecture;
