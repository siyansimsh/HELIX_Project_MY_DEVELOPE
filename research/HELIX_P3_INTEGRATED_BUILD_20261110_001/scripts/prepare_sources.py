from pathlib import Path
import shutil, json,hashlib,difflib
T=Path(__file__).resolve().parents[1]; R=T.parents[1]
P=R/'research/HELIX_P3_TX_REPLAY_20261110_001'
A=R/'research/HELIX_RX72_IDLE_VALID_BOOT_CANDIDATE_BUILD_001/candidate/source_overlay_v14_rx6_atomic/fpga/IP_REPO/5G_TESTBED/TxUpsampleIFS_5G_IP/src'
manifest=[]
def write(name,source,text):
 dest=T/'src'/name
 assert not dest.exists()
 dest.write_text(text)
 manifest.append(dict(candidate=str(dest),source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),candidate_sha256=hashlib.sha256(dest.read_bytes()).hexdigest()))
 (T/'src'/f'{name}.patch').write_text(''.join(difflib.unified_diff(source.read_text().splitlines(True),text.splitlines(True),fromfile=str(source),tofile=str(dest))))
p=P/'candidate/src/tx_buffer_top.v';s=p.read_text()
s=s.replace('input wire aclk,','input wire aclk,\n    input wire p3_permit,\n    output wire p3_collecting, p3_commit, p3_release, p3_frame_fault,\n    output wire [2:0] p3_fault_code,')
s=s.replace('wire collecting = !frame_committed && !frame_fault;', 'wire collecting = !frame_committed && !frame_fault && p3_permit;')
s=s.replace('    axis_data_fifo_0 uut (','''    assign p3_collecting = collect_count != 0 && !frame_committed;
    assign p3_commit = accept_word && collect_count == FRAME_WORDS-1 && s00_axis_tlast && collect_age < COLLECT_TIMEOUT_CYCLES-1;
    assign p3_release = release_word && release_count == 0;
    assign p3_frame_fault = frame_fault;
    assign p3_fault_code = frame_fault_code;
    axis_data_fifo_0 uut (''')
# Existing committed output remains intact on normal disarm; sticky downstream fault ends campaign.
write('tx_buffer_top.v',p,s)
p=P/'candidate/rtl/TxUpsampleIFS_top.vhd';s=p.read_text().replace('clk : in std_logic;','clk : in std_logic;\n        p3_starvation : out std_logic;',1).replace('rst <= not rstn;','rst <= not rstn;\np3_starvation <= b1_fault;')
write(p.name,p,s)
p=A/'TxUpsampleIFS_AXI_LITE.vhd';s=p.read_text().replace('    R1\t: out','    P3_STATUS : in std_logic_vector(31 downto 0);\n    R1\t: out',1)
assert 'P3_STATUS' in s
s=s.replace('process (slv_reg0, slv_reg1, slv_reg2, slv_reg3, axi_araddr, S_AXI_ARESETN, slv_reg_rden)','process (slv_reg0, slv_reg1, slv_reg2, slv_reg3, axi_araddr, S_AXI_ARESETN, slv_reg_rden, P3_STATUS)')
s=s.replace('reg_data_out <= slv_reg3;', 'reg_data_out <= P3_STATUS;')
write(p.name,p,s)
p=A/'TxUpsampleIFS_top_wrp.vhd';s=p.read_text()
s=s.replace('Port ( \n', '''Port (
    p3_collecting, p3_commit, p3_release, p3_frame_fault : in std_logic;
    p3_fault_code : in std_logic_vector(2 downto 0);
    p3_permit : out std_logic;
''',1)
s=s.replace('    R1\t: out','    P3_STATUS : in std_logic_vector(31 downto 0);\n    R1\t: out',1)
s=s.replace('Port (  clk : in std_logic;','Port (  clk : in std_logic;\n        p3_starvation : out std_logic;',1)
s=s.replace('signal R1, R2, R3 :', '''component p3_event_bridge is
port (rf_clk, rf_resetn, axi_clk : in std_logic;
      cfg_timer, cfg_bw, cfg_key : in std_logic_vector(31 downto 0);
      collecting, grid_commit, grid_release, frame_fault : in std_logic;
      frame_fault_code : in std_logic_vector(2 downto 0);
      starvation, cp_valid, cp_ready, cp_last, out_valid, out_ready : in std_logic;
      permit, busy : out std_logic;
      status_axi : out std_logic_vector(31 downto 0));
end component;
signal p3_status_axi : std_logic_vector(31 downto 0);
signal p3_starvation_s : std_logic;
signal R1, R2, R3 :''')
s=s.replace('    R1\t=> R1,','    P3_STATUS => p3_status_axi,\n    R1\t=> R1,')
s=s.replace('Port map(   clk => aclk,','Port map(   clk => aclk,\n            p3_starvation => p3_starvation_s,',1)
# busyOut was not connected in e81; replace the unused overflowing trigger counter with real monitor busy.
a=s.index('-- busyOut logic');b=s.index('end Behavioral;',a)
s=s[:a]+'''p3_events: p3_event_bridge
port map (rf_clk => aclk, rf_resetn => aresetn, axi_clk => s00_axi_aclk,
 cfg_timer => R1, cfg_bw => R2, cfg_key => R3,
 collecting => p3_collecting, grid_commit => p3_commit, grid_release => p3_release,
 frame_fault => p3_frame_fault, frame_fault_code => p3_fault_code,
 starvation => p3_starvation_s,
 cp_valid => b2_validIn, cp_ready => b2_readyIn, cp_last => b2_lastIn,
 out_valid => b2_validOut, out_ready => m00_axis_tready,
 permit => p3_permit, busy => busyOut, status_axi => p3_status_axi);

'''+s[b:]
write(p.name,p,s)
p=A/'vt_single_sync.vhd';write(p.name,p,p.read_text())
# Use exact sealed E2 IP parameters, regenerate only in isolation.
for name in ['axis_data_fifo_0','TxFIFOin','FIR_UPSAMPLE_X8']:
 src=P/'fixed/runs/S0/inputs/ip'/name/f'{name}.xci';dst=T/'ip'/name/f'{name}.xci';dst.parent.mkdir(parents=True);shutil.copy2(src,dst)
 manifest.append(dict(source=str(src),candidate=str(dst),source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),candidate_sha256=hashlib.sha256(dst.read_bytes()).hexdigest()))
(T/'receipts/SOURCE_BINDINGS.json').write_text(json.dumps(manifest,indent=2)+'\n')
