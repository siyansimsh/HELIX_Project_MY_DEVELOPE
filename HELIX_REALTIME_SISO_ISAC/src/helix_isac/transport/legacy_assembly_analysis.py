"""Classify real nets, pruned aliases, constants and an intentionally unused LAST."""
from collections import Counter
import re


def classify_links(rows,rtl):
    from .legacy_assembly_synthesis import LINKS
    assert len(rows)==sum(x[3]for x in LINKS)and all(len(r)==7 for r in rows)
    assert len({(r[0],r[1],r[2])for r in rows})==len(rows)
    assert Counter(r[0]for r in rows)=={g:w for g,a,b,w in LINKS}
    demux=(rtl/'legacy_udp_demux.sv').read_text()
    assert 'assign rf_data=s_data;assign ps_data=s_data;'in demux
    assert 'assign rf_last=s_last;assign ps_last=s_last;'in demux
    # Fragmentation owns transfer geometry and regenerates LAST. Its input
    # LAST is a declaration only; do not claim a preserved physical path.
    fragmentation=(rtl/'packet_fragmentation_candidate.sv').read_text()
    assert len(re.findall(r'\bs_axis_tlast\b',fragmentation))==1
    envelope=(rtl/'control_udp_envelope.sv').read_text();assert "assign m_keep=8'hff;"in envelope
    drivers='legacy/udp_complete_inst/udp_64_inst/udp_ip_rx_64_inst/'
    upload={r[1]:r for r in rows if r[0]=='RF_UPLOAD_DATA'};classes=[]
    for row in rows:
        group,a,b,segment,kind,source,dest=row
        if kind=='WIRE':assert segment!='NONE';classification='SHARED_PHYSICAL_NET'
        else:
            assert kind=='NO_SHARED_NET'and segment=='NONE'
            if group=='HRE_KEEP':
                assert source=='NONE'and dest=='VCC/P:VCC';classification='CONSTANT_DESTINATION_VCC_PRUNED_SOURCE_ALIAS'
            elif group=='ARP_USER':
                assert source=='NONE'and dest=='GND/G:GND';classification='CONSTANT_DESTINATION_GND_PRUNED_SOURCE_ALIAS'
            elif group=='PS_RX_DATA':
                bit=int(re.search(r'\[(\d+)\]$',a).group(1));expected=drivers+f'm_udp_payload_axis_tdata_reg_reg[{bit}]/Q:FDRE'
                anchor=upload[f'legacy/rf_data[{bit}]']
                assert source=='NONE'and dest==expected and anchor[4]=='WIRE'and anchor[5]==anchor[6]==dest
                classification='PRUNED_ALIAS_SAME_ACTUAL_UDP_DATA_DRIVER'
            elif group=='PS_RX_LAST':
                assert source=='NONE'and dest==drivers+'m_udp_payload_axis_tlast_reg_reg/Q:FDRE'
                classification='PRUNED_ALIAS_ACTUAL_UDP_LAST_DRIVER'
            elif group=='RF_UPLOAD_LAST':
                assert source==drivers+'m_udp_payload_axis_tlast_reg_reg/Q:FDRE'and dest=='GND/G:GND'
                classification='UNUSED_FRAGMENTER_INPUT_LAST_PRUNED_NOT_A_CONNECTED_PATH'
            else:raise AssertionError(('unexplained endpoint observation',row))
        classes.append(dict(group=group,source=a,destination=b,segment=segment,
            observed_source_drivers=source,observed_destination_drivers=dest,classification=classification))
    counts=Counter(x['classification']for x in classes)
    assert counts=={'SHARED_PHYSICAL_NET':968,'CONSTANT_DESTINATION_VCC_PRUNED_SOURCE_ALIAS':8,
        'CONSTANT_DESTINATION_GND_PRUNED_SOURCE_ALIAS':1,'PRUNED_ALIAS_SAME_ACTUAL_UDP_DATA_DRIVER':64,
        'PRUNED_ALIAS_ACTUAL_UDP_LAST_DRIVER':1,'UNUSED_FRAGMENTER_INPUT_LAST_PRUNED_NOT_A_CONNECTED_PATH':1}
    return classes,dict(counts)
