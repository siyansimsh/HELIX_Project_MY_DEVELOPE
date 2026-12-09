-- LOW-bandwidth tracking. All inputs and outputs of this block are in the RX
-- RF domain. RF ticks, including ticks with no data, advance the slot clock.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity a2_tracker is
    port (
        clk, epoch_resetn, packet_resetn, rx_enable, tx_valid : in std_logic;
        enable : in std_logic;
        k_minus_one : in unsigned(1 downto 0);
        candidate, i_valid, q_valid, packet_idle : in std_logic;
        publish : out std_logic;
        state : out std_logic_vector(1 downto 0);
        streak : out unsigned(2 downto 0);
        cadence_fault : out std_logic;
        misses, losses, early, late : out unsigned(15 downto 0)
    );
end a2_tracker;

architecture rtl of a2_tracker is
    constant slot : natural := 123776;
    constant aperture : natural := 32;
    signal tracking, center_paired, bad_pair, have_hit, hit_late : std_logic := '0';
    signal phase, cooldown : unsigned(16 downto 0) := (others => '0');
    signal warm : unsigned(5 downto 0) := (others => '0');
    signal distance, best : unsigned(5 downto 0) := (others => '0');
    signal pair_count : unsigned(2 downto 0) := (others => '0');
    signal misses_in_row : unsigned(2 downto 0) := (others => '0');
    signal miss_total, loss_total, early_total, late_total : unsigned(15 downto 0) := (others => '0');
    signal pair_ok, hit_now, take_hit, hit_at_close, late_at_close, exact_at_close : std_logic;
    signal live, accepted, good_data, latest_fault, previous_gate : std_logic := '0';
begin
    live <= enable and rx_enable and packet_resetn and epoch_resetn and tx_valid;
    pair_ok <= i_valid and q_valid;
    hit_now <= candidate and pair_ok when phase <= aperture or phase >= slot-aperture else '0';
    distance <= to_unsigned(slot mod 64, 6) - phase(5 downto 0) when phase >= slot-aperture
                else phase(5 downto 0);
    take_hit <= '1' when hit_now='1' and (have_hit='0' or distance < best) else '0';
    hit_at_close <= hit_now or have_hit;
    late_at_close <= '1' when take_hit='1' else hit_late;
    exact_at_close <= '1' when have_hit='1' and best=0 else '0';
    -- Three intervening paired advances and the fourth on the close edge.
    good_data <= '1' when center_paired='1' and bad_pair='0' and pair_count=3
                          and pair_ok='1' and packet_idle='1' else '0';
    accepted <= '1' when live='1' and tracking='1' and phase=aperture
                         and good_data='1' and hit_at_close='1' else '0';
    publish <= accepted;
    state <= "00" when enable='0' else "10" when tracking='1' else
             "11" when packet_idle='0' else "01";
    streak <= misses_in_row;
    cadence_fault <= latest_fault;
    misses <= miss_total; losses <= loss_total; early <= early_total; late <= late_total;

    process(clk)
    begin
        if rising_edge(clk) then
            previous_gate <= tx_valid;
            if epoch_resetn='0' or tx_valid='0' or packet_resetn='0' then
                warm <= (others=>'0');
            elsif warm < aperture then
                warm <= warm+1;
            end if;
            -- A local packet reset may cancel a pending slot, but cannot
            -- turn a second PSS from an already published slot into a new one.
            if epoch_resetn='0' or tx_valid='0' then
                cooldown <= (others=>'0');
            elsif accepted='1' then
                cooldown <= to_unsigned(slot-aperture-1, cooldown'length);
            elsif cooldown/=0 then
                cooldown <= cooldown-1;
            end if;
            if epoch_resetn='0' then
                miss_total <= (others=>'0'); loss_total <= (others=>'0');
                early_total <= (others=>'0'); late_total <= (others=>'0');
                latest_fault <= '0';
            elsif previous_gate='0' and tx_valid='1' then
                latest_fault <= '0';
            end if;
            if live='0' then
                tracking <= '0'; center_paired <= '0'; bad_pair <= '0';
                have_hit <= '0'; misses_in_row <= (others=>'0');
                phase <= (others=>'0'); pair_count <= (others=>'0');
            elsif tracking='0' then
                if candidate='1' and pair_ok='1' and warm=aperture and cooldown=0 then
                    tracking <= '1'; phase <= to_unsigned(1,phase'length);
                    center_paired <= '1'; pair_count <= (others=>'0'); bad_pair <= '0';
                    have_hit <= '1'; best <= (others=>'0'); hit_late <= '0';
                end if;
            else
                if phase=slot-1 then phase <= (others=>'0'); else phase <= phase+1; end if;
                if take_hit='1' then
                    have_hit <= '1'; best <= distance;
                    if phase<=aperture and phase/=0 then hit_late <= '1'; else hit_late <= '0'; end if;
                end if;
                if phase=0 then
                    center_paired <= pair_ok; pair_count <= (others=>'0'); bad_pair <= '0';
                elsif phase<aperture then
                    if i_valid/=q_valid then bad_pair <= '1'; end if;
                    if pair_ok='1' and pair_count/=7 then pair_count <= pair_count+1; end if;
                elsif phase=aperture then
                    have_hit <= '0';
                    if good_data='0' then latest_fault <= '1'; end if;
                    if hit_at_close='0' then
                        miss_total <= miss_total+1;
                        if misses_in_row=resize(k_minus_one,misses_in_row'length) then
                            loss_total <= loss_total+1; tracking <= '0';
                            misses_in_row <= (others=>'0');
                        else
                            misses_in_row <= misses_in_row+1;
                        end if;
                    else
                        misses_in_row <= (others=>'0');
                        if exact_at_close='0' then
                            if late_at_close='1' then late_total <= late_total+1;
                            else early_total <= early_total+1; end if;
                        end if;
                    end if;
                end if;
            end if;
        end if;
    end process;
end rtl;
