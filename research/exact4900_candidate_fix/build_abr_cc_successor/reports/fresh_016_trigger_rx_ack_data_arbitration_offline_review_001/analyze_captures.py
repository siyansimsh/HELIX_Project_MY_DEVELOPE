"""Read-only PCAP accounting. Outputs are derived evidence, never valid RX grids."""
import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
OUT = Path(__file__).resolve().parent
CASES = {
    'fresh016_run01_pass': 'fresh016_rx7_2x_same_boot_3run_repeatability_001/run_01',
    'fresh016_run02_fail': 'fresh016_rx7_2x_same_boot_3run_repeatability_001/run_02',
    'fresh015_prior_fail': 'fresh015_10392_reproducibility_5x_001/run_01',
}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def checksum_ok(data):
    data += b'\x00' if len(data) % 2 else b''
    total = sum(struct.unpack('>%dH' % (len(data) // 2), data))
    while total >> 16:
        total = (total & 65535) + (total >> 16)
    return total == 65535

def records(path):
    raw = path.read_bytes()
    assert raw[:4] == bytes.fromhex('d4c3b2a1')
    assert struct.unpack_from('<I', raw, 20)[0] == 1
    pos = 24
    rows = []
    while pos < len(raw):
        assert pos + 16 <= len(raw)
        sec, usec, caplen, wirelen = struct.unpack_from('<IIII', raw, pos)
        pos += 16
        assert pos + caplen <= len(raw) and caplen == wirelen
        frame = raw[pos:pos + caplen]
        pos += caplen
        if frame[12:14] != bytes.fromhex('0800'):
            continue
        ip = frame[14:]
        ihl = (ip[0] & 15) * 4
        if ip[9] != 17:
            continue
        assert struct.unpack_from('>H', ip, 6)[0] & 0x3fff == 0
        sp, dp, length, checksum = struct.unpack_from('>HHHH', ip, ihl)
        assert ihl + length <= len(ip)
        payload = ip[ihl + 8:ihl + length]
        rows.append(dict(ns=sec * 10**9 + usec * 1000,
                         src='.'.join(map(str, ip[12:16])),
                         dst='.'.join(map(str, ip[16:20])),
                         sport=sp, dport=dp, payload=payload,
                         ip_checksum_ok=checksum_ok(ip[:ihl]),
                         udp_checksum_present=checksum != 0,
                         udp_checksum_ok=checksum_ok(ip[12:20] + b'\x00\x11' + struct.pack('>H', length) + ip[ihl:ihl+length])))
    assert pos == len(raw)
    return raw, rows

def positions(data, pattern):
    return [i for i in range(len(data) - len(pattern) + 1)
            if data[i:i + len(pattern)] == pattern]

def main():
    results = {}
    inventory = ['case\tpacket_index_1based\ttimestamp_ns\tstream_offset_0based\tbytes\tpayload_sha256\tfirst_16_hex\tlast_16_hex']
    events = ['case\ttimestamp_ns\tdirection\tport\tevent']
    for name, relative in CASES.items():
        path = ROOT / 'results/operator_campaigns' / relative / 'observability/helix_udp.pcap'
        raw, rows = records(path)
        packets = [r for r in rows if r['src'] == '192.168.5.128' and r['sport'] == r['dport'] == 10001]
        data = b''.join(r['payload'] for r in packets)
        offset = 0
        boundaries = []
        for idx, row in enumerate(packets, 1):
            p = row['payload']
            inventory.append(f'{name}\t{idx}\t{row["ns"]}\t{offset}\t{len(p)}\t{sha(p)}\t{p[:16].hex()}\t{p[-16:].hex()}')
            boundaries.append(dict(packet=idx, begin=offset, end=offset + len(p),
                                   length=len(p), ack_at_tail=p[-4:] == bytes.fromhex('10000000')))
            offset += len(p)
        for row in rows:
            p = row['payload']
            if row['sport'] != 10000:
                continue
            if row['src'] == '192.168.5.1' and p.startswith((b'triggerTX', b'triggerRX', b'enableRX')):
                events.append(f'{name}\t{row["ns"]}\tHOST_TO_RFSOC\t10000\t{p.decode().strip()}')
            elif row['src'] == '192.168.5.128' and p == bytes.fromhex('10000000'):
                events.append(f'{name}\t{row["ns"]}\tRFSOC_TO_HOST\t10000\tACK16')
        ack_positions = positions(data, bytes.fromhex('10000000'))
        tail_positions = [p['end'] - 4 for p in boundaries if p['ack_at_tail']]
        result = dict(pcap_path=str(path), pcap_sha256=sha(raw), pcap_records_complete=True,
                      rx_datagrams=len(packets), rx_payload_bytes=len(data),
                      lengths=[len(r['payload']) for r in packets], boundaries=boundaries,
                      stream_sha256=sha(data), ack_pattern_all_byte_offsets=ack_positions,
                      all_rx_ip_checksums_ok=all(r['ip_checksum_ok'] for r in packets),
                      all_rx_udp_checksums_present=all(r['udp_checksum_present'] for r in packets),
                      all_rx_udp_checksums_ok=all(r['udp_checksum_ok'] for r in packets),
                      ack_pattern_at_datagram_tail_offsets=tail_positions,
                      ack_pattern_aligned_64bit=[i for i in ack_positions if i % 8 == 0],
                      literal_04_00_00_00_offsets=positions(data, bytes.fromhex('04000000')),
                      first_rx_ns=packets[0]['ns'], last_rx_ns=packets[-1]['ns'])
        if len(data) == 97444 and len(tail_positions) == 1:
            cut = tail_positions[0]
            adjusted = data[:cut] + data[cut + 4:]
            assert len(adjusted) == 97440
            b = next(p for p in boundaries if p['end'] - 4 == cut)
            following = boundaries[b['packet']]
            assert b['length'] - 4 + following['length'] == 8192
            result['structural_candidate_removal_NOT_decode_or_transport_authority'] = {
                'offset': cut, 'bytes_hex': data[cut:cut + 4].hex(),
                'short_packet_without_ack': b['length'] - 4,
                'following_packet_bytes': following['length'],
                'sum': b['length'] - 4 + following['length'],
                'adjusted_bytes': len(adjusted), 'adjusted_sha256': sha(adjusted),
                'warning': 'No same-execution uncorrupted RX reference; not proof of unique byte provenance. No decoding.'}
        results[name] = result
    (OUT / 'PCAP_ACCOUNTING.json').write_text(json.dumps(results, indent=2) + '\n')
    (OUT / 'DATAGRAM_INVENTORY.tsv').write_text('\n'.join(inventory) + '\n')
    (OUT / 'CONTROL_EVENTS.tsv').write_text('\n'.join(events) + '\n')
    print(json.dumps(results, indent=2))

if __name__ == '__main__':
    main()
