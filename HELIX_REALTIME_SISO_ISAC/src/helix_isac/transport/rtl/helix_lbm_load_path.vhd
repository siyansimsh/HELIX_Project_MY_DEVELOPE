-- Candidate DMA1 load/loop path. Original DATA_MEM/mux logic is retained in
-- renamed copies, with unique generated IPs (store depth8192, CDC depth16).
-- Gate READY and VALID by the same synchronized LOAD/reset condition. The
-- raw GPIO pins and independent model clocks are not hardware attestation.
library ieee;
use ieee.std_logic_1164.all;
entity helix_lbm_load_path is
 port(
  dma_clk,loop_clk,dma_resetn,loop_resetn : in std_logic;
  gpio : in std_logic_vector(94 downto 0);
  s_data : in std_logic_vector(255 downto 0);
  s_keep : in std_logic_vector(31 downto 0);
  s_last,s_valid : in std_logic;s_ready : out std_logic;
  m_data : out std_logic_vector(255 downto 0);
  m_keep : out std_logic_vector(31 downto 0);
  m_last,m_valid : out std_logic;m_ready : in std_logic;
  load_sync,loop_sync,start_sync,dma_run_resetn,loop_run_resetn : out std_logic
 );
end entity;
architecture rtl of helix_lbm_load_path is
 signal ld,lp,st,dr,lr,mr,mv,sr,ml : std_logic;
 signal md : std_logic_vector(255 downto 0);signal mk : std_logic_vector(31 downto 0);
begin
 r0:entity work.helix_lbm_bit_sync generic map(2,'0') port map(dma_clk,not gpio(5),dr);
 r1:entity work.helix_lbm_bit_sync generic map(2,'0') port map(loop_clk,not gpio(5),lr);
 l0:entity work.helix_lbm_bit_sync generic map(2,'0') port map(dma_clk,gpio(3),ld);
 l1:entity work.helix_lbm_bit_sync generic map(2,'0') port map(loop_clk,gpio(4),lp);
 l2:entity work.helix_lbm_bit_sync generic map(2,'0') port map(loop_clk,gpio(2),st);
 s_ready<=sr and ld and dr and dma_resetn;
 mr<=m_ready and st and lr and loop_resetn;
 m_valid<=mv and st and lr and loop_resetn;m_data<=md;m_keep<=mk;m_last<=ml;
 load_sync<=ld;loop_sync<=lp;start_sync<=st;
 dma_run_resetn<=dr and dma_resetn;loop_run_resetn<=lr and loop_resetn;
 memory:entity work.helix_lbm_mem port map(
  CLK220=>loop_clk,RST220_N=>lr and loop_resetn,
  S00_AXIS_0_tdata=>s_data,S00_AXIS_0_tkeep=>s_keep,S00_AXIS_0_tlast=>s_last,
  S00_AXIS_0_tvalid=>s_valid and ld and dr and dma_resetn,S00_AXIS_0_tready=>sr,
  S00_AXIS_0_aclk=>dma_clk,S00_axis_0_aresetn=>dr and dma_resetn,
  ic_LOAD_DATA=>lp,M00_AXIS_0_tdata=>md,M00_AXIS_0_tkeep=>mk,M00_AXIS_0_tlast=>ml,
  M00_AXIS_0_tvalid=>mv,M00_AXIS_0_tready=>mr);
end architecture;
