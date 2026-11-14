-- Simulation-only, read-only IPC existence probe. file_open status avoids
-- emitting a simulator warning for each ordinary not-yet-published request.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.textio.all;

entity request_file_probe is
 generic(ID : integer := 0);
 port(serial : in std_logic_vector(31 downto 0);
      ready_serial : out std_logic_vector(31 downto 0) := (others => '0');
      stopping : out std_logic := '0');
end entity;

architecture simulation of request_file_probe is
 impure function present(name : string) return boolean is
  file f : text;
  variable status : file_open_status;
 begin
  file_open(status,f,name,read_mode);
  if status=open_ok then file_close(f);return true;end if;
  return false;
 end function;
 function six_digits(n : natural) return string is
  variable result : string(1 to 6);
  variable value : natural := n;
 begin
  assert n<1000000 report "IPC serial exceeds filename contract" severity failure;
  for i in 6 downto 1 loop
   result(i):=character'val(character'pos('0')+value mod 10);value:=value/10;
  end loop;
  return result;
 end function;
begin
 process
  variable n : natural;
 begin
  loop
   wait on serial;
   n:=to_integer(unsigned(serial));
   if n>0 then
    loop
     if present("BRIDGE_EXIT") then stopping<='1';wait;end if;
     if present("WE_REQ_" & integer'image(ID) & "_" & six_digits(n) & ".hex") then
      ready_serial<=serial;exit;
     end if;
     wait for 1 us;
    end loop;
   end if;
  end loop;
 end process;
end architecture;
