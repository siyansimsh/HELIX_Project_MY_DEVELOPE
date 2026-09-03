library ieee;
use ieee.std_logic_1164.all;
use std.env.all;

-- Deliberately independent of HELIX RTL.  It distinguishes an XSim run-phase
-- failure from a failure caused by an elaborated HELIX design.
entity xsim_smoke_tb is
end entity;

architecture test of xsim_smoke_tb is
begin
  process
  begin
    wait for 2 ns;
    report "PASS: XSim run-phase smoke test" severity note;
    finish;
  end process;
end architecture;
