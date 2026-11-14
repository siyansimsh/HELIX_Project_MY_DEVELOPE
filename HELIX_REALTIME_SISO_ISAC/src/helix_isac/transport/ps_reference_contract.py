"""Observe the pinned reference PS schema; never assign a physical segment."""
import json
from ..storage import REPO,checked,descriptor,load,atomic_json


def observe(root):
    bd=descriptor(REPO/'HELIX/HELIX.srcs/sources_1/bd/design_1/design_1.bd')
    ps=descriptor(REPO/'HELIX/HELIX.srcs/sources_1/bd/design_1/ip/design_1_zynq_ultra_ps_e_0_0/design_1_zynq_ultra_ps_e_0_0.xci')
    design=load(checked(bd))['design'];boundary=json.loads(checked(ps).read_text(),strict=False)['ip_inst']['boundary']
    interface=boundary['interfaces']['M_AXI_HPM1_FPD'];signals={}
    for logical,mapping in interface['port_maps'].items():
        assert len(mapping)==1
        physical=mapping[0]['physical_name'];rows=boundary['ports'][physical];assert len(rows)==1
        port=rows[0];width=abs(int(port.get('size_left',0))-int(port.get('size_right',0)))+1
        signals[logical]=dict(ps_port=physical,ps_direction=port['direction'],width=width,
                              candidate_direction='input' if port['direction']=='out' else 'output')
    assert [signals[name]['width'] for name in ['AWADDR','WDATA','AWID','AWUSER','ARUSER']]==[40,128,16,16,16]
    assert 'AWREGION' not in signals and 'ARREGION' not in signals
    segments=design['addressing']['/zynq_ultra_ps_e_0']['address_spaces']['Data']['segments']
    clocks={name:net for name,net in design['nets'].items() if any('maxihpm1_fpd_aclk' in port for port in net.get('ports',[]))}
    resets={name:net for name,net in design['nets'].items() if any('pl_resetn' in port for port in net.get('ports',[]))}
    contract=dict(schema='HELIX_PS_HPM1_REFERENCE_CONTRACT_V1',status='OBSERVED_REFERENCE_SCHEMA_SOC_MOUNT_PENDING',
        bd=bd,ps_xci=ps,signals=signals,signal_count=len(signals),clock_nets=clocks,reset_nets=resets,
        interconnect_outputs=int(design['components']['axi_interconnect_7']['parameters']['NUM_MI']['value']),
        existing_segments=segments,physical_axm_base=None,physical_hwe_base=None,new_physical_segment_allocated=False,
        entry_missing_ps_ports=['AWUSER','ARUSER'],entry_extra_ports_requiring_constants=['AWREGION','ARREGION'],
        user_semantics='PS master identity metadata; no authentication or access-control qualification claimed',
        formal_soc_mounted=False,deployed_boot_identity_proven=False,reference_architecture_only=True,
        official_sources=[dict(title='UG1085 High Performance PS to PL AXI Interfaces',url='https://docs.amd.com/r/en-US/ug1085-zynq-ultrascale-trm/High-Performance-PS-to-PL-AXI-Interfaces?contentId=yQRcmFEQ60eLIyTbPly5hQ'),
                          dict(title='PG201 Port Descriptions',url='https://docs.amd.com/r/en-US/pg201-zynq-ultrascale-plus-processing-system/Port-Descriptions')])
    atomic_json(root/'PS_REFERENCE_CONTRACT.json',contract)
    return contract
