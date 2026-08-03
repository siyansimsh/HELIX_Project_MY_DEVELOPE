library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

-- Test-only copy of the production comparator.  The logic and signed
-- comparisons are unchanged; only explicit zero power-up values are added
-- so behavioral simulation matches the FPGA register INIT=0 assumption.
entity PSS_TH_COMPARE is
    port (
        clk : in std_logic;
        rst_n : in std_logic;
        PSS_in : in std_logic_vector(15 downto 0);
        PSS_valid_in : in std_logic;
        TH_in : in std_logic_vector(15 downto 0);
        TH_valid_in : in std_logic;
        PSS_out : out std_logic_vector(15 downto 0);
        TH_out : out std_logic;
        TH_ind_out : out std_logic_vector(1 downto 0);
        PSS_valid : out std_logic
    );
end entity;

architecture test_powerup_initialized of PSS_TH_COMPARE is
    constant ONE : std_logic_vector(31 downto 0) := x"00000001";
    signal b0_PSS0 : std_logic_vector(15 downto 0) := (others => '0');
    signal b0_TH : std_logic_vector(15 downto 0) := (others => '0');
    signal b0_valid : std_logic := '0';
    signal b1_valid : std_logic := '0';
    signal b1_exceed_bit : std_logic;
    signal b1_exceed_bit_last : std_logic;
    signal b1_exceed : std_logic_vector(4 downto 0) := (others => '0');
    signal b1_PSS0 : std_logic_vector(15 downto 0) := (others => '0');
    signal b2_MAX : std_logic_vector(15 downto 0) :=
        std_logic_vector(to_signed(-32768, 16));
    signal b2_MAX_ind : signed(1 downto 0) := (others => '0');
    signal b2_exceed_bit_last : std_logic := '0';
    signal b2_PSS0 : std_logic_vector(15 downto 0) := (others => '0');
    signal b2_valid : std_logic := '0';
begin
    process(clk)
    begin
        if rising_edge(clk) then
            if TH_valid_in = '1' then
                b0_TH <= TH_in;
            end if;
            b0_PSS0 <= PSS_in;
            b0_valid <= PSS_valid_in;
        end if;
    end process;

    process(clk)
    begin
        if rising_edge(clk) then
            if b0_valid = '1' then
                if signed(b0_PSS0) >
                        resize(signed(b0_TH), b0_PSS0'length) and
                        b1_exceed_bit = '0' then
                    b1_exceed <= b1_exceed(3 downto 0) & '1';
                else
                    b1_exceed <= b1_exceed(3 downto 0) & '0';
                end if;
            end if;
            b1_valid <= b0_valid;
            b1_PSS0 <= b0_PSS0;
        end if;
    end process;

    b1_exceed_bit <= '1' when b1_exceed /= "00000" else '0';
    b1_exceed_bit_last <= '1' when b1_exceed = "10000" else '0';

    process(clk)
        variable b2_count_var : signed(1 downto 0) := (others => '0');
    begin
        if rising_edge(clk) then
            if b1_valid = '1' then
                if b1_exceed_bit = '1' then
                    if signed(b2_MAX) < signed(b1_PSS0) then
                        b2_MAX <= b1_PSS0;
                        b2_MAX_ind <= b2_count_var;
                    end if;
                    b2_count_var := b2_count_var + signed(ONE(1 downto 0));
                else
                    b2_MAX <= std_logic_vector(to_signed(-32768, 16));
                    b2_count_var := (others => '0');
                end if;
            end if;
            b2_PSS0 <= b1_PSS0;
            b2_valid <= b1_valid;
            b2_exceed_bit_last <= b1_exceed_bit_last;
        end if;
    end process;

    PSS_out <= b2_PSS0;
    TH_out <= b2_exceed_bit_last;
    TH_ind_out <= std_logic_vector(b2_MAX_ind);
    PSS_valid <= b2_valid;
end architecture;
