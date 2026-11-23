library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity FIFO_SYM_OFFSET is
  port (clk, srst : in std_logic; din : in std_logic_vector(31 downto 0);
        wr_en, rd_en : in std_logic; dout : out std_logic_vector(31 downto 0);
        full, empty, wr_rst_busy, rd_rst_busy : out std_logic);
end entity;

architecture behavioral of FIFO_SYM_OFFSET is
  type mem_t is array (0 to 511) of std_logic_vector(31 downto 0);
  signal mem : mem_t := (others => (others => '0'));
  signal wp, rp : integer range 0 to 511 := 0;
  signal used : integer range 0 to 512 := 0;
  signal q : std_logic_vector(31 downto 0) := (others => '0');
begin
  dout <= q; full <= '1' when used = 512 else '0'; empty <= '1' when used = 0 else '0';
  wr_rst_busy <= '0'; rd_rst_busy <= '0';
  process(clk)
    variable next_used : integer range 0 to 512;
  begin
    if rising_edge(clk) then
      if srst = '1' then wp <= 0; rp <= 0; used <= 0; q <= (others => '0');
      else
        next_used := used;
        if wr_en = '1' and used < 512 then
          mem(wp) <= din; wp <= (wp + 1) mod 512; next_used := next_used + 1;
        end if;
        if rd_en = '1' and used > 0 then
          q <= mem(rp); rp <= (rp + 1) mod 512; next_used := next_used - 1;
        end if;
        used <= next_used;
      end if;
    end if;
  end process;
end architecture;

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity FFT_SHIFT_FIFO is
  port (clk, srst : in std_logic; din : in std_logic_vector(31 downto 0);
        wr_en, rd_en : in std_logic; dout : out std_logic_vector(31 downto 0);
        full, empty, wr_rst_busy, rd_rst_busy : out std_logic);
end entity;

architecture behavioral of FFT_SHIFT_FIFO is
  type mem_t is array (0 to 1023) of std_logic_vector(31 downto 0);
  signal mem : mem_t := (others => (others => '0'));
  signal wp, rp : integer range 0 to 1023 := 0;
  signal used : integer range 0 to 1024 := 0;
  signal q : std_logic_vector(31 downto 0) := (others => '0');
begin
  dout <= q; full <= '1' when used = 1024 else '0'; empty <= '1' when used = 0 else '0';
  wr_rst_busy <= '0'; rd_rst_busy <= '0';
  process(clk)
    variable next_used : integer range 0 to 1024;
  begin
    if rising_edge(clk) then
      if srst = '1' then wp <= 0; rp <= 0; used <= 0; q <= (others => '0');
      else
        next_used := used;
        if wr_en = '1' and used < 1024 then
          mem(wp) <= din; wp <= (wp + 1) mod 1024; next_used := next_used + 1;
        end if;
        if rd_en = '1' and used > 0 then
          q <= mem(rp); rp <= (rp + 1) mod 1024; next_used := next_used - 1;
        end if;
        used <= next_used;
      end if;
    end if;
  end process;
end architecture;
