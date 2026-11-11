#!/usr/bin/env python3
"""Inventory every UDP endpoint/length captured by the all-UDP PCAP filter."""
import collections
import ipaddress
import pathlib
import struct
import sys

HOST = '192.168.5.1'
BOARD = '192.168.5.128'


def parse_ipv6(frame, offset, limit):
    if offset + 40 > limit:
        return None
    next_header = frame[offset + 6]
    src = str(ipaddress.ip_address(frame[offset + 8:offset + 24]))
    dst = str(ipaddress.ip_address(frame[offset + 24:offset + 40]))
    pos = offset + 40
    # Walk standard IPv6 extension headers. Fragment payloads are counted only
    # when the UDP header is present in this packet's first fragment.
    for _ in range(8):
        if next_header == 17:
            break
        if next_header == 44:
            if pos + 8 > limit:
                return None
            following = frame[pos]
            fragment = struct.unpack_from('!H', frame, pos + 2)[0]
            if fragment & 0xFFF8:
                return None
            next_header = following
            pos += 8
        elif next_header in (0, 43, 60):
            if pos + 2 > limit:
                return None
            following = frame[pos]
            ext_len = (frame[pos + 1] + 1) * 8
            if pos + ext_len > limit:
                return None
            next_header = following
            pos += ext_len
        elif next_header == 51:
            if pos + 2 > limit:
                return None
            following = frame[pos]
            ext_len = (frame[pos + 1] + 2) * 4
            if pos + ext_len > limit:
                return None
            next_header = following
            pos += ext_len
        else:
            return None
    if next_header != 17 or pos + 8 > limit:
        return None
    sport, dport, udp_len, _ = struct.unpack_from('!HHHH', frame, pos)
    return src, sport, dst, dport, max(0, udp_len - 8), max(0, min(udp_len - 8, limit - pos - 8))


def parse_frame(frame):
    if len(frame) < 14:
        return None
    etype = struct.unpack_from('!H', frame, 12)[0]
    offset = 14
    if etype in (0x8100, 0x88A8) and len(frame) >= 18:
        etype = struct.unpack_from('!H', frame, 16)[0]
        offset = 18
    if etype == 0x0800:
        if offset + 20 > len(frame):
            return None
        ihl = (frame[offset] & 0x0F) * 4
        total_len = struct.unpack_from('!H', frame, offset + 2)[0]
        if frame[offset] >> 4 != 4 or ihl < 20 or frame[offset + 9] != 17:
            return None
        frag = struct.unpack_from('!H', frame, offset + 6)[0]
        if frag & 0x1FFF:
            return None
        udp = offset + ihl
        limit = min(len(frame), offset + total_len)
        if udp + 8 > limit:
            return None
        src = str(ipaddress.ip_address(frame[offset + 12:offset + 16]))
        dst = str(ipaddress.ip_address(frame[offset + 16:offset + 20]))
        sport, dport, udp_len, _ = struct.unpack_from('!HHHH', frame, udp)
        return src, sport, dst, dport, max(0, udp_len - 8), max(0, min(udp_len - 8, limit - udp - 8))
    if etype == 0x86DD:
        return parse_ipv6(frame, offset, len(frame))
    return None


def main():
    if len(sys.argv) != 3:
        raise SystemExit('usage: summarize_udp_endpoints.py INPUT.pcap OUTPUT.tsv')
    raw = pathlib.Path(sys.argv[1]).read_bytes()
    if len(raw) < 24:
        raise SystemExit('pcap global header truncated')
    formats = {b'\xd4\xc3\xb2\xa1':'<', b'\xa1\xb2\xc3\xd4':'>',
               b'\x4d\x3c\xb2\xa1':'<', b'\xa1\xb2\x3c\x4d':'>'}
    endian = formats.get(raw[:4])
    if not endian:
        raise SystemExit('unsupported pcap format')
    _, _, _, _, _, _, linktype = struct.unpack_from(endian+'IHHIIII', raw)
    if linktype != 1:
        raise SystemExit('Ethernet PCAP required')
    counts = collections.Counter()
    truncated = 0
    offset = 24
    while offset < len(raw):
        if offset + 16 > len(raw):
            raise SystemExit('truncated pcap record header')
        _, _, included, original = struct.unpack_from(endian+'IIII', raw, offset)
        offset += 16
        frame = raw[offset:offset+included]
        offset += included
        if len(frame) != included:
            raise SystemExit('truncated captured frame')
        parsed = parse_frame(frame)
        if parsed is None:
            continue
        src, sport, dst, dport, payload_len, captured_payload = parsed
        direction = ('HOST_TO_RFSOC' if src == HOST and dst == BOARD else
                     'RFSOC_TO_HOST' if src == BOARD and dst == HOST else 'OTHER')
        counts[(direction,src,sport,dst,dport,payload_len,captured_payload)] += 1
        if included < original or captured_payload < payload_len:
            truncated += 1
    out = pathlib.Path(sys.argv[2])
    with out.open('x') as f:
        f.write('direction\tsrc_ip\tsrc_port\tdst_ip\tdst_port\tudp_payload_length\tcaptured_payload_length\tdatagrams\n')
        for key, n in sorted(counts.items()):
            f.write('\t'.join(map(str,key))+'\t'+str(n)+'\n')
    summary = out.with_suffix('.summary.txt')
    with summary.open('x') as f:
        f.write('CAPTURE_FILTER=udp\n')
        f.write('UDP_DATAGRAMS='+str(sum(counts.values()))+'\n')
        f.write('ENDPOINT_LENGTH_GROUPS='+str(len(counts))+'\n')
        f.write('TRUNCATED_DATAGRAMS='+str(truncated)+'\n')
    print(out)
    print(summary)


if __name__ == '__main__':
    main()
