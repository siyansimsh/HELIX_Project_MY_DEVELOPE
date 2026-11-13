"""Source-anchored platform integration facts. Never execute the reference Tcl."""
import re
from .platform_reference import REFERENCE_INPUTS
from ..storage import atomic_json,descriptor

TCL='fpga/HELIX.tcl'
UDP='fpga/IP_REPO/udp_stack_1_0/hdl/udp_stack_64b_top.v'


def analyze(root):
    archive=root/'platform_reference_archive'
    def one(name,*needles):
        path=archive/name;rows=[(n,line) for n,line in enumerate(path.read_text().splitlines(),1) if all(x in line for x in needles)]
        if len(rows)!=1:raise ValueError('source anchor not unique: '+name+' '+str(needles))
        n,line=rows[0];return dict(source=name,archive=descriptor(path),line=n,text=line)
    facts={
        'adc_i_input':one(TCL,'connect_bd_intf_net','rx_blocks/s00_axis','usp_rf_data_converter_0/m20_axis'),
        'adc_q_input':one(TCL,'connect_bd_intf_net','rx_blocks/s01_axis','usp_rf_data_converter_0/m21_axis'),
        'adc_clock_root':one(TCL,'connect_bd_net','MTS_Block/adc_clk','rx_blocks/s01_axis_aclk'),
        'adc_clock_wizard':one(TCL,'connect_bd_net','[get_bd_pins adc_clk]','clk_wiz_0/clk_out2'),
        'control_clock':one(TCL,'connect_bd_net','zynq_ultra_ps_e_0/pl_clk0','rx_blocks/s00_axi_aclk'),
        'udp_clock':one(TCL,'connect_bd_net','udp_stack_0/phy_tx_clk','stream_manager_0/udp_aclk'),
        'legacy_buffer_clock':one(TCL,'connect_bd_net','MTS_Block/dac_clk','rx_controlled_buffer_0/aclk'),
        'adc_requested_mhz':one(TCL,'CONFIG.CLKOUT2_REQUESTED_OUT_FREQ {245.76}'),
        'control_requested_mhz':one(TCL,'CONFIG.PSU__CRL_APB__PL0_REF_CTRL__FREQMHZ {100}'),
        'aux_requested_mhz':one(TCL,'CONFIG.PSU__CRL_APB__PL1_REF_CTRL__FREQMHZ {125}'),
        'fft_i_input':one(TCL,'connect_bd_intf_net','OFDM_demod_TOP_v3_wr_0/s00_axis','axis_interconnect_0/M00_AXIS'),
        'fft_q_input':one(TCL,'connect_bd_intf_net','OFDM_demod_TOP_v3_wr_0/s01_axis','axis_interconnect_0/M01_AXIS'),
        'fft_i_output':one(TCL,'connect_bd_intf_net','OFDM_demod_TOP_v3_wr_0/m00_axis','axis_interconnect_0/S02_AXIS'),
        'fft_q_output':one(TCL,'connect_bd_intf_net','OFDM_demod_TOP_v3_wr_0/m01_axis','axis_interconnect_0/S03_AXIS'),
        'fft_config_clock':one(TCL,'connect_bd_net','[get_bd_pins s00_axi_aclk]','OFDM_demod_TOP_v3_wr_0/s00_axi_aclk'),
        'fft_data_clock':one(TCL,'connect_bd_net','[get_bd_pins s01_axis_aclk]','OFDM_demod_TOP_v3_wr_0/s00_axis_aclk'),
        'fft_config_reset':one(TCL,'connect_bd_net','[get_bd_pins s00_axi_aresetn]','OFDM_demod_TOP_v3_wr_0/s00_axi_aresetn'),
        'fft_data_reset':one(TCL,'connect_bd_net','[get_bd_pins Res]','OFDM_demod_TOP_v3_wr_0/s00_axis_aresetn'),
        'legacy_capture_buffer':one(TCL,'connect_bd_intf_net','rx_blocks/M_AXIS','rx_controlled_buffer_0/S00_AXIS'),
        'legacy_input_ready':one('fpga/IP_REPO/rx_controlled_buffer_1_0/hdl/rx_controlled_buffer_v1_0.v','assign s00_axis_tready = 1;'),
        'legacy_capture_gate':one('fpga/IP_REPO/rx_controlled_buffer_1_0/hdl/rx_controlled_buffer_v1_0.v','assign fifo_valid = wr_en & s00_axis_tvalid;'),
        'legacy_rx_init_gate':one('fpga/IP_REPO/stream_manager_1_0/hdl/stream_manager_top.v','assign rf_tvalid= s01_rf_axis_tvalid && rx_init_s;'),
        'udp_logic_clock':one(UDP,'wire clk=phy_tx_clk;'),
        'udp_logic_reset':one(UDP,'wire rst=phy_tx_rst;'),
        'mac_fifo_depth':one(UDP,'.TX_FIFO_DEPTH(9000)'),
        'mac_fifo_mode':one(UDP,'.TX_FRAME_FIFO(1)'),
        'mac_axi_entry':one(UDP,'.tx_axis_tdata(mac_tx_axis_tdata)'),
        'legacy_dest_from_last_rx':one(UDP,'assign tx_udp_ip_dest_ip = rx_udp_ip_source_ip;'),
        'legacy_dest_port':one(UDP,'assign tx_udp_dest_port = tx_udp_source_port;'),
    }
    addresses=[]
    for line,text in enumerate((archive/TCL).read_text().splitlines(),1):
        if not text.strip().startswith('assign_bd_address '):continue
        match=re.search(r'-offset (0x[0-9A-Fa-f]+) -range (0x[0-9A-Fa-f]+).*?get_bd_addr_spaces ([^\]]+)\].*?get_bd_addr_segs ([^\]]+)\]',text)
        if not match:raise ValueError('unparsed address declaration')
        offset,size,space,target=match.groups();addresses.append(dict(line=line,offset=int(offset,16),size=int(size,16),space=space,target=target))
    for i,a in enumerate(addresses):
        for b in addresses[i+1:]:
            if a['space']==b['space'] and max(a['offset'],b['offset'])<min(a['offset']+a['size'],b['offset']+b['size']):raise ValueError('declared address overlap')
    fft=next(x for x in addresses if 'OFDM_demod_TOP_v3_wr_0/' in x['target'])
    if (fft['offset'],fft['size'])!=(0xb0007000,4096):raise ValueError('reference FFT address drift')
    wrapper=archive/'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/OFDM_demod_TOP_v3_wrp.vhd'
    body=re.sub(r'--[^\n]*','',wrapper.read_text())
    counts={name:len(re.findall(r'\b'+name+r'\b',body)) for name in ['m00_axis_tready','m01_axis_tready']}
    if counts!={'m00_axis_tready':1,'m01_axis_tready':1}:raise ValueError('reference FFT output-ready usage changed')
    result=dict(schema='HELIX_PLATFORM_SOURCE_AUDIT_V1',status='REFERENCE_PLATFORM_TRACED_DEPLOYED_UNKNOWN',facts=facts,address_declarations=addresses,
        reference_fft_window=fft,fft_output_ready_occurrences=counts,fft_output_ready_scope='declaration only; no datapath backpressure use in this wrapper',
        requested_clocks_mhz=dict(adc=245.76,ps_control=100,aux=125,udp=156.25),deployed_clock_identity='UNKNOWN',
        proposed_cut=dict(input='rx_blocks AXIS switch M00/M01 feeding the existing FFT slot; preserve upstream AGC/CFO/filter/SSB',
            replacement='configured full FFT/tap/RXS1 path, not an additional second FFT after the old FFT',
            output='separate Ethernet-frame source before original MAC FIFO, requiring whole-frame arbitration and explicit endpoint parameters',
            status_window='RXR1 physical allocation remains unassigned',configuration_window='FCG1 may replace the reference FFT window only in an independently built candidate'),
        remaining=['prove MAC FIFO/XGMII drain and FCS','frame-owner arbitration with ARP/control','immutable actual endpoint/MAC/MTU binding',
            'physical reset deassert and ADC valid/marker contract','RXR1/ISQ1 address allocation and SDK binding','physical clocks/constraints/PNR'],
        original_source_count=len(REFERENCE_INPUTS),reference_tcl_executed=False,project_opened=False,top_modified=False,hardware_accessed=False,
        rf_operations=0,deployment_operations=0,board_commands=0,physical_transport_qualified=False,full_cdc_qualified=False,routed_timing_qualified=False)
    atomic_json(root/'PLATFORM_SOURCE_AUDIT.json',result);return result
