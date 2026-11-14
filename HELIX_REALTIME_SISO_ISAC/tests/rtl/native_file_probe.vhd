library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.textio.all;
entity native_file_probe is
 port(serial : in std_logic_vector(31 downto 0);
      ready_serial : out std_logic_vector(31 downto 0) := (others=>'0');
      stopping : out std_logic := '0');
end entity;
architecture simulation of native_file_probe is
 impure function present(name:string) return boolean is
  file f:text;variable status:file_open_status;
 begin file_open(status,f,name,read_mode);if status=open_ok then file_close(f);return true;end if;return false;end function;
 function six(n:natural) return string is
  variable result:string(1 to 6);variable value:natural:=n;
 begin assert n<1000000 severity failure;for i in 6 downto 1 loop result(i):=character'val(character'pos('0')+value mod 10);value:=value/10;end loop;return result;end function;
begin
 process begin loop
  if present("BRIDGE_EXIT") then stopping<='1';wait;end if;
  wait for 10 us;
 end loop;end process;
 process variable n:natural;begin loop
  wait on serial;n:=to_integer(unsigned(serial));
  if n>0 then loop
   if present("WE_REQ_0_"&six(n)&".hex") then ready_serial<=serial;exit;end if;
   wait for 1 us;
  end loop;end if;
 end loop;end process;
end architecture;
