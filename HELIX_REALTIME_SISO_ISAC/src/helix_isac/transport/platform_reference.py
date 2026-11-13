"""Pinned platform source and same-width64 digital MAC; not BOOT identity.
Inactive width-adapter/32bit/PTP branches are not qualified by this binding.
"""
from ..storage import REPO,atomic_bytes,atomic_json,descriptor,sha256

MAC_COMPILE_FILES=['fpga/IP_REPO/udp_stack_1_0/hdl/axis_async_fifo.v', 'fpga/IP_REPO/udp_stack_1_0/hdl/axis_async_fifo_adapter.v', 'fpga/IP_REPO/udp_stack_1_0/hdl/lfsr.v', 'fpga/IP_REPO/udp_stack_1_0/hdl/axis_xgmii_tx_64.v', 'fpga/IP_REPO/udp_stack_1_0/hdl/axis_xgmii_rx_64.v', 'fpga/IP_REPO/udp_stack_1_0/hdl/eth_mac_10g.v', 'fpga/IP_REPO/udp_stack_1_0/hdl/eth_mac_10g_fifo.v']
REFERENCE_INPUTS={
 'arm_baremetal_app/rx_driver.c': '985edeafd09d103fad7673db22d4a39862a6eb58013ec2419592fe6ed88b16a9',
 'arm_baremetal_app/udp_dma_driver.c': 'ad3a3f747e0f25a49f5c8333cfd14412e8d683b21ca75c8ddb44f614bf19ac89',
 'arm_baremetal_app/udp_driver.c': 'f2b89dd5e6f73157b297d3a2aed153b1820396fe67c849a58e9873e49607df1e',
 'fpga/HELIX.tcl': '3c8c814ec24e88117b00589aac932975608ad1ca0b7e993a435d89447ada3a7a',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/OFDM_demod_TOP_v3_wrp.vhd': '611f226762b81fc13721259f6cfb953536e1e937975aa3d3d15d25bbfeae6dce',
 'fpga/IP_REPO/rx_controlled_buffer_1_0/hdl/rx_controlled_buffer_v1_0.v': '1a24037401da1fe9713b4ddea33d7b58a32085a09b7dbca2468cebe8adec81db',
 'fpga/IP_REPO/stream_manager_1_0/hdl/stream_manager_top.v': 'dbb6b124063eaea409dd57e1fbcab3577e62da55f8df1c18bb518a67dfbaec3a',
 'fpga/IP_REPO/udp_stack_1_0/hdl/axis_async_fifo.v': 'd9f248e3f2e1fef47db1df631595c67fdd9e67fdbebbebbd9df5b577e265bdc8',
 'fpga/IP_REPO/udp_stack_1_0/hdl/axis_async_fifo_adapter.v': 'f35171ca7210f0217b0db8f291ce6234d5a7c6944f12fe2bd77f50d9afe1474f',
 'fpga/IP_REPO/udp_stack_1_0/hdl/axis_xgmii_rx_64.v': '28971501c382ea2f75ec61ea5ebe8ba897e54716499ad3c67bff96d287a11db0',
 'fpga/IP_REPO/udp_stack_1_0/hdl/axis_xgmii_tx_64.v': '901f6366cda634eb849f37659bd85486d02d7255c9597a8ede57a75de4bb73da',
 'fpga/IP_REPO/udp_stack_1_0/hdl/eth_mac_10g.v': '57a1e0d10487ff1685bfa3c3709375a0affa616c145b5fef7c825539902e997a',
 'fpga/IP_REPO/udp_stack_1_0/hdl/eth_mac_10g_fifo.v': '46bd920d552e1bc25d573bc4be2cef178a0e340ad405c2783dfe837b93bf5b6e',
 'fpga/IP_REPO/udp_stack_1_0/hdl/lfsr.v': '8629f14ce48ac2190f25fc2c2a96c6dbd1e8150b58d49cbf09c8f7b82005b07e',
 'fpga/IP_REPO/udp_stack_1_0/hdl/udp_stack_64b_top.v': 'b9a4b9e474bfcdd84bd49f6a0e6add4fc1e7d9c9d69d5f08eb3d46abffd43d0d',
 'fpga/src/mts.xdc': '796fc4206bff43c83f375e1c878c469563790c02a9e56dd3158bc3b178af32fb',
 'include/defines.h': 'd91701c51c56f7256fe49299e1464f57e2f0bd7ae98163665c0e881c59f43ef8',
 'lib/radio_control.cpp': '5def6c8f1b14c3e0cf43b15b37a2249dd56786f9274854efc0db7ac8d969a8cb',
 'lib/streamer.cpp': '5926f28566a0869396943724bf108e6faac670665f5c5495b3a09a7c3d5dec62',
 'lib/udp_transport.cpp': '3d153d7111305b16992d93a4b10273c7160fe0c3451f7af3b95e74f032ff2488',
}


def archive_reference(root):
    rows=[]
    for name,digest in REFERENCE_INPUTS.items():
        source=REPO/name
        if sha256(source)!=digest:raise ValueError('platform source changed: '+name)
        target=root/'platform_reference_archive'/name;atomic_bytes(target,source.read_bytes())
        rows.append(dict(original=descriptor(source),archive=descriptor(target)))
    atomic_json(root/'PLATFORM_REFERENCE_BINDING.json',dict(schema='HELIX_PLATFORM_REFERENCE_V1',files=rows,
        scope='repository platform wiring and same-width64 digital MAC RTL; no source execution, board or deployed BOOT identity',
        mac_compile_order=MAC_COMPILE_FILES,actual_deployed_identity='UNKNOWN',hardware_accessed=False,rf_operations=0,
        inactive_branches_unqualified=['width adaptation','32bit XGMII','PTP']))
    return [root/'platform_reference_archive'/name for name in MAC_COMPILE_FILES]
