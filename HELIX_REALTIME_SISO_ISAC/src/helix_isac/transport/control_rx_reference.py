"""Pinned unmodified Ethernet/IPv4/UDP RX parsers, not deployment identity."""
from ..storage import REPO,descriptor,atomic_bytes,atomic_json,sha256
REFERENCE_INPUTS={
 'fpga/IP_REPO/udp_stack_1_0/hdl/eth_axis_rx.v':'12b8fd53c0587bd4243a78b7a4d30de7f961c80a0e16de42d151486569c00618',
 'fpga/IP_REPO/udp_stack_1_0/hdl/ip_eth_rx_64.v':'8773830d79d7e339ee40c72cd63287fdf3dd884c80e151e401c1195bd32fd917',
 'fpga/IP_REPO/udp_stack_1_0/hdl/udp_ip_rx_64.v':'d91fae456b9687f4b9a5ee5720091b315b2bc9922eb7c7b1a682e37a6a92c51f'}


def archive_reference(root):
    rows=[]
    for name,digest in REFERENCE_INPUTS.items():
        origin=REPO/name
        if sha256(origin)!=digest:raise ValueError('RX parser reference changed: '+name)
        target=root/'rx_reference_archive'/name;atomic_bytes(target,origin.read_bytes())
        rows.append(dict(original=descriptor(origin),archive=descriptor(target)))
    atomic_json(root/'CONTROL_RX_REFERENCE.json',dict(schema='HELIX_CONTROL_RX_REFERENCE_V1',files=rows,
        scope='Unmodified RX parsers; original UDP block extracts but does not verify UDP checksum. Dedicated HRC gate adds full-packet validation.',
        deployed_identity='UNKNOWN',hardware_accessed=False,rf_operations=0))
    return [root/'rx_reference_archive'/name for name in REFERENCE_INPUTS]
