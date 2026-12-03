library ieee;
use ieee.std_logic_1164.all;
use work.HBF_x8_pkg.all;
entity agc_front is
    port (clk,rst: in std_logic; i,q: in std_logic_vector(31 downto 0);
          fi,fq: out std_logic_vector(15 downto 0); fv: out std_logic;
          wi,wq: out std_logic_vector(31 downto 0); wv: out std_logic);
end entity;
architecture sim of agc_front is
    signal ri,rq: vector_of_std_logic_vector16(0 to 1);
    signal a,b: std_logic_vector(15 downto 0);
    signal v: std_logic;
begin
    ri(0)<=i(15 downto 0); ri(1)<=i(31 downto 16);
    rq(0)<=q(15 downto 0); rq(1)<=q(31 downto 16);
    h: entity work.HBF_x8 port map(clk,rst,'1',ri,rq,'1',open,a,b,v);
    fi<=a; fq<=b; fv<=v;
    -- LOW branch of FILTER_DS_x8_v3_v1_0, same registered two-lane repacker.
    process(clk)
        variable high_half: boolean:=false;
    begin
        if rising_edge(clk) then
            wv<='0';
            if rst='1' then
                high_half:=false; wi<=(others=>'0'); wq<=(others=>'0');
            elsif v='1' then
                if high_half then
                    wi(31 downto 16)<=a; wq(31 downto 16)<=b; wv<='1';
                else
                    wi(15 downto 0)<=a; wq(15 downto 0)<=b;
                end if;
                high_half:=not high_half;
            end if;
        end if;
    end process;
end architecture;
