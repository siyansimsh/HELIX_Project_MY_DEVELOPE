-- Use the already-routed SSB R0[13:0] and R1[5:0] synchronizer lanes. The
-- address/payload are source-held, with the return credit carried by the
-- original RF-to-AXI loss snapshot channel. Legacy CSR readback stays local.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity a2_config_source is
    port (clk, resetn, offer, accept, credit, credit_sample : in std_logic;
          word_addr : in std_logic_vector(9 downto 0);
          strobes : in std_logic_vector(3 downto 0);
          wdata, r0, r1 : in std_logic_vector(31 downto 0);
          cfg : in std_logic_vector(2 downto 0);
          ready : out std_logic;
          carrier : out std_logic_vector(19 downto 0));
end;

architecture rtl of a2_config_source is
    type phase_t is (reset_wait, reset_drain, reset_prepare, available, prepared, sent, returning);
    signal phase : phase_t := reset_wait;
    signal request : std_logic := '0';
    signal tag : std_logic_vector(1 downto 0) := "11";
    signal payload : std_logic_vector(16 downto 0) := (others=>'0');
begin
    ready <= '1' when phase=available else '0';
    carrier <= request & tag & payload;
    process(clk)
        variable merged : std_logic_vector(31 downto 0);
    begin
        if rising_edge(clk) then
            if resetn='0' then
                phase <= reset_wait; request <= '0'; tag <= "11"; payload <= (others=>'0');
            else
                case phase is
                    when reset_wait =>
                        -- Discard the first report after reset. It may already
                        -- have been in flight when a previous request vanished.
                        if credit_sample='1' then phase <= reset_drain; end if;
                    when reset_drain =>
                        if credit_sample='1' and credit='0' then phase <= reset_prepare; end if;
                    when reset_prepare =>
                        request <= '1'; phase <= sent;
                    when available =>
                        if offer='1' then
                            if unsigned(word_addr)=0 then merged:=r0; tag<="00";
                            elsif unsigned(word_addr)=1 then merged:=r1; tag<="01";
                            else merged:=(others=>'0'); merged(2 downto 0):=cfg; tag<="10"; end if;
                            for lane in 0 to 3 loop
                                if strobes(lane)='1' then
                                    merged(8*lane+7 downto 8*lane):=wdata(8*lane+7 downto 8*lane);
                                end if;
                            end loop;
                            payload <= merged(16 downto 0);
                            phase <= prepared;
                        end if;
                    when prepared =>
                        if accept='1' then request<='1'; phase<=sent; end if;
                    when sent =>
                        if credit='1' then request<='0'; phase<=returning; end if;
                    when returning =>
                        if credit='0' then phase<=available; end if;
                end case;
            end if;
        end if;
    end process;
end;

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity a2_config_sink is
    port (clk, tx_valid, packet_idle : in std_logic;
          carrier : in std_logic_vector(19 downto 0);
          credit : out std_logic;
          delay_rf : out std_logic_vector(13 downto 0);
          profile_rf : out std_logic_vector(16 downto 0);
          applied_cfg : out std_logic_vector(2 downto 0));
end;

architecture rtl of a2_config_sink is
    signal r0 : std_logic_vector(13 downto 0) := (others=>'0');
    signal r1 : std_logic_vector(16 downto 0) := (others=>'0');
    signal requested, active : std_logic_vector(2 downto 0) := "010";
    signal accepted : std_logic := '0';
    signal take : std_logic;
begin
    take <= carrier(19) and not accepted;
    -- Write-through on the second synchronizer output (same legacy RF edge);
    -- retain the last accepted value when another register is addressed.
    delay_rf <= carrier(13 downto 0) when take='1' and carrier(18 downto 17)="00" else
                (others=>'0') when take='1' and carrier(18 downto 17)="11" else r0;
    profile_rf <= carrier(16 downto 0) when take='1' and carrier(18 downto 17)="01" else
                  (others=>'0') when take='1' and carrier(18 downto 17)="11" else r1;
    credit <= accepted;
    applied_cfg <= active;
    process(clk)
    begin
        if rising_edge(clk) then
            if carrier(19)='0' then accepted<='0';
            elsif take='1' then
                accepted<='1';
                case carrier(18 downto 17) is
                    when "00" => r0<=carrier(13 downto 0);
                    when "01" => r1<=carrier(16 downto 0);
                    when "10" => requested<=carrier(2 downto 0);
                    when others => r0<=(others=>'0');r1<=(others=>'0');requested<="010";
                end case;
            end if;
            if tx_valid='0' and packet_idle='1' then
                active <= requested;
                -- Only the profiled LOW slot supports four additional RAM
                -- words and a 123776-tick cadence. Avoid 14-bit address wrap.
                if r1/=std_logic_vector(to_unsigned(30945,17)) or unsigned(r0)>16379 then
                    active(0)<='0';
                end if;
            end if;
        end if;
    end process;
end;
