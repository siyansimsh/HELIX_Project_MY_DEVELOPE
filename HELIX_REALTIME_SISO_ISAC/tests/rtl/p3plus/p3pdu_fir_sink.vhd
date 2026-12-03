-- Test-only substitute for each FIR input. Drive both lanes with identical
-- stalls so the production lockstep I/Q interface sees real AXI transfers.
library ieee;
use ieee.std_logic_1164.all;
entity FIR_UPSAMPLE_X8 is
  port(aclk, s_axis_data_tvalid : in std_logic;
       s_axis_data_tready : out std_logic;
       s_axis_data_tdata : in std_logic_vector(15 downto 0);
       m_axis_data_tvalid : out std_logic;
       m_axis_data_tready : in std_logic;
       m_axis_data_tdata : out std_logic_vector(47 downto 0));
end entity;
architecture bench of FIR_UPSAMPLE_X8 is
  signal cycle : natural := 0;
begin
  process(aclk) begin
    if rising_edge(aclk) then cycle <= cycle+1; end if;
  end process;
  s_axis_data_tready <= '0' when cycle mod 193 < 33 or cycle mod 17 = 3 or
                                (cycle mod 193 < 105 and cycle mod 2 = 0) else '1';
  m_axis_data_tvalid <= '0';
  m_axis_data_tdata <= (others => '0');
end architecture;
