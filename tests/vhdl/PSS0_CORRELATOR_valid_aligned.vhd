library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

-- Test-only copy of production PSS0_CORRELATOR.  The data path is unchanged.
-- Only data_out_valid is delayed by one additional clock so that it denotes
-- the corr_abs2 value produced by the three-register data path.
entity PSS0_CORRELATOR is
    port (
        clk : in std_logic;
        rst_n : in std_logic;
        data_in_i : in std_logic_vector(15 downto 0);
        data_in_q : in std_logic_vector(15 downto 0);
        data_valid_i : in std_logic;
        data_valid_q : in std_logic;
        data_out : out std_logic_vector(15 downto 0);
        data_out_valid : out std_logic
    );
end entity;

architecture test_valid_aligned of PSS0_CORRELATOR is
    constant OFF_MSB : integer := 7;
    type type_a128xWin_std is array (0 to 126) of
        std_logic_vector(15 downto 0);
    signal data_in_I_SR : type_a128xWin_std :=
        (others => (others => '0'));
    signal data_in_Q_SR : type_a128xWin_std :=
        (others => (others => '0'));
    signal data_in_I_del : std_logic_vector(15 downto 0) :=
        (others => '0');
    signal data_in_Q_del : std_logic_vector(15 downto 0) :=
        (others => '0');
    signal data_valid_i_del : std_logic;
    signal partA_I : std_logic_vector(39 downto 0);
    signal partA_Q : std_logic_vector(39 downto 0);
    signal partB_I : std_logic_vector(39 downto 0);
    signal partB_Q : std_logic_vector(39 downto 0);
    signal partA_I2 : std_logic_vector(15 downto 0);
    signal partA_Q2 : std_logic_vector(15 downto 0);
    signal partB_I2 : std_logic_vector(15 downto 0);
    signal partB_Q2 : std_logic_vector(15 downto 0);
    signal partA_valid_I : std_logic;
    signal partA_valid_Q : std_logic;
    signal partB_valid_I : std_logic;
    signal partB_valid_Q : std_logic;
    signal corr_i : std_logic_vector(15 downto 0) := (others => '0');
    signal corr_q : std_logic_vector(15 downto 0) := (others => '0');
    signal sq_i : signed(31 downto 0) := (others => '0');
    signal sq_q : signed(31 downto 0) := (others => '0');
    signal sq_valid : std_logic := '0';
    signal corr_abs2 : std_logic_vector(31 downto 0) := (others => '0');
    signal corr_abs2_valid : std_logic := '0';
    signal corr_abs2_valid_aligned : std_logic := '0';
begin
    process(clk)
    begin
        if rising_edge(clk) then
            if data_valid_i = '1' then
                data_in_I_SR(1 to 126) <= data_in_I_SR(0 to 125);
                data_in_I_SR(0) <= data_in_i;
                data_in_Q_SR(1 to 126) <= data_in_Q_SR(0 to 125);
                data_in_Q_SR(0) <= data_in_q;
                data_in_I_del <= data_in_I_SR(126);
                data_in_Q_del <= data_in_Q_SR(126);
            end if;
        end if;
    end process;

    data_valid_i_del <= data_valid_i;

    part_a : entity work.PSS0_A
        port map (
            clk => clk,
            rst_n => rst_n,
            data_in_i => data_in_i,
            data_in_q => data_in_q,
            data_valid_i => data_valid_i,
            data_valid_q => data_valid_q,
            data_out_i => partA_I,
            data_out_valid_i => partA_valid_I,
            data_out_q => partA_Q,
            data_out_valid_q => partA_valid_Q
        );

    partA_I2 <= partA_I(partA_I'high - OFF_MSB downto
        partA_I'high - OFF_MSB - 15);
    partA_Q2 <= partA_Q(partA_Q'high - OFF_MSB downto
        partA_Q'high - OFF_MSB - 15);

    part_b : entity work.PSS0_B
        port map (
            clk => clk,
            rst_n => rst_n,
            data_in_i => data_in_I_del,
            data_in_q => data_in_Q_del,
            data_valid_i => data_valid_i_del,
            data_valid_q => data_valid_i_del,
            data_out_i => partB_I,
            data_out_valid_i => partB_valid_I,
            data_out_q => partB_Q,
            data_out_valid_q => partB_valid_Q
        );

    partB_I2 <= partB_I(partB_I'high - OFF_MSB downto
        partB_I'high - OFF_MSB - 15);
    partB_Q2 <= partB_Q(partB_Q'high - OFF_MSB downto
        partB_Q'high - OFF_MSB - 15);

    process(clk)
    begin
        if rising_edge(clk) then
            corr_i <= std_logic_vector(signed(partA_I2) + signed(partB_I2));
            corr_q <= std_logic_vector(signed(partA_Q2) + signed(partB_Q2));
        end if;
    end process;

    process(clk)
    begin
        if rising_edge(clk) then
            sq_i <= signed(corr_i) * signed(corr_i);
            sq_q <= signed(corr_q) * signed(corr_q);
            corr_abs2 <= std_logic_vector(sq_i + sq_q);
            sq_valid <= partB_valid_I;
            corr_abs2_valid <= sq_valid;
            corr_abs2_valid_aligned <= corr_abs2_valid;
        end if;
    end process;

    data_out <= corr_abs2(31 downto 16);
    data_out_valid <= corr_abs2_valid_aligned;
end architecture;
