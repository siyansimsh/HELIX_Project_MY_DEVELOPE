library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.env.all;

entity pss0_correlator_valid_alignment_tb is
end entity;

architecture test of pss0_correlator_valid_alignment_tb is
    constant CLOCK_PERIOD : time := 4 ns;
    constant INPUT_SAMPLES : positive := 640;
    constant VALID_PERIOD : positive := 8;

    signal clk : std_logic := '0';
    signal reset : std_logic := '1';
    signal input_i : std_logic_vector(15 downto 0) := (others => '0');
    signal input_q : std_logic_vector(15 downto 0) := (others => '0');
    signal input_valid : std_logic := '0';
    signal correlation : std_logic_vector(15 downto 0);
    signal correlation_valid : std_logic;
    signal correlation_valid_d1 : std_logic := '0';
    signal previous_correlation : std_logic_vector(15 downto 0) :=
        (others => '0');
    signal stimulus_finished : std_logic := '0';

    signal output_valid_samples : natural := 0;
    signal output_nonzero_at_valid : natural := 0;
    signal output_nonzero_at_delayed_valid : natural := 0;
    signal correlation_changes : natural := 0;
    signal changes_at_original_valid : natural := 0;
    signal changes_at_delayed_valid : natural := 0;
    signal changes_while_both_invalid : natural := 0;
    signal max_at_original_valid : natural := 0;
    signal max_at_delayed_valid : natural := 0;
begin
    clk <= not clk after CLOCK_PERIOD / 2;

    dut : entity work.PSS0_CORRELATOR
        port map (
            clk => clk,
            rst_n => not reset,
            data_in_i => input_i,
            data_in_q => input_q,
            data_valid_i => input_valid,
            data_valid_q => input_valid,
            data_out => correlation,
            data_out_valid => correlation_valid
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
        variable i_value : integer;
        variable q_value : integer;
    begin
        input_valid <= '0';
        wait until reset = '0';
        wait until rising_edge(clk);

        for sample_index in 0 to INPUT_SAMPLES - 1 loop
            if sample_index < 512 then
                i_value := ((sample_index * 7919 + 12345) mod 60001) -
                    30000;
                q_value := ((sample_index * 3571 + 23456) mod 60001) -
                    30000;
            else
                i_value := 0;
                q_value := 0;
            end if;
            input_i <= std_logic_vector(to_signed(i_value, 16));
            input_q <= std_logic_vector(to_signed(q_value, 16));
            input_valid <= '1';
            wait until rising_edge(clk);
            input_valid <= '0';
            for idle_cycle in 1 to VALID_PERIOD - 1 loop
                wait until rising_edge(clk);
            end loop;
        end loop;

        input_i <= (others => '0');
        input_q <= (others => '0');
        input_valid <= '0';
        stimulus_finished <= '1';
        wait;
    end process;

    monitor_process : process(clk)
        variable correlation_value : natural;
        variable changed : boolean;
    begin
        if rising_edge(clk) then
            if reset = '1' then
                correlation_valid_d1 <= '0';
                previous_correlation <= (others => '0');
            else
                correlation_valid_d1 <= correlation_valid;
                if not is_x(correlation) then
                    correlation_value := to_integer(unsigned(correlation));
                    changed := correlation /= previous_correlation;
                    if correlation_valid = '1' then
                        output_valid_samples <= output_valid_samples + 1;
                        if correlation_value /= 0 then
                            output_nonzero_at_valid <=
                                output_nonzero_at_valid + 1;
                        end if;
                        if correlation_value > max_at_original_valid then
                            max_at_original_valid <= correlation_value;
                        end if;
                    end if;
                    if correlation_valid_d1 = '1' then
                        if correlation_value /= 0 then
                            output_nonzero_at_delayed_valid <=
                                output_nonzero_at_delayed_valid + 1;
                        end if;
                        if correlation_value > max_at_delayed_valid then
                            max_at_delayed_valid <= correlation_value;
                        end if;
                    end if;
                    if changed then
                        correlation_changes <= correlation_changes + 1;
                        if correlation_valid = '1' then
                            changes_at_original_valid <=
                                changes_at_original_valid + 1;
                        end if;
                        if correlation_valid_d1 = '1' then
                            changes_at_delayed_valid <=
                                changes_at_delayed_valid + 1;
                        end if;
                        if correlation_valid = '0' and
                                correlation_valid_d1 = '0' then
                            changes_while_both_invalid <=
                                changes_while_both_invalid + 1;
                        end if;
                    end if;
                    previous_correlation <= correlation;
                end if;
            end if;
        end if;
    end process;

    completion_process : process
    begin
        wait until stimulus_finished = '1';
        for drain_cycle in 1 to 1024 loop
            wait until rising_edge(clk);
        end loop;

        report "PSS0 vendor-IP valid alignment: output_valid_samples=" &
            integer'image(output_valid_samples) &
            " output_nonzero_at_valid=" &
            integer'image(output_nonzero_at_valid) &
            " output_nonzero_at_delayed_valid=" &
            integer'image(output_nonzero_at_delayed_valid) &
            " correlation_changes=" &
            integer'image(correlation_changes) &
            " changes_at_original_valid=" &
            integer'image(changes_at_original_valid) &
            " changes_at_delayed_valid=" &
            integer'image(changes_at_delayed_valid) &
            " changes_while_both_invalid=" &
            integer'image(changes_while_both_invalid) &
            " max_at_original_valid=" &
            integer'image(max_at_original_valid) &
            " max_at_delayed_valid=" &
            integer'image(max_at_delayed_valid)
            severity note;

        assert output_valid_samples > 0
            report "PSS0 vendor-IP emitted no valid samples"
            severity failure;
        assert correlation_changes > 0
            report "PSS0 vendor-IP correlation never changed"
            severity failure;
        finish;
        wait;
    end process;
end architecture;
