-- Test-only FIR Compiler replacements for the BW-low PSS behavioral audit.
--
-- These models consume the coefficient MIFs checked into the SSB IP source
-- tree and preserve the signed, full-precision integer arithmetic used by
-- the production FIR Compiler instances.  They intentionally model only the
-- AXI-stream ports exercised by PSS_DETECTION_TOP; they are not synthesis
-- sources and must never be added to the production IP.

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.textio.all;
use ieee.std_logic_textio.all;

entity axis_fir_model is
    generic (
        COEFFICIENT_FILE    : string;
        NUMBER_OF_TAPS      : positive;
        PIPELINE_CLOCKS     : positive;
        HALFBAND_COMPRESSED : boolean := false
    );
    port (
        aclk               : in  std_logic;
        s_axis_data_tvalid : in  std_logic;
        s_axis_data_tready : out std_logic;
        s_axis_data_tdata  : in  std_logic_vector(15 downto 0);
        m_axis_data_tvalid : out std_logic;
        m_axis_data_tdata  : out std_logic_vector(39 downto 0)
    );
end entity;

architecture behavioral of axis_fir_model is
    type coefficient_array is array (natural range <>) of signed(15 downto 0);
    type sample_array is array (natural range <>) of signed(15 downto 0);
    type accumulator_array is array (natural range <>) of signed(63 downto 0);

    impure function load_coefficients return coefficient_array is
        file coefficient_stream : text open read_mode is COEFFICIENT_FILE;
        variable source_line : line;
        variable source_word : std_logic_vector(31 downto 0);
        variable result : coefficient_array(0 to NUMBER_OF_TAPS - 1) :=
            (others => (others => '0'));
    begin
        if HALFBAND_COMPRESSED then
            assert NUMBER_OF_TAPS = 127
                report "compressed PSS prefilter model requires 127 taps"
                severity failure;
            -- FIR Compiler stores the 32 unique even-index coefficients,
            -- followed by the tap-63 centre coefficient.
            for coefficient_index in 0 to 31 loop
                readline(coefficient_stream, source_line);
                hread(source_line, source_word);
                result(2 * coefficient_index) :=
                    signed(source_word(15 downto 0));
                result(NUMBER_OF_TAPS - 1 - 2 * coefficient_index) :=
                    signed(source_word(15 downto 0));
            end loop;
            readline(coefficient_stream, source_line);
            hread(source_line, source_word);
            result(63) := signed(source_word(15 downto 0));
        else
            for coefficient_index in 0 to NUMBER_OF_TAPS - 1 loop
                readline(coefficient_stream, source_line);
                hread(source_line, source_word);
                result(coefficient_index) :=
                    signed(source_word(15 downto 0));
            end loop;
        end if;
        return result;
    end function;

    constant coefficients : coefficient_array(0 to NUMBER_OF_TAPS - 1) :=
        load_coefficients;
    signal samples : sample_array(0 to NUMBER_OF_TAPS - 1) :=
        (others => (others => '0'));
    signal accumulator_pipeline : accumulator_array(0 to PIPELINE_CLOCKS - 1) :=
        (others => (others => '0'));
    signal valid_pipeline : std_logic_vector(0 to PIPELINE_CLOCKS - 1) :=
        (others => '0');
begin
    s_axis_data_tready <= '1';
    m_axis_data_tvalid <= valid_pipeline(PIPELINE_CLOCKS - 1);
    m_axis_data_tdata <=
        std_logic_vector(resize(
            accumulator_pipeline(PIPELINE_CLOCKS - 1),
            m_axis_data_tdata'length));

    process(aclk)
        variable accumulated_value : signed(63 downto 0);
        variable product_value : signed(31 downto 0);
        variable current_sample : signed(15 downto 0);
    begin
        if rising_edge(aclk) then
            for pipeline_index in PIPELINE_CLOCKS - 1 downto 1 loop
                accumulator_pipeline(pipeline_index) <=
                    accumulator_pipeline(pipeline_index - 1);
                valid_pipeline(pipeline_index) <=
                    valid_pipeline(pipeline_index - 1);
            end loop;

            valid_pipeline(0) <= s_axis_data_tvalid;
            if s_axis_data_tvalid = '1' then
                current_sample := signed(s_axis_data_tdata);
                product_value := current_sample * coefficients(0);
                accumulated_value := resize(product_value, 64);
                for tap_index in 1 to NUMBER_OF_TAPS - 1 loop
                    product_value := samples(tap_index - 1) *
                        coefficients(tap_index);
                    accumulated_value := accumulated_value +
                        resize(product_value, 64);
                end loop;
                accumulator_pipeline(0) <= accumulated_value;

                for tap_index in NUMBER_OF_TAPS - 1 downto 1 loop
                    samples(tap_index) <= samples(tap_index - 1);
                end loop;
                samples(0) <= current_sample;
            else
                accumulator_pipeline(0) <= (others => '0');
            end if;
        end if;
    end process;
end architecture;

library ieee;
use ieee.std_logic_1164.all;

entity PSSPrefilter is
    port (
        aclk               : in  std_logic;
        s_axis_data_tvalid : in  std_logic;
        s_axis_data_tready : out std_logic;
        s_axis_data_tdata  : in  std_logic_vector(15 downto 0);
        m_axis_data_tvalid : out std_logic;
        m_axis_data_tdata  : out std_logic_vector(39 downto 0)
    );
end entity;

architecture test_model of PSSPrefilter is
begin
    model : entity work.axis_fir_model
        generic map (
            COEFFICIENT_FILE => "PSSPrefilter.mif",
            NUMBER_OF_TAPS => 127,
            PIPELINE_CLOCKS => 18,
            HALFBAND_COMPRESSED => true
        )
        port map (
            aclk => aclk,
            s_axis_data_tvalid => s_axis_data_tvalid,
            s_axis_data_tready => s_axis_data_tready,
            s_axis_data_tdata => s_axis_data_tdata,
            m_axis_data_tvalid => m_axis_data_tvalid,
            m_axis_data_tdata => m_axis_data_tdata
        );
end architecture;

library ieee;
use ieee.std_logic_1164.all;

entity PSS0_A_DIFF is
    port (
        aclk               : in  std_logic;
        s_axis_data_tvalid : in  std_logic;
        s_axis_data_tready : out std_logic;
        s_axis_data_tdata  : in  std_logic_vector(15 downto 0);
        m_axis_data_tvalid : out std_logic;
        m_axis_data_tdata  : out std_logic_vector(39 downto 0)
    );
end entity;

architecture test_model of PSS0_A_DIFF is
begin
    model : entity work.axis_fir_model
        generic map (
            COEFFICIENT_FILE => "PSS0_A_DIFF.mif",
            NUMBER_OF_TAPS => 128,
            PIPELINE_CLOCKS => 41
        )
        port map (aclk, s_axis_data_tvalid, s_axis_data_tready,
            s_axis_data_tdata, m_axis_data_tvalid, m_axis_data_tdata);
end architecture;

library ieee;
use ieee.std_logic_1164.all;

entity PSS0_A_IMAG2 is
    port (
        aclk               : in  std_logic;
        s_axis_data_tvalid : in  std_logic;
        s_axis_data_tready : out std_logic;
        s_axis_data_tdata  : in  std_logic_vector(15 downto 0);
        m_axis_data_tvalid : out std_logic;
        m_axis_data_tdata  : out std_logic_vector(39 downto 0)
    );
end entity;

architecture test_model of PSS0_A_IMAG2 is
begin
    model : entity work.axis_fir_model
        generic map (
            COEFFICIENT_FILE => "PSS0_A_IMAG2.mif",
            NUMBER_OF_TAPS => 128,
            PIPELINE_CLOCKS => 41
        )
        port map (aclk, s_axis_data_tvalid, s_axis_data_tready,
            s_axis_data_tdata, m_axis_data_tvalid, m_axis_data_tdata);
end architecture;

library ieee;
use ieee.std_logic_1164.all;

entity PSS0_A_ADD is
    port (
        aclk               : in  std_logic;
        s_axis_data_tvalid : in  std_logic;
        s_axis_data_tready : out std_logic;
        s_axis_data_tdata  : in  std_logic_vector(15 downto 0);
        m_axis_data_tvalid : out std_logic;
        m_axis_data_tdata  : out std_logic_vector(39 downto 0)
    );
end entity;

architecture test_model of PSS0_A_ADD is
begin
    model : entity work.axis_fir_model
        generic map (
            COEFFICIENT_FILE => "PSS0_A_ADD.mif",
            NUMBER_OF_TAPS => 128,
            PIPELINE_CLOCKS => 41
        )
        port map (aclk, s_axis_data_tvalid, s_axis_data_tready,
            s_axis_data_tdata, m_axis_data_tvalid, m_axis_data_tdata);
end architecture;

library ieee;
use ieee.std_logic_1164.all;

entity PSS0_B_DIFF is
    port (
        aclk               : in  std_logic;
        s_axis_data_tvalid : in  std_logic;
        s_axis_data_tready : out std_logic;
        s_axis_data_tdata  : in  std_logic_vector(15 downto 0);
        m_axis_data_tvalid : out std_logic;
        m_axis_data_tdata  : out std_logic_vector(39 downto 0)
    );
end entity;

architecture test_model of PSS0_B_DIFF is
begin
    model : entity work.axis_fir_model
        generic map (
            COEFFICIENT_FILE => "PSS0_B_DIFF.mif",
            NUMBER_OF_TAPS => 128,
            PIPELINE_CLOCKS => 41
        )
        port map (aclk, s_axis_data_tvalid, s_axis_data_tready,
            s_axis_data_tdata, m_axis_data_tvalid, m_axis_data_tdata);
end architecture;

library ieee;
use ieee.std_logic_1164.all;

entity PSS0_B_IMAG is
    port (
        aclk               : in  std_logic;
        s_axis_data_tvalid : in  std_logic;
        s_axis_data_tready : out std_logic;
        s_axis_data_tdata  : in  std_logic_vector(15 downto 0);
        m_axis_data_tvalid : out std_logic;
        m_axis_data_tdata  : out std_logic_vector(39 downto 0)
    );
end entity;

architecture test_model of PSS0_B_IMAG is
begin
    model : entity work.axis_fir_model
        generic map (
            COEFFICIENT_FILE => "PSS0_B_IMAG.mif",
            NUMBER_OF_TAPS => 128,
            PIPELINE_CLOCKS => 41
        )
        port map (aclk, s_axis_data_tvalid, s_axis_data_tready,
            s_axis_data_tdata, m_axis_data_tvalid, m_axis_data_tdata);
end architecture;

library ieee;
use ieee.std_logic_1164.all;

entity PSS0_B_ADD is
    port (
        aclk               : in  std_logic;
        s_axis_data_tvalid : in  std_logic;
        s_axis_data_tready : out std_logic;
        s_axis_data_tdata  : in  std_logic_vector(15 downto 0);
        m_axis_data_tvalid : out std_logic;
        m_axis_data_tdata  : out std_logic_vector(39 downto 0)
    );
end entity;

architecture test_model of PSS0_B_ADD is
begin
    model : entity work.axis_fir_model
        generic map (
            COEFFICIENT_FILE => "PSS0_B_ADD.mif",
            NUMBER_OF_TAPS => 128,
            PIPELINE_CLOCKS => 41
        )
        port map (aclk, s_axis_data_tvalid, s_axis_data_tready,
            s_axis_data_tdata, m_axis_data_tvalid, m_axis_data_tdata);
end architecture;
