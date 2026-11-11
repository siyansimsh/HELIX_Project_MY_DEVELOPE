from pathlib import Path
import shutil,json,hashlib
T=Path(__file__).resolve().parents[1]; P=T.parent/'HELIX_P3_TX_REPLAY_20261110_001/fixed_drain/runs/S3';D=T/'tests/integrated_S3'
shutil.copytree(P/'inputs',D/'inputs')
for name in ['logs','reports','receipts']:(D/name).mkdir()
for p in (D/'inputs').rglob('*'):
 if p.is_file():p.write_text(p.read_text().replace(str(P),str(D)))
for name in ['tx_buffer_top.v','p3_event_bridge.sv']:shutil.copy2(T/'src'/name,D/'inputs/src'/name)
for name in ['TxUpsampleIFS_top_wrp.vhd','TxUpsampleIFS_AXI_LITE.vhd']:shutil.copy2(T/'src'/name,D/'inputs/rtl'/name)
p=D/'inputs/rtl/TxUpsampleIFS_top.vhd';s=p.read_text().replace('clk : in std_logic;','clk : in std_logic;\n        p3_starvation : out std_logic;',1).replace('rst <= not rstn;','rst <= not rstn;\np3_starvation <= b1_fault;');p.write_text(s)
p=D/'inputs/prefix_tb.sv';s=p.read_text().replace('  tx_buffer_top buffer_dut(','''  wire p3_permit,p3_collecting,p3_commit,p3_release,p3_frame_fault;
  wire [2:0] p3_fault_code;
  tx_buffer_top buffer_dut(
    .p3_permit(p3_permit),.p3_collecting(p3_collecting),.p3_commit(p3_commit),.p3_release(p3_release),.p3_frame_fault(p3_frame_fault),.p3_fault_code(p3_fault_code),''')
s=s.replace('  TxUpsampleIFS_top_wrp up_dut(','''  TxUpsampleIFS_top_wrp up_dut(
    .p3_permit(p3_permit),.p3_collecting(p3_collecting),.p3_commit(p3_commit),.p3_release(p3_release),.p3_frame_fault(p3_frame_fault),.p3_fault_code(p3_fault_code),''')
s=s.replace("config_write(1,4,32'd1);","config_write(1,4,32'd1);\n    config_write(1,8,32'h50330001);")
# Read the newly mapped AXI register, not a hierarchical simulator-only status.
s=s.replace('  reg cfg_ofdm=0,cfg_up=0;', '''  reg cfg_ofdm=0,cfg_up=0;
  reg p3_arvalid=0;wire p3_arready,p3_rvalid;wire [31:0] p3_rdata;wire [1:0] p3_rresp;''')
a=s.index('  TxUpsampleIFS_top_wrp up_dut(');b=s.index('  task automatic config_write',a);part=s[a:b]
part=part.replace(".s00_axi_araddr(4'b0),.s00_axi_arvalid(1'b0),.s00_axi_arready(),", ".s00_axi_araddr(4'hc),.s00_axi_arvalid(p3_arvalid),.s00_axi_arready(p3_arready),").replace('.s00_axi_rdata(),.s00_axi_rresp(),.s00_axi_rvalid(),','.s00_axi_rdata(p3_rdata),.s00_axi_rresp(p3_rresp),.s00_axi_rvalid(p3_rvalid),')
s=s[:a]+part+s[b:]
# One read at each actual frame tail+1 us; ordinary source schedule stays intact.
s=s.replace('  integer slot_start[0:6];','''  integer p3_frames=0,p3_beats=0,p3_status_f;
  initial p3_status_f=$fopen("P3_STATUS_PATH","w");
  always @(posedge rf_clk) if(tx_aresetn && dac_valid) begin
    p3_beats=p3_beats+1;
    if(p3_beats==123776) begin p3_beats=0;p3_frames=p3_frames+1;end
  end
  integer check_frame;
  initial begin
    for(check_frame=1;check_frame<=6;check_frame=check_frame+1) begin
      wait(p3_frames==check_frame);#1000000;
      @(negedge ctrl_clk);p3_arvalid=1;
      do @(posedge ctrl_clk);while(!p3_arready);
      @(negedge ctrl_clk);p3_arvalid=0;
      wait(p3_rvalid);#1;
      $fdisplay(p3_status_f,"frame=%0d,status=%08h,response=%0d",check_frame,p3_rdata,p3_rresp);
      if(p3_rresp!=0 || p3_rdata[31:24]!=8'hd3 || p3_rdata[23:18]!=0 || p3_rdata[17] || !p3_rdata[16] || p3_rdata[15:0]!={4{check_frame[3:0]}})
        $fatal(1,"P3 actual AXI completion/fault failure frame %0d status %08h",check_frame,p3_rdata);
    end
    $fdisplay(p3_status_f,"PASS six actual AXI completion reads");$fclose(p3_status_f);
  end
  integer slot_start[0:6];'''.replace('P3_STATUS_PATH',str(D/'p3_status.txt')))
p.write_text(s)
p=D/'inputs/simulate_waveform.tcl';s=p.read_text().replace('set_property simulator_language Mixed [current_project]','set_property simulator_language Mixed [current_project]\nset_property XPM_LIBRARIES {XPM_CDC} [current_project]').replace('add_files -norecurse [glob [file join $root inputs src *.v]]','add_files -norecurse [glob [file join $root inputs src *.v]]\nadd_files -norecurse [glob [file join $root inputs src *.sv]]');p.write_text(s)
(D/'INPUTS.json').write_text(json.dumps({'parent':str(P),'only_new_config_write':'upsample R3=0x50330001 before first source','source_schedule_golden_and_gap_unchanged':True,'purpose':'finite integration regression of new event/permit/AXI CDC connection with fixed S3 six transactions','sha256':{str(p.relative_to(D)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (D/'inputs').rglob('*') if p.is_file()}},indent=2)+'\n')
print(D)
