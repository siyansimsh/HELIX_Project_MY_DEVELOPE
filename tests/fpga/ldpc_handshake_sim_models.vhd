library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity FIFO_deinterleaving is
  port (
    clk         : in  std_logic;
    srst        : in  std_logic;
    din         : in  std_logic_vector(15 downto 0);
    wr_en       : in  std_logic;
    rd_en       : in  std_logic;
    dout        : out std_logic_vector(127 downto 0);
    full        : out std_logic;
    empty       : out std_logic;
    valid       : out std_logic;
    wr_rst_busy : out std_logic;
    rd_rst_busy : out std_logic
  );
end entity;

architecture handshake_model of FIFO_deinterleaving is
  signal source_valid : std_logic := '0';
  signal sequence_count : unsigned(15 downto 0) := (others => '0');
begin
  process(clk)
  begin
    if rising_edge(clk) then
      if srst = '1' then
        source_valid <= '0';
        sequence_count <= (others => '0');
      else
        source_valid <= '1';
        if rd_en = '1' and source_valid = '1' then
          sequence_count <= sequence_count + 1;
        end if;
      end if;
    end if;
  end process;

  lanes : for lane in 0 to 7 generate
    dout(16 * (lane + 1) - 1 downto 16 * lane) <=
      std_logic_vector(sequence_count + to_unsigned(lane, 16));
  end generate;
  full <= '0';
  empty <= not source_valid;
  valid <= source_valid;
  wr_rst_busy <= '0';
  rd_rst_busy <= '0';
end architecture;

library ieee;
use ieee.std_logic_1164.all;

entity axis_register_slice_0 is
  port (
    aclk          : in  std_logic;
    aresetn       : in  std_logic;
    s_axis_tvalid : in  std_logic;
    s_axis_tready : out std_logic;
    s_axis_tdata  : in  std_logic_vector(135 downto 0);
    s_axis_tlast  : in  std_logic;
    m_axis_tvalid : out std_logic;
    m_axis_tready : in  std_logic;
    m_axis_tdata  : out std_logic_vector(135 downto 0);
    m_axis_tlast  : out std_logic
  );
end entity;

architecture handshake_model of axis_register_slice_0 is
begin
  s_axis_tready <= m_axis_tready;
  m_axis_tvalid <= s_axis_tvalid;
  m_axis_tdata <= s_axis_tdata;
  m_axis_tlast <= s_axis_tlast;
end architecture;

library ieee;
use ieee.std_logic_1164.all;

entity axis_register_slice_1 is
  port (
    aclk          : in  std_logic;
    aresetn       : in  std_logic;
    s_axis_tvalid : in  std_logic;
    s_axis_tready : out std_logic;
    s_axis_tdata  : in  std_logic_vector(143 downto 0);
    s_axis_tlast  : in  std_logic;
    m_axis_tvalid : out std_logic;
    m_axis_tready : in  std_logic;
    m_axis_tdata  : out std_logic_vector(143 downto 0);
    m_axis_tlast  : out std_logic
  );
end entity;

architecture handshake_model of axis_register_slice_1 is
begin
  s_axis_tready <= m_axis_tready;
  m_axis_tvalid <= s_axis_tvalid;
  m_axis_tdata <= s_axis_tdata;
  m_axis_tlast <= s_axis_tlast;
end architecture;

library ieee;
use ieee.std_logic_1164.all;

entity vt_single_sync is
  generic (
    STAGES        : integer := 2;
    STARTUP_VALUE : std_logic := '1'
  );
  port (
    clk    : in  std_logic;
    port_i : in  std_logic;
    port_o : out std_logic
  );
end entity;

architecture handshake_model of vt_single_sync is
begin
  port_o <= port_i;
end architecture;

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity sd_fec_0 is
  port (
    reset_n                    : in  std_logic;
    core_clk                   : in  std_logic;
    s_axi_aclk                 : in  std_logic;
    s_axi_awaddr               : in  std_logic_vector(17 downto 0);
    s_axi_awvalid              : in  std_logic;
    s_axi_awready              : out std_logic;
    s_axi_wdata                : in  std_logic_vector(31 downto 0);
    s_axi_wvalid               : in  std_logic;
    s_axi_wready               : out std_logic;
    s_axi_bready               : in  std_logic;
    s_axi_bvalid               : out std_logic;
    s_axi_araddr               : in  std_logic_vector(17 downto 0);
    s_axi_arvalid              : in  std_logic;
    s_axi_arready              : out std_logic;
    s_axi_rready               : in  std_logic;
    s_axi_rdata                : out std_logic_vector(31 downto 0);
    s_axi_rvalid               : out std_logic;
    interrupt                  : out std_logic;
    s_axis_din_words_aclk      : in  std_logic;
    s_axis_din_words_tready    : out std_logic;
    s_axis_din_words_tvalid    : in  std_logic;
    s_axis_din_words_tlast     : in  std_logic;
    s_axis_din_words_tdata     : in  std_logic_vector(7 downto 0);
    s_axis_ctrl_aclk           : in  std_logic;
    s_axis_ctrl_tready         : out std_logic;
    s_axis_ctrl_tvalid         : in  std_logic;
    s_axis_ctrl_tdata          : in  std_logic_vector(39 downto 0);
    s_axis_din_aclk            : in  std_logic;
    s_axis_din_tready          : out std_logic;
    s_axis_din_tvalid          : in  std_logic;
    s_axis_din_tlast           : in  std_logic;
    s_axis_din_tdata           : in  std_logic_vector(127 downto 0);
    m_axis_status_aclk         : in  std_logic;
    m_axis_status_tready       : in  std_logic;
    m_axis_status_tvalid       : out std_logic;
    m_axis_status_tdata        : out std_logic_vector(39 downto 0);
    m_axis_dout_aclk           : in  std_logic;
    m_axis_dout_tready         : in  std_logic;
    m_axis_dout_tvalid         : out std_logic;
    m_axis_dout_tlast          : out std_logic;
    m_axis_dout_tdata          : out std_logic_vector(127 downto 0)
  );
end entity;

architecture handshake_model of sd_fec_0 is
  constant EXPECTED_INPUT_BYTES : integer := 23936;
  constant OUTPUT_BEATS_PER_CB   : integer := 121;

  signal write_response_pending : std_logic := '0';
  signal cycle_count            : integer := 0;
  signal ctrl_count             : integer range 0 to 7 := 0;
  signal input_frame            : integer range 0 to 3 := 0;
  signal input_bytes            : integer range 0 to 65535 := 0;
  signal queued_frames          : integer range 0 to 3 := 0;
  signal output_frame           : integer range 0 to 3 := 0;
  signal output_remaining       : integer range 0 to OUTPUT_BEATS_PER_CB := 0;
  signal output_beat            : integer range 0 to OUTPUT_BEATS_PER_CB := 0;
  signal status_valid_i         : std_logic := '0';
begin
  -- Model the IP's AXI interfaces as unavailable while its reset is asserted.
  -- Otherwise the controller can consume READY in the cycle where it releases
  -- reset, before the mock has accepted the write.
  s_axi_awready <= reset_n;
  s_axi_wready <= reset_n;
  s_axi_bvalid <= write_response_pending;
  s_axi_arready <= '0';
  s_axi_rdata <= (others => '0');
  s_axi_rvalid <= '0';
  interrupt <= '0';

  s_axis_ctrl_tready <= reset_n;
  -- Exercise the controller's input ready/valid handling with deterministic
  -- stalls. The legal AXI input frame must still arrive exactly three times.
  s_axis_din_tready <= '0' when reset_n = '0' or (cycle_count mod 19) = 7
                       else '1';
  s_axis_din_words_tready <= s_axis_din_tready;

  m_axis_status_tvalid <= status_valid_i;
  m_axis_status_tdata <= std_logic_vector(to_unsigned(output_frame, 40));
  m_axis_dout_tvalid <= '1' when output_remaining > 0 else '0';
  m_axis_dout_tlast <= '1' when output_remaining = 1 else '0';
  m_axis_dout_tdata <=
    x"0000000000000000" &
    std_logic_vector(to_unsigned(output_frame, 8)) &
    std_logic_vector(to_unsigned(output_beat, 8)) &
    x"00000000" &
    std_logic_vector(to_unsigned(output_frame, 8)) &
    std_logic_vector(to_unsigned(output_beat, 8));

  process(s_axi_aclk)
    variable accepted_bytes : integer;
    variable previous_reset_n : std_logic := '0';
  begin
    if rising_edge(s_axi_aclk) then
      status_valid_i <= '0';
      if reset_n = '1' and previous_reset_n = '0' then
        report "SD-FEC reset released" severity note;
      end if;
      previous_reset_n := reset_n;
      if reset_n = '0' then
        write_response_pending <= '0';
        cycle_count <= 0;
        ctrl_count <= 0;
        input_frame <= 0;
        input_bytes <= 0;
        queued_frames <= 0;
        output_frame <= 0;
        output_remaining <= 0;
        output_beat <= 0;
      else
        cycle_count <= cycle_count + 1;

        if s_axi_awvalid = '1' and s_axi_wvalid = '1' then
          report "SD-FEC AXI-Lite configuration write accepted" severity note;
          write_response_pending <= '1';
        elsif write_response_pending = '1' and s_axi_bready = '1' then
          write_response_pending <= '0';
        end if;

        if s_axis_ctrl_tvalid = '1' and s_axis_ctrl_tready = '1' then
          ctrl_count <= ctrl_count + 1;
          report "SD-FEC control accepted: " & integer'image(ctrl_count + 1)
            severity note;
          assert s_axis_ctrl_tdata = x"2E0029582D"
            report "unexpected SD-FEC control word" severity failure;
        end if;

        if s_axis_din_tvalid = '1' and s_axis_din_tready = '1' then
          assert s_axis_din_words_tvalid = '1'
            report "DIN data accepted without DIN_WORDS" severity failure;
          assert s_axis_din_words_tlast = s_axis_din_tlast
            report "DIN and DIN_WORDS TLAST disagree" severity failure;
          accepted_bytes := input_bytes +
                            to_integer(unsigned(s_axis_din_words_tdata));
          if s_axis_din_tlast = '1' then
            assert accepted_bytes = EXPECTED_INPUT_BYTES
              report "code-block input byte count differs from exact profile"
              severity failure;
            input_frame <= input_frame + 1;
            report "SD-FEC input TLAST accepted for CB" &
                   integer'image(input_frame) & ", bytes=" &
                   integer'image(accepted_bytes)
              severity note;
            input_bytes <= 0;
            queued_frames <= queued_frames + 1;
          else
            input_bytes <= accepted_bytes;
          end if;
        end if;

        if output_remaining = 0 and queued_frames > 0 then
          output_frame <= output_frame + 1;
          output_remaining <= OUTPUT_BEATS_PER_CB;
          output_beat <= 0;
          queued_frames <= queued_frames - 1;
          status_valid_i <= '1';
          assert ctrl_count = 3
            report "data output started before all three control transfers"
            severity failure;
        elsif output_remaining > 0 and m_axis_dout_tready = '1' then
          output_remaining <= output_remaining - 1;
          output_beat <= output_beat + 1;
        end if;
      end if;
    end if;
  end process;
end architecture;
