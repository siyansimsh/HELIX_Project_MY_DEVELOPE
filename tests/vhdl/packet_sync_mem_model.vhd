library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

-- Behavioral, simulation-only replacement for PACKET_SYNC_MEM.
--
-- The checked-in XCI is a 16,384 x 64 simple dual-port RAM with one-cycle
-- registered Port-B output.  Keeping this small model outside fpga/ avoids
-- mutating or upgrading the production 2022.2 IP while preserving the
-- packet_sync timing contract exercised by the host-only testbench.
entity PACKET_SYNC_MEM is
    port (
        clka : in std_logic;
        ena : in std_logic;
        wea : in std_logic_vector(0 downto 0);
        addra : in std_logic_vector(13 downto 0);
        dina : in std_logic_vector(63 downto 0);
        clkb : in std_logic;
        enb : in std_logic;
        addrb : in std_logic_vector(13 downto 0);
        doutb : out std_logic_vector(63 downto 0)
    );
end entity;

architecture test_model of PACKET_SYNC_MEM is
    type memory_type is array (0 to 16383) of
        std_logic_vector(63 downto 0);
    -- Leave the array uninitialized, matching the production BRAM.  The
    -- repeated-slot test deliberately ignores the first acquisition until
    -- the complete ring history has been written.
    signal memory : memory_type;
    signal read_data : std_logic_vector(63 downto 0) :=
        (others => '0');
begin
    doutb <= read_data;

    write_port : process(clka)
    begin
        if rising_edge(clka) then
            if ena = '1' and wea(0) = '1' then
                memory(to_integer(unsigned(addra))) <= dina;
            end if;
        end if;
    end process;

    read_port : process(clkb)
    begin
        if rising_edge(clkb) then
            if enb = '1' then
                read_data <= memory(to_integer(unsigned(addrb)));
            end if;
        end if;
    end process;
end architecture;
