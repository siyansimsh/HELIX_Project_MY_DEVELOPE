"""Pinned repository transport references; cached slice differs from its XCI.
No generated IP is regenerated or treated as deployed identity.
"""
from ..storage import REPO,atomic_bytes,atomic_json,descriptor,sha256

COMPILE_FILES=['fpga/IP_REPO/udp_stack_1_0/hdl/axis_fifo.v', 'fpga/IP_REPO/udp_stack_1_0/hdl/axis_async_fifo.v', 'fpga/IP_REPO/udp_stack_1_0/hdl/udp_checksum_gen_64.v', 'fpga/IP_REPO/udp_stack_1_0/hdl/udp_ip_tx_64.v', 'fpga/IP_REPO/udp_stack_1_0/hdl/ip_eth_tx_64.v', 'fpga/IP_REPO/udp_stack_1_0/hdl/eth_axis_tx.v', 'fpga/IP_REPO/stream_manager_1_0/hdl/packet_fragmentation.v', 'fpga/IP_REPO/stream_manager_1_0/src/axis_register_slice_0/hdl/axis_infrastructure_v1_1_vl_rfs.v', 'fpga/IP_REPO/stream_manager_1_0/src/axis_register_slice_0/hdl/axis_register_slice_v1_1_vl_rfs.v', 'fpga/IP_REPO/stream_manager_1_0/src/axis_register_slice_0/sim/axis_register_slice_0.v']
REFERENCE_INPUTS={
 'fpga/IP_REPO/udp_stack_1_0/hdl/axis_fifo.v': 'd8b8bb9c33fa43838c69dc760826bac393c16b67e5724086980cb98485e5d896',
 'fpga/IP_REPO/udp_stack_1_0/hdl/axis_async_fifo.v': 'd9f248e3f2e1fef47db1df631595c67fdd9e67fdbebbebbd9df5b577e265bdc8',
 'fpga/IP_REPO/udp_stack_1_0/hdl/udp_checksum_gen_64.v': 'cf6b705ef019f8b89d04485100430ef1598d48ea6ce7796377a84703383ac0ae',
 'fpga/IP_REPO/udp_stack_1_0/hdl/udp_ip_tx_64.v': 'e3bb0ebd4c7f0c1d9753dcea3940809ac7a747d681e7d3cb9c5744f7aa4088fc',
 'fpga/IP_REPO/udp_stack_1_0/hdl/ip_eth_tx_64.v': 'ec717dc691fc9ede23ec9e593aad84683c68efd245fe088c1ecab18eb74b1e8e',
 'fpga/IP_REPO/udp_stack_1_0/hdl/eth_axis_tx.v': 'ea7da6f0e421c1687381fd879817e685dae206907bc481c33ab447eebf264801',
 'fpga/IP_REPO/stream_manager_1_0/hdl/packet_fragmentation.v': 'c7f070731305f125b06df5bb7be93e27009ffa0a2dbd79e52dfe525a730716cc',
 'fpga/IP_REPO/stream_manager_1_0/src/axis_register_slice_0/hdl/axis_infrastructure_v1_1_vl_rfs.v': '750b93c96a00d1e8f92eecbfbd503d890d7bc1d965090318a45c887c3854f124',
 'fpga/IP_REPO/stream_manager_1_0/src/axis_register_slice_0/hdl/axis_register_slice_v1_1_vl_rfs.v': 'b8f1795bc7bb4cf58b80f9c93edfb0eb14a631a2918970714d46e816b49ce78b',
 'fpga/IP_REPO/stream_manager_1_0/src/axis_register_slice_0/sim/axis_register_slice_0.v': 'c79a71237f0182c2f3eda72a270478c1dfa5c60b939c1e2ea4cdc68ff6fae9ab',
 'fpga/IP_REPO/udp_stack_1_0/hdl/udp_stack_64b_top.v': 'b9a4b9e474bfcdd84bd49f6a0e6add4fc1e7d9c9d69d5f08eb3d46abffd43d0d',
 'fpga/IP_REPO/udp_stack_1_0/hdl/udp_complete_64.v': 'aacdcfbffd72ed60ee57cfd26ea785a61f5fb09471f8d831f00ae854a73c016d',
 'fpga/IP_REPO/udp_stack_1_0/hdl/eth_mac_10g_fifo.v': '46bd920d552e1bc25d573bc4be2cef178a0e340ad405c2783dfe837b93bf5b6e',
 'fpga/IP_REPO/stream_manager_1_0/src/axis_register_slice_0/hdl/axis_infrastructure_v1_1_0.vh': '328e21f4fbc5e2196194beab3046270b456a3760311e9ec14f6564b63efea2c5',
 'fpga/IP_REPO/stream_manager_1_0/src/axis_register_slice_0/axis_register_slice_0.xci': '90dfa49648d4b7c73e4b469b6b555243c01ab9c6674dab7064f66ea93555d836',
 'lib/udp_transport.cpp': '3d153d7111305b16992d93a4b10273c7160fe0c3451f7af3b95e74f032ff2488',
 'include/udp_transport.h': '6ac12891c86049ef10a180f8c92f51268daa52b52acae18e960e179c3f9eeae3',
 'lib/streamer.cpp': '5926f28566a0869396943724bf108e6faac670665f5c5495b3a09a7c3d5dec62',
 'include/streamer.h': 'cb1e611cb06a9f4b1788de816823ade18d0586877ad35ff7e21c890e05de7ca1',
 'include/radio_control.h': '48321c7029c7d46ff8eb2994a9ae5c16f63bd2fc6a6b8e94a1043dd15b2434f1',
}

def archive_reference(root):
    rows=[]
    for name,digest in REFERENCE_INPUTS.items():
        source=REPO/name
        if sha256(source)!=digest:raise ValueError('pinned UDP reference changed: '+name)
        target=root/'reference_archive'/name;atomic_bytes(target,source.read_bytes())
        rows.append(dict(original=descriptor(source),archive=descriptor(target)))
    atomic_json(root/'UDP_REFERENCE_BINDING.json',dict(schema='HELIX_UDP_REFERENCE_BINDING_V2',files=rows,
        scope='pinned reference packet pipeline; cached register slice REG_CONFIG1 differs from XCI REG_CONFIG0',
        reference_compile_order=COMPILE_FILES,execution_compile_inputs_are_in_runner_receipt=True,cached_slice_matches_xci=False,
        actual_deployed_identity='UNKNOWN',hardware_accessed=False,rf_operations=0))
    return [root/'reference_archive'/name for name in COMPILE_FILES]
